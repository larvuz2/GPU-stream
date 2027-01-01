# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's own agent loop: a turn as a cycle of asking a model, running the calls it makes, and asking again.

The Claude Agent SDK's loop (`loop.py`) runs Claude Code as a child process
and so runs Claude alone. This one runs in the turn's own worker and asks any
model a `providers.Provider` reaches: it sends the conversation, streams the
reply, runs the calls the reply makes, keeps their results in one message,
and asks again, until a reply makes no call (`OwnTurn.cycle`). What a turn is
given, the events it writes, and how it closes are shared with the SDK's loop
(`turn.py`), so the page draws a turn of either the same way; what is here is
the part the SDK's child process does there.

What the model is offered (`definitions`): Moody's tools by their own
names, and three of the loop's, by the names the SDK gives them because the
system prompt and the skills say "the Skill tool", "the Read tool", and "the
Agent tool". `Skill` opens one of the skills the project is offered, listed in
its description by name and what each is for, and answers with its text and
the base directory its reference files are under, `/skills/<name>`. `Read`
reads a file under an offered skill's directory and nothing else: the path,
under `/skills/<name>/` or relative to the base of the skill opened last, is
mapped to the skill's own directory, made canonical, and has to stay under it
(`located`, `turn.inside`), so a link or a `..` out of a skill reads nothing.
`Agent` hands a job to a subagent. A skill or a file whose whole text the
conversation being sent still holds is not given again: the call answers with
one line that says so (`turn.GUIDE_OPEN`). The text has to be the same to the
character, from a call of the same kind, and after the last compaction, the
loop's or the provider's (`still_open`); a subagent has a conversation of its own.
Where tools are given on demand
(`turn.ToolSpec.searched`), the ones not yet loaded wait on the shelf
(`toolbox`): `ToolSearch` (`tool_search.py`) loads any, opening a skill or
starting an app loads what it uses, a call of one loads it and runs, and what
the conversation loaded before is there from the turn's start, in the order it
was loaded, after a compaction too (`History.loaded`). Where the provider holds definitions back itself
(`Provider.defers`), every request names every tool with the shelved ones
deferred, a search answers with references to what it found, and a skill's
result writes its tools' definitions out, so no load changes what a request
begins with. Elsewhere a loaded tool goes after those the request had, so only
what follows it is read anew. A subagent has every tool of its definition.
Web search and fetch, where the model's
provider runs them (`can` holds `search` and `fetch`), are the provider's
server tools (`Request.server_tools`): they run on the provider's machines,
never this one, so no address the model names is fetched from here.

A reply's calls run as the SDK runs them: consecutive calls that may run
beside each other (`ToolSpec.together`: a read, `Skill`, `Read`, or a call
that shares only the library with the rest, as a generation does) at once, up
to `turn.CALLS_AT_ONCE` of them, one that takes a file another of the reply
keeps once that one kept it (`turn.BaseTurn.built_on`), consecutive `Agent` calls at once, anything
else alone and in order, each of Moody's tools on a thread
(`Host.run_tool`), since they block on Supabase and Modal. Their results go
back in one message, in the order of the calls. Before a call runs, its input
is checked against its tool's schema (`jsonschema`), and an input that fails,
or that was not JSON at all, is answered with what is wrong; a call of a tool
the person approves first, and has not said `always` for, waits for the
person (`Host.approved`). A call whose result ends the turn (a question for
the person) is the turn's last: the reply's results are kept and nothing more
is asked, so the person's answer begins the next turn.

A subagent is the same cycle, nested (`OwnTurn.delegate`): its own prompt,
its own tools (its definition's, with `Skill` and `Read` where it has skills,
never `Agent`), and the model its tier names on the agent's provider
(`models.Models.tier`), in a conversation of its own kept under the session's
(`agents/<agent id>`). Only its last words go back as the call's result. Its
text and reasoning are shown whole, marked as its own, and its card follows
what it does, as on the SDK's loop.

What the loop decides without the model, and how it says so in the SDK
path's own words (`turn.BaseTurn`):

- The person's limits: `turn_limit` counts the agent's own requests, as the
  SDK's `max_turns` does, and `budget_usd` the cost of every request of the
  turn, its subagents' included (`providers.priced`). A turn at either stops
  before its next request.
- A model that cannot be reached: a failure that passes (`rate_limit`,
  `overloaded`, `server`, `network`) is tried again after a wait that doubles,
  or the one the provider names, up to `TRIES` times, then once on the
  deployment's fallback model where there is one, which the rest of the turn
  keeps; a conversation too long for the model is compacted and sent again
  once (`history.py`); any other failure ends the turn at once.
- How much one request reads: a conversation whose last request read more
  than the deployment's bound (`OwnSettings.context_tokens`) is summarized
  before the next, by the provider where it compacts on its own side (told
  the bound as its trigger) and by the loop otherwise (`OwnTurn.outgrown`),
  since every request re-reads the whole conversation and a long project's
  would otherwise grow toward the model's full context. The loop's own
  compaction is an entry of the transcript, which tells the next turn its
  memory block may be gone (`agent.Agent.memory_said`); the provider's is
  not, so a reply of the agent's that compacted (`Ended.compacted`) tells
  the turn (`agent.Turn.forgot`).
- A reply cut off at its length is told to go on; one the provider paused is
  sent again as it stands; one the model refused ends the turn.
- A turn about to end with engines of the project still open, or with what it
  owes the person not done (`BaseTurn.owed`), is told so once, in the words the
  SDK's loop uses, and goes on (`OwnTurn.nudge`).
- After a run of the agent's requests with nothing written for the person,
  the results of the last carry a note telling it to say where it is
  (`BaseTurn.reminder`), as the SDK's loop adds it after a tool's result.
- The person stopping the turn cancels the reply being streamed (`watch`); a
  tool already running runs to its own end, since the tools look at the stop
  themselves between their steps, and its events belong to the turn.
- A message the person sends while the turn works (`turn.Queued`) is read
  before the agent's next request: its words, and the files it attaches with
  the pictures of the first few, follow the results of the calls that request
  answers, in the same message, or follow a reply that made no call, in which
  case the turn goes on with them instead of ending (`OwnTurn.read_queue`). One the person sends to be read at once cuts the
  agent's reply short where it is being streamed (`OwnTurn.arrived`): what it
  had written is kept as its reply, and the turn goes on with the message.
  Sent while the reply's calls run, it keeps the calls not begun yet from
  running (`OwnTurn.cut_in`), as the SDK's program does; a call already
  running runs to its end, as on a stop. A subagent's work is not cut short;
  the message waits for its report. A turn at one of its limits reads
  nothing more, so what is left starts the next turn.

