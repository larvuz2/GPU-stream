# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The Claude Agent SDK as the agent's loop: what one turn hands it, and what it hands back as events.

The loop is Claude Code's, run as a library: the SDK starts the `claude`
program it bundles as a child process and talks to it over its standard input
and output. The child asks the model, decides the next step, and runs it; this
module is everything between that child and Moody that is the SDK's own. A
turn (`TurnLoop.run`) gives the loop its configuration (`TurnLoop.options`),
sends the person's message, and turns what comes back into calls of the
machinery both loops share (`turn.py`: the blocks of the answer, the
subagents' cards, each call's start and end, and how a turn closes), which
writes the project's events.

What the loop is given:

- Moody's tools, served in process (`create_sdk_mcp_server`). A call runs the
  agent's own implementation on a thread (`TurnLoop.handle`), since the tools
  block on Supabase and Modal and the SDK calls them from its event loop. A
  tool whose calls may run beside the other calls of their step
  (`ToolSpec.together`: it only reads, or shares only the library with them,
  as a generation does) is served with MCP's `readOnlyHint`, which is
  the one mark the program takes as leave to run consecutive calls at once,
  up to `turn.CALLS_AT_ONCE` (its `CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY`);
  any other call it runs alone and in its place, so a card written after the
  generations it shows runs once they are over. A call that takes a file
  another of its message keeps waits for that one in its handler, once the
  program has started both (`BaseTurn.built_on`, `TurnLoop.handle`): it takes
  one of the program's places while it waits, and the call it waits for,
  written before it, has had its own since earlier.
  The program reads the same mark as "changes nothing" too, but only where
  this turn never goes: plan mode and auto mode, which the permission mode
  `default` and the absent plan tool keep off, its telemetry, and its count
  of a session's writes. What the person approves is decided by Moody
  (`TurnLoop.permit`, from the tool's own `approval`), what spends by the
  agent (`agent.SPENDING_TOOLS`), neither by the mark.
- None of the loop's file and shell tools. What stays on of its own tools is
  `turn.BUILT_INS` and the subagent tool: web search, web fetch, the skill
  tool, and the file reader, which a skill's text sends the agent to its
  reference files with. Every read is checked here before it runs
  (`TurnLoop.before`): the path is made canonical and has to start with the
  skills' folder of the turn's working directory (`turn.inside`). A fetch is
  refused where its address is not a public web address (`turn.fetchable`),
  since the fetch is made from the machine the turn runs on.
- A skill's text once. The program does not give it twice within a turn but
  does in the next turn's process, so a call of the skill tool for one whose
  whole text the resumed conversation still holds is refused with one line
  that says so (`TurnLoop.opened_guides`, `turn.GUIDE_OPEN`), and given again
  after a compaction.
- A working directory of the project's own (`Workspace`), holding nothing but
  a copy of the skills the project is offered, without the files only their
  scripts use (`Workspace.offer`), which is where the loop discovers them. Its path is the same on every machine, because the SDK keys
  a session's transcript by it.
- A child process that knows the Anthropic key and nothing else of the
  deployment. The SDK starts the child with the whole environment of the
  process it runs in, which here is a Modal function holding every secret of
  the deployment and the function's own Modal identity. So the program the
  SDK is pointed at is a launcher written for the turn (`Workspace.launcher`),
  which starts the real one with the variables `child_environment` names and
  no others.
- The person's words as they wrote them (`verbatim_prompts`): a message is
  text from outside, so nothing in it is read as a command of the loop or
  expanded into a file of the turn's machine.
- A bound on what one request reads (`Settings.context_tokens`): the
  program's auto-compact window (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, in Claude
  Code's environment-variable reference). Every request re-reads the whole
  session, and left to itself the bundled program compacts a session only near
  its model's full context, a million tokens on Moody's models, so a long
  project's every step read its whole history and a turn after the cache
  expired wrote all of it to the cache again. With the window set, the
  program summarizes the session once its last request read about that much
  (somewhat before it, by a margin the program keeps), keeping the latest
  messages word for word after the summary, in the same session and the same
  turn, and the summary is what the next turn resumes from: resuming reads
  the transcript from that compaction and the messages it keeps on
  (`transcript.Transcript.load`), never the history the summary replaced.
- The prompt cached for an hour (`ENABLE_PROMPT_CACHING_1H`, which the
  bundled program reads), in place of the five minutes it gives a request on
  an API key. Every request of a turn re-reads the system prompt, the tools,
  and the session, some eighty thousand tokens on a project of some length,
  and a person who read an answer and wrote back more than five minutes later
  found all of it gone from the cache, so the turn's first request wrote it
  all again before its first token. Within the hour it is read instead,
  sooner and at a small fraction of a write's price. A write kept for an hour
  costs twice the input's price against one and a quarter for five minutes,
  which one such turn more than pays back. Subagents' requests are cached
  the same way.
- The system prompt and the tools' definitions as the code that runs the turn
  has them (`snapshot: False`). Left to itself the loop records both at a
  session's first request and sends that record on every later one, resumed
  turns included, so a deploy that changed the prompt, a tool's description,
  or its input would not reach a project that had already talked to its
  agent. Rendered every turn, they are the same text as the turn before
  unless a deploy changed them, which is the one time the model's cache of
  them is not reused.

What comes back is one line of JSON per message, and the SDK refuses a line
longer than its buffer, ending the turn: a megabyte unless it is configured.
A tool's result is one such line, its pictures inside it as base64, so a
result with a few large pictures (frame sheets of a video, say) is longer
than that default. The buffer is set to `MESSAGE_BYTES`, three times the
pictures one result may carry (`looking.RESULT_PICTURE_BYTES`), which the
agent holds every result to before the loop is given it
(`agent.within_reach`).

What comes back, in the order the child reports it (`TurnLoop.consume`): the
answer as it is written, its raw stream and then each block whole, which
`turn.Blocks` shows a block at a time; each tool call as it starts
(`TurnLoop.before`, which the loop runs before the tool) and ends; each
subagent's task as it starts, progresses, and ends, which `turn.Cards` shows
as a card; and what the turn cost, with the model that answered. A tool's own
events (a plan, a library entry, an engine) come from its implementation,
between its start and its end.

Five things are decided here rather than by the model. A tool whose
definition says the person approves it first is not among the tools the loop
may run unasked, so the loop asks (`TurnLoop.permit`), and the answer is the
agent's to get: it writes an `approval` event and waits for the person. A tool
whose result ends the turn (a question for the person) stops the loop after
that call (`TurnLoop.after`), so the turn's worker ends and the answer starts
the next turn on the same session. And when the loop is about to end a turn
with engines of the project still open, it is told so once
(`TurnLoop.stopping`) and goes on, to stop them or say why they stay. After
a run of its own requests in which it wrote the person nothing, a tool's
result carries a short note telling it to say where it is
(`BaseTurn.reminder`), as context the hook after a tool adds. And the calls
of its first request after it read a message of the person's, with no word
written to them since, are refused with why (`BaseTurn.hold`,
`TurnLoop.before`), so the answer comes before the work goes on.

A message the person sends while the turn works (`turn.Queued`) is handed to
the program as soon as the turn finds it (`TurnLoop.hand_over`): another user
message of the session, in the shape of the turn's own and as verbatim, with
the person's `priority`, which the Python client passes to the program as it
is (the TypeScript SDK's `SDKUserMessage.priority`). The program reads a
message of priority `next` after the calls in flight, in the same turn, and
one of `now` at once, interrupting them. Each message carries a `uuid`, and
the program lists the ones it took in on what it reports
(`user_message_uuids`), which is when the message is recorded as read. A
message the program had not taken in when its turn ended starts a turn of
the program's own, and so does one of `now`, after the turn it interrupted:
the person's turn goes on through those (`TurnLoop.goes_on`), so their
message is answered in it, under the same limits. The program counts its
steps afresh in each of its turns, so the person's turn counts them across
all of them and interrupts the one that would take more than its limit.
Once a turn's last result arrives nothing more is handed over, and what is
left starts the next turn (`agent.Agent.run`).

A reply is held to the cap and to its thinking limits while it streams
(`BaseTurn.police`), priced from the usage its stream reports as it goes
(`TurnLoop.meter`). At the cap the turn is interrupted, as the person's stop
interrupts it, and what was written stays. A reply of the agent's that only
thinks too long is interrupted and the program is sent `turn.ACT_NOTE` as the
next message of the session (`TurnLoop.redirect`), at a lower effort the
second time (`ProgramClient.lower_effort`, the `apply_flag_settings` control
request); a subagent's cannot be interrupted alone, so it is not. The
program is also started with the most output one request may write under the
cap (`CLAUDE_CODE_MAX_OUTPUT_TOKENS`).

What a turn may spend on the model (`Settings.budget_usd`) is held here, not
by the program: given a dollar cap (`max_budget_usd`), the program writes
what is spent and what is left into the model's context on every step, and a
model told its money shrinks the work to it, where the person's rule is that
the agent makes what the work needs. So the program is given no cap, and the
turn asks it what it has spent (`ProgramClient.spent`: the program's own
count, the figure the turn is charged, its subagents' requests and its
requests beside the steps, a web search's or a fetched page's, included)
in the hooks the program waits on before it asks the model again: after a
call, whether it succeeded (`TurnLoop.after`) or failed
(`TurnLoop.after_failure`), as a call is refused (`TurnLoop.before`,
`TurnLoop.permit`), and as the program is about to end one of its turns
(`TurnLoop.stopping`). At the cap a step of the agent's own ends the turn
there, as a question does, so the calls of the step that reached it run and
no request follows; a subagent's interrupts the turn, since nothing ends a
subagent's work alone, and so does a failed call, whose hook the program
does not end its turn on. Messages the person sent that the program has not
begun reading are taken back from it then (`TurnLoop.take_back`), so it
starts no turn of its own for them, and they start the person's next turn.
A step no hook saw the end of (a call of a tool there is none of) is weighed
as its results arrive (`TurnLoop.weighed`), beside the reading of the
program's messages rather than in it: the SDK routes the answer to a control
request through the same reader that fills the client's buffer of messages,
so a request awaited while that buffer is full is never answered. Either way
the turn ends with the words of the limit it reached
(`turn.BaseTurn.budget_reached`). The cap is overshot by the requests in
flight when it is reached, at most one of the agent's and one of each
subagent working at once, since a request is counted only once it is
answered.

The program prices a request from a table of its own, which does not hold a
model released after it: it prices one it does not know at another model's
rates and says so (`costBasis` "unknown" in the usage it keeps by model). So
for such a model, and for every discovered one (`models.Models.discovered`),
the program's figure for that model is replaced with its tokens at the
registry's price (`billed`), in the cap and in the charge alike.

`LoopClient` is the part of the SDK's client a turn uses (`ProgramClient`),
which is where a test stands in for the SDK and its child process.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import shlex
import shutil
import tempfile
import time
import uuid
import warnings
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncIterator, Callable, Protocol

import anyio
import claude_agent_sdk
import jsonschema
from anyio.abc import TaskGroup
from claude_agent_sdk import (
    TERMINAL_TASK_STATUSES,
    AgentDefinition,
    AssistantMessage,
    CanUseToolShadowedWarning,
    ClaudeAgentOptions,
    CLIConnectionError,
    ClaudeSDKClient,
    HookMatcher,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    SdkMcpTool,
    SessionKey,
    SessionStore,
    StreamEvent,
    SystemMessage,
    TaskNotificationMessage,
    TaskProgressMessage,
    TaskStartedMessage,
    TaskUpdatedMessage,
    TextBlock,
    ThinkingBlock,
    ToolAnnotations,
    ToolPermissionContext,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    create_sdk_mcp_server,
    project_key_for_directory,
)
from claude_agent_sdk.types import McpSdkServerConfig
from mcp.types import ListToolsResult

from definitions import Skill, skill_document
from looking import RESULT_PICTURE_BYTES
from models import CLAUDE_SDK, Model
from provider_anthropic import WEB_SEARCH_USD
from providers import Usage, priced
import merged
import toolbox
from turn import (
    ACT_NOTE,
    BUILT_IN_NAMES,
    BUILT_INS,
    GUIDE_OPEN,
    CALLS_AT_ONCE,
    LOWERED_EFFORT,
    RESULT_CHARACTERS,
    WATCH_SECONDS,
    BaseTurn,
    Call,
    Flight,
    Host,
    Job,
    Queued,
    ToolSpec,
    Unmarked,
    engines_note,
    fetchable,
    inside,
)

# The SDK warns that a permission callback is not asked about the tools the loop may run unasked, which is the
# arrangement here: the callback is for the tools the person approves, and those are left out of that list
warnings.filterwarnings("ignore", category=CanUseToolShadowedWarning)

# The name Moody's tools are served under, which the loop puts before each tool's own
SERVER = "moody"
PREFIX = f"mcp__{SERVER}__"
# The field of a tool's `_meta` that has the program send its definition with every request, whatever else it leaves to be searched for
ALWAYS_LOAD = "anthropic/alwaysLoad"
# The loop's tool that hands a job to a subagent
SUBAGENT_TOOL = "Agent"
# The most a reply writes where nothing else bounds it
REPLY_TOKENS = 64_000
# How long a call's start waits for the block that makes the call to be reported before it is written anyway
SEEN_SECONDS = 5.0
# The variables the SDK itself sets for its child, which the launcher lets through
SDK_VARIABLES = (
    "CLAUDE_CODE_ENTRYPOINT",
    "CLAUDE_AGENT_SDK_VERSION",
    "CLAUDE_CODE_SDK_READS_SESSION_STATE",
    "PWD",
)
# The variable by which a turn's launcher knows it was started for that turn
TURN_VARIABLE = "MOODY_LOOP_TURN"
# The files of a skill a turn's copy leaves out (`Workspace.offer`): fonts, archives, and XML schemas, which only a
# skill's scripts use
SCRIPT_FILES = ("*.ttf", "*.otf", "*.woff", "*.woff2", "*.tar.gz", "*.tgz", "*.zip", "*.xsd")
# How long the program has to begin the turn it starts for a message it holds, before the person's turn ends without
# it; it begins one at once, so this only keeps a program that never does from holding the turn
FOLLOW_UP_SECONDS = 30.0
# The longest line of the program's output the SDK reads (`ClaudeAgentOptions.max_buffer_size`), see the module's
# docblock
MESSAGE_BYTES = 3 * RESULT_PICTURE_BYTES
# How long the program has to answer a control request of the turn's (`ProgramClient.ask`) before the turn takes it
# as unanswered; the program answers one in milliseconds
ASK_SECONDS = 10.0
# How long the program waits for a hook of the turn's, which may have a piece of music made before it answers
# (`turn.BaseTurn.piece`); the program's own limit is a minute, and past it the note the hook would give is lost
HOOK_SECONDS = 900.0
# What a hook that ends the turn at its cap gives the program as the reason (`TurnLoop.at_cap`), which the model
# reads in the next turn's conversation: it names no money
CAP_REACHED = "The turn ends here, at the limit it runs under."


@dataclass
class Brief(Job):
    """Everything of one turn the loop is configured with: the turn's job, and the session the SDK keeps it in."""

    session: str
    resume: bool
    store: SessionStore
    workspace: Workspace


@dataclass(frozen=True)
class Settings:
    """What the deployment configures of the loop (`service.Config`, by the same names).

    `key` is Moody's Anthropic key, or the person's own where they brought
    one (`own_key`), and is left out of `repr` so no log shows it.
    `budget_usd` is what the turn's model may cost (`turn.BaseTurn`), which
    is `limit_usd`, the person's own limit, or what their credits pay for
    where `by_credits` says that is the lesser.
    """

    key: str = field(repr=False)
    model: str
    effort: str
    # What the agent's turn runs at instead where it starts with a production's ideas being found (`agent.opening_effort`)
    opening_effort: str
    # What its subagents run at (`agent.helper_effort`)
    helper_effort: str
    thinking: bool
    fallback_model: str
    budget_usd: float
    turn_limit: int
    # The most input tokens one request may read before the session is summarized (`Config.agent_context_tokens`)
    context_tokens: int
    base_url: str
    # Variables of the worker's own environment the child also gets, such as a proxy's address
    passed: frozenset[str]
    cli: str
    # Whether `key` is the person's own, which goes to Anthropic's own address alone (`child_environment`)
    own_key: bool = False
    limit_usd: float | None = None
    by_credits: bool = False
    # A model as the registry has priced it (`models.Models.seen`), for what the program cannot price (`billed`)
    known: Callable[[str], Model | None] = field(default=lambda model_id: None, repr=False)


def billed(total: float, used: dict[str, Any], known: Callable[[str], Model | None]) -> float:
    """What a turn cost in dollars: the program's `total`, with the models it cannot price at the registry's price.

    `used` is the program's usage by model (`model_usage`). A model the
    registry holds is priced here where it is discovered or where the program
    says it does not know it: its share of the total (`costUSD`) gives way to
    its tokens at the registry's price and its web searches' fee. The program
    counts the cache writes of an hour (`cacheCreationEphemeral1hInputTokens`)
    apart from those of five minutes; any write it does not say was of five
    minutes is priced as an hour's, the higher of the two.
    """
    for name, usage in used.items():
        model = known(usage.get("canonicalModel") or name) or known(name)
        if model is None or not (model.discovered or usage.get("costBasis") == "unknown"):
            continue
        written = usage.get("cacheCreationInputTokens", 0)
        brief = min(usage.get("cacheCreationEphemeral5mInputTokens", 0), written) if model.price.cache_write_5m else 0
        tokens = Usage(
            input_tokens=usage.get("inputTokens", 0),
            output_tokens=usage.get("outputTokens", 0),
            cache_read_tokens=usage.get("cacheReadInputTokens", 0),
            cache_write_tokens=written - brief,
            fees_usd=usage.get("webSearchRequests", 0) * WEB_SEARCH_USD,
        )
        total += priced(model, tokens) + brief * model.price.cache_write_5m / 1_000_000 - usage.get("costUSD", 0.0)
    return total


class LoopClient(Protocol):
    """The part of the SDK's client a turn uses: a test stands in for the SDK and its child process here."""

    async def connect(self) -> None:
        """Start the loop's process."""

    async def query(self, prompt: Any) -> None:
        """Send the turn's message."""

    def receive_response(self) -> AsyncIterator[Any]:
        """The loop's messages up to the turn's result."""

    async def interrupt(self) -> None:
        """Stop what the loop is doing."""

    async def spent(self) -> tuple[float, dict[str, Any]]:
        """What the loop's process has spent so far as it counts it: the dollars, and its usage by model."""

    async def withdraw(self, sent: str) -> bool:
        """Take back a message handed to the loop, by its `uuid`; whether it was taken back before the loop read it."""

    async def lower_effort(self, effort: str) -> None:
        """Have the requests from the next on ask for this effort."""

    async def disconnect(self) -> None:
        """End the loop's process."""


Loop = Callable[[ClaudeAgentOptions], LoopClient]


class ProgramClient(ClaudeSDKClient):
    """The SDK's client, which also asks the program what the turn has spent (`spent`) and takes messages back (`withdraw`).

    The Python client has no method for either control request, so each is
    sent on the client's own control channel (`ask`).
    """

    async def ask(self, request: dict[str, Any]) -> dict[str, Any]:
        """Send the program a control request and return its answer, waiting no longer than `ASK_SECONDS`.

        Raises:
            CLIConnectionError: The client is not connected.
            Exception: The program answered with an error, or not in time (the SDK's own control-request errors).
        """
        if self._query is None:
            raise CLIConnectionError("Not connected. Call connect() first.")
        return await self._query._send_control_request(request, timeout=ASK_SECONDS)

    async def spent(self) -> tuple[float, dict[str, Any]]:
        """What the program's process has spent, in dollars and by model, as the program counts it.

        It is the program's answer to the control request `get_usage`: the
        sum and the usage by model its result reports as `total_cost_usd` and
        `model_usage` when the turn ends, which the turn is charged by
        (`billed`), so the cap and the charge are one figure. It counts every request of the process, its subagents' and
        the ones its own tools make beside the steps (a web search, a fetched
        page's summary, a compaction), none of which the stream reports the
        usage of whole: a subagent's reply is forwarded with the usage its
        request began with. A resumed session's figure starts again at
        nothing in each process, as its charge does, so the cap is the
        turn's. `skip_behaviors` spares the program the scan of its local
        transcripts that the answer's `behaviors` section takes.

        Raises:
            CLIConnectionError: The client is not connected.
            Exception: The program did not say (`ask`).
        """
        answer = await self.ask({"subtype": "get_usage", "skip_behaviors": True})
        session = answer["session"]
        return float(session["total_cost_usd"]), session.get("model_usage") or {}

    async def lower_effort(self, effort: str) -> None:
        """Set the effort of the session's requests from the next on (the `apply_flag_settings` control request).

        Raises:
            CLIConnectionError: The client is not connected.
            Exception: The program did not say (`ask`).
        """
        await self.ask({"subtype": "apply_flag_settings", "settings": {"effortLevel": effort}})

    async def withdraw(self, sent: str) -> bool:
        """Take back a message handed to the program, by its `uuid`: whether it was dropped before any turn read it.

        It is the control request `cancel_async_message`, which drops the
        message from the program's queue where it waits there; the answer
        names the message only where no turn can have read it.

        Raises:
            CLIConnectionError: The client is not connected.
            Exception: The program did not say (`ask`).
        """
        answer = await self.ask({"subtype": "cancel_async_message", "message_uuid": sent})
        return answer.get("cancelled") is True and answer.get("message_uuid") == sent


def loop_name(tool: str) -> str:
    """A tool's name in the loop, from the name Moody gives it: one of the loop's own, or one served under `SERVER`."""
    return BUILT_INS[tool].name if tool in BUILT_INS else f"{PREFIX}{tool}"


def moody_name(tool: str) -> str | None:
    """The name Moody gives a tool of the loop, or nothing for a tool the agent does not have."""
    if tool.startswith(PREFIX):
        return tool[len(PREFIX) :]
    return BUILT_IN_NAMES.get(tool)


def bundled_cli() -> str:
    """The `claude` program the installed SDK bundles, which is the one its version was tested with.

    Raises:
        RuntimeError: This install of the SDK bundles none.
    """
    path = Path(claude_agent_sdk.__file__).resolve().parent / "_bundled" / "claude"
    if not path.is_file():
        raise RuntimeError(
            f"claude-agent-sdk {claude_agent_sdk.__version__} bundles no claude program at {path}"
        )
    return str(path)


def unlisted_settings(skills: list[Skill]) -> str | None:
    """The CLI settings that leave a skill's description out of its list, for those offered and not listed (`Skill.listed`).

    `name-only` keeps the skill invocable by name; a skill left out of the
    `skills` option could not be opened at all.
    """
    unlisted = {skill.name: "name-only" for skill in skills if not skill.listed}
    return json.dumps({"skillOverrides": unlisted}) if unlisted else None


def carrying(server: McpSdkServerConfig, names: frozenset[str]) -> McpSdkServerConfig:
    """The in-process server with some of its tools marked to be in every request, where the program would leave each to be searched for.

    The mark is a field of the tool's `_meta` (`ALWAYS_LOAD`), which the
    program reads and the SDK's own tool definition has no place for, so it
    is added to what the server lists.
    """
    if not names:
        return server
    listing = server["instance"].get_request_handler("tools/list")

    async def marked(context: Any, params: Any) -> ListToolsResult:
        listed = await listing.handler(context, params)
        return ListToolsResult(
            tools=[
                tool.model_copy(update={"meta": {**(tool.meta or {}), ALWAYS_LOAD: True}}) if tool.name in names else tool
                for tool in listed.tools
            ]
        )

    server["instance"].add_request_handler("tools/list", listing.params_type, marked)
    return server


def child_environment(settings: Settings, workspace: Workspace, searching: bool = False) -> dict[str, str]:
    """The variables the loop's process runs with: the Anthropic key, the turn's own directories, and the loop's switches.

    The switches follow the SDK's guidance for a process that serves many
    people: no settings or memory read from the machine, no traffic but the
    model's, no work left running behind a turn's back (a subagent runs to
    its end before the step that started it returns), no subagent but the
    ones defined, and every tool's definition given to the model up front,
    unless the turn has some found by search (`searching`).
    The prompt is cached for an hour (the module's docblock). The auto-compact window bounds what a request reads (the module's
    docblock); the program takes no window under 100,000 tokens.

    A turn on the person's own key reaches Anthropic's own address: neither
    the deployment's proxy (`Settings.base_url`), which holds Moody's key,
    nor any `ANTHROPIC_` variable of the worker's own environment is given,
    so the person's key goes nowhere else.
    """
    variables = {
        "ANTHROPIC_API_KEY": settings.key,
        "HOME": str(workspace.home),
        "TMPDIR": str(workspace.scratch),
        "PATH": os.defpath,
        "CLAUDE_CONFIG_DIR": str(workspace.config),
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
        "CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS": "1",
        "ENABLE_TOOL_SEARCH": "true" if searching else "false",
        "CLAUDE_CODE_AUTO_COMPACT_WINDOW": str(settings.context_tokens),
        "ENABLE_PROMPT_CACHING_1H": "1",
        "CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY": str(CALLS_AT_ONCE),
        TURN_VARIABLE: workspace.token,
    }
    if settings.base_url and not settings.own_key:
        variables["ANTHROPIC_BASE_URL"] = settings.base_url
    for name in sorted(settings.passed):
        if settings.own_key and name.startswith("ANTHROPIC_"):
            continue
        if name in os.environ:
            variables[name] = os.environ[name]
    return variables


class Workspace:
    """The directories of one turn: the project's working directory, and a private one for the loop's process.

    The working directory is `<root>/<project id>`, the same path wherever the
    turn runs, made empty for the turn and given a copy of the project's
    skills under `.claude/skills`. Everything else the process writes (its
    configuration, its home, its temporary files) and the launcher it is
    started through are in a directory of the turn's own. Both are removed
    when the turn is over.
    """

    def __init__(self, root: str, project_id: str) -> None:
        self.directory = Path(root) / project_id
        self.private: Path | None = None
        self.token = secrets.token_hex(16)

    def __enter__(self) -> Workspace:
        shutil.rmtree(self.directory, ignore_errors=True)
        self.skills.mkdir(parents=True)
        self.private = Path(tempfile.mkdtemp(prefix="moody-turn-"))
        for directory in (self.home, self.config, self.scratch):
            directory.mkdir()
        return self

    def __exit__(self, *_: Any) -> None:
        shutil.rmtree(self.directory, ignore_errors=True)
        if self.private is not None:
            shutil.rmtree(self.private, ignore_errors=True)

    @property
    def skills(self) -> Path:
        """Where the loop finds the project's skills, and the one folder it may read."""
        return self.directory / ".claude" / "skills"

    @property
    def home(self) -> Path:
        return self.inner("home")

    @property
    def config(self) -> Path:
        return self.inner("config")

    @property
    def scratch(self) -> Path:
        return self.inner("tmp")

    def inner(self, name: str) -> Path:
        if self.private is None:
            raise RuntimeError(
                "the turn's directories are made when its workspace is entered"
            )
        return self.private / name

    def offer(self, skills: list[Skill]) -> None:
        """Copy the skills the project is offered into the working directory, each but the files only scripts use.

        A turn copies every skill it is offered, opened or not, so what the
        loop's tools never read stays out (`SCRIPT_FILES`): a vendored
        skill's fonts, archives, and schemas, megabytes that its scripts use
        in the agent's workspace (`definitions.WORKSPACE_SKILLS`) and the
        Read tool cannot show. A vendored skill's `SKILL.md` is written as
        the model reads it, its overlay's text before upstream's
        (`definitions.skill_document`), and so are one the operator described
        anew (`controls.py`) and a skill of the person's account, which has
        no directory to copy (`definitions.account_skill`).
        """
        for skill in skills:
            copy = self.skills / skill.name
            if skill.account:
                copy.mkdir()
            else:
                shutil.copytree(skill.directory, copy, ignore=shutil.ignore_patterns(*SCRIPT_FILES))
            if skill.upstream or skill.account or skill.redescribed or skill.moved:
                (copy / "SKILL.md").write_text(skill_document(skill))

    def launcher(self, cli: str, names: list[str]) -> str:
        """Write the program the SDK starts in place of the loop's, and return its path.

        It starts the loop's program with the named variables as it was
        handed them and nothing else: `env -i` clears the environment the SDK
        passed down. It holds names only, never a value, so the key is in no
        file. The SDK also runs it once outside the turn, to ask the program's
        version, with whatever environment this process has; started without
        the turn's own mark (`TURN_VARIABLE`), it lets no variable through at
        all.
        """
        passed = [name for name in names if name != TURN_VARIABLE]
        for name in passed:
            if not name.replace("_", "A").isalnum() or name[0].isdigit():
                raise ValueError(f"{name!r} is not a variable's name")
        script = "\n".join(
            [
                "#!/bin/sh",
                f'set -- {shlex.quote(cli)} "$@"',
                f'if [ "$(printenv {TURN_VARIABLE})" = {self.token} ]; then',
                f"    for name in {' '.join(passed)}; do",
                '        if value=$(printenv "$name"); then set -- "$name=$value" "$@"; fi',
                "    done",
                "fi",
                'exec env -i "$@"',
                "",
            ]
        )
        path = self.inner("claude")
        path.write_text(script)
        path.chmod(0o700)
        return str(path)


class TurnLoop(BaseTurn):
    """One turn on the SDK's loop: its configuration, its tools' calls, its hooks, and the events it becomes."""

    loop = CLAUDE_SDK

    def __init__(
        self,
        host: Host,
        turn: Any,
        brief: Brief,
        settings: Settings,
        activities: dict[str, str],
    ) -> None:
        super().__init__(
            host,
            turn,
            brief.subagents,
            activities,
            settings.turn_limit,
            settings.budget_usd,
            settings.own_key,
            settings.limit_usd,
            settings.by_credits,
        )
        self.brief = brief
        self.specs = {spec.name: spec for spec in brief.tools}
        # What each call is judged by: the operations (`merged.py`), and the tools that are one themselves
        self.judged = {name: spec for name, spec in self.specs.items() if name not in merged.MERGED}
        self.judged.update({spec.name: spec for spec in brief.operations})
        self.schemas = {name: spec.input_schema for name, spec in self.judged.items()}
        self.settings = settings
        self.calls: dict[str, Call] = {}
        # Calls of Moody's tools the loop announced (its hook before a tool runs), by tool and input, for the
        # handler that runs them
        self.announced: dict[tuple[str, str], deque[Call]] = {}
        # Calls after which the turn ends
        self.ending: set[str] = set()
        self.running = 0
        self.nudged = False
        self.failure: str | None = None
        self.crashed = False
        self.result: ResultMessage | None = None
        # The model the agent's last answer came from: the turn's own, or the one the loop fell back to
        self.answered_by = ""
        self.client: LoopClient | None = None
        self.interrupted = False
        # Whether the program is answering, so a queued message handed to it now is answered in this turn
        self.answering = True
        # The queued messages handed to the program and not yet taken in, by the uuid each was sent with
        self.handed: dict[str, Queued] = {}
        # The agent's own requests across the program's turns, and whether one went past the person's limit
        self.steps = 0
        self.over = False
        # Whether the turn has spent what it may (`reached_cap`), and whether the program could not say what it spent
        self.overspent = False
        self.uncounted = False
        # The calls whose end or refusal a hook weighed the cap at, so their results are not weighed again (`weighed`)
        self.hooked: set[str] = set()
        # The tasks of the running turn, beside the reading of the program's messages
        self.tasks: TaskGroup | None = None
        # What the finished and cut requests the stream showed cost, what the program last said it spent, whether a
        # reply was cut short, and, while one that only thought is interrupted, what says the interrupt was taken
        self.streamed = 0.0
        self.said_spent = 0.0
        self.cut = False
        self.redirecting: anyio.Event | None = None
        # The skills whose text the resumed conversation still holds (`opened_guides`), none once it is compacted
        self.guides: set[str] = set()

    # What the loop is given

    def options(self) -> ClaudeAgentOptions:
        """The loop's configuration for this turn.

        The program takes one effort for a session as it starts, so the turn
        keeps the one its project called for then (`agent.Agent.developing`).
        A subagent would inherit it, so each is told its own. Where some tools
        wait on the shelf (`toolbox`), the program lists those by name alone,
        gives the agent its own search tool, and is handed the definitions a
        skill or an app uses as it is opened (`toolbox.Openings`). A subagent
        is given no search tool, so the program carries every tool of its role.
        """
        brief, settings, workspace = self.brief, self.settings, self.brief.workspace
        workspace.offer(brief.skills)
        searching = any(tool.searched for tool in brief.tools)
        variables = child_environment(settings, workspace, searching)
        model = settings.known(settings.model)
        allowed = self.affordable_tokens(0.0, model.price.output / 1_000_000) if model is not None else None
        if allowed is not None and allowed < min(model.max_output or REPLY_TOKENS, REPLY_TOKENS):
            variables["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(allowed)
        kept = [built_in.name for name, built_in in BUILT_INS.items() if searching or name != "tool_search"]
        found = [BUILT_INS["tool_search"].name] if searching else []
        openings = toolbox.Openings(brief.tools, PREFIX)
        return ClaudeAgentOptions(
            tools=[SUBAGENT_TOOL, *kept],
            allowed_tools=[
                # A tool with an action that asks is asked about at each call, and `permit` lets the others run
                *(loop_name(tool.name) for tool in brief.tools if all(
                    op in brief.unasked for op in [op for op in self.judged if merged.offered(op) == tool.name] or [tool.name]
                )),
                BUILT_INS["web_search"].name,
                BUILT_INS["web_fetch"].name,
                *found,
            ],
            # A step never copies the whole conversation into a subagent: a subagent is handed one job
            disallowed_tools=[f"{SUBAGENT_TOOL}(fork)"],
            system_prompt={"type": "custom", "prompt": brief.system, "snapshot": False},
            mcp_servers={
                SERVER: carrying(
                    create_sdk_mcp_server(SERVER, tools=[self.served(tool) for tool in brief.tools]),
                    frozenset(tool.name for tool in brief.tools if searching and not tool.searched),
                )
            },
            strict_mcp_config=True,
            permission_mode="default",
            can_use_tool=self.permit,
            hooks={
                "PreToolUse": [HookMatcher(hooks=[self.before], timeout=HOOK_SECONDS, on_failure="block")],
                "PostToolUse": [HookMatcher(hooks=[self.after], timeout=HOOK_SECONDS)]
                + ([HookMatcher(matcher=openings.matcher, hooks=openings.hooks())] if searching else []),
                "PostToolUseFailure": [HookMatcher(hooks=[self.after_failure])],
                "Stop": [HookMatcher(hooks=[self.stopping], timeout=HOOK_SECONDS)],
                "PreCompact": [HookMatcher(hooks=[self.compacting])],
            },
            agents={
                subagent.name: AgentDefinition(
                    description=subagent.description,
                    prompt=subagent.prompt,
                    tools=[loop_name(tool) for tool in subagent.tools]
                    + ([BUILT_INS["read"].name] if subagent.skills else []),
                    skills=list(subagent.skills) or None,
                    model=subagent.model,
                    effort=settings.helper_effort,
                )
                for subagent in brief.subagents
            }
            or None,
            skills=[skill.name for skill in brief.skills],
            settings=unlisted_settings(brief.skills),
            setting_sources=["project"],
            cwd=str(workspace.directory),
            cli_path=workspace.launcher(
                settings.cli or bundled_cli(), [*variables, *SDK_VARIABLES]
            ),
            env=variables,
            model=settings.model,
            fallback_model=settings.fallback_model or None,
            effort=settings.opening_effort if self.turn.developing else settings.effort,
            thinking={"type": "adaptive", "display": "summarized"}
            if settings.thinking
            else {"type": "disabled"},
            max_turns=settings.turn_limit,
            max_buffer_size=MESSAGE_BYTES,
            include_partial_messages=True,
            forward_subagent_text=True,
            verbatim_prompts=True,
            session_store=brief.store,
            session_store_flush="eager",
            session_id=None if brief.resume else brief.session,
            resume=brief.session if brief.resume else None,
            stderr=lambda line: print(f"loop: {line}"),
        )

    async def opened_guides(self) -> set[str]:
        """The skills whose whole text the conversation this turn resumes still holds, as their files read now.

        Within a turn the program itself does not give a skill's text twice,
        but it does in the next turn's process. So the session's transcript is
        read as the turn begins, along the chain of messages the program
        resumes, back to the last compaction, for the message the program
        added as it opened a skill. A skill counts only where that text is its
        file's, to the character, without the front matter. A read of a
        skill's file is left alone, since the program may clear old results
        from what it sends.
        """
        workspace = self.brief.workspace
        key: SessionKey = {
            "project_key": project_key_for_directory(workspace.directory), "session_id": self.brief.session,
        }
        entries = await self.brief.store.load(key) or []
        by_id = {entry["uuid"]: entry for entry in entries if entry.get("uuid")}
        chain: list[dict[str, Any]] = []
        entry = next((one for one in reversed(entries) if one.get("type") in ("user", "assistant")), None)
        while entry is not None and entry.get("subtype") != "compact_boundary":
            chain.append(entry)
            entry = by_id.pop(entry.get("parentUuid") or "", None)
        asked: dict[str, str] = {}
        found: set[str] = set()
        for entry in reversed(chain):
            content = (entry.get("message") or {}).get("content")
            blocks = content if isinstance(content, list) else []
            for block in blocks:
                if block.get("type") == "tool_use" and block.get("name") == BUILT_INS["skill"].name:
                    asked[block["id"]] = str((block.get("input") or {}).get("skill", ""))
            name = asked.get(entry.get("sourceToolUseID") or "")
            if name and entry.get("isMeta") and any(skill.name == name for skill in self.brief.skills):
                text = "".join(block.get("text", "") for block in blocks if block.get("type") == "text")
                body = (workspace.skills / name / "SKILL.md").read_text(errors="replace")
                body = body.split("\n---", 1)[-1] if body.startswith("---") else body
                head, _, given = text.partition("\n\n")
                if head.startswith("Base directory for this skill:") and given.strip() == body.strip():
                    found.add(name)
        return found

    async def compacting(self, given: Any, call_id: str | None, _: Any) -> dict[str, Any]:
        """As the program is about to summarize the conversation: forget which skills' texts it held."""
        if not given.get("agent_id"):
            self.guides = set()
        return {}

    def served(self, spec: ToolSpec) -> SdkMcpTool[Any]:
        """One of Moody's tools as the in-process server offers it, marked to run beside its step's others where it may (the module's docblock)."""

        async def handler(arguments: dict[str, Any]) -> dict[str, Any]:
            return await self.handle(spec.name, arguments)

        return SdkMcpTool(
            name=spec.name,
            description=spec.description,
            input_schema=spec.input_schema,
            handler=handler,
            annotations=ToolAnnotations(
                readOnlyHint=spec.together, maxResultSizeChars=RESULT_CHARACTERS
            ),
        )

    # The turn

    async def run(self, loop: Loop) -> None:
        """Run the turn on the loop until it ends, is stopped, or fails, and write what it cost.

        The turn reads the program's turns until one ends with nothing handed
        to it left to answer (`goes_on`); a turn of the program's that does
        not begin in `FOLLOW_UP_SECONDS` ends it.
        """
        client = self.client = loop(self.options())
        try:
            if self.brief.resume:
                self.guides = await self.opened_guides()
            await client.connect()
            await client.query(self.message())
            async with anyio.create_task_group() as tasks:
                self.tasks = tasks
                tasks.start_soon(self.watch)
                deadline = math.inf
                while True:
                    result = None
                    with anyio.CancelScope(deadline=deadline) as waiting:
                        async for message in client.receive_response():
                            waiting.deadline = math.inf
                            await self.consume(message)
                            if isinstance(message, ResultMessage):
                                result = message
                    if result is not None and self.redirecting is not None and await self.redirect_read(client):
                        deadline = anyio.current_time() + FOLLOW_UP_SECONDS
                        continue
                    if result is None or not self.goes_on(result):
                        break
                    deadline = anyio.current_time() + FOLLOW_UP_SECONDS
                    await self.hand_over()
                tasks.cancel_scope.cancel()
        except BaseException:
            self.crashed = True
            raise
        finally:
            with anyio.CancelScope(shield=True):
                await client.disconnect()
                # A tool the loop gave up on still runs to its own end, and its events belong to this turn
                while self.running:
                    await anyio.sleep(WATCH_SECONDS)
                await self.finish()

    async def redirect_read(self, client: LoopClient) -> bool:
        """Once a reply that only thought is interrupted and its turn over: send the program the note to act on.

        Nothing is sent where the turn was stopped or has spent what it may.
        Returns whether the note was sent, and so whether an answer comes.
        """
        interrupted, self.redirecting = self.redirecting, None
        assert interrupted is not None
        await interrupted.wait()
        await self.blocks.settle()
        if self.turn.stopped.is_set() or self.overspent or self.uncounted:
            return False
        if self.lowered:
            try:
                await client.lower_effort(LOWERED_EFFORT)
            except Exception as error:  # the turn goes on at the effort it had
                print(f"loop: the effort could not be lowered: {error!r}")
        self.answering = True
        await client.query(self.note(ACT_NOTE))
        return True

    async def note(self, text: str) -> AsyncIterator[dict[str, Any]]:
        """A note of the system's as the loop takes a message."""
        yield {
            "type": "user",
            "message": {"role": "user", "content": [{"type": "text", "text": text}]},
            "parent_tool_use_id": None,
            "uuid": str(uuid.uuid4()),
        }

    # What a reply costs while it streams (`BaseTurn.police`)

    def meter(self, message: StreamEvent) -> None:
        """Follow the cost and the thinking of the replies the program streams, the agent's and a subagent's apart."""
        who, event = message.parent_tool_use_id, message.event
        kind = event.get("type")
        now, rate = time.monotonic(), self.turn.config.agent_output_rate
        if kind == "message_start":
            self.landed(who)
            started = event.get("message") or {}
            model = self.settings.known(started.get("model") or self.settings.model)
            used = started.get("usage") or {}
            reading = Usage(
                input_tokens=used.get("input_tokens") or 0,
                cache_read_tokens=used.get("cache_read_input_tokens") or 0,
                cache_write_tokens=used.get("cache_creation_input_tokens") or 0,
            )
            self.flights[who] = Flight(
                priced(model, reading) if model else 0.0,
                model.price.output / 1_000_000 if model else 0.0,
                lambda: self.end_reply(who),
                self.settings.effort,
                now,
            )
            return
        flight = self.flights.get(who)
        if flight is None:
            return
        if kind == "content_block_start" and (event.get("content_block") or {}).get("type") != "thinking":
            flight.acts("", now, rate)
        elif kind == "content_block_delta":
            delta = event.get("delta") or {}
            if delta.get("type") == "thinking_delta":
                flight.thinks(delta.get("thinking", ""))
            elif delta.get("type") in ("text_delta", "input_json_delta"):
                flight.acts(delta.get("text") or delta.get("partial_json") or "", now, rate)
        elif kind == "message_delta" and (event.get("usage") or {}).get("output_tokens") is not None:
            flight.output_tokens = int(event["usage"]["output_tokens"])
        elif kind == "message_stop":
            self.landed(who)

    def landed(self, who: str | None) -> None:
        """Count a reply that is over, at the output its stream reported or else at the estimate it was watched by."""
        flight = self.flights.pop(who, None)
        if flight is None:
            return
        if flight.output_tokens is not None:
            self.streamed += flight.input_usd + flight.output_tokens * flight.output_usd
        else:
            self.streamed += flight.cost(time.monotonic(), self.turn.config.agent_output_rate)

    def spent_usd(self) -> float:
        return max(self.said_spent, self.streamed)

    def can_redirect(self, agent_id: str | None) -> bool:
        return agent_id is None

    def end_reply(self, who: str | None) -> None:
        """Interrupt the program to end a reply: at the cap for good, and for one that only thought to send it on."""
        flight = self.flights.get(who)
        if flight is None or self.tasks is None:
            return
        self.cut = True
        if flight.why == "cap":
            self.overspent = True
            self.landed(who)
            self.tasks.start_soon(self.interrupted_at_cap)
            return
        self.landed(who)
        self.redirecting = anyio.Event()
        self.tasks.start_soon(self.redirect, self.redirecting)

    async def redirect(self, taken: anyio.Event) -> None:
        """Interrupt the reply that only thought, and say so once the program took it (`redirect_read`)."""
        try:
            if self.client is not None:
                await self.client.interrupt()
        except Exception as error:  # a reply that could not be interrupted runs on under the cap
            print(f"loop: a reply could not be interrupted: {error!r}")
        finally:
            taken.set()

    async def message(self) -> AsyncIterator[dict[str, Any]]:
        """The turn's message as the loop takes one: the person's words and the project's state, as blocks.

        Its `uuid` is what has the program list the messages it took in on
        everything it reports of the turn, from the first, which is how a
        queued message is known to be read.
        """
        yield {
            "type": "user",
            "message": {"role": "user", "content": self.brief.prompt},
            "parent_tool_use_id": None,
            "uuid": str(uuid.uuid4()),
        }

    async def queued(self, queued: Queued, sent: str) -> AsyncIterator[dict[str, Any]]:
        """A message the person queued as the loop takes one: the turn's own shape, with its priority and `uuid`.

        Its content is its words, then the files it attaches as the turn's
        first message lists them, with the image blocks of the first few
        pictures (`BaseTurn.content`).
        """
        yield {
            "type": "user",
            "message": {"role": "user", "content": await self.content(queued)},
            "parent_tool_use_id": None,
            "priority": queued.priority,
            "uuid": sent,
        }

    async def arrived(self, fresh: list[Queued]) -> None:
        """Hand the program what the person queued, as it arrives."""
        await self.hand_over()

    async def hand_over(self) -> None:
        """Hand the program every queued message not handed yet, while it is answering.

        A message is counted as handed before it is written, so a result that
        arrives while it is on its way still finds it waiting to be answered.
        """
        while self.answering and self.inbox and self.client is not None and not self.turn.stopped.is_set():
            queued, sent = self.inbox.pop(0), str(uuid.uuid4())
            self.handed[sent] = queued
            await self.client.query(self.queued(queued, sent))

    async def took(self, uuids: list[str]) -> None:
        """Record as read each handed message the program says it took in."""
        for sent in uuids:
            queued = self.handed.pop(sent, None)
            if queued is not None:
                await self.record_read(queued)

    def goes_on(self, result: ResultMessage) -> bool:
        """Whether the turn reads on past a result of the program's: it holds messages of this turn not taken in yet.

        The program starts a turn of its own for those, so the person's turn
        reads on into it, unless the person stopped it, it ended on an error
        or a limit, or it has taken the steps the person allows or spent what
        it may (which the hook at the end of each of the program's turns
        asks, `stopping`). A program
        that does not list the messages it took in is not read past, since
        nothing would tell when they were.
        """
        going = bool(
            self.handed
            and not result.is_error
            and result.user_message_uuids is not None
            and not self.turn.stopped.is_set()
            and not self.interrupted
            and self.steps < self.turn_limit
            and not self.overspent
        )
        self.answering = going
        return going

    async def stop(self) -> None:
        """Interrupt the loop, once the person has stopped the turn or its time has run out."""
        await self.interrupt()

    def halted(self) -> bool:
        """Whether the turn makes no further call: it was stopped or ran out of time, or its loop was interrupted or broke."""
        return super().halted() or self.interrupted or self.crashed

    async def interrupt(self) -> None:
        """Have the loop stop what it is doing, once."""
        if self.client is not None and not self.interrupted:
            self.interrupted = True
            await self.client.interrupt()

    async def finish(self) -> None:
        """Close what the turn left open, say why it ended where that is not the answer itself, and write its cost."""
        await self.blocks.settle()
        for who in list(self.flights):
            self.landed(who)
        stopped = await self.close()
        result = self.result
        problem = None if stopped or self.crashed else self.problem(result)
        if self.turn.timed_out and (self.over or self.overspent):
            # A limit the turn reached as its time ran out ended it first (`time_reached`)
            problem = self.steps_reached() if self.over else self.budget_reached()
        problem = self.time_reached(problem)
        by_model = (result.model_usage if result else None) or {}
        used = list(by_model.values())
        await self.report(
            problem,
            uncached_tokens=sum(model.get("inputTokens", 0) for model in used),
            cache_read_tokens=sum(model.get("cacheReadInputTokens", 0) for model in used),
            cache_write_tokens=sum(model.get("cacheCreationInputTokens", 0) for model in used),
            output_tokens=sum(model.get("outputTokens", 0) for model in used),
            # The program may not count a reply that was cut short, which the stream's own count holds
            cost_usd=max(
                billed((result.total_cost_usd if result else None) or 0.0, by_model, self.settings.known),
                self.streamed if self.cut else 0.0,
            ),
            model=self.answered_by or self.settings.model,
        )

    def problem(self, result: ResultMessage | None) -> dict[str, Any] | None:
        """The `error` event of a turn that ended some other way than the agent finishing, or nothing.

        A turn that reached one of its person's limits says which and how
        much, and names it in `limit`, so the page can offer the setting
        beside the message.
        """
        if result is None or self.uncounted:
            return self.broken()
        if result.subtype == "error_max_turns" or self.over:
            return self.steps_reached()
        if self.overspent:
            return self.budget_reached()
        if result.stop_reason == "refusal":
            return self.declined()
        if self.failure is not None:
            print(
                f"loop: the model could not be asked ({self.failure}): {result.result}"
            )
            return self.failed(self.failure)
        if result.is_error:
            print(
                f"loop: the turn ended as {result.subtype} ({result.terminal_reason}): {result.errors or result.result}"
            )
            return self.broken()
        return None

    # What comes back

    async def consume(self, message: Any) -> None:
        """Turn one message of the loop into the turn's events.

        Whatever lists the messages the program took in records the queued
        ones among them as read. A result stops the turn handing messages
        over before anything else is done with it, so nothing is handed after
        it unless the turn reads on (`goes_on`).
        """
        if isinstance(message, ResultMessage):
            self.answering = False
        taken = (
            message.data.get("user_message_uuids")
            if isinstance(message, SystemMessage)
            else getattr(message, "user_message_uuids", None)
        )
        if taken:
            await self.took(taken)
        # What the program did on its own side that Moody's loop does in its code, counted the same
        if isinstance(message, SystemMessage) and message.subtype == "api_retry":
            self.turn.netted("retry")
        if isinstance(message, SystemMessage) and message.subtype in ("model_fallback", "model_refusal_fallback"):
            self.turn.netted("fallback")
        if isinstance(message, StreamEvent):
            self.meter(message)
            if message.parent_tool_use_id is None and message.event.get("type") == "message_start":
                await self.stepped()
            await self.blocks.stream(message.event)
        elif isinstance(message, AssistantMessage):
            await self.said(message)
        elif isinstance(message, UserMessage):
            await self.answered(message)
            await self.weighed(message)
        elif isinstance(message, TaskStartedMessage):
            await self.cards.start(
                message.tool_use_id or message.task_id,
                message.task_id,
                message.data.get("subagent_type") or message.task_type or "agent",
                message.description,
            )
        elif isinstance(message, TaskProgressMessage):
            await self.cards.progress(message.task_id, *measured(message.usage))
        elif isinstance(message, TaskNotificationMessage):
            await self.cards.end(
                message.task_id, message.status, *measured(message.usage)
            )
        elif isinstance(message, TaskUpdatedMessage):
            if message.status in TERMINAL_TASK_STATUSES:
                await self.cards.end(message.task_id, message.status)
        elif isinstance(message, ResultMessage):
            self.result = message

    async def stepped(self) -> None:
        """Count a request of the agent's own, and interrupt the program at one the turn may not make.

        That is one past the person's limit of steps, or one after the turn
        spent what it may, which a request the hooks could not keep from
        starting is (`weighed`). The program stops a turn of its own at the
        limit of steps by itself; this is for the turns it starts for the
        person's messages, each of which it counts from nothing.
        """
        self.steps += 1
        self.quiet += 1
        if self.steps > self.turn_limit:
            self.over = True
        if self.over or self.overspent or self.uncounted:
            await self.interrupt()

    async def reached_cap(self) -> bool:
        """Whether the turn has spent what its model may cost, as the program counts it (`ProgramClient.spent`).

        Once it has, the program is not asked again, and the messages handed
        to it that it has not begun reading are taken back (`take_back`). A
        program that cannot say what it spent cannot be let spend on: the
        turn stops as one that broke on Moody's side (`uncounted`), and the
        operator's log says why.
        """
        if self.overspent or self.uncounted or self.client is None:
            return self.overspent or self.uncounted
        try:
            spent = billed(*await self.client.spent(), self.settings.known)
        except Exception as error:  # whatever kept the count from the turn, it does not spend unchecked
            print(f"loop: the program did not say what the turn has spent, so the turn stops: {error!r}")
            self.uncounted = True
        else:
            self.said_spent = spent
            if spent < self.budget_usd:
                return False
            self.overspent = True
        await self.take_back()
        return True

    async def take_back(self) -> None:
        """Take back from the program every message handed to it that it has not begun reading, and hand it no more.

        Left with the program, such a message starts a turn of the program's
        own once this one ends, a request past the cap; taken back, it is
        unread, so it starts the person's next turn (`agent.Agent.run`). One
        the program had begun reading is left to it, and the turn does not
        read on into what it starts (`goes_on`).
        """
        self.answering = False
        for sent in list(self.handed):
            try:
                withdrawn = self.client is not None and await self.client.withdraw(sent)
            except Exception as error:  # a message not taken back is one the program may answer; the turn still ends
                print(f"loop: a message handed to the program could not be taken back: {error!r}")
                continue
            if withdrawn:
                self.handed.pop(sent, None)

    async def weighed(self, message: UserMessage) -> None:
        """Weigh what the turn has spent once a step's results are in, for a step no hook weighed.

        A hook weighs every call that ran or was refused (`hooked`), before
        the program goes on; a call no hook saw (one of a tool there is none
        of) leaves its step to be weighed here, beside the reading of the
        program's messages (the module's docblock), and past the cap the
        turn is interrupted at once.
        """
        if isinstance(message.content, str) or self.tasks is None:
            return
        calls = {block.tool_use_id for block in message.content if isinstance(block, ToolResultBlock)}
        if calls and not calls <= self.hooked:
            self.tasks.start_soon(self.interrupted_at_cap)

    async def interrupted_at_cap(self) -> None:
        """Interrupt the turn where it has spent what it may."""
        if self.overspent:
            await self.take_back()
            await self.interrupt()
        elif await self.reached_cap():
            await self.interrupt()

    async def said(self, message: AssistantMessage) -> None:
        """Take a block of an answer: the agent's own, or a subagent's."""
        agent_id = (
            self.cards.agent_of(message.parent_tool_use_id)
            or message.parent_tool_use_id
        )
        if message.error is not None:
            # The loop reports a failed request as text in the model's place; `finish` tells the person
            self.failure = message.error
            return
        if message.parent_tool_use_id is None and message.model:
            self.answered_by = message.model
        for block in message.content:
            if isinstance(block, (TextBlock, ThinkingBlock)):
                kind, words = (
                    ("text", block.text)
                    if isinstance(block, TextBlock)
                    else ("thinking", block.thinking)
                )
                if message.parent_tool_use_id is None:
                    if kind == "text" and words.strip():
                        self.quiet = 0
                    await self.blocks.finished(message.message_id, kind, words)
                elif words.strip():
                    await self.emit(kind, self.owned({"text": words}, agent_id))
                    await self.cards.doing(
                        agent_id,
                        "thinking",
                        "Thinking"
                        if kind == "thinking"
                        else words.strip().splitlines()[0],
                    )
            elif isinstance(block, ToolUseBlock):
                if block.name == SUBAGENT_TOOL:
                    self.cards.spawned(block.id, message.message_id)
                self.linked(block, message.message_id, agent_id)
                self.call(block.id).seen.set()

    def linked(self, block: ToolUseBlock, message_id: str | None, agent_id: str | None) -> None:
        """Note a call of one of Moody's tools among those of its message (`BaseTurn.link`), over at once where its input is wrong.

        The SDK's server refuses an input that fails the tool's schema before
        any handler of Moody's hears of it, and the program reports the
        refusal with the results of the calls beside it, which may be waiting
        for this one.
        """
        name = moody_name(block.name) or ""
        op, given = merged.operation(name, block.input)
        spec = self.judged.get(op) or self.specs.get(name)
        if spec is None or message_id is None:
            return
        self.link(message_id, agent_id, block.id, spec.name, given)
        if block.id in self.links and self.links[block.id].keeps:
            try:
                jsonschema.validate(given, spec.input_schema)
            except jsonschema.ValidationError:
                self.link_over(block.id, False)

    def call(self, call_id: str) -> Call:
        """What is known of a call, from wherever it is heard of first: the block that makes it, or the hook before it."""
        return self.calls.setdefault(call_id, Call(call_id))

    async def answered(self, message: UserMessage) -> None:
        """Close the calls a message of results answers that their own tool did not close."""
        if isinstance(message.content, str):
            return
        for block in message.content:
            if not isinstance(block, ToolResultBlock):
                continue
            self.link_over(block.tool_use_id, not block.is_error)
            if block.tool_use_id not in self.open:
                continue
            words = (
                block.content
                if isinstance(block.content, str)
                else " ".join(
                    part.get("text", "")
                    for part in block.content or []
                    if isinstance(part, dict)
                )
            )
            if block.is_error:
                await self.cards.doing(
                    self.open[block.tool_use_id],
                    "confused",
                    words.strip() or "A call failed",
                )
            await self.end_call(
                block.tool_use_id,
                not block.is_error,
                " ".join(words.split())[:200] or "Done",
            )

    # Moody's tools

    async def handle(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run one call of one of Moody's tools on a thread and give the loop its result.

        The call is the one the loop announced for this tool and input
        (`before`), which names it and the subagent making it, and whose
        `tool_start` is written by then. The SDK's server hands a handler the
        call's input alone, not which of the program's calls it is, so calls
        of a step that run at once are told apart by their tool and input, in
        the order announced: only two calls of one step with the same tool and
        the same input can trade places, and those show the same title on the
        page. A call the loop cancels (the turn stopped) still runs to its end
        here: the tools see the stop themselves between their own steps. A
        call that builds on others of its message waits for them first, and
        only then has its `tool_start`; one that cannot run any more is
        answered with why and never shown (`BaseTurn.built_on`).
        """
        op, given = merged.operation(name, arguments)
        waiting = self.announced.get((op, json.dumps(given, sort_keys=True)))
        call = waiting.popleft() if waiting else Call(f"call_{uuid.uuid4().hex[:24]}")
        kept = False
        try:
            lost = await self.built_on(call.call_id)
            if lost is not None:
                return {"content": [{"type": "text", "text": lost}], "is_error": True}
            if call.start is not None:
                await self.start_call(call.call_id, *call.start)
            answer = await self.ran(call, name, arguments)
            kept = not answer["is_error"]
            return answer
        finally:
            self.link_over(call.call_id, kept)

    async def ran(self, call: Call, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a call whose start is written on a thread, and give its result as the SDK's server takes one."""
        self.running += 1
        try:
            result = await anyio.to_thread.run_sync(
                self.host.run_tool,
                self.turn,
                name,
                arguments,
                call.call_id,
                call.agent_id,
            )
        finally:
            self.running -= 1
        # The tool wrote its own `tool_end`
        self.open.pop(call.call_id, None)
        if self.turn.stopped.is_set():
            # A tool's own look at the heartbeat learned of the stop before the watch did
            await self.interrupt()
        if not result.ok:
            await self.cards.doing(call.agent_id, "confused", result.summary)
        if result.ends_turn:
            self.ending.add(call.call_id)
        content = (
            [{"type": "text", "text": result.content}]
            if isinstance(result.content, str)
            else [
                {
                    "type": "image",
                    "data": block["source"]["data"],
                    "mimeType": block["source"]["media_type"],
                }
                if block.get("type") == "image"
                else {"type": "text", "text": block.get("text", "")}
                for block in result.content
            ]
        )
        return {"content": content, "is_error": not result.ok}

    # The loop's hooks

    async def before(self, given: Any, call_id: str | None, _: Any) -> dict[str, Any]:
        """Before any tool runs: refuse what the agent may not do (`admitted`), ending the work where a refused call's turn spent what it may.

        A refused call runs no hook after it, so its refusal is where the
        cap is weighed (`at_cap`), before the program asks again.
        """
        answer = await self.admitted(given, call_id)
        if not answer:
            return answer
        if call_id is not None:
            self.hooked.add(call_id)
            self.link_over(call_id, False)
        return {**answer, **await self.at_cap(given.get("agent_id"))}

    async def admitted(self, given: Any, call_id: str | None) -> dict[str, Any]:
        """Refuse what the agent may not do, and write the call's `tool_start`: nothing for a call that runs.

        A read is of a skill's file or it is refused, a subagent's never of
        one of the person's own skills, which are the agent's alone
        (`memory.py`), and a fetch is of a public address. A web search or
        fetch has the project marked as having taken in outside content
        before it runs, and is refused where the mark cannot be written
        (`agent.Turn.took_in`), so what it reads never reaches the model
        unmarked. The start is written once the block that makes the
        call has been reported, so it follows the words the model wrote before
        the call; a call of the subagent tool has no start of its own, since
        its subagent's card is what the page shows, and one that builds on
        another of its message has it as it runs (`handle`). A call of Moody's tools
        is then announced to the handler that will run it. A call the agent
        itself makes while it owes the person an answer is refused with why
        (`BaseTurn.hold`), as is one that would end the turn while it owes
        them work it can do (`BaseTurn.withheld`), both judged once the block
        that makes the call was reported, so the words the model wrote before
        it count.
        """
        name, arguments, agent_id = (
            given["tool_name"],
            given.get("tool_input") or {},
            given.get("agent_id"),
        )
        # A merged tool's call is judged and shown as its operation; a field its operation does not take, or lacks, is
        # refused where it is asked about or runs (`Host.approved`, `Host.run_tool`)
        tool, wrong = moody_name(name), None
        if tool in merged.MERGED:
            asked, (tool, arguments) = tool, merged.operation(tool, arguments)
            if tool not in self.schemas:
                wrong = merged.problem(asked, given.get("tool_input") or {}, self.schemas)
        spec = self.judged.get(tool or "") if agent_id is None else None
        ends = spec is not None and spec.ends(arguments)
        if agent_id is None and (self.unanswered or ends):
            if call_id is not None:
                with anyio.move_on_after(SEEN_SECONDS):
                    await self.call(call_id).seen.wait()
            owed = self.hold(self.steps) or await self.withheld(spec, arguments, self.steps)
            if owed is not None:
                return self.refusal(owed)
        if name == SUBAGENT_TOOL:
            return {}
        if wrong:
            return self.refusal(wrong)
        if tool is None or (tool not in BUILT_INS and (tool not in self.activities or (
            tool in merged.OFFERED and tool not in self.schemas
        ))):
            return self.refusal(f"There is no tool {name}.")
        workspace = self.brief.workspace
        if tool == "read" and not inside(
            str(arguments.get("file_path", "")), workspace.skills, workspace.directory
        ):
            return self.refusal(
                "Only the files of a skill can be read: the paths its text gives, under its base directory."
            )
        if tool == "read" and agent_id is not None and any(
            inside(str(arguments.get("file_path", "")), workspace.skills / skill.name, workspace.directory)
            for skill in self.brief.skills
            if skill.account
        ):
            return self.refusal("Only the files of a skill can be read: the paths its text gives, under its base directory.")
        if tool == "skill" and agent_id is None and arguments.get("skill") in self.guides:
            return self.refusal(GUIDE_OPEN.format(name=arguments["skill"]))
        if tool == "web_fetch" and not fetchable(str(arguments.get("url", ""))):
            return self.refusal("Only public web addresses can be fetched.")
        if tool in BUILT_INS and BUILT_INS[tool].outside:
            try:
                await anyio.to_thread.run_sync(self.turn.took_in, tool)
            except Unmarked as unmarked:
                return self.refusal(str(unmarked))
        call = self.call(call_id or f"call_{uuid.uuid4().hex[:24]}")
        call.agent_id = agent_id
        with anyio.move_on_after(SEEN_SECONDS):
            await call.seen.wait()
        expected = None
        if tool in BUILT_INS:
            title, activity = BUILT_INS[tool].title(arguments), BUILT_INS[tool].activity
        else:
            title = await anyio.to_thread.run_sync(
                self.host.title, self.turn, tool, arguments
            )
            expected = await anyio.to_thread.run_sync(
                self.host.expected_seconds, self.turn, tool, arguments
            )
            activity = self.activities[tool]
            self.announced.setdefault(
                (tool, json.dumps(arguments, sort_keys=True)), deque()
            ).append(call)
        link = self.links.get(call.call_id)
        if link is not None and link.after:
            call.start = (tool, title, activity, agent_id, expected)
        else:
            await self.start_call(call.call_id, tool, title, activity, agent_id, expected)
        return {}

    @staticmethod
    def refusal(reason: str) -> dict[str, Any]:
        """A hook's answer that keeps a tool from running, with what the model is told."""
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }

    async def at_cap(self, agent_id: str | None) -> dict[str, Any]:
        """What a hook the program waits on adds where the turn has spent what it may, or nothing.

        The agent's own step ends the turn there, as a question does, so no
        request follows it; a subagent's interrupts the turn, which the
        program reads before it asks the subagent's model again, since
        nothing ends a subagent's work alone.
        """
        if not await self.reached_cap():
            return {}
        if agent_id:
            await self.interrupt()
            return {}
        return {"continue_": False, "stopReason": CAP_REACHED}

    async def after(self, given: Any, call_id: str | None, _: Any) -> dict[str, Any]:
        """After a tool ran: end the turn where the result of one of the agent's own calls says so or the turn spent what it may, or remind it to speak.

        A turn past its cap ends here, before its next request (`at_cap`).
        Of a step's several calls, the first to end carries the reminder,
        which resets the count, so a step is reminded once.
        """
        if call_id is not None:
            self.hooked.add(call_id)
        agent_id = given.get("agent_id")
        if agent_id:
            return await self.at_cap(agent_id)
        if call_id in self.ending:
            return {
                "continue_": False,
                "stopReason": "The turn ends here: the person answers next, and their answer starts the next turn.",
            }
        capped = await self.at_cap(None)
        if capped:
            return capped
        note = await self.reminder(self.steps)
        if note is None:
            return {}
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}

    async def after_failure(self, given: Any, call_id: str | None, _: Any) -> dict[str, Any]:
        """After a call failed: interrupt the turn where it has spent what it may, before the program asks again.

        The program does not end its turn on this hook's `continue`, as it
        does on the hook after a call that ran, so the agent's own step is
        interrupted here as a subagent's is.
        """
        if call_id is not None:
            self.hooked.add(call_id)
        if await self.reached_cap():
            await self.interrupt()
        return {}

    async def stopping(self, given: Any, _: str | None, __: Any) -> dict[str, Any]:
        """As the loop is about to end one of its turns: weigh the cap, then say once what the agent owes (`BaseTurn.owed`) and which engines are still open, so it does the one and stops the others or says why not.

        The cap is weighed at the end of each of the program's turns, before
        the program starts one of its own for a message handed to it, which
        a turn at its cap takes back (`reached_cap`). A turn that spent what
        it may is not sent on: the request the note would start is one past
        its cap.
        """
        if self.turn.stopped.is_set() or await self.reached_cap():
            return {}
        # The program may ask before its last message was read here, and then gives its words itself
        self.ahead = (given.get("last_assistant_message") or "").strip()
        if self.ahead and not any(said.strip() in self.ahead for said in self.closing):
            self.weigh(self.ahead)
        else:
            self.ahead = ""
        notes = await self.owed(ending=True, step=self.steps)
        if not self.nudged and not given.get("stop_hook_active"):
            self.nudged = True
            engines = await anyio.to_thread.run_sync(self.host.open_engines, self.turn)
            if engines:
                self.turn.netted("engines_note")
                notes.append(engines_note(engines))
        return {"decision": "block", "reason": "\n\n".join(notes)} if notes else {}

    async def permit(
        self, name: str, arguments: dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow | PermissionResultDeny:
        """Decide a call the loop may not make unasked: one of the tools the person approves, or nothing the agent has.

        A call refused here runs no hook after it, so a refusal interrupts the
        turn where it has spent what it may (`reached_cap`), as it does where
        the person stopped it.
        """
        tool = name[len(PREFIX) :] if name.startswith(PREFIX) else None
        if tool is None:
            return PermissionResultDeny(
                message=f"{name} is not something this agent can do."
            )
        # `approved` turns a merged tool's call into its operation itself, and the call runs as it was written
        allowed, told = await anyio.to_thread.run_sync(
            self.host.approved, self.turn, tool, arguments, context.agent_id
        )
        if allowed:
            return PermissionResultAllow(updated_input=arguments)
        await self.end_call(context.tool_use_id or "", False, "Not approved")
        if context.tool_use_id:
            self.hooked.add(context.tool_use_id)
            self.link_over(context.tool_use_id, False)
        return PermissionResultDeny(message=told, interrupt=self.turn.stopped.is_set() or await self.reached_cap())


def measured(usage: dict[str, Any] | None) -> tuple[float | None, int | None]:
    """What a subagent's task took, as the loop reports it: seconds and tokens, or neither where it says nothing."""
    if not usage:
        return None, None
    return round(usage.get("duration_ms", 0) / 1000, 1), usage.get("total_tokens", 0)


def sdk_loop(options: ClaudeAgentOptions) -> LoopClient:
    """The loop itself: the SDK's client, which starts the `claude` program as a child of this process."""
    return ProgramClient(options)
