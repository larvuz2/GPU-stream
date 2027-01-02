# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A project's agent: its tools, what it is told, and one turn of it, run as a job the message route spawns.

The `Agent` class is here with what ties a turn together. Its tools are mixins, one module per concern:
`gates.py` (every hold before a paid or public action), `agent_library.py`,
`agent_generation.py`, `agent_video.py`, `agent_guides.py`, `agent_editing.py`, `agent_games.py`,
`agent_services.py`, `agent_engines.py`, `agent_preview.py`, `agent_shaders.py`, `agent_browser.py`,
`agent_github.py`, `agent_schedule.py`, `agent_ads.py`, and `agent_unreal.py`. Below them are
the tools' definitions (`agent_tools.py`), the prompt (`agent_prompt.py`), and what all of these share
(`agent_base.py`). Imports go from this module down, never back.

The agent's loop asks the model, decides the next step, runs it, checks the
result, and goes on, with subagents, skills loaded when the work calls for
them, and the conversation summarized as it grows. A turn runs on one of two:
the Claude Agent SDK's (`loop.py`), which runs Claude models alone, or
Moody's own (`own_loop.py`), which runs any model the deployment's keys reach;
both share what a turn is given and the events it writes (`turn.py`). Moody
is everything around the loop and is here: the tools (`TOOLS`,
`Agent.tool_<name>`), the system prompt (`system_prompt`), the project's state
at the start of each turn (`Agent.state`), which skills and subagents a
project is offered (`definitions.py`), the person's approvals
(`Agent.approved`), and the turn itself (`Agent.run`, `Agent.converse`,
`Agent.work`).

Which loop and which model a turn runs on is the person's to choose in their
settings, as far as the deployment allows (`Agent.chosen`): the loop they
chose where `Config.agent_loops` holds it, else `Config.agent_loop`, and the
model they chose where it is on offer (`models.Models`) and runs on that
loop, else the deployment's default model (`Models.default`). Both are read
as the turn begins, so a change reaches the next turn.

A turn appends events to the project's log in the order things happen
(`thinking`, `text`, `tool_start`, `tool_end`, `ask`, `plan`, `library`,
`engine`, `screen`, `preview`, `artifact`, `agent`, `approval`, `browser_request`,
`message_read`, `memory`, `usage`, `error`), and the database ends it with `turn_end`
(`moody_next_turn`), so the page that polls the log sees the whole turn. A
message the person sends while the turn works is queued under it, read as
the turn goes on (`turn.py`), and, where the turn never read it, starts the
next turn as that turn ends (`Agent.run`). A `screen` event puts an engine,
and which of its pictures, on the person's Screen panel: the agent switches
the view to what it wants them to look at, as `unreal_open` switches to the
Unreal view once the editor opens. An Unreal engine on a machine without a GPU
has no editor picture (`PICTURE_BOARD`): its screen is the page's Game view,
which the pictures `unreal_preview` makes (a `preview` marked `board`) and the
play link fill, and `unreal_editor` hands the project to a machine with the
editor's picture and back (`Sessions.run_handover`). An event a subagent caused carries its `agent_id`
(`Turn.acting`).

A project's conversation is one session of the loop
(`projects.agent_session`), whose transcript the loop mirrors to the database
as it writes it (`transcript.py`; the Moody loop's through `history.py`, under
a key of its own), so the next turn resumes it on whichever machine runs it.
A session is resumed only by the loop whose transcript has it, so a person who
switches loops starts a new session on the other one, told what was said
before (`recap`), and never resumes a transcript the other loop wrote.
Nothing of the conversation is kept here. What a turn adds to
it is the person's message followed by the project's state (`Agent.prompt`):
its name, kind, plan, library, engines, and GitHub link, which change between
turns and so are no part of the system prompt. The kind is among them because
a project may be made without one and asked it by a card (`Sessions.opening_card`);
the turn whose message locked that card reads the choice as a line after the
person's words. The state also names the engine a video is edited by code in,
which is the person's setting (`Agent.code_editor`). Each open engine is listed with its
app and whether it has a command channel, under the project folder the
engines share, so the agent knows what it can drive and where files meet.
Where an Unreal engine runs, the state also lists the Unreal projects in that
engine's workspace and which of them no `unreal_projects` call of the session
has returned yet (`Agent.unreal_state`, which reads the session back for
that), and a clone of the linked repository the engine started with that is
still running or failed, so a project just cloned is brought up without being
asked; the machine is asked only when such an engine runs. A project whose
session is new but whose log is not (it began before its session, or the
session could not be resumed) starts with a recap of the log (`recap`).

The deployment's default model is `MOODY_AGENT_MODEL`, else the catalog's
`agent.default_model`, with summarized thinking, which the page shows;
effort is configuration (`loop_settings`, `own_settings`), and lower while a
production's ideas are being found (`opening_effort`). A subagent runs on
the tier its definition names: on the SDK's loop the deployment maps it to a
Claude model, on Moody's to a model of the agent's own provider
(`Models.tier`). What one turn may spend on the model and how many steps it
may take are its person's own settings (`Sessions.limits`), read as the turn
begins; a turn that reaches one ends with an `error` event that names the
limit, so the page can offer the setting where it tells the person, and its
`usage` names the loop and the model that answered.

A person who brought their own Anthropic key (`Sessions.own_key`) has every
request of a turn on an Anthropic model made on it, the agent's, its
subagents', and its summaries' alike, at Anthropic's own address and never
through the deployment's proxy (`loop_settings`, `deployed_providers`); a
turn on another provider's model runs on Moody's key for that provider. The
turn knows which it is (`Turn.on_own_key`), and its `usage` says `own_key`
where its requests ran on the person's key. Where Anthropic refuses that key
the turn stops and says so; it never goes on with Moody's key in its place.
A person whose model is one of their own ChatGPT plan's has every request of
the turn made on that plan, with an access token of their account alone,
asked for before each request (`Sessions.chatgpt_token`); such a turn is
billed by OpenAI and charged no credits, so it is `on_own_key` too, and where
OpenAI refuses the plan the turn stops and says so, never falling back to a
model on Moody's key.

The turn's worker beats every `HEARTBEAT_SECONDS` on a thread of its own
(`moody_turn_alive`), which both shows the turn is alive, so a turn whose
worker died does not hold the project, and tells it when the person asked it
to stop; the loop is interrupted then, and a running generation, an engine's
start, and an approval each look at that answer between their own steps.

Nothing in the control plane starts a turn a second time, but Modal does: a
function's container may be preempted or crash, and Modal then runs the same
input in another. An interrupted worker therefore leaves its turn unended
(`Agent.run`), and one that finds its turn begun before it (`Agent.picked_up`)
closes the calls the first left open, so the page does not show them running,
and tells the model to go on from where the conversation stands. A generation
the first worker had sent is read, not sent again (`fal_jobs.py`).

Every tool acts as the project's user, through `Sessions`, so the agent of one
user's project reaches nothing of another's.
"""

from __future__ import annotations

import contextlib
import functools
from fnmatch import fnmatchcase
import itertools
import json
import math
import re
import time
import traceback
import uuid
from dataclasses import replace
from datetime import datetime
from pathlib import PurePosixPath
from typing import Protocol, get_args
from urllib.parse import urlsplit
from typing import TYPE_CHECKING

import anyio
import anyio.from_thread
import httpx
from claude_agent_sdk import EffortLevel, get_session_messages_from_store, project_key_for_directory
from controls import AS_SHIPPED, SAME_EFFORT
from definitions import (
    MOVED, agents_directory, account_skills, agents_for, deployed_skills, moved_skills, kind_reference, matching, opening_card, routes_card, ROUTES_SKILL, operators, read_agents, skills_for,
)
import free
from fal_queue import QueueError
from generation import IMAGE_MODELS, IMAGE_PRESETS, VIDEO_MODELS, VIDEO_PRESETS, GenerationStopped, preset_named
from github_client import GitHubError
import account_secrets
import approval
import away
import chatgpt_plan
import browser
import frames
import genui
import media_models
import merged
import media_outcomes
import memory
import replying
import schedule
import sketching
import scoring
import styles
import takes as takes_module
import timeline
import toolbox
from looking import PICTURE_BYTES, RESULT_PICTURE_BYTES
from history import PROJECT_KEY, History, shaped
from loop import Brief, Settings, TurnLoop, Workspace, sdk_loop
from models import ANTHROPIC, CHATGPT, CLAUDE_SDK, EFFORTS, OPENROUTER
from own_loop import OwnSettings, OwnTurn
from provider_anthropic import AnthropicProvider
from provider_chatgpt import ChatGPTProvider
from provider_openrouter import OpenRouterProvider
from providers import ProviderError, nearest_effort
from service import DESKTOP, KIND_FIELD, OPEN, STARTABLE, STREAMS, WORKSPACE as WORKSPACE_ID, Refused, normal_tag, setting_app, setting_skill
import relay
import voices
from transcript import Transcript
from treg import Treg
from turn import BUILT_INS, CREDITS_STOPPED, STOPPED, Job, Subagent, Unmarked
import video_look
from agent_ads import AdsTools
from agent_base import RUN_NO_VIDEO, SILENCE_HELD, TAKE_FIRST, Result, Turn, TurnStopped, log, media_kind, noted, project_folder, readable_size
from agent_browser import BrowserTools
from agent_editing import EditingTools
from agent_engines import EngineTools
from agent_games import GameTools
from agent_generation import AUDIO_NOUNS, INSTRUMENTAL_NOUN, GenerationTools
from agent_github import GitHubTools
from agent_guides import GuideTools
from agent_library import SAID_ROWS, LibraryTools, said_line, within
from agent_preview import PreviewTools, frame_place
from agent_prompt import GENERATION_STATE, SUBAGENT_NAMES, SUBAGENT_NOTE, system_prompt
from agent_schedule import HELD_CALL, ScheduleTools
from agent_services import ServiceTools
from agent_shaders import ShaderTools
from agent_tools import ADS_PLATFORMS, MEMORY_TOOLS, OUTSIDE_TOOLS, SPECS, TOOLS, misasked, offered_tools, spec_of, withheld, withheld_tools
from agent_unreal import UNREAL_TEMPLATES_KIND, UNREAL_TEMPLATE_FIELD, UnrealTools
from agent_video import DETAIL_HELD, VideoTools
from gates import ALWAYS, APPROVAL_ASK, BUILDING, CHANGES_HELD, FILE_HELD, FREE_VIDEO_TOOLS, LOOK_HELD, TIME_STOPPED, TITLED, UNANSWERED, UNSHOWN_REFERENT, WORDS_HELD, Gates, moment_of, strings_of

if TYPE_CHECKING:
    from typing import Any, Callable, Sequence
    from claude_agent_sdk import SessionKey
    from controls import Controls
    from definitions import AgentSpec, Skill
    from generation import Generator
    from loop import Loop
    from models import Model
    from providers import Provider
    from service import Catalog, Config, Sessions
    from agent_ads import AdsTools
    from agent_browser import BrowserTools
    from agent_editing import EditingTools
    from agent_engines import EngineTools
    from agent_games import GameTools
    from agent_generation import GenerationTools
    from agent_github import GitHubTools
    from agent_guides import GuideTools
    from agent_library import LibraryTools
    from agent_preview import PreviewTools
    from agent_schedule import ScheduleTools
    from agent_services import ServiceTools
    from agent_shaders import ShaderTools
    from agent_unreal import UnrealTools
    from agent_video import VideoTools
    from gates import Gates

HEARTBEAT_SECONDS = 20
# How a call ends whose worker was lost while it ran, and what the model is told as another worker takes its turn on
WORKER_LOST = "Interrupted; picking up where it was"
PICKED_UP = (
    "[The worker running this turn was replaced while you worked on this message. Go on from where the conversation "
    "stands rather than starting over. A generation you had sent may still be running: call the tool again now with the "
    "same arguments and it is picked up, not made again.]"
)
# What follows a kind's opening that asks a video's look, where the account's free clip is still to be made
CLIP_OPENS = (
    "For this person, leave out the look choice and the question above: show the picture of its strongest moment in the same reply "
    "as your first line, then ask in a line whether they want to see it move, the glimpse your state describes."
)
# The setting by which a person chooses the engine their videos are edited by code in; the catalog's entry names the
# app each of its values stands for (`apps`)
CODE_EDITOR_SETTING = "video_hyperframes"
APPROVAL_POLL_SECONDS = 1.0
# What the answer to an approval may be, and what a wait that ran out is recorded as
APPROVAL_DECISIONS = ("once", "always", "deny")
SCHEDULED_TURN = (
    "[A scheduled task the person set up earlier is running now: {title}, due {when}. Nobody is there to answer. Do "
    "all of what its instructions say, deciding as a professional would; do not ask, and do not wait on a card or a "
    "question. Look first at what was done before, and do not repeat a job already finished. Make it the lean way: with "
    "code in your workspace wherever code can make it, from what the library already holds, and with no second take of "
    "anything that works. Generate a video only where the instructions ask for generated video, once, at the size it comes in, "
    "and make a full-quality pass only where they ask for that. Stop every engine you start. {may}Anything else that "
    "needs the person's approval is refused: go on without it and say so. End with one line on what was done, with "
    "links, or on what stopped it. The person did not type these words now.]"
)
# What a subagent is told of an action of a merged tool that its role does not have
HELD_ACTION = "Your role does not have {name}. Use what it has, or put what you need in your report."
# The tools that spend the person's credits on a provider of Moody's, each refused before it reaches the provider at a
# balance of nothing (`Turn.spent_out`); `connector_call` is refused where the relay counts it (`Sessions.connector_admit`)
SPENDING_TOOLS = frozenset({
    "generate_image", "generate_video", "generate_audio", "fal_run", "media_edit", "audio_stems", "shot_redo", "shot_dialogue", "game_character", "game_prop",
    "treg_call", "brand_kit", "finish_draft",
})
# The spending tools a perk can make free, which go past a balance of nothing while any perk is in reach
# (`Sessions.perks_in_reach`), to be held to their own endpoint's room where they reserve (`Agent.reserve`)
PERK_TOOLS = frozenset({"generate_image", "generate_video", "fal_run", "media_edit", "finish_draft"})
# The tools that need a plan, or credits bought or granted, whatever they are asked for (`Sessions.paid_for`);
# `fal_run`, `media_edit`, and `treg_call` need it for a video model alone, and `engine_start` for a cloud machine,
# which each refuses where it knows. The agent's `workspace` needs none: any balance that pays its minutes opens it
PLAN_TOOLS = frozenset({"generate_video", "shot_redo", "shot_dialogue", "finish_draft"})
# The most of a project's earlier log a new session's recap carries, in events and in characters
RECAP_EVENTS = 60
# The messages made for a person while they were away that their next turn is handed, at most (`Agent.away_said`)
AWAY_HANDED = 3
RECAP_CHARACTERS = 12000
# How long carrying a file between two engines may take
SEND_SECONDS = 1800


def draft_named(draft: Any) -> str:
    """A `finish_draft` call's draft as its page line says it: the tag or take, or "the draft" where it names none."""
    named = str(draft or "").strip()
    return "the draft" if named in ("", "last") else named