The conversation is the session's transcript in the database (`history.py`),
appended to as it grows; a turn that is cut short keeps the results its calls
had and says of the rest that they did not run, so the next turn sends a
conversation the provider accepts.
"""

from __future__ import annotations

import hashlib
import json
import os
import posixpath
import time
import traceback
import uuid
from collections.abc import Collection, Mapping
from contextlib import aclosing
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable

import anyio
import jsonschema

import tool_search
import merged
import toolbox
from definitions import prose
from history import UNFINISHED, History, calls_of, rendered, results, text_part, user, words
from models import CHATGPT, MOODY, Model
from providers import (
    SERVER_TOOLS,
    Began,
    Called,
    Closed,
    Drafting,
    Ended,
    Grew,
    ImagePart,
    Message,
    Opened,
    Part,
    Provider,
    ProviderError,
    Request,
    ServerAnswered,
    ServerCalled,
    TextPart,
    ToolCallPart,
    ToolDefinition,
    ToolResultPart,
    Usage,
    priced,
)
from turn import (
    ACT_NOTE,
    AT_ONCE,
    BUILT_INS,
    CALLS_AT_ONCE,
    CHARACTERS_PER_TOKEN,
    GUIDE_OPEN,
    LOWERED_EFFORT,
    RESULT_CHARACTERS,
    BaseTurn,
    Flight,
    Host,
    Job,
    Queued,
    Subagent,
    engines_note,
    inside,
)

# The loop's own tools, by the names the model knows them by
SKILL_TOOL = BUILT_INS["skill"].name
READ_TOOL = BUILT_INS["read"].name
SEARCH_TOOL = BUILT_INS["tool_search"].name
SUBAGENT_TOOL = "Agent"
# Where the skills a turn is offered are, as the model is told of them: `/skills/<name>/...`
SKILLS_ROOT = "/skills"
# What a model has to be able to do for its provider to run each of the server tools
SERVER_CAN = {"web_search": "search", "web_fetch": "fetch"}
# How a model that does not answer is tried: as often as this on the same model, waiting as long as the provider
# says or this much doubled each time, and never longer than the longest wait
TRIES = 3
BACKOFF_SECONDS = 2.0
LONGEST_WAIT_SECONDS = 30.0
RETRIED = frozenset({"rate_limit", "overloaded", "server", "network"})
# The share of the model's context the last request's input may fill before the conversation is compacted
COMPACT_SHARE = 0.7
# About how many tokens a picture is read as, and the most a reply writes where nothing else bounds it
PICTURE_TOKENS = 1600
REPLY_TOKENS = 64_000
# The most one read gives: lines, characters of one line, and characters in all
READ_LINES = 2000
READ_LINE_CHARACTERS = 2000
READ_CHARACTERS = 100_000
# The longest summary a tool's end shows
SUMMARY_CHARACTERS = 200
# What the model is told, in Moody's words, where the loop answers in its place
READ_REFUSED = "Only the files of a skill can be read: the paths its text gives, under its base directory."
CUT_OFF = (
    "Your last reply was cut off at the most a reply may hold. Go on from where it stopped; a call whose input was "
    "cut off did not run, so make it again whole."
)
NOT_RUN_STOPPED = "This call did not run: the person stopped the turn."
NOT_RUN_TIMED_OUT = "This call did not run: the turn reached its time limit."
NOT_RUN_ENDED = "This call did not run: an earlier call of the same reply ended the turn."
NOT_RUN_ASKED = "This call did not run: the person sent a message to be read first, which follows."
NO_PICTURES = "[A picture was left out here: this model does not read pictures.]"
NO_REPORT = "The subagent ended without a report."
SUBAGENT_BROKE = "The subagent stopped on an error on Moody's side, before it was done."
# How the conversation is summarized where it outgrows the model
SUMMARY_SYSTEM = """You summarize a conversation between a creative assistant (the agent) and the person it works \
with, so that the agent can go on from your summary alone: what came before it will be gone.

Keep everything the work depends on:
- The person's goals and wishes, in their own words where the words matter, and what they asked for last.
- Every decision made, and who made it.
- The names, tags, ids, paths, links, and versions of everything made, used, or started (library entries, engines, \
files, branches), each exactly as it was written.
- What was done, what is in progress, what is still open, and the next step the agent was on.
- Anything the person is waiting for, or was promised.

Never record that a tool, a plug-in, or an ability is missing, nor a rule against making something, unless the \
person gave it: what the agent can do is told to it fresh each turn, and it can make music, sound, voices, pictures, and \
video. Where such a thing kept work from being done, write that the work is still to be made.

Leave out greetings, repetition, and the detail of finished steps that changed nothing that matters. Write plain \
text, under short headings where that helps, in at most about 1500 words."""
SUMMARY_ASK = "The conversation so far:\n\n<conversation>\n{conversation}\n</conversation>\n\nWrite the summary."


@dataclass(frozen=True)
class OwnSettings:
    """What one turn on the Moody loop runs with: its model and fallback, how hard it works, and its person's limits."""

    model: Model
    fallback: Model | None
    effort: str
    # What the agent's own requests ask for instead while a production's ideas are being found (`agent.opening_effort`)
    opening_effort: str
    # What its subagents ask for (`agent.helper_effort`)
    helper_effort: str
    thinking: bool
    budget_usd: float
    turn_limit: int
    # The most input tokens one request may read before the conversation is summarized (`Config.agent_context_tokens`)
    context_tokens: int
    # Whether the provider asks the model on what the person is billed for elsewhere, their own Anthropic key or their
    # own ChatGPT plan, for the agent, its subagents, and its summaries alike, since they are all asked through the one
    # provider; which of the two is the model's provider (`turn.BaseTurn.plan`)
    own_key: bool = False
    # The person's own spending limit, which `budget_usd` is where their credits do not pay for less, and whether they do
    # (`turn.BaseTurn`)
    limit_usd: float | None = None
    by_credits: bool = False


@dataclass
class Actor:
    """Whoever runs one cycle of the turn: the agent itself (`agent_id` of `None`), or one of its subagents.

    Each has its own prompt, tools, model, and conversation. `skill` is the
    skill it opened last, which a relative path it reads is taken from.
    `waiting` is the calls of its last kept reply whose results are not kept
    yet, and `answered` the results they have so far, which a cycle cut short
    keeps in its place.
    """

    agent_id: str | None
    system: str
    model: Model
    tools: list[ToolDefinition]
    server_tools: frozenset[str]
    skills: dict[str, Path]
    conversation: History
    messages: list[Message] = field(default_factory=list)
    requests: int = 0
    tokens: int = 0
    # What its last request read, in tokens, or nothing where another turn made it (`input_cost`)
    last_input: int | None = 0
    # Whether its last request's reply was bounded below the model's own most by what the turn may still spend
    bounded: bool = False
    final: str = ""
    skill: str | None = None
    began: float = field(default_factory=time.monotonic)
    waiting: list[ToolCallPart] = field(default_factory=list)
    answered: dict[str, ToolResultPart] = field(default_factory=dict)
    ending: set[str] = field(default_factory=set)
    validators: dict[str, Any] = field(default_factory=dict)

    @property
    def offered(self) -> dict[str, ToolDefinition]:
        """The tools this actor was offered, by name."""
        return {tool.name: tool for tool in self.tools}


def cache_key(conversation: History) -> str:
    """What a provider's cache knows one conversation by (`providers.Request.cache_key`).

    A hash of the session and, for a subagent, its own transcript, so the key
    is the same at every request and turn of a conversation, is another for
    every other, and carries no id as it is.
    """
    return hashlib.sha256(f"moody:{conversation.session}:{conversation.subpath}".encode()).hexdigest()[:32]


class Unanswered(Exception):
    """The model could not be asked, after every try there was: `kind` is the last failure's (`ProviderError`)."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class Redirected(Exception):
    """A reply was cut short: `written` is what it had said, and `why` is `redirect`, `think`, or `cap` (`turn.Flight`)."""

    def __init__(self, written: Message, why: str) -> None:
        super().__init__("cut short")
        self.written = written
        self.why = why


def summary_of(text: str) -> str:
    """What a call's end shows of what it gave back: its words on one line, cut short."""
    return " ".join(text.split())[:SUMMARY_CHARACTERS] or "Done"


def failure(call_id: str, text: str) -> ToolResultPart:
    """A result that says a call did not do what it was asked."""
    return {"type": "tool_result", "id": call_id, "content": [text_part(text)], "is_error": True}


def image_part(block: dict[str, Any]) -> ImagePart:
    """A picture in the Messages API's form (`Agent.picture_block`) as the neutral part every provider takes."""
    source = block.get("source") or {}
    return {"type": "image", "media_type": source.get("media_type", "image/jpeg"), "data": source.get("data", "")}


def opening_parts(prompt: list[dict[str, Any]]) -> list[TextPart | ImagePart]:
    """A message of the person's as the conversation keeps it: its words, the pictures of what it attaches, and so on.

    The turn's first message (its words, its files, and the project's state)
    and one the person queued while the turn works (`BaseTurn.content`) are
    built in the Messages API's blocks (`Agent.prompt`), as the SDK's loop
    takes them; a model that reads no pictures is sent a note in each
    picture's place (`seen_by`), after the line that lists its file.
    """
    return [image_part(block) if block.get("type") == "image" else text_part(block.get("text", "")) for block in prompt]


def result_parts(content: str | list[dict[str, Any]]) -> list[TextPart | ImagePart]:
    """A tool's result as the conversation keeps it: its words, cut at `RESULT_CHARACTERS` with a note, and pictures.

    A tool answers with text, or with the Messages API's blocks where it hands
    the model pictures (`Agent.picture_block`): text blocks and base64 image
    blocks, which become the neutral parts every provider takes.
    """
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    parts: list[TextPart | ImagePart] = []
    left = RESULT_CHARACTERS
    for block in blocks:
        if block.get("type") == "image":
            parts.append(image_part(block))
            continue
        said = str(block.get("text", ""))
        if len(said) > left:
            said = f"{said[:left]}\n\n[{len(said) - left} more characters of this result were left out.]"
        left = max(left - len(said), 0)
        parts.append(text_part(said))
    return parts or [text_part("")]


