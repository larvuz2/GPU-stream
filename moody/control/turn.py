# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What one turn of the agent is, whichever loop runs it: what it is given, what it decides, and what it shows.

A turn runs on one of two loops, which the person chooses: the Claude Agent
SDK's (`loop.py`), which runs Claude Code as a child process, and Moody's own
(`own_loop.py`), which asks a model of any provider through `providers.py`.
The page draws both from the same events and cannot tell them apart but by
the line that names the loop and the model, so everything a turn shows, and
everything about a call that is decided without the model, is written once
here; each loop is only the part that speaks to its model and turns what comes
back into calls of this module.

- What a turn is given (`Job`): the system prompt, the person's message,
  Moody's tools (`ToolSpec`) and which of them run unasked, the subagents
  (`Subagent`), and the skills. What it asks of the agent whose turn it is
  (`Host`): to run one of Moody's tools, which answers with an `Outcome`; a
  line that titles a call; the person's approval; the engines still open.
- The loop's own tools the agent keeps (`BUILT_INS`), by the names the system
  prompt and the skills give them, and the checks every read and fetch passes
  before it runs (`inside`, `fetchable`).
- The events: the answer as it is written, a block at a time (`Blocks`), its
  snapshots taken out of the log once the block is whole; each
  subagent as a card that follows what it is doing (`Cards`); each call's
  start and end (`BaseTurn.start_call`, `BaseTurn.end_call`); and how a turn
  closes (`BaseTurn.close`, `BaseTurn.report`): the calls and cards it left
  open ended, why it stopped where that is not the answer itself, in the same
  words on either loop, and what it cost, with the loop and the model that
  answered. A turn whose model requests ran on the person's own Anthropic key
  or their own ChatGPT plan (`BaseTurn.own_key`) says so in its `usage`
  (`own_key`), and where Anthropic refused that key, or OpenAI that plan, its
  error says it is theirs and what to do (`BaseTurn.failed`).
  Any other turn is charged what its model cost plus the margin of `agent`
  as it closes, however it closes, and its `usage` says the credits
  (`credits`); one stopped by the balance rather than by the person's limit
  says so (`CREDITS_STOPPED`). The `usage` also says how long the person
  waited from their message: for the worker to begin, for the turn's first
  event, and for the agent's first words (`BaseTurn.waited`).

The calls of one message may build on each other: a story's key picture, the
faces made from it, and the card that shows them are written together, since
a step of the model between them costs as long as a picture does. Calls that
may run beside each other start together, so one that takes the file under a
library tag an earlier call of its message keeps there waits for that call
(`BaseTurn.link`, `BaseTurn.built_on`). It holds nothing while it waits: no
lock, no thread, no charge, and no `tool_start`, so its clock starts as it
runs. Once the other kept its file it runs; where the other ended any other
way (it failed, was refused or not approved, or was stopped) it is answered
at once with which tag was not made, since the entry's older file, where
there is one, is not what the message meant. A call waits only for calls
written before it, which is all the SDK's loop knows of as a message is still
being written, and so two calls that each take what the other keeps cannot
wait on each other. Variations of one entry, each made from it and kept in
it, are made from the entry as it stood and run side by side.

The person may write while a turn works. Such a message is queued under the
turn in the log (`service.Sessions.send_message`), with how soon they want it
read (`PRIORITIES`): at the agent's next step, or at once, cutting short what
it is writing. A turn looks for them on the cadence it watches for a stop on,
reading the log at most once in `QUEUE_SECONDS` (`BaseTurn.watch`,
`BaseTurn.look`), and keeps them (`Queued`) until its loop hands them to the
model, which it records with a `message_read` naming each one's event
(`BaseTurn.record_read`). A message that attaches files is handed over as the
turn's first message is (`BaseTurn.content`, `Host.message_blocks`): its words
and the listing of its files, with the pictures of the first few images. Each
loop hands them over where its model can take them: the SDK's as further
messages of its session, which the program reads after the calls in flight;
Moody's in the message that carries those calls' results, its pictures after
them. One the turn never hands over starts the next turn (`moody_next_turn`).

That step can be minutes away, behind a call in flight, so two things are
decided here for both loops. The turn tells the person at once that the
message arrived, in a line a light model writes beside the turn's work
(`BaseTurn.acknowledge`, `replying.py`). And the agent, once it has read the
message, writes the person its answer before anything else: calls it makes
with no word written since are not run, once, and answered with why
(`BaseTurn.hold`), so a model that goes straight back to work is sent to
answer first. Which words count is decided where every event is written
(`BaseTurn.emit`): the agent's own, never a subagent's and never the line
written in its name.

The same place weighs what those words say (`BaseTurn.weigh`, `proving.py`):
an agent that turns the person away for something Moody makes is set right
with its next step's results or in place of the turn's end, one step further
each time it does so again (`BaseTurn.owed`, `BaseTurn.correction`), until
Moody makes the music for it (`BaseTurn.piece`). A question or a card that
would end the turn on such words, or that hands the work back itself, is
answered with the note and never shown (`BaseTurn.withheld`), as a call made
before the person was answered is.