def picked_look_line(title: str, answer: dict[str, Any]) -> str:
    """The line a turn's words gain for a card's look picker answered (`genui.look_answer`), beside its style's line.

    The pick is fixed as the look of the film, or of the one scene the card is
    for, by the code at the first picture or take where the agent has not fixed
    it (`Agent.scene_looks`), so this says what was picked and that nothing more
    has to be asked. A picture given with a style of their own stands for the
    light and the colors too, unless the card asked those. `title` is the card's
    title as JSON.
    """
    said = [
        f"{part} {json.dumps(answer[key]['name'])} ({answer[key]['id']})"
        for key, part in (("light", "the light"), ("color", "the colors")) if key in answer
    ]
    if "own" in answer:
        said.append(f"in their own words {json.dumps(answer['own']['line'])}")
    if "for" in answer and "style" in answer:
        said.append(f"the style {json.dumps(answer['style']['name'])} ({answer['style']['id']})")
    if not said:
        return ""
    if "for" in answer:
        held = (
            f"It is the look of the scene {answer['for']} alone: its pictures and takes carry it where you name "
            f"scene \"{answer['for']}\", and every other scene keeps its own"
        )
    else:
        held = "It is the film's look: every picture and take carries it by itself, so give scene \"none\" only for what is outside the film"
    given = ""
    if "own" in answer:
        given = (
            " A picture attached to this message shows that style alone, for the light and the colors are the ones picked."
            if "light" in answer or "color" in answer
            else " A picture attached to this message shows the light and the colors too: fix them with scene_look, like that picture."
        )
    return f"[The person picked {', and '.join(said)} on the card {title}. {held}, and go on with no further question about it.{given}]"


def picked_style_line(title: str, answer: dict[str, Any] | None) -> str | None:
    """The line a turn's words gain for a card's style picker answered (`genui.style_answer`), or nothing for none.

    A style of the catalog is named from it (`styles.by_id`) and is by then
    the project's video style (`Sessions.chosen_style`), so the agent can go
    straight to work in it: a drawn style with the skill that makes it, an art
    style with its look line, which is all its prompts need and saves a
    lookup before the take the person is waiting for. A
    style of the person's own is their line, with the pictures they attached,
    which the message lists after it. `title` is the card's title as JSON.
    """
    if answer is None:
        return None
    if answer.get("own") is True:
        said = answer.get("line")
        words = " ".join(said.split())[:300] if isinstance(said, str) else ""
        described = f", described as {json.dumps(words)}" if words else ""
        return (
            f"[The person chose a style of their own on the card {title} rather than one of the style library's{described}. "
            "Any picture attached to this message shows it: look at it before you decide how to make the video]"
        )
    style = styles.by_id(answer.get("id") or "")
    if style is None:
        return None
    if styles.is_art(style):
        return (
            f"[The person picked the art style {json.dumps(style['name'])} ({style['id']}) on the card {title}; it is now "
            f"the project's video style. It is {styles.ART_SAID}: {json.dumps(style['look'])}. Go on now, with no further "
            "question about the look]"
        )
    ready = f", its ready-made style `{style['style']}`" if style.get("style") else ""
    return (
        f"[The person picked the video style {json.dumps(style['name'])} ({style['id']}) on the card {title}; it is now "
        f"the project's video style. It is made with the `{style['skill']}` skill{ready}; video_styles with id "
        f"{style['id']} gives its details]"
    )


# The argument by which a tool's call names the library entries whose files it takes, a tag or several at any depth; a card
# names its files as `files_taken` reads them
TAKEN = {
    "generate_image": "references", "generate_video": "references", "shot_redo": "references", "fal_run": "references",
    "media_edit": "media", "audio_stems": "tag", "video_frame": "tag", "shot_dialogue": "audio", "library_look": "tags",
    "finish_draft": "draft",
}
# How a person's message asks the agent something ("how are we getting them", "but did you change it?"): a question
# mark, a sentence that opens, after a word such as "but" or "so", on a question word, or a request for words anywhere
# in it ("give me the title", "tell me which"); `ask_user` is refused until the agent has answered in words of its own
ASKING = re.compile(
    r"\?|(?:^|[.!\n]\s*)(?:(?:but|and|so|ok|okay|wait|then|also|hey)[,\s]+)?"
    r"(?:how|what|why|where|when|which|who|whose|did|do|does|is|are|was|were|can|could|will|would|should|have|has)\b"
    r"|\b(?:give|tell|show|write|send)\s+me\b",
    re.IGNORECASE,
)
# What follows a film card locked in with another look than the one its pictures were drawn in (`approval.restyled`)
REDRAW = (
    "That is another look than the key picture and the faces were drawn in, so none of them is approved: the story and the look "
    "are. Draw the key picture and each face again in the picked look, to the same tags, and show them once on a card that "
    "locks them, with no look picker, before any sheet."
)
# What the page says of a step that failed on a fault of the code's own, whose text names only what the code is made of
CODE_FAULTS = (AttributeError, KeyError, IndexError, NameError, TypeError)
OUR_FAULT = "This step failed on our side"
# How a kind's opening card says its styles are shown on a person rather than a place (`Agent.opening`)
LOOK_ON_A_PERSON = '"scene": "person"'
# The tools whose calls pay a provider for pictures, video, or sound, which `words_first` looks at
GENERATING = frozenset({"generate_image", "generate_video", "generate_audio"})


# The refusals that are safety nets, counted on the turn (`turn` module's docblock): by the summary a refusal leaves in
# the log, and, for those told in their message alone, by how that message begins
NET_OF_REFUSAL = {
    WORDS_HELD: "words_first",
    LOOK_HELD: "look_hold",
    SILENCE_HELD: "silence_hold",
    DETAIL_HELD: "detail_hold",
    CHANGES_HELD: "ask_in_a_line",
    FILE_HELD: "ask_in_a_line",
    TAKE_FIRST: "take_hold",
    RUN_NO_VIDEO: "take_hold",
    free.ASK_FIRST: "take_hold",
    UNANSWERED: "ask_unanswered",
    UNSHOWN_REFERENT: "ask_unshown",
}


def net_of(refused: Refused) -> str | None:
    """The safety net a refused call is counted as, or nothing where the refusal is no net's."""
    said = (refused.summary, refused.message)
    return next((net for mark, net in NET_OF_REFUSAL.items() if any(text.startswith(mark) for text in said)), None)


def check_activities(catalog: Catalog) -> None:
    """Hold every tool's `activity`, and the loop's own tools', to the activities the catalog names.

    Raises:
        ValueError: A tool names an activity the catalog does not have, which the page could not draw.
    """
    known = {activity["id"] for activity in catalog.data.get("activities", [])}
    named = {definition["name"]: definition["activity"] for definition in TOOLS}
    named.update({name: built_in.activity for name, built_in in BUILT_INS.items()})
    unknown = {name: activity for name, activity in named.items() if activity not in known}
    if unknown:
        raise ValueError(f"these tools name activities catalog.json does not have: {unknown}")


def known_effort(setting: str, effort: str) -> str:
    """An effort the deployment configures, by the variable that sets it, which both loops take in the SDK's levels.

    Raises:
        ValueError: The effort is none the loop knows.
    """
    if effort not in get_args(EffortLevel):
        raise ValueError(f"{setting} is {effort!r}; the loop takes {', '.join(get_args(EffortLevel))}")
    return effort


def checked_effort(config: Config) -> str:
    """The configured effort, which the agent and its subagents work at.

    Raises:
        ValueError: The configured effort is none the loop knows.
    """
    return known_effort("MOODY_AGENT_EFFORT", config.agent_effort)


def opening_effort(config: Config) -> str:
    """The effort of the agent's own requests while a production's ideas are being found (`Agent.developing`), never above `checked_effort`.

    That stretch is short, quick exchanges about a story, a look, and faces,
    where the person waits on each answer and most of the wait is the model
    thinking between its tools. What takes the thought, the takes, a build, or
    code, comes after it and is worked on at the agent's own effort, as every
    subagent's job is throughout.

    The Moody loop asks for an effort with every request, so there it changes
    between two requests of one turn (`OwnTurn.request`); the SDK's sets it as
    the turn starts, so there it follows the state the turn began in
    (`TurnLoop.options`) and a plan made during the turn counts from the next.
    A change of effort can miss the provider's prompt cache, and a production
    makes two of them, down and back up. On Claude Opus 5.6 the tools and the
    system prompt stay cached and the messages may be read anew, on the models
    of Opus 5's generation all of it may be, and so on OpenAI's, a ChatGPT
    plan's among them, where the effort is part of what precedes the
    conversation. The conversation is at its shortest then, and is written to
    the cache once each time.

    Raises:
        ValueError: Either configured effort is none the loop knows.
    """
    return max(checked_effort(config), known_effort("MOODY_OPENING_EFFORT", config.opening_effort), key=EFFORTS.index)


def helper_effort(config: Config, helper: str) -> str:
    """The effort the turn's subagents work at: the operator's for them, or the agent's own (`controls.SAME_EFFORT`)."""
    return checked_effort(config) if helper == SAME_EFFORT else helper


def loop_settings(
    config: Config,
    limits: dict[str, Any],
    model: Model,
    cap: tuple[float, bool],
    own_key: str | None = None,
    known: Callable[[str], Model | None] = lambda model_id: None,
    helper: str = SAME_EFFORT,
) -> Settings:
    """What the deployment configures of the SDK's loop, the turn's model, and its person's limits (`Sessions.limits`).

    With the person's own key (`own_key`), the loop runs on it at Anthropic's
    own address, without the deployment's proxy, which holds Moody's key.
    `cap` is what the turn's model may cost and whether the balance sets it
    (`Sessions.turn_cap`). A discovered model is asked for the effort it takes
    that is nearest each configured one. `known` prices what the program cannot
    (`loop.billed`), and `helper` is the effort of its subagents
    (`helper_effort`).

    Raises:
        ValueError: The configured effort is none the loop knows.
    """
    def taken(effort: str) -> str:
        return (nearest_effort(effort, model.efforts) if model.discovered else None) or effort

    return Settings(
        key=own_key or config.anthropic_key,
        model=model.id,
        effort=taken(checked_effort(config)),
        opening_effort=taken(opening_effort(config)),
        helper_effort=taken(helper_effort(config, helper)),
        thinking=config.agent_thinking,
        fallback_model=config.agent_fallback_model,
        budget_usd=cap[0],
        turn_limit=int(limits["turn_limit"]),
        context_tokens=config.agent_context_tokens,
        base_url="" if own_key else config.anthropic_base_url,
        passed=config.loop_env,
        cli=config.loop_cli,
        own_key=bool(own_key),
        by_credits=cap[1],
        known=known,
    )