def seen_by(messages: list[Message], model: Model) -> list[Message]:
    """The conversation as a model is sent it: as kept, but with pictures said to be left out for one that reads none.

    The kept messages are not changed, and the same conversation always
    becomes the same request, so the provider's cache of it still holds.
    """
    if "images" in model.can:
        return messages

    def plain(parts: list[Any]) -> list[Any]:
        return [text_part(NO_PICTURES) if part["type"] == "image" else part for part in parts]

    seen: list[Message] = []
    for kept in messages:
        parts: list[Part] = []
        for part in kept["parts"]:
            if part["type"] == "image":
                parts.append(text_part(NO_PICTURES))
            elif part["type"] == "tool_result":
                parts.append({**part, "content": plain(part["content"])})
            else:
                parts.append(part)
        seen.append({**kept, "parts": parts})
    return seen


def request_tokens(request: Request) -> int:
    """About how many tokens a request is to read: its words at `CHARACTERS_PER_TOKEN`, its pictures at `PICTURE_TOKENS` each."""
    pictures = 0
    characters = len(request.system) + sum(len(tool.description) + len(json.dumps(tool.input_schema)) for tool in request.tools)
    for message in request.messages:
        for part in message["parts"]:
            for piece in part["content"] if part["type"] == "tool_result" else [part]:
                if piece["type"] == "image":
                    pictures += 1
                elif piece["type"] != "provider":
                    characters += len(str(piece.get("text", ""))) or len(json.dumps(piece.get("arguments", "")))
    return int(characters / CHARACTERS_PER_TOKEN) + pictures * PICTURE_TOKENS


def input_cost(request: Request, cached: int | None) -> float:
    """About what reading a request costs, in dollars: what the last one read from the cache, the rest written to it.

    Where the last one is not known (`cached` of `None`: the first request of a
    turn that goes on a conversation), all of it is taken as read from the
    cache, so a long conversation is not cut short for a cost it seldom has;
    what it did cost is counted once the reply is over.
    """
    tokens = request_tokens(request)
    read = tokens if cached is None else min(cached, tokens)
    return priced(request.model, Usage(cache_read_tokens=read, cache_write_tokens=tokens - read))


def located(path: str, skills: dict[str, Path], opened: str | None) -> Path | None:
    """The file of an offered skill a path names, made canonical, or nothing where it names none.

    A path is `/skills/<name>/...`, or relative to the base of the skill
    opened last (`opened`), else to `/skills`. It is made plain before the
    skill is read off it, then mapped to that skill's own directory and made
    canonical there, links followed, and has to be under that directory
    still (`turn.inside`): no path reaches a skill the turn is not offered,
    the directory itself, or anything outside it.
    """
    named = path if path.startswith("/") else posixpath.join(SKILLS_ROOT, opened or "", path)
    parts = posixpath.normpath(named).split("/")
    if len(parts) < 4 or parts[:2] != ["", SKILLS_ROOT.strip("/")] or parts[2] not in skills:
        return None
    source, rest = skills[parts[2]], "/".join(parts[3:])
    if not inside(rest, source, source):
        return None
    return Path(os.path.realpath(os.path.join(source, rest)))


def read_lines(path: Path, offset: int, limit: int) -> tuple[bool, str]:
    """A file's lines from `offset` on, numbered from 1, as many as `limit` and the caps allow; and whether it was read.

    A line longer than `READ_LINE_CHARACTERS` is cut, and a read that
    would pass `READ_CHARACTERS` stops there, with a note of where to read
    on from.
    """
    if not path.is_file():
        return False, "File does not exist."
    lines = path.read_text(errors="replace").splitlines()
    if not lines:
        return True, "(The file is empty.)"
    first = max(offset, 1)
    if first > len(lines):
        return True, f"(The file has {len(lines)} lines, so there is nothing from line {first} on.)"
    shown, size, last = [], 0, first - 1
    for number in range(first, min(first - 1 + min(limit, READ_LINES), len(lines)) + 1):
        line = lines[number - 1]
        if len(line) > READ_LINE_CHARACTERS:
            line = f"{line[:READ_LINE_CHARACTERS]} [line cut short]"
        numbered = f"{number:>6}\t{line}"
        if shown and size + len(numbered) > READ_CHARACTERS:
            break
        shown.append(numbered)
        size, last = size + len(numbered) + 1, number
    if last < len(lines):
        shown.append(f"[The file goes on past line {last}, to line {len(lines)}: read on with offset {last + 1}.]")
    return True, "\n".join(shown)


def still_open(messages: list[Message], text: str, tool: str, same: Callable[[dict[str, Any]], bool]) -> bool:
    """Whether the conversation the next request sends still holds `text`, whole, as a result of a call of `tool`.

    `same` says whether that call asked for the same thing, by its arguments.
    Only what follows the last message a provider compacted at is read, since
    a provider does not read what came before it; a compaction of the loop's
    own has already taken what it summarized out of the messages.
    """
    start = 0
    for index, kept in enumerate(messages):
        if any(part["type"] == "provider" and part["data"].get("type") == "compaction" for part in kept["parts"]):
            start = index + 1
    asked: set[str] = set()
    for kept in messages[start:]:
        asked.update(call["id"] for call in calls_of(kept) if call["name"] == tool and same(call["arguments"]))
        for part in kept["parts"]:
            if part["type"] == "tool_result" and part["id"] in asked and not part["is_error"]:
                if part["content"][:1] == [text_part(text)]:
                    return True
    return False


def definitions(job: Job, names: Collection[str], skills: Collection[str], spawns: bool) -> list[ToolDefinition]:
    """The tools of an actor as the model is told of them: Moody's it has, then `Skill` and `Read`, then `Agent`, and the search where some are left out."""
    specs = {spec.name: spec for spec in job.tools}
    offered = [ToolDefinition(name, specs[name].description, specs[name].input_schema) for name in names if name in specs]
    if skills:
        offered += [skill_tool(job, skills), read_tool()]
    if spawns and job.subagents:
        offered.append(agent_tool(job))
    if spawns and any(spec.searched for spec in job.tools):
        offered.append(search_tool(job))
    return offered


def skill_tool(job: Job, skills: Collection[str]) -> ToolDefinition:
    """`Skill`, which lists the skills an actor has, each by its name and what it is for, on one line.

    A skill that is not listed (`Skill.listed`) has no line and can still be named.
    """
    listed = "\n".join(
        f"- {skill.name}: {' '.join(skill.description.split())}" for skill in job.skills if skill.name in skills and skill.listed
    )
    return ToolDefinition(
        SKILL_TOOL,
        "Open one of your skills: it answers with the skill's text, which holds the craft and the commands of the "
        "work it covers, and the base directory its reference files are under, which you read with the Read tool. "
        f"Open a skill before the work it covers, not before. Your skills:\n{listed}",
        {
            "type": "object",
            "properties": {
                "skill": {"type": "string", "enum": list(skills), "description": "The skill's name."}
            },
            "required": ["skill"],
        },
    )


def read_tool() -> ToolDefinition:
    """`Read`, which reads a file of a skill and nothing else."""
    return ToolDefinition(
        READ_TOOL,
        "Read a file of one of your skills: a reference its text names, by its path under the skill's base "
        f"directory (`{SKILLS_ROOT}/<skill>/...`), or relative to the base of the skill you opened last. It reads "
        "nothing else. The lines come numbered from 1; read a long file in parts with offset and limit.",
        {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "The file's path."},
                "offset": {"type": "integer", "minimum": 1, "description": "The line to start at."},
                "limit": {"type": "integer", "minimum": 1, "description": "How many lines to read."},
            },
            "required": ["file_path"],
        },
    )


