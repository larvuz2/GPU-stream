# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the operator reads of Moody, and what they set: a margin, an account's credits, and the models a turn runs on.

What they read is who uses Moody, what it cost, and what it charges.

The admin routes (`/v1/admin/...`, `api.py`) answer the deployment's
operator, not a user, and show other people's data, so three rules hold for
every one of them:

- They exist only where the deployment sets a password (`Config.admin_password`,
  from `MOODY_ADMIN_PASSWORD` in the Modal Secret `moody`). Without one
  `create_app` does not declare them, and each answers 404 as any path the API
  does not serve. The password lives in that Secret alone, never in the
  repository or the site's code, which are both public.
- Every request carries the password in a header of its own (`X-Moody-Admin`),
  never in the user `Authorization` bearer, so neither credential can stand in
  for the other, and `Gate` checks it in constant time. Failed attempts are
  counted per client in memory, and a client that fails `LOCKOUT_FAILURES`
  times in a row is refused for `LOCKOUT_SECONDS`, its right password
  included. The count is per container: Modal runs the API in as many
  containers as its load needs, each with a count of its own, so the lockout
  slows guessing rather than capping it, and the password's length is what
  keeps it out of reach.
- They answer only what the page shows: names, addresses, counts, costs,
  prices, and the opening words of a message. Nothing here selects a secret,
  a key, a token, or a Sandbox id, so none can reach an answer; a message is
  read whole and answered only by its opening words (`opening`). Every answer
  is marked `Cache-Control: no-store` (`api.py`). Every route reads but four,
  the offers' aside (`offers.py`). One keeps the agent's settings
  (`PUT /v1/admin/agent`, `workings.py`), which `controls.py` bounds: they can
  spend more of a turn's budget and drop a step the agent is held to, and can
  reach no secret, no other limit, and no approval a tool already asks for.
  One sets the margin of one item of the catalog's `margins`
  (`PUT /v1/admin/pricing/{item}`, `Reports.set_margin`): the percent over
  what a thing cost Moody that its charges add. It is bounded where it is
  taken, an item the catalog names and a percent from 0 to 100 (which the
  table's check holds again), so the most a wrong margin does to a charge is
  make it free or twice the cost, until the operator sets it back. Another
  adds credits to one account by hand (`POST /v1/admin/users/{id}/credits`,
  `Reports.grant_credits`): a whole number from 1 to `GRANT_MOST`, written to
  the ledger with the reason `grant`, whose rows are the record of every such
  grant (`Reports.grants`). So the password can raise a balance, by at most
  that much a request, and can lower none or change anything else of an account.
  The last chooses the default model or the builder model, the `balanced`
  tier (`PUT /v1/admin/models/{role}`, `Reports.set_agent_model`): only a
  Claude model on offer (`models.Models`), each of which has a price, so a
  wrong choice costs what that model costs and nothing runs unpriced.

Everything is computed here, in Python, over the service's store (`Store.every`,
a page of the Data API at a time), from the tables and events the rest of the
control plane writes; no migration adds a view or a function for it. A
`Period` reads what one answer needs, each table once and only when asked
for, bounded by the period: `days` of 1, 7, 30, or 90 whole UTC days, today's
included, so the per-day series adds up to the period's totals. Who was active
in the last 1, 7, and 30 days is rolling, whatever the period, which is why the
messages and usage of the last 30 days are read even for a shorter one. A
period of 90 days on a busy deployment reads every event of the kinds below for
that long, which is where a Postgres function would pay for itself, and the
place to add one.

The first minutes (`Reports.first_minutes`) are read from the same log: how
long the person of each opened project waited for its first words and its
first real thing.

A turn is what the operator calls a session of the agent: the events that share
its `turn_id`, from the `user_message` that began it (`moody_begin_turn`) to the
`turn_end` the database closes it with (`moody_end_turn`). Its `usage` carries
the tokens, the model's cost, the seconds, the loop, and the model
(`turn.BaseTurn.report`); its `tool_start` events name each call by Moody's name
for its tool, its `tool_end` events how each ended, its `agent` events its
subagents' cards, its `engine` events the engines it started or showed, and its
`error` events why it stopped where that was not the agent finishing, with the
person's `limit` it reached where that was why. What a spending call cost
Moody is its `tool_end`'s `cost_usd` (fal's estimate, treg's charge), added to
the turn's generation spend; a `tool_end` written before it carried one says it
at the end of its summary instead ("about $0.15", "$0.003", or "under $0.01",
which counts as nothing), which `generation_cost` reads. A turn belongs to the
day it began, and one that began before the period is not counted in it.

An engine is a row of `sessions`, with the credits it was charged and the
minutes it ran, or an app in the person's browser tab, which is no row: its
page's `browser_state` events say when it was ready and when it closed or
failed, and it costs no credits. Credits spent on engines in a period are
the ledger's `compute` rows of that period (`moody_charge_session`).