def own_settings(
    config: Config,
    limits: dict[str, Any],
    model: Model,
    fallback: Model | None,
    cap: tuple[float, bool],
    own_key: bool = False,
    helper: str = SAME_EFFORT,
) -> OwnSettings:
    """What the deployment configures of the Moody loop, the turn's model and fallback, and its person's limits.

    The fallback is `Config.agent_fallback_model` where it is on offer and of
    the model's own provider, which the turn's provider reaches, on the same
    key; else none, which is always so for a ChatGPT plan's model, since no
    model of the deployment's is the plan's: a plan's turn never falls back to
    a model on Moody's key. `cap` is what the turn's model may cost and
    whether the balance sets it (`Sessions.turn_cap`). `own_key` is whether
    that provider asks on what the person is billed for elsewhere: their own
    Anthropic key, or their own ChatGPT plan. `helper` is the effort of its
    subagents (`helper_effort`).

    Raises:
        ValueError: The configured effort is none the loop knows.
    """
    return OwnSettings(
        model=model,
        fallback=fallback if fallback is not None and fallback.provider == model.provider and fallback.id != model.id else None,
        effort=checked_effort(config),
        opening_effort=opening_effort(config),
        helper_effort=helper_effort(config, helper),
        thinking=config.agent_thinking,
        budget_usd=cap[0],
        turn_limit=int(limits["turn_limit"]),
        context_tokens=config.agent_context_tokens,
        own_key=own_key,
        by_credits=cap[1],
    )


class Providers(Protocol):
    """What makes the provider a turn asks its model through (`deployed_providers`, or a test's stand-in).

    `own_key` is the person's own Anthropic key where the turn runs on it,
    and `account` the account whose turn it is, which a ChatGPT plan's model
    is asked on the plan of; a caller that never runs a plan's model (a
    guest's reply, a project's naming) names none.
    """

    def __call__(self, model: Model, own_key: str | None, account: str | None = None) -> Provider: ...


def plan_token(sessions: Sessions, account: str) -> Callable[[], str]:
    """What a ChatGPT plan's provider asks for a token before each request: one of the account's own plan.

    It blocks on the database and on OpenAI, so the provider calls it off the
    event loop. A grant OpenAI no longer takes is an `auth` failure, which
    ends the turn with what the person does; an OpenAI that could not be
    asked is a `network` one, which the loop waits out and tries again.
    """

    def token() -> str:
        try:
            return sessions.chatgpt_token(account)
        except chatgpt_plan.Unusable as error:
            raise ProviderError("auth", error.message) from None
        except chatgpt_plan.Unreachable as error:
            raise ProviderError("network", error.message) from None

    return token


def deployed_providers(sessions: Sessions) -> Providers:
    """What makes the provider a turn on the Moody loop asks its model through: the one that serves the model.

    A provider is made for each turn, from the keys and addresses the
    deployment is configured with as the turn begins: Anthropic's with its
    key and the address the SDK's loop also uses, OpenRouter's with its key,
    the address its entry in the catalog gives, and the site's address and
    the brand, which OpenRouter credits the requests to. The person's own
    Anthropic key, where the turn is given one, replaces Moody's for an
    Anthropic model and goes to Anthropic's own address alone. A ChatGPT
    plan's model is asked at the address of the plan's catalog entry, with
    the tokens of the turn's own account and never another's (`plan_token`).
    """

    def provider(model: Model, own_key: str | None = None, account: str | None = None) -> Provider:
        config = sessions.config
        if model.provider == ANTHROPIC:
            if own_key:
                return AnthropicProvider(own_key)
            return AnthropicProvider(config.anthropic_key, config.anthropic_base_url)
        if model.provider == OPENROUTER:
            entry = sessions.models.provider(OPENROUTER)
            return OpenRouterProvider(config.openrouter_key, entry["base_url"], config.site_url, sessions.catalog.data["brand"])
        if model.provider == CHATGPT and account:
            return ChatGPTProvider(plan_token(sessions, account), sessions.models.provider(CHATGPT)["base_url"])
        raise ValueError(f"{model.id} is served by {model.provider}, which no provider here reaches")

    return provider


class GuideSource:
    """What the guide planner asks its model through (`guide_openai.Connection`): the asking account's own ChatGPT plan.

    The planner names an account and a model of a plan's form. It is given
    that model only where the account may use a plan, has one connected, and
    the plan's list holds the model, read afresh where the copy is over an
    hour old (`Sessions.fresh_plan_models`); with it comes a provider of its
    own, which the planner closes, asking on that account's tokens and no
    other's (`plan_token`). Anything less is nothing, which the planner
    reports as the model being unavailable. The lookup reads the database
    and may ask OpenAI, so it runs off the event loop. Whether the account
    has a connection at all is read from the database alone (`ready`), which
    the guide tool asks before it starts a workspace machine
    (`guide_openai.configured`).
    """

    def __init__(self, sessions: Sessions) -> None:
        self.sessions = sessions

    def ready(self, user_id: str) -> bool:
        """Whether the account may use a plan and has one connected, without asking OpenAI (`Sessions.plan_connection`)."""
        return bool(user_id) and self.sessions.plan_connection(user_id) is not None

    async def __call__(self, user_id: str, model_id: str) -> tuple[Model, Provider] | None:
        if not user_id:
            return None
        sessions = self.sessions
        model = (await anyio.to_thread.run_sync(sessions.fresh_plan_models, user_id)).get(model_id)
        if model is None:
            return None
        return model, ChatGPTProvider(plan_token(sessions, user_id), sessions.models.provider(CHATGPT)["base_url"])


def guide_source(sessions: Sessions) -> GuideSource:
    """The deployment's guide planner source, on each asking account's own ChatGPT plan (`GuideSource`)."""
    return GuideSource(sessions)


def schedule_title(arguments: dict[str, Any]) -> str:
    """A `schedule` call in a line, for the page."""
    said = {
        "create": "Scheduling a task", "update": "Changing a scheduled task", "pause": "Pausing a scheduled task",
        "resume": "Resuming a scheduled task", "run_now": "Running a scheduled task now",
        "remove": "Removing a scheduled task", "list": "Reading the scheduled tasks",
    }.get(str(arguments.get("action")), "Scheduling")
    series = arguments.get("tasks")
    if arguments.get("action") == "create" and isinstance(series, list) and len(series) > 1:
        said = f"Scheduling {len(series)} tasks"
    named = " ".join(str(arguments.get("title") or "").split())
    return f"{said}: {named}"[:120] if named else said


def recap(events: list[dict[str, Any]]) -> str:
    """What was said in a project before its session began, from its event log, for the session's first message.

    Each event is a line of `said_line`, oldest first and the most recent kept
    where there is more than a recap carries, `RECAP_CHARACTERS`: the oldest
    line kept is cut to what is left of that, so a message longer than the
    whole recap is told by its beginning rather than leaving the recap empty.
    """
    lines = [line for event in events if (line := said_line(event))]
    kept: list[str] = []
    left = RECAP_CHARACTERS
    for line in reversed(lines[-RECAP_EVENTS:]):
        if len(line) > left:
            kept += [f"{line[:left]} [cut short]"] if left > 0 else []
            break
        kept.append(line)
        left -= len(line)
    return "\n".join(reversed(kept))


def ads_title(arguments: dict[str, Any]) -> str:
    """The line an `ads` call shows the person: the platform and the tool it runs, or what it looks at."""
    platform = ADS_PLATFORMS.get(str(arguments.get("platform") or ""), "the ad platform")
    tool = str(arguments.get("tool") or "a tool")
    return {
        "accounts": "Checking the ad accounts",
        "tools": f"Looking through {platform}'s tools",
        "describe": f"Reading {tool} on {platform}",
        "call": f"{platform}: {tool}",
        "plan": "Setting the ads plan" if arguments.get("plan") is not None else "Reading the ads plan",
        "record": f"Keeping {platform}'s figures",
    }.get(str(arguments.get("action") or ""), "Working on the ads")


def connector_title(name: Any) -> str:
    """What a call of a connected service calls the service for the page: Moody's own tools by that name, else its title."""
    if name in relay.OWN_TOOLS:
        return "Moody's tools"
    return relay.CONNECTORS[name].title if name in relay.CONNECTORS else "a service"


def unaddressed(error: httpx.HTTPStatusError) -> str:
    """A service's refusal of a request in plain words, its status and reason, without the address it was sent to.

    httpx's own text quotes the whole URL, which may name a storage path or a
    project's host: the operator's log keeps it, and the person and the model
    are told only that a service refused the step and how.
    """
    response = error.response
    return f"A service this step relies on refused it ({response.status_code} {response.reason_phrase}).".replace(" )", ")")


def redo_title(arguments: dict[str, Any]) -> str:
    """The shot a `shot_redo` call makes again, as its title says it: "shot c7", "the shot at 0:43.2"."""
    at = arguments.get("at")
    if arguments.get("shot"):
        return f"shot {arguments['shot']}"
    if isinstance(at, (int, float)) and not isinstance(at, bool) and 0 <= at < 10**6:
        return f"the shot at {timeline.clock(at)}"
    return "a shot"


def frame_title(at: Any) -> str:
    """The frame a `video_frame` call takes, as its title says it: "the last frame", "the frame at 12.5 s"."""
    try:
        place = frame_place(at)
    except Refused:
        return "a frame"
    return f"the {place} frame" if isinstance(place, str) else f"the frame at {place:g} s"


def worked_on(command: str) -> str:
    """What a workspace command works on, for the title of one that came without words: the last picture, video, or sound it names.

    That is the file a command usually writes, which is all of it a person is
    shown; a command that names none is work on the project's files.
    """
    named = [PurePosixPath(word).name for word in re.split(r"[\s'\"=;|&<>()]+", command)]
    media = [name for name in named if re.fullmatch(r"[\w.-]+", name) and media_kind(name) != "file"]
    return media[-1] if media else "the project's files"


def objects_in(value: Any) -> list[dict[str, Any]]:
    """The objects of a list the model wrote, whatever else it holds, and none of what is no list."""
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def files_taken(name: str, arguments: dict[str, Any]) -> list[str]:
    """What a call names the library entries by whose files it takes: a generation's references, or what a card shows and approves."""
    if name == "show_ui":
        return strings_of([*(item.get("tag") for item in objects_in(arguments.get("media"))), arguments.get("approves")])
    if name == "show_take":
        shown = [item for take in objects_in(arguments.get("takes")) for item in objects_in(take.get("references"))]
        return strings_of([item.get("tag") for item in shown])
    return strings_of(arguments.get(TAKEN.get(name, "")))


def redacted(content: str | list[dict[str, Any]], redact: Callable[[str], str]) -> str | list[dict[str, Any]]:
    """A result's words with the account's secrets redacted, in its text and in each text block; pictures as they are."""
    if isinstance(content, str):
        return redact(content)
    return [{**block, "text": redact(block.get("text", ""))} if block.get("type") == "text" else block for block in content]


def within_reach(content: str | list[dict[str, Any]]) -> str | list[dict[str, Any]]:
    """A result's blocks with every picture the model could not be handed put in words instead.

    The model is asked with the whole conversation, so one picture a platform
    refuses (larger than `PICTURE_BYTES` as base64) would fail every request
    of the session after it, and the pictures of one result together are held
    to `RESULT_PICTURE_BYTES`, in the order the tool gave them, so a result is
    never the request's bulk. A picture left out is a line in its place that
    says how large it was and why, so the turn goes on and the model knows to
    look at fewer or smaller pictures.
    """
    if isinstance(content, str):
        return content
    blocks, carried = [], 0
    for block in content:
        size = len(block["source"]["data"]) if block.get("type") == "image" else 0
        if size > PICTURE_BYTES:
            why = f"a picture may be at most {readable_size(PICTURE_BYTES)} to be shown to you"
        elif carried + size > RESULT_PICTURE_BYTES:
            why = f"the pictures of one result may come to {readable_size(RESULT_PICTURE_BYTES)} at most; look at fewer at once"
        else:
            carried += size
            blocks.append(block)
            continue
        blocks.append({"type": "text", "text": f"[A picture of {readable_size(size * 3 // 4)} was left out: {why}.]"})
    return blocks


def on_machine(arguments: dict[str, Any]) -> bool:
    """Whether a call names an engine on a machine: not the agent's workspace, which no one sees, nor one in a browser tab."""
    engine_id = arguments.get("engine_id")
    return isinstance(engine_id, str) and engine_id not in ("", WORKSPACE_ID) and browser.app_of(engine_id) is None