def agent_tool(job: Job) -> ToolDefinition:
    """`Agent`, which hands a job to one of the subagents the project is offered, each listed with what it does."""
    listed = "\n".join(f"- {subagent.name}: {subagent.description}" for subagent in job.subagents)
    return ToolDefinition(
        SUBAGENT_TOOL,
        "Hand one self-contained job to a subagent. It works with its own tools and comes back with a report that "
        "only you see. It knows nothing of this conversation, so the prompt has to stand on its own. Several "
        f"calls in one reply run at the same time. The subagents:\n{listed}",
        {
            "type": "object",
            "properties": {
                "subagent_type": {
                    "type": "string",
                    "enum": [subagent.name for subagent in job.subagents],
                    "description": "Which subagent does the job.",
                },
                "description": {
                    "type": "string",
                    "description": "The job in a few words, which the person sees on the subagent's card.",
                },
                "prompt": {"type": "string", "description": "The job, whole, as the subagent reads it."},
            },
            "required": ["subagent_type", "description", "prompt"],
        },
    )


def search_tool(job: Job) -> ToolDefinition:
    """`ToolSearch`, which loads tools from the shelf the system prompt lists (`toolbox.listing`)."""
    return ToolDefinition(
        SEARCH_TOOL,
        tool_search.described(next(spec.name for spec in job.tools if spec.searched)),
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What you want done, or select: and names."},
                "max_results": {
                    "type": "integer", "minimum": 1, "maximum": tool_search.FOUND_MOST,
                    "description": f"The most tools to bring; {tool_search.FOUND} when left out.",
                },
            },
            "required": ["query"],
        },
    )