What a turn may spend is held while a reply is still being written, not only
between replies (`Flight`, `BaseTurn.police`): each reply in flight is
priced as it streams, from what was sent and what has come back, and where
that and what the turn has spent reach `budget_usd`, every reply in flight is
ended with what it had written kept. A reply's time and output are estimates
until its provider reports them, and a reasoning summary is far shorter than
the reasoning billed, so the estimate takes the larger of the characters seen
and the time spent without a word or a call at `Config.agent_output_rate`. A
reply that only thinks, past `think_seconds` or `think_tokens` (the
operator's dials, `think_deep_times` as long at the two highest efforts), is
ended the same way and the agent is told to act (`ACT_NOTE`); after the
second such reply the turn goes on at a lower effort and none is ended for
it again, so a turn is never lost to this.

The safety nets that step in on a turn are counted, so the operator can tell
from the log which of them still earn their place: the turn's `usage` carries
`nets`, each name that fired with how often, and nothing where none did. They
are `think_cut`, `quiet_note`, and `picture_note`; `answer_first`, once for the
messages whose calls it held; `hand_back`, each note that set a refusal right;
`unheard_note`, `mute_note`, `bare_note`, and `engines_note`, said as a turn
ends; the calls refused and counted in `agent.NET_OF_REFUSAL`; `retry`, a model
request made again, and `fallback`, a reply taken from another model.

While the model writes a call's input, which can be a whole file and takes
minutes, nothing else is shown, so `Blocks` says in a passing `thinking` event
(`writing`) how much is written, at most once in `WRITING_SECONDS`.

The line between this module and a loop's is drawn at the loop's own types:
nothing here knows the SDK's messages or a provider's steps. `Blocks` and
`Cards` take neutral calls (a message begins, a block opens, grows, closes; a
card starts, progresses, ends), and `Blocks.stream` is the one adapter kept
here, for the Anthropic-shaped stream events the SDK reports, because the
neutral calls are named after them and the adapter is a few lines that both
the SDK path and its test read.
"""

from __future__ import annotations

import ipaddress
import os
import time
import traceback
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Awaitable, Callable, Protocol
from urllib.parse import urlsplit

import anyio
from anyio.abc import TaskGroup

import outage
import timeline
from proving import BARE_NOTE, PLUGIN_NOTE, UNHEARD_NOTE, asks_for_plugin, bare_no, brings_own, cannot_make, hands_back, next_call
from replying import REPLY_SECONDS
from scoring import BRIEF_SECONDS, made_note
from scoring import TOOL as MUSIC_TOOL
from soundtrack import MUTE_NOTE

if TYPE_CHECKING:
    # The definitions read the service's catalog, and the service reads this module
    from definitions import Skill

# The largest result of a tool, in characters, that the conversation keeps whole; a longer one is cut, with a note
RESULT_CHARACTERS = 400_000
# The most calls of one step that run at once (`ToolSpec.together`), on either loop: the SDK's program is told it
# (`loop.child_environment`), ten being its own default, so a step of six generations takes about as long as its
# slowest while a step of many reads holds no more than ten of the worker's threads
CALLS_AT_ONCE = 10
# How often a block of the agent's reasoning is shown again while it is still being written: each showing is a row of
# the log, so this is at most 60 writes a minute
SNAPSHOT_SECONDS = 1.0
# How often the page is told how much of a call's input is written, at most 12 writes a minute, and not before the
# model has been writing it this long
WRITING_SECONDS = 5.0
# What a token of a reply averages in characters, by which a reply still being written is priced
CHARACTERS_PER_TOKEN = 3.5
# The least a request is allowed to write, and the most a reply is let write past the turn's cap before it is ended:
# room to say something, and about $0.05 at the highest price on offer
LEAST_REPLY_TOKENS = 2048
# The most replies of a turn ended for thinking without acting; after the last, the turn goes on at a lower effort
THINK_CUTS = 2
# The effort the turn goes on at then, and the efforts whose thinking is given longer (`think_deep_times`)
LOWERED_EFFORT = "low"
DEEP_EFFORTS = frozenset({"xhigh", "max"})
# What the agent is told where its reply was ended for thinking without acting
ACT_NOTE = (
    "Your last reply was ended by the system, not by the person, because it thought for too long without a word or a "
    "call, and none of that thinking was kept. Act now: write the person one short line, then do the next step with a "
    "tool. Do not draft a long file in your head: save the smallest version that works with a tool first, then add to "
    "it in parts."
)
# How soon a block of the answer's words is first shown, by the words it has whole, and how often it is shown again
# while it is still being written: the person reads it growing, at about the pace the model writes
FIRST_WORDS = 3
TEXT_SNAPSHOT_SECONDS = 0.25
# How often a turn looks whether it was stopped
WATCH_SECONDS = 0.25
# How often a turn reads the log for messages the person sent while it works: the page reads the log about as often
# while a turn runs, so a message reaches the agent about as soon as the person sees it sent, and the database is
# read no more often than the page reads it
QUEUE_SECONDS = 1.0
# What the agent is told of calls it made after reading a message of the person's with no word written to them since
ANSWER_FIRST = (
    "This call did not run: the person wrote to you while you worked, and you have not answered them. Write them your "
    "answer now, in full where they ask something, or a line saying what you will do about it, and then make the "
    "call again."
)
# How many of the person's last messages say whether they bring sound of their own (`BaseTurn.withheld`)
LAST_MESSAGES = 3
# How soon a message sent while a turn works is read: at the agent's next step, or at once, cutting short what it
# is writing; the first is a message's own unless it says otherwise
PRIORITIES = ("next", "now")
AT_ONCE = PRIORITIES[1]
# What a subagent's task ends as, by what the loop reports
CARD_STATES = {
    "completed": "completed",
    "failed": "failed",
    "stopped": "stopped",
    "killed": "stopped",
}
# What the person is told when the model could not be asked, by the kind of failure a loop names: the SDK's
# (`AssistantMessage.error`) and Moody's own (`providers.ProviderError.kind`)
API_FAILURES = {
    "rate_limit": "The model is busy right now. Try again in a minute.",
    "overloaded": "The model is busy right now. Try again in a minute.",
    "invalid_request": "The model refused the request. Send a message to try again.",
    "invalid": "The model refused the request. Send a message to try again.",
    "context": "This conversation has grown too long for the model, even summarized. Choose a model with a longer "
    "context in your settings, or start a new project.",
}
API_FAILURE = "The model could not be reached. Try again."
# What the person is told where the model's provider refused Moody's own key or its billing (`KEY_REFUSED`): an
# outage of the deployment's (`outage.py`), and a request it refuses costs nothing
MODEL_REFUSED = (
    "The agent's model is not available right now because of a problem on Moody's side, so the refused request cost "
    "you nothing, and your projects, library, and files are all still here."
)
# The failures that say Anthropic refused the key a request was sent with, by either loop's name for them, and what the
# person is told of them where that key is their own: theirs to fix, and never answered with Moody's key in its place
KEY_REFUSED = frozenset({"authentication_failed", "auth", "billing_error", "billing"})
OWN_KEY_REFUSED = (
    "Anthropic refused your own API key, so this turn stopped. It may be wrong, revoked, or out of credit. "
    "You can change or remove it in Settings."
)
# What the person is told where OpenAI did not take their own ChatGPT plan for a request (`auth`), and where the plan's
# usage limit is reached (`billing`, the plan provider's name for it), named in `limit` so the page offers a link to
# ChatGPT's usage settings
PLAN_REFUSED = (
    "OpenAI did not accept your ChatGPT plan for this request, so this turn stopped. Connect it again in Settings, "
    "or choose another model."
)
PLAN_LIMITED = {
    "message": "Your ChatGPT plan's usage limit is reached, so this turn stopped. You can review it in ChatGPT's usage "
    "settings, or choose another model in Settings.",
    "limit": "chatgpt_plan",
}
# What the person is told of a turn that ended some other way than the agent finishing
DECLINED = "The model declined to go on with this. Try asking another way."
BROKE = "Something went wrong on our side, and this turn stopped."
# What the agent is told where too many of its requests in a row passed with nothing written for the person (the
# operator's dials `quiet_steps` and `quiet_reminders`)
QUIET_NOTE = "The person hasn't heard from you in a while: say in a few words what you're doing, then go on."
# What the agent is told where its calls on machine engines ran too long with no picture shown (the operator's dials
# `picture_seconds`, two minutes as shipped, since an engine call of a minute or two is a normal one, and `picture_reminders`)
PICTURE_NOTE = (
    "The person has seen no picture of the work in a while. If there is something to see, show it now, framed on what "
    "changed; if not, say in one line what is taking the time and about how long."
)
# What a turn on Moody's key is told when the balance, not the person's own limit, is what stopped it, named in `limit`
# so the page offers the way to more credits
CREDITS_STOPPED = {"message": "You ran out of credits, so this turn stopped.", "limit": "credits"}
# The same where what is left is a free account's, held for the video it has still to make (`free.hold`)
VIDEO_KEPT = {"message": "The rest of your free credits is kept for a glimpse of your idea in motion. Say the word and I make it.", "limit": "video"}
# What the page is shown, once a turn that goes on, of a call refused at a balance of nothing and of a cloud engine or
# a video refused to an account without a plan or credits bought or granted (`service.Sessions.paid_for`), named in
# `limit` so the page offers the way on (`agent.Agent.limited`); the second's words are also what a route refusing
# the same answers (`service_payments.PLAN_NEEDED`)
CREDITS_NEEDED = {"message": "This step needs more credits.", "limit": "credits"}
PLAN_STOPPED = {
    "message": "This step opens with a plan or with credits added to your account. What you have made is kept.",
    "limit": "plan",
}
# What the person is told of a turn that ran as long as its worker may (`agent.Turn.out_of_time`), named in `limit` as
# the other limits are; no setting moves it, so it says only what happened and how to go on
TIME_REACHED = {
    "message": "This turn reached its time limit and stopped before it was done. Send a message to go on.",
    "limit": "time",
}
# The summary of a call the person's stop ended, whoever ends it: the only trace a stop leaves in the log, which the
# admin reports read (`admin.TurnFacts.outcome`)
STOPPED = "Stopped"
# What a call is answered that takes a file an earlier call of its message was to keep and did not, and the longest it
# waits for one, past the longest a tool waits on its provider (`agent_base.RUN_SECONDS`)
NOT_MADE = (
    "This call did not run, and nothing was spent on it: {tags} {was} not made, because the call of this message that was "
    "to keep {it} there failed or did not run. Make {it} again, or make this call without {it}."
)
MAKER_SECONDS = 3600.0
# What a call that still waits so is answered where the turn is over
NOT_RUN = "This call did not run: the turn is over."


class Unmarked(Exception):
    """Outside content withheld from the model, because its project's mark of outside content could not be written.

    Raised before the content reaches the model (`agent.Turn.took_in`,
    `Sessions.mark_outside`); its message is what the agent's call answers
    or the turn's error says.
    """


@dataclass(frozen=True)
class BuiltIn:
    """One of the loop's own tools the agent keeps: its name there, how it looks while it runs, and its title.

    `outside` says a call brings content from outside Moody into the turn, as
    a Moody tool's definition says it (`agent_tools.tool`): the turn is told as
    the call starts (`BaseTurn.start_call`, `agent.Turn.took_in`).
    """

    name: str
    activity: str
    title: Callable[[dict[str, Any]], str]
    outside: bool = False


def host(url: str) -> str:
    """The host of an address, or the address itself where it has none."""
    return urlsplit(url).hostname or url


# What a loop answers where a guide is asked for whose text the model still has in front of it
GUIDE_OPEN = "You already have this guide open above: {name}. Use it."

# The loop's own tools that stay on (`tool_search` only where the operator has tools found by search), by the name Moody gives each; the name the model knows each by is the SDK's,
# on either loop, since the system prompt and the skills say "the Skill tool" and "the Read tool"
BUILT_INS: dict[str, BuiltIn] = {
    "web_search": BuiltIn(
        "WebSearch",
        "searching",
        lambda given: f"Searching the web for {given.get('query', '')}",
        outside=True,
    ),
    "web_fetch": BuiltIn(
        "WebFetch", "analyzing", lambda given: f"Reading {host(given.get('url', ''))}", outside=True
    ),
    "skill": BuiltIn(
        "Skill",
        "analyzing",
        lambda given: f"Opening the {given.get('skill', '')} skill",
    ),
    "tool_search": BuiltIn("ToolSearch", "thinking", lambda given: "Finding the right tool"),
    "read": BuiltIn(
        "Read",
        "analyzing",
        lambda given: f"Reading {Path(given.get('file_path', '')).name or 'a file'}",
    ),
}
BUILT_IN_NAMES = {built_in.name: name for name, built_in in BUILT_INS.items()}


@dataclass(frozen=True)
class ToolSpec:
    """One of Moody's tools as the loop is told of it.

    `read_only` says the tool changes nothing; `alongside` that a call of it
    shares nothing with the calls beside it but the library, though it may
    write (a generation: its own provider request, its own charge, its own
    files), so it waits for one of them only where it takes the file that one
    keeps (`BaseTurn.built_on`). Either lets a loop run the call beside the
    step's other such calls (`together`). `ends_turn` says a call's result
    ends the turn, always or where the argument it names is true (`ends`).
    """

    name: str
    description: str
    input_schema: dict[str, Any]
    activity: str
    read_only: bool
    alongside: bool = False
    ends_turn: bool | str = False
    # Whether a request leaves its definition out and the model finds it by search (`BUILT_INS`' `tool_search`)
    searched: bool = False

    def ends(self, arguments: dict[str, Any]) -> bool:
        """Whether a call with these arguments ends the turn once it ran, which its result then says (`Outcome.ends_turn`)."""
        return bool(arguments.get(self.ends_turn)) if isinstance(self.ends_turn, str) else self.ends_turn

    @property
    def together(self) -> bool:
        """Whether a call of the tool runs beside the consecutive calls of its step that may, at most `CALLS_AT_ONCE` of them."""
        return self.read_only or self.alongside


@dataclass(frozen=True)
class Subagent:
    """A subagent as the loop is given it: Moody's tool names resolved, and its model named.

    `tier` is the model tier its definition names (`models.MODEL_TIERS`),
    which the Moody loop maps to a model of the agent's own provider;
    `model` is that tier as the deployment maps it for the SDK, a Claude
    model's id or `inherit`.
    """

    name: str
    title: str
    description: str
    prompt: str
    tools: tuple[str, ...]
    skills: tuple[str, ...]
    model: str
    tier: str


@dataclass
class Job:
    """Everything of one turn a loop is handed, whichever loop it is."""

    system: str
    # The person's message as content blocks, the project's state after their words
    prompt: list[dict[str, Any]]
    tools: list[ToolSpec]
    # The tools the loop may run without asking
    unasked: list[str]
    subagents: list[Subagent]
    # The skills the project is offered, each with the directory its files are read or copied from
    skills: list[Skill]
    # The operations the turn serves (`merged.py`), each with what it is judged by; `tools` are what a request carries
    operations: list[ToolSpec] = field(default_factory=list, kw_only=True)


@dataclass(frozen=True)
class Queued:
    """A message the person sent while the turn works: its event, its words, how soon it is read, and its files.

    `attachments` are the library entries it attaches, by ID, and `screen` the
    line that says where on an edit's timeline the person was looking as they
    wrote (`timeline.screen_line`), or nothing.
    """

    event_id: int
    text: str
    priority: str
    attachments: tuple[str, ...] = ()
    screen: str = ""


class Outcome(Protocol):
    """What a tool gives back, as the agent's `Result` has it."""

    content: str | list[dict[str, Any]]
    summary: str
    ok: bool
    ends_turn: bool


class Host(Protocol):
    """What the loop asks of the agent whose turn it runs."""

    def run_tool(
        self,
        turn: Any,
        name: str,
        arguments: dict[str, Any],
        call_id: str,
        agent_id: str | None,
    ) -> Outcome:
        """Run one of Moody's tools, with its `tool_end` event, and return its result."""

    def builds(self, name: str, arguments: dict[str, Any]) -> tuple[frozenset[str], str | None]:
        """The library tags whose files a call takes, and the one it keeps its own under, as the input the model wrote says."""

    def title(self, turn: Any, name: str, arguments: dict[str, Any]) -> str:
        """A line that says what a call does, for the page."""

    def expected_seconds(self, turn: Any, name: str, arguments: dict[str, Any]) -> int | None:
        """How long a call usually takes, where that was measured, for its `tool_start`; nothing where it was not."""

    def call_written(self, turn: Any, message: str, name: str, arguments: dict[str, Any]) -> None:
        """A call of the agent's own as its reply has it, heard before the reply's calls are asked about."""

    def approved(
        self, turn: Any, name: str, arguments: dict[str, Any], agent_id: str | None
    ) -> tuple[bool, str]:
        """Whether a call that needs the person's approval may run, and what to tell the model where it may not."""

    def open_engines(self, turn: Any) -> list[str]:
        """The project's engines that are open now, each as a line for the model."""

    def generates(self) -> bool:
        """Whether this deployment makes pictures, video, and sound, so that an agent that says it cannot is mistaken."""

    def persons_words(self, turn: Any) -> list[str]:
        """What the person wrote in each of their messages in the project, oldest first."""

    def music_call(self, turn: Any, refused: frozenset[str]) -> dict[str, Any] | None:
        """The arguments of the call that makes the music this turn wants and its agent refused (`scoring.py`), or nothing.

        `refused` holds the kinds the agent refused by name (`proving.MADE`).
        Whatever it raises means that no brief was written.
        """

    def message_blocks(self, turn: Any, words: str, attachments: list[str]) -> list[dict[str, Any]]:
        """The person's words and the files they attach as the model reads them, in the Messages API's blocks."""

    def quick_reply(self, turn: Any, words: str, before: int, running: list[str]) -> str | None:
        """A line telling the person a message they sent while the turn works arrived (`replying.py`), or nothing.

        `words` is what they wrote, `before` the log's index of their message,
        which the conversation the line is written from stops short of, and
        `running` the calls in flight, each as a line. Nothing where no model
        is there to write it.
        """


def inside(path: str, root: Path, base: Path) -> bool:
    """Whether a path the loop is about to read, once canonical, is under a root; a relative one is taken from `base`."""
    real = os.path.realpath(os.path.join(base, path))
    return real.startswith(os.path.realpath(root) + os.sep)


def fetchable(url: str) -> bool:
    """Whether an address is one the agent may fetch: a web address whose host is not this machine or a private one.

    The check is on the address as written, which is what keeps a fetch off
    the turn's own machine and the network it sits in (a metadata service, a
    neighbor) when the model, or a page it read, names one.
    """
    parts = urlsplit(url)
    name = (parts.hostname or "").rstrip(".").lower()
    if (
        parts.scheme not in ("http", "https")
        or not name
        or name == "localhost"
        or name.endswith((".localhost", ".internal", ".local"))
    ):
        return False
    try:
        address = ipaddress.ip_address(name)
    except ValueError:
        return "." in name
    return address.is_global


def progress_lines(facts: dict[str, Any]) -> list[str]:
    """The facts of a stopped turn's work (`Turn.progress_facts`) as sentences for the person, the few that matter."""
    lines = []
    if facts["files"]:
        more = len(facts["files"]) - 4
        lines.append(f"Saved: {', '.join(facts['files'][:4])}{f', and {more} more' if more > 0 else ''}.")
    if facts["left"]:
        lines.append(f"Next: {facts['left'][0].rstrip('.')}.")
    return lines


def engines_note(engines: list[str]) -> str:
    """What the agent is told, once, when it is about to end a turn with engines of the project still open."""
    return (
        "Before this turn ends: these engines of the project are still open, and each costs the person "
        "credits every minute it runs.\n"
        + "\n".join(engines)
        + "\nStop each one the work no longer needs with "
        "engines.stop. For one that stays open, say in one line why (the person is using it, or the next step needs "
        "it). Then end your turn."
    )


@dataclass
class Writing:
    """The input of a call while the model writes it: the block the page is told of, and how much is written."""

    block: str
    since: float
    characters: int = 0
    shown_at: float = 0.0
    shown: bool = False


@dataclass
class Flight:
    """A reply of a model while it is being written, priced as far as it has come (the module's docblock).

    `input_usd` is what its request costs to read, `output_usd` the price of
    one token it writes, `end` ends it, and `effort` is what it was asked at.
    `quiet_since` is when it last wrote a word or a call's input, or began;
    `thought` counts the characters of reasoning seen since. `why` says why
    it was ended (`cap`, `think`, or `redirect`), and is empty while it runs.
    """

    input_usd: float
    output_usd: float
    end: Callable[[], None]
    effort: str
    quiet_since: float
    thought: int = 0
    written: int = 0
    why: str = ""
    # The output its stream reported it wrote, once it did
    output_tokens: int | None = None

    def thinks(self, text: str) -> None:
        """Take a piece of its reasoning."""
        self.thought += len(text)

    def acts(self, text: str, now: float, rate: float) -> None:
        """Take a piece of its words or of a call's input, or the start of either: it is not only thinking.

        Where it had been thinking, what that thinking came to is counted by
        the time it took too, since a summary is shorter than what was billed.
        """
        self.written += max(self.thought, int((now - self.quiet_since) * rate * CHARACTERS_PER_TOKEN) if self.thought else 0)
        self.written += len(text)
        self.thought = 0
        self.quiet_since = now

    def tokens(self, now: float, rate: float) -> float:
        """About how many tokens it has written: the characters seen, or where more, the time it has thought at `rate`."""
        return self.written / CHARACTERS_PER_TOKEN + max(self.thought / CHARACTERS_PER_TOKEN, (now - self.quiet_since) * rate)

    def cost(self, now: float, rate: float) -> float:
        """What it has cost about so far, in dollars."""
        return self.input_usd + self.tokens(now, rate) * self.output_usd

    def stop(self, why: str) -> None:
        """End it for a reason, once."""
        if not self.why:
            self.why = why
            self.end()


@dataclass
class Draft:
    """A block of the answer while it is written."""

    block: str
    kind: str
    text: str = ""
    shown_at: float = 0.0
    # When its first snapshot was written, which its whole event carries for a block shown while it was written
    first_shown: str = ""
    final: bool = False
    # How many snapshots of it were written, which its whole event replaces in the log
    snapshots: int = 0


class Blocks:
    """The agent's own answer as it streams: its text and thinking blocks, each shown while it is written.

    A loop says when a message begins (`begin`), when a block of it opens at
    a place (`open`), grows (`grow`), and closes (`close`); the SDK also
    reports each block whole (`finished`), which arrives before the stream
    says the block is over. A block is named after its message and its place
    in it, so the page folds a later event of the same block over the
    earlier one. The answer's words are shown as soon as a block has
    `FIRST_WORDS` words whole, then at most once in `TEXT_SNAPSHOT_SECONDS`
    while it grows, so a short answer is seen growing rather than arriving
    at once; reasoning, which the page shows folded, at most once in
    `SNAPSHOT_SECONDS`. The whole block is written when it is done, and a
    block over before its first snapshot is written once.

    Every snapshot is a row of the log, so once the whole block is written
    its snapshots are taken out of it (`forget`, `agent.Turn.forget_drafts`):
    the log keeps one row per block however fast it was shown. A block cut
    short before it was written whole keeps its snapshots, which are all
    there is of it.
    """

    def __init__(
        self,
        emit: Callable[[str, dict[str, Any]], Any],
        clock: Callable[[], float] = time.monotonic,
        forget: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self.emit = emit
        self.clock = clock
        self.forget = forget
        self.message = ""
        self.drafts: dict[int, Draft] = {}
        self.writing: dict[int, Writing] = {}
        self.extra = 0

    def begin(self, message_id: str | None) -> None:
        """A message of the answer begins."""
        self.message = message_id or uuid.uuid4().hex
        self.drafts = {}
        self.writing = {}

    async def drafting(self, index: int, text: str) -> None:
        """The input of the call at a place of the reply goes on by some text, and the page is told how much is written."""
        now = self.clock()
        call = self.writing.get(index)
        if call is None:
            call = self.writing[index] = Writing(f"{self.message}:call-{index}", now, shown_at=now)
        call.characters += len(text)
        if now - call.shown_at >= WRITING_SECONDS:
            call.shown_at, call.shown = now, True
            await self.emit(
                "thinking",
                {"text": f"{call.characters:,} characters so far", "block": call.block, "partial": True, "now": "writing"},
            )

    async def drafted(self, index: int) -> None:
        """A call's input is whole, or its reply is over: what was said of its writing is taken back."""
        call = self.writing.pop(index, None)
        if call is not None and call.shown:
            await self.emit("thinking", {"text": "", "block": call.block, "now": "writing"})
            if self.forget is not None:
                await self.forget(call.block)

    def open(self, index: int, kind: str) -> None:
        """A block opens at a place of the message; only words and reasoning are shown."""
        if kind in ("text", "thinking"):
            self.drafts[index] = Draft(
                f"{self.message}:{index}", kind, shown_at=self.clock()
            )

    async def grow(self, index: int, text: str) -> None:
        """A block goes on by some text, and is shown as it stands where it has not been for a while."""
        draft = self.drafts.get(index)
        if draft is None or draft.final:
            return
        draft.text += text
        if not draft.text.strip() or not self.due(draft):
            return
        draft.shown_at = self.clock()
        draft.snapshots += 1
        draft.first_shown = draft.first_shown or datetime.now(timezone.utc).isoformat()
        await self.emit(
            draft.kind,
            {"text": draft.text, "block": draft.block, "partial": True},
        )

    def due(self, draft: Draft) -> bool:
        """Whether a growing block is to be shown as it stands now (the class's docblock gives the pace)."""
        if draft.kind != "text":
            return self.clock() - draft.shown_at >= SNAPSHOT_SECONDS
        if draft.snapshots == 0:
            # The last word may still be growing, so the first words are whole once one more has begun
            return len(draft.text.split()) > FIRST_WORDS
        return self.clock() - draft.shown_at >= TEXT_SNAPSHOT_SECONDS

    async def close(self, index: int) -> None:
        """A block is over: shown whole with what was written, unless it was taken whole already."""
        draft = self.drafts.get(index)
        if draft is not None and not draft.final:
            await self.whole(draft, draft.text)

    async def settle(self) -> None:
        """Close every block still being written, as a reply cut short leaves them."""
        for index in sorted(self.drafts):
            await self.close(index)
        for index in sorted(self.writing):
            await self.drafted(index)

    async def finished(self, message_id: str | None, kind: str, text: str) -> None:
        """Take a block reported whole: the one being streamed where there is one, else a block of its own."""
        draft = next(
            (
                draft
                for _, draft in sorted(self.drafts.items())
                if draft.kind == kind and not draft.final
            ),
            None,
        )
        if draft is None or (message_id and message_id != self.message):
            self.extra += 1
            draft = Draft(
                f"{message_id or self.message or uuid.uuid4().hex}:whole-{self.extra}",
                kind,
            )
        await self.whole(draft, text)

    async def whole(self, draft: Draft, text: str) -> None:
        """Show a block whole, once, then forget its snapshots; an empty one is not shown, and its snapshots stay."""
        draft.final = True
        if text.strip():
            since = {"first_shown": draft.first_shown} if draft.kind == "text" and draft.first_shown else {}
            await self.emit(draft.kind, {"text": text, "block": draft.block, **since})
            if draft.snapshots and self.forget is not None:
                await self.forget(draft.block)

    async def stream(self, event: dict[str, Any]) -> None:
        """Take one event of the model's raw stream as the SDK reports it, in the Messages API's shape."""
        kind = event.get("type")
        if kind == "message_start":
            self.begin(event.get("message", {}).get("id"))
        elif kind == "content_block_start":
            self.open(event["index"], event.get("content_block", {}).get("type", ""))
        elif kind == "content_block_delta" and event.get("delta", {}).get("type") == "input_json_delta":
            await self.drafting(event.get("index", -1), event["delta"].get("partial_json", ""))
        elif kind == "content_block_delta":
            delta = event.get("delta", {})
            await self.grow(
                event.get("index", -1),
                delta.get("text", "")
                if delta.get("type") == "text_delta"
                else delta.get("thinking", ""),
            )
        elif kind == "content_block_stop":
            await self.close(event.get("index", -1))
            await self.drafted(event.get("index", -1))


@dataclass
class Card:
    """A subagent's card: who it is, the job it was handed, and what it is doing now."""

    agent_id: str
    group: str
    name: str
    title: str
    task: str
    state: str = "working"
    activity: str = "thinking"
    detail: str = ""
    seconds: float | None = None
    tokens: int | None = None
    shown: dict[str, Any] = field(default_factory=dict)

    def event(self) -> dict[str, Any]:
        """The card as an `agent` event carries it: whole, every time."""
        card = {
            "agent_id": self.agent_id,
            "group": self.group,
            "name": self.name,
            "title": self.title,
            "task": self.task,
            "state": self.state,
            "activity": self.activity,
            "detail": self.detail,
        }
        if self.seconds is not None:
            card["seconds"] = self.seconds
        if self.tokens is not None:
            card["tokens"] = self.tokens
        return card


class Cards:
    """The subagents of one turn, each a card the page shows working.

    A subagent begins as a call of the subagent tool in one of the agent's
    messages (`spawned`), and its work then starts, progresses, and ends
    (`start`, `progress`, `end`). The calls of one message are the subagents
    one step started together, so they share a `group`, the message's id. A
    card's activity follows what the subagent is doing (`doing`): thinking,
    the activity of the tool it is running, confused after a call that
    failed, satisfied once it is done.
    """

    def __init__(
        self, emit: Callable[[str, dict[str, Any]], Any], titles: dict[str, str]
    ) -> None:
        self.emit = emit
        self.titles = titles
        # The message each call of the subagent tool was made in
        self.groups: dict[str, str] = {}
        self.by_call: dict[str, Card] = {}
        self.by_agent: dict[str, Card] = {}

    def spawned(self, call_id: str, message_id: str | None) -> None:
        """Note the message a call of the subagent tool was made in."""
        self.groups[call_id] = message_id or call_id

    def agent_of(self, call_id: str | None) -> str | None:
        """The subagent a call of the subagent tool started, by which its own messages are told apart."""
        card = self.by_call.get(call_id or "")
        return card.agent_id if card else None

    async def start(self, call_id: str, agent_id: str, name: str, task: str) -> None:
        """A subagent starts on the job a call handed it: its card, in the group of the message that made the call."""
        card = Card(
            agent_id,
            self.groups.get(call_id, call_id),
            name,
            self.titles.get(name, name),
            task,
        )
        self.by_call[call_id] = self.by_agent[card.agent_id] = card
        await self.show(card)

    async def progress(
        self, agent_id: str, seconds: float | None = None, tokens: int | None = None
    ) -> None:
        """A working subagent has been at it so long and used so much."""
        card = self.by_agent.get(agent_id)
        if card is not None and card.state == "working":
            self.measure(card, seconds, tokens)
            await self.show(card)

    async def end(
        self,
        agent_id: str,
        status: str,
        seconds: float | None = None,
        tokens: int | None = None,
    ) -> None:
        """A subagent is done, as `status` says (`CARD_STATES`), with what it took where that is known."""
        card = self.by_agent.get(agent_id)
        if card is None or card.state != "working":
            return
        card.state = CARD_STATES.get(status, "failed")
        card.activity = "satisfied" if card.state == "completed" else "confused"
        self.measure(card, seconds, tokens)
        await self.show(card)

    async def doing(self, agent_id: str | None, activity: str, detail: str) -> None:
        """Set what a working subagent is doing now."""
        card = self.by_agent.get(agent_id or "")
        if card is not None and card.state == "working":
            card.activity, card.detail = activity, detail[:200]
            await self.show(card)

    async def close(self, state: str) -> None:
        """End every card still working, as the turn that is over left it."""
        for card in self.by_agent.values():
            await self.end(card.agent_id, state)

    @staticmethod
    def measure(card: Card, seconds: float | None, tokens: int | None) -> None:
        if seconds is not None:
            card.seconds = seconds
        if tokens is not None:
            card.tokens = tokens

    async def show(self, card: Card) -> None:
        event = card.event()
        if event != card.shown:
            card.shown = event
            await self.emit("agent", event)


@dataclass
class Call:
    """A call the loop is about to make: who makes it, and whether the block that makes it has been reported.

    A loop that hears of a call before the block that makes it (the SDK runs
    its hook before a tool as the block is still being reported) waits on
    `seen`, so the call's start follows the words the model wrote before it.
    `start` is what `BaseTurn.start_call` is given for a call that builds on
    another of its message, once it runs.
    """

    call_id: str
    agent_id: str | None = None
    seen: anyio.Event = field(default_factory=anyio.Event)
    start: tuple[Any, ...] | None = None


@dataclass
class Link:
    """A call of a message by what it does to the library, as the calls written after it see it (`BaseTurn.link`).

    `takes` is the tags whose files it is made from, `keeps` the one its own
    files are kept under (`Host.builds`), and `after` the earlier calls of
    its message that keep one it takes. `kept` is whether it kept its files,
    once it is over, and None until then.
    """

    call_id: str
    takes: frozenset[str]
    keeps: str | None
    after: tuple[Link, ...]
    kept: bool | None = None

    @property
    def waits(self) -> bool:
        """Whether a call it builds on is not over."""
        return any(maker.kept is None for maker in self.after)

    @property
    def lost(self) -> list[str]:
        """The tags it takes that every call which was to keep them ended without keeping."""
        makers: dict[str, list[bool | None]] = {}
        for maker in self.after:
            makers.setdefault(maker.keeps or "", []).append(maker.kept)
        return [tag for tag, kept in makers.items() if all(one is False for one in kept)]


class BaseTurn:
    """One turn on either loop: its events, the calls it has open, its subagents' cards, and how it closes.

    `loop` names the loop (`models.LOOPS`), which the turn's `usage` says.
    `turn` is the agent's turn (`agent.Turn`): it writes the events
    (`event`), says whether the person stopped it (`stopped`), reads the
    messages they queued under it (`queued`), and charges for its model
    (`charged`). `turn_limit` is the person's limit of steps. `budget_usd` is
    what the turn's model may cost before it stops (`service.Sessions.turn_cap`):
    `limit_usd`, the person's own spending limit, which a turn that reaches it
    names, or what the balance pays for where `by_credits` says the balance is
    the lesser. `own_key` is whether the turn's model requests run on what
    the person is billed for elsewhere rather than on Moody's key, so no
    credits are charged for them: their own Anthropic key, or, where `plan`
    says so, their own ChatGPT plan.
    """

    loop = ""

    def __init__(
        self,
        host: Host,
        turn: Any,
        subagents: list[Subagent],
        activities: dict[str, str],
        turn_limit: int,
        budget_usd: float,
        own_key: bool = False,
        limit_usd: float | None = None,
        by_credits: bool = False,
        plan: bool = False,
    ) -> None:
        self.host = host
        self.turn = turn
        # How each of Moody's tools looks while it runs
        self.activities = activities
        self.turn_limit = turn_limit
        self.budget_usd = budget_usd
        self.limit_usd = budget_usd if limit_usd is None else limit_usd
        self.by_credits = by_credits
        self.own_key = own_key
        self.plan = plan
        self.blocks = Blocks(self.emit, forget=self.forget_drafts)
        self.cards = Cards(
            self.emit, {subagent.name: subagent.title for subagent in subagents}
        )
        # Calls whose `tool_start` is written and whose `tool_end` is not, each with the subagent that made it
        self.open: dict[str, str | None] = {}
        self.started = time.monotonic()
        # When the turn wrote its first event and the agent its first words, for its `usage` (`waited`)
        self.first_event: datetime | None = None
        self.first_text: datetime | None = None
        # The person's messages queued under the turn that the loop has not handed to the model yet, oldest first;
        # the newest event of them looked at, and when the log was last read for them
        self.inbox: list[Queued] = []
        self.looked_through = 0
        self.looked_at = -QUEUE_SECONDS
        self.looking = anyio.Lock()
        # Where the lines that tell the person a message arrived are written from, while the turn is watched
        self.replies: TaskGroup | None = None
        # The newest queued message handed to the model, the newest the agent has written words after, whether it
        # owes the person an answer to one, and the step whose calls were held for it (`hold`)
        self.read_through = 0
        self.answered_through = 0
        self.unanswered = False
        self.held: int | None = None
        # Each call that takes a library file or keeps one, by its id; the newest message of the agent and of each
        # subagent with those of its calls written so far, in order; and what is set, and made anew, as one ends (`link`)
        self.links: dict[str, Link] = {}
        self.writing: dict[str | None, tuple[str, list[Link]]] = {}
        self.link_ended = anyio.Event()
        # What each call that was started is titled and when it started, for the calls still open
        self.titled: dict[str, tuple[str, float]] = {}
        # The agent's own requests since it last wrote the person something, and how often it was reminded to; how
        # often it was reminded to show a picture
        self.quiet = 0
        self.reminded = 0
        self.pictured = 0
        # Whether the agent turned the person away for something Moody makes, in words or a card it is still to be set
        # right about, what it refused so far (`proving.MADE`), how often it was set right, and the step the last such
        # note was told in, with the note (`correction`); the other notes it was told, each once a turn (`owed`)
        self.refusing = False
        self.refused: set[str] = set()
        self.set_right = 0
        self.told: tuple[int, str] | None = None
        self.corrected: set[str] = set()
        # The words the agent wrote the person since its last call or note, which are what a turn that ends now ends on,
        # and words a loop weighed before they were reported here, which their report does not weigh again
        self.closing: list[str] = []
        self.ahead = ""
        # Held while the agent is set right, which can take as long as a piece of music does (`piece`)
        self.correcting = anyio.Lock()
        # The replies being written, by who writes each; whether one was ended at the cap; how many were ended for
        # thinking without acting, and so whether the turn goes on at a lower effort (`police`)
        self.flights: dict[str | None, Flight] = {}
        self.capped = False
        self.think_cuts = 0
        # Whether a reply of the agent's was just ended for thinking, so the step it is told to act in carries no quiet note
        self.cut_to_act = False

    # What a turn spends and how long it thinks, held while a reply is written (the module's docblock)

    def spent_usd(self) -> float:
        """What the turn's finished requests have cost, in dollars, as far as the loop counts them."""
        return 0.0

    @property
    def lowered(self) -> bool:
        """Whether the turn goes on at `LOWERED_EFFORT`, having been ended twice for thinking without acting."""
        return self.think_cuts >= THINK_CUTS

    def affordable_tokens(self, input_usd: float, output_usd: float) -> int | None:
        """The most output tokens a request may be allowed where its turn's cap is what bounds it, or nothing where no price does.

        It is what is left of the cap once the replies in flight and this
        request's input are paid for, and never less than `LEAST_REPLY_TOKENS`.
        """
        if output_usd <= 0:
            return None
        now, rate = time.monotonic(), self.turn.config.agent_output_rate
        left = self.budget_usd - self.spent_usd() - input_usd - sum(flight.cost(now, rate) for flight in self.flights.values())
        return max(LEAST_REPLY_TOKENS, int(left / output_usd))

    def overlong(self, flight: Flight, now: float) -> bool:
        """Whether a reply has only thought for longer than the turn lets one."""
        dial = self.turn.dial
        times = dial("think_deep_times") if flight.effort in DEEP_EFFORTS else 1
        return (
            now - flight.quiet_since >= dial("think_seconds") * times
            or flight.thought / CHARACTERS_PER_TOKEN >= dial("think_tokens") * times
        )

    def police(self) -> None:
        """End the replies in flight where the turn reached what it may spend, and one that only thinks for too long."""
        if not self.flights:
            return
        now, rate = time.monotonic(), self.turn.config.agent_output_rate
        flights = list(self.flights.items())
        spent = self.spent_usd() + sum(flight.cost(now, rate) for _, flight in flights)
        if spent >= self.budget_usd and any(flight.tokens(now, rate) >= LEAST_REPLY_TOKENS for _, flight in flights):
            self.capped = True
            for _, flight in flights:
                flight.stop("cap")
            return
        for who, flight in flights:
            if self.think_cuts < THINK_CUTS and not flight.why and self.can_redirect(who) and self.overlong(flight, now):
                self.think_cuts += 1
                self.cut_to_act = self.cut_to_act or who is None
                self.turn.netted("think_cut")
                flight.stop("think")

    def can_redirect(self, agent_id: str | None) -> bool:
        """Whether the loop can end one reply of the agent's, or of a subagent's, and have it go on."""
        return True

    async def reminder(self, step: int) -> str | None:
        """What the agent is told before its next request where it has worked too long without a word or a picture, or nothing.

        A person watching a run of calls with nothing said cannot tell the
        agent is on the right path, so after `quiet_steps` silent requests
        the agent is told to say where it is, at most `quiet_reminders`
        times a turn so a long job is not interrupted without end. Work in
        an engine the person sees nothing of is the same: after
        `picture_seconds` of it with no picture (`agent.Turn.unseen_work`),
        the agent is told to show it or say what holds it up, at most
        `picture_reminders` times a turn (`controls.DIALS`). A note is added after the results
        it follows, never in place of anything, so the conversation stays a
        prefix of the next request. `step` is the number of the agent's
        request whose results these are. The step after a reply was ended for
        thinking carries no quiet note, which would ask for words where the
        agent was just told to act; the note comes a step later.
        """
        notes = []
        dial = self.turn.dial
        acting, self.cut_to_act = self.cut_to_act, False
        if not acting and self.quiet >= dial("quiet_steps") and self.reminded < dial("quiet_reminders"):
            self.quiet = 0
            self.reminded += 1
            self.turn.netted("quiet_note")
            notes.append(QUIET_NOTE)
        if self.turn.unseen >= dial("picture_seconds") and self.pictured < dial("picture_reminders"):
            self.turn.unseen_work(None)
            self.pictured += 1
            self.turn.netted("picture_note")
            notes.append(PICTURE_NOTE)
        notes += await self.owed(ending=False, step=step)
        return " ".join(notes) or None

    async def owed(self, ending: bool, step: int) -> list[str]:
        """What the agent is to be set right about now (`proving.py`).

        That it turned the person away for something Moody makes is said at
        its next step, so the work it gave up goes on, and again, more
        plainly, each time it does so again (`correction`). The rest is said
        once a turn, only where the turn is `ending`: that the person heard
        nothing of the sound it worked on (`agent.Turn.unheard`), since a
        session is silent until its parts are written; that its last
        finished video has no sound, which nobody asked for
        (`agent.Turn.mute`, `soundtrack.py`); and that its last words refuse
        something and give no way on (`proving.bare_no`), where no
        correction of them is told already.
        """
        correction = await self.correction(step)
        due = {
            "unheard_note": (UNHEARD_NOTE, ending and self.turn.unheard),
            "mute_note": (MUTE_NOTE, ending and self.turn.mute),
            "bare_note": (BARE_NOTE, ending and correction is None and bare_no("\n".join(self.closing))),
        }
        self.closing = [] if ending else self.closing
        notes = []
        for net, (note, is_due) in due.items():
            if is_due and note not in self.corrected:
                self.corrected.add(note)
                self.turn.netted(net)
                notes.append(note)
        return [correction, *notes] if correction is not None else notes

    async def correction(self, step: int) -> str | None:
        """What the agent is told for the refusal it is still to be set right about, or nothing.

        Each refusal is answered once, one step further than the last.
        The first note says that nothing is missing and what makes the thing
        (`PLUGIN_NOTE`); the second gives the call to make next
        (`next_call`), since a model that refuses after the first goes by a
        rule it brought with it, which being told again does not move. At
        the third the music it will not make is made for it (`piece`).
        `step` is the request the note is told after (`told`).
        """
        async with self.correcting:
            if not self.refusing:
                return None
            self.refusing = False
            self.set_right += 1
            if self.set_right == 1:
                note = PLUGIN_NOTE
            elif self.set_right == 2:
                note = next_call(self.refused)
            else:
                note = await self.piece() if self.set_right == 3 else None
            if note is not None:
                self.told = (step, note)
                self.turn.netted("hand_back")
            return note

    async def piece(self) -> str | None:
        """Make the music the agent refused a third time, and return what it is told of it (`scoring.py`).

        The person asked for a score whatever the agent believes, so Moody
        writes the brief (`Host.music_call`) and runs the agent's own tool
        on it, as a call of the agent's: the page shows it from its start,
        and it is kept, charged, and logged as any other. Nothing where no
        music is wanted, or the turn is stopped. Where the brief could not
        be written, or the call failed, the agent is told once more to make
        the call itself, and the turn goes on.
        """
        if self.turn.stopped.is_set():
            return None
        try:
            with anyio.fail_after(BRIEF_SECONDS):
                arguments = await anyio.to_thread.run_sync(
                    self.host.music_call, self.turn, frozenset(self.refused), abandon_on_cancel=True
                )
            if arguments is None:
                return None
            if await self.made(MUSIC_TOOL, arguments):
                kept = arguments["save_to"]
                return made_note(kept["tag"], kept["name"], self.turn.scored)
        except Exception:
            # The agent is told to make the call itself instead
            traceback.print_exc()
        return next_call(self.refused)

    async def made(self, name: str, arguments: dict[str, Any]) -> bool:
        """Run one of Moody's tools as a call of the agent's that its model did not make, and say whether it succeeded."""
        call_id = f"moody_{uuid.uuid4().hex}"
        allowed, _ = await anyio.to_thread.run_sync(self.host.approved, self.turn, name, arguments, None)
        if not allowed:
            return False
        title = await anyio.to_thread.run_sync(self.host.title, self.turn, name, arguments)
        expected = await anyio.to_thread.run_sync(self.host.expected_seconds, self.turn, name, arguments)
        await self.start_call(call_id, name, title, self.activities.get(name, "processing"), None, expected)
        outcome = await anyio.to_thread.run_sync(self.host.run_tool, self.turn, name, arguments, call_id, None)
        # The tool wrote its own `tool_end`
        self.open.pop(call_id, None)
        return outcome.ok

    def weigh(self, words: str) -> None:
        """Note whether words of the agent's own, once whole, turn the person away for what Moody makes (`proving.py`).

        What the deployment has no generator for the agent rightly says it
        cannot make (`Host.generates`); a plug-in to add there is none of
        either way. Nothing is noted where the operator switched the rule off.
        """
        if not self.turn.controls.holds("never_hand_back"):
            return
        self.closing.append(words)
        kinds = cannot_make(words) if self.host.generates() else frozenset()
        if kinds or asks_for_plugin(words):
            self.refusing = True
            self.refused |= kinds

    async def withheld(self, spec: ToolSpec | None, arguments: dict[str, Any], step: int) -> str | None:
        """Why a call of the agent's own that would end the turn does not run, or nothing: it hands back work that is Moody's.

        A question or a card ends the turn, so whatever is wrong with the
        reply that shows it would reach the person and never be set right
        (`owed` is told with a step's results, or in place of the turn's
        end). Such a call is therefore held where the words of its own reply
        turn the person away, or where it itself asks them for sound Moody
        makes or for a plug-in (`hands_back`), and is answered with the note
        in place of a result. Every other call of the reply runs. Nothing is
        held where the person wrote, in their last messages
        (`LAST_MESSAGES`), that they bring sound of their own, nor once the
        agent was told every note there is, so a card it keeps to is shown.
        `step` numbers the request the call came with: a note told with
        another call's result of the same step holds this one too, and one
        still being written is waited for.
        """
        if spec is None or not spec.ends(arguments) or not self.turn.controls.holds("never_hand_back"):
            return None
        async with self.correcting:
            told = self.told[1] if self.told is not None and self.told[0] == step else None
        asks = self.host.generates() and hands_back(arguments)
        if not (self.refusing or told or asks):
            return None
        try:
            words = await anyio.to_thread.run_sync(self.host.persons_words, self.turn)
        except Exception:
            # Words that could not be read say nothing of a recording; the note lets the agent show its card again
            traceback.print_exc()
            words = []
        if brings_own(words[-LAST_MESSAGES:]):
            return None
        if told is None:
            self.refusing = True
            told = await self.correction(step)
        return told

    async def emit(self, kind: str, data: dict[str, Any]) -> None:
        """Write an event of the turn without holding the loop up for the database, noting the first ones (`waited`).

        A `message_read` is the turn taking a message in, not anything it
        shows, and a line that tells the person a message arrived
        (`acknowledge`) is not the agent's work, so neither is a first event.
        Words of the agent's own, a snapshot of them included, are what
        answers the messages it has read (`replied`), and, once a block is
        whole, what it may have to be set right about (`weigh`).
        """
        aside = kind == "message_read" or "reply_to" in data
        own_words = kind == "text" and not aside and "agent_id" not in data and bool(str(data.get("text", "")).strip())
        if own_words:
            self.replied()
            if not data.get("partial") and not (self.ahead and data["text"].strip() in self.ahead):
                self.ahead = ""
                self.weigh(data["text"])
        await anyio.to_thread.run_sync(self.turn.event, kind, data)
        written = datetime.now(timezone.utc)
        if self.first_event is None and not aside:
            self.first_event = written
        if self.first_text is None and own_words:
            self.first_text = written

    async def forget_drafts(self, block: str) -> None:
        """Take a block's snapshots out of the log once it is written whole (`Blocks`)."""
        await anyio.to_thread.run_sync(self.turn.forget_drafts, block)

    def waited(self) -> dict[str, float]:
        """How long the person waited from their message, in seconds, for what `usage` says of it.

        `start_seconds` until the turn's worker began it (the job's hand-off
        and the worker's start), `first_event_seconds` until the turn's first
        event (the worker's reads, the loop's start, and the model's first
        token), and `first_text_seconds` until the agent's first words were
        on the log, which the page shows at its next read. Each is left out
        where it did not happen, and all of them where the message's time is
        not known (`agent.Turn.arrived`).
        """
        arrived = self.turn.arrived
        if arrived is None:
            return {}
        moments = {
            "start_seconds": self.turn.began,
            "first_event_seconds": self.first_event,
            "first_text_seconds": self.first_text,
        }
        return {name: round((moment - arrived).total_seconds(), 2) for name, moment in moments.items() if moment is not None}

    # The person's messages sent while the turn works

    async def watch(self) -> None:
        """Look after the turn while it works: for the person's queued messages, then for the stop or the turn's time.

        The stop is the heartbeat's to learn, and costs nothing to look at;
        the messages are read from the log, at most once in `QUEUE_SECONDS`,
        and what arrived goes to `arrived`. Once the turn is stopped, or has
        run out its time, which stops it (`agent.Turn.alive`), `stop`: the
        calls in flight see the same end, the loop ends the turn as it ends
        the person's stop, and the turn says why it ended (`time_reached`).
        The lines that tell the person a message arrived are written from
        here (`acknowledge`), beside the watch, and none outlives it.
        """
        async with anyio.create_task_group() as replies:
            self.replies = replies
            try:
                while self.turn.alive():
                    await anyio.sleep(WATCH_SECONDS)
                    self.police()
                    if time.monotonic() - self.looked_at >= QUEUE_SECONDS and not self.turn.stopped.is_set():
                        fresh = await self.look()
                        if fresh:
                            await self.arrived(fresh)
            finally:
                self.replies = None
                replies.cancel_scope.cancel()
        await self.stop()

    async def look(self) -> list[Queued]:
        """Read the messages queued under the turn since the last look into `inbox`, and return them.

        A read of the log that fails finds nothing, and the next look reads
        from where this one would have. Whoever looks, the person is told at
        once that what was found arrived (`acknowledge`).
        """
        async with self.looking:
            self.looked_at = time.monotonic()
            try:
                rows = await anyio.to_thread.run_sync(self.turn.queued, self.looked_through)
            except Exception:
                # A look that failed is made again at the next; the turn's work does not stop for it
                traceback.print_exc()
                return []
            fresh = [
                Queued(
                    row["id"],
                    row["data"].get("text", ""),
                    row["data"].get("priority", PRIORITIES[0]),
                    tuple(row["data"].get("attachments") or ()),
                    timeline.screen_line(row["data"].get("screen")),
                )
                for row in rows
                if row["id"] > self.looked_through
            ]
            self.looked_through = max([self.looked_through, *(row["id"] for row in rows)])
            self.inbox.extend(fresh)
            if fresh and self.replies is not None:
                self.replies.start_soon(self.acknowledge, fresh)
            return fresh

    async def acknowledge(self, fresh: list[Queued]) -> None:
        """Tell the person at once that the messages they just sent arrived, in a line a light model writes (`replying.py`).

        The agent reads a message at its next step, which a call in flight
        can put minutes away, and until then the person cannot tell it was
        heard. The line is asked for beside the turn's work, of a model that
        is told what is running and to promise nothing, and is written as a
        `text` event naming the newest of the messages (`reply_to`). None is
        written where the agent's own words came first, where the line took
        longer than `REPLY_SECONDS`, or where it could not be had: the
        agent's answer is owed either way (`hold`).
        """
        newest, now = fresh[-1].event_id, time.monotonic()
        running = [
            f"{title} (running for {round(now - since)} s)"
            for call_id, (title, since) in self.titled.items()
            if call_id in self.open
        ]
        words = "\n\n".join(queued.text or "(no words, only files attached)" for queued in fresh)
        line = None
        with anyio.move_on_after(REPLY_SECONDS):
            try:
                line = await anyio.to_thread.run_sync(
                    self.host.quick_reply, self.turn, words, fresh[0].event_id, running, abandon_on_cancel=True
                )
            except Exception:
                # A line that could not be had is not written; the agent's answer does not wait on it
                traceback.print_exc()
        if line and newest > self.answered_through and not self.turn.stopped.is_set():
            await self.emit("text", {"text": line, "reply_to": newest})

    async def arrived(self, fresh: list[Queued]) -> None:
        """What the loop does at once with messages the person queued while it works: nothing, until it reads them."""

    async def stop(self) -> None:
        """Stop the loop's work, once the person has stopped the turn or its time has run out."""

    async def content(self, queued: Queued) -> list[dict[str, Any]]:
        """A queued message as the model reads it, in the Messages API's blocks: its words, then what it attaches.

        A message that attaches files is made by the agent, as the turn's
        first message is (`Host.message_blocks`), on a thread, since it reads
        the library and makes pictures; one of words alone is its words. Where
        the person was looking on an edit's timeline follows the words, as it
        does in the turn's first message (`Queued.screen`).
        """
        words = "\n\n".join(filter(None, (queued.text, queued.screen)))
        if not queued.attachments:
            return [{"type": "text", "text": words}]
        return await anyio.to_thread.run_sync(self.host.message_blocks, self.turn, words, list(queued.attachments))

    async def record_read(self, queued: Queued) -> None:
        """Record that a queued message was handed to the model: a `message_read` naming its event.

        From here the agent owes the person an answer to it (`hold`).
        """
        self.read_through = max(self.read_through, queued.event_id)
        self.unanswered, self.held = True, None
        await self.emit("message_read", {"event_id": queued.event_id})

    def replied(self) -> None:
        """Note that the agent wrote the person words of its own: every message it has read has its answer begun."""
        self.answered_through = self.read_through
        self.unanswered = False

    def hold(self, step: int) -> str | None:
        """Why the calls of the agent's request numbered `step` do not run, or nothing: it has not answered a message it read.

        A model handed a message in the middle of its work tends to carry
        on and answer at the end, if at all, so the person who asked a
        question watches calls go by. The calls of the first request the
        agent makes after reading a message, with no word written since, are
        answered with `ANSWER_FIRST` instead of being run; the model writes
        its answer and makes them again. It is done once for the messages
        read: the calls of a later request run whatever the model wrote, so
        a model that will not answer still works. Nothing is held where the
        operator switched the rule off.
        """
        if not self.unanswered or not self.turn.controls.holds("answer_first"):
            return None
        if self.held is None:
            self.held = step
            self.turn.netted("answer_first")
        if step != self.held:
            self.unanswered = False
            return None
        return ANSWER_FIRST

    # Calls of one message that build on each other (the module's docblock)

    def link(self, message: str, agent_id: str | None, call_id: str, name: str, arguments: dict[str, Any]) -> None:
        """Note a call as its message has it, in the order written, with the earlier ones it has to wait for (`Link.after`).

        The agent hears of each of its own calls here (`Host.call_written`), so it
        knows what else a reply asks for before the first of them runs.
        """
        if agent_id is None:
            self.host.call_written(self.turn, message, name, arguments)
        takes, keeps = self.host.builds(name, arguments)
        if call_id in self.links or not (takes or keeps):
            return
        if self.writing.get(agent_id, ("", []))[0] != message:
            self.writing[agent_id] = (message, [])
        written = self.writing[agent_id][1]
        after = tuple(maker for maker in written if maker.keeps in takes and not (maker.keeps == keeps and keeps in maker.takes))
        self.links[call_id] = Link(call_id, takes, keeps, after)
        written.append(self.links[call_id])

    def link_over(self, call_id: str, kept: bool) -> None:
        """Note that a call is over, once, and whether it kept its files; a call that never ran kept none."""
        link = self.links.get(call_id)
        if link is None or link.kept is not None:
            return
        link.kept = kept
        self.link_ended.set()
        self.link_ended = anyio.Event()

    def halted(self) -> bool:
        """Whether the turn makes no further call: the person stopped it, or its time ran out."""
        return self.turn.stopped.is_set()

    async def built_on(self, call_id: str) -> str | None:
        """Wait for the calls of its message a call builds on, and say why it cannot run where one kept nothing, or nothing.

        A tag several earlier calls keep is there once they are over and one
        of them kept it. The wait ends with the turn (`halted`), which is
        looked at as often as it is watched, and gives up on a call that has
        not ended in `MAKER_SECONDS`, so a call whose end is never reported
        holds nothing up for good.
        """
        link = self.links.get(call_id)
        if link is None or not link.after:
            return None
        patience = anyio.current_time() + MAKER_SECONDS
        while link.waits and not link.lost and not self.halted() and anyio.current_time() < patience:
            ended = self.link_ended
            with anyio.move_on_after(min(WATCH_SECONDS, patience - anyio.current_time())):
                await ended.wait()
        if self.halted():
            return NOT_RUN
        missing = link.lost or sorted({maker.keeps or "" for maker in link.after if maker.kept is None})
        if not missing:
            return None
        one = len(missing) == 1
        return NOT_MADE.format(tags=" and ".join(missing), was="was" if one else "were", it="it" if one else "them")

    async def start_call(
        self,
        call_id: str,
        tool: str,
        title: str,
        activity: str,
        agent_id: str | None,
        expected: int | None = None,
    ) -> None:
        """Write a call's `tool_start`, keep it open until its end, and show its subagent doing it.

        `expected` is how long the call usually takes, where that was
        measured (`Host.expected_seconds`), so the page can say so beside the
        time it has run; a call without one says nothing of how long it takes.
        A call of one of the loop's own tools that brings outside content in
        (`BuiltIn.outside`: a web search or fetch) is noted on the turn as it
        starts, whoever makes it, and the project's mark written off the
        event loop and waited for; Moody's own tools are noted as they run
        (`agent.Agent.run_tool`). The SDK's loop has marked it already, before
        the call ran (`loop.TurnLoop`'s hook); on Moody's loop the provider
        ran it on its own side, so a mark that cannot be written stops the
        turn here.

        Raises:
            Unmarked: The project's mark could not be written.
        """
        if tool in BUILT_INS and BUILT_INS[tool].outside:
            await anyio.to_thread.run_sync(self.turn.took_in, tool)
        if agent_id is None:
            self.closing = []
        # Loading a tool is no step of the person's: left unopened, its end writes nothing either
        if tool == "tool_search":
            return
        self.open[call_id] = agent_id
        self.titled[call_id] = (title, time.monotonic())
        started: dict[str, Any] = {"call_id": call_id, "tool": tool, "title": title, "activity": activity}
        if expected is not None:
            started["expected_seconds"] = expected
        await self.emit("tool_start", self.owned(started, agent_id))
        await self.cards.doing(agent_id, activity, title)

    async def end_call(self, call_id: str, ok: bool, summary: str) -> None:
        """Write the `tool_end` of a call that is still open: one its own tool did not write."""
        if call_id in self.open:
            agent_id = self.open.pop(call_id)
            await self.emit(
                "tool_end",
                self.owned(
                    {"call_id": call_id, "ok": ok, "summary": summary}, agent_id
                ),
            )

    @staticmethod
    def owned(data: dict[str, Any], agent_id: str | None) -> dict[str, Any]:
        """An event's data, marked as a subagent's where it is one's."""
        return {**data, "agent_id": agent_id} if agent_id else data

    async def close(self) -> bool:
        """End what the turn left open, its calls and its subagents' cards, and say whether the person stopped it."""
        stopped = self.turn.stopped.is_set()
        for call_id in list(self.open):
            await self.end_call(
                call_id, False, STOPPED if stopped else "Did not finish"
            )
        await self.cards.close("stopped" if stopped else "failed")
        return stopped

    # Why a turn ended where that is not the agent finishing: an `error` event's data

    def steps_reached(self) -> dict[str, Any]:
        """A turn that took as many steps as its person allows, named in `limit` so the page offers the setting."""
        limit = self.turn_limit
        return {
            "message": f"This turn reached your limit of {limit} step{'' if limit == 1 else 's'} and stopped. You can change "
            "the limit in your settings. Send a message to go on.",
            "limit": "steps",
        }

    def budget_reached(self) -> dict[str, Any]:
        """A turn that spent as much as its person allows, or as their credits pay for, named in `limit` so the page offers the way on."""
        if self.by_credits:
            return dict(VIDEO_KEPT if self.turn.keeps_video else CREDITS_STOPPED)
        return {
            "message": f"This turn reached your spending limit of ${self.limit_usd:g} and stopped. You can "
            "change the limit in your settings. Send a message to go on.",
            "limit": "budget",
        }

    def time_reached(self, problem: dict[str, Any] | None) -> dict[str, Any] | None:
        """The `error` of a turn that ran out its time in place of the reason it would give, or that reason where it did not.

        A turn its time ended is stopped from outside, as the person's stop
        is (`watch`), so a loop finds no reason of its own; and where the
        worker's limit cut it off past its own end, it ended on an exception.
        Either way the person is told what happened and that a message goes on,
        unless `problem` names a limit of theirs (`limit`: steps, spending,
        credits) the turn reached as its time ran out: that limit ended it
        first, and the way on it names is the one that works, where a message
        alone would meet it again.
        """
        if self.turn.timed_out and not (problem and "limit" in problem):
            return dict(TIME_REACHED)
        return problem

    @staticmethod
    def declined() -> dict[str, Any]:
        """A turn whose model refused to go on."""
        return {"message": DECLINED}

    def failed(self, kind: str) -> dict[str, Any]:
        """A turn whose model could not be asked, by the kind of failure (`API_FAILURES`).

        A key refused on a turn that runs on the person's own key is theirs
        to fix (`OWN_KEY_REFUSED`), so it is said so in place of the
        deployment's word that the model is not available. On their own
        ChatGPT plan, a grant OpenAI did not take (`auth`) is theirs to
        connect again (`PLAN_REFUSED`), and a usage limit reached (`billing`)
        theirs to review at ChatGPT (`PLAN_LIMITED`). A key or billing of
        Moody's refused is logged for the operator and marked `outage` in the
        event, which the admin page reads.
        """
        if self.plan and kind == "auth":
            return {"message": PLAN_REFUSED}
        if self.plan and kind == "billing":
            return dict(PLAN_LIMITED)
        if kind in KEY_REFUSED:
            if self.own_key:
                return {"message": OWN_KEY_REFUSED}
            outage.refused("the agent's model", kind)
            return {"message": MODEL_REFUSED, "outage": "model"}
        return {"message": API_FAILURES.get(kind, API_FAILURE)}

    @staticmethod
    def broken() -> dict[str, Any]:
        """A turn that broke on Moody's side."""
        return {"message": BROKE}

    async def about_the_work(self, problem: dict[str, Any]) -> dict[str, Any]:
        """A stop at a limit (`limit`) with the facts of the work it leaves (`progress`), told in its message too.

        The facts are what the log and the project hold (`Turn.progress_facts`),
        so nothing is asked of a model. The words of a turn the balance stopped
        are the page's to write from the facts; every other limit's message
        says what is saved and what is next.
        """
        if "limit" not in problem:
            return problem
        try:
            facts = await anyio.to_thread.run_sync(self.turn.progress_facts)
        except Exception:
            # The limit is told without the facts rather than not at all
            traceback.print_exc()
            return problem
        if not any(facts.values()):
            return problem
        said = problem["message"]
        if problem["limit"] != CREDITS_STOPPED["limit"]:
            said = " ".join([said, *progress_lines(facts)])
        return {**problem, "message": said, "progress": facts}

    async def report(
        self,
        problem: dict[str, Any] | None,
        *,
        uncached_tokens: int,
        cache_read_tokens: int,
        cache_write_tokens: int,
        output_tokens: int,
        cost_usd: float,
        model: str,
    ) -> None:
        """Say why the turn stopped where `problem` gives a reason, then what it cost and which loop and model ran it.

        The input is told in its three kinds, since they are priced far apart
        (a token read from the cache costs a fraction of one written to it),
        and as their sum, `input_tokens`, which the admin page and the page's
        footer read. `model` is the id of the model that answered the agent.
        `own_key` is there, and true, only where the turn's model requests ran
        on the person's own Anthropic key or ChatGPT plan, which Anthropic or
        OpenAI bills to them; the page tells the two apart by `model`. Any
        other turn is charged its cost here, once under the turn's id
        (`agent.Turn.charged`), and `credits` says what it was charged; a
        turn that cost nothing has none. `nets` counts the safety nets that
        fired (the module's docblock), and is there only where one did.
        """
        if problem:
            await self.emit("error", await self.about_the_work(problem))
        credits = None
        if not self.own_key:
            credits = await anyio.to_thread.run_sync(self.turn.charged, "agent", cost_usd, f"turn:{self.turn.turn_id}")
        await self.emit(
            "usage",
            {
                "input_tokens": uncached_tokens + cache_read_tokens + cache_write_tokens,
                "uncached_tokens": uncached_tokens,
                "cache_read_tokens": cache_read_tokens,
                "cache_write_tokens": cache_write_tokens,
                "output_tokens": output_tokens,
                "cost_usd": round(cost_usd, 4),
                "seconds": round(time.monotonic() - self.started, 1),
                "agents": len(self.cards.by_agent),
                "loop": self.loop,
                "model": model,
                **self.waited(),
                **({"own_key": True} if self.own_key else {}),
                **({"credits": credits} if credits is not None else {}),
                **({"nets": dict(self.turn.nets)} if self.turn.nets else {}),
            },
        )