class Agent(
    Gates, LibraryTools, GenerationTools, VideoTools, GuideTools, EditingTools, GameTools, ServiceTools, EngineTools, PreviewTools, ShaderTools,
    BrowserTools, GitHubTools, ScheduleTools, AdsTools, UnrealTools,
):
    """The agent's turns and its tools, over a `Sessions` for the projects' data and engines.

    Each tool is a method `tool_<name>` whose keyword arguments are its
    input's fields, which the loop checked against its schema before the call
    (`run_tool`); what it does is its definition's description in `TOOLS`,
    and it answers with a `Result` or raises `Refused` with what to tell the
    model. `loop` is what runs a turn on the SDK's loop: the Claude Agent
    SDK, or what a test puts in its place. `providers` makes the provider a
    turn on the Moody loop asks its model through, for the model it runs on
    the person's own key where the turn runs on it, and the turn's account
    (`Providers`, `deployed_providers`, or a test's stand-in); without it that
    loop cannot run.
    """

    def __init__(
        self,
        sessions: Sessions,
        loop: Loop,
        generator: Generator | None,
        skills: list[Skill],
        agents: list[AgentSpec] | None = None,
        derived: list[AgentSpec] | None = None,
        providers: Providers | None = None,
    ) -> None:
        check_activities(sessions.catalog)
        self.sessions = sessions
        self.loop = loop
        self.providers = providers
        self.generator = generator
        # treg's outside tools, where the deployment has a token for them; a test puts its stand-in here
        self.treg: Treg | None = Treg(sessions.config.treg_token) if sessions.config.treg_token else None
        # Where `http_request` sends from; a test puts its stand-in here
        self.web = account_secrets.Web()
        self.skills = skills
        # The subagents defined in files, and the operators derived from the apps that have a skill
        self.agents = agents or []
        self.derived = derived or []
        self.heartbeat_seconds: float = HEARTBEAT_SECONDS
        self.approval_poll_seconds: float = APPROVAL_POLL_SECONDS
        # Whether a video waits for a take the person approved, unless their setting says otherwise (`asks_before_video`)
        self.takes_first = True
        # Whether a take the agent writes thin is sent back to be written in full (`takes.thin`)
        self.takes_in_full = True
        # A definition that names a tool or a skill there is none of stops the agent here, not in the middle of a
        # person's turn
        known = {skill.name for skill in skills} | set(MOVED)
        for agent in (*self.agents, *self.derived):
            missing = [name for name in agent.skills if name not in known]
            if missing:
                raise ValueError(f"the subagent {agent.name} names skills there are none of: {', '.join(missing)}")
        for discipline in sessions.catalog.disciplines:
            self.subagents({"discipline": discipline}, skills_for(skills, sessions.catalog, discipline))

    @classmethod
    def for_deployment(cls, sessions: Sessions) -> Agent:
        """The agent as the deployment configures it: the loops, fal where there is a key, the skills, and the subagents.

        Where the deployment can keep a ChatGPT plan's tokens
        (`Config.secret_key`) and was given no source for the guide planner's
        model, the planner asks through the turn's account's own plan
        (`guide_source`); a deployment that keeps no plan leaves the planner
        without one, which the guide tool says before any machine starts.
        """
        if sessions.guide_openai_connection is None and sessions.config.secret_key:
            sessions.guide_openai_connection = guide_source(sessions)
        skills = deployed_skills()
        return cls(
            sessions,
            sdk_loop,
            sessions.fal(),
            skills,
            read_agents(agents_directory()),
            operators(agents_directory(), sessions.catalog, skills),
            deployed_providers(sessions),
        )

    @property
    def store(self) -> Any:
        return self.sessions.store

    def run(self, project_id: str, turn_id: str, seconds: float = math.inf) -> None:
        """Run one turn of a project, which the database ends with `turn_end` however the loop ends.

        `seconds` is how long the worker may run it (`Turn`). A turn that is
        no longer the project's by the time its job runs (it was stopped, or
        the project deleted) is left alone. The database ends
        the turn and, where the person queued messages under it that it never
        read, starts the next turn with them (`moody_next_turn`), which is
        handed to a job as a message's turn is. A turn stopped because
        outside content could not be marked on the project (`Unmarked`)
        says so in its error, as the content was never read.

        A worker Modal takes away is interrupted (a `KeyboardInterrupt`) and
        its input is run again in another container. Its turn is left as it
        stands for that one, which finds it still the project's; ending it
        here would leave the person's message half done with nothing said.

        Raises:
            KeyboardInterrupt: The worker is being taken away.
        """
        rows = self.store.rows("projects", id=f"eq.{project_id}")
        if not rows or rows[0]["turn_id"] != turn_id:
            return
        turn = Turn(self.sessions, rows[0], turn_id, self.heartbeat_seconds, seconds)
        turn.heart.start()
        lost, following = False, None
        try:
            self.converse(turn)
        except KeyboardInterrupt:
            lost = True
            raise
        except Exception as error:
            unmarked = withheld(error)
            if unmarked is not None:
                turn.event("error", {"message": str(unmarked)})
            else:
                # The person learns the turn failed; the operator gets the traceback in the function's log
                traceback.print_exc()
                turn.event("error", {"message": "Something went wrong on our side, and this turn stopped."})
        finally:
            turn.done.set()
            if not lost:
                following = self.store.rpc("moody_next_turn", p_project=project_id, p_turn=turn_id)
                self.finish_run(turn, going_on=following is not None)
        if self.sessions.catalog.unreal_project(rows[0]):
            self.sync_web(project_id)
        if following:
            try:
                self.sessions.run_turn(project_id, following)
            except Refused:
                # The next turn ended with what the person reads; this turn's job has nothing left to do
                traceback.print_exc()

    def finish_run(self, turn: Turn, going_on: bool = False) -> None:
        """Close the scheduled run whose turn just ended (`schedule.finish`), where a schedule began it, and stop its workspace.

        The workspace is left to the next turn where one follows at once
        (`going_on`). A failure is logged and never fails the turn: the
        upkeep's sweep closes the run later, and a workspace stops itself once
        it has gone unused.
        """
        if turn.scheduled is None:
            return
        if not going_on:
            try:
                self.sessions.close_workspace(turn.project_id)
            except Exception:
                log.warning("the workspace of project %s could not be stopped after its run", turn.project_id, exc_info=True)
        try:
            schedule.finish(self.sessions, turn.scheduled["run_id"])
        except Exception:
            log.warning("the run of turn %s of project %s could not be closed", turn.turn_id, turn.project_id, exc_info=True)

    def sync_web(self, project_id: str) -> None:
        """Have a published Unreal project published again where this turn changed it (`Sessions.sync_web`).

        It runs once the turn has ended, so the turn's end never waits on it,
        and a failure to start the job is logged and never fails the turn: the
        link goes on playing the build it had.
        """
        try:
            self.sessions.sync_web(project_id)
        except Exception:
            log.warning("the web build of project %s could not be synced after its turn", project_id, exc_info=True)

    # The turn

    def converse(self, turn: Turn) -> None:
        """Hand the turn's message to the loop and let it work until it is done, asks, or is stopped.

        The turn's message is its first event. One that opens with messages
        an earlier turn left unread (`messages`) hands them to the model, so
        each is recorded as read here. Once the turn has run, the project
        keeps the hash of the memory block its message carried and where the
        session's transcript stood (`memory_said`): kept only after a run, a
        turn that failed before its message reached the session costs the
        next turn a repeated block, never a missing one. A turn whose
        provider compacted the conversation on its own side (`Turn.forgot`)
        has the project keep no block, whether it ran or failed.
        """
        opening = self.store.rows(
            "project_events", turn_id=f"eq.{turn.turn_id}", kind="eq.user_message", order="id.asc", limit="1"
        )
        if not opening:
            return
        said = opening[0]["data"]
        turn.scheduled, turn.opening_id = said.get("scheduled"), opening[0]["id"]
        if not turn.beat():
            return
        turn.arrived = moment_of(opening[0])
        turn.questioned = turn.scheduled is None and bool(ASKING.search(said.get("text", "")))
        turn.resumed = self.picked_up(turn)
        for event_id in said.get("messages", []):
            turn.event("message_read", {"event_id": event_id})
        ran = False
        try:
            anyio.run(self.work, turn, said)
            ran = True
            self.keep_pick(turn, opening[0])
        finally:
            if turn.forgotten:
                self.sessions.keep_memory_block(turn.project_id, None, None)
            elif ran and (turn.memory_block, turn.memory_block_at) != (
                turn.project.get("memory_block"), turn.project.get("memory_block_at")
            ):
                self.sessions.keep_memory_block(turn.project_id, turn.memory_block, turn.memory_block_at)

    def keep_pick(self, turn: Turn, opening: dict[str, Any]) -> None:
        """Fix the look picked on the card whose answer opened the turn, where nothing the turn did has (`scene_looks`).

        A turn may answer a pick in words alone, and what reads the library
        with no turn, such as a visit to someone away, knows only the looks
        that are fixed. A card's answer always opens a turn and is never
        queued under one, so the opening message is the only one to read. It
        runs once the loop is done, so the answer never waits on it; a failure
        is logged, and leaves the pick to the next call that asks for the looks.
        """
        locked = opening["data"].get("ui")
        if not isinstance(locked, dict) or not genui.may_hold_look(locked.get("value")) or turn.look_seen >= opening["id"]:
            return
        try:
            self.scene_looks(turn)
        except Exception:
            log.warning("the look picked in project %s was not fixed as its turn ended", turn.project_id, exc_info=True)

    def picked_up(self, turn: Turn) -> bool:
        """Whether another worker began this turn and was lost, with what it left open closed on the page.

        Each call it started and never ended is ended as `WORKER_LOST`, and
        each subagent it left working is shown failed, since the conversation
        answers them as unfinished (`History.load`) and the model makes again
        the ones it needs.
        """
        kinds = ("tool_start", "tool_end", "agent", "text", "thinking")
        written = self.store.rows("project_events", turn_id=f"eq.{turn.turn_id}", kind=f"in.({','.join(kinds)})", order="id.asc")
        calls: dict[str, dict[str, Any]] = {}
        cards: dict[str, dict[str, Any]] = {}
        for row in written:
            data = row["data"]
            if row["kind"] == "tool_start":
                calls[data["call_id"]] = data
            elif row["kind"] == "tool_end":
                calls.pop(data["call_id"], None)
            elif row["kind"] == "agent":
                cards[data["agent_id"]] = data
        for call_id, started in calls.items():
            owner = {"agent_id": started["agent_id"]} if started.get("agent_id") else {}
            turn.event("tool_end", {"call_id": call_id, "ok": False, "summary": WORKER_LOST, **owner})
        for card in cards.values():
            if card.get("state") == "working":
                turn.event("agent", {**card, "state": "failed", "activity": "confused"})
        if written:
            log.warning("turn %s of project %s lost its worker and is picked up by another", turn.turn_id, turn.project_id)
        return bool(written)

    def chosen(self, turn: Turn) -> tuple[str, Model]:
        """The loop and the model a turn runs on: its person's choice where the deployment allows it, else its default.

        The loop is the person's where `Config.agent_loops` holds it, else
        `Config.agent_loop`. The model is the person's where it is on offer
        and that loop runs it, else the deployment's default model: so a
        person on the SDK's loop who chose a model only the Moody loop runs
        is on the default, which is Claude. The models of the person's own
        ChatGPT plan are in reach of their own turns alone.

        Raises:
            ValueError: No model on offer runs on the loop, which is the deployment's configuration to fix.
        """
        loop, model = self.sessions.agent_choice(turn.settings, turn.user.id)
        if model is None:
            raise ValueError(f"no model on offer here runs on the {loop} loop, which is the loop this turn is on")
        return loop, model

    def job(
        self,
        prompt: list[dict[str, Any]],
        project: dict[str, Any],
        loop: str,
        controls: Controls,
        ads_open: bool = False,
        own: Sequence[Skill] = (),
        remembers: bool = False,
        memory_off: bool = False,
        ceiling: Model | None = None,
    ) -> Job:
        """What a turn of a project is given, whichever loop runs it, with the operator's settings applied.

        Code decides all of this and the model the rest: which skills, tools,
        and subagents there are, in what order, and which of the tools a
        request leaves to be searched for (`controls.py`). `own` are the
        account's skills, and `remembers` whether its memory is on. `ceiling`
        is the model a free account is held to (`within`).
        """
        config = controls.applied(self.sessions.config)
        offered = skills_for(controls.skills(self.skills), self.sessions.catalog, project["discipline"])
        names = [skill.name for skill in offered]
        withheld = withheld_tools(config, ads_open) | (frozenset() if remembers else MEMORY_TOOLS) | controls.off("tools")
        served = {name: definition for name, definition in SPECS.items() if name not in withheld}
        start = toolbox.start(project["discipline"], project.get("format") or "")
        shown = offered_tools(served)
        shelved = frozenset(
            name for name, (_, ops) in shown.items()
            if controls.on_demand(config) and not any(controls.carried(op, start) for op in ops)
        )
        return Job(
            system=system_prompt(
                self.sessions.catalog,
                project,
                config.tiers,
                names,
                loop,
                remembers=remembers,
                memory_off=memory_off,
                guidance=controls.guidance(names, config, shelved),
                scheduling="schedule" not in withheld,
            ),
            prompt=prompt,
            tools=[
                spec_of(name, definition, noted(controls, name, definition["description"], ops), name in shelved)
                for name, (definition, ops) in shown.items()
            ],
            operations=[
                spec_of(name, definition, definition["description"], False)
                for name, definition in served.items() if merged.offered(name) in shown
            ],
            unasked=[
                name
                for name, definition in served.items()
                if (definition["approval"] != APPROVAL_ASK and not controls.asks(name))
                or (definition["always"] and project["permissions"].get(name) == ALWAYS)
            ],
            subagents=self.subagents(project, offered, loop, withheld, controls, ceiling),
            skills=[*offered, *moved_skills(offered), *own],
        )

    async def work(self, turn: Turn, said: dict[str, Any]) -> None:
        """One turn: the loop and model it runs on, its session, what it is told, and the run itself.

        What a turn is given is one `turn.Job` (`job`), whichever loop runs it; the
        loops part in where they keep their sessions and how they run. The
        SDK's works in a directory of the project's own (`Workspace`) and
        keeps its session under that directory's key; Moody's keeps its own
        (`history.py`) and asks its model through the provider of the model
        it runs on, which it lets go of when the turn is over.

        What the turn's model may cost is the person's limit, and on Moody's
        key also what their credits pay for (`Sessions.turn_cap`); a turn on
        the person's own Anthropic key or ChatGPT plan is `on_own_key`, and
        charged no credits for its model. A turn the
        balance pays nothing of stops before it asks the model, with the
        error that says the credits ran out.

        Raises:
            ValueError: The deployment's configuration leaves the turn no model or no effort to run with.
            RuntimeError: The turn is on the Moody loop and this agent was made without providers.
        """
        config, project, controls = turn.config, turn.project, turn.controls
        loop, model = self.chosen(turn)
        own_key = turn.own_key if model.provider == ANTHROPIC else None
        turn.on_own_key = own_key is not None or model.provider == CHATGPT
        credits = turn.credits
        if await anyio.to_thread.run_sync(free.held, self.sessions, turn.user.id) is not None:
            turn.hold = functools.partial(free.hold, self.sessions, self.generator, turn.user.id, turn.project)
            if not turn.on_own_key:
                turn.ceiling = await anyio.to_thread.run_sync(self.sessions.held_model, turn.user.id)
                # The conversation spends nothing of what is held for the video, but always has enough to make it
                talk = min(credits, self.sessions.catalog.free.talk_credits)
                held_for_video = await anyio.to_thread.run_sync(turn.hold)
                credits = max(credits - held_for_video, talk)
                turn.keeps_video = held_for_video > 0
        cap = await anyio.to_thread.run_sync(
            self.sessions.turn_cap, float(turn.limits["turn_budget_usd"]), credits, turn.on_own_key
        )
        if cap[0] <= 0:
            # A turn on Moody's key that the balance pays nothing of never asks the model; the loops weigh a cap after a step, so the first would run
            await anyio.to_thread.run_sync(turn.event, "error", dict(CREDITS_STOPPED))
            return
        turn.developing = await anyio.to_thread.run_sync(self.developing, turn)
        own = account_skills(turn.memory.skills, self.skills) if turn.memory is not None else []
        store = Transcript(self.store, turn.project_id)
        activities = {name: definition["activity"] for name, definition in SPECS.items()}

        def job(prompt: list[dict[str, Any]]) -> Job:
            return self.job(
                prompt, project, loop, controls, turn.ads_open, own, turn.memory is not None, turn.memory_off, turn.ceiling
            )

        if loop == CLAUDE_SDK:
            with Workspace(config.loop_root, turn.project_id) as workspace:
                session, resume = await anyio.to_thread.run_sync(
                    self.session, turn, store, project_key_for_directory(workspace.directory)
                )

                def history() -> list[dict[str, Any]]:
                    messages = anyio.from_thread.run(get_session_messages_from_store, store, session, str(workspace.directory))
                    return [
                        {"role": message.type, "content": message.message.get("content") if isinstance(message.message, dict) else None}
                        for message in messages
                    ]

                prompt = await anyio.to_thread.run_sync(self.prompt, turn, said, resume, history)
                settings = loop_settings(
                    config, turn.limits, model, cap, own_key, self.sessions.models.seen, turn.dial("helper_effort"),
                )
                fallback = self.sessions.models.get(settings.fallback_model)
                if fallback is not None and within(fallback, turn.ceiling, model) is not fallback:
                    settings = replace(settings, fallback_model="")
                brief = Brief(**vars(job(prompt)), session=session, resume=resume, store=store, workspace=workspace)
                await TurnLoop(self, turn, brief, settings, activities).run(self.loop)
            return
        if self.providers is None:
            raise RuntimeError("this agent was made without providers, so no turn can run on the Moody loop")
        session, resume = await anyio.to_thread.run_sync(self.session, turn, store, PROJECT_KEY)
        conversation = History(store, session)
        messages = await conversation.load() if resume else []
        prompt = await anyio.to_thread.run_sync(self.prompt, turn, said, resume, lambda: shaped(messages))
        models = self.sessions.models
        fallback = models.get(config.agent_fallback_model)
        if fallback is not None:
            fallback = within(fallback, turn.ceiling, model)
        settings = own_settings(config, turn.limits, model, fallback, cap, turn.on_own_key, turn.dial("helper_effort"))
        provider = self.providers(model, own_key, turn.user.id)
        try:
            await OwnTurn(
                self, turn, job(prompt), settings, activities, provider, conversation, messages,
                lambda parent, tier: within(models.tier(parent, tier), turn.ceiling, parent), models.get
            ).run()
        finally:
            with anyio.CancelScope(shield=True):
                await provider.aclose()

    def session(self, turn: Turn, store: Transcript, project_key: str) -> tuple[str, bool]:
        """The loop's session that is the project's conversation, and whether it is resumed or begins now.

        A project keeps one session. It is resumed where its transcript is in
        the database under the project key of the loop the turn runs on (the
        SDK's spelling of the turn's working directory, or the Moody loop's
        own, `history.PROJECT_KEY`), and otherwise a new one is named and kept
        before the turn runs, so what the turn writes is found by the next one
        whatever happens to this one's machine. So a session is never resumed
        by the loop that did not write it: a turn on the other loop begins a
        new one. A resumed session's last compaction is read for a turn with
        memory (`Turn.compacted`), which says whether the memory block it was
        sent may be gone (`memory_said`).
        """
        project = turn.project
        session = project.get("agent_session")
        key: SessionKey = {"project_key": project_key, "session_id": session or ""}
        if session and store.has(key):
            if turn.memory is not None:
                turn.compacted = store.compacted(key)
            return session, True
        session = str(uuid.uuid4())
        self.store.update("projects", {"agent_session": session}, id=f"eq.{turn.project_id}")
        project["agent_session"] = session
        return session, False

    def prompt(
        self, turn: Turn, said: dict[str, Any], resume: bool, history: Callable[[], list[dict[str, Any]]]
    ) -> list[dict[str, Any]]:
        """The turn's message as the model reads it: the person's words, then the project's state as Moody's own block.

        Where the message locks in an interactive card, a line after the
        person's words says which card and with which values, and where it
        says where on an edit's timeline they were looking, a line says that
        (`timeline.screen_line`); a pick on the
        card of Unreal templates (`tool_unreal_templates`) is said as the
        template's id with the call it asks for, the answer of a style
        picker as the style picked or the person's own (`picked_style_line`),
        and the answer of a take card as the takes approved or the changes
        asked for, with the takes as the person left them (`takes.answer_line`).
        Where it attaches files, they are listed after that, and the pictures of the
        first few images follow before the state (`attached`). A session that
        begins now, in a project whose log already has turns, is first told
        what was said in them (`recap`); a project's first turn is handed,
        after the state, the sentence of the video style it was started in
        (`chosen_style`), or without one its kind's opening card (`opening`).
        `history` gives the session's messages so far as the Messages API has
        them, whichever loop kept them, and is asked only where the state
        depends on them. What the turn says of the account's memory follows
        the state as a block of its own (`memory_said`). A turn another worker
        began (`picked_up`) says so after the person's words (`PICKED_UP`). A
        message made for the person while they were away, which no turn has
        been handed yet, follows the state as data (`away_said`). A turn a
        scheduled task began says its instructions as a task set up earlier
        (`scheduled_words`), with no opening card.
        """
        words = said.get("text", "") if turn.scheduled is None else self.scheduled_words(turn, said)
        locked = said.get("ui")
        if locked:
            shown = self.store.rows("project_events", project_id=f"eq.{turn.project_id}", kind="eq.ui")
            card = next((row["data"] for row in shown if row["data"].get("ui_id") == locked["ui_id"]), {})
            title = json.dumps(card.get("title") or locked["ui_id"])
            value = locked.get("value")
            picked = value.get(UNREAL_TEMPLATE_FIELD) if isinstance(value, dict) else None
            if card.get("sets") == KIND_FIELD:
                line = f"[The person chose this project's kind on the card {title}: {turn.project['format']}]"
            elif card.get("kind") == takes_module.CARD_KIND and (answered := self.take_answer(value, card)) is not None:
                line = takes_module.answer_line(title, answered)
            elif card.get("kind") == UNREAL_TEMPLATES_KIND and isinstance(picked, str):
                line = f"[The person picked the template {json.dumps(picked)} on the card {title}: call unreal_project.new with it now]"
            elif (look := genui.look_answer(card, value)) is not None:
                line = "\n".join(filter(None, (picked_style_line(title, genui.style_answer(card, value)), picked_look_line(title, look))))
                # A film's one card asks its look beside its story and faces, which its other values lock in
                redraw = bool(card.get("approves")) and approval.restyled(card, value)
                if len(value) > 1 or card.get("approves"):
                    approved = approval.approved_whole(card, value)
                    line += (f"\n[The person locked in the card {title} (ui_id {locked['ui_id']}) with these values: "
                             f"{json.dumps(value)}{'; this approved ' + ', '.join(approved) if approved else ''}]")
                if redraw:
                    line += f"\n[{REDRAW}]"
            elif (styled := picked_style_line(title, genui.style_answer(card, value))) is not None:
                line = styled
            else:
                approved = approval.approved_whole(card, value)
                line = (
                    f"[The person locked in the card {title} (ui_id {locked['ui_id']}) with these values: {json.dumps(value)}"
                    f"{'; this approved ' + ', '.join(approved) if approved else ''}]"
                )
            words = "\n\n".join(filter(None, (words, line)))
        words = "\n\n".join(filter(None, (words, timeline.screen_line(said.get("screen")), PICKED_UP if turn.resumed else None)))
        blocks = self.message_blocks(turn, words, said.get("attachments") or [], uploads=True)
        state = self.state(turn, history if resume else list)
        if not resume:
            earlier = self.recapped(turn)
            before = recap(earlier)
            if before:
                state = (
                    "What was said in this project before this conversation, of which you remember nothing else:\n"
                    f"{before}\n\n{state}"
                )
            elif not earlier and turn.scheduled is None:
                state = "\n\n".join(filter(None, (state, self.chosen_style(turn) or self.opening(turn) or self.routes(turn))))
            if before and turn.scheduled is None and not any(row.get("turn_id") for row in earlier):
                # A guest's reply came first, with no turn: this is the project's first
                state = "\n\n".join(filter(None, (state, self.routes(turn))))
        remembered = self.memory_said(turn, resume)
        unasked = self.away_said(turn)
        return [
            *blocks,
            {"type": "text", "text": f"<project_state>\n{state}\n</project_state>"},
            *([{"type": "text", "text": unasked}] if unasked else []),
            *([{"type": "text", "text": remembered}] if remembered else []),
        ]

    def scheduled_words(self, turn: Turn, said: dict[str, Any]) -> str:
        """The opening message of a scheduled turn as the model reads it: the task, what the run may do unasked, and its instructions."""
        task = turn.scheduled or {}
        now = self.sessions.clock()
        zone = schedule.zone_of(task["timezone"])
        due = task.get("due_at")
        when = schedule.when_text(datetime.fromisoformat(due), zone, now) if due else "now"
        may = []
        if task.get("may_post"):
            socials_named = ", ".join(f"{self.social_title(turn, one)} (id {one})" for one in task["may_post"])
            may.append(f"It may post, at most once each, to {socials_named}. ")
        if task.get("may_make_video"):
            may.append("It may generate video directly, with no take shown first. ")
        framed = SCHEDULED_TURN.format(title=json.dumps(task.get("title") or ""), when=f"{when} ({zone})", may="".join(may))
        return f"{framed}\n\nInstructions:\n{said.get('text', '')}"

    def away_said(self, turn: Turn) -> str:
        """The messages `away.py` showed the person that the model has not been handed, or nothing.

        A turn that reached the model reports its usage, so an `away` event
        newer than every earlier `usage` event has been told to none. The
        newest `AWAY_HANDED` of them are handed, oldest first.
        """
        opening = self.store.rows(
            "project_events", turn_id=f"eq.{turn.turn_id}", kind="eq.user_message", select="id", order="id.asc", limit="1"
        )
        if not opening:
            return ""
        newest = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind=f"in.({away.EVENT},usage)",
            id=f"lt.{opening[0]['id']}", order="id.desc", limit=str(AWAY_HANDED),
        )
        untold = list(itertools.takewhile(lambda event: event["kind"] == away.EVENT, newest))
        return "\n".join(away.handed(event["data"]) for event in reversed(untold))

    @staticmethod
    def memory_said(turn: Turn, resume: bool) -> str:
        """What the turn's message says of the account's memory: its block where it changed, a line where it went, or nothing.

        The block (`memory.state_block`, read once as the turn began) is sent
        only where the session still holds the last one it was sent and that
        one is the same: the project keeps its hash (`projects.memory_block`)
        and the id of the session transcript's last compaction when it was
        sent (`projects.memory_block_at`), and a turn that finds another id
        (`Turn.compacted`: a compaction since, by either loop, or an id that
        could not be read) sends the block again, as a session that begins
        now always gets it. The block says it replaces any earlier one. Where
        the session was sent a block and the turn has none (memory turned off
        for the project, `memory.MEMORY_OFF_PROJECT`, or the account,
        `MEMORY_OFF_ACCOUNT`, or nothing kept any more, `MEMORY_EMPTY`), the
        message carries one line, once, that sets every earlier block aside.
        A conversation that already read a note still holds it until it is
        summarized; the line is what tells the model not to use it. A turn
        whose memory could not be read (`Turn.memory_unread`) says nothing,
        and leaves what the project keeps as it is, or none for a session
        that begins now. The turn holds what it sent for the project to keep
        once it has run (`converse`).
        """
        project = turn.project
        sent = project.get("memory_block") if resume else None
        if turn.memory_unread:
            turn.memory_block, turn.memory_block_at = sent, project.get("memory_block_at") if resume else None
            return ""
        block = memory.state_block(turn.memory) if turn.memory is not None else ""
        held = turn.compacted is not None and project.get("memory_block_at") == turn.compacted
        turn.memory_block = memory.block_hash(turn.memory) if block else None
        turn.memory_block_at = turn.compacted
        if block:
            return "" if held and turn.memory_block == sent else block
        if sent is None:
            return ""
        if turn.memory is not None:
            return memory.MEMORY_EMPTY
        return memory.MEMORY_OFF_PROJECT if project.get("memory") is False else memory.MEMORY_OFF_ACCOUNT

    def opening(self, turn: Turn) -> str:
        """What a project's first turn is handed of its kind's opening: that kind's section, as its reference writes it.

        The first answer to a project opened by its kind is what that section
        says: a line and the kind's card, or, for a kind that asks nothing
        (a short video whose look is settled), the work itself. Sending the agent to open the discipline's opening skill
        and then the kind's reference for it would put two to four requests
        of the model, each with its thinking, before the person sees a word,
        so the state carries the card's section (`definitions.opening_card`)
        and the agent answers in its first request. The skill stays the
        agent's to open when the work goes past the card. Where that card
        asks a generated video's look, which its text does by naming the
        styles that lead every such offer (`styles.leaders`), the film card's picker
        and every art style there is follow it (`video_look.card`), since
        the ids would otherwise cost a lookup before the first words. An
        account whose free clip waits is asked no look (`look_unsettled`), so a
        line that says so follows in the card's place (`CLIP_OPENS`). Nothing
        is handed where the kind is not chosen yet, the discipline names no
        opening skill, or the project is not offered it.
        """
        project = turn.project
        named = self.sessions.catalog.disciplines.get(project["discipline"], {}).get("opening_skill")
        skill = next((skill for skill in self.skills if skill.name == named), None)
        offered = skills_for(turn.controls.skills(self.skills), self.sessions.catalog, project["discipline"])
        if not project.get("format") or skill is None or skill.name not in {one.name for one in offered}:
            return ""
        card = opening_card(skill, project["format"])
        if not card:
            return ""
        look = ""
        if all(leader in card for leader in styles.leaders()):
            if self.clip_waits(turn):
                look = f"\n\n{CLIP_OPENS}"
            else:
                scene = "person" if LOOK_ON_A_PERSON in card else "place"
                brief = " ".join(self.persons_words(turn))
                card_of_look = video_look.card(scene, brief=brief)
                look = (
                    "\n\nThe look picker of a generated video's one film card, never a card of its own, and only in a "
                    f"`components` card beside the story: {json.dumps(card_of_look['components'])}. {video_look.fitting()}"
                )
        return (
            f"The opening of this kind, from the `{skill.name}` skill's references/{kind_reference(project['format'])}. "
            "Your first reply follows it, fitted to their words: what it shows and asks, or the work itself where it asks "
            "nothing or their message already answers it. A greeting alone gets no card, only your short answer:\n"
            f"{card}{look}"
        )

    def routes(self, turn: Turn) -> str:
        """What a project's first turn is handed where no kind's opening is: the table of routes (`definitions.routes_card`).

        A project with no discipline yet, one of a discipline that opens on no
        card, and one whose kind is not chosen (`toolbox.routed`) is told, with
        its first message, which call makes the first real thing of each family
        of request, so the agent answers with work in its first request rather
        than opening skills to find out how. The project starts with every tool
        the table's calls name (`toolbox.start`). Nothing where the person's
        controls leave the `studio` skill out.
        """
        project = turn.project
        if not toolbox.routed(project["discipline"], project.get("format") or ""):
            return ""
        offered = skills_for(turn.controls.skills(self.skills), self.sessions.catalog, project["discipline"])
        skill = next((skill for skill in offered if skill.name == ROUTES_SKILL), None)
        card = routes_card(skill) if skill else ""
        if not card:
            return ""
        return (
            f"How a first request is met, from the `{ROUTES_SKILL}` skill's references/routes.md. Where their message "
            "asks for something to be made, make its first real thing with that route's one call in your first reply, "
            f"opening no skill first:\n{card}"
        )

    @staticmethod
    def chosen_style(turn: Turn) -> str:
        """What a project's first turn is handed of the video style it was started in, or nothing where it has none.

        The person chose the style on the landing page, and the studio asked
        them what the video is about before their first message
        (`StyleQuestion.tsx`), so the sentence (`styles.first_turn`) sends the
        agent straight to work in that style with the skill that makes it. It
        stands in for the kind's opening card (`opening`), whose questions the
        chosen style already answers. Later turns keep the style's id in the
        state (`style_state`).
        """
        chosen = styles.first_turn(turn.project.get("video_style"))
        return chosen[1] if chosen is not None else ""

    @staticmethod
    def style_state(project: dict[str, Any]) -> list[str]:
        """The state's line naming the project's video style, or none for a project without one.

        An art style's line carries its look line, which every prompt of the
        project says, so no later turn has to look it up.
        """
        style = styles.by_id(project.get("video_style") or "")
        if style is None:
            return []
        told = f"its look line, for every prompt: {json.dumps(style['look'])}" if styles.is_art(style) else "video_styles with this id"
        return [f"Video style: {style['id']} ({told})"]

    def recapped(self, turn: Turn, before: int | None = None) -> list[dict[str, Any]]:
        """The events of a project's log that a `recap` tells, oldest first: the newest of those before this turn.

        The database picks them, newest first by the log's index, so the read
        weighs what the recap carries rather than the whole log: a long
        project's log runs to tens of megabytes of streamed snapshots and tool
        results, more than one statement of the Data API serializes within its
        timeout. The filter is `SAID_ROWS`, which each event it keeps becomes
        one line of (`said_line`). With `before`, an event's index, they are instead
        the newest `replying.CONVERSATION_EVENTS` before that event, this
        turn's among them: what a reply at once is written from (`quick_reply`).
        """
        earlier = (
            # `neq` alone would leave out events without a turn, which SQL compares as unknown
            {"or": f"(turn_id.is.null,turn_id.neq.{turn.turn_id})"}
            if before is None
            else {"id": f"lt.{int(before)}"}
        )
        rows = self.store.rows(
            "project_events",
            project_id=f"eq.{turn.project_id}",
            **SAID_ROWS,
            **earlier,
            order="id.desc",
            limit=str(RECAP_EVENTS if before is None else replying.CONVERSATION_EVENTS),
        )
        return rows[::-1]

    def quick_reply(self, turn: Turn, words: str, before: int, running: list[str]) -> str | None:
        """A line telling the person a message they sent while the turn works arrived, from the light model, or nothing.

        The model is the deployment's default one's `light` tier, on Moody's
        key whoever's key the turn runs on, and nothing is charged for it
        (`replying.py`). It reads the conversation up to the message, this
        turn's part of it included. Nothing where the deployment has no model
        to ask.

        Raises:
            ProviderError: The provider did not answer.
        """
        default = self.sessions.models.default()
        if self.providers is None or default is None:
            return None
        model = self.sessions.models.tier(default, replying.REPLY_TIER)
        said = recap(self.recapped(turn, before))
        brand = self.sessions.catalog.data["brand"]
        return anyio.run(replying.reply, self.providers(model, None), model, brand, said, running, words) or None

    def music_call(self, turn: Turn, refused: frozenset[str]) -> dict[str, Any] | None:
        """The `generate_audio` call that makes the music this turn wants and its agent refused, or nothing (`scoring.py`).

        The brief is written by the deployment's default model's `light` tier,
        on Moody's key whoever's key the turn runs on, and nothing is charged
        for it; the call it makes is charged as any of the agent's. The
        person's few messages before this turn's go with them, since the last
        may only say to go on. A film's length is its longest video's.
        Nothing where the turn wants no music (`scoring.wanted`), made some,
        or runs where nothing can write the brief or make the piece.

        Raises:
            ProviderError: The light model did not answer.
            ValueError: Its answer is no brief.
        """
        default = self.sessions.models.default()
        if self.providers is None or default is None or not self.generates() or turn.scored is not None:
            return None
        now = self.persons_words(turn, now=True)
        if not scoring.wanted(now, refused, turn.unheard):
            return None
        said = self.persons_words(turn)[-(len(now) + scoring.WORDS_BEFORE) :]
        assets = self.sessions.project_assets(turn.project)
        videos = [item for row in assets for item in row["media"] if item["kind"] == "video"]
        runs = max((float(item.get("seconds") or 0) for item in videos), default=0.0)
        kept = turn.memory
        remembered = [kept.preferences, *(row["text"] for row in kept.memories)] if kept is not None else []
        told = scoring.about(turn.project["name"], said, remembered, runs)
        model = self.sessions.models.tier(default, scoring.BRIEF_TIER)
        brief = anyio.run(scoring.write_brief, self.providers(model, None), model, told)
        return scoring.call(brief, turn.project["library_sections"], {row["tag"] for row in assets})

    def subagents(
        self, project: dict[str, Any], offered: list[Skill], loop: str = CLAUDE_SDK, withheld: frozenset[str] = frozenset(),
        controls: Controls = AS_SHIPPED,
        ceiling: Model | None = None,
    ) -> list[Subagent]:
        """The subagents a project is offered, as the loop the turn runs on takes them.

        A definition's tools are Moody's names or patterns over them, and may
        name the loop's own web search and fetch; a tool kept to the agent
        itself is left out, since a subagent cannot speak to the person, and
        one marked `by_name` is had by a definition that writes its name and
        selected by no pattern. A definition that names such a tool while the
        turn's agent does not have it (`withheld`) is not offered
        (`agents_for`). Its
        model is the tier its definition names: as the deployment maps it for
        the SDK's loop, and by name for Moody's, which maps it on the agent's
        own provider (`Models.tier`). On the SDK's loop it is also told how
        its tools are named there. What the operator switched off is left out:
        a subagent, and of the others the tools (`controls.py`).

        Raises:
            ValueError: A definition names a tool there is none of.
        """
        registry = self.sessions.models
        models = {"inherit": "inherit", **{tier: registry.tier_id(tier) for tier in ("balanced", "light")}}
        for tier, named in models.items():
            found = registry.get(named) if named != "inherit" else None
            if found is not None and within(found, ceiling, ceiling or found) is not found:
                models[tier] = "inherit"
        own = [name for name, definition in SPECS.items() if not definition["main_only"] and not definition["by_name"]]
        named_only = frozenset(name for name in withheld if SPECS.get(name, {}).get("by_name"))
        off = controls.off("tools")
        named = [*own, *(name for name in BUILT_INS if name in ("web_search", "web_fetch"))]
        return [
            Subagent(
                name=agent.name,
                title=agent.title,
                description=agent.description,
                prompt=f"{agent.prompt}\n\n{SUBAGENT_NAMES if loop == CLAUDE_SDK else ''}{SUBAGENT_NOTE}",
                tools=tuple(dict.fromkeys(
                    merged.offered(name)
                    for name in matching(agent.tools, [*named, *(name for name in agent.tools if SPECS.get(name, {}).get("by_name"))])
                    if name not in off
                ))
                if agent.tools else (),
                skills=agent.skills,
                model=models[agent.model],
                tier=agent.model,
            )
            for agent in controls.agents(
                agents_for(self.agents, self.derived, offered, self.sessions.catalog, project["discipline"], named_only)
            )
        ]

    def subagent_name(self, turn: Turn, agent_id: str | None) -> str:
        """The name of the definition a subagent of the turn works under, as its card in the project's log says; empty for the agent itself."""
        if not agent_id:
            return ""
        cards = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="eq.agent", limit="1", **{"data->>agent_id": f"eq.{agent_id}"}
        )
        return str(cards[0]["data"].get("name") or "") if cards else ""

    def held(self, turn: Turn, name: str, agent_id: str | None) -> bool:
        """Whether an operation is kept from a subagent that calls it.

        It is where the operation is `main_only`, where it is `by_name` and the
        definition does not write its name, or where it is one action of a
        merged tool (`merged.py`) that the definition's list does not select:
        a helper offered the tool for the actions its role has gets none of the
        others. The loops offer a subagent its definition's tools alone, so
        this is the same rule held again where a call is asked about and where
        it runs.
        """
        if not agent_id:
            return False
        spec, shared = SPECS[name], merged.offered(name) in merged.MERGED
        if spec["main_only"]:
            return True
        if not (spec["by_name"] or shared):
            return False
        caller = self.subagent_name(turn, agent_id)
        return not any(
            agent.name == caller
            and (name in agent.tools if spec["by_name"] else any(fnmatchcase(name, pattern) for pattern in agent.tools))
            for agent in (*self.agents, *self.derived)
        )

    def held_words(self, name: str) -> str:
        """What a subagent is told of a call kept from it (`held`)."""
        if SPECS[name]["main_only"] or SPECS[name]["by_name"]:
            return HELD_CALL.format(name=merged.said(name))
        return HELD_ACTION.format(name=merged.said(name))

    def state(self, turn: Turn, history: Callable[[], list[dict[str, Any]]]) -> str:
        """The project as it is now, which follows the person's message at the start of a turn.

        It says nothing of money: a model told the person's balance sizes the
        work to it, so the balance is read only when the person asks
        (`tool_credits`), and said where it would not carry a free account
        through another piece like the dearest here (`free.short_line`).
        Whether machines and video are open is said, since the agent plans
        around them.

        `history` gives the session's messages so far, and is asked only where
        the state depends on them (`unreal_state`).
        """
        project = turn.project
        github = self.sessions.github_status(turn.user)
        if project["github_repos"]:
            linked = "linked to " + ", ".join(project["github_repos"]) + (
                " (the first is the main one; name another with repo)" if len(project["github_repos"]) > 1 else ""
            )
        elif github["connected"]:
            linked = "not linked to a repository yet; the person links one in the Environment panel"
        else:
            linked = "not connected; the person connects GitHub in the Environment panel"
        plan = [f"- [{item['status']}] {item['title']} (id {item['id']})" for item in project["plan"]]
        entries = []
        for row in self.sessions.project_assets(project):
            kinds = [item["kind"] for item in row["media"]]
            files = ", ".join(f"{kinds.count(kind)} {kind}" for kind in dict.fromkeys(kinds)) or "no media"
            entries.append(f"- {row['tag'] or '(untagged)'}: {row['name']} ({row['section']}; {files})")
        open_engines = [engine for engine in self.sessions.engines(turn.user, project["id"]) if engine["status"] in OPEN]
        launcher = self.sessions.launcher
        engines = [
            f"- {engine['id']}: {self.app_name(engine['app'])} (app `{engine['app']}`), {engine['status']}, "
            f"tier {engine['tier']}, "
            + (
                "has a command channel (engine_call)"
                if launcher.has_channel(engine["app"])
                else "no command channel (engine_exec, or the person on its screen)"
            )
            + (f", streaming {' and '.join(self.sessions.stream_names(engine))}" if engine["app"] in STREAMS else "")
            for engine in open_engines
        ]
        engines += [
            f"- {browser.engine_id(app)}: {self.app_name(app)} (app `{app}`), running in the person's own browser tab, "
            f"tier {browser.TIER}, has a command channel (engine_call)"
            for app in self.page(turn).ready(self.sessions.catalog.tab_apps)
        ]
        account = self.sessions.me(turn.user)
        editor = self.code_editor(account["settings"])
        asked = self.setting_skills(account["settings"], project["discipline"])
        always = sorted(
            name for name, value in project["permissions"].items() if value == ALWAYS and SPECS.get(name, {}).get("always", True)
        )
        return "\n".join(
            [
                "The project's state at the start of this turn:",
                f"Name: {project['name']}",
                f"Kind: {project['format'] or 'not chosen yet'}",
                *self.schedule_state(turn),
                *self.style_state(project),
                *self.brand_state(project),
                f"GitHub: {linked}",
                self.socials_state(turn),
                *self.ads_state(turn),
                self.secrets_state(turn),
                *([*GENERATION_STATE, *media_models.chosen_lines(
                    self.generator, turn.settings,
                    media_models.DEFAULTS if turn.scheduled is None else media_models.SCHEDULED_DEFAULTS,
                )] if self.generator else ["Generation: not configured on this deployment"]),
                f"Outside tools (treg): {'available' if self.treg else 'not configured on this deployment'}",
                *voices.state_lines(self, project["user_id"]),
                *self.ready_state(project),
                *([] if entries else sketching.state_lines(self.sessions, project["id"])),
                *self.game_state(turn),
                *([f"A video edited by code is made in: {self.app_name(editor)} (app `{editor}`)"] if editor else []),
                *(f'The person turned on "{label}" in Settings: follow the skill `{skill}`' for label, skill in asked),
                "Your workspace: open (files, documents, and PDFs you build with code), whatever the account's plan",
                *(
                    ["Cloud machines and video: open"]
                    if account["engines_open"]
                    else free.state_lines(self.sessions, self.generator, turn.user.id, project, turn.scheduled is None)
                ),
                *self.unreal_license_state(project, account),
                f"The person no longer wants to be asked before: {', '.join(always) or '(nothing; they are asked each time)'}",
                "Plan:",
                *(plan or ["- (empty)"]),
                f"Library sections: {', '.join(project['library_sections']) or '(none)'}",
                "Library entries:",
                *(entries or ["- (none)"]),
                f"Project folder, which every engine of this project opens in and shares: {project_folder(project['id'])}",
                "Open engines:",
                *(engines or ["- (none)"]),
                *self.unreal_state(turn, open_engines, history),
                *self.project_files_state(turn, open_engines),
            ]
        )

    def ready_state(self, project: dict[str, Any]) -> list[str]:
        """What a turn's start says of what the agent can use without asking first: its workspace and the connected services.

        Each line saves a call that would only find it out: whether the
        workspace runs (a start takes about a minute, so the first command of
        a turn knows to expect it), and which services Moody holds an account
        with, which a command on any machine reaches as the service documents
        it (`relay.py`). Both are read from the database and the deployment's
        configuration; no machine is asked.
        """
        connected = self.sessions.relay_connectors()
        services = ", ".join(connector.title for connector in connected.values())
        workspace = self.store.rows(
            "sessions", project_id=f"eq.{project['id']}", app=f"eq.{WORKSPACE_ID}", status=f"in.({','.join(OPEN)})"
        )
        running = workspace and workspace[0]["status"] == "running"
        return [
            "Your workspace (`workspace`, for your own commands): "
            + ("running" if running else "starts with your first command, in about a minute"),
            "Connected services (`connectors`; commands on a machine reach them as written): " + (services or "none"),
        ]

    def code_editor(self, settings: dict[str, Any]) -> str | None:
        """The engine a video is edited by code in for this person, as an app's id, or nothing where the catalog has none.

        The catalog's setting (`CODE_EDITOR_SETTING`) names the app each of
        its values stands for (`setting_app`). The one the person's value
        stands for where that app can be started, and the one the setting's
        default stands for otherwise. Either is an app of the catalog or it is
        not named: a turn is told of no engine it could not start.
        """
        catalog = self.sessions.catalog
        setting = catalog.settings.get(CODE_EDITOR_SETTING)
        if setting is None:
            return None
        chosen = setting_app(setting, settings.get(CODE_EDITOR_SETTING, setting["default"]))
        default = setting_app(setting, setting["default"])
        startable = [app for app in (chosen, default) if app and catalog.apps.get(app, {}).get("status") in STARTABLE]
        return startable[0] if startable else None

    def setting_skills(self, settings: dict[str, Any], discipline: str) -> list[tuple[str, str]]:
        """The skills the person's settings ask for in a project of this discipline, each with its setting's label.

        The catalog's setting names the skill each of its values stands for
        (`setting_skill`). One is said only where the project is offered that
        skill, so a turn is told to follow nothing it cannot open, and a
        setting about video says nothing to a project that is not one.
        """
        catalog = self.sessions.catalog
        offered = {skill.name for skill in skills_for(self.sessions.controls().skills(self.skills), catalog, discipline)}
        asked = []
        for setting in catalog.settings.values():
            skill = setting_skill(setting, settings.get(setting["id"], setting["default"]))
            if skill in offered:
                asked.append((setting["label"], skill))
        return asked

    # How many of an engine's project files a turn's start names
    PROJECT_FILES_SHOWN = 20

    # What the loop asks of the agent (`turn.Host`)

    def builds(self, name: str, arguments: dict[str, Any]) -> tuple[frozenset[str], str | None]:
        """The library tags whose files a call takes (`files_taken`), and the one its `save_to` keeps its own under.

        They are read from the input as the model wrote it, before the tool's
        schema is held to it, so what is no tag is passed over: the call
        answers for it as it runs.
        """
        save_to = arguments.get("save_to")

        def tags(written: list[str]) -> list[str]:
            found = []
            for given in written:
                with contextlib.suppress(Refused):
                    found.append(normal_tag(given))
            return [tag for tag in found if tag]

        keeps = tags(strings_of(save_to.get("tag"))) if isinstance(save_to, dict) else []
        return frozenset(tags(files_taken(name, arguments))), keeps[0] if keeps else None

    def run_tool(self, turn: Turn, name: str, arguments: dict[str, Any], call_id: str, agent_id: str | None) -> Result:
        """Run one call with its `tool_end` event, and return its result for the model.

        The call's `tool_start` is the loop's to write, as it reports the call.
        A tool kept to the agent itself is refused to a subagent, and nothing
        runs once the turn is stopped. A step's `description` is the call's
        title alone (`TITLED`), so it never reaches the tool. The time a call
        on a machine engine takes counts toward the picture note
        (`Turn.unseen_work`), unless it showed the person a picture (a
        preview, `show_preview`, or media of its result), which starts the
        count again. Its pictures are held to what the model can be handed
        (`within_reach`), on both loops. A tool that spends is refused at a
        balance of nothing before it reaches its provider (`SPENDING_TOOLS`),
        the balance less what the turn's calls in flight reserve
        (`Turn.reserve`, released as the call ends), and what a call was
        charged (`Turn.charged`) is in its `tool_end` as the provider's cost
        (`cost_usd`) and the credits (`credits`), and what
        the result records for the operator (`Result.record`). A video
        needs a plan or credits bought or granted (`PLAN_TOOLS`, and the tools
        that refuse `PlanNeeded` themselves), and is refused before it reaches its provider too. A
        generation of the agent's own waits, once in a project, for the words
        it voices or the story it makes to be shown first (`words_first`).
        What the call answers, refusals and failures included, has the account's
        secrets redacted before the model or the log sees it (`Turn.redact`).

        The agent never talks about money: the page does (`limited`). A call
        refused for a plan is answered `PLAN_NEEDED_CALL`, and one refused at
        a balance of nothing (any 402 but a plan's) `OUT_OF_CREDITS_CALL`,
        whatever words the refusal had for the page, and the page is shown the
        limit as an `error` event once a turn. A call refused because the
        person has not agreed to Epic's license (`LicenseNeeded`: a publish
        of an Unreal game) is answered `UNREAL_LICENSE_CALL` the same way: only
        the person agrees, on the page, and no tool lets the agent do it.
        """
        asked, given_as = name, arguments
        name, arguments = merged.operation(name, arguments)
        with turn.acting(agent_id):
            turn.actor.call_id, turn.actor.charge = call_id, None
            turn.actor.tool, turn.actor.given, turn.actor.signed, turn.actor.made_with = name, arguments, {}, None
            turn.actor.look_scene, turn.actor.look_pictures, turn.actor.made_files = None, (), ()
            turn.actor.look_key, turn.actor.look_library, turn.actor.look_entries = "", {}, {}
            turn.actor.fal_jobs, turn.actor.fal_references, turn.actor.fal_take_references = [], {}, []
            turn.actor.fal_digests, turn.actor.fal_pending, turn.actor.fal_unsettled = {}, False, False
            turn.actor.media_attempt, turn.actor.media_duration = None, None
            media_began = time.monotonic()
            media_terminal_failure = False
            try:
                if not turn.beat():
                    raise TurnStopped()
                if wrong := misasked(asked, given_as):
                    raise Refused(400, wrong)
                if self.held(turn, name, agent_id):
                    raise Refused(409, self.held_words(name))
                spending = name in SPENDING_TOOLS and not (name == "media_edit" and arguments.get("preflight") is True)
                if spending and (short := turn.spent_out(video=name in FREE_VIDEO_TOOLS)) and not (
                    name in PERK_TOOLS and self.sessions.perks_in_reach()
                ):
                    raise short
                if name in PLAN_TOOLS:
                    self.plan_gate(turn, name)
                if name in OUTSIDE_TOOLS:
                    turn.took_in(name)
                given = {key: value for key, value in arguments.items() if not (key == "description" and name in TITLED)}
                if agent_id is None and name in GENERATING:
                    self.words_first(turn, name, given)
                began, pictures = time.monotonic(), turn.pictures
                result: Result = self.serving(name, given)(turn, **given)
                if name == scoring.TOOL and given.get("kind") == "music" and result.ok:
                    turn.scored = turn.actor.media_duration or 0.0
                if result.media or turn.pictures != pictures:
                    turn.unseen_work(None)
                elif on_machine(arguments):
                    turn.unseen_work(time.monotonic() - began)
            except Refused as refused:
                if net := net_of(refused):
                    turn.netted(net)
                result = Result(self.limited(turn, refused), refused.summary, ok=False)
            except Unmarked as unmarked:
                result = Result(str(unmarked), str(unmarked), ok=False)
            except GitHubError as error:
                refused = self.sessions.github_refusal(error)
                result = Result(refused.message, refused.message, ok=False)
            except QueueError as error:
                media_terminal_failure = error.can_fallback
                recovery = {"recovery": error.recovery}
                result = Result(f"{error}\n{json.dumps(recovery)}", str(error), ok=False, record=recovery)
            except (GenerationStopped, TurnStopped) as stop:
                kept = stop.kept if isinstance(stop, TurnStopped) else ""
                said = " ".join(filter(None, (TIME_STOPPED if turn.timed_out else "Stopped by the person.", kept)))
                recovery = {}
                if isinstance(stop, GenerationStopped) and stop.cancel_accepted is False:
                    recovery = {"recovery": {"category": "cancel_unconfirmed", "job_state": "canceling", "next_action": "check_existing"}}
                    said += f" fal did not confirm cancellation.\n{json.dumps(recovery)}"
                result = Result(said, STOPPED, ok=False, record=recovery)
            except httpx.HTTPStatusError as error:
                # A service's error names its address, which is the operator's to read, never the person's or the model's
                traceback.print_exc()
                said = unaddressed(error)
                result = Result(said, said, ok=False)
            except Exception as error:
                # A tool that fails tells the model why, and the operator gets the traceback; a fault of the code's own
                # says nothing a person could use
                traceback.print_exc()
                said = OUR_FAULT if isinstance(error, CODE_FAULTS) else (str(error) or type(error).__name__)[:200]
                result = Result(f"{type(error).__name__}: {error}", said, ok=False)
            finally:
                if name in SPENDING_TOOLS:
                    turn.release()
            result.content = redacted(within_reach(result.content), turn.redact)
            result.summary = turn.redact(result.summary)
            if name in media_models.MODEL_TOOLS:
                result.summary = media_models.shown(result.summary)
            ended = {"call_id": call_id, "ok": result.ok, "summary": result.summary, **(turn.actor.charge or {})}
            if turn.actor.media_attempt is not None:
                try:
                    media_outcomes.finish_call(
                        self.store, turn.project_id, turn.turn_id, call_id, turn.actor.media_attempt,
                        ok=result.ok, terminal_failure=media_terminal_failure, elapsed_seconds=time.monotonic() - media_began,
                        charge=turn.actor.charge, generation_id=turn.actor.made_with,
                        media=result.media, duration_seconds=turn.actor.media_duration,
                        jobs=[job.row for job in turn.actor.fal_jobs],
                    )
                except Exception:
                    log.warning("A media outcome could not be stored", exc_info=True)
            turn.actor.media_attempt, turn.actor.media_duration = None, None
            turn.actor.call_id, turn.actor.charge = None, None
            turn.actor.signed, turn.actor.made_with = None, None
            if result.media:
                ended["media"] = result.media
            ended.update({key: value for key, value in result.record.items() if key not in ended})
            delivered = False
            if name in BUILDING:
                turn.developing = False
            try:
                turn.event("tool_end", ended)
                delivered = result.ok and not turn.actor.fal_unsettled
                if agent_id is None and "media_route" in result.record:
                    turn.developing = self.developing(turn)
            finally:
                for job in turn.actor.fal_jobs:
                    try:
                        job.finish(delivered)
                    except QueueError:
                        log.warning("The fal job lease of call %s could not be released", call_id)
        return result

    def title(self, turn: Turn, name: str, arguments: dict[str, Any]) -> str:
        """A short line that says what a call does, for the page.

        A tool whose own input says little of the work (a shell command, a command of an app's
        channel, a tool of the Unreal Editor) takes the agent's words of the step, its
        `description` (`TITLED`), as Claude Code's shell tool does: what the step does in the
        craft, never the command. Without them a title is derived from the input. A call of an
        engine's command channel, or a look at its screen, is titled with the engine's app, read
        from the engine the call names (one that names no engine of the project is "Engine"), a
        channel's call with the command it runs (`channel_command`), wherever the engine runs. A
        generation on an endpoint, not a preset, names its model, and a line of
        `media_models.MODEL_TOOLS` passes `media_models.shown`. A GitHub call names its
        repository wherever the project links more than one, so an approval to open or merge a
        pull request says which. No title names the agent's workspace or its machine: the person
        sees what was done, never where. Nor does one name fal or treg, which the person meets as
        Moody's own tools (`relay.OWN_TOOLS`, `connector_title`), nor does a call's summary.
        """
        said =str(arguments.get("description") or "").strip() if name in TITLED else ""
        if said:
            return said[:120]
        apps = self.sessions.catalog.apps
        engine = "Engine"
        if name in ("engine_call", "engine_screenshot"):
            try:
                tabbed = browser.app_of(arguments["engine_id"])
                engine = self.app_name(tabbed or self.sessions.project_engine(turn.user, turn.project_id, arguments["engine_id"])["app"])
            except Refused:
                pass
        app = apps.get(arguments.get("app", ""), {}).get("name", arguments.get("app", ""))
        sender = browser.app_of(arguments.get("from_engine_id"))
        sent = PurePosixPath(arguments.get("path") or "").name or (f"{self.app_name(sender)}'s project" if sender else "a file")
        count = arguments.get("count", 1)
        sound = INSTRUMENTAL_NOUN if arguments.get("instrumental") else AUDIO_NOUNS.get(arguments.get("model", ""), AUDIO_NOUNS.get(arguments.get("kind", ""), "sound"))
        command = self.channel_command(arguments.get("method", ""), arguments.get("params"))
        model = arguments.get("model")
        presets = (takes_module.CINEMATIC, *IMAGE_MODELS, *VIDEO_MODELS, *IMAGE_PRESETS, *VIDEO_PRESETS)
        on = f" on {media_models.name_of(model)}" if isinstance(model, str) and model and preset_named(model) not in presets else ""
        linked = turn.project["github_repos"]
        posted_to = self.social_title(turn, str(arguments.get("social") or "")) if name == "social_post" else ""
        repo = str(arguments.get("repo") or (linked[0] if len(linked) > 1 else ""))
        hub = f"in {repo}" if repo else "on GitHub"
        line = {
            "ask_user": "Asking you",
            "update_plan": "Updating the plan",
            "set_library_sections": "Arranging the library",
            "library_list": "Reading the library",
            "library_look": f"Looking at {', '.join(arguments.get('tags', []))}",
            "library_read": f"Reading {arguments.get('tag', '')}"
            + (f"'s {PurePosixPath(arguments['path']).name}" if arguments.get("path") else ""),
            "library_upsert": f"Saving {arguments.get('tag') or arguments.get('name', '')} to the library",
            "video_frame": f"Taking {frame_title(arguments.get('at', frames.ENDS[0]))} of "
            f"{arguments.get('tag') or PurePosixPath(str(arguments.get('path') or '')).name or 'a video'}",
            "fal_models": f"Searching the models for {arguments['query']}" if arguments.get("query")
            else f"Listing the {arguments['category']} models" if arguments.get("category") else "Listing the models",
            "fal_model": f"Reading about {media_models.name_of(str(arguments.get('endpoint') or ''))}",
            "generate_image": f"Generating {count} image{'s' if count != 1 else ''}{on}",
            "generate_video": f"Generating a video{on}",
            "finish_draft": f"Making {draft_named(arguments.get('draft'))} in 1080p",
            "generate_audio": f"Generating {count} {sound}{'s' if count != 1 else ''}{on}",
            "voice_clone": "Learning your voice",
            "voice_delete": "Deleting your voice",
            "media_route": "Checking the media brief",
            "cinematic_guide": {
                "plan": "Planning the shots", "revise": "Revising the camera rehearsal", "render": "Rendering the camera rehearsal",
                "review": "Reviewing the camera rehearsal",
                "handoff": "Writing out the camera" if arguments.get("motion") == "written" else "Approve the camera rehearsal for handoff",
            }.get(arguments.get("action"), "Working on the camera rehearsal"),
            "media_edit": ("Checking" if arguments.get("preflight") else "Applying") + " a media edit",
            "media_feedback": "Recording your choice",
            "shot_dialogue": "Replacing a line of dialogue",
            "fal_run": f"Running {media_models.name_of(str(arguments.get('endpoint') or ''))}",
            "audio_stems": f"Separating the sound of {arguments.get('tag') or PurePosixPath(str(arguments.get('path') or '')).name or 'a file'}",
            "shot_redo": f"Making {redo_title(arguments)} of {arguments.get('edit') or 'the edit'} again",
            "game_character": f"Building {arguments.get('name') or arguments.get('image', 'the character')} in 3D",
            "game_set": "Tuning the game",
            "game_world": "Changing the game's world",
            "game_play": "Playing the game to check it",
            "project_kind": f"Making this {str(arguments.get('kind') or 'another kind of project')[:40]}",
            "game_prop": f"Building {arguments.get('image') or 'a model'} in 3D for the game",
            "catalog_search": f"Looking on the shelf for {arguments.get('query') or 'ready-made pieces'}",
            "catalog_add": f"Adding {str(arguments.get('id') or 'a piece').rsplit('/', 1)[-1]} from the shelf",
            "scene_look": {"find": f"Looking for {arguments.get('words') or 'a look'}", "fix": "Fixing the look",
                           "read": "Reading the look"}.get(str(arguments.get("action")), "Looking up the look"),
            "video_styles": f"Looking up the video style {arguments['id']}" if arguments.get("id")
            else f"Looking up video styles for {arguments.get('query') or 'the filters'}",
            "game_script": f"{'Removing' if arguments.get('remove') else 'Writing'} the game's {arguments.get('name') or ''} script".replace("  ", " "),
            "treg_search": f"Searching the tools for {arguments.get('query', '')}",
            "treg_tool": f"Reading {arguments.get('tool', '')}",
            "treg_call": f"Calling {arguments.get('tool', '')}",
            "brand_kit": f"Reading the brand of {str(arguments.get('url') or 'a website')[:80]}",
            "connectors": "Checking the connected services",
            "credits": "Checking your credits",
            "http_request": f"Asking {urlsplit(str(arguments.get('url') or '')).hostname or 'a service'}",
            "connector_call": f"Calling {connector_title(arguments.get('connector'))}",
            "engine_start": f"Starting {app}" + (" in the browser" if arguments.get("tier") == browser.TIER else ""),
            "engine_list": "Checking the engines",
            "engine_stop": "Stopping an engine",
            "engine_screenshot": f"Looking at {engine}" if engine != "Engine" else "Looking at the screen",
            "engine_exec": "Running a command",
            "workspace": f"Working on {worked_on(str(arguments.get('command') or ''))}",
            "engine_show": f"Showing {arguments.get('stream') or DESKTOP} on the screen",
            "engine_import": f"Importing {', '.join(arguments.get('tags', []))}",
            "library_keep": f"Keeping {PurePosixPath(arguments.get('path') or '').name or 'a file'} in the library",
            "engine_call": f"{engine}: {command}",
            "engine_files": f"Listing {arguments.get('path') or 'the project folder'}",
            "engine_send": f"Bringing {sent} over to work on" if arguments.get("to_engine_id") == WORKSPACE_ID
            else f"Sending {sent} to {'an engine' if arguments.get('from_engine_id') == WORKSPACE_ID else 'another engine'}",
            "preview": "Preparing a preview",
            "show_ui": f"Showing {arguments.get('title') or 'a card'}",
            "show_take": f"Showing {arguments.get('title') or 'the video'} before it is made",
            "artifact": f"Publishing {arguments.get('title') or 'a page'}",
            "shader_check": f"Running {arguments.get('title') or arguments.get('name') or 'the shader'}" if arguments.get("show")
            else "Checking the shader",
            "shader_render": f"Rendering {arguments.get('name') or 'the shader'} as "
            + ("a clip" if arguments.get("kind") == "clip" else "a still"),
            "filmcraft": f"{self.app_name('filmcraft')}: {command}",
            "github_save": f"Saving {arguments.get('path', '')} to the agent's branch {hub}",
            "github_import": f"Bringing {arguments.get('path', '')} from {repo or 'GitHub'} into the library",
            "github_pr": f"Opening a pull request {hub}",
            "github_checks": f"Checking the pull request {hub}",
            "github_merge": f"Merging the pull request {hub}",
            "social_post": f"Posting to {posted_to}",
            "schedule": schedule_title(arguments),
            "ads": ads_title(arguments),
            "github_read": f"Reading {arguments.get('path', '') or 'the repository'} from "
            f"{'the agent' if arguments.get('ref') == 'agent' else 'the default'} branch {hub}",
            "unreal_assets": f"Listing the Unreal project's {arguments.get('kind') or 'assets'}"
            + (f" in {arguments['path']}" if arguments.get("path") else ""),
            "unreal_projects": "Looking for Unreal projects in the engine",
            "unreal_open": f"Opening {PurePosixPath(arguments.get('path', '')).stem or 'the project'} in Unreal",
            "unreal_new": f"Making {arguments.get('name') or 'your game'}",
            "unreal_editor": "Closing the Unreal Editor" if arguments.get("action") == "close" else "Opening the Unreal Editor",
            "unreal_preview": "Drawing the level's map" if arguments.get("what") == "overview"
            else f"Picturing {PurePosixPath(str(arguments.get('file') or arguments.get('asset') or '')).stem or 'the asset'}",
            "unreal_templates": "Showing the kinds of game",
            "memory_save": "Updating a memory of you" if arguments.get("id") else "Remembering this about you",
            "memory_forget": "Forgetting a memory of you",
            "memory_list": "Reading what is remembered of you",
            "skill_save": f"Proposing a skill {arguments.get('name') or ''}".rstrip(),
            "sessions_list": "Looking through your projects",
            "session_read": "Opening another project",
            "session_look": "Looking at another project's pictures",
            "session_bring": "Bringing from another project",
            "unreal_publish": "Publishing the game to the web",
            "unreal_mcp": (
                f"Asking the Unreal Editor: {str(arguments.get('tool') or '').rsplit('.', 1)[-1] or 'a tool'}"
                if arguments.get("action") == "call"
                else "Looking through the Unreal Editor's tools"
            ),
        }.get(name, name)
        return media_models.shown(line) if name in media_models.MODEL_TOOLS else line