class OwnTurn(BaseTurn):
    """One turn on Moody's own loop: its model, its conversation, its calls, and the events it becomes.

    `provider` reaches the turn's model, its fallback, and its subagents'
    models, which are all of one provider. `conversation` is the session's
    transcript and `messages` the conversation as it was read back.
    `tier` gives the model a subagent of a tier runs on under the turn's own
    (`models.Models.tier`), and `known` the model of an id where it is on
    offer (`models.Models.get`), by which a reply another model answered
    (a provider's own fallback) is priced.
    """

    loop = MOODY

    def __init__(
        self,
        host: Host,
        turn: Any,
        job: Job,
        settings: OwnSettings,
        activities: dict[str, str],
        provider: Provider,
        conversation: History,
        messages: list[Message],
        tier: Callable[[Model, str], Model],
        known: Callable[[str], Model | None],
    ) -> None:
        super().__init__(
            host, turn, job.subagents, activities, settings.turn_limit, settings.budget_usd, settings.own_key,
            settings.limit_usd, settings.by_credits, plan=settings.model.provider == CHATGPT,
        )
        self.job = job
        self.settings = settings
        self.provider = provider
        self.tier = tier
        self.known = known
        self.specs = {spec.name: spec for spec in job.tools}
        # What each call is judged by: the operations (`merged.py`), and the tools that are one themselves
        self.judged = {name: spec for name, spec in self.specs.items() if name not in merged.MERGED}
        self.judged.update({spec.name: spec for spec in job.operations})
        self.schemas = {name: spec.input_schema for name, spec in self.judged.items()}
        # The tools on the shelf (`toolbox`), those of them loaded so far, and whether the provider holds their
        # definitions back itself, so that every request names them all and nothing is added to it later
        self.searched = [spec.name for spec in job.tools if spec.searched]
        self.had: set[str] = set()
        self.defers = getattr(provider, "defers", False)
        self.unasked = frozenset(job.unasked)
        self.subagents = {subagent.name: subagent for subagent in job.subagents}
        # The skills offered by name, and the directory each one's files are read from
        self.offered = {skill.name: skill for skill in job.skills}
        self.skills = {skill.name: skill.directory for skill in job.skills}
        self.main = Actor(
            agent_id=None,
            system=job.system,
            model=settings.model,
            tools=[
                replace(tool, deferred=tool.name in self.searched)
                for tool in definitions(
                    job, [name for name in self.specs if self.defers or name not in self.searched], self.skills, spawns=True
                )
            ],
            server_tools=frozenset(SERVER_TOOLS),
            skills=self.skills,
            conversation=conversation,
            messages=list(messages),
            last_input=None if messages else 0,
        )
        # What the conversation loaded before is loaded again in the order it was, so its requests begin as they did;
        # a compaction names what was loaded before it, which a provider that holds definitions back needs no telling
        if not self.defers:
            self.bring(self.main, [merged.offered(name) for name in conversation.loaded])
        self.replay(
            self.main,
            [call for message in messages for call in calls_of(message)],
            [part for message in messages for part in message["parts"] if part["type"] == "tool_result"],
        )
        self.cost = 0.0
        self.uncached_tokens = 0
        self.cache_read_tokens = 0
        self.cache_write_tokens = 0
        self.output_tokens = 0
        # The model the agent's last answer came from: the turn's own, or its fallback
        self.answered_by = settings.model.id
        # Why the turn stopped, where that is not the agent finishing: an `error` event's data
        self.problem: dict[str, Any] | None = None
        self.nudged = False
        self.crashed = False
        # The first wait before a model that did not answer is asked again, doubled for each try after
        self.backoff_seconds = BACKOFF_SECONDS
        # What stops the turn's work, and the agent's own reply while it is streamed, which a message to be read at
        # once cuts short
        self.scope: anyio.CancelScope | None = None
        self.streaming: anyio.CancelScope | None = None

    # What the model is offered

    def request(self, actor: Actor, model: Model) -> Request:
        """The request that asks an actor's model for its next reply: the conversation as it stands.

        The agent's own is asked for at the effort its project calls for as it
        is made (`agent.Agent.developing`); a subagent's keeps the configured one.
        """
        opening = actor.agent_id is None and self.turn.developing
        effort = self.settings.helper_effort if actor.agent_id else self.settings.opening_effort if opening else self.settings.effort
        request = Request(
            model=model,
            system=actor.system,
            messages=seen_by(actor.messages, model),
            tools=actor.tools,
            server_tools=frozenset(tool for tool in actor.server_tools if SERVER_CAN[tool] in model.can),
            effort=LOWERED_EFFORT if self.lowered else effort,
            thinking=self.settings.thinking and "thinking" in model.can,
            compact=self.settings.context_tokens if "compaction" in model.can else 0,
            cache_key=cache_key(actor.conversation),
        )
        most = min(model.max_output or REPLY_TOKENS, REPLY_TOKENS)
        # A ChatGPT plan takes no bound on a reply's length, which the stream is watched for instead
        allowed = None if model.provider == CHATGPT else self.affordable_tokens(
            input_cost(request, actor.last_input), model.price.output / 1_000_000
        )
        actor.bounded = allowed is not None and allowed < most
        if actor.bounded:
            request.max_tokens = allowed
        return request

    # The turn

    async def run(self) -> None:
        """Run the turn until the agent is done, a limit or a failure stops it, or the person does, and write its cost."""
        try:
            opening = user(opening_parts(self.job.prompt))
            await self.keep(self.main, [opening])
            async with anyio.create_task_group() as tasks:
                self.scope = tasks.cancel_scope
                tasks.start_soon(self.watch)
                await self.cycle(self.main)
                tasks.cancel_scope.cancel()
        except BaseException:
            self.crashed = True
            raise
        finally:
            with anyio.CancelScope(shield=True):
                await self.finish()

    async def stop(self) -> None:
        """Cancel the turn's work, once the person has stopped the turn or its time has run out."""
        if self.scope is not None:
            self.scope.cancel()

    async def arrived(self, fresh: list[Queued]) -> None:
        """Cut the agent's reply short where it is being streamed and the person wants a message read at once."""
        if self.streaming is not None and any(queued.priority == AT_ONCE for queued in fresh):
            self.streaming.cancel()

    async def cut_in(self) -> bool:
        """Whether the person has sent a message to be read at once, as the log says now."""
        await self.look()
        return any(queued.priority == AT_ONCE for queued in self.inbox)

    async def read_queue(self, actor: Actor) -> list[Part]:
        """The messages the person queued, for the agent's next request, each recorded as read.

        Each is its words and what it attaches, as the turn's first message
        has them (`BaseTurn.content`), so the pictures of its first few
        images follow the results they come after as `ImagePart`s. The log is
        read for them afresh. None are read for a subagent, for a turn the
        person stopped, or for one that asks nothing more, at one of its
        limits: those messages are left for the next turn.
        """
        if actor.agent_id is not None or self.turn.stopped.is_set() or self.limited(actor) is not None:
            return []
        await self.look()
        taken, self.inbox = self.inbox, []
        parts: list[Part] = []
        for queued in taken:
            parts += opening_parts(await self.content(queued))
            await self.record_read(queued)
        return parts

    async def finish(self) -> None:
        """Close what the turn left open, say why it stopped where that is not the answer itself, and write its cost.

        A block of the answer the person stopped while it was written is
        shown whole as far as it got, so the page does not keep it as one
        still being written.
        """
        await self.blocks.settle()
        stopped = await self.close()
        await self.report(
            self.time_reached(self.problem if self.turn.timed_out or not (stopped or self.crashed) else None),
            uncached_tokens=self.uncached_tokens,
            cache_read_tokens=self.cache_read_tokens,
            cache_write_tokens=self.cache_write_tokens,
            output_tokens=self.output_tokens,
            cost_usd=self.cost,
            model=self.answered_by,
        )

    async def keep(self, actor: Actor, messages: list[Message]) -> None:
        """Add messages to an actor's conversation, and to its transcript."""
        actor.messages.extend(messages)
        await actor.conversation.append(messages)

    async def cycle(self, actor: Actor) -> tuple[str, bool]:
        """Run an actor's conversation until it is done: ask, run the reply's calls, give back their results, ask again.

        Returns the actor's last words, or what stopped it, and whether it
        finished: a cycle the person stopped did not. Where the agent itself is stopped by a limit or a failure,
        `problem` says which. A reply's calls whose results are not kept when
        the cycle ends, however it ends, are answered with the results they
        have and a note for the rest. The messages the person queued go into
        the agent's next request (`read_queue`), and a reply cut short for one
        is kept as far as it was written, a step of the turn's. The calls of
        the agent's first reply after it read one, where that reply says
        nothing to the person, are answered with why they did not run
        (`BaseTurn.hold`) rather than run.
        """
        try:
            while True:
                limited = self.limited(actor)
                if limited is not None:
                    return self.halt(actor, limited)
                try:
                    if self.outgrown(actor):
                        await self.compact(actor)
                    ended = await self.ask(actor)
                except Unanswered as unanswered:
                    return self.halt(actor, self.failed(unanswered.kind))
                except Redirected as cut:
                    actor.requests += 1
                    if cut.written["parts"]:
                        await self.keep(actor, [cut.written])
                    if cut.why == "cap":
                        return self.halt(actor, self.budget_reached())
                    told = [text_part(ACT_NOTE)] if cut.why == "think" else []
                    told += await self.read_queue(actor)
                    if told:
                        await self.keep(actor, [user(told)])
                    continue
                reply = ended.message
                await self.keep(actor, [reply])
                if ended.compacted and actor.agent_id is None:
                    self.turn.forgot()
                said = words(reply["parts"]).strip()
                if actor.agent_id is None:
                    self.quiet = 0 if said else self.quiet + 1
                actor.final = said or actor.final
                if ended.stop == "refusal":
                    return self.halt(actor, self.declined())
                notes = [text_part(CUT_OFF)] if ended.stop == "max_tokens" else []
                # A reply that filled the most the turn's cap left it has spent the cap
                self.capped = self.capped or ended.stop == "max_tokens" and actor.bounded
                calls = calls_of(reply)
                if calls:
                    owed = self.hold(actor.requests) if actor.agent_id is None else None
                    actor.waiting, actor.answered = calls, {}
                    ends = False if owed else await self.answer(actor, reply, calls)
                    answer = results(calls, actor.answered, owed or self.not_run())
                    answer["parts"] += notes
                    if not ends:
                        answer["parts"] += await self.read_queue(actor)
                        if actor.agent_id is None and (note := await self.reminder(actor.requests)) is not None:
                            answer["parts"].append(text_part(note))
                    await self.keep(actor, [answer])
                    actor.waiting = []
                    if ends or self.turn.stopped.is_set():
                        return actor.final, not self.turn.stopped.is_set()
                elif notes:
                    await self.keep(actor, [user(notes + await self.read_queue(actor))])
                elif ended.stop != "pause":
                    queued = await self.read_queue(actor)
                    if queued:
                        await self.keep(actor, [user(queued)])
                    elif not await self.nudge(actor):
                        return actor.final, True
        finally:
            if actor.waiting:
                with anyio.CancelScope(shield=True):
                    await self.keep(actor, [results(actor.waiting, actor.answered, self.not_run())])
                actor.waiting = []

    def not_run(self) -> str:
        """What a call the turn's end kept from a result answers: its time ran out, the person stopped it, or its worker was lost."""
        if self.turn.timed_out:
            return NOT_RUN_TIMED_OUT
        return NOT_RUN_STOPPED if self.turn.stopped.is_set() else UNFINISHED

    def limited(self, actor: Actor) -> dict[str, Any] | None:
        """What keeps an actor from asking again, or nothing: the person's limit of steps, or of spending.

        A subagent's requests are not the turn's steps, but a subagent takes
        no more of them than the turn may, so none runs on without end.
        """
        if actor.requests >= self.turn_limit:
            if actor.agent_id is None:
                return self.steps_reached()
            return {
                "message": f"The subagent took {self.turn_limit} steps, the most a turn may, and stopped before it was done."
            }
        if self.capped or self.cost >= self.budget_usd:
            return self.budget_reached()
        return None

    def halt(self, actor: Actor, problem: dict[str, Any]) -> tuple[str, bool]:
        """Stop an actor for a reason: the turn's, where it is the agent; the report, where it is a subagent."""
        if actor.agent_id is None:
            self.problem = problem
            return actor.final, False
        return problem["message"], False

    async def nudge(self, actor: Actor) -> bool:
        """As the agent is about to end the turn: tell it once what it owes (`BaseTurn.owed`) and which engines are still open, and whether it was told."""
        if actor.agent_id is not None or self.turn.stopped.is_set():
            return False
        notes = await self.owed(ending=True, step=actor.requests)
        if not self.nudged:
            self.nudged = True
            engines = await anyio.to_thread.run_sync(self.host.open_engines, self.turn)
            if engines:
                self.turn.netted("engines_note")
                notes.append(engines_note(engines))
        if not notes:
            return False
        await self.keep(actor, [user([text_part("\n\n".join(notes))])])
        return True

    # Asking the model

    async def ask(self, actor: Actor) -> Ended:
        """An actor's next reply, as its model gives it, tried again, fallen back, and compacted for as the failure says.

        Raises:
            Unanswered: No try got a reply, and the last failure is one that ends the turn.
        """
        compacted = False
        tries = 0
        fell_back = False
        while True:
            model = actor.model
            try:
                ended = await self.attempt(actor, self.request(actor, model))
            except ProviderError as error:
                await self.cut_short(actor)
                print(f"own_loop: {model.id} did not answer ({error.kind}): {error}")
                if error.kind == "context" and not compacted:
                    compacted = True
                    await self.compact(actor)
                    continue
                if error.kind not in RETRIED:
                    raise Unanswered(error.kind) from error
                tries += 1
                wait = self.backoff_seconds * 2 ** (tries - 1) if error.retry_after is None else error.retry_after
                if tries < TRIES and wait <= LONGEST_WAIT_SECONDS:
                    self.turn.netted("retry")
                    await anyio.sleep(wait)
                    continue
                fallback = self.settings.fallback
                if fell_back or fallback is None or fallback.id == model.id:
                    raise Unanswered(error.kind) from error
                # One try on the fallback, which the rest of the turn keeps where it answers
                fell_back, tries, actor.model = True, TRIES - 1, fallback
                self.turn.netted("fallback")
                continue
            await self.spent(actor, model, ended)
            if ended.stop == "context":
                if compacted:
                    raise Unanswered("context")
                compacted = True
                await self.compact(actor)
                continue
            return ended

    async def attempt(self, actor: Actor, request: Request) -> Ended:
        """Stream one reply, showing it as it comes: the agent's words a block at a time, a subagent's whole.

        A call of a server tool the provider runs shows as a call of the
        loop's own does, from its start to its answer. The agent's own reply
        is streamed in `streaming`, which a message to be read at once
        cancels (`arrived`); its words so far are then kept, and its
        reasoning and calls left out, since a part of either is nothing a
        provider takes back.

        Raises:
            ProviderError: The provider did not answer, or the reply stopped before it was over.
            Redirected: The person cut the agent's reply short with a message to be read at once.
        """
        main = actor.agent_id is None
        drafts: dict[int, list[str]] = {}
        served: list[str] = []
        ended: Ended | None = None
        message_id = ""
        written: dict[int, str] = {}
        kinds: dict[int, str] = {}
        rate = self.turn.config.agent_output_rate
        with anyio.CancelScope() as cut:
            if main:
                self.streaming = cut
            flight = self.flights[actor.agent_id] = Flight(
                input_cost(request, actor.last_input),
                request.model.price.output / 1_000_000,
                cut.cancel,
                request.effort,
                time.monotonic(),
            )
            try:
                async with aclosing(self.provider.stream(request)) as steps:
                    async for step in steps:
                        if isinstance(step, Opened):
                            kinds[step.index] = step.kind
                            if step.kind == "text":
                                flight.acts("", time.monotonic(), rate)
                        elif isinstance(step, Grew):
                            if kinds.get(step.index) == "thinking":
                                flight.thinks(step.text)
                            else:
                                flight.acts(step.text, time.monotonic(), rate)
                        elif isinstance(step, (Drafting, Called, ServerCalled)):
                            flight.acts(step.text if isinstance(step, Drafting) else "", time.monotonic(), rate)
                        if isinstance(step, Began):
                            message_id = step.message_id
                            if main:
                                self.blocks.begin(step.message_id)
                        elif isinstance(step, Opened):
                            if main:
                                self.blocks.open(step.index, step.kind)
                                if step.kind == "text":
                                    written[step.index] = ""
                            else:
                                drafts[step.index] = [step.kind, ""]
                        elif isinstance(step, Grew):
                            if main:
                                if step.index in written:
                                    written[step.index] += step.text
                                await self.blocks.grow(step.index, step.text)
                            elif step.index in drafts:
                                drafts[step.index][1] += step.text
                        elif isinstance(step, Closed):
                            if main:
                                await self.blocks.close(step.index)
                            elif step.index in drafts:
                                await self.spoke(actor, *drafts.pop(step.index))
                        elif isinstance(step, Drafting):
                            if main:
                                await self.blocks.drafting(step.index, step.text)
                        elif isinstance(step, ServerCalled):
                            built = BUILT_INS.get(step.tool)
                            served.append(step.id)
                            await self.start_call(
                                step.id,
                                step.tool,
                                built.title(step.arguments) if built else step.tool,
                                built.activity if built else "searching",
                                actor.agent_id,
                            )
                        elif isinstance(step, ServerAnswered):
                            if not step.ok:
                                await self.cards.doing(actor.agent_id, "confused", step.summary or "A search failed")
                            await self.end_call(step.id, step.ok, summary_of(step.summary))
                        elif isinstance(step, Ended):
                            ended = step
            finally:
                if main:
                    self.streaming = None
                self.flights.pop(actor.agent_id, None)
        if cut.cancelled_caught:
            await self.cut_short(actor)
            self.estimated(actor, flight)
            raise Redirected(
                {
                    "id": message_id or f"msg_{uuid.uuid4().hex}",
                    "role": "assistant",
                    "parts": [text_part(text) for _, text in sorted(written.items()) if text.strip()],
                    "model": request.model.id,
                },
                flight.why or "redirect",
            )
        if ended is None:
            raise ProviderError("network", "the reply stopped before it was over")
        if main:
            await self.blocks.settle()
        for index in sorted(drafts):
            await self.spoke(actor, *drafts[index])
        for call_id in served:
            await self.end_call(call_id, True, "Done")
        return ended

    def estimated(self, actor: Actor, flight: Flight) -> None:
        """Count a reply cut short, whose provider reports no usage, at the estimate it was watched by."""
        now, rate = time.monotonic(), self.turn.config.agent_output_rate
        tokens = int(flight.tokens(now, rate))
        self.cost += flight.cost(now, rate)
        self.output_tokens += tokens
        actor.tokens += tokens

    def spent_usd(self) -> float:
        return self.cost

    async def spoke(self, actor: Actor, kind: str, text: str) -> None:
        """Show a block a subagent wrote, whole and marked as its own, and have its card say what it is at."""
        if text.strip():
            await self.emit(kind, self.owned({"text": text}, actor.agent_id))
            await self.cards.doing(
                actor.agent_id,
                "thinking",
                "Thinking" if kind == "thinking" else text.strip().splitlines()[0],
            )

    async def cut_short(self, actor: Actor) -> None:
        """Close what a reply that failed partway left open: its blocks, with what was written, and its server calls."""
        if actor.agent_id is None:
            await self.blocks.settle()
        for call_id, agent_id in list(self.open.items()):
            if agent_id == actor.agent_id:
                await self.end_call(call_id, False, "Did not finish")

    async def spent(self, actor: Actor, model: Model, ended: Ended) -> None:
        """Count a reply toward the turn: its cost, its tokens, and a step of the actor that asked for it.

        A reply is priced at the prices of the model that wrote it, which is
        the one asked unless the provider answered with another of its own
        (a server-side fallback), and the turn's `usage` names that model.
        """
        usage = ended.usage
        named = ended.message.get("model") or model.id
        wrote = model if named == model.id else self.known(named) or model
        if wrote.id != model.id:
            self.turn.netted("fallback")
        read = self.count(wrote, usage)
        actor.requests += 1
        actor.tokens += read + usage.output_tokens
        actor.last_input = read
        if actor.agent_id is None:
            self.answered_by = named
        else:
            await self.cards.progress(actor.agent_id, round(time.monotonic() - actor.began, 1), actor.tokens)

    def count(self, model: Model, usage: Usage) -> int:
        """Add a request's cost and tokens to the turn's, and return the input tokens it read, of every kind."""
        self.cost += priced(model, usage)
        self.uncached_tokens += usage.input_tokens
        self.cache_read_tokens += usage.cache_read_tokens
        self.cache_write_tokens += usage.cache_write_tokens
        self.output_tokens += usage.output_tokens
        return usage.input_tokens + usage.cache_read_tokens + usage.cache_write_tokens

    # Compaction

    def outgrown(self, actor: Actor) -> bool:
        """Whether an actor's conversation is to be summarized before its next request: its last one read too much.

        Too much is more than the deployment's bound (`OwnSettings.context_tokens`)
        or than most of the model's context, whichever is less. A model whose
        provider compacts on its own side is left to it, at the same bound
        (`request`).
        """
        model = actor.model
        bound = self.settings.context_tokens
        if model.context > 0:
            bound = min(bound, COMPACT_SHARE * model.context)
        return "compaction" not in model.can and (actor.last_input or 0) > bound

    async def compact(self, actor: Actor) -> None:
        """Summarize an actor's conversation with its own model, keep the summary, and go on from it.

        The model is asked with no tools, for a summary of the conversation
        rendered as text (`history.rendered`), as much of its end as the
        model's context holds, since what is summarized has outgrown it.

        Raises:
            Unanswered: The model could not be asked for the summary, or wrote none.
        """
        model = actor.model
        conversation = rendered(actor.messages)
        room = max(20_000, int(model.context * COMPACT_SHARE * 3))
        if len(conversation) > room:
            conversation = "[The beginning of the conversation is left out.]\n\n" + conversation[-room:]
        request = Request(
            model=model,
            system=SUMMARY_SYSTEM,
            messages=[user([text_part(SUMMARY_ASK.format(conversation=conversation))])],
            effort="low",
            thinking=False,
        )
        tries = 0
        while True:
            try:
                ended = await self.attempt_quietly(request)
                break
            except ProviderError as error:
                tries += 1
                wait = self.backoff_seconds * 2 ** (tries - 1) if error.retry_after is None else error.retry_after
                if error.kind not in RETRIED or tries >= TRIES or wait > LONGEST_WAIT_SECONDS:
                    raise Unanswered(error.kind) from error
                self.turn.netted("retry")
                await anyio.sleep(wait)
        self.count(model, ended.usage)
        summary = words(ended.message["parts"]).strip()
        if not summary:
            raise Unanswered("context")
        loaded = [tool.name for tool in sorted(actor.tools, key=lambda tool: tool.late) if tool.late]
        actor.messages = await actor.conversation.compact(summary, model.id, loaded)
        actor.last_input = 0

    async def attempt_quietly(self, request: Request) -> Ended:
        """Stream one reply that the person is not shown: a summary of the conversation.

        Raises:
            ProviderError: The provider did not answer, or the reply stopped before it was over.
        """
        async with aclosing(self.provider.stream(request)) as steps:
            async for step in steps:
                if isinstance(step, Ended):
                    return step
        raise ProviderError("network", "the reply stopped before it was over")

    # A reply's calls

    def kind_of(self, call: ToolCallPart) -> str:
        """How a call runs beside its neighbors: `together` with others that may (`ToolSpec.together`), `agent` with other subagents, else `alone`."""
        name = call["name"]
        spec = self.judged.get(name)
        if name in (SKILL_TOOL, READ_TOOL) or (spec is not None and spec.together):
            return "together"
        return "agent" if name == SUBAGENT_TOOL else "alone"

    def groups(self, calls: list[ToolCallPart]) -> list[list[ToolCallPart]]:
        """A reply's calls in the groups that run together, in order: consecutive calls that may, consecutive subagents, the rest one by one."""
        grouped: list[tuple[str, list[ToolCallPart]]] = []
        for call in calls:
            kind = self.kind_of(call)
            if grouped and kind != "alone" and grouped[-1][0] == kind:
                grouped[-1][1].append(call)
            else:
                grouped.append((kind, [call]))
        return [group for _, group in grouped]

    async def answer(self, actor: Actor, reply: Message, calls: list[ToolCallPart]) -> bool:
        """Run a reply's calls, a group at a time, into `actor.answered`; and whether one of them ended the turn.

        A call after the one that ended the turn does not run, nor does one
        after the person stopped it, nor one of the agent's own once the
        person sent a message to be read at once (`cut_in`), as the SDK's
        program ends the calls of a reply for one.
        """
        calls = [self.resolved(call) for call in calls]
        for call in calls:
            if call["name"] == SUBAGENT_TOOL:
                self.cards.spawned(call["id"], reply["id"])
            self.link(reply["id"], actor.agent_id, call["id"], call["name"], call["arguments"])
        before = actor.tools
        ends = False
        for group in self.groups(calls):
            if ends:
                actor.answered.update({call["id"]: failure(call["id"], NOT_RUN_ENDED) for call in group})
                continue
            if self.turn.stopped.is_set():
                break
            if actor.agent_id is None and await self.cut_in():
                actor.answered.update({call["id"]: failure(call["id"], NOT_RUN_ASKED) for call in group})
                continue
            if self.kind_of(group[0]) == "agent":
                await self.delegate_all(actor, group)
            else:
                slots = anyio.Semaphore(CALLS_AT_ONCE)
                async with anyio.create_task_group() as tasks:
                    for call in group:
                        tasks.start_soon(self.settle, actor, call, slots)
            ends = any(call["id"] in actor.ending for call in group)
        # Calls that run at once load in whichever order they end; the next turn reads them in the calls' order
        actor.tools = before
        self.replay(actor, calls, actor.answered.values())
        return ends

    def resolved(self, call: ToolCallPart) -> ToolCallPart:
        """A call as the operation it runs (`merged.py`), which everything that judges and shows it reads.

        One that names no merged tool, or that is wrong as written, is as it
        was; the message it came in keeps what the model wrote either way.
        """
        name, arguments = call["name"], call["arguments"]
        if "raw" in call or name not in merged.MERGED or merged.problem(name, arguments, self.schemas):
            return call
        op, given = merged.operation(name, arguments)
        return {**call, "name": op, "arguments": given}

    def replay(self, actor: Actor, calls: Collection[ToolCallPart], answers: Collection[ToolResultPart]) -> None:
        """Load what some calls loaded, in the calls' order: each call's own tool, and what it uses where it did not fail."""
        failed = {answer["id"] for answer in answers if answer["is_error"]}
        for call in calls:
            self.bring(actor, [merged.offered(call["name"])])
            if call["id"] not in failed:
                self.bring(actor, self.uses(*merged.operation(call["name"], call["arguments"])))

    async def settle(self, actor: Actor, call: ToolCallPart, slots: anyio.Semaphore) -> None:
        """Run one call once the calls it builds on kept their files and one of its group's slots is free, and keep its result.

        A call that waits holds no slot, so those it waits for always have
        theirs. One that cannot run any more is answered with why and not
        shown (`BaseTurn.built_on`); a turn that is over answers for it
        itself (`not_run`).
        """
        kept = False
        try:
            lost = await self.built_on(call["id"])
            if lost is None:
                async with slots:
                    result = await self.call(actor, call)
                kept = not result["is_error"]
                actor.answered[call["id"]] = result
            elif not self.halted():
                actor.answered[call["id"]] = failure(call["id"], lost)
        finally:
            self.link_over(call["id"], kept)

    def invalid(self, actor: Actor, call: ToolCallPart) -> str | None:
        """What is wrong with a call's input, as the model is told it, or nothing: it was not JSON, or fails its schema."""
        if "raw" in call:
            return f"The input was not a JSON object, so the call did not run. It was: {call['raw'][:500]}"
        name = call["name"]
        if name in merged.MERGED and (wrong := merged.problem(name, call["arguments"], self.schemas)):
            return wrong
        validator = actor.validators.get(name)
        if validator is None:
            schema = self.schemas.get(name) or actor.offered[name].input_schema
            validator = actor.validators[name] = jsonschema.validators.validator_for(
                schema, default=jsonschema.Draft202012Validator
            )(schema)
        problems = [
            error.message + (f" (at {'/'.join(map(str, error.absolute_path))})" if error.absolute_path else "")
            for error in sorted(validator.iter_errors(call["arguments"]), key=lambda error: list(map(str, error.absolute_path)))
        ]
        return f"Input validation error: {'; '.join(problems)}" if problems else None

    async def shown(self, name: str, arguments: dict[str, Any]) -> tuple[str, str, str, int | None]:
        """How a call is shown: the name the page knows its tool by, its title, its activity, and how long it usually takes.

        A title is the agent's to give for its own tools; one it cannot give
        for the input the model wrote is the tool's name, since a call that
        is about to be refused for its input still shows. How long a call
        takes is the agent's to say too (`Host.expected_seconds`), and a
        call it cannot say it for shows without it.
        """
        if name == SKILL_TOOL:
            built = BUILT_INS["skill"]
            return "skill", built.title(arguments), built.activity, None
        if name == READ_TOOL:
            built = BUILT_INS["read"]
            return "read", built.title(arguments), built.activity, None
        if name == SEARCH_TOOL:
            built = BUILT_INS["tool_search"]
            return "tool_search", built.title(arguments), built.activity, None
        try:
            title = await anyio.to_thread.run_sync(self.host.title, self.turn, name, arguments)
        except Exception:
            traceback.print_exc()
            title = name
        try:
            expected = await anyio.to_thread.run_sync(self.host.expected_seconds, self.turn, name, arguments)
        except Exception:
            traceback.print_exc()
            expected = None
        return name, title, self.activities.get(name, "processing"), expected

    async def call(self, actor: Actor, call: ToolCallPart) -> ToolResultPart:
        """Run one call of an actor's that is not a subagent's job, with its start and end, and return its result.

        A call of a tool the actor was not offered is answered and not shown
        (one it was to search for is brought instead, since it named it right),
        as is a read of a path outside the skills; any other call shows from
        its start, and one whose input is wrong or the person did not approve
        ends there, failed. One of the agent's own that would end the turn
        while it owes the person the work is answered with why it did not run,
        and not shown either (`BaseTurn.withheld`).
        """
        name, arguments, call_id, agent_id = call["name"], call["arguments"], call["id"], actor.agent_id
        tool_name = merged.offered(name)
        if (tool_name not in actor.offered and not self.bring(actor, [tool_name])) or (
            name in merged.OFFERED and name not in self.schemas
        ):
            return failure(call_id, f"There is no tool {merged.said(name)}.")
        problem = self.invalid(actor, call)
        source = None
        if name == READ_TOOL and problem is None:
            source = located(str(arguments["file_path"]), actor.skills, actor.skill)
            if source is None:
                return failure(call_id, READ_REFUSED)
        if agent_id is None and problem is None:
            held = await self.withheld(self.judged.get(name), arguments, actor.requests)
            if held is not None:
                return failure(call_id, held)
        tool, title, activity, expected = await self.shown(name, arguments)
        await self.start_call(call_id, tool, title, activity, agent_id, expected)
        if problem is not None:
            await self.cards.doing(agent_id, "confused", problem)
            await self.end_call(call_id, False, summary_of(problem))
            return failure(call_id, problem)
        if name == SEARCH_TOOL:
            return await self.search(actor, call_id, arguments)
        if name == SKILL_TOOL:
            return await self.open_skill(actor, call_id, arguments["skill"])
        if source is not None:
            return await self.read(actor, call_id, source, arguments)
        if name not in self.unasked:
            allowed, told = await anyio.to_thread.run_sync(self.host.approved, self.turn, name, arguments, agent_id)
            if not allowed:
                await self.end_call(call_id, False, "Not approved")
                return failure(call_id, told)
        outcome = await anyio.to_thread.run_sync(self.host.run_tool, self.turn, name, arguments, call_id, agent_id)
        # The tool wrote its own `tool_end`
        self.open.pop(call_id, None)
        if not outcome.ok:
            await self.cards.doing(agent_id, "confused", outcome.summary)
        if outcome.ends_turn and agent_id is None:
            actor.ending.add(call_id)
        content = result_parts(outcome.content)
        if outcome.ok and (loaded := self.load(actor, name, arguments)):
            content = [*content, text_part(loaded)]
        return {"type": "tool_result", "id": call_id, "content": content, "is_error": not outcome.ok}

    def bring(self, actor: Actor, names: list[str]) -> list[str]:
        """Load tools of the shelf for the agent's requests from the next on, and return those of `names` that are on it.

        Where the provider holds definitions back itself, its requests name
        every tool already. Elsewhere the definitions go after those the
        agent has, each loading after the ones before it, so a request begins
        as the one before it did as far as it can. A subagent has every tool
        of its definition already.
        """
        if actor.agent_id is not None:
            return []
        there = [name for name in names if name in self.searched]
        new = [name for name in dict.fromkeys(there) if name not in actor.offered]
        if new:
            late = 1 + max((tool.late for tool in actor.tools), default=0)
            actor.tools = actor.tools + [
                replace(tool, late=late + place) for place, tool in enumerate(definitions(self.job, new, (), spawns=False))
            ]
        self.had.update(there)
        return there

    def uses(self, name: str, arguments: Mapping[str, Any]) -> list[str]:
        """The tools a call loads: what a search finds, or what a skill or an app uses (`toolbox.brings`)."""
        if name != SEARCH_TOOL:
            return list(toolbox.brings(name, arguments))
        shelf = [self.specs[tool] for tool in self.searched]
        most = arguments.get("max_results")
        found = tool_search.find(str(arguments.get("query", "")), shelf, most if isinstance(most, int) else tool_search.FOUND)
        return [spec.name for spec in found]

    def load(self, actor: Actor, name: str, arguments: Mapping[str, Any]) -> str:
        """Load what a skill or an app uses as it is opened, and return what the call's result says of it.

        Where the provider holds definitions back, they are written out in the
        result (`toolbox.written`), since the model has not seen them.
        """
        if actor.agent_id is not None:
            return ""
        wanted = toolbox.loaded(self.searched, toolbox.brings(name, arguments), self.had)
        if not wanted:
            return ""
        self.bring(actor, wanted)
        if not self.defers:
            return f"Loaded for you, to call from your next step: {', '.join(wanted)}."
        return "\n\n".join(toolbox.written(
            (tool, self.specs[tool].description, self.specs[tool].input_schema) for tool in wanted
        ))

    async def search(self, actor: Actor, call_id: str, arguments: dict[str, Any]) -> ToolResultPart:
        """Find tools by what they do or by name (`tool_search.find`) and load them (`bring`)."""
        there = self.bring(actor, self.uses(SEARCH_TOOL, arguments))
        said = (
            f"Within reach from your next step: {', '.join(there)}." if there
            else "No tool of yours is near that. Search in other words, or by name."
        )
        await self.end_call(call_id, True, summary_of(said))
        result: ToolResultPart = {"type": "tool_result", "id": call_id, "content": [text_part(said)], "is_error": False}
        if self.defers and there:
            result["references"] = there
        return result

    async def open_skill(self, actor: Actor, call_id: str, name: str) -> ToolResultPart:
        """Open a skill: its text and its base directory, which the actor's relative reads are taken from from now on.

        The text is the skill's body as the loader read it (`Skill.body`),
        without the comment it opens with: for a vendored skill, its
        overlay's text and then upstream's.
        """
        body = prose(self.offered[name].body)
        actor.skill = name
        said = f"Base directory for this skill: {SKILLS_ROOT}/{name}\n\n{body}"
        if still_open(actor.messages, said, SKILL_TOOL, lambda given: given.get("skill") == name):
            said = GUIDE_OPEN.format(name=name)
        await self.end_call(call_id, True, summary_of(said))
        content = [text_part(said)]
        if loaded := self.load(actor, SKILL_TOOL, {"skill": name}):
            content.append(text_part(loaded))
        return {"type": "tool_result", "id": call_id, "content": content, "is_error": False}

    async def read(self, actor: Actor, call_id: str, source: Path, arguments: dict[str, Any]) -> ToolResultPart:
        """Read a file of a skill that `located` found, a part at a time as the call asks."""
        ok, said = await anyio.to_thread.run_sync(
            read_lines, source, int(arguments.get("offset", 1)), int(arguments.get("limit", READ_LINES))
        )
        if ok and still_open(actor.messages, said, READ_TOOL, lambda given: Path(str(given.get("file_path", ""))).name == source.name):
            said = GUIDE_OPEN.format(name=arguments["file_path"])
        if not ok:
            await self.cards.doing(actor.agent_id, "confused", said)
        await self.end_call(call_id, ok, summary_of(said))
        return {"type": "tool_result", "id": call_id, "content": [text_part(said)], "is_error": not ok}

    # Subagents

    async def delegate_all(self, parent: Actor, group: list[ToolCallPart]) -> None:
        """Start the subagents of consecutive `Agent` calls together, every card shown before any of them works."""
        started: list[tuple[ToolCallPart, Subagent, str]] = []
        for call in group:
            if SUBAGENT_TOOL not in parent.offered:
                parent.answered[call["id"]] = failure(call["id"], f"There is no tool {SUBAGENT_TOOL}.")
                continue
            problem = self.invalid(parent, call)
            if problem is not None:
                parent.answered[call["id"]] = failure(call["id"], problem)
                continue
            arguments = call["arguments"]
            subagent = self.subagents[arguments["subagent_type"]]
            agent_id = uuid.uuid4().hex[:17]
            await self.cards.start(call["id"], agent_id, subagent.name, arguments["description"])
            started.append((call, subagent, agent_id))
        async with anyio.create_task_group() as tasks:
            for call, subagent, agent_id in started:
                tasks.start_soon(self.delegate, parent, call, subagent, agent_id)

    async def delegate(self, parent: Actor, call: ToolCallPart, subagent: Subagent, agent_id: str) -> None:
        """Run one subagent's job to its report, which is the call's result, and close its card with what it took.

        An error of Moody's side inside the subagent ends the subagent, not
        the turn: the agent is told it did not finish, and goes on.
        """
        began, tokens = time.monotonic(), 0
        try:
            skills = {name: self.skills[name] for name in subagent.skills if name in self.skills}
            actor = Actor(
                agent_id=agent_id,
                system=subagent.prompt,
                model=self.tier(self.settings.model, subagent.tier),
                tools=definitions(self.job, subagent.tools, skills, spawns=False),
                server_tools=frozenset(tool for tool in SERVER_TOOLS if tool in subagent.tools),
                skills=skills,
                conversation=History(parent.conversation.store, parent.conversation.session, f"agents/{agent_id}"),
            )
            await self.keep(actor, [user([text_part(call["arguments"]["prompt"])])])
            report, finished = await self.cycle(actor)
            tokens = actor.tokens
        except Exception:
            traceback.print_exc()
            report, finished = SUBAGENT_BROKE, False
        stopped = self.turn.stopped.is_set()
        await self.cards.end(
            agent_id,
            "completed" if finished else "stopped" if stopped else "failed",
            round(time.monotonic() - began, 1),
            tokens,
        )
        parent.answered[call["id"]] = {
            "type": "tool_result",
            "id": call["id"],
            "content": [text_part(report or NO_REPORT)],
            "is_error": not finished,
        }