A charge draws on two things, and the ledger keeps both parts of it: what it
took from the week's allowance of the account's plan (a row's `allowance`)
and what it took from the extra credits, the balance (a row's `delta`, as
every row's always was). Every figure of credits charged here is the two
together (`charged`), and the pricing report gives each item's split beside
it. An account's `credits` is its extra credits alone, and an operator's
grant adds to those.

What Moody charges is the pricing report (`Reports.pricing`): each margin
item's percent, the operator's or the catalog's, beside what the ledger
charged under it in the period, the price of each machine tier at the margin
of `compute`, and the plans, their weekly allowances, their subscribers, and
the credits granted into balances, where a `plan` row is one granted before
plans gave a weekly allowance instead.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import re
import statistics
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from functools import cached_property
from typing import Any, Callable

import httpx

import free
import offers
import signup_source
from fal_queue import OUTAGE_CATEGORIES
from models import ANTHROPIC, ROLES, Models
from service import Catalog, Refused, Sessions, Store, is_id
from service_payments import FUNDED
from turn import STOPPED

# The periods a report covers, in whole UTC days, today's included
PERIODS = (1, 7, 30, 90)
DEFAULT_PERIOD = 7
# The rolling windows, in days, in which a user who began a turn counts as active
ACTIVE_WINDOWS = (1, 7, 30)
# The turns one answer lists by default and at most, newest first
TURN_ROWS = 200
TURN_ROWS_MAX = 1000
# How much of the message that began a turn is shown
OPENING_CHARACTERS = 140
# Wrong passwords a client may send in a row before it is refused for a while, and how long
LOCKOUT_FAILURES = 5
LOCKOUT_SECONDS = 60
# The most clients whose failures are remembered; past it the count starts over
CLIENTS_REMEMBERED = 10_000
# How long a person may wait for the first words and the first real thing: the two marks the first minutes are held to
FIRST_MINUTE = 60
THIRD_MINUTE = 180
# The events that show a person the first words of a turn or its first real thing
FIRST_KINDS = ("text", "ui", "preview", "artifact", "game", "library")
# The events a turn's figures are read from beyond its message and usage
TURN_KINDS = ("tool_start", "tool_end", "agent", "error", "turn_end", "engine", "preview", "artifact", "library")
# How long after one turn another still belongs to an account's first visit
FIRST_VISIT_GAP = timedelta(hours=1)
# The services whose refusal of Moody's account is an outage the operator sees (`Period.outages`)
GENERATION, MODEL = "generation", "model"
# The tools that generate, whose results report what fal estimates they cost
GENERATORS = ("generate_image", "generate_video", "generate_audio", "fal_run", "media_edit", "audio_stems", "shot_redo", "shot_dialogue", "finish_draft")
# The tools that spend: the generators, and a treg call or a call to a connected service, whose result reports what
# the service charged where it says
SPENDERS = (*GENERATORS, "treg_call", "brand_kit", "connector_call")
# The estimate a generation's summary ended with before its `tool_end` carried `cost_usd`, or a treg call's charge
GENERATION_COST = re.compile(r"(?<!under )\$(\d+(?:\.\d+)?)")
# The connector of the tools that drive an engine without naming its app
ENGINES = "engine"
# The outside service each of the agent's tools reaches, by the name its `tool_start` gives it (Moody's names:
# `agent_tools.TOOLS`, `turn.BUILT_INS`). A tool not named here reaches nothing outside Moody: the plan, the library, a
# skill, a card, a question. An engine's tools reach the engine, by its app where the tool is that app's own.
CONNECTORS: dict[str, str] = {
    **{name: "fal" for name in (*GENERATORS, "fal_models", "fal_model")},
    **{name: "github" for name in ("github_save", "github_read", "github_import", "github_pr", "github_checks", "github_merge")},
    "unreal_assets": "github",
    "web_search": "web",
    "web_fetch": "web",
    **{name: "treg" for name in ("treg_search", "treg_tool", "treg_call", "brand_kit")},
    **{name: "connectors" for name in ("connectors", "connector_call")},
    "social_post": "socials",
    "ads": "ads",
    **{
        name: ENGINES
        for name in (
            "engine_start",
            "engine_list",
            "engine_stop",
            "engine_screenshot",
            "engine_exec",
            "engine_show",
            "engine_import",
            "engine_call",
            "engine_files",
            "engine_send",
            "library_keep",
            "preview",
        )
    },
    "filmcraft": "engine:filmcraft",
    "unreal_projects": "engine:unreal",
    "unreal_open": "engine:unreal",
    "unreal_publish": "engine:unreal",
}
# How each connector that is not an engine's app is named on the page
CONNECTOR_NAMES = {
    "fal": "fal", "github": "GitHub", "web": "The web", "treg": "treg", "connectors": "Connected services", "ads": "Ads", ENGINES: "Engines",
}
# The statuses of a plan that has a subscriber: paid, on trial, or with a payment being retried
SUBSCRIBED = ("active", "trialing", "past_due")
# The reasons of the ledger that grant credits, which the pricing report adds up
GRANTS = ("plan", "purchase", "signup")
# The ledger's reason for credits the operator adds by hand, and the most one grant adds
GRANT = "grant"
GRANT_MOST = 100_000
# A grant's reference as the page makes one per attempt (a UUID), which the ledger keeps under `grant:` and the account
GRANT_REFERENCE = re.compile(r"[A-Za-z0-9-]{8,64}")
# The margin item a machine's minutes are charged under
COMPUTE = "compute"
# Postgres' code for a column a query names that the table does not have
UNDEFINED_COLUMN = "42703"
# The sessions one read of the Data API names by id
IDS_PER_READ = 100
# The tier of an engine that runs in the person's browser tab (`service.BROWSER_TIER`), and what its page says of it
BROWSER = "browser"
BROWSER_OPENED = "ready"
BROWSER_CLOSED = ("closed", "failed")


def utc_now() -> datetime:
    """Now, in UTC: where every period ends."""
    return datetime.now(timezone.utc)


def parse_time(value: Any) -> datetime | None:
    """A timestamp of the database as a time, or nothing for none."""
    return datetime.fromisoformat(value) if isinstance(value, str) and value else None


def stamp(value: datetime | None) -> str | None:
    """A time as the answers write it, the database's ISO 8601, or nothing for none."""
    return value.isoformat() if value is not None else None


def money(amount: float) -> float:
    """Dollars as an answer carries them: to a hundredth of a cent, so sums of them still add up to the cent."""
    return round(amount, 4)


def charged(row: dict[str, Any]) -> float:
    """The credits a ledger row of a charge took: from the week's allowance and from the extra credits together."""
    return float(row.get("allowance") or 0) - float(row["delta"])


def grant_row(row: dict[str, Any]) -> dict[str, Any]:
    """A ledger row of a grant as the answers write it: its credits and when it was recorded."""
    return {"credits": float(row["delta"]), "at": row["created_at"]}


def minutes_between(start: datetime | None, end: datetime | None) -> float | None:
    """The minutes from one time to another, to a tenth, or nothing where either is unknown."""
    if start is None or end is None:
        return None
    return round(max((end - start).total_seconds(), 0) / 60, 1)


def generation_cost(data: dict[str, Any]) -> float:
    """What a spending call cost Moody, in dollars, by its `tool_end`: its `cost_usd`, or else what its summary says.

    A call's `tool_end` says its cost as a number (`agent.Agent.run_tool`); one
    written before it did ended its summary with fal's estimate or treg's
    charge in dollars, which is read in its place.

    A generation under a cent says so rather than a number ("under $0.01"),
    and counts as nothing, as does a treg call under a tenth of a cent; one
    fal gave no price for says nothing of its cost.
    """
    cost = data.get("cost_usd")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool):
        return float(cost)
    found = GENERATION_COST.search(str(data.get("summary") or ""))
    return float(found.group(1)) if found else 0.0


def opening(text: str, card: bool) -> str:
    """The first words of a message, about `OPENING_CHARACTERS` long, cut at a word, for a row of the turns table.

    A message that only locked in a card the agent showed has no words, and
    says so.
    """
    words = " ".join(text.split())
    if not words:
        return "(chose on a card)" if card else ""
    if len(words) <= OPENING_CHARACTERS:
        return words
    cut = words[:OPENING_CHARACTERS].rsplit(" ", 1)[0] or words[:OPENING_CHARACTERS]
    return cut.rstrip(",.;: ") + "…"


def ranked(counts: dict[str, Any], key: str, value: str) -> list[dict[str, Any]]:
    """Counts as rows, largest first, each `{key: name, value: count}`; ties in name order."""
    return [{key: name, value: count} for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


class Gate:
    """The admin password's check, with a client that keeps guessing wrong refused for a while.

    The password is compared as a SHA-256 digest with `hmac.compare_digest`,
    so the comparison takes the same time whatever the guess, its length
    included. A client is the address the ASGI server reports for the
    connection; a forwarded-for header is not read, since any caller writes
    one, and a count keyed by it is one a guesser resets at will. The counts are
    this container's alone, in memory (the module's docblock says why that is
    enough), and a lock keeps the threads that answer requests from losing one.
    """

    def __init__(self, password: str, clock: Callable[[], float] = time.monotonic) -> None:
        self.digest = hashlib.sha256(password.encode()).digest()
        self.clock = clock
        # Per client: the wrong passwords sent in a row, and until when it is refused (0 while it is not)
        self.failures: dict[str, tuple[int, float]] = {}
        self.lock = threading.Lock()

    def check(self, given: str | None, client: str) -> None:
        """Let a request through where it carries the password and its client is not locked out.

        Raises:
            Refused: 401 for no password and for a wrong one, 429 for a client locked out, which the wrong
                password that locks it out is already answered with.
        """
        with self.lock:
            now = self.clock()
            wrong, until = self.failures.get(client, (0, 0.0))
            if until > now:
                raise Refused(429, f"Too many wrong passwords. Try again in {math.ceil(until - now)} seconds.")
            if not given:
                raise Refused(401, "Enter the admin password.")
            if hmac.compare_digest(hashlib.sha256(given.encode()).digest(), self.digest):
                self.failures.pop(client, None)
                return
            if len(self.failures) >= CLIENTS_REMEMBERED:
                self.failures.clear()
            wrong += 1
            if wrong >= LOCKOUT_FAILURES:
                self.failures[client] = (0, now + LOCKOUT_SECONDS)
                raise Refused(429, f"Too many wrong passwords. Try again in {LOCKOUT_SECONDS} seconds.")
            self.failures[client] = (wrong, 0.0)
            raise Refused(401, "That password is not right.")


@dataclass
class TurnFacts:
    """One turn of the agent as its events tell it."""

    id: str
    project_id: str
    started: datetime
    text: str = ""
    # Whether the message locked in a card the agent showed
    card: bool = False
    # Whether a scheduled task began it, so it says nothing of the person being there
    scheduled: bool = False
    loop: str = ""
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    model_usd: float = 0.0
    seconds: float | None = None
    # Whether the turn wrote its `usage`, which a turn does as it ends however it ended
    reported: bool = False
    tools: Counter[str] = field(default_factory=Counter)
    # The tool of each call, by its id, which its `tool_end` names it by
    calls: dict[str, str] = field(default_factory=dict)
    generations: int = 0
    generation_usd: float = 0.0
    engine_apps: set[str] = field(default_factory=set)
    # Each subagent's newest card, by its id
    agents: dict[str, dict[str, str]] = field(default_factory=dict)
    errors: list[dict[str, Any]] = field(default_factory=list)
    stopped_call: bool = False
    ended: datetime | None = None
    # When the turn first showed or kept something it made: a preview, a page, or a library entry
    seen: datetime | None = None
    # When fal or the model's provider refused Moody's account in the turn, and when each last did its work, by
    # service (`GENERATION`, `MODEL`)
    refused: list[tuple[str, datetime]] = field(default_factory=list)
    worked: list[tuple[str, datetime]] = field(default_factory=list)

    def take(self, row: dict[str, Any]) -> None:
        """Count one event of the turn, after its message, in the order the log wrote them."""
        kind, data = row["kind"], row["data"] if isinstance(row["data"], dict) else {}
        if kind == "usage":
            self.reported = True
            if not data.get("own_key") and data.get("output_tokens") and all(name != MODEL for name, _ in self.refused):
                self.note(self.worked, MODEL, row)
            self.loop = str(data.get("loop") or self.loop)
            self.model = str(data.get("model") or self.model)
            self.input_tokens += int(data.get("input_tokens") or 0)
            self.output_tokens += int(data.get("output_tokens") or 0)
            self.model_usd += float(data.get("cost_usd") or 0)
            seconds = data.get("seconds")
            self.seconds = float(seconds) if isinstance(seconds, (int, float)) else self.seconds
        elif kind == "tool_start":
            tool = str(data.get("tool") or "unknown")
            self.tools[tool] += 1
            self.calls[str(data.get("call_id") or "")] = tool
        elif kind == "tool_end":
            summary = str(data.get("summary") or "")
            self.stopped_call = self.stopped_call or summary == STOPPED
            tool = self.calls.get(str(data.get("call_id") or ""))
            recovery = data.get("recovery")
            found = recovery if isinstance(recovery, list) else [recovery]
            if any(isinstance(one, dict) and one.get("category") in OUTAGE_CATEGORIES for one in found):
                self.note(self.refused, GENERATION, row)
            elif tool in GENERATORS and data.get("ok") and data.get("cost_usd"):
                self.note(self.worked, GENERATION, row)
            if tool in SPENDERS and data.get("ok"):
                self.generations += tool in GENERATORS
                self.generation_usd += generation_cost(data)
        elif kind == "agent" and data.get("agent_id"):
            self.agents[str(data["agent_id"])] = {
                "name": str(data.get("title") or data.get("name") or "Subagent"),
                "state": str(data.get("state") or ""),
            }
        elif kind == "engine" and isinstance(data.get("engine"), dict) and data["engine"].get("app"):
            self.engine_apps.add(str(data["engine"]["app"]))
        elif kind == "error":
            limit = data.get("limit")
            if data.get("outage") == MODEL:
                self.note(self.refused, MODEL, row)
            self.errors.append({"message": str(data.get("message") or ""), "limit": limit if isinstance(limit, str) else None})
        elif kind == "turn_end":
            self.ended = parse_time(row["created_at"])
        elif kind in ("preview", "artifact") or (kind == "library" and "asset" in data):
            self.seen = self.seen or parse_time(row["created_at"])

    @staticmethod
    def note(times: list[tuple[str, datetime]], service: str, row: dict[str, Any]) -> None:
        """Add an event's time to a service's, where the row says when it was."""
        if when := parse_time(row.get("created_at")):
            times.append((service, when))

    @property
    def cost_usd(self) -> float:
        """What the turn cost: its model and its generations."""
        return self.model_usd + self.generation_usd

    @property
    def outcome(self) -> str:
        """How the turn ended: `running`, `limit`, `error`, `stopped`, or `answered`.

        `running` is a turn the database has not ended, which is also one
        whose worker died until the project's next message closes it. A stop
        leaves no event of its own: a call or a subagent the turn left open is
        ended as stopped (`turn.BaseTurn.close`), which is what is read here,
        so a turn stopped while the agent was only writing reads as answered.
        """
        if self.ended is None:
            return "running"
        if any(error["limit"] for error in self.errors):
            return "limit"
        if self.errors:
            return "error"
        if self.stopped_call or any(card["state"] == "stopped" for card in self.agents.values()):
            return "stopped"
        return "answered"

    @property
    def duration(self) -> float | None:
        """How long the turn took, in seconds: as its loop measured it, else from its message to its end."""
        if self.seconds is not None:
            return self.seconds
        if self.ended is None:
            return None
        return round((self.ended - self.started).total_seconds(), 1)


def first_visits(period: Period, rows: dict[str, dict[str, Any]]) -> None:
    """What each account new in the period got from its first visit, into its row's `first`.

    A first visit is the account's first turn and those begun within
    `FIRST_VISIT_GAP` of the one before. `made` is whether it showed or kept
    anything (`TurnFacts.seen`), `minutes` from its first message to the first
    such thing, and `ended` how its last turn ended (`TurnFacts.outcome`).
    `None` for an account older than the period, whose first turns are not
    read, and for one that never sent a message.
    """
    visits: dict[str, list[TurnFacts]] = {}
    for turn in period.turns:
        user_id = period.user_of(turn)
        row = rows.get(user_id)
        if row is None or not period.within(parse_time(row["signed_up"])):
            continue
        visit = visits.setdefault(user_id, [])
        if not visit or turn.started - visit[-1].started <= FIRST_VISIT_GAP:
            visit.append(turn)
    for user_id, visit in visits.items():
        seen = next((turn.seen for turn in visit if turn.seen is not None), None)
        rows[user_id]["first"] = {
            "made": seen is not None,
            "minutes": None if seen is None else round((seen - visit[0].started).total_seconds() / 60, 1),
            "ended": visit[-1].outcome,
        }


def first_word(event: dict[str, Any]) -> datetime | None:
    """When an event first said something to the person, or nothing where it says nothing to them.

    The agent's own words count, from when they were first on the page
    (`first_shown`, where the block was shown while it was written), and so
    does a card it asked with. A subagent's words and a helper's reply do not.
    """
    data = event["data"]
    if event["kind"] == "ui":
        return parse_time(event["created_at"])
    if event["kind"] != "text" or data.get("agent_id") or data.get("reply_to") or not str(data.get("text") or "").strip():
        return None
    return parse_time(data.get("first_shown") or event["created_at"])


def first_thing(event: dict[str, Any]) -> datetime | None:
    """When an event put something real in front of the person, or nothing where it put nothing.

    A preview, a page, a game, a card with files on it, and a library entry
    with files are real things: each can be seen, played, heard, or opened.
    The studio's own rough sketch is not one, and nor are words, a plan, or an
    engine's screen.
    """
    kind, data = event["kind"], event["data"]
    real = (
        kind in ("preview", "artifact", "game")
        or (kind == "ui" and data.get("media"))
        or (kind == "library" and (data.get("asset") or {}).get("media"))
    )
    return parse_time(event["created_at"]) if real else None


def waited(seconds: list[float | None]) -> dict[str, Any]:
    """What a set of waits came to: how many had the thing, their median, and the share of all within each mark."""
    had = [value for value in seconds if value is not None]
    return {
        "reached": len(had),
        "median_seconds": round(statistics.median(had), 1) if had else None,
        "within_minute": round(sum(value <= FIRST_MINUTE for value in had) / len(seconds), 3) if seconds else None,
        "within_three": round(sum(value <= THIRD_MINUTE for value in had) / len(seconds), 3) if seconds else None,
    }


class Period:
    """The rows one admin answer reads, for `days` whole UTC days up to `now`, each read once and only when asked for."""

    def __init__(self, store: Store, catalog: Catalog, days: int, now: datetime) -> None:
        self.store = store
        self.catalog = catalog
        self.days = days
        self.now = now
        today = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        self.since = today - timedelta(days=days - 1)
        # How far back a turn counts toward who was active, whatever the period
        self.reach = min(self.since, now - timedelta(days=max(ACTIVE_WINDOWS)))

    def events(self, kinds: tuple[str, ...], since: datetime) -> list[dict[str, Any]]:
        """The events of these kinds written since a time, oldest first."""
        return self.store.every(
            "project_events",
            kind=f"in.({','.join(kinds)})",
            created_at=f"gte.{since.isoformat()}",
            select="id,project_id,turn_id,kind,data,created_at",
            order="id.asc",
        )

    def within(self, value: datetime | None) -> bool:
        """Whether a time falls in the period."""
        return value is not None and value >= self.since

    @cached_property
    def profiles(self) -> dict[str, dict[str, Any]]:
        """Every account, by its id: who it is, when it signed up, and the extra credits it has left."""
        rows = self.store.every("profiles", select="id,email,name,credits,created_at", order="id.asc")
        return {row["id"]: row for row in rows}

    @cached_property
    def signup_sources(self) -> dict[str, dict[str, Any]]:
        """Every account's row of where it came from (`signup_source.py`), by its id; none where the table is not migrated."""
        try:
            rows = self.store.every(
                signup_source.TABLE, select=f"user_id,{','.join(signup_source.VIEW_COLUMNS)}", order="user_id.asc"
            )
        except httpx.HTTPStatusError as error:
            if not Sessions.unmigrated(error):
                raise
            return {}
        return {row["user_id"]: row for row in rows}

    @cached_property
    def projects(self) -> dict[str, dict[str, Any]]:
        """Every project, by its id: whose it is, what it is called and is, and when it was made and last changed."""
        rows = self.store.every("projects", select="id,user_id,name,discipline,format,created_at,updated_at", order="id.asc")
        return {row["id"]: row for row in rows}

    @cached_property
    def away_runs(self) -> list[dict[str, Any]]:
        """The visits to people away (`away.py`) claimed in the period; none where the table is not migrated."""
        try:
            return self.store.every(
                "away_runs", created_at=f"gte.{self.since.isoformat()}", select="id,status,cost_usd,credits", order="id.asc"
            )
        except httpx.HTTPStatusError as error:
            if not Sessions.unmigrated(error):
                raise
            return []

    @cached_property
    def invited(self) -> set[str]:
        """The addresses the invite list names, in lowercase as it keeps them."""
        return {str(row["email"]).lower() for row in self.store.every("invites", select="email", order="email.asc")}

    @cached_property
    def all_turns(self) -> list[TurnFacts]:
        """Every turn begun since `reach`, oldest first; those before the period carry only their message and usage."""
        opened = self.events(("user_message", "usage"), self.reach)
        later = self.events(TURN_KINDS, self.since)
        found: dict[str, TurnFacts] = {}
        for row in sorted(opened + later, key=lambda row: row["id"]):
            turn_id = row.get("turn_id")
            if not turn_id or row["project_id"] not in self.projects:
                continue
            if row["kind"] == "user_message":
                data = row["data"] if isinstance(row["data"], dict) else {}
                started = parse_time(row["created_at"]) or self.now
                found[turn_id] = TurnFacts(turn_id, row["project_id"], started, str(data.get("text") or ""), "ui" in data, "scheduled" in data)
            elif turn_id in found:
                found[turn_id].take(row)
        return sorted(found.values(), key=lambda turn: turn.started)

    @cached_property
    def turns(self) -> list[TurnFacts]:
        """The turns begun in the period, oldest first."""
        return [turn for turn in self.all_turns if self.within(turn.started)]

    @cached_property
    def outages(self) -> list[dict[str, Any]]:
        """Each service refusing Moody's account now, as the log shows it: since when, the latest, and how often.

        A service is refusing where the period holds a refusal after the last
        time it did its work: a generation that was charged, or a request of
        a turn on Moody's key that the model answered. `since` is the first
        refusal of that run within the period, so a longer outage shows its
        start in a longer period.
        """
        found = []
        for service in (GENERATION, MODEL):
            worked = max((when for turn in self.turns for name, when in turn.worked if name == service), default=None)
            refused = sorted(
                when for turn in self.turns for name, when in turn.refused
                if name == service and (worked is None or when > worked)
            )
            if refused:
                found.append(
                    {"service": service, "since": stamp(refused[0]), "latest": stamp(refused[-1]), "refusals": len(refused)}
                )
        return found

    def user_of(self, turn: TurnFacts) -> str:
        """Whose turn it is: its project's user."""
        return self.projects[turn.project_id]["user_id"]

    @cached_property
    def engines(self) -> list[dict[str, Any]]:
        """Every engine of the period, newest first, as the sessions table shows it, with its user's id.

        A session is a row made in the period, its minutes from its start to
        its end, or to now while it runs. An app in the browser is a run from
        its page's `ready` to the `closed` or `failed` after it, of the same
        project and app; a run with no end recorded has no minutes, since its
        tab may have closed without saying so.
        """
        rows = self.store.every(
            "sessions",
            created_at=f"gte.{self.since.isoformat()}",
            select="id,user_id,project_id,app,tier,status,created_at,started_at,ended_at,end_reason,credits_used",
            order="id.asc",
        )
        found = []
        for row in rows:
            started = parse_time(row.get("started_at"))
            ended = parse_time(row.get("ended_at")) or (self.now if row["status"] == "running" else None)
            found.append(
                {
                    "id": row["id"],
                    "user_id": row["user_id"],
                    "project_id": row.get("project_id"),
                    "app": row["app"],
                    "tier": row["tier"],
                    "status": row["status"],
                    "created_at": row["created_at"],
                    "started_at": row.get("started_at"),
                    "ended_at": row.get("ended_at"),
                    "minutes": minutes_between(started, ended) or 0.0,
                    "credits": float(row.get("credits_used") or 0),
                    "end_reason": row.get("end_reason"),
                }
            )
        found.extend(self.browser_runs())
        return sorted(found, key=lambda run: run["created_at"], reverse=True)

    def browser_runs(self) -> list[dict[str, Any]]:
        """The runs of apps in the person's browser in the period, from the `browser_state` events their pages wrote."""
        runs: list[dict[str, Any]] = []
        open_runs: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for row in self.events(("browser_state",), self.since):
            project = self.projects.get(row["project_id"])
            data = row["data"] if isinstance(row["data"], dict) else {}
            app, state = str(data.get("app") or ""), data.get("state")
            if project is None or not app:
                continue
            place = (project["id"], app)
            if state == BROWSER_OPENED:
                run = {
                    "id": f"{BROWSER}-{row['id']}",
                    "user_id": project["user_id"],
                    "project_id": project["id"],
                    "app": app,
                    "tier": BROWSER,
                    "status": BROWSER_OPENED,
                    "created_at": row["created_at"],
                    "started_at": row["created_at"],
                    "ended_at": None,
                    "minutes": None,
                    "credits": 0,
                    "end_reason": None,
                }
                runs.append(run)
                open_runs.setdefault(place, []).append(run)
            elif state in BROWSER_CLOSED and open_runs.get(place):
                run = open_runs[place].pop()
                run.update(
                    status=state,
                    ended_at=row["created_at"],
                    minutes=minutes_between(parse_time(run["started_at"]), parse_time(row["created_at"])),
                    end_reason=str(data.get("error") or "")[:200] or None,
                )
        return runs

    @cached_property
    def ledger(self) -> list[dict[str, Any]]:
        """The ledger's rows of the period, oldest first: whose, how many credits, why, at what cost, and of which session."""
        return self.store.every(
            "credit_ledger",
            created_at=f"gte.{self.since.isoformat()}",
            select="user_id,delta,allowance,reason,cost_usd,session_id",
            order="id.asc",
        )

    @cached_property
    def credits_spent(self) -> dict[str, float]:
        """The credits each user was charged for engines in the period, by user id."""
        spent: dict[str, float] = {}
        for row in self.ledger:
            if row["reason"] == COMPUTE:
                spent[row["user_id"]] = round(spent.get(row["user_id"], 0.0) + charged(row), 3)
        return spent

    def person(self, user_id: str) -> dict[str, Any]:
        """A user as a row names them: their id, address, and name."""
        profile = self.profiles.get(user_id, {})
        return {"id": user_id, "email": profile.get("email") or "", "name": profile.get("name") or ""}

    def project(self, project_id: str | None) -> dict[str, Any] | None:
        """A project as a row names it: its id, name, discipline, and format; nothing for none, or one deleted."""
        found = self.projects.get(project_id or "")
        if found is None:
            return None
        return {name: found[name] for name in ("id", "name", "discipline", "format")}

    def connector_name(self, connector: str) -> str:
        """What the page calls a connector: its own name, or the app an engine's connector names."""
        if connector.startswith(f"{ENGINES}:"):
            app = connector.split(":", 1)[1]
            return self.catalog.apps.get(app, {}).get("name", app)
        return CONNECTOR_NAMES.get(connector, connector)

    def connectors(self, turn: TurnFacts) -> list[dict[str, Any]]:
        """The outside services a turn used, each with its calls, most called first (`CONNECTORS`).

        A call of an engine's tool that does not name the app is counted for
        the app where the turn started or showed engines of one app alone
        (its `engine` events), and as the engines' otherwise. Each app the
        turn started or showed is listed, with no calls of its own where the
        calls could not be told apart.
        """
        counted: Counter[str] = Counter()
        only_app = next(iter(turn.engine_apps)) if len(turn.engine_apps) == 1 else None
        for tool, calls in turn.tools.items():
            connector = CONNECTORS.get(tool)
            if connector == ENGINES and only_app is not None:
                connector = f"{ENGINES}:{only_app}"
            if connector is not None:
                counted[connector] += calls
        for app in turn.engine_apps:
            counted[f"{ENGINES}:{app}"] += 0
        return [
            {"id": connector, "name": self.connector_name(connector), "calls": calls}
            for connector, calls in sorted(counted.items(), key=lambda item: (-item[1], item[0]))
        ]

    def days_of_period(self) -> list[date]:
        """The UTC days of the period, oldest first."""
        first = self.since.date()
        return [first + timedelta(days=offset) for offset in range(self.days)]


class Reports:
    """The answers of the admin routes, each computed afresh from the store, and their writes."""

    def __init__(self, store: Store, catalog: Catalog) -> None:
        self.store = store
        self.catalog = catalog

    def period(self, days: int) -> Period:
        """The rows of a period, read as they are needed.

        Raises:
            Refused: 400 for a period that is none of `PERIODS`.
        """
        if days not in PERIODS:
            raise Refused(400, f"days is one of {', '.join(map(str, PERIODS))}.")
        return Period(self.store, self.catalog, days, utc_now())

    def overview(self, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
        """The figures at the top of the page, for the period.

        Users: how many there are, how many signed up in the period, and how
        many began a turn in the last 1, 7, and 30 days. Projects, all of them
        and by discipline, and how many were made in the period. Turns, and how
        they ended. What the model cost (each turn's `usage.cost_usd`), by loop
        and by model; what generations cost where their results say; the tokens
        read and written; and what a turn cost on average and at the median,
        model and generations together, over the turns that reported their
        usage. Engines, by app and by tier, the browser's included, their
        minutes, and the credits charged for them, with what a credit sells for
        (`credit_usd`, the catalog's). And a series by UTC day of turns, of the
        users who began one, and of what they cost.

        The work done for people who are away is `spend.away`, apart from
        every turn figure: its visits claimed in the period and those
        delivered, what they cost Moody, how much of that no one was charged
        for (the visits not delivered), and the credits the delivered ones
        charged. A charged visit's cost is in `cost_usd` alone, so nothing here
        counts it twice.

        `outages` is what refuses Moody's account now (`Period.outages`), none
        where nothing does.
        """
        period = self.period(days)
        turns, now = period.turns, period.now
        latest: dict[str, datetime] = {}
        for turn in period.all_turns:
            if turn.scheduled:
                continue
            user = period.user_of(turn)
            latest[user] = max(latest.get(user, turn.started), turn.started)
        disciplines = Counter(project["discipline"] for project in period.projects.values())
        reported = [turn for turn in turns if turn.reported]
        costs = [turn.cost_usd for turn in reported]
        by_loop: dict[str, dict[str, float]] = {}
        by_model: dict[str, dict[str, float]] = {}
        for turn in reported:
            for table, name in ((by_loop, turn.loop or "unknown"), (by_model, turn.model or "unknown")):
                row = table.setdefault(name, {"usd": 0.0, "turns": 0})
                row["usd"] += turn.model_usd
                row["turns"] += 1
        outcomes = Counter(turn.outcome for turn in turns)
        limits = Counter(error["limit"] for turn in turns for error in turn.errors if error["limit"])
        engines = period.engines
        visits = period.away_runs
        daily = []
        for day in period.days_of_period():
            that_day = [turn for turn in turns if turn.started.date() == day]
            daily.append(
                {
                    "day": day.isoformat(),
                    "turns": len(that_day),
                    "active_users": len({period.user_of(turn) for turn in that_day if not turn.scheduled}),
                    "spend_usd": money(sum(turn.cost_usd for turn in that_day)),
                }
            )
        return {
            "days": period.days,
            "since": stamp(period.since),
            "generated_at": stamp(now),
            "outages": period.outages,
            "users": {
                "total": len(period.profiles),
                "new": sum(period.within(parse_time(row["created_at"])) for row in period.profiles.values()),
                **{
                    f"active_{window}d": sum(started >= now - timedelta(days=window) for started in latest.values())
                    for window in ACTIVE_WINDOWS
                },
            },
            "projects": {
                "total": len(period.projects),
                "new": sum(period.within(parse_time(row["created_at"])) for row in period.projects.values()),
                "by_discipline": ranked(disciplines, "discipline", "projects"),
            },
            "turns": {
                "total": len(turns),
                "outcomes": dict(sorted(outcomes.items())),
                "errors": outcomes["error"],
                "limits": {"budget": limits["budget"], "steps": limits["steps"]},
            },
            "spend": {
                "model_usd": money(sum(turn.model_usd for turn in turns)),
                "generation_usd": money(sum(turn.generation_usd for turn in turns)),
                "generations": sum(turn.generations for turn in turns),
                "turn_average_usd": money(statistics.fmean(costs)) if costs else 0.0,
                "turn_median_usd": money(statistics.median(costs)) if costs else 0.0,
                "by_loop": [
                    {"loop": name, "usd": money(row["usd"]), "turns": int(row["turns"])}
                    for name, row in sorted(by_loop.items(), key=lambda item: -item[1]["usd"])
                ],
                "by_model": [
                    {"model": name, "usd": money(row["usd"]), "turns": int(row["turns"])}
                    for name, row in sorted(by_model.items(), key=lambda item: -item[1]["usd"])
                ],
                "away": {
                    "runs": len(visits),
                    "delivered": sum(run["status"] == "delivered" for run in visits),
                    "cost_usd": money(sum(float(run["cost_usd"]) for run in visits)),
                    "absorbed_usd": money(sum(float(run["cost_usd"]) for run in visits if run["status"] != "delivered")),
                    "credits": round(sum(float(run["credits"]) for run in visits), 3),
                },
            },
            "tokens": {
                "input": sum(turn.input_tokens for turn in turns),
                "output": sum(turn.output_tokens for turn in turns),
            },
            "engines": {
                "sessions": len(engines),
                "minutes": round(sum(run["minutes"] or 0 for run in engines), 1),
                "credits": round(sum(period.credits_spent.values()), 3),
                "credit_usd": self.catalog.data["credit_usd"],
                "by_app": ranked(Counter(run["app"] for run in engines), "app", "sessions"),
                "by_tier": ranked(Counter(run["tier"] for run in engines), "tier", "sessions"),
            },
            "daily": daily,
        }

    def users(self, days: int = DEFAULT_PERIOD, sessions: Sessions | None = None) -> dict[str, Any]:
        """One row per account, most recently active first.

        Who it is and since when, when it was last active (the latest of a
        turn it began in the last 30 days, a change to one of its projects,
        which beginning a turn also is, and an engine it started in the
        period), the extra credits it has left (its balance, beside any
        plan's weekly allowance), its projects, whether the invite list
        names it, where it came from and how it said it found Moody
        (`signup_source.view`, `None` where nothing is kept), and, for the
        period: its turns, their tokens and costs, its tool calls, its engines
        and their minutes and credits. The loop and the model are those of its
        latest turn of the last 30 days that reported them. `first` is what an
        account new in the period got from its first visit (`first_visits`).
        `sources` is how
        many of these accounts gave each answer, skipped it, or were not asked
        yet, most frequent first (`signup_source.tally`). With `sessions`, each
        row's `free` is `None` for an account that is paid for and whether its
        free video was made for one that is not, and `testers` sums those
        accounts: how many, their videos, and what their models and generations
        cost in the period.
        """
        period = self.period(days)
        rows: dict[str, dict[str, Any]] = {}
        for user_id, profile in period.profiles.items():
            rows[user_id] = {
                **period.person(user_id),
                "signed_up": profile["created_at"],
                "last_active": None,
                "credits": float(profile.get("credits") or 0),
                "invited": str(profile.get("email") or "").lower() in period.invited,
                "source": signup_source.view(period.signup_sources.get(user_id)),
                "projects": 0,
                "turns": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "model_usd": 0.0,
                "generation_usd": 0.0,
                "tool_calls": 0,
                "engine_sessions": 0,
                "engine_minutes": 0.0,
                "engine_credits": period.credits_spent.get(user_id, 0),
                "loop": None,
                "model": None,
                "first": None,
            }
        latest: dict[str, datetime] = {}

        def active(user_id: str, when: datetime | None) -> None:
            if when is not None and user_id in rows and (user_id not in latest or when > latest[user_id]):
                latest[user_id] = when

        for project in period.projects.values():
            if project["user_id"] in rows:
                rows[project["user_id"]]["projects"] += 1
                active(project["user_id"], parse_time(project["updated_at"]))
        for turn in period.all_turns:
            user_id = period.user_of(turn)
            if user_id not in rows:
                continue
            row = rows[user_id]
            if not turn.scheduled:
                active(user_id, turn.started)
            if turn.reported:
                row["loop"], row["model"] = turn.loop or None, turn.model or None
            if period.within(turn.started):
                row["turns"] += 1
                row["input_tokens"] += turn.input_tokens
                row["output_tokens"] += turn.output_tokens
                row["model_usd"] += turn.model_usd
                row["generation_usd"] += turn.generation_usd
                row["tool_calls"] += sum(turn.tools.values())
        for run in period.engines:
            if run["user_id"] in rows:
                rows[run["user_id"]]["engine_sessions"] += 1
                rows[run["user_id"]]["engine_minutes"] += run["minutes"] or 0
                active(run["user_id"], parse_time(run["created_at"]))
        for user_id, row in rows.items():
            row["last_active"] = stamp(latest.get(user_id))
            row["model_usd"], row["generation_usd"] = money(row["model_usd"]), money(row["generation_usd"])
            row["engine_minutes"] = round(row["engine_minutes"], 1)
        first_visits(period, rows)
        ordered = sorted(rows.values(), key=lambda row: (row["last_active"] or "", row["signed_up"] or ""), reverse=True)
        sources = signup_source.tally(period.signup_sources, rows, self.catalog.signup_sources)
        report = {"days": period.days, "users": ordered, "sources": sources}
        if sessions is not None:
            report["testers"] = self.testers(sessions, period, ordered)
        return report

    def testers(self, sessions: Sessions, period: Period, rows: list[dict[str, Any]]) -> dict[str, Any]:
        """Mark each row of the users report free or paid (`Sessions.paid_for`), and sum the free ones."""
        funded: dict[str, float] = {}
        for entry in self.store.every("credit_ledger", reason=f"in.({','.join(FUNDED)})", select="user_id,delta", order="id.asc"):
            funded[entry["user_id"]] = funded.get(entry["user_id"], 0.0) + float(entry["delta"])
        try:
            made = {row["user_id"] for row in self.store.every(free.TABLE, order="user_id.asc") if row.get("made_at")}
        except httpx.HTTPStatusError as error:
            if not sessions.unmigrated(error):
                raise
            made = set()
        found = []
        for row in rows:
            paid = sessions.has_plan(period.profiles[row["id"]]) or funded.get(row["id"], 0.0) > 0
            row["free"] = None if paid else {"video_made": row["id"] in made}
            if not paid:
                found.append(row)
        return {
            "accounts": len(found),
            "videos_made": sum(row["free"]["video_made"] for row in found),
            "cost_usd": money(sum(row["model_usd"] + row["generation_usd"] for row in found)),
        }

    def turns(self, days: int = DEFAULT_PERIOD, user: str | None = None, limit: int = TURN_ROWS) -> dict[str, Any]:
        """One row per turn of the agent in the period, newest first, up to `limit`, of one user's where `user` names one.

        Each row says when it began and whose it was, its project, the first
        words of the message that began it, its loop and model, how long it
        took, its tokens (the context it read and what it wrote), what its
        model and its generations cost, its tool calls with each tool's count,
        its subagents, its generations, the outside services it used
        (`Period.connectors`), and how it ended (`TurnFacts.outcome`), with the
        error where it ended on one. `total` is how many turns there were
        before the limit.

        Raises:
            Refused: 400 for a period that is none of `PERIODS`, a `user` that is no user's id, or a limit
                outside 1 to `TURN_ROWS_MAX`.
        """
        if user is not None and not is_id(user):
            raise Refused(400, "user is the id of a user.")
        if not 1 <= limit <= TURN_ROWS_MAX:
            raise Refused(400, f"limit is from 1 to {TURN_ROWS_MAX}.")
        period = self.period(days)
        chosen = [turn for turn in reversed(period.turns) if user is None or period.user_of(turn) == user]
        rows = []
        for turn in chosen[:limit]:
            error = next((error["message"] for error in turn.errors), None)
            rows.append(
                {
                    "id": turn.id,
                    "started_at": stamp(turn.started),
                    "user": period.person(period.user_of(turn)),
                    "project": period.project(turn.project_id),
                    "message": opening(turn.text, turn.card),
                    "loop": turn.loop or None,
                    "model": turn.model or None,
                    "seconds": turn.duration,
                    "input_tokens": turn.input_tokens,
                    "output_tokens": turn.output_tokens,
                    "model_usd": money(turn.model_usd),
                    "generation_usd": money(turn.generation_usd),
                    "cost_usd": money(turn.cost_usd),
                    "tool_calls": sum(turn.tools.values()),
                    "tools": ranked(turn.tools, "tool", "calls"),
                    "subagents": list(turn.agents.values()),
                    "generations": turn.generations,
                    "connectors": period.connectors(turn),
                    "outcome": turn.outcome,
                    "error": error,
                }
            )
        return {"days": period.days, "total": len(chosen), "limit": limit, "turns": rows}

    def sessions(self, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
        """One row per engine of the period, newest first (`Period.engines`), the browser's included.

        Each says whose it was, its project where it had one, its app and
        tier, its status, when it was made, started, and ended, its minutes,
        its credits, and why it ended where that was recorded. Nothing of its
        machine is shown: no Sandbox id, and no link.
        """
        period = self.period(days)
        rows = [
            {
                **{name: value for name, value in run.items() if name not in ("user_id", "project_id")},
                "user": period.person(run["user_id"]),
                "project": period.project(run["project_id"]),
            }
            for run in period.engines
        ]
        return {"days": period.days, "sessions": rows}

    def first_minutes(self, days: int, sessions: Sessions) -> dict[str, Any]:
        """How long people waited for the first words and the first real thing of each project they opened.

        A project's opening turn is the one its person's first message began,
        for the projects made in the period (`days` 0 is every project there
        is), timed from that message to the first event of the turn that says
        something (`first_word`) and to the first that shows something real
        (`first_thing`). A turn that ended without one never reached it, and
        counts against the shares, which are of all the opening turns. The
        team's own accounts and guests are left out, as are a project whose
        first message began no turn (a guest's claimed one) and one opened so
        lately that the longer mark has not passed. It is read from the log, so
        it covers the projects of before it was measured, where a block of
        words is timed at when it was whole.

        Raises:
            Refused: 400 for a period that is neither 0 nor one of `PERIODS`.
        """
        if days and days not in PERIODS:
            raise Refused(400, f"days is 0, for all time, or one of {', '.join(map(str, PERIODS))}.")
        period = self.period(days or PERIODS[-1])
        since = {"created_at": f"gte.{period.since.isoformat()}"} if days else {}
        people = {
            user_id for user_id, profile in period.profiles.items() if profile.get("email") and not sessions.on_team(profile)
        }
        projects = {
            row["id"]
            for row in self.store.every("projects", **since, select="id,user_id", order="id.asc")
            if row["user_id"] in people
        }
        messages = self.store.every(
            "project_events", kind="eq.user_message", **since, select="id,project_id,turn_id,created_at", order="id.asc"
        )
        opened: dict[str, dict[str, Any]] = {}
        for row in messages:
            if row["project_id"] in projects:
                opened.setdefault(row["project_id"], row)
        latest = period.now - timedelta(seconds=THIRD_MINUTE)
        turns = {
            row["turn_id"]: parse_time(row["created_at"])
            for row in opened.values()
            if row["turn_id"] and parse_time(row["created_at"]) <= latest
        }
        words: dict[str, datetime] = {}
        things: dict[str, datetime] = {}
        ids = list(turns)
        for start in range(0, len(ids), IDS_PER_READ):
            for event in self.store.every(
                "project_events",
                turn_id=f"in.({','.join(ids[start:start + IDS_PER_READ])})",
                kind=f"in.({','.join(FIRST_KINDS)})",
                select="id,turn_id,kind,data,created_at",
                order="id.asc",
            ):
                for found, read in ((words, first_word), (things, first_thing)):
                    when = read(event)
                    if when is not None and (event["turn_id"] not in found or when < found[event["turn_id"]]):
                        found[event["turn_id"]] = when

        def waits(found: dict[str, datetime]) -> list[float | None]:
            return [max((found[turn] - asked).total_seconds(), 0.0) if turn in found else None for turn, asked in turns.items()]

        return {
            "days": days,
            "projects": len(turns),
            "marks": [FIRST_MINUTE, THIRD_MINUTE],
            "word": waited(waits(words)),
            "thing": waited(waits(things)),
        }

    def margins(self) -> dict[str, float]:
        """Every margin item's percent now: the operator's where the `margins` table has a row for it, else the catalog's."""
        percents = {item: float(entry["percent"]) for item, entry in self.catalog.margins.items()}
        for row in self.store.every("margins", select="item,percent", order="item.asc"):
            if row["item"] in percents:
                percents[row["item"]] = float(row["percent"])
        return percents

    def margin_item(self, item: str, percent: float) -> dict[str, Any]:
        """A margin item as the pricing report names it: its id, name, what it covers, its percent, and its default."""
        entry = self.catalog.margins[item]
        return {"id": item, "name": entry["name"], "about": entry["about"], "percent": percent, "default": entry["percent"]}

    def machine_rates(self, rows: list[dict[str, Any]]) -> dict[str, tuple[str, float]]:
        """The tier and credits a minute of each session the ledger's rows name, by session id, read a hundred at a time."""
        ids = sorted({row["session_id"] for row in rows if row.get("session_id")})
        found: dict[str, tuple[str, float]] = {}
        for start in range(0, len(ids), IDS_PER_READ):
            chunk = ",".join(ids[start : start + IDS_PER_READ])
            for session in self.store.every("sessions", id=f"in.({chunk})", select="id,tier,credits_per_minute", order="id.asc"):
                found[session["id"]] = (session["tier"], float(session["credits_per_minute"]))
        return found

    def subscribers(self) -> Counter[str]:
        """How many accounts hold each plan, counting a subscription that is paid, on trial, or retrying a payment.

        The plan is a column of the profile that billing writes; on a database
        whose migrations do not have it yet, nobody holds one.
        """
        try:
            rows = self.store.every("profiles", plan_status=f"in.({','.join(SUBSCRIBED)})", select="plan", order="id.asc")
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 400 and error.response.json().get("code") == UNDEFINED_COLUMN:
                return Counter()
            raise
        return Counter(row["plan"] for row in rows if row.get("plan"))

    def pricing(self, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
        """What Moody charges, and what that brought in over the period.

        Each margin item: its percent and default, and the ledger's charges
        under it in the period, with the credits they took (`charged`), how
        many of those came from plans' weekly allowances (`from_allowance`)
        and how many from extra credits (`from_extra`), what all of them sell
        for at the credit's price (`revenue_usd`, at `credit_usd`; a plan's
        allowance is paid for by its subscription, not by the credit), and
        what the things charged for cost Moody. A machine's minutes carry no
        cost of their own, so theirs is the minutes the period charged (each
        row's credits over its session's rate a minute) at the tier's
        `cost_usd_hour`. Each tier: what it costs, and its price at the margin
        of `compute`, in credits and in dollars an hour. Each plan on sale at
        its current version (`plans`) with its weekly allowance and its
        subscribers, each credit pack, and the credits the period granted into
        balances by plan (rows from before plans gave an allowance), purchase,
        and sign-up.
        """
        period = self.period(days)
        percents = self.margins()
        rows = period.ledger
        rates = self.machine_rates([row for row in rows if row["reason"] == COMPUTE])
        credit_usd = self.catalog.credit_usd
        items = []
        for item, percent in percents.items():
            under = [row for row in rows if row["reason"] == item]
            credits = round(sum(charged(row) for row in under), 3)
            from_allowance = round(sum(float(row.get("allowance") or 0) for row in under), 3)
            if item == COMPUTE:
                cost = 0.0
                for row in under:
                    tier, rate = rates.get(row.get("session_id") or "", ("", 0.0))
                    if rate > 0 and tier in self.catalog.machines:
                        cost += charged(row) / rate * self.catalog.machines[tier]["cost_usd_hour"] / 60
            else:
                cost = sum(float(row.get("cost_usd") or 0) for row in under)
            items.append(
                {
                    **self.margin_item(item, percent),
                    "charges": len(under),
                    "cost_usd": money(cost),
                    "credits": credits,
                    "from_allowance": from_allowance,
                    "from_extra": round(credits - from_allowance, 3),
                    "revenue_usd": money(credits * credit_usd),
                }
            )
        tiers = []
        for tier in self.catalog.data["tiers"]:
            hour_credits = self.catalog.hour_credits(tier["id"], percents[COMPUTE])
            tiers.append(
                {
                    "id": tier["id"],
                    "name": tier["name"],
                    "cost_usd_hour": tier["cost_usd_hour"],
                    "hour_credits": hour_credits,
                    "usd_hour": money(hour_credits * credit_usd),
                }
            )
        held = self.subscribers()
        granted = dict.fromkeys(GRANTS, 0.0)
        for row in rows:
            if row["reason"] in granted:
                granted[row["reason"]] = round(granted[row["reason"]] + float(row["delta"]), 3)
        return {
            "days": period.days,
            "credit_usd": credit_usd,
            "items": items,
            "tiers": tiers,
            "plans": self.plans(held),
            "packs": [{"id": pack["id"], "usd": pack["usd"], "credits": pack["credits"]} for pack in self.catalog.data["credit_packs"]],
            "granted": granted,
        }

    def plans(self, held: Counter[str]) -> list[dict[str, Any]]:
        """The plans on sale at their current version's monthly price and credits a week, each with its subscribers (`offers.read_book`).

        A plan whose first version takes effect later is listed at that
        version. `month_credits` is the week's credits as a month's
        (`offers.month_credits`), to three decimals, the figure the monthly
        price is weighed against.
        """
        book, now = offers.read_book(self.store, self.catalog), utc_now()
        listed = []
        for plan in book.on_sale():
            version = book.current(plan["id"], now) or next(iter(book.versions.get(plan["id"], [])), None)
            if version is not None:
                listed.append({
                    "id": plan["id"], "name": plan["name"], "usd": version.monthly_cents / 100, "week_credits": version.week_credits,
                    "month_credits": round(offers.month_credits(version.week_credits), 3), "subscribers": held[plan["id"]],
                })
        return listed

    def agent_models(self, models: Models) -> dict[str, Any]:
        """The Claude models on offer and what each of the two roles runs on.

        `models` lists each with its price in dollars per million tokens, and
        `new` marks one discovered since the catalog was written. For each of
        `ROLES`, `model` is what a turn runs on now (`inherit` where the
        `balanced` tier is the main model's), `chosen` the operator's choice
        where it is on offer, else empty, and `automatic` what the role runs on
        with no choice.
        """
        offered = [model for model in models.available() if model.provider == ANTHROPIC]
        ids = {model.id for model in offered}
        choices = models.choices()

        def role(name: str) -> dict[str, str]:
            if name in ("default", "free"):
                pick = models.default if name == "default" else models.free
                now, automatic = pick(), pick(chosen=False)
                running, unchosen = now.id if now else "", automatic.id if automatic else ""
            else:
                running, unchosen = models.tier_id(name), models.tier_id(name, chosen=False)
            chosen = choices.get(name, "")
            return {"model": running, "chosen": chosen if chosen in ids else "", "automatic": unchosen}

        return {
            "models": [
                {"id": model.id, "label": model.label, "input": model.price.input, "output": model.price.output, "new": model.discovered}
                for model in offered
            ],
            **{name: role(name) for name in ROLES},
        }

    def set_agent_model(self, models: Models, role: str, model: str) -> None:
        """Choose the model of a role (`ROLES`), or with an empty `model` leave it to the deployment's configuration.

        Raises:
            Refused: 404 for no such role, 400 for a model that is not a Claude model on offer, 503 where the
                database has no `agent_models` table yet.
        """
        if role not in ROLES:
            raise Refused(404, f"No model is chosen for “{role[:40]}”.")
        found = models.get(model) if model else None
        if model and (found is None or found.provider != ANTHROPIC):
            raise Refused(400, "Choose a Claude model that is on offer.")
        try:
            if model:
                row = {"role": role, "model": model, "updated_at": datetime.now(timezone.utc).isoformat()}
                self.store.upsert("agent_models", row, on_conflict="role")
            else:
                self.store.delete("agent_models", role=f"eq.{role}")
        except httpx.HTTPStatusError as error:
            if Sessions.unmigrated(error):
                raise Refused(503, "Apply the agent models migration to the database first.") from error
            raise

    def set_margin(self, item: str, percent: float) -> dict[str, Any]:
        """Set the percent a margin item is charged at; the item as the pricing report names it.

        It is bounded here, before anything is written: an item the catalog
        names, and a percent from 0 to 100, kept to the hundredth the table
        holds. Every container of the control plane charges at it within
        `service_payments.MARGIN_SECONDS`.

        Raises:
            Refused: 404 for an item the catalog does not have, 400 for a percent outside 0 to 100.
        """
        if item not in self.catalog.margins:
            raise Refused(404, "No such item.")
        if not 0 <= percent <= 100:
            raise Refused(400, "A margin is a percent from 0 to 100.")
        kept = round(percent, 2)
        self.store.upsert("margins", {"item": item, "percent": kept, "updated_at": utc_now().isoformat()}, on_conflict="item")
        return self.margin_item(item, kept)

    def grant_credits(self, user_id: str, credits: float, reference: str) -> dict[str, Any]:
        """Add extra credits to an account by hand, once per reference: its balance after, the grant as recorded, and its grants.

        The credits go through `moody_add_credits` with the reason `grant` and
        the reference `grant:<account>:<reference>`, which the ledger holds
        once, so the same request sent again (a second click, a retry) adds
        nothing and answers the grant as it was first recorded. The page makes
        the reference once per attempt. Everything is checked before anything
        is written.

        Raises:
            Refused: 400 for credits that are not a whole number from 1 to `GRANT_MOST` or a reference that
                is not `GRANT_REFERENCE`, 404 for an id that is no account's.
        """
        if not (credits.is_integer() and 1 <= credits <= GRANT_MOST):
            raise Refused(400, f"Credits are a whole number from 1 to {GRANT_MOST:,}.")
        if not GRANT_REFERENCE.fullmatch(reference):
            raise Refused(400, "A reference is 8 to 64 letters, digits, and hyphens.")
        self.account(user_id)
        key = f"{GRANT}:{user_id}:{reference}"
        balance = self.store.rpc("moody_add_credits", p_user=user_id, p_delta=int(credits), p_reason=GRANT, p_reference=key)
        recorded = self.store.rows("credit_ledger", reference=f"eq.{key}", select="delta,created_at")
        return {"balance": float(balance), "grant": grant_row(recorded[0]), **self.grants(user_id)}

    def grants(self, user_id: str) -> dict[str, Any]:
        """The credits added to an account by hand, newest first, each with how many and when: the ledger's `grant` rows.

        Raises:
            Refused: 404 for an id that is no account's.
        """
        self.account(user_id)
        rows = self.store.every(
            "credit_ledger", user_id=f"eq.{user_id}", reason=f"eq.{GRANT}", select="delta,created_at", order="created_at.desc"
        )
        return {"grants": [grant_row(row) for row in rows]}

    def account(self, user_id: str) -> None:
        """Check that an id is an account's, a profile's, before it is put in a filter or written for.

        Raises:
            Refused: 404 for an id that is not shaped like one or that no profile has.
        """
        if not is_id(user_id) or not self.store.rows("profiles", id=f"eq.{user_id}", select="id"):
            raise Refused(404, "No such account.")
