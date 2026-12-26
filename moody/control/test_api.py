# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The API, the MCP endpoint, and the agent over the service, with every outside party stood in for.

`FakeStore` answers the calls the service makes to Supabase, its Data API and
its Storage, with the least that keeps them true to the database's functions,
whose own behavior is what the migrations' checks hold; `FakeLauncher` records
what would have reached Modal, `FakeGitHub` what would have reached GitHub and its registry,
`FakeFal` what would have reached fal (and `scripted_fal.py` fal's whole catalog, behind a real
`Fal`), `ScriptedStripe` (`scripted_stripe.py`) Stripe's objects and pages, behind a real
`billing.Stripe`, `Tab` what the studio's page does in a
browser tab that hosts an engine, through the routes the page has, and
`ScriptedLoop` (`scripted_loop.py`)
stands in for the Claude Agent SDK and its child process, answering the agent
the way a scripted conversation says and recording every request the model
would have been sent. The same turns run through the real SDK and its real
program, against a scripted API, in `test_loop.py`.
What is tested here is this side: who a credential names, what each route and
tool returns and refuses, that one user's sessions, projects, libraries, and
engines are invisible to another, that a turn's events tell what happened in
order, that a project's conversation is one session kept in the database, what
the person approves and what ends a turn, which skills and subagents a project
is offered, that the operator's admin routes exist only behind their password,
slow a client that guesses, are never stored, and tell who used what and what it
cost without showing a secret, that GitHub's callbacks take nothing they did not sign, that the GitHub
App's token is refreshed before it expires and its repositories are its
installations', that the agent writes to no branch of a repository but its
own, that it reads an Unreal project's assets from the repository alone, that
Unreal Engine starts for anyone and brings the editor only to an Epic
connection the registry lets pull it, with that user's own token, that an
engine of a linked project clones it with a token no row keeps, that its two
pictures are linked for the listing page alone, that the agent brings up a
project cloned into the engine, opens it (an older one on its own branch), and
switches the person's screen to it, and that an engine in the person's browser
is driven by the same tools through the page: each request claimed once and
answered once, refused with what the person does where no page takes it, and
carried to a machine as the project the page saved, and that a file an engine
made, on a machine or in a tab, is kept in the library for `engine_import` to
bring into any other app, and that a file a person attaches to a message is an
entry of its own, named only by a message of its own project, listed in the
turn's message with the first pictures shown, as it is in a message queued
while the agent works and in the turn such a message starts, and read by
`library_read` within its bounds, and that the agent finds any of fal's endpoints, reads its
inputs, and runs it with references and `save_to` as a preset, or with `fal_run`, refused before
anything is spent where fal does not run it or its schema refuses the input, and asked about with
fal's price, and that a plan is bought, renewed, upgraded, and canceled through Stripe with its credits
granted once per paid invoice however often Stripe reports it, a top-up only beside a plan, and a
checkout settled only for its own account. Run with `pytest moody/control`.
"""

from __future__ import annotations

import ast
import base64
import copy
from contextlib import nullcontext
from dataclasses import fields, replace
import io
import itertools
import json
import logging
import math
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import sys
import threading
import time
import unicodedata
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import Any, Callable
from urllib.parse import parse_qs, unquote, urlsplit

import anyio
import httpx
import pytest
from claude_agent_sdk import get_session_messages_from_store, project_key_for_directory
from claude_agent_sdk.testing import run_session_store_conformance
from fastapi.testclient import TestClient

from agent import SPECS, TOOL_NAMES, TOOLS, Agent, Result, check_activities, project_folder, recap, replace_tags, reported_unreal, system_prompt, without_encoded_files
from agent import media_kind as preview_kind
from agent import MADE_ITEMS, OUR_FAULT, credits_said
from github_client import agent_branch
from api import body_up_to, create_app
from controls import DIALS_BY_KEY
from definitions import (
    agents_directory,
    agents_for,
    AgentSpec,
    deployed_skills,
    kind_reference,
    matching,
    opening_card,
    operators,
    read_agents,
    read_skills,
    Skill,
    skills_directory,
    skills_for,
)
from looking import NoPicture, picture_of
from loop import PREFIX, SDK_VARIABLES, Settings, Workspace, child_environment, loop_name
from scripted_loop import Reply, ScriptedLoop
from history import COMPACTION, SUMMARIZED, History
from transcript import PAGE_BYTES, Transcript
from turn import BUILT_INS, Blocks, fetchable, inside
import generation
from generation import (
    AUDIO_MODELS, IMAGE_MODELS, SPEECH_VOICES, VIDEO_MODELS, VIDEO_PRESETS, CatalogUnreachable, Fal, GenerationStopped, Price,
    audio_arguments, audio_units,
    image_arguments, video_kilotokens,
)
from scripted_api import ScriptedKeys
from test_chatgpt_plan import JWKS, signed
import scripted_fal
from scripted_fal import (
    EDIT, FILES, HAPPY_WAN, IMAGE_TO_3D, MESH, MUSIC, QUICK, REALTIME, RETIRED, STORYBOARD, STORYBOARD_EDIT, SUNBURST, TEXT_TO_3D,
    TEXT_TO_IMAGE, TRAINER, VIDEO, ScriptedFal,
)
from scripted_stripe import KEY as STRIPE_KEY, WEBHOOK_SECRET, ScriptedStripe, refusal as stripe_refusal
from scripted_treg import CLONE, PICTURE, PROFILE, READER, SPEAK, SPEECH_BYTES, STATUS, TRANSCRIBE, VOICE, ScriptedTreg
import treg as treg_module
from treg import Treg
import agent as agent_module
import memory as memory_module
import chatgpt_plan
import guide_openai
import genui
import media_models
from github_client import EPIC_FLOW, GitHub, GitHubError, Grant, read_state, seal, sign_state, unseal
from launcher import ModalLauncher, origin
from models import CLAUDE_SDK, LOOPS, MOODY, Models
from test_models import NEWER, with_a_newer_claude
from service import MARGIN_SECONDS, MEDIA_LIMIT_BYTES, OPEN, OUT_OF_CREDITS_CALL, OWN_KEY, UNREAL_LICENSE, UNREAL_LICENSE_URL, UNREAL_LICENSE_VERSION, Catalog, Clone, Config, OwnCopy, Refused, Sessions, Store, Taken, User, hash_key, moody_capabilities, spending_item
from memory import MEMORIES_MOST, SKILLS_MOST
import admin
import billing
import offers
import scripted_stripe
import browser
import reading
import service as service_module
import styles
import unreal

# How long the page waits before it answers with a recommendation, as shipped
DECIDE_SECONDS = DIALS_BY_KEY["decide_seconds"].value
CATALOG = Catalog(Path(__file__).resolve().parent.parent / "catalog.json")
# The settings of the agent everyone has until they choose: the deployment's loop and default model, and Moody's video and image models
AGENT_DEFAULTS = {"agent_loop": "claude_sdk", "agent_model": "", "away_work": True, "away_budget": "1", "video_model": "", "image_model": ""}


class Counter:
    """The whole numbers from one, each given once.

    `itertools.count` does the same and cannot be pickled from Python 3.14
    on, and the store that holds these is handed to another process as a
    pickle (`test_loop.py`, `trial.py`).
    """

    def __init__(self) -> None:
        self.last = 0

    def __next__(self) -> int:
        self.last += 1
        return self.last


class RowLock:
    """The lock a database row takes for one transaction, held by one caller at a time.

    It pickles as a fresh lock, since the store that holds it is handed to another process as a
    pickle (`Counter`), and a lock in hand is not.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()

    def __enter__(self) -> None:
        self.lock.acquire()

    def __exit__(self, *_: object) -> None:
        self.lock.release()

    def __getstate__(self) -> dict[str, Any]:
        return {}

    def __setstate__(self, _: dict[str, Any]) -> None:
        self.lock = threading.Lock()


ALICE = User(id="00000000-0000-0000-0000-00000000000a", email="alice@example.test")
BOB = User(id="00000000-0000-0000-0000-00000000000b", email="bob@example.test")
TOKENS = {"alice-token": ALICE, "bob-token": BOB}
SECRET = "test-secret-key"
SITE = "https://site.example.test"
# The play site's address, where shared Unreal games' builds are served
PLAY = "https://play.example.test"
# The GitHub App's client and the Epic OAuth App's, with their secrets, and the GitHub App's name in its pages' address
APP_CLIENT, EPIC_CLIENT = "gh-app-client", "epic-client"
SECRETS = {APP_CLIENT: "gh-app-secret", EPIC_CLIENT: "epic-secret", "": ""}
SLUG = "moody-studio"
SERIAL_TABLES = ("agent_controls", "project_events", "agent_transcripts", "credit_ledger", "plan_versions", "perk_usage", "plan_grants")
# The pricing migration's tables (`20261224000000_offers.sql`), and the columns it adds to profiles
OFFER_TABLES = (
    "plans", "plan_versions", "promotions", "promotion_coupons", "promotion_redemptions", "perks", "perk_claims", "perk_usage",
    "plan_grants", "offer_settings", "perk_holds", "payment_reversals",
)
OFFER_PROFILE_COLUMNS = {"plan_version": None, "plan_interval": None, "plan_price": None, "plan_change": None}
# The columns the weekly allowance's migration adds to profiles (`20261229000000_weekly_allowance.sql`), which sits on the
# pricing migration's, so a database without that one has neither
WEEK_PROFILE_COLUMNS = {"plan_started_at": None, "week_credits": 0}
# The columns the fixed-price migration adds (`20261225000000_fixed_price_promotions.sql`), by table
FIXED_PRICE_COLUMNS = {"promotions": ("prices",), "promotion_coupons": ("plan_id", "amount_off")}
# What each offer table keys its rows by, where that is not an `id`
OFFER_KEYS = {"promotion_coupons": "stripe_coupon", "promotion_redemptions": "checkout", "perk_holds": "reference", "payment_reversals": "invoice"}
# The most JSON one read of a table answers: past it, the statement overruns the Data API's statement timeout
STATEMENT_BYTES = 8 * 1024 * 1024
# The kinds of event the database keeps one of per request of a project (its unique indexes)
ONE_PER_REQUEST = ("browser_claim", "browser_result")
# The tables keyed by their user, one row each
CONNECTIONS = ("github_connections", "epic_connections", "chatgpt_connections", "signup_sources")
# The memory migration's functions, each with the table whose absence means the migration has not run
MEMORY_FUNCTIONS = {
    "moody_save_memory": "account_memories", "moody_save_skill": "account_skills", "moody_transcript_compacted": "account_memories",
    **{name: "memory_sources" for name in (
        "moody_claim_learning", "moody_unlearned", "moody_learn", "moody_skip_learning", "moody_forget_memories",
        "moody_search_sessions",
    )},
}
DEFAULTS: dict[str, dict[str, Any]] = {
    "projects": {
        "format": "", "pinned": False, "library_sections": [], "plan": [], "github_repo": None, "github_repos": [], "github_branch": None,
        "turn_id": None, "turn_seen_at": None, "stop_requested": False, "agent_session": None, "permissions": {}, "game_share": None,
        "attention": None, "web_build": None, "unreal_handover": None, "memory": True,
        "outside_content": False, "memory_block": None, "memory_block_at": None, "learned_event": 0, "digest": "",
    },
    "account_memories": {"project_id": None, "topic": ""},
    "account_skills": {"enabled": True},
    "signup_sources": {
        "referrer": None, "utm_source": None, "utm_medium": None, "utm_campaign": None, "ref": None, "landing": None, "arrived_at": None,
        "answer": None, "detail": None, "skipped": False, "answered_at": None,
    },
    "assets": {"tag": None, "description": "", "metadata": {}, "media": []},
    "project_events": {"data": {}, "turn_id": None},
    "scheduled_tasks": {
        "status": "active", "paused_reason": None, "repeats": None, "run_at": None, "next_run_at": None, "asked_at": None,
        "may_post": [], "may_make_video": False, "failures": 0,
    },
    "scheduled_runs": {
        "status": "running", "turn_id": None, "finished_at": None, "said": None, "reason": None, "needs": None, "links": [],
        "credits": None, "posted": [], "stopped": False,
    },
    "away_runs": {"status": "claimed", "held": 0, "cost_usd": 0, "credits": 0, "plan": None, "event_id": None, "finished_at": None},
    "agent_transcripts": {"subpath": "", "uuid": None},
    "social_accounts": {
        "channel_id": "", "guild_id": "", "guild_name": "", "last_posted_at": None, "handle": "", "needs_reconnect": False,
    },
    "ad_profiles": {},
    "ad_accounts": {"name": "", "currency": "", "via": "pipeboard", "needs_reconnect": False, "state": "active"},
    "ads_plans": {},
    "ads_decisions": {},
    "ads_snapshots": {},
    "account_secrets": {},
    "github_connections": {
        "avatar_url": "", "scope": "", "github_id": None, "name": "", "refresh_token_encrypted": None,
        "token_expires_at": None, "refresh_expires_at": None,
    },
    "epic_connections": {"scope": ""},
    "chatgpt_connections": {
        "client_id": None, "subject": None, "email": None, "credentials_encrypted": None, "access_expires_at": None, "scope": None,
        "version": 0, "refreshing_until": None, "attempt_encrypted": None, "models": [], "models_at": None,
    },
    "credit_ledger": {"session_id": None, "reference": None, "cost_usd": None, "project_id": None, "allowance": 0},
    "margins": {},
    "agent_models": {},
    "free_clips": {},
    "blocked_mail_domains": {},
    "agent_controls": {"note": ""},
    "fal_prices": {},
    "fal_jobs": {"state": "ready", "owner": None, "lease_until": None, "handle": None, "failure": None, "aliases": []},
    "guest_replies": {},
    "license_acceptances": {},
    "catalog_packs": {"theme": "", "source_url": "", "author": "", "fetched": None},
    "catalog_assets": {"tags": [], "triangles": None, "size": None},
    "generation_inputs": {"turn_id": None},
    "media_outcomes": {"feedback": None, "feedback_event_id": None},
    "plans": {"blurb": "", "featured": False, "sort": 0, "on_sale": True},
    "plan_versions": {"annual_cents": None, "stripe_price_month": None, "stripe_price_year": None},
    "promotions": {"months": None, "plan_ids": None, "new_subscribers_only": False, "max_redemptions": None, "ended_at": None,
                   "accepted_below_cost": False, "prices": None},
    "promotion_coupons": {"plan_id": None, "amount_off": None},
    "promotion_redemptions": {"subscription": None, "discount_cents": 0},
    "perks": {"new_subscribers_only": False, "ended_at": None},
    "perk_holds": {},
    "payment_reversals": {},
    "perk_claims": {},
    "perk_usage": {"cost_usd": 0, "credits": 0, "project_id": None},
    "plan_grants": {"granted_at": None, "voided_at": None},
    "offer_settings": {"showcase": [], "default_interval": "month"},
    "mail_sends": {"status": "claimed", "provider_id": None, "error": None, "sent_at": None},
}
# The columns of a version the migration's trigger keeps from changing once set (`moody_plan_version_frozen`)
FROZEN = ("plan_id", "version", "monthly_cents", "credits", "week_credits", "effective_at", "month_lookup_key", "year_lookup_key")
FROZEN_ONCE_SET = ("annual_cents", "stripe_price_month", "stripe_price_year")


def text(value: Any) -> str:
    """A column's value as a filter of the Data API spells it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return "null" if value is None else str(value)


def moment() -> datetime:
    return datetime.now(timezone.utc)


def passes(row: dict[str, Any], column: str, condition: str) -> bool:
    """Whether a row meets one filter of the Data API's, `column=operator.value`."""
    operator, _, value = condition.partition(".")
    path, arrow, key = column.partition("->>")
    if arrow:
        # A field of a JSON column as text, which is how the Data API spells `data->>request` and `data->ui->>ui_id`
        found: Any = row
        for step in (*path.split("->"), key):
            found = found.get(step) if isinstance(found, dict) else None
        if operator == "is":
            assert value == "null", f"no such filter: {column}={condition}"
            return found is None
        if operator == "not" and value == "is.null":
            return found is not None
        if operator == "in":
            return text(found) in [one.strip('"') for one in value.strip("()").split(",")]
        assert operator == "eq", f"no such filter: {column}={condition}"
        return text(found) == value
    if operator == "eq":
        return text(row.get(column)) == value
    if operator == "neq":
        # SQL compares a null with nothing, so a row without a value is never `neq` anything
        return row.get(column) is not None and text(row.get(column)) != value
    if operator == "in":
        # A value in double quotes is one the Data API would read a reserved character of (a dot, a comma)
        listed = [one.strip('"') for one in value.strip("()").split(",")]
        return text(row.get(column)) in listed
    if operator == "is":
        return row.get(column) is {"null": None, "true": True, "false": False}[value]
    if operator in ("gt", "lt", "gte", "lte"):
        # A count, or a time: what a catalog's publish removes its stale pieces by, the admin reports filter by, and
        # the annual plans' months come due by. SQL compares a null with nothing.
        if row.get(column) is None:
            return False
        if column == "id" and isinstance(row[column], str):
            found, given = row[column], value
        elif isinstance(row[column], str):
            found, given = datetime.fromisoformat(row[column]), datetime.fromisoformat(value)
        else:
            found, given = row[column], float(value)
        return {"gt": found > given, "lt": found < given, "gte": found >= given, "lte": found <= given}[operator]
    raise AssertionError(f"no such filter: {condition}")


def missing_table(table: str) -> httpx.HTTPStatusError:
    """The Data API's answer for a table that does not exist: a deployment before the pricing migration."""
    return httpx.HTTPStatusError(
        f"Could not find the table 'public.{table}' in the schema cache", request=httpx.Request("GET", f"/rest/v1/{table}"),
        response=httpx.Response(404, json={"code": "PGRST205", "message": f"Could not find the table 'public.{table}' in the schema cache"}),
    )


def missing_column(table: str, column: str) -> httpx.HTTPStatusError:
    """The Data API's answer for a write naming a column the table does not have."""
    return httpx.HTTPStatusError(
        f"Could not find the '{column}' column of '{table}'", request=httpx.Request("PATCH", f"/rest/v1/{table}"),
        response=httpx.Response(400, json={"code": "PGRST204", "message": f"Could not find the '{column}' column of '{table}'"}),
    )


# The scheduled tasks' functions (`20270109120000_scheduled_tasks.sql`), missing with their tables
SCHEDULE_FUNCTIONS = (
    "moody_claim_scheduled", "moody_skip_scheduled", "moody_close_scheduled", "moody_scheduled_post", "moody_scheduled_link",
)


class FakeStore:
    """Supabase, as far as the service reaches into it: the database's functions, its tables, and Storage."""

    def __init__(self) -> None:
        self.profiles: dict[str, dict[str, Any]] = {}
        self.sessions: dict[str, dict[str, Any]] = {}
        self.keys: dict[str, dict[str, Any]] = {}
        # Who is invited, by address in lowercase, each with the credits its account starts on or None
        self.invites: dict[str, int | None] = {}
        self.ledger: list[tuple[str, float, str | None]] = []
        # The connector relay's counts, by (account, connector) for today and (session, connector), and what accounts made
        self.connector_daily: dict[tuple[str, str], dict[str, int]] = {}
        self.connector_usage: dict[tuple[str, str], dict[str, int]] = {}
        self.connector_resources: dict[tuple[str, str], dict[str, Any]] = {}
        self.tables: dict[str, dict[Any, dict[str, Any]]] = {
            "sessions": self.sessions, "api_keys": self.keys, "profiles": self.profiles, "connector_resources": self.connector_resources,
            **{
                table: {}
                for table in (
                    "projects", "assets", "project_events", "agent_transcripts", "github_connections", "epic_connections", "chatgpt_connections",
                    "credit_ledger", "margins", "agent_models", "agent_controls", "fal_prices", "fal_jobs", "social_accounts", "ad_profiles", "ad_accounts",
                    "ads_plans", "ads_decisions", "ads_snapshots", "account_secrets", "guest_replies",
                    "license_acceptances", "catalog_packs", "catalog_assets", "generation_inputs", "media_outcomes",
                    "account_memories", "account_skills", "memory_sources", "signup_sources", "mail_sends", "away_runs", "free_clips",
                    "blocked_mail_domains", "scheduled_tasks", "scheduled_runs", *OFFER_TABLES,
                )
            },
        }
        # The one settings row the migration inserts
        self.tables["offer_settings"][True] = {"id": True, **copy.deepcopy(DEFAULTS["offer_settings"]), "updated_at": "2026-12-07T00:00:00+00:00"}
        # Whether the pricing migration has not run: its tables are missing, and profiles have none of its columns
        self.unmigrated = False
        # The columns a later migration adds that this database does not have yet, by table (`FIXED_PRICE_COLUMNS`)
        self.lacking: dict[str, tuple[str, ...]] = {}
        # The tables a later migration makes that this database does not have yet, with their functions (`without_memory`)
        self.absent: set[str] = set()
        # The guest replies' admissions and the sign-up grants, which outlive what they count (`guest.py`)
        self.guest_admissions: dict[str, dict[str, Any]] = {}
        self.signup_grants: dict[str, dict[str, Any]] = {}
        # Whether a new account is exempt from the plan cloud engines and video need: tests of something else start
        # engines without buying a plan first, and the tests of the plan gate turn this off
        self.plan_free = True
        # Whether a new account has agreed to the current version of Epic's license as it is made: tests of something
        # else publish and share an Unreal game without agreeing first, and the tests of the license gate turn this off
        self.unreal_agreed = True
        self.files: dict[str, tuple[bytes, str]] = {}
        # The other buckets' files, by bucket and path: the ready-made catalog's (`catalog.py`)
        self.buckets: dict[str, dict[str, tuple[bytes, str]]] = {}
        # Every copy Storage made inside itself, as (bucket, path, to bucket, to path)
        self.copies: list[tuple[str, str, str, str]] = []
        # The largest file Storage takes, as a plan's cap refuses a larger one; none for no cap
        self.file_cap: int | None = None
        self.serial = Counter()
        self.clock = Counter()
        self.asking = RowLock()
        self.fal_claiming = RowLock()
        # How many times the perks' room was read (`moody_perk_room`), one call per generation's check
        self.perk_reads = 0
        # Called with each event of a project's log once it is stored: a browser tab open on the project (`Tab`)
        self.watching: list[Callable[[dict[str, Any]], None]] = []

    def stamp(self) -> str:
        """Now, a microsecond later each time, so rows sort in the order they were written."""
        return (moment() + timedelta(microseconds=next(self.clock))).isoformat()

    def user_of_token(self, token: str) -> User | None:
        return TOKENS.get(token)

    def rpc(self, function: str, **a: Any) -> Any:
        if (self.unmigrated and function in (
            "moody_perk_room", "moody_perk_hold", "moody_perk_release", "moody_perk_charge",
        )) or (function in MEMORY_FUNCTIONS and MEMORY_FUNCTIONS[function] in self.absent) or (
            function in ("moody_claim_away", "moody_finish_away") and "away_runs" in self.absent
        ) or (function in SCHEDULE_FUNCTIONS and "scheduled_tasks" in self.absent):
            raise httpx.HTTPStatusError(
                f"Could not find the function public.{function}", request=httpx.Request("POST", f"/rest/v1/rpc/{function}"),
                response=httpx.Response(404, json={"code": "PGRST202"}),
            )
        return getattr(self, function)(**a)

    def reachable(self, table: str, changes: dict[str, Any] | None = None) -> None:
        """Refuse, as the Data API does before the pricing migration, a pricing table or a profile column it adds.

        A write naming a column of `lacking` is refused the same way, as one the database does not have yet.
        """
        for column in changes or {}:
            if column in self.lacking.get(table, ()):
                raise missing_column(table, column)
        if table in self.absent:
            raise missing_table(table)
        if not self.unmigrated:
            return
        if table in OFFER_TABLES:
            raise missing_table(table)
        if table == "profiles":
            for column in changes or {}:
                if column in OFFER_PROFILE_COLUMNS or column in WEEK_PROFILE_COLUMNS:
                    raise missing_column(table, column)

    # The database's functions

    def moody_invited(self, p_user: str, p_email: str) -> bool:
        return (p_email or self.profiles.get(p_user, {}).get("email", "")).lower() in self.invites

    def moody_ensure_profile(self, p_user: str, p_email: str, p_signup_credits: int) -> dict[str, Any]:
        granted = self.invites.get(p_email.lower())
        if p_user not in self.profiles and self.unreal_agreed:
            self.insert("license_acceptances", {"user_id": p_user, "license": UNREAL_LICENSE, "version": UNREAL_LICENSE_VERSION})
        return self.profiles.setdefault(
            p_user,
            {"id": p_user, "email": p_email, "credits": p_signup_credits if granted is None else granted, "max_sessions": None,
             "turn_budget_usd": None, "turn_limit": None, "name": "", "settings": {}, "plan": None, "plan_status": None,
             "plan_renews_at": None, "plan_ends": False, "stripe_customer": None, "stripe_subscription": None,
             "signup_decided": False, "plan_free": self.plan_free, "chatgpt_plan": False, "created_at": self.stamp(),
             **({} if "account_memories" in self.absent else {"memory_on": True, "preferences": ""}),
             **({} if "memory_sources" in self.absent else {"learned_at": None, "learning_at": None, "forgot_at": None, "ideas": []}),
             **({} if self.unmigrated else {**OFFER_PROFILE_COLUMNS, **WEEK_PROFILE_COLUMNS}),
             **({} if "away_runs" in self.absent else
                {"last_seen_at": None, "timezone": None, "away_next_at": None, "away_rests": False})},
        )

    def moody_chatgpt_claim(self, p_user: str, p_version: int, p_seconds: int) -> bool:
        """The lease of a refresh of an account's token set of one version, claimed by one caller at a time."""
        with self.asking:
            row = self.tables["chatgpt_connections"].get(p_user)
            if row is None or row["version"] != p_version:
                return False
            held = row["refreshing_until"]
            if held is not None and datetime.fromisoformat(held) > moment():
                return False
            row["refreshing_until"] = (moment() + timedelta(seconds=p_seconds)).isoformat()
            return True

    def moody_signup_grant(self, p_user: str, p_inbox: str | None, p_network: str | None, p_credits: float,
                           p_network_day_cap: int) -> dict[str, Any]:
        profile = self.profiles[p_user]
        if profile["signup_decided"]:
            return dict(profile)
        granted = 0.0
        if p_inbox and self.invites.get(profile["email"].lower()) is None and p_inbox not in self.signup_grants:
            day = moment() - timedelta(days=1)
            recent = [g for g in self.signup_grants.values() if g["network"] == p_network and g["credits"] > 0 and g["at"] > day]
            if p_network is None or len(recent) < p_network_day_cap:
                granted = max(p_credits, 0)
            self.signup_grants[p_inbox] = {"user_id": p_user, "network": p_network, "credits": granted, "at": moment()}
        profile["signup_decided"] = True
        profile["credits"] += granted
        if granted > 0:
            self.ledger.append((p_user, granted, "signup"))
        return dict(profile)

    def moody_guest_admit(self, p_network: str, p_secret_hash: str, p_prompt: str, p_discipline: str, p_format: str,
                          p_hour_cap: int, p_day_cap: int, p_day_usd: float, p_reserve_usd: float,
                          p_video_style: str | None = None) -> dict[str, Any]:
        hour, day = moment() - timedelta(hours=1), moment() - timedelta(days=1)
        mine = [a for a in self.guest_admissions.values() if a["network"] == p_network]
        if sum(a["at"] > hour for a in mine) >= p_hour_cap:
            raise Refused(*Store.REFUSALS["guest_network_hour"])
        if sum(a["at"] > day for a in mine) >= p_day_cap:
            raise Refused(*Store.REFUSALS["guest_network_day"])
        if sum(a["cost_usd"] for a in self.guest_admissions.values() if a["at"] > day) + p_reserve_usd > p_day_usd:
            raise Refused(*Store.REFUSALS["guest_day_spend"])
        made = {
            "id": str(uuid.uuid4()), "secret_hash": p_secret_hash, "prompt": p_prompt, "discipline": p_discipline,
            "format": p_format, "video_style": p_video_style or None, "reply": "", "status": "writing", "created_at": moment().isoformat(),
            "expires_at": (moment() + timedelta(hours=1)).isoformat(),
        }
        self.tables["guest_replies"][made["id"]] = made
        self.guest_admissions[made["id"]] = {"network": p_network, "cost_usd": p_reserve_usd, "at": moment()}
        return dict(made)

    def moody_guest_spent(self, p_id: str, p_usd: float) -> None:
        self.guest_admissions[p_id]["cost_usd"] = max(p_usd, 0)

    def moody_claim_guest_reply(self, p_id: str, p_secret_hash: str, p_user: str, p_project: str) -> dict[str, Any]:
        claimed = self.tables["guest_replies"].get(p_id)
        if (
            self.tables["projects"].get(p_project, {}).get("user_id") != p_user or claimed is None
            or claimed["secret_hash"] != p_secret_hash or datetime.fromisoformat(claimed["expires_at"]) <= moment()
            or claimed["status"] == "failed"
        ):
            raise Refused(*Store.REFUSALS["guest_reply_gone"])
        if claimed["status"] == "writing":
            raise Refused(*Store.REFUSALS["guest_reply_writing"])
        del self.tables["guest_replies"][p_id]
        self.insert("project_events", {"project_id": p_project, "turn_id": None, "kind": "user_message", "data": {"text": claimed["prompt"]}})
        self.insert("project_events", {"project_id": p_project, "turn_id": None, "kind": "text", "data": {"text": claimed["reply"]}})
        return claimed

    def moody_guest_purge(self) -> int:
        gone = [k for k, r in self.tables["guest_replies"].items() if datetime.fromisoformat(r["expires_at"]) <= moment()]
        old = [k for k, a in self.guest_admissions.items() if a["at"] <= moment() - timedelta(days=2)]
        for key in gone:
            del self.tables["guest_replies"][key]
        for key in old:
            del self.guest_admissions[key]
        return len(gone) + len(old)

    def moody_request_session(
        self, p_user: str, p_app: str, p_tier: str, p_region: str, p_credits_per_minute: float, p_capacity: int,
        p_project: str | None = None, p_app_seats: int | None = None, p_account_seats: int | None = None,
        p_id: str | None = None,
    ) -> dict[str, Any]:
        # The profile's row lock, which holds every ask of an account in turn
        with self.asking:
            return self.requested(p_user, p_app, p_tier, p_region, p_credits_per_minute, p_capacity, p_project, p_app_seats, p_account_seats, p_id)

    def requested(
        self, p_user: str, p_app: str, p_tier: str, p_region: str, p_credits_per_minute: float, p_capacity: int,
        p_project: str | None, p_app_seats: int | None, p_account_seats: int | None, p_id: str | None,
    ) -> dict[str, Any]:
        profile = self.profiles[p_user]
        spendable = profile["credits"] + self.week_left(profile)
        projects = self.tables["projects"]
        workspace = p_app == "workspace"
        if p_project is not None and projects.get(p_project, {}).get("user_id") != p_user:
            raise Refused(*Store.REFUSALS["no_project"])
        if workspace:
            if p_project is None:
                raise Refused(*Store.REFUSALS["no_project"])
            found = [s for s in self.sessions.values() if s["project_id"] == p_project and s["app"] == "workspace" and s["status"] in OPEN]
            if found:
                return dict(found[0])
            if p_credits_per_minute > 0 and spendable < p_credits_per_minute:
                raise Refused(*Store.REFUSALS["insufficient_credits"])
        else:
            if spendable < max(p_credits_per_minute, 1):
                raise Refused(*Store.REFUSALS["insufficient_credits"])
            held = [s for s in self.sessions.values() if s["user_id"] == p_user and s["app"] != "workspace" and s["status"] in OPEN]
            if spendable < sum(s["credits_per_minute"] for s in held) + max(p_credits_per_minute, 1):
                raise Refused(*Store.REFUSALS["credits_committed"])
            if profile["max_sessions"] is not None and len(held) >= profile["max_sessions"]:
                raise Refused(*Store.REFUSALS["session_limit"])
        mine = [s for s in self.sessions.values() if s["user_id"] == p_user and s["app"] == p_app and s["status"] in OPEN]
        if p_account_seats is not None and len(mine) >= p_account_seats:
            raise Refused(*Store.REFUSALS["account_seats"])
        if p_app_seats is not None and sum(s["app"] == p_app and s["status"] in OPEN for s in self.sessions.values()) >= p_app_seats:
            raise Refused(*Store.REFUSALS["no_seats"])
        running = sum(s["status"] in ("starting", "running") and (s["app"] == "workspace") == workspace for s in self.sessions.values())
        session = {
            "id": p_id or str(uuid.uuid4()), "user_id": p_user, "project_id": p_project, "app": p_app, "tier": p_tier,
            "region": p_region, "status": "starting" if running < p_capacity else "queued", "sandbox_id": None,
            "credits_per_minute": p_credits_per_minute, "credits_used": 0, "created_at": "2026-11-21T00:00:00+00:00",
            "claimed_at": "2026-11-21T00:00:00+00:00", "started_at": None, "ended_at": None, "end_reason": None,
        }
        self.sessions[session["id"]] = session
        return dict(session)

    def moody_session_started(self, p_session: str, p_sandbox_id: str) -> dict[str, Any]:
        session = self.sessions[p_session]
        if session["status"] != "starting":
            return {"id": None}
        session.update(status="running", sandbox_id=p_sandbox_id, started_at="2026-11-21T00:00:10+00:00", charged_until=moment().isoformat())
        return dict(session)

    def connector_rows(self, p_user: str, p_connector: str, p_session: str | None) -> tuple[dict[str, int], dict[str, int] | None]:
        """The account's row for today on a connector and the machine's, made empty where there is none yet."""
        daily = self.connector_daily.setdefault((p_user, p_connector), {"calls": 0, "spend_micro": 0})
        used = self.connector_usage.setdefault((p_session, p_connector), {"calls": 0, "spend_micro": 0}) if p_session else None
        return daily, used

    def connector_totals(self, daily: dict[str, int], used: dict[str, int] | None, **extra: Any) -> dict[str, Any]:
        return {**extra, "calls": (used or {}).get("calls", 0), "spend_micro": (used or {}).get("spend_micro", 0),
                "day_calls": daily["calls"], "day_spend_micro": daily["spend_micro"]}

    def moody_connector_reserve(
        self, p_user: str, p_connector: str, p_session: str | None, p_calls_most: int | None, p_spend_most_micro: int | None,
        p_day_calls_most: int | None, p_day_spend_most_micro: int | None,
    ) -> dict[str, Any]:
        daily, used = self.connector_rows(p_user, p_connector, p_session)
        allowed = (
            (p_day_calls_most is None or daily["calls"] < p_day_calls_most)
            and (p_day_spend_most_micro is None or daily["spend_micro"] < p_day_spend_most_micro)
            and (used is None or p_calls_most is None or used["calls"] < p_calls_most)
            and (used is None or p_spend_most_micro is None or used["spend_micro"] < p_spend_most_micro)
        )
        if allowed:
            daily["calls"] += 1
            if used is not None:
                used["calls"] += 1
        return self.connector_totals(daily, used, allowed=allowed)

    def moody_connector_spent(self, p_user: str, p_connector: str, p_session: str | None, p_micro: int) -> None:
        daily, used = self.connector_rows(p_user, p_connector, p_session)
        for row in (daily, used):
            if row is not None:
                row["spend_micro"] += max(p_micro, 0)

    def moody_connector_totals(self, p_user: str, p_connector: str, p_session: str | None) -> dict[str, Any]:
        empty = {"calls": 0, "spend_micro": 0}
        return self.connector_totals(self.connector_daily.get((p_user, p_connector), empty), self.connector_usage.get((p_session, p_connector)))

    def moody_connector_own(self, p_connector: str, p_resource: str, p_user: str, p_project: str | None, p_kind: str) -> str:
        made = {"connector": p_connector, "resource_id": p_resource, "user_id": p_user, "project_id": p_project, "kind": p_kind}
        return self.connector_resources.setdefault((p_connector, p_resource), made)["user_id"]

    def moody_connector_owners(self, p_connector: str, p_resources: list[str]) -> list[dict[str, str]]:
        return [
            {"resource_id": one, "user_id": self.connector_resources[(p_connector, one)]["user_id"]}
            for one in p_resources if (p_connector, one) in self.connector_resources
        ] + [
            # A thing of a deleted account, waiting to be deleted at its service, is the nil id's: no account's
            {"resource_id": one, "user_id": "00000000-0000-0000-0000-000000000000"}
            for one in p_resources if (p_connector, one) in self.tables.get("connector_orphans", {})
        ]

    def moody_end_session(self, p_session: str, p_reason: str, p_failed: bool) -> dict[str, Any]:
        session = self.sessions[p_session]
        if session["status"] not in ("ended", "failed"):
            session.update(status="failed" if p_failed else "ended", end_reason=p_reason, ended_at="2026-11-21T00:10:00+00:00")
        return dict(session)

    @staticmethod
    def week_start(profile: dict[str, Any]) -> datetime:
        """The start of the profile's week now: whole weeks counted from when its plan began, else from when it was made."""
        anchor = datetime.fromisoformat(profile.get("plan_started_at") or profile["created_at"])
        return anchor + timedelta(days=7) * ((moment() - anchor).total_seconds() // (7 * 24 * 3600))

    def week_used(self, user_id: str, since: datetime) -> float:
        return sum(
            float(row["allowance"]) for row in self.tables["credit_ledger"].values()
            if row["user_id"] == user_id and datetime.fromisoformat(row["created_at"]) >= since
        )

    def week_left(self, profile: dict[str, Any]) -> float:
        """What is left of the profile's allowance this week, from nothing to the whole of it (`moody_week_left`)."""
        limit = float(profile.get("week_credits") or 0)
        if limit <= 0:
            return 0.0
        return round(min(max(limit - self.week_used(profile["id"], self.week_start(profile)), 0.0), limit), 3)

    def moody_week(self, p_user: str) -> dict[str, Any] | None:
        profile = self.profiles.get(p_user)
        if profile is None:
            return None
        limit, left = float(profile.get("week_credits") or 0), self.week_left(profile)
        starts = self.week_start(profile).isoformat() if limit > 0 else None
        return {"starts_at": starts, "limit": limit, "used": round(limit - left, 3), "left": left, "extra": profile["credits"]}

    def split(self, profile: dict[str, Any], credits: float) -> tuple[float, float]:
        """What a charge of `credits` takes from the week's allowance and from the extra credits, the allowance first."""
        from_week = min(round(credits, 3), self.week_left(profile))
        return from_week, min(round(round(credits, 3) - from_week, 3), profile["credits"])

    def moody_charge_session(self, p_session: str, p_final: bool) -> float | None:
        session = self.sessions[p_session]
        if session.get("charged_until") is None:
            return None
        elapsed = (moment() - datetime.fromisoformat(session["charged_until"])).total_seconds() / 60
        minutes = math.ceil(elapsed) if p_final else math.floor(elapsed)
        profile = self.profiles[session["user_id"]]
        if minutes <= 0:
            return round(profile["credits"] + self.week_left(profile), 3)
        from_week, from_extra = self.split(profile, minutes * session["credits_per_minute"])
        profile["credits"] = round(profile["credits"] - from_extra, 3)
        session["credits_used"] = round(session["credits_used"] + from_week + from_extra, 3)
        session["charged_until"] = (datetime.fromisoformat(session["charged_until"]) + timedelta(minutes=minutes)).isoformat()
        if from_week + from_extra > 0:
            self.insert("credit_ledger", {"user_id": session["user_id"], "delta": -from_extra, "allowance": from_week, "reason": "compute",
                                          "session_id": p_session, "project_id": session["project_id"]})
        return round(profile["credits"] + self.week_left(profile), 3)

    def moody_charge(
        self, p_user: str, p_credits: float, p_reason: str, p_cost_usd: float | None, p_project: str | None, p_reference: str | None
    ) -> float:
        profile = self.profiles[p_user]
        ledger = self.tables["credit_ledger"].values()
        if p_credits <= 0 or (p_reference is not None and any(row["reference"] == p_reference for row in ledger)):
            return round(profile["credits"] + self.week_left(profile), 3)
        from_week, from_extra = self.split(profile, p_credits)
        self.insert(
            "credit_ledger",
            {"user_id": p_user, "delta": -from_extra, "allowance": from_week, "reason": p_reason, "cost_usd": p_cost_usd,
             "project_id": p_project, "reference": p_reference},
        )
        profile["credits"] = round(profile["credits"] - from_extra, 3)
        return round(profile["credits"] + self.week_left(profile), 3)

    def moody_refund(self, p_user: str, p_reference: str) -> float:
        profile = self.profiles.get(p_user)
        rows = [row for row in self.tables["credit_ledger"].values() if row["user_id"] == p_user and row["reference"] == p_reference]
        if profile is None or not rows:
            return 0.0
        taken_extra = max(-sum(float(row["delta"]) for row in rows), 0.0)
        taken_week = max(sum(float(row["allowance"]) for row in rows), 0.0)
        charged_at = min(datetime.fromisoformat(row["created_at"]) for row in rows)
        back_week = taken_week if float(profile.get("week_credits") or 0) > 0 and charged_at >= self.week_start(profile) else 0.0
        reference = f"refund:{p_reference}"
        if (taken_extra <= 0 and back_week <= 0) or any(row["reference"] == reference for row in self.tables["credit_ledger"].values()):
            return 0.0
        self.ledger.append((p_user, taken_extra, reference))
        self.insert("credit_ledger", {"user_id": p_user, "delta": taken_extra, "allowance": -back_week, "reason": "refund", "reference": reference})
        profile["credits"] = round(profile["credits"] + taken_extra, 3)
        return round(taken_extra + back_week, 3)

    def moody_claim_away(
        self, p_limit: int, p_away_minutes: int, p_recent_days: int, p_messages: int, p_spend_share: float, p_credit_usd: float,
        p_crew_credits: dict[str, float], p_floor_credits: float, p_usd_per_credit: float, p_day_usd: float,
        p_dead_seconds: int, p_stale_seconds: int, p_on_default: bool, p_level_default: str,
    ) -> list[dict[str, Any]]:
        """The migration's claim of the visits due, under one lock as its advisory lock holds it."""
        with self.asking:
            runs, at = self.tables["away_runs"], moment()
            old = lambda value, **ago: datetime.fromisoformat(value) < at - timedelta(**ago)
            for run in runs.values():
                if run["status"] == "claimed" and old(run["created_at"], seconds=p_dead_seconds):
                    run.update(status="failed", held=0, finished_at=at.isoformat())
            midnight = at.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            spent = sum(
                max(run["cost_usd"], run["held"] * p_usd_per_credit) if run["status"] == "claimed" else run["cost_usd"]
                for run in runs.values() if datetime.fromisoformat(run["created_at"]) >= midnight
            )
            due = sorted(
                (p for p in self.profiles.values()
                 if p.get("away_next_at") and datetime.fromisoformat(p["away_next_at"]) <= at
                 and old(p["last_seen_at"], minutes=p_away_minutes) and p["settings"].get("away_work", p_on_default)),
                key=lambda p: datetime.fromisoformat(p["away_next_at"]),
            )
            claimed: list[dict[str, Any]] = []
            for person in due:
                if len(claimed) >= p_limit:
                    break
                mine = [run for run in runs.values() if run["user_id"] == person["id"]]
                if any(run["status"] == "claimed" for run in mine):
                    continue
                level = person["settings"].get("away_budget", p_level_default)
                level = level if level in p_crew_credits else p_level_default
                spendable = person["credits"] + self.week_left(person)
                day = sum(run["credits"] for run in mine if not old(run["finished_at"] or run["created_at"], hours=24))
                held = min(float(level) / p_credit_usd - day, spendable, p_crew_credits[level])
                if "away_budget" not in person["settings"]:
                    held = min(held, spendable * p_spend_share)
                worked = self.away_project(person["id"], p_recent_days, p_messages, p_stale_seconds)
                if spent + held * p_usd_per_credit > p_day_usd:
                    continue
                person["away_next_at"] = None
                if worked is None or held < p_floor_credits:
                    continue
                claimed.append(self.insert(
                    "away_runs", {"user_id": person["id"], "project_id": worked, "level": level, "held": round(held, 3)}
                ))
                spent += held * p_usd_per_credit
            return claimed

    def away_project(self, user_id: str, recent_days: int, messages: int, stale_seconds: int) -> str | None:
        """The project a visit is for, by the claim's rules."""
        found = []
        for project in self.tables["projects"].values():
            if project["user_id"] != user_id or (
                project["turn_id"] is not None
                and datetime.fromisoformat(project["turn_seen_at"]) > moment() - timedelta(seconds=stale_seconds)
            ):
                continue
            said = [
                datetime.fromisoformat(e["created_at"]) for e in self.tables["project_events"].values()
                if e["project_id"] == project["id"] and e["kind"] == "user_message"
                and not {"messages", "scheduled"} & e["data"].keys()
            ]
            if not said or max(said) <= moment() - timedelta(days=recent_days):
                continue
            if len(said) < messages and not any(a["project_id"] == project["id"] for a in self.tables["assets"].values()):
                continue
            since = [
                run for run in self.tables["away_runs"].values()
                if run["project_id"] == project["id"] and datetime.fromisoformat(run["created_at"]) > max(said)
            ]
            if any(run["status"] in ("passed", "failed") for run in since):
                continue
            found.append((bool(since), -max(said).timestamp(), project["id"]))
        return min(found)[2] if found else None

    def moody_finish_away(
        self, p_run: str, p_status: str, p_cost_usd: float, p_data: dict[str, Any] | None, p_card: dict[str, Any] | None,
        p_plan: list[dict[str, Any]] | None, p_agent_credits: float, p_agent_usd: float, p_images_credits: float,
        p_images_usd: float, p_stale_seconds: int,
    ) -> dict[str, Any]:
        """The migration's close of a visit: the charge, the event, and the take's card together, or none of them."""
        with self.fal_claiming:
            run = self.tables["away_runs"][p_run]
            if run["status"] != "claimed":
                run["cost_usd"] = max(run["cost_usd"], p_cost_usd)
                return {"status": run["status"], "credits": run["credits"]}
            outcome, taken, written = p_status, 0.0, None
            if outcome == "delivered":
                project = self.tables["projects"].get(run["project_id"])
                since = datetime.fromisoformat(run["created_at"])
                if project is None or (
                    project["turn_id"] is not None
                    and datetime.fromisoformat(project["turn_seen_at"]) > moment() - timedelta(seconds=p_stale_seconds)
                ) or any(
                    e["project_id"] == run["project_id"] and e["kind"] == "user_message" and "scheduled" not in e["data"]
                    and datetime.fromisoformat(e["created_at"]) > since
                    for e in self.tables["project_events"].values()
                ):
                    outcome = "overtaken"
                else:
                    references = (f"away:{p_run}:agent", f"away:{p_run}:images")
                    self.moody_charge(run["user_id"], min(p_agent_credits, run["held"]), "agent", p_agent_usd,
                                      run["project_id"], references[0])
                    self.moody_charge(run["user_id"], min(p_images_credits, max(run["held"] - p_agent_credits, 0)), "images",
                                      p_images_usd, run["project_id"], references[1])
                    taken = round(sum(
                        row.get("allowance", 0) - row["delta"] for row in self.tables["credit_ledger"].values()
                        if row.get("reference") in references
                    ), 3)
                    written = self.insert("project_events", {
                        "project_id": run["project_id"], "kind": "away", "data": {**p_data, "credits": taken},
                    })["id"]
                    if project["attention"] is None:
                        project["attention"] = "done"
                    if p_card is not None:
                        self.insert("project_events", {"project_id": run["project_id"], "kind": "ui", "data": p_card})
                        project["attention"] = "input"
            run.update(status=outcome, held=0, cost_usd=p_cost_usd, credits=taken, plan=p_plan, event_id=written,
                       finished_at=moment().isoformat())
            return {"status": outcome, "credits": taken}

    @staticmethod
    def same_time(one: str | None, other: str | None) -> bool:
        """Whether two written times are one moment, as the database compares them."""
        return one is not None and other is not None and datetime.fromisoformat(one) == datetime.fromisoformat(other)

    def turn_alive_in(self, project: dict[str, Any], stale_seconds: int) -> bool:
        return bool(project["turn_id"]) and moment() - datetime.fromisoformat(project["turn_seen_at"]) < timedelta(seconds=stale_seconds)

    def moody_claim_scheduled(self, p_task: str, p_due: str, p_next: str | None, p_stale_seconds: int) -> dict[str, Any] | None:
        """The migration's claim of one slot, under the rows' locks."""
        with self.asking:
            task = self.tables["scheduled_tasks"].get(p_task)
            project = self.tables["projects"].get(task["project_id"]) if task else None
            if task is None or project is None or task["user_id"] != project["user_id"]:
                return None
            asked = self.same_time(task["asked_at"], p_due)
            if not asked and not (
                task["status"] == "active" and self.same_time(task["next_run_at"], p_due)
                and datetime.fromisoformat(p_due) <= moment()
            ):
                return None
            if self.turn_alive_in(project, p_stale_seconds):
                return None
            taken = any(
                run["task_id"] == p_task and self.same_time(run["due_at"], p_due)
                for run in self.tables["scheduled_runs"].values()
            )
            done = task["repeats"] is None and p_next is None
            task.update(asked_at=None, next_run_at=p_next, updated_at=moment().isoformat())
            if done:
                task.update(status="done", paused_reason=None)
            if taken:
                return None
            turn = str(uuid.uuid4())
            run = self.insert("scheduled_runs", {
                "task_id": p_task, "user_id": task["user_id"], "project_id": project["id"], "due_at": p_due, "turn_id": turn,
                "started_at": moment().isoformat(),
            })
            if project["turn_id"]:
                self.insert("project_events", {"project_id": project["id"], "turn_id": project["turn_id"], "kind": "error",
                                               "data": {"message": "The previous turn stopped answering."}})
                self.insert("project_events", {"project_id": project["id"], "turn_id": project["turn_id"], "kind": "turn_end",
                                               "data": {}})
            project.update(turn_id=turn, turn_seen_at=moment().isoformat(), stop_requested=False, updated_at=self.stamp())
            self.insert("project_events", {"project_id": project["id"], "turn_id": turn, "kind": "user_message", "data": {
                "text": task["instructions"], "scheduled": {
                    "task_id": p_task, "run_id": run["id"], "title": task["title"], "due_at": p_due, "timezone": task["timezone"],
                    "may_post": list(task["may_post"]), "may_make_video": task["may_make_video"],
                },
            }})
            return {"run_id": run["id"], "turn_id": turn, "project_id": project["id"]}

    def moody_skip_scheduled(
        self, p_task: str, p_due: str, p_next: str | None, p_status: str, p_reason: str, p_failures_most: int,
    ) -> dict[str, Any] | None:
        with self.asking:
            task = self.tables["scheduled_tasks"].get(p_task)
            if task is None or not (
                self.same_time(task["asked_at"], p_due)
                or (task["status"] == "active" and self.same_time(task["next_run_at"], p_due))
            ):
                return None
            taken = any(
                run["task_id"] == p_task and self.same_time(run["due_at"], p_due)
                for run in self.tables["scheduled_runs"].values()
            )
            run = None if taken else self.insert("scheduled_runs", {
                "task_id": p_task, "user_id": task["user_id"], "project_id": task["project_id"], "due_at": p_due,
                "status": p_status, "reason": p_reason[:500], "started_at": moment().isoformat(),
                "finished_at": moment().isoformat(),
            })
            paused = bool(run) and task["repeats"] is not None and task["status"] == "active" \
                and task["failures"] + 1 >= p_failures_most
            task["failures"] += 1 if run else 0
            done = task["repeats"] is None and p_next is None
            task.update(asked_at=None, next_run_at=None if paused else p_next, updated_at=moment().isoformat())
            if paused:
                task.update(status="paused", paused_reason="failing")
            elif done:
                task.update(status="done", paused_reason=None)
            if run is None:
                return None
            project = self.tables["projects"][task["project_id"]]
            project["attention"] = project["attention"] or "done"
            return {"run_id": run["id"], "paused": paused}

    def moody_close_scheduled(
        self, p_run: str, p_status: str, p_reason: str | None, p_said: str | None, p_links: list[dict[str, Any]],
        p_credits: float | None, p_failures_most: int,
    ) -> dict[str, Any]:
        with self.asking:
            run = self.tables["scheduled_runs"].get(p_run)
            if run is None or run["status"] != "running":
                return {"closed": False, "paused": False}
            task = self.tables["scheduled_tasks"][run["task_id"]]
            run.update(status=p_status, reason=p_reason, said=p_said, links=copy.deepcopy(p_links), credits=p_credits,
                       finished_at=moment().isoformat())
            paused = False
            if p_status == "failed":
                paused = task["repeats"] is not None and task["status"] == "active" and task["failures"] + 1 >= p_failures_most
                task["failures"] += 1
                if paused:
                    task.update(status="paused", paused_reason="failing", next_run_at=None, asked_at=None)
            else:
                task["failures"] = 0
            task["updated_at"] = moment().isoformat()
            return {"closed": True, "paused": paused}

    def moody_scheduled_post(self, p_run: str, p_social: str) -> bool:
        with self.asking:
            run = self.tables["scheduled_runs"].get(p_run)
            if run is None or run["status"] != "running" or p_social in run["posted"]:
                return False
            run["posted"] = [*run["posted"], p_social]
            return True

    def moody_scheduled_link(self, p_project: str, p_link: dict[str, Any]) -> None:
        turn = self.tables["projects"][p_project]["turn_id"]
        for run in self.tables["scheduled_runs"].values():
            if run["project_id"] == p_project and run["turn_id"] == turn and run["status"] == "running":
                run["links"] = [*run["links"], copy.deepcopy(p_link)]

    def moody_settle_fal_job(
        self, p_user: str, p_credits: float, p_reason: str, p_cost_usd: float, p_project: str,
        p_reference: str, p_endpoint: str | None, p_units: dict[str, Any], p_use_perk: bool,
    ) -> dict[str, Any]:
        """Deduplicate both settlement paths under the account lock."""
        with self.fal_claiming:
            if any(row["reference"] == p_reference for table in ("credit_ledger", "perk_usage") for row in self.tables[table].values()):
                self.moody_perk_release(p_reference)
                return {"charged": 0, "duplicate": True}
            if p_use_perk:
                return self.moody_perk_charge(
                    p_user, p_endpoint, p_units, p_credits, p_reason, p_cost_usd, p_project, p_reference,
                )
            before = self.profiles[p_user]["credits"] + self.week_left(self.profiles[p_user])
            left = self.moody_charge(p_user, p_credits, p_reason, p_cost_usd, p_project, p_reference)
            self.moody_perk_release(p_reference)
            return {"charged": round(before - left, 3)}

    def moody_claim_queued(self, p_capacity: int, p_workspace_capacity: int = 0) -> list[dict[str, Any]]:
        claimed = []
        for workspace, capacity in ((False, p_capacity), (True, p_workspace_capacity)):
            pool = [s for s in self.sessions.values() if (s["app"] == "workspace") == workspace]
            running = sum(s["status"] in ("starting", "running") for s in pool)
            claimed += [s for s in pool if s["status"] == "queued"][: max(capacity - running, 0)]
        for session in claimed:
            session["status"] = "starting"
        return [dict(s) for s in claimed]

    def moody_queue_position(self, p_session: str) -> int:
        return 1

    def moody_use_api_key(self, p_key_hash: str) -> str | None:
        key = self.keys.get(p_key_hash)
        return key["user_id"] if key and key["revoked_at"] is None else None

    def moody_add_credits(self, p_user: str, p_delta: float, p_reason: str, p_reference: str | None) -> float:
        # The ledger's reference is unique, so a payment reported twice is credited once
        if p_reference is None or all(reference != p_reference for _, _, reference in self.ledger):
            self.ledger.append((p_user, p_delta, p_reference))
            self.insert("credit_ledger", {"user_id": p_user, "delta": p_delta, "reason": p_reason, "reference": p_reference})
            self.profiles[p_user]["credits"] += p_delta
        return self.profiles[p_user]["credits"]

    def covering(self, p_endpoint: str) -> list[dict[str, Any]]:
        """The perks that may make a call of an endpoint free now, in the migration's order: open, or with claims still running."""
        now = moment()
        found = [
            perk for perk in self.tables["perks"].values()
            if p_endpoint in perk["endpoints"] and datetime.fromisoformat(perk["starts_at"]) <= now
            and min(datetime.fromisoformat(perk["ends_at"]), datetime.fromisoformat(perk["ended_at"] or perk["ends_at"]))
            + timedelta(days=perk["days"]) > now
        ]
        return sorted(found, key=lambda perk: (perk["starts_at"], perk["id"]))

    def perk_left(self, p_user: str, p_perk: str, p_except: str | None) -> float | None:
        """The migration's `moody_perk_left`: an account's room under a perk now, less the live holds but `p_except`'s, or None."""
        profile, perk = self.profiles.get(p_user), self.tables["perks"].get(p_perk)
        if (
            profile is None or perk is None or profile.get("plan") not in perk["plan_ids"]
            or profile.get("plan_status") not in ("active", "trialing")
        ):
            return None
        now = moment()
        claim = self.tables["perk_claims"].get((p_perk, p_user))
        used_day = used_period = 0.0
        if claim is None:
            end = min(datetime.fromisoformat(perk["ends_at"]), datetime.fromisoformat(perk["ended_at"] or perk["ends_at"]))
            starts = datetime.fromisoformat(perk["starts_at"])
            began = profile.get("plan_started_at")
            if now < starts or now >= end or (perk["new_subscribers_only"] and (
                (began is not None and datetime.fromisoformat(began) < starts) or any(
                    row["user_id"] == p_user and (row["reason"] == "plan" or float(row.get("allowance") or 0) != 0)
                    and datetime.fromisoformat(row["created_at"]) < starts
                    for row in self.tables["credit_ledger"].values()
                )
            )):
                return None
        elif now >= datetime.fromisoformat(claim["ends_at"]):
            return None
        else:
            today = now.replace(hour=0, minute=0, second=0, microsecond=0)
            used = [
                row for row in self.tables["perk_usage"].values()
                if row["perk_id"] == p_perk and row["user_id"] == p_user
                and datetime.fromisoformat(row["created_at"]) >= datetime.fromisoformat(claim["started_at"])
            ]
            used_day = sum(float(row["units"]) for row in used if datetime.fromisoformat(row["created_at"]) >= today)
            used_period = sum(float(row["units"]) for row in used)
        held = sum(
            float(row["units"]) for row in self.tables["perk_holds"].values()
            if row["perk_id"] == p_perk and row["user_id"] == p_user and row["reference"] != p_except
            and datetime.fromisoformat(row["created_at"]) > now - timedelta(hours=3)
        )
        return max(min(float(perk["day_cap"]) - used_day, float(perk["period_cap"]) - used_period) - held, 0)

    @staticmethod
    def perk_units(perk: dict[str, Any], p_units: dict[str, float], p_cost_usd: float | None) -> float:
        """The migration's `moody_perk_units`: the larger of a call's units in the perk's unit and its cost over the unit's, to the thousandth up."""
        by_cost = (p_cost_usd or 0) / float(perk["unit_usd"]) if float(perk["unit_usd"]) > 0 else 0
        return math.ceil(round(max(float(p_units.get(perk["unit"]) or 0), by_cost) * 1000, 6)) / 1000

    def moody_perk_room(self, p_user: str, p_endpoint: str) -> dict[str, Any] | None:
        """The migration's `moody_perk_room`: the first covering perk with room, else the first that applies with none."""
        self.perk_reads += 1
        first = None
        for perk in self.covering(p_endpoint):
            room = self.perk_left(p_user, perk["id"], None)
            if room is None:
                continue
            if room > 0:
                return {"perk": perk["id"], "unit": perk["unit"], "room": room}
            first = first or {"perk": perk["id"], "unit": perk["unit"], "room": 0}
        return first

    def moody_perk_hold(
        self, p_user: str, p_endpoint: str, p_units: dict[str, float], p_cost_usd: float | None, p_reference: str,
    ) -> dict[str, Any] | None:
        """The migration's `moody_perk_hold`: room held under the call's reference, on the first covering perk with any, under the profile's lock."""
        with self.asking:
            holds = self.tables["perk_holds"]
            first = None
            for perk in self.covering(p_endpoint):
                room = self.perk_left(p_user, perk["id"], p_reference)
                wanted = self.perk_units(perk, p_units, p_cost_usd)
                if room is None or wanted <= 0:
                    continue
                held = min(room, wanted)
                if held > 0:
                    holds[p_reference] = {"reference": p_reference, "perk_id": perk["id"], "user_id": p_user, "units": held, "created_at": self.stamp()}
                    return {"perk": perk["id"], "unit": perk["unit"], "wanted": wanted, "held": held}
                first = first or {"perk": perk["id"], "unit": perk["unit"], "wanted": wanted, "held": 0}
            holds.pop(p_reference, None)
            return first

    def moody_perk_release(self, p_reference: str) -> None:
        self.tables["perk_holds"].pop(p_reference, None)

    def moody_perk_charge(
        self, p_user: str, p_endpoint: str, p_units: dict[str, float], p_credits: float, p_reason: str, p_cost_usd: float,
        p_project: str | None, p_reference: str,
    ) -> dict[str, Any]:
        """The migration's `moody_perk_charge`: the room the call held, else the first covering perk's, spent free, the rest charged."""
        with self.asking:
            profile = self.profiles[p_user]
            before = round(profile["credits"] + self.week_left(profile), 3)
            holds = self.tables["perk_holds"]
            if any(row["reference"] == p_reference for row in self.tables["perk_usage"].values()) or any(
                row["reference"] == p_reference for row in self.tables["credit_ledger"].values()
            ):
                holds.pop(p_reference, None)
                return {"charged": 0, "left": before, "free_units": 0, "perk": None}
            hold = holds.get(p_reference)
            perk, room = None, 0.0
            if hold is not None and hold["user_id"] == p_user:
                perk = self.tables["perks"].get(hold["perk_id"])
                perk = perk if perk is not None and p_endpoint in perk["endpoints"] else None
                room = float(hold["units"])
            else:
                for one in self.covering(p_endpoint):
                    left = self.perk_left(p_user, one["id"], p_reference)
                    if left is not None and left > 0:
                        perk, room = one, left
                        break
            free, share, covered = 0.0, 1.0, None
            if perk is not None and room > 0:
                used = self.perk_units(perk, p_units, p_cost_usd)
                if used > 0:
                    free = min(used, room)
                    if (perk["id"], p_user) not in self.tables["perk_claims"]:
                        now = moment()
                        self.insert("perk_claims", {
                            "perk_id": perk["id"], "user_id": p_user, "started_at": now.isoformat(),
                            "ends_at": (now + timedelta(days=perk["days"])).isoformat(),
                        })
                    self.insert("perk_usage", {
                        "perk_id": perk["id"], "user_id": p_user, "endpoint": p_endpoint, "units": free,
                        "cost_usd": round(p_cost_usd * free / used, 6), "credits": round(p_credits * free / used, 3),
                        "project_id": p_project, "reference": p_reference,
                    })
                    share, covered = (used - free) / used, perk["id"]
            holds.pop(p_reference, None)
            left = self.moody_charge(p_user, round(p_credits * share, 3), p_reason, round(p_cost_usd * share, 6), p_project, p_reference)
            return {"charged": round(before - left, 3), "left": left, "free_units": free, "perk": covered}

    def moody_begin_turn(
        self, p_project: str, p_user: str, p_text: str, p_stale_seconds: int, p_ui: dict[str, Any] | None = None,
        p_attachments: list[str] | None = None,
    ) -> str:
        project = self.tables["projects"].get(p_project)
        if project is None or project["user_id"] != p_user:
            raise Refused(*Store.REFUSALS["no_project"])
        if project["turn_id"]:
            if moment() - datetime.fromisoformat(project["turn_seen_at"]) < timedelta(seconds=p_stale_seconds):
                raise Refused(*Store.REFUSALS["turn_running"])
            self.insert("project_events", {"project_id": p_project, "turn_id": project["turn_id"], "kind": "error", "data": {"message": "The previous turn stopped answering."}})
            self.insert("project_events", {"project_id": p_project, "turn_id": project["turn_id"], "kind": "turn_end"})
        turn = str(uuid.uuid4())
        project.update(turn_id=turn, turn_seen_at=moment().isoformat(), stop_requested=False, updated_at=self.stamp())
        said = {"text": p_text} if p_ui is None else {"text": p_text, "ui": p_ui}
        if p_attachments:
            said["attachments"] = list(p_attachments)
        self.insert("project_events", {"project_id": p_project, "turn_id": turn, "kind": "user_message", "data": said})
        return turn

    def moody_begin_linked_turn(self, p_project: str, p_user: str, p_text: str, p_repo: str, p_stale_seconds: int) -> str:
        turn = self.moody_begin_turn(p_project, p_user, p_text, p_stale_seconds)
        (opening,) = [row for row in self.tables["project_events"].values() if row["turn_id"] == turn and row["kind"] == "user_message"]
        opening["data"] = {**opening["data"], "linked": p_repo}
        return turn

    def moody_send_message(
        self, p_project: str, p_user: str, p_text: str, p_stale_seconds: int, p_ui: dict[str, Any] | None = None,
        p_priority: str = "next", p_attachments: list[str] | None = None, p_screen: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        project = self.tables["projects"].get(p_project)
        if project is None or project["user_id"] != p_user:
            raise Refused(*Store.REFUSALS["no_project"])
        alive = project["turn_id"] and moment() - datetime.fromisoformat(project["turn_seen_at"]) < timedelta(seconds=p_stale_seconds)
        if p_ui is None and alive:
            said = {"text": p_text, "queued": True, "priority": p_priority, **({"after_stop": True} if project["stop_requested"] else {})}
            if p_attachments:
                said["attachments"] = list(p_attachments)
            if p_screen is not None:
                said["screen"] = p_screen
            self.insert("project_events", {"project_id": p_project, "turn_id": project["turn_id"], "kind": "user_message", "data": said})
            return {"turn_id": project["turn_id"], "queued": True}
        turn = self.moody_begin_turn(p_project, p_user, p_text, p_stale_seconds, p_ui, p_attachments)
        if p_screen is not None:
            (opening,) = [row for row in self.tables["project_events"].values() if row["turn_id"] == turn and row["kind"] == "user_message"]
            opening["data"] = {**opening["data"], "screen": p_screen}
        return {"turn_id": turn, "queued": False}

    def moody_next_turn(self, p_project: str, p_turn: str) -> str | None:
        project = self.tables["projects"].get(p_project)
        if project is None or project["turn_id"] != p_turn:
            return None
        events = sorted((e for e in self.tables["project_events"].values() if e["project_id"] == p_project and e["turn_id"] == p_turn), key=lambda e: e["id"])
        read = {e["data"].get("event_id") for e in events if e["kind"] == "message_read"}
        waiting = [
            e for e in events
            if e["kind"] == "user_message" and e["data"].get("queued") and e["id"] not in read
            and (not project["stop_requested"] or e["data"].get("after_stop"))
        ]
        self.moody_end_turn(p_project, p_turn)
        if not waiting:
            return None
        turn = str(uuid.uuid4())
        project.update(turn_id=turn, turn_seen_at=moment().isoformat(), stop_requested=False, updated_at=self.stamp())
        opening = {"text": "\n\n".join(e["data"]["text"] for e in waiting), "messages": [e["id"] for e in waiting]}
        attached = list(dict.fromkeys(entry for e in waiting for entry in e["data"].get("attachments", [])))
        if attached:
            opening["attachments"] = attached
        looked = [e["data"]["screen"] for e in waiting if e["data"].get("screen") is not None]
        if looked:
            opening["screen"] = looked[-1]
        self.insert("project_events", {"project_id": p_project, "turn_id": turn, "kind": "user_message", "data": opening})
        return turn

    def moody_save_memory(self, p_user: str, p_id: str | None, p_kind: str, p_text: str, p_origin: str,
                          p_project: str | None) -> dict[str, Any]:
        """The migration's write of a memory: its cap and its ownership held under the profile's lock, which it needs."""
        with self.asking:
            if p_user not in self.profiles:
                raise Refused(*Store.REFUSALS["no_profile"])
            notes = self.tables["account_memories"]
            if p_id is None:
                same = memory_module.same_text(p_text)
                kept = next((row for row in sorted(notes.values(), key=lambda row: row["created_at"])
                             if row["user_id"] == p_user and memory_module.same_text(row["text"]) == same), None)
                if kept is not None:
                    kept["origin"] = p_origin if kept["origin"] == "learned" else kept["origin"]
                    return {"memory": copy.deepcopy(kept), "previous": None, "existing": True}
                if sum(row["user_id"] == p_user for row in notes.values()) >= MEMORIES_MOST:
                    raise Refused(*Store.REFUSALS["memory_cap"])
                if self.tables["projects"].get(p_project or "", {}).get("user_id") != p_user:
                    p_project = None
                kept = self.insert("account_memories", {"user_id": p_user, "kind": p_kind, "text": p_text, "origin": p_origin,
                                                        "project_id": p_project})
                return {"memory": kept, "previous": None, "existing": False}
            row = notes.get(p_id)
            if row is None or row["user_id"] != p_user:
                raise Refused(*Store.REFUSALS["no_memory"])
            previous = {"kind": row["kind"], "text": row["text"]}
            row.update(kind=p_kind, text=p_text, updated_at=self.stamp(), origin=p_origin if row["origin"] == "learned" else row["origin"])
            return {"memory": copy.deepcopy(row), "previous": previous, "existing": False}

    def shared_words(self, user_id: str) -> list[dict[str, Any]]:
        """The migration's view `moody_shared_words`: what was said in the account's sessions that share their memory."""
        events = sorted(self.tables["project_events"].values(), key=lambda e: e["id"])
        said = []
        for event in events:
            data, project = event["data"], self.tables["projects"].get(event["project_id"], {})
            if project.get("user_id") != user_id or not project["memory"] or event["kind"] not in ("user_message", "text", "ask"):
                continue
            if data.get("agent_id") or data.get("partial") or data.keys() & {"messages", "linked", "scheduled"}:
                continue
            if project["outside_content"]:
                offered = {
                    memory_module.same_text(option["label"] if isinstance(option, dict) else option)
                    for asked in events if asked["project_id"] == project["id"] and asked["kind"] in ("ask", "away")
                    for option in asked["data"].get("options") or []
                }
                if event["kind"] != "user_message" or "ui" in data or memory_module.same_text(data["text"]) in offered:
                    continue
            said.append({"project_id": project["id"], "event_id": event["id"], "kind": event["kind"], "said_at": event["created_at"],
                         "data": copy.deepcopy(data), "unread": event["id"] > project["learned_event"]})
        return said

    def moody_claim_learning(self, p_limit: int, p_quiet_minutes: int, p_longest_minutes: int, p_gap_minutes: int,
                             p_stale_minutes: int) -> list[dict[str, Any]]:
        """The migration's claim of the accounts a learning pass is due for, under one lock as its advisory lock holds it."""
        with self.asking:
            past = lambda value, minutes: value is None or datetime.fromisoformat(value) < moment() - timedelta(minutes=minutes)
            due: list[tuple[str, dict[str, Any]]] = []
            for person in self.profiles.values():
                said = [w["said_at"] for w in self.shared_words(person["id"]) if w["unread"] and w["kind"] == "user_message"]
                if (
                    said and person["memory_on"] and past(person["learned_at"], p_gap_minutes) and past(person["learning_at"], p_stale_minutes)
                    and (past(max(said), p_quiet_minutes) or past(min(said), p_longest_minutes))
                ):
                    due.append((min(said), person))
            claimed = []
            for _, person in sorted(due, key=lambda one: one[0])[:p_limit]:
                person["learning_at"] = self.stamp()
                claimed.append({"user_id": person["id"], "claim": person["learning_at"]})
            return claimed

    def moody_unlearned(self, p_user: str, p_limit: int) -> list[dict[str, Any]]:
        """The migration's reading of what the learner has yet to, session by session, the oldest unread message first."""
        words = [w for w in self.shared_words(p_user) if w["unread"]]
        begun: dict[str, int] = {}
        for word in words:
            if word["kind"] == "user_message":
                begun.setdefault(word["project_id"], word["event_id"])
        read = sorted((w for w in words if w["project_id"] in begun), key=lambda w: (begun[w["project_id"]], w["event_id"]))
        return [{key: value for key, value in word.items() if key != "unread"} for word in read[:p_limit]]

    def moody_learn(self, p_user: str, p_claim: str, p_notes: list[dict[str, Any]], p_digests: dict[str, str], p_ideas: list[dict[str, Any]] | None,
                    p_read: dict[str, int], p_done: bool, p_most: int) -> list[dict[str, Any]]:
        """The migration's keeping of what one step of a pass learned, held to the account's own notes and sessions."""
        with self.asking:
            person = self.profiles.get(p_user)
            if person is None or not person["memory_on"] or person["learning_at"] != p_claim:
                raise Refused(*Store.REFUSALS["not_learning"])
            notes, projects = self.tables["account_memories"], self.tables["projects"]
            shared = {p["id"] for p in projects.values() if p["user_id"] == p_user and p["memory"]}
            same = lambda words: next((n for n in sorted(notes.values(), key=lambda n: n["created_at"])
                                       if n["user_id"] == p_user and memory_module.same_text(n["text"]) == memory_module.same_text(words)), None)
            learned = lambda note_id: next((n for n in notes.values()
                                            if n["id"] == note_id and n["user_id"] == p_user and n["origin"] == "learned"), None)
            sources = lambda note_id: [s for s in self.tables["memory_sources"].values() if s["memory_id"] == note_id]
            written: list[dict[str, Any]] = []
            for note in sorted(p_notes, key=lambda note: note["op"] != "change"):
                met = [one for one in dict.fromkeys(note.get("sessions") or []) if one in shared]
                target, shown = None, None
                if not met and note.get("into") is None:
                    continue
                if note["op"] == "add":
                    kept = same(note["text"])
                    if kept is not None and kept["origin"] != "learned":
                        continue
                    if kept is None:
                        mine = [n for n in notes.values() if n["user_id"] == p_user]
                        if sum(n["origin"] == "learned" for n in mine) >= p_most or len(mine) >= MEMORIES_MOST:
                            continue
                        kept = self.insert("account_memories", {"user_id": p_user, "origin": "learned",
                                                                **{key: note[key] for key in ("kind", "topic", "text")}})
                        written.append({"id": kept["id"], "topic": kept["topic"], "text": kept["text"], "new": True, "sessions": met})
                        shown = {1}
                    target = kept["id"]
                elif note["op"] == "change":
                    row, kept = learned(note["id"]), same(note["text"])
                    if row is None or (kept is not None and kept is not row):
                        continue
                    row.update(**{key: note[key] for key in ("kind", "topic", "text")}, updated_at=self.stamp())
                    written.append({"id": row["id"], "topic": row["topic"], "text": row["text"], "new": False, "sessions": met})
                    target, shown = row["id"], {max(s["writing"] for s in sources(row["id"])) + 1}
                elif note["op"] == "seen":
                    if (row := learned(note["id"])) is not None:
                        row["updated_at"] = self.stamp()
                        target = row["id"]
                elif note["op"] == "drop" and learned(note["id"]) is not None:
                    into = note["into"] if learned(note.get("into")) is not None and note["into"] != note["id"] else None
                    if into is None and not met:
                        continue
                    last = max(s["writing"] for s in sources(into)) if into in [one["id"] for one in written] else None
                    for source in sources(note["id"]) if into else ():
                        writing = last + source["writing"] if last is not None and source["writing"] else 0
                        moved = {**source, "memory_id": into, "writing": writing}
                        self.tables["memory_sources"].setdefault((into, source["project_id"], writing), moved)
                    self.delete("account_memories", id=f"eq.{note['id']}")
                for writing in shown or {s["writing"] for s in sources(target) if s["writing"]}:
                    for project_id in met:
                        self.tables["memory_sources"][(target, project_id, writing)] = {
                            "memory_id": target, "project_id": project_id, "writing": writing, "seen_at": self.stamp(),
                        }
            for project_id, digest in p_digests.items():
                if project_id in shared:
                    projects[project_id]["digest"] = digest
            for project_id, event_id in p_read.items():
                if projects.get(project_id, {}).get("user_id") == p_user:
                    projects[project_id]["learned_event"] = max(projects[project_id]["learned_event"], event_id)
            if p_ideas is not None:
                person["ideas"] = [copy.deepcopy(idea) for idea in p_ideas if shared >= set(idea["from"])]
            if p_done:
                person.update(learned_at=self.stamp(), learning_at=None)
            return written

    def moody_skip_learning(self, p_user: str, p_project: str | None) -> None:
        """The migration's leaving unread of what was written so far, which ends a pass going on."""
        self.profiles[p_user]["learning_at"] = None
        for project in self.tables["projects"].values():
            if project["user_id"] == p_user and p_project in (None, project["id"]):
                events = [e["id"] for e in self.tables["project_events"].values() if e["project_id"] == project["id"]]
                project["learned_event"] = max([project["learned_event"], *events])

    def moody_forget_memories(self, p_user: str) -> None:
        """The migration's forgetting of every note, with the ideas and the sessions' lines."""
        self.moody_skip_learning(p_user, None)
        self.delete("account_memories", user_id=f"eq.{p_user}")
        self.profiles[p_user]["ideas"] = []
        for project in self.tables["projects"].values():
            if project["user_id"] == p_user:
                project["digest"] = ""

    def moody_search_sessions(self, p_user: str, p_except: str | None, p_words: list[str], p_limit: int,
                              p_each: int) -> list[dict[str, Any]]:
        """The migration's search of the account's other sessions: what was said in them, and what their libraries hold."""
        plain = lambda words: re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", (words or "").lower()))
        projects = {
            p["id"]: p for p in self.tables["projects"].values() if p["user_id"] == p_user and p["memory"] and p["id"] != p_except
        }
        said = [
            {**{key: word[key] for key in ("project_id", "event_id", "kind", "said_at")}, "passage": word["data"].get("text")}
            for word in self.shared_words(p_user) if word["kind"] != "ask" and word["project_id"] in projects
        ]
        for asset in self.tables["assets"].values():
            project = projects.get(asset["project_id"])
            if project is not None and not project["outside_content"]:
                words = " ".join(asset[key] for key in ("tag", "name", "section", "description") if asset[key])
                said.append({"project_id": project["id"], "event_id": None, "kind": "library", "said_at": asset["updated_at"], "passage": words})
        found = []
        for one in said:
            places = [at for word in p_words if (at := plain(one["passage"]).find(word)) >= 0]
            if places:
                start = max(0, min(places) - 100)
                found.append({**one, "passage": one["passage"][start : start + 300], "hits": len(places)})
        ranked = sorted(sorted(found, key=lambda one: one["said_at"], reverse=True), key=lambda one: -one["hits"])
        place = lambda at: sum(one["project_id"] == ranked[at]["project_id"] for one in ranked[:at])
        return [one for at, one in enumerate(ranked) if place(at) < p_each][:p_limit]

    def moody_save_skill(self, p_user: str, p_name: str, p_description: str, p_body: str, p_enabled: bool | None,
                         p_origin: str) -> dict[str, Any]:
        """The migration's write of a skill: replaced by name, or new within its cap, under the profile's lock."""
        with self.asking:
            mine = [row for row in self.tables["account_skills"].values() if row["user_id"] == p_user]
            same = next((row for row in mine if row["name"] == p_name), None)
            if same is not None:
                same.update(description=p_description, body=p_body, updated_at=self.stamp(),
                            enabled=same["enabled"] if p_enabled is None else p_enabled)
                return copy.deepcopy(same)
            if len(mine) >= SKILLS_MOST:
                raise Refused(*Store.REFUSALS["skill_cap"])
            return self.insert("account_skills", {"user_id": p_user, "name": p_name, "description": p_description, "body": p_body,
                                                  "enabled": True if p_enabled is None else p_enabled, "origin": p_origin})

    def moody_resolve_approval(self, p_project: str, p_approval: str, p_decision: str) -> str:
        events = [e for e in self.tables["project_events"].values() if e["project_id"] == p_project]
        asked = next((e for e in events if e["kind"] == "approval" and e["data"]["approval_id"] == p_approval), None)
        if asked is None:
            raise Refused(*Store.REFUSALS["no_approval"])
        standing = next((e for e in events if e["kind"] == "approval_result" and e["data"]["approval_id"] == p_approval), None)
        if standing is not None:
            return standing["data"]["decision"]
        answer = {"approval_id": p_approval, "decision": p_decision}
        if "agent_id" in asked["data"]:
            answer["agent_id"] = asked["data"]["agent_id"]
        self.insert("project_events", {"project_id": p_project, "turn_id": asked["turn_id"], "kind": "approval_result", "data": answer})
        if p_decision == "always":
            self.tables["projects"][p_project]["permissions"][asked["data"]["tool"]] = "always"
        return p_decision

    def transcript(self, p_project: str, p_project_key: str) -> list[dict[str, Any]]:
        rows = self.tables["agent_transcripts"].values()
        return sorted((r for r in rows if r["project_id"] == p_project and r["project_key"] == p_project_key), key=lambda r: r["id"])

    def moody_append_transcript(self, p_project: str, p_project_key: str, p_session: str, p_subpath: str, p_entries: list[dict[str, Any]]) -> int:
        written = 0
        for entry in p_entries:
            known = {r["uuid"] for r in self.transcript(p_project, p_project_key) if (r["session_id"], r["subpath"]) == (p_session, p_subpath)}
            if entry.get("uuid") is not None and entry["uuid"] in known:
                continue
            self.insert("agent_transcripts", {"project_id": p_project, "project_key": p_project_key, "session_id": p_session,
                                              "subpath": p_subpath, "uuid": entry.get("uuid"), "entry": entry})
            written += 1
        return written

    def moody_transcript_compacted(self, p_project: str, p_project_key: str, p_session: str, p_subpath: str) -> int:
        """The id of a session's last compaction, either loop's, or 0 where it has none."""
        rows = [r for r in self.transcript(p_project, p_project_key) if (r["session_id"], r["subpath"]) == (p_session, p_subpath)]
        return max((r["id"] for r in rows
                    if r["entry"].get("type") == "compaction" or r["entry"].get("subtype") == "compact_boundary"), default=0)

    def moody_transcript_start(self, p_project: str, p_project_key: str, p_session: str, p_subpath: str) -> int:
        """The id a resume reads after: before the last compaction and the messages it keeps, 0 where one is missing or none."""
        rows = [r for r in self.transcript(p_project, p_project_key) if (r["session_id"], r["subpath"]) == (p_session, p_subpath)]
        boundary = next((r for r in reversed(rows)
                         if r["entry"].get("type") == "compaction" or r["entry"].get("subtype") == "compact_boundary"), None)
        if boundary is None:
            return 0
        kept = boundary["entry"].get("compactMetadata") or {}
        listed = (kept.get("preservedMessages") or {}).get("uuids")
        named = {(kept.get("preservedSegment") or {}).get("headUuid"), *(listed if isinstance(listed, list) else [])} - {None}
        ids = {r["uuid"]: r["id"] for r in rows if r["uuid"] in named}
        if len(ids) < len(named):
            return 0
        return min([boundary["id"], *ids.values()]) - 1

    def moody_transcript_page(
        self, p_project: str, p_project_key: str, p_session: str, p_subpath: str, p_after: int, p_bytes: int, p_rows: int
    ) -> list[dict[str, Any]]:
        """The rows of a transcript after `p_after`, as many of the next `p_rows` as weigh `p_bytes` together, and at least one."""
        ahead = [r for r in self.transcript(p_project, p_project_key)
                 if (r["session_id"], r["subpath"]) == (p_session, p_subpath) and r["id"] > p_after][:p_rows]
        page, reached = [], 0
        for row in ahead:
            reached += len(json.dumps(row["entry"]))
            if page and reached > p_bytes:
                break
            page.append({"id": row["id"], "entry": copy.deepcopy(row["entry"])})
        return page

    def moody_transcript_sessions(self, p_project: str, p_project_key: str) -> list[dict[str, Any]]:
        latest: dict[str, str] = {}
        for row in self.transcript(p_project, p_project_key):
            if row["subpath"] == "":
                latest[row["session_id"]] = row["created_at"]
        return [{"session_id": session, "mtime": int(datetime.fromisoformat(stamp).timestamp() * 1000)} for session, stamp in latest.items()]

    def moody_transcript_subkeys(self, p_project: str, p_project_key: str, p_session: str) -> list[dict[str, Any]]:
        found = {r["subpath"] for r in self.transcript(p_project, p_project_key) if r["session_id"] == p_session and r["subpath"]}
        return [{"subpath": subpath} for subpath in sorted(found)]

    def moody_turn_alive(self, p_project: str, p_turn: str) -> bool:
        project = self.tables["projects"].get(p_project)
        if project is None or project["turn_id"] != p_turn or project["stop_requested"]:
            return False
        project["turn_seen_at"] = moment().isoformat()
        return True

    def moody_claim_fal_jobs(
        self, p_project: str, p_turn: str, p_reference: str, p_fingerprint: str, p_count: int, p_owner: str,
    ) -> list[dict[str, Any]]:
        """Claim the exact group or an unfinished group with the same fingerprint, as PostgreSQL does."""
        with self.fal_claiming:
            project = self.tables["projects"].get(p_project)
            if project is None or project["turn_id"] != p_turn or project["stop_requested"]:
                return []
            groups: dict[str, list[dict[str, Any]]] = {}
            for row in self.tables["fal_jobs"].values():
                if row["project_id"] == p_project:
                    groups.setdefault(row["reference"], []).append(row)
            matched = groups.get(p_reference) or next(
                (group for group in groups.values() if p_reference in group[0]["aliases"]), None,
            )
            if matched and matched[0]["fingerprint"] != p_fingerprint:
                return []
            if not matched:
                matched = next(
                    (group for group in reversed(list(groups.values()))
                     if group[0]["fingerprint"] == p_fingerprint
                     and any(row["state"] not in ("failed", "delivered") for row in group)), None,
                )
            now = datetime.now(timezone.utc)
            ownership = {"owner": p_owner, "lease_until": (now + timedelta(seconds=90)).isoformat()}
            if matched is None:
                return [
                    self.insert("fal_jobs", {
                        "project_id": p_project, "reference": p_reference, "fingerprint": p_fingerprint,
                        "member": member, **ownership,
                    })
                    for member in range(p_count)
                ]
            first = matched[0]
            if p_reference != first["reference"] and p_reference not in first["aliases"]:
                first["aliases"].append(p_reference)
            for row in matched:
                if row["state"] in ("ready", "acknowledged", "canceling", "result") and (
                    row["owner"] is None or datetime.fromisoformat(row["lease_until"]) <= now
                ):
                    row.update(ownership)
            return copy.deepcopy(sorted(matched, key=lambda row: row["member"]))

    def moody_end_turn(self, p_project: str, p_turn: str) -> bool:
        project = self.tables["projects"].get(p_project)
        if project is None or project["turn_id"] != p_turn:
            return False
        project.update(turn_id=None, turn_seen_at=None, stop_requested=False)
        self.insert("project_events", {"project_id": p_project, "turn_id": p_turn, "kind": "turn_end"})
        return True

    def moody_catalog_search(self, p_query: str, p_kind: str | None, p_pack: str | None, p_limit: int, p_offset: int) -> dict[str, Any]:
        """The catalog's search as the migration's function answers it, every word taken as the start of one of a piece's.

        A piece matches where each word starts a word of its name, tags, or
        pack's name, and ranks by how many start one of its name's; Postgres's
        stemming and ranking are the migration's checks' to hold.
        """
        words = re.findall(r"[a-z0-9]+", (p_query or "").lower())

        def said(*texts: str) -> list[str]:
            return re.findall(r"[a-z0-9]+", " ".join(texts).lower())

        def rank(row: dict[str, Any]) -> int:
            named = said(row["name"])
            return sum(1 for word in words if any(one.startswith(word) for one in named))

        matched = [
            row for row in self.tables["catalog_assets"].values()
            if (p_kind is None or row["kind"] == p_kind)
            and all(any(one.startswith(word) for one in said(row["name"], *row["tags"], row["pack_name"])) for word in words)
        ]
        chosen = [row for row in matched if p_pack is None or row["pack"] == p_pack]
        chosen.sort(key=lambda row: (-rank(row), row["name"], row["id"]) if words else (row["pack_name"], row["name"], row["id"]))
        packs = self.tables["catalog_packs"]
        page = chosen[max(p_offset, 0):][: max(1, min(p_limit, 60))]
        counts: dict[str, int] = {}
        for row in matched:
            counts[row["pack"]] = counts.get(row["pack"], 0) + 1
        return {
            "items": [
                {**{key: row[key] for key in ("id", "kind", "name", "pack", "pack_name", "tags", "thumb", "file", "triangles", "size")},
                 "source": packs[row["pack"]]["source"]}
                for row in page
            ],
            "total": len(chosen),
            "packs": sorted(
                ({"id": pack, "name": packs[pack]["name"], "source": packs[pack]["source"], "theme": packs[pack]["theme"], "count": count}
                 for pack, count in counts.items()),
                key=lambda one: (one["name"], one["id"]),
            ),
        }

    def moody_stop_turn(self, p_project: str, p_user: str, p_stale_seconds: int) -> bool:
        project = self.tables["projects"].get(p_project)
        if project is None or project["user_id"] != p_user or not project["turn_id"]:
            return False
        if moment() - datetime.fromisoformat(project["turn_seen_at"]) >= timedelta(seconds=p_stale_seconds):
            self.moody_end_turn(p_project, project["turn_id"])
        else:
            project["stop_requested"] = True
            # The migration's trigger: a stop marks the run it stops
            for run in self.tables["scheduled_runs"].values():
                if run["project_id"] == p_project and run["turn_id"] == project["turn_id"] and run["status"] == "running":
                    run["stopped"] = True
        return True

    # Tables

    def matching(self, table: str, query: dict[str, str]) -> list[dict[str, Any]]:
        """The stored rows a filter selects, in the order asked for; the rows themselves, not copies.

        The invite list is kept as the database's functions read it, an address and its credits, and is
        listed as the table's rows.
        """
        self.reachable(table)
        for column in query:
            if column in self.lacking.get(table, ()):
                raise httpx.HTTPStatusError(
                    f"column {table}.{column} does not exist", request=httpx.Request("GET", f"/rest/v1/{table}"),
                    response=httpx.Response(400, json={"code": "42703", "message": f"column {table}.{column} does not exist"}),
                )
        if table == "invites":
            rows = [{"email": email, "credits": credits} for email, credits in self.invites.items()]
        else:
            rows = list(self.tables[table].values())
        for column, condition in query.items():
            if column in ("order", "limit", "offset", "select"):
                continue
            if column == "or":
                # Any of a list of filters, each `column.operator.value`, as the Data API spells `or=(a.is.null,a.neq.x)`
                either = [one.split(".", 1) for one in condition.strip("()").split(",")]
                rows = [r for r in rows if any(passes(r, field, rest) for field, rest in either)]
            else:
                rows = [r for r in rows if passes(r, column, condition)]
        if "order" in query:
            # The last column first, since each sort keeps the order of what it finds equal
            for by in reversed(query["order"].split(",")):
                column, _, direction = by.partition(".")
                rows.sort(key=lambda r, column=column: r[column], reverse=direction == "desc")
        rows = rows[int(query.get("offset", 0)):]
        return rows[: int(query["limit"])] if "limit" in query else rows

    def rows(self, table: str, **query: str) -> list[dict[str, Any]]:
        """A read of a table, which fails as the Data API's does where its answer weighs more than one statement carries."""
        found = self.matching(table, query)
        if len(json.dumps(found, default=str)) > STATEMENT_BYTES:
            raise httpx.HTTPStatusError(
                "canceling statement due to statement timeout", request=httpx.Request("GET", f"/rest/v1/{table}"),
                response=httpx.Response(500, json={"code": "57014"}),
            )
        found = copy.deepcopy(found)
        if table == "account_memories" and "memory_sources(" in query.get("select", ""):
            if "memory_sources" in self.absent:
                raise httpx.HTTPStatusError(
                    "no relationship with memory_sources", request=httpx.Request("GET", f"/rest/v1/{table}"),
                    response=httpx.Response(400, json={"code": "PGRST200"}),
                )
            # The rows of a table that names this one, as the Data API embeds them where `select` asks
            for row in found:
                row["memory_sources"] = [
                    {"project_id": source["project_id"], "seen_at": source["seen_at"]}
                    for source in self.tables["memory_sources"].values() if source["memory_id"] == row["id"]
                ]
        return found

    def every(self, table: str, **query: str) -> list[dict[str, Any]]:
        """All the rows a filter selects, a page of 1000 at a time, as `Store.every` reads them."""
        found: list[dict[str, Any]] = []
        while True:
            page = self.rows(table, **query, limit="1000", offset=str(len(found)))
            found.extend(page)
            if len(page) < 1000:
                return found

    def count(self, table: str, **query: str) -> int:
        """How many rows a filter selects, as the Data API's exact count answers it."""
        return len(self.matching(table, query))

    def check_unique(self, row: dict[str, Any]) -> None:
        """The database's unique tag per project, which the service has to have checked before."""
        if row.get("tag") is not None and any(
            other is not row and other["project_id"] == row["project_id"] and other["tag"] == row["tag"]
            for other in self.tables["assets"].values()
        ):
            raise AssertionError("a duplicate tag reached the database")

    def insert(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        if table == "api_keys":
            row = {**row, "id": str(uuid.uuid4()), "created_at": "2026-11-21T00:00:00+00:00", "last_used_at": None, "revoked_at": None}
            self.keys[row["key_hash"]] = row
            return dict(row)
        self.reachable(table, row)
        stamp = self.stamp()
        row = {**copy.deepcopy(DEFAULTS[table]), "created_at": stamp, "updated_at": stamp, **copy.deepcopy(row)}
        for column in self.lacking.get(table, ()):
            row.pop(column, None)
        if table in OFFER_TABLES:
            return self.insert_offer(table, row)
        if table == "project_events" and row["kind"] in ONE_PER_REQUEST and any(
            (other["project_id"], other["kind"], other["data"].get("request")) == (row["project_id"], row["kind"], row["data"].get("request"))
            for other in self.tables[table].values()
        ):
            # The database decides who claimed a request and who answered it, so this is refused as it refuses it
            raise Taken(table)
        if table == "media_outcomes" and any(
            all(old[key] == row[key] for key in ("project_id", "turn_id", "call_id"))
            or any(row.get(key) and old.get(key) == row[key] for key in ("generation_id", "job_id"))
            for old in self.tables[table].values()
        ):
            raise Taken(table)
        if table == "generation_inputs" and row.get("media_job_id") and any(
            row["media_job_id"] == old.get("media_job_id") for old in self.tables[table].values()
        ):
            raise Taken(table)
        row.setdefault("id", next(self.serial) if table in SERIAL_TABLES else str(uuid.uuid4()))
        if table == "assets":
            self.check_unique(row)
        if table == "free_clips" and any(
            (other["user_id"], other["slot"]) == (row["user_id"], row["slot"]) for other in self.tables[table].values()
        ):
            # One clip per account and number (the table's primary key)
            raise Taken(table)
        if table == "signup_sources" and row["user_id"] in self.tables[table]:
            # One row per account (the table's primary key)
            raise Taken(table)
        if table == "mail_sends" and any(
            (other["template"], other["key"]) == (row["template"], row["key"]) for other in self.tables[table].values()
        ):
            # One mail per template and key (the table's unique index)
            raise Taken(table)
        if table == "license_acceptances" and any(
            (other["user_id"], other["license"], other["version"]) == (row["user_id"], row["license"], row["version"])
            for other in self.tables[table].values()
        ):
            # The database keeps one acceptance per account, license, and version (its unique index)
            raise Taken(table)
        self.tables[table][row["user_id"] if table in CONNECTIONS else row["id"]] = row
        if table == "project_events":
            for watcher in list(self.watching):
                watcher(copy.deepcopy(row))
        return copy.deepcopy(row)

    def insert_offer(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        """A row of a pricing table, under its key and its unique columns as the migration declares them."""
        if table in SERIAL_TABLES:
            row.setdefault("id", next(self.serial))
        elif table in ("promotions", "perks"):
            row.setdefault("id", str(uuid.uuid4()))
        unique = {
            "plans": [("id",)], "plan_versions": [("plan_id", "version"), ("month_lookup_key",), ("year_lookup_key",)],
            "perk_claims": [("perk_id", "user_id")], "perk_usage": [("reference",)], "plan_grants": [("invoice", "month")],
            **{name: [(column,)] for name, column in OFFER_KEYS.items()},
        }.get(table, [])
        for columns in unique:
            if any(all(other.get(c) == row.get(c) for c in columns) for other in self.tables[table].values()):
                raise Taken(table)
        key = row.get(OFFER_KEYS.get(table, "id")) if table != "perk_claims" else (row["perk_id"], row["user_id"])
        self.tables[table][key] = row
        return copy.deepcopy(row)

    @staticmethod
    def frozen(row: dict[str, Any], changes: dict[str, Any]) -> None:
        """The migration's trigger on plan versions: what a subscriber pays never changes once it is set."""
        for column, value in changes.items():
            if (column in FROZEN and value != row[column]) or (
                column in FROZEN_ONCE_SET and row[column] is not None and value != row[column]
            ):
                raise httpx.HTTPStatusError(
                    "plan_version_frozen", request=httpx.Request("PATCH", "/rest/v1/plan_versions"),
                    response=httpx.Response(400, json={"code": "P0001", "message": "plan_version_frozen"}),
                )

    def update(self, table: str, changes: dict[str, Any], **query: str) -> list[dict[str, Any]]:
        self.reachable(table, changes)
        if table == "fal_jobs":
            with self.fal_claiming:
                changed = self.matching(table, query)
                for row in changed:
                    row.update(copy.deepcopy(changes))
                return copy.deepcopy(changed)
        changed = self.matching(table, query)
        if table == "plan_versions":
            for row in changed:
                self.frozen(row, changes)
        for row in changed:
            # The memory migration's trigger: a project that took in outside content keeps the mark
            kept = {"outside_content": True} if table == "projects" and row.get("outside_content") else {}
            turned_private = table == "projects" and row.get("memory") and changes.get("memory") is False
            row.update({**copy.deepcopy(changes), **kept})
            if turned_private and "memory_sources" not in self.absent:
                self.forget_session(row)
                row["digest"] = ""
            if table == "assets":
                self.check_unique(row)
        return copy.deepcopy(changed)

    def delete(self, table: str, **query: str) -> None:
        for row in self.matching(table, query):
            if table == "plan_versions" and datetime.fromisoformat(row["effective_at"]) <= moment():
                self.frozen(row, {"version": None})
            key = next(key for key, stored in self.tables[table].items() if stored is row)
            del self.tables[table][key]
            if table == "projects":
                for owned in ("scheduled_tasks", "scheduled_runs", "assets", "project_events", "agent_transcripts", "generation_inputs", "media_outcomes", "fal_jobs", "social_accounts"):
                    self.tables[owned] = {k: r for k, r in self.tables[owned].items() if r["project_id"] != row["id"]}
                for note in self.tables["account_memories"].values():
                    if note["project_id"] == row["id"]:
                        note["project_id"] = None
                if row["memory"]:
                    self.forget_session(row)
                for session in self.sessions.values():
                    if session.get("project_id") == row["id"]:
                        session["project_id"] = None

            if table == "scheduled_tasks":
                self.tables["scheduled_runs"] = {k: r for k, r in self.tables["scheduled_runs"].items() if r["task_id"] != row["id"]}
            if table == "account_memories":
                self.tables["memory_sources"] = {k: s for k, s in self.tables["memory_sources"].items() if s["memory_id"] != row["id"]}

    def forget_session(self, project: dict[str, Any]) -> None:
        """The migration's triggers on a session deleted or turned private: what was learned there goes, and its ideas."""
        shown = lambda sources: {(s["memory_id"], s["writing"]) for s in sources if s["writing"]}
        theirs = [s for s in self.tables["memory_sources"].values() if s["project_id"] == project["id"]]
        self.tables["memory_sources"] = left = {
            key: source for key, source in self.tables["memory_sources"].items() if source["project_id"] != project["id"]
        }
        for note_id in {note_id for note_id, _ in shown(theirs) - shown(left.values())}:
            self.delete("account_memories", id=f"eq.{note_id}", origin="eq.learned")
        owner = self.profiles.get(project["user_id"], {})
        if "forgot_at" in owner:
            owner["forgot_at"] = self.stamp()
            owner["ideas"] = [idea for idea in owner["ideas"] if project["id"] not in idea["from"]]

    def upsert(self, table: str, row: dict[str, Any], on_conflict: str) -> dict[str, Any]:
        self.reachable(table, row)
        existing = [stored for stored in self.tables[table].values() if stored[on_conflict] == row[on_conflict]]
        if existing:
            existing[0].update(copy.deepcopy(row))
            return copy.deepcopy(existing[0])
        return self.insert(table, row)

    def upsert_many(self, table: str, rows: list[dict[str, Any]], on_conflict: str) -> None:
        for row in rows:
            self.upsert(table, row, on_conflict)

    # Storage

    def upload(self, bucket: str, path: str, data: bytes, content_type: str) -> None:
        """A file stored, or refused as Supabase Storage refuses one over the plan's cap: a 400 that names its address."""
        if self.file_cap is not None and len(data) > self.file_cap:
            url = f"https://project.example.test/storage/v1/object/{bucket}/{path}"
            raise httpx.HTTPStatusError(
                f"Client error '400 Bad Request' for url '{url}'", request=httpx.Request("POST", url),
                response=httpx.Response(400, json={"statusCode": "413", "error": "Payload too large",
                                                   "message": "The object exceeded the maximum allowed size"}),
            )
        if bucket == "library":
            self.files[path] = (data, content_type)
        else:
            self.buckets.setdefault(bucket, {})[path] = (data, content_type)

    def copy(self, bucket: str, path: str, to_bucket: str, to_path: str) -> None:
        """A copy inside Storage, refused with a 4xx as Storage refuses one whose source is gone."""
        source = self.files if bucket == "library" else self.buckets.get(bucket, {})
        if path not in source:
            raise httpx.HTTPStatusError("Object not found", request=httpx.Request("POST", path), response=httpx.Response(400))
        self.copies.append((bucket, path, to_bucket, to_path))
        self.upload(to_bucket, to_path, *source[path])

    def public_url(self, bucket: str, path: str) -> str:
        return f"https://storage.example.test/public/{bucket}/{path}"

    def download(self, bucket: str, path: str, limit: int) -> bytes:
        if path not in self.files:
            raise httpx.HTTPStatusError("Object not found", request=httpx.Request("GET", path), response=httpx.Response(404))
        data = self.files[path][0]
        if len(data) > limit:
            raise ValueError(f"{path} is larger than {limit} bytes")
        return data

    def sign(self, bucket: str, paths: list[str], seconds: int) -> dict[str, str]:
        return {path: f"https://storage.example.test/{path}?token=signed" for path in paths if path in self.files}

    def signed_path(self, bucket: str, link: str) -> str | None:
        made = "https://storage.example.test/"
        return unquote(link[len(made):].partition("?")[0]) if link.startswith(made) else None

    def remove(self, bucket: str, paths: list[str]) -> None:
        for path in paths:
            self.files.pop(path, None)

    def remove_prefix(self, bucket: str, prefix: str) -> None:
        self.files = {path: kept for path, kept in self.files.items() if not path.startswith(prefix + "/")}


class FakeLauncher:
    """Modal, as far as the service drives it: every Sandbox it was asked for, and what was done to each."""

    def __init__(self) -> None:
        self.started: list[tuple[dict[str, Any], dict[str, Any], str | None]] = []
        self.own_copies: list[OwnCopy | None] = []
        self.clones: list[Clone | None] = []
        # What each Sandbox reports of the clone it made as it started
        self.clone_states: dict[str, dict[str, Any]] = {}
        self.credentials: dict[str, dict[str, str]] = {}
        self.stopped: list[str] = []
        self.exits: dict[str, int] = {}
        self.fail_start = False
        self.commands: list[tuple[str, str]] = []
        # The variables each command was given beside the session's own, in the order run: the account's secrets
        self.envs: list[dict[str, str]] = []
        self.calls: list[tuple[str, str, str, Any]] = []
        # The apps whose engines have a command channel
        self.channels = {"filmcraft"}
        # The .uproject files each Sandbox's workspace holds, as the machine reports them
        self.uprojects: dict[str, list[dict[str, Any]]] = {}
        self.project_reads: list[str] = []
        # Every app's project files each Sandbox's workspace holds; a Sandbox not named has no such listing
        self.project_files: dict[str, list[dict[str, Any]]] = {}
        # Whether each listing asked only what the descriptors say (`quick`)
        self.quick_reads: list[bool] = []
        self.links: list[tuple[str, str]] = []
        # What a command containing each text answers, where it is not the default success
        self.answers: list[tuple[str, tuple[int, str]]] = []
        # How many seconds a command containing each text runs before it answers, where that matters
        self.durations: dict[str, float] = {}
        # Commands containing each text wait for its event before they answer, up to a bound, where a test orders two
        # things by an event rather than by a wait on the clock
        self.holds: dict[str, threading.Event] = {}
        # The files a Sandbox holds, by path, where one's bytes matter; the reads made, and what was carried between two
        self.files: dict[str, bytes] = {}
        self.reads: list[tuple[str, str]] = []
        self.sent: list[tuple[str, str, str, str]] = []
        # Paths a Sandbox asked to send does not have
        self.absent: set[str] = set()
        # What each Sandbox's machine says of its idle clock, where it says anything
        self.clocks: dict[str, dict[str, Any]] = {}
        self.clock_reads: list[str] = []
        self.envs: list[dict[str, str]] = []

    def start(
        self, session: dict[str, Any], tier: dict[str, Any], region: str | None, own_copy: OwnCopy | None = None,
        clone: Clone | None = None, env: dict[str, str] | None = None,
    ) -> str:
        if self.fail_start:
            raise RuntimeError("Please add a payment method to use T4 GPU sandboxes.")
        self.started.append((session, tier, region))
        self.own_copies.append(own_copy)
        self.clones.append(clone)
        self.envs.append(env or {})
        return f"sb-{len(self.started)}"

    def clone_status(self, sandbox_id: str) -> dict[str, Any] | None:
        return copy.deepcopy(self.clone_states.get(sandbox_id))

    def keep_registry_credential(self, user_id: str, username: str, token: str, create: bool = True) -> None:
        if create or user_id in self.credentials:
            self.credentials[user_id] = {"REGISTRY_USERNAME": username, "REGISTRY_PASSWORD": token}

    def forget_registry_credential(self, user_id: str) -> None:
        self.credentials.pop(user_id, None)

    def state(self, sandbox_id: str) -> int | None:
        return self.exits.get(sandbox_id)

    def clock(self, sandbox_id: str) -> dict[str, Any] | None:
        self.clock_reads.append(sandbox_id)
        return copy.deepcopy(self.clocks.get(sandbox_id))

    def link(self, sandbox_id: str) -> str:
        self.links.append((sandbox_id, "Desktop"))
        return f"https://{sandbox_id}.example.test/?_modal_connect_token=x#token=y"

    def unreal_link(self, sandbox_id: str) -> str:
        self.links.append((sandbox_id, "Unreal"))
        return f"https://{sandbox_id}-unreal.example.test/?_modal_connect_token=u"

    def unreal_projects(self, sandbox_id: str, quick: bool = False) -> list[dict[str, Any]]:
        self.project_reads.append(sandbox_id)
        self.quick_reads.append(quick)
        return copy.deepcopy(self.uprojects.get(sandbox_id, []))

    def projects(self, sandbox_id: str, app: str) -> list[dict[str, Any]]:
        if sandbox_id not in self.project_files:
            raise RuntimeError("the session's project files could not be read: selkies-modal-projects: not found")
        return [copy.deepcopy(entry) for entry in self.project_files[sandbox_id] if entry["app"] == app]

    def stop(self, sandbox_id: str) -> None:
        self.stopped.append(sandbox_id)

    def blender_python(self, sandbox_id: str, code: str) -> tuple[int, str]:
        return (1, "Traceback: boom\n") if "raise" in code else (0, f"ran in {sandbox_id}: {code}\n")

    def screenshot(self, sandbox_id: str) -> bytes:
        return b"\xff\xd8\xff\xe0 a jpeg"

    def exec(
        self, sandbox_id: str, command: str, timeout: int, env: dict[str, str] | None = None, **_: Any
    ) -> tuple[int, str]:
        self.commands.append((sandbox_id, command))
        self.envs.append(dict(env or {}))
        time.sleep(next((seconds for text, seconds in self.durations.items() if text in command), 0))
        for text, hold in self.holds.items():
            if text in command:
                assert hold.wait(30), f"a command held on {text!r} was never let go"
        return next((answer for text, answer in self.answers if text in command), (0, f"ran in {sandbox_id}\n"))

    def read_file(self, sandbox_id: str, path: str, limit: int) -> bytes:
        self.reads.append((sandbox_id, path))
        data = self.files.get(path, f"bytes of {PurePosixPath(path).name}".encode())
        if len(data) > limit:
            raise ValueError(f"{path} is larger than {limit} bytes")
        return data

    def send(self, sandbox_id: str, path: str, to_sandbox_id: str, to_path: str, keep_going: Callable[[], bool]) -> int:
        if path in self.absent:
            raise FileNotFoundError(path)
        if not keep_going():
            raise InterruptedError("stopped")
        self.sent.append((sandbox_id, path, to_sandbox_id, to_path))
        return 2048

    def has_channel(self, app: str) -> bool:
        return app in self.channels

    def engine_call(self, sandbox_id: str, app: str, method: str, params: dict[str, Any] | None) -> dict[str, Any]:
        if app not in self.channels:
            raise RuntimeError(f"This deployment's launcher has no command channel for {app}.")
        self.calls.append((sandbox_id, app, method, params))
        return {"ok": True, "app": app, "method": method}


class InlineJobs:
    """Jobs run at once, in the request that asked for them; a turn runs where an agent is given."""

    sessions: Sessions

    def __init__(self) -> None:
        self.agent: Agent | None = None
        self.turns: list[tuple[str, str]] = []
        # How many workers were started ahead of a message (`Sessions.warm_agent`)
        self.warmed = 0
        # The projects handed to their naming with the words, and what names them where a test gives it
        self.names: list[tuple[str, str]] = []
        self.namer: Callable[[str, str], None] | None = None
        # The visits handed to their job, which a test runs itself
        self.visits: list[str] = []
        # The learning passes handed to their job, each an account and its claim, which a test runs itself
        self.lessons: list[tuple[str, str]] = []

    def start(self, session_id: str) -> None:
        self.sessions.run_start(session_id)

    def away(self, run_id: str) -> None:
        self.visits.append(run_id)

    def learn(self, user_id: str, claim: str) -> None:
        self.lessons.append((user_id, claim))

    def stop(self, session_id: str, reason: str) -> None:
        self.sessions.run_stop(session_id, reason)

    def turn(self, project_id: str, turn_id: str) -> None:
        self.turns.append((project_id, turn_id))
        if self.agent is not None:
            self.agent.run(project_id, turn_id)

    def warm(self) -> None:
        self.warmed += 1

    def thumbnails(self, project_id: str) -> None:
        self.sessions.make_thumbnails(project_id)

    def name(self, project_id: str, text: str) -> None:
        self.names.append((project_id, text))
        if self.namer is not None:
            self.namer(project_id, text)

    def publish(self, project_id: str, if_changed: bool, claimed: str | None) -> None:
        self.sessions.publish_web(project_id, if_changed, claimed)

    def handover(self, project_id: str, started: str) -> None:
        self.sessions.run_handover(project_id, started)


class FakeGitHub:
    """GitHub, as far as Moody reaches it: its two apps' grants, the GitHub App's installations, the container
    registry's answer, and the repositories with their branches and files.

    A code is good for one app (`codes`): a GitHub App code grants an expiring user token and the
    refresh token that renews it, an Epic code a token that reads packages. A token works while it
    is `live`; a refresh retires the refresh token and the token it renewed and grants a new pair,
    as GitHub's does, and `racer`, when set, runs inside the next refresh first, which is how a
    test has another refresh win a race for the same refresh token. Each token is some account's
    (`ACCOUNTS`), whose installations of the GitHub App (`installed`) hold the repositories its
    token reaches; a public repository the app is not installed on is still readable. The registry
    grants Epic's pull to the tokens in `pullers`, and answers with `registry_refusal` instead,
    when set.

    A branch points at a commit, and a commit is a snapshot of every file of its repository
    (`commits`), so a test can hold a branch's files before and after. A tree is listed from a
    commit's files the way the Git Trees API lists one, a subtree's SHA naming its commit and
    folder, and a recursive listing longer than `tree_limit` entries comes back truncated, as
    GitHub's does past 100,000. `files`, the walk over those listings, is the real client's.
    """

    authorize_url = staticmethod(GitHub.authorize_url)
    install_url = staticmethod(GitHub.install_url)
    files = GitHub.files
    ACCOUNTS = {
        "alice": {"login": "alice-gh", "id": 1001, "name": "Alice Example", "avatar_url": "https://avatars.example.test/alice"},
        "bob": {"login": "bob-gh", "id": 1002, "name": None, "avatar_url": "https://avatars.example.test/bob"},
    }

    def __init__(self) -> None:
        self.codes = {
            "good-code": (APP_CLIENT, "alice"),
            "next-code": (APP_CLIENT, "alice"),
            "bob-code": (APP_CLIENT, "bob"),
            "epic-code": (EPIC_CLIENT, "alice"),
            "epic-next-code": (EPIC_CLIENT, "alice"),
            "epic-bob-code": (EPIC_CLIENT, "bob"),
        }
        self.owners: dict[str, str] = {}
        self.live: set[str] = set()
        self.refresh_tokens: dict[str, str] = {}
        self.refreshes: list[str] = []
        self.racer: Callable[[], None] | None = None
        self.minted = itertools.count(1)
        self.pullers: set[str] = set()
        self.registry_refusal: GitHubError | None = None
        self.registry_checks: list[tuple[str, str]] = []
        self.repositories: dict[str, dict[str, Any]] = {}
        self.installed: dict[int, dict[str, Any]] = {
            1: {"account": "alice-gh", "members": {"alice-gh"}, "repositories": []},
            2: {"account": "bob-gh", "members": {"bob-gh"}, "repositories": []},
        }
        self.commits: dict[str, dict[str, str]] = {}
        self.refs: dict[tuple[str, str], str] = {}
        self.made_branches: list[tuple[str, str, str]] = []
        # Pull requests by repository and number; what CI says of each commit; the merges made and branches deleted
        self.pull_requests: dict[tuple[str, int], dict[str, Any]] = {}
        self.check_results: dict[str, list[dict[str, Any]]] = {}
        self.merges: list[tuple[str, int, str, str]] = []
        self.deleted_branches: list[tuple[str, str]] = []
        # Files of a repository's default branch that are not text, by repository and path
        self.binaries: dict[tuple[str, str], bytes] = {}
        self.tree_calls: list[tuple[str, bool]] = []
        self.tree_limit = 100_000
        self.redirects: list[str] = []
        self.tokens: list[str] = []
        self.add_repository("alice-gh/film", push=True, updated="2026-11-20T00:00:00Z")
        self.add_repository("someone/theirs", push=False, updated="2026-11-19T00:00:00Z", private=False, installation=None)

    def mint(self, who: str, client: str) -> Grant:
        """A grant of one app for an account, its token live from now."""
        number = next(self.minted)
        if client == EPIC_CLIENT:
            token = f"gho_{who}_epic_{number}"
            self.owners[token] = who
            self.live.add(token)
            return Grant(token, "read:packages")
        token, refresh = f"ghu_{who}_{number}", f"ghr_{who}_{number}"
        self.owners[token] = who
        self.live.add(token)
        self.refresh_tokens[refresh] = token
        return Grant(token, "", 28800, refresh, 15897600)

    def login(self, token: str) -> str:
        """The login a live token is for; GitHub's 401 for any other."""
        if token not in self.live:
            raise GitHubError(401, "Bad credentials")
        return self.ACCOUNTS[self.owners[token]]["login"]

    def reaches(self, login: str, full_name: str) -> bool:
        """Whether one of the app's installations the account is in holds the repository."""
        return any(login in found["members"] and full_name in found["repositories"] for found in self.installed.values())

    def install(self, full_name: str, number: int, account: str, members: set[str]) -> None:
        """Install the app on a repository, in a new or existing installation of an account."""
        found = self.installed.setdefault(number, {"account": account, "members": set(members), "repositories": []})
        found["repositories"].append(full_name)

    def add_repository(
        self, full_name: str, push: bool, updated: str = "2026-11-24T00:00:00Z", private: bool = True,
        files: dict[str, str] | None = None, pull: bool = True, installation: int | None = 1,
    ) -> dict[str, Any]:
        """A repository with one commit on `main`, its default branch, in one of the app's installations unless none."""
        self.repositories[full_name] = {
            "full_name": full_name, "private": private, "html_url": f"https://github.com/{full_name}",
            "updated_at": updated, "default_branch": "main", "permissions": {"push": push, "pull": pull},
        }
        if installation is not None:
            self.installed[installation]["repositories"].append(full_name)
        self.commit(full_name, "main", files or {"README.md": f"# {full_name}\n"})
        return self.repositories[full_name]

    def commit(self, full_name: str, branch: str, files: dict[str, str]) -> str:
        """Point a branch at a new commit of these files; returns the commit's SHA."""
        sha = f"{len(self.commits) + 1:040x}"
        self.commits[sha] = dict(files)
        self.refs[(full_name, branch)] = sha
        return sha

    def branch_files(self, full_name: str, branch: str) -> dict[str, str]:
        return self.commits[self.refs[(full_name, branch)]]

    def at(self, full_name: str, ref: str | None) -> dict[str, str]:
        """The files at a branch, at a commit, or on the default branch for no ref."""
        if ref is None:
            ref = self.repositories[full_name]["default_branch"]
        if (full_name, ref) in self.refs:
            return self.branch_files(full_name, ref)
        if ref in self.commits:
            return self.commits[ref]
        raise GitHubError(404, f"No commit found for the ref {ref}")

    def exchange(self, client_id: str, client_secret: str, code: str, redirect_uri: str) -> Grant:
        self.redirects.append(redirect_uri)
        client, who = self.codes.get(code, ("", ""))
        if client != client_id or client_secret != SECRETS[client]:
            raise GitHubError(401, "bad_verification_code")
        return self.mint(who, client)

    def refresh(self, client_id: str, client_secret: str, refresh_token: str) -> Grant:
        if self.racer is not None:
            racer, self.racer = self.racer, None
            racer()
        self.refreshes.append(refresh_token)
        if client_id != APP_CLIENT or client_secret != SECRETS[APP_CLIENT] or refresh_token not in self.refresh_tokens:
            raise GitHubError(401, "bad_refresh_token")
        renewed = self.refresh_tokens.pop(refresh_token)
        self.live.discard(renewed)
        return self.mint(self.owners[renewed], APP_CLIENT)

    def registry_pull(self, login: str, token: str) -> bool:
        self.registry_checks.append((login, token))
        if self.registry_refusal is not None:
            raise self.registry_refusal
        return token in self.pullers and token in self.live and self.login(token) == login

    def user(self, token: str) -> dict[str, Any]:
        self.tokens.append(token)
        self.login(token)
        return dict(self.ACCOUNTS[self.owners[token]])

    def installations(self, token: str, limit: int = 1000) -> list[dict[str, Any]]:
        login = self.login(token)
        return [
            {"id": number, "account": {"login": found["account"]}}
            for number, found in self.installed.items()
            if login in found["members"]
        ]

    def installation_repositories(self, token: str, installation_id: int, limit: int) -> list[dict[str, Any]]:
        login = self.login(token)
        found = self.installed.get(installation_id)
        if found is None or login not in found["members"]:
            raise GitHubError(404, "Not Found")
        return [self.repositories[name] for name in found["repositories"]][:limit]

    def repo(self, token: str, full_name: str) -> dict[str, Any]:
        login = self.login(token)
        found = self.repositories.get(full_name)
        if found is None or (found["private"] and not self.reaches(login, full_name)):
            raise GitHubError(404, "Not Found")
        if not self.reaches(login, full_name):
            return {**found, "permissions": {"push": False, "pull": True}}
        return found

    def writable(self, token: str, full_name: str) -> None:
        """GitHub's refusal of a write the app may not make for this token's account."""
        if not self.reaches(self.login(token), full_name):
            raise GitHubError(403, "Resource not accessible by integration")

    def head(self, token: str, full_name: str, branch: str) -> str | None:
        self.repo(token, full_name)
        return self.refs.get((full_name, branch))

    def branches_under(self, token: str, full_name: str, prefix: str) -> list[str]:
        self.repo(token, full_name)
        return sorted(branch for repo, branch in self.refs if repo == full_name and branch.startswith(prefix))

    def create_branch(self, token: str, full_name: str, branch: str, sha: str) -> None:
        self.writable(token, full_name)
        if (full_name, branch) in self.refs:
            raise GitHubError(422, "Reference already exists")
        self.refs[(full_name, branch)] = sha
        self.made_branches.append((full_name, branch, sha))

    def tree(self, token: str, full_name: str, sha: str, recursive: bool) -> dict[str, Any]:
        self.repo(token, full_name)
        self.tree_calls.append((sha, recursive))
        commit, _, folder = sha.partition(":")
        prefix = f"{folder}/" if folder else ""
        entries: dict[str, dict[str, Any]] = {}
        for path in sorted(self.commits[commit]):
            if not path.startswith(prefix):
                continue
            parts = path[len(prefix) :].split("/")
            for depth in range(1, len(parts)):
                below = "/".join(parts[:depth])
                entries[below] = {"path": below, "type": "tree", "sha": f"{commit}:{prefix}{below}"}
            entries["/".join(parts)] = {"path": "/".join(parts), "type": "blob", "sha": f"blob-{path}"}
        listing = [entry for entry in entries.values() if recursive or "/" not in entry["path"]]
        truncated = recursive and len(listing) > self.tree_limit
        return {"sha": sha, "tree": listing[: self.tree_limit] if truncated else listing, "truncated": truncated}

    def read(self, token: str, full_name: str, path: str, ref: str | None = None) -> dict[str, Any]:
        self.repo(token, full_name)
        files = self.at(full_name, ref)
        prefix = f"{path}/" if path else ""
        if path in files:
            return {"text": files[path], "sha": f"blob-{path}"}
        below = {name[len(prefix) :].split("/")[0] + ("/" if "/" in name[len(prefix) :] else "") for name in files if name.startswith(prefix)}
        if not below:
            raise GitHubError(404, "Not Found")
        return {"entries": sorted(below)}

    def save(
        self, token: str, full_name: str, path: str, content: str, message: str, branch: str | None = None
    ) -> dict[str, Any]:
        self.tokens.append(token)
        self.writable(token, full_name)
        # As GitHub's contents API does, a write that names no branch commits to the default branch
        branch = branch or self.repositories[full_name]["default_branch"]
        if (full_name, branch) not in self.refs:
            raise GitHubError(404, f"Branch {branch} not found")
        sha = self.commit(full_name, branch, {**self.branch_files(full_name, branch), path: content})
        return {"html_url": f"https://github.com/{full_name}/commit/{sha}", "message": message}

    def raw(self, token: str, full_name: str, path: str, limit_bytes: int) -> bytes:
        self.repo(token, full_name)
        files = self.at(full_name, None)
        if (full_name, path) in self.binaries:
            data = self.binaries[(full_name, path)]
        elif path in files:
            data = files[path].encode()
        elif any(name.startswith(f"{path}/") for name in files):
            raise GitHubError(400, f"{path} is a folder; name a file in it.")
        else:
            raise GitHubError(404, "Not Found")
        if len(data) > limit_bytes:
            raise GitHubError(413, f"{path} is larger than the library keeps from a repository.")
        return data

    def shown_pull(self, full_name: str, found: dict[str, Any]) -> dict[str, Any]:
        """A pull request as GitHub shows it, its head the branch's commit now, while the branch is there."""
        head = self.refs.get((full_name, found["branch"]), found["head_sha"])
        found["head_sha"] = head
        return {
            "number": found["number"], "html_url": f"https://github.com/{full_name}/pull/{found['number']}",
            "state": found["state"], "merged": found["merged"], "draft": found["draft"], "mergeable": found["mergeable"],
            "mergeable_state": "dirty" if found["mergeable"] is False else "clean", "title": found["title"], "body": found["body"],
            "head": {"ref": found["branch"], "sha": head}, "base": {"ref": found["base"]},
        }

    def pulls(self, token: str, full_name: str, branch: str, state: str = "open") -> list[dict[str, Any]]:
        self.repo(token, full_name)
        found = [p for (repo, _), p in self.pull_requests.items() if repo == full_name and p["branch"] == branch]
        return [self.shown_pull(full_name, p) for p in sorted(found, key=lambda p: -p["number"]) if state == "all" or p["state"] == state]

    def pull(self, token: str, full_name: str, number: int) -> dict[str, Any]:
        self.repo(token, full_name)
        if (full_name, number) not in self.pull_requests:
            raise GitHubError(404, "Not Found")
        return self.shown_pull(full_name, self.pull_requests[(full_name, number)])

    def open_pull(self, token: str, full_name: str, branch: str, base: str, title: str, body: str) -> dict[str, Any]:
        self.writable(token, full_name)
        if self.refs.get((full_name, branch)) == self.refs.get((full_name, base)):
            raise GitHubError(422, f"No commits between {base} and {branch}")
        number = len(self.pull_requests) + 1
        self.pull_requests[(full_name, number)] = {
            "number": number, "branch": branch, "base": base, "title": title, "body": body, "state": "open",
            "merged": False, "draft": False, "mergeable": True, "head_sha": self.refs[(full_name, branch)],
        }
        return self.pull(token, full_name, number)

    def checks(self, token: str, full_name: str, sha: str) -> list[dict[str, Any]]:
        self.repo(token, full_name)
        return [dict(check) for check in self.check_results.get(sha, [])]

    def merge(self, token: str, full_name: str, number: int, sha: str, repo: dict[str, Any]) -> dict[str, Any]:
        self.writable(token, full_name)
        found = self.pull_requests[(full_name, number)]
        if self.shown_pull(full_name, found)["head"]["sha"] != sha:
            raise GitHubError(409, "Head branch was modified. Review and try the merge again.")
        merged = self.commit(full_name, found["base"], self.branch_files(full_name, found["branch"]))
        found.update(state="closed", merged=True)
        self.merges.append((full_name, number, sha, merged))
        return {"sha": merged, "merged": True, "message": "Pull Request successfully merged", "method": "merge"}

    def delete_branch(self, token: str, full_name: str, branch: str) -> None:
        self.writable(token, full_name)
        if self.refs.pop((full_name, branch), None) is None:
            raise GitHubError(422, "Reference does not exist")
        self.deleted_branches.append((full_name, branch))


class FakeChatGPT:
    """OpenAI's side of a person's ChatGPT plan, as `chatgpt_plan.ChatGPT` reaches it, behind the module's own checks.

    `browse` is the person's browser at OpenAI's authorize address: it signs
    an account in and answers the loopback address the person pastes back,
    with a code good once for the client it names, registering a new client
    on a first sign-in. The ID token the exchange answers is signed with the
    key `test_chatgpt_plan` publishes (`JWKS`), with the attempt's nonce, so
    `chatgpt_plan.identity` checks it as it checks OpenAI's. A refresh retires
    the refresh token it used and mints a new pair, as OpenAI's rotation
    does, and `racer`, when set, runs inside the next refresh first; with
    `partial` set it answers only an access token and its lifetime, and with
    `client_gone` set it refuses as OpenAI does a client it no longer knows.
    While `reachable` is off every call is `Unreachable`.
    """

    authorize_url = "https://auth.example.test/api/accounts/authorize"
    # The ChatGPT accounts a test signs in as: each one's subject and email
    ACCOUNTS = {"alice": ("chatgpt-user-alice", "alice@chatgpt.example.test"), "mallory": ("chatgpt-user-mallory", "m@example.test")}

    def __init__(self) -> None:
        self.minted = itertools.count(1)
        # Each code's client, nonce, ChatGPT account, and granted scope
        self.codes: dict[str, tuple[str, str, str, str]] = {}
        # The refresh tokens OpenAI still takes, each with its ChatGPT account
        self.live: dict[str, str] = {}
        self.refreshes: list[str] = []
        self.revoked: list[str] = []
        self.addresses: list[str] = []
        self.reachable = True
        self.partial = False
        # Whether OpenAI no longer knows the client a refresh names (`invalid_client`)
        self.client_gone = False
        self.racer: Callable[[], None] | None = None
        self.lifetime = 3600
        self.listing = [
            chatgpt_plan.Listed("gpt-5.5", "GPT-5.5", 400_000, True, ("xhigh", "high", "medium", "low")),
            chatgpt_plan.Listed("gpt-5.5-mini", "GPT-5.5 mini", 0, False, ()),
        ]

    def browse(self, url: str, account: str = "alice", plan: bool = True) -> str:
        """Sign an account in at an authorize address; the address the person's browser lands on, which they paste back."""
        self.addresses.append(url)
        query = {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}
        client = query["client_id"]
        if client == chatgpt_plan.REGISTRATION_CLIENT:
            client = f"app_issued_{next(self.minted)}"
        code = f"code-{next(self.minted)}"
        scope = " ".join(chatgpt_plan.SCOPES if plan else [one for one in chatgpt_plan.SCOPES if one != chatgpt_plan.PLAN_SCOPE])
        self.codes[code] = (client, query["nonce"], account, scope)
        return f"{chatgpt_plan.REDIRECT_URI}?code={code}&state={query['state']}&client_id={client}"

    def pair(self, account: str, scope: str, id_token: str) -> chatgpt_plan.Tokens:
        refresh = f"refresh-{account}-{next(self.minted)}"
        self.live[refresh] = account
        return chatgpt_plan.Tokens(f"access-{account}-{next(self.minted)}", refresh, id_token, scope, self.lifetime)

    def exchange(self, client_id: str, code: str, verifier: str) -> chatgpt_plan.Tokens:
        if not self.reachable:
            raise chatgpt_plan.Unreachable("OpenAI could not be reached. Try again in a moment.")
        if code not in self.codes or self.codes[code][0] != client_id:
            raise chatgpt_plan.Rejected("That address was already used or has expired. Start the sign-in again.")
        client, nonce, account, scope = self.codes.pop(code)
        subject, email = self.ACCOUNTS[account]
        now = int(time.time())
        token = signed({"iss": chatgpt_plan.ISSUER, "aud": client, "sub": subject, "email": email, "nonce": nonce,
                        "iat": now, "exp": now + 3600})
        return self.pair(account, scope, token)

    def refresh(self, client_id: str, refresh_token: str) -> chatgpt_plan.Tokens:
        self.refreshes.append(refresh_token)
        racer, self.racer = self.racer, None
        if racer is not None:
            racer()
        if not self.reachable:
            raise chatgpt_plan.Unreachable("OpenAI could not be reached. Try again in a moment.")
        account = self.live.pop(refresh_token, None)
        if account is None or self.client_gone:
            raise chatgpt_plan.Unusable(
                "OpenAI no longer accepts this ChatGPT sign-in. Sign in with ChatGPT again.", client_gone=self.client_gone
            )
        fresh = self.pair(account, " ".join(chatgpt_plan.SCOPES), "")
        if self.partial:
            self.live.pop(fresh.refresh_token)
            self.live[refresh_token] = account
            return chatgpt_plan.Tokens(fresh.access_token, "", "", "", self.lifetime)
        return fresh

    def revoke(self, client_id: str, refresh_token: str) -> None:
        if not self.reachable:
            raise chatgpt_plan.Unreachable("OpenAI did not confirm the sign-out. Try again in a moment.")
        self.revoked.append(refresh_token)
        self.live.pop(refresh_token, None)

    def keys(self, fresh: bool = False) -> dict[str, Any]:
        return JWKS

    def models(self, access_token: str) -> list[chatgpt_plan.Listed]:
        if not self.reachable:
            raise chatgpt_plan.Unreachable("OpenAI could not be reached. Try again in a moment.")
        return list(self.listing)


class FakeFal:
    """fal, as far as the generation tools reach it: what was asked of which model, and files to download."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        # What a result's file holds, by its suffix; a file of a suffix not here holds its own address
        self.files: dict[str, bytes] = {}
        # What the next runs raise, one each, before any run answers again
        self.failures: list[Exception] = []

    def run(
        self, model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float
    ) -> tuple[dict[str, Any], float | None]:
        """fal's result of a run, and no word of the units it billed, so the call is charged as its result counts."""
        return self.result(model, arguments), None

    def result(self, model: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((model, arguments))
        if self.failures:
            raise self.failures.pop(0)
        if model in {endpoint for pair in VIDEO_MODELS.values() for endpoint in pair}:
            return {"video": {"url": "https://fal.example.test/files/shot.mp4"}, "seed": 7}
        if model == AUDIO_MODELS["music"]:
            # As the music model answers: how long the piece came out, which may be under what was allowed
            return {"audio": {"url": f"https://fal.example.test/files/take-{len(self.calls)}.wav"}, "seed": 40 + len(self.calls), "duration": 42.5}
        if model in AUDIO_MODELS.values():
            return {"audio": {"url": f"https://fal.example.test/files/take-{len(self.calls)}{'.mp3' if model == AUDIO_MODELS['sound'] else '.wav'}"}}
        return {"images": [{"url": f"https://fal.example.test/files/image-{n}.png"} for n in range(arguments["num_images"])]}

    def download(self, url: str, limit_bytes: int) -> tuple[bytes, str]:
        types = {".mp4": "video/mp4", ".wav": "audio/wav", ".mp3": "audio/mpeg"}
        return self.files.get(PurePosixPath(url).suffix, url.encode()), types.get(PurePosixPath(url).suffix, "image/png")

    def listing(self, category: str) -> list[Any]:
        """No catalog: a test that reads one sets the scripted provider (`fal_catalog`)."""
        raise CatalogUnreachable("there is no catalog")

    def schema(self, endpoint: str) -> Any:
        """No schema either, so nothing is known of what an endpoint leaves a call to."""
        raise CatalogUnreachable("there is no catalog")

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        if model in {endpoint for pair in VIDEO_MODELS.values() for endpoint in pair}:
            return round(0.473 * units["second"], 4) if "second" in units else None
        if model == AUDIO_MODELS["speech"]:
            return round(0.045 * units["1000 character"], 4)
        if model in AUDIO_MODELS.values():
            return round(0.002 * units["second"], 4) if "second" in units else None
        return round(0.15 * units["image"], 4)

    def price(self, model: str) -> Price | None:
        """The presets' prices as fal's pricing API gives them, which a call is held to and charged at."""
        if model in {endpoint for pair in VIDEO_MODELS.values() for endpoint in pair}:
            return Price(0.473, "second")
        if model == AUDIO_MODELS["speech"]:
            return Price(0.045, "1000 character")
        if model in AUDIO_MODELS.values():
            return Price(0.002, "second")
        return Price(0.15, "image") if model in [one for pair in IMAGE_MODELS.values() for one in pair] else None


CALL_IDS = itertools.count(1)


def say(words: str) -> dict[str, Any]:
    return {"type": "text", "text": words}


def use(tool: str, /, **arguments: Any) -> dict[str, Any]:
    """A call as the model makes one: of a Moody tool or one of the loop's own by Moody's name for it, else as named."""
    name = loop_name(tool) if tool in TOOL_NAMES or tool in BUILT_INS else tool
    return {"type": "tool_use", "id": f"toolu_{next(CALL_IDS):04d}", "name": name, "input": arguments}


def reply(*blocks: dict[str, Any], stop: str | None = None) -> Reply:
    return Reply(content=list(blocks), stop_reason=stop)


def config(**changes: Any) -> Config:
    values: dict[str, Any] = {
        "supabase_url": "https://project.example.test", "supabase_key": "service-key", "stripe_key": "",
        "stripe_webhook_secret": "", "site_url": SITE, "play_url": PLAY, "capacity": 10,
        "tiers": frozenset({"cpu", "t4"}), "pin_regions": False, "approval_seconds": 5,
    }
    return Config(**{**values, **changes})


# The string fields of `Config` that hold no secret, which its `repr` may show; every other is a key, token, password,
# or signing secret. `agent_loop` and `ads_for` are refused unless they name what there is, so they keep their
# defaults in the test below.
CONFIG_SHOWN = {
    "supabase_url", "site_url", "agent_model", "agent_loop", "github_app_client_id", "github_app_slug", "epic_client_id",
    "discord_client_id", "turnstile_site_key", "api_url", "play_url", "agent_effort", "opening_effort", "agent_fallback_model",
    "agent_model_balanced", "agent_model_light", "anthropic_base_url", "loop_root", "loop_cli", "mail_from",
}


def test_the_repr_of_a_configuration_shows_none_of_its_secrets():
    marked = {one.name: f"marker-{one.name}" for one in fields(Config) if one.type == "str" and one.name not in ("agent_loop", "ads_for")}
    shown = repr(config(**marked))
    leaked = sorted(name for name, marker in marked.items() if name not in CONFIG_SHOWN and marker in shown)
    assert not leaked, f"give each secret field repr=False: {leaked}"
    assert all(marker in shown for name, marker in marked.items() if name in CONFIG_SHOWN), "only the secrets are hidden"


@pytest.fixture
def world() -> tuple[TestClient, Sessions, FakeStore, FakeLauncher]:
    store, launcher, jobs = FakeStore(), FakeLauncher(), InlineJobs()
    sessions = Sessions(config(), CATALOG, store, launcher, jobs)
    jobs.sessions = sessions
    with TestClient(create_app(sessions, sessions.config, CATALOG)) as client:
        yield client, sessions, store, launcher


SKILLS = {
    "filmcraft": "---\nname: filmcraft\ndescription: Editing films in FilmCraft.\noperator_tools: filmcraft, library_list\n---\n\n"
                 "Cut on action. FILMCRAFT-SKILL-TEXT\nFor color see [color](references/color.md).\n",
    "studio-basics": "# Basics\n\nName every file. GENERAL-SKILL-TEXT\n",
    "songwriting": "---\ndescription: Writing songs.\ndisciplines: [music]\n---\nSONG-SKILL-TEXT\n",
}
REFERENCE = "Grade last. FILMCRAFT-REFERENCE-TEXT\n"
AGENTS = {
    "research.md": "---\nname: research\ntitle: Research agent\ndescription: Looks things up on the web and in the library.\n"
                   "disciplines: all\ntools: web_search, web_fetch, library_list, library_upsert\nmodel: balanced\n---\nYou research. RESEARCH-PROMPT\n",
    "lyricist.md": "---\nname: lyricist\ntitle: Lyricist\ndescription: Writes lyrics.\ndisciplines: music\ntools: library_*\n"
                   "skills: songwriting\nmodel: light\n---\nYou write lyrics. LYRICIST-PROMPT\n",
    "_operator.md": "---\nname: {app}\ntitle: {name} agent\ndescription: Drives {name} for one job in a running engine.\nskills: {app}\n"
                    "model: inherit\n---\n\n<!--\n  A license header.\n-->\n\nYou operate {name} (app `{app}`). OPERATOR-PROMPT\n",
    "README.md": "# Subagents\n\nHow to write one.\n",
}


def write_definitions(folder: Path) -> tuple[Path, Path]:
    """The fixture skills and subagent definitions as files, under a folder: where the skills are, and the agents."""
    skills, agents = folder / "skills", folder / "agents"
    for name, body in SKILLS.items():
        (skills / name).mkdir(parents=True)
        (skills / name / "SKILL.md").write_text(body)
    (skills / "filmcraft" / "references").mkdir()
    (skills / "filmcraft" / "references" / "color.md").write_text(REFERENCE)
    agents.mkdir()
    for name, body in AGENTS.items():
        (agents / name).write_text(body)
    return skills, agents


@pytest.fixture
def studio(tmp_path: Path) -> SimpleNamespace:
    """The Studio's whole backend: every integration configured, and the agent running each turn inline."""
    skills_folder, agents_folder = write_definitions(tmp_path)
    store, launcher, jobs, github, fal, model = FakeStore(), FakeLauncher(), InlineJobs(), FakeGitHub(), FakeFal(), ScriptedLoop()
    # The hook at a turn's end is run by the tests of how a turn ends; any other may leave an engine open without
    # scripting what the model answers to being told so
    model.stop_hooks = False
    settings = config(anthropic_key="sk-ant-test", fal_key="fal-test", github_app_client_id=APP_CLIENT,
                      github_app_client_secret=SECRETS[APP_CLIENT], github_app_slug=SLUG, epic_client_id=EPIC_CLIENT,
                      epic_client_secret=SECRETS[EPIC_CLIENT], secret_key=SECRET, loop_root=str(tmp_path / "loop"),
                      loop_cli="/bin/true")
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, github)
    jobs.sessions = sessions
    skills, agents = read_skills(skills_folder), read_agents(agents_folder)
    derived = operators(agents_folder, CATALOG, skills)
    agent = Agent(sessions, model, fal, skills, agents, derived)
    # The heartbeat's thread stays quiet: the beats a turn makes at its start and before each tool are what a test drives
    agent.heartbeat_seconds = 3600
    agent.approval_poll_seconds = 0.01
    # The tools' own tests make videos straight away; the take that comes first has tests of its own (`test_takes.py`)
    agent.takes_first = agent.takes_in_full = False
    jobs.agent = agent
    with TestClient(create_app(sessions, settings, CATALOG, skills, agents, derived)) as client:
        yield SimpleNamespace(client=client, sessions=sessions, store=store, launcher=launcher, jobs=jobs,
                              github=github, fal=fal, model=model, agent=agent, tmp=tmp_path)
    assert model.may_run_dry or not model.ran_dry, "a turn asked the model for more than the test scripted"


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def link_repo(studio: SimpleNamespace, project_id: str, repo: str, **body: Any) -> dict[str, Any]:
    """Link a project to a repository it did not have, with the agent's answer to the turn that starts scripted.

    For a test about something else: the agent says one sentence, as `introduce_repo` asks it to.
    """
    studio.model.script(reply(say("This repository holds the project. Shall I scan it all?")))
    linked = studio.client.post(f"/v1/projects/{project_id}/github", headers=auth("alice-token"), json={"repo": repo, **body})
    assert linked.status_code == 200, linked.text
    return linked.json()["project"]


def all_at_once(backend: SimpleNamespace) -> None:
    """Set the studio to send every tool's definition with every request, for a test that reads them all."""
    backend.store.insert("agent_controls", {"controls": {"dials": {"tool_loading": "up_front"}}})
    backend.sessions.forget_controls()


def new_project(client: TestClient, token: str = "alice-token", asks: bool = False, **body: Any) -> dict[str, Any]:
    """Make a project. Its agent runs the tools the person approves without asking, unless `asks` leaves that on."""
    response = client.post("/v1/projects", headers=auth(token), json={"name": "Mara", "discipline": "media", "format": "Film & TV", **body})
    assert response.status_code == 200, response.text
    project = response.json()["project"]
    if not asks:
        always = {name: "always" for name, definition in SPECS.items() if definition["approval"]}
        response = client.patch(f"/v1/projects/{project['id']}", headers=auth(token), json={"permissions": always})
        assert response.status_code == 200, response.text
        project = response.json()["project"]
    return project


def events(client: TestClient, project_id: str, token: str = "alice-token", after: int = 0) -> dict[str, Any]:
    response = client.get(f"/v1/projects/{project_id}/events", headers=auth(token), params={"after": after})
    assert response.status_code == 200, response.text
    return response.json()


def message(client: TestClient, project_id: str, words: str, token: str = "alice-token") -> Any:
    return client.post(f"/v1/projects/{project_id}/messages", headers=auth(token), json={"text": words})


def tool_results(request: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The results the newest user message of a request carries, by the call they answer.

    A result's content is given as the tools wrote it: text as one string, and
    with a picture in it, the blocks, each picture as the Messages API has one.
    """
    user = next(m for m in reversed(request["messages"]) if m["role"] == "user")
    found = {}
    for block in user["content"]:
        if block["type"] != "tool_result":
            continue
        content = block["content"]
        if isinstance(content, list) and all(part["type"] == "text" for part in content):
            content = "".join(part["text"] for part in content)
        elif isinstance(content, list):
            content = [
                {"type": "image", "source": {"type": "base64", "media_type": part["mimeType"], "data": part["data"]}}
                if part["type"] == "image" else part
                for part in content
            ]
        found[block["tool_use_id"]] = {**block, "content": content}
    return found


def said(request: dict[str, Any], back: int = 1) -> tuple[str, str]:
    """A message of the person in a request, counted from the newest: their words, and the project state after them."""
    spoken = [m for m in request["messages"] if m["role"] == "user" and isinstance(m["content"], list)
              and m["content"][0]["type"] == "text"]
    words, state = spoken[-back]["content"][:2]  # the account's memory block may follow (`test_memory.py`)
    assert state["text"].startswith("<project_state>\n") and state["text"].endswith("\n</project_state>")
    return words["text"], state["text"][len("<project_state>\n"):-len("\n</project_state>")]


def kinds(client: TestClient, project_id: str, after: int = 0) -> list[str]:
    """The kinds of a project's events, in order."""
    return [event["kind"] for event in events(client, project_id, after=after)["events"]]


def waited(usage: dict[str, Any]) -> dict[str, float]:
    """What a turn's `usage` says the person waited from their message, each wait checked to end after the one before."""
    found = {name: usage[name] for name in ("start_seconds", "first_event_seconds", "first_text_seconds") if name in usage}
    assert list(found.values()) == sorted(found.values()) and all(seconds >= 0 for seconds in found.values()), found
    return found


def test_health_is_open_and_says_what_is_configured(world):
    client = world[0]
    assert client.get("/v1/health").json() == {
        "ok": True, "agent": False, "github": False, "epic": False, "generation": False, "supabase": True,
        "billing": False, "tiers": ["cpu", "t4"], "rates": {"cpu": 44, "t4": 171}, "media_limit_bytes": MEDIA_LIMIT_BYTES,
        "schedule": False, "outside_tools": False, "moody": [], "socials": {}, "ads": {}, "guest": {"open": False, "turnstile_site_key": "", "prompt_characters": 2000},
    }


def test_the_frame_a_custom_card_runs_in_is_served_to_anyone_with_the_policy_that_confines_it(world):
    client = world[0]
    frame = client.get("/v1/card-frame")
    assert frame.status_code == 200 and frame.headers["content-type"].startswith("text/html")
    policy = dict(part.split(" ", 1) for part in frame.headers["content-security-policy"].split("; "))
    assert policy["default-src"] == "'none'" and policy["script-src"] == "'unsafe-inline'", "inline script runs, and nothing loads by default"
    assert "connect-src" not in policy and policy["frame-src"] == "'none'" and policy["font-src"] == "data:", "no fetch, no frame, no remote font"
    assert policy["frame-ancestors"] == SITE, "only the site's pages may frame it"
    assert "http" not in frame.text.replace('lang="en"', ""), "the document itself fetches nothing"
    assert "event.source!==parent" in frame.text and "sandbox" in frame.text, "it takes a document from the page that frames it alone"
    assert "frame.setAttribute('sandbox','allow-scripts')" in frame.text, "the card's frame may run scripts and nothing more"
    assert -1 < frame.text.find("frame.allow='midi'") < frame.text.find("appendChild(frame)"), \
        "Web MIDI is passed to the card's frame before it loads"

    open_to_all = TestClient(create_app(None, config(site_url=""), CATALOG)).get("/v1/card-frame")
    assert open_to_all.status_code == 200, "a service that is not configured still serves it"
    assert open_to_all.headers["content-security-policy"].endswith("frame-ancestors *")


def test_the_frame_an_artifact_runs_in_lets_the_shared_hosts_load_while_the_card_frame_keeps_its_policy(world):
    client = world[0]
    frame, card = client.get("/v1/artifact-frame"), client.get("/v1/card-frame")
    assert frame.status_code == 200 and frame.text == card.text, "an artifact runs in the same document as a card"
    policy = dict(part.split(" ", 1) for part in frame.headers["content-security-policy"].split("; "))
    card_policy = dict(part.split(" ", 1) for part in card.headers["content-security-policy"].split("; "))
    hosts = genui.catalog().data["artifact"]
    for directive, group in (("script-src", "scripts"), ("style-src", "styles"), ("font-src", "fonts")):
        assert policy[directive] == " ".join([card_policy[directive], *(f"https://{host}" for host in hosts[group])]), directive
    assert {key: value for key, value in policy.items() if key not in ("script-src", "style-src", "font-src")} == {
        key: value for key, value in card_policy.items() if key not in ("script-src", "style-src", "font-src")
    }, "nothing else is let in: no fetch, no frame, no form post"
    assert card_policy["script-src"] == "'unsafe-inline'" and card_policy["font-src"] == "data:", "the card frame is as it was"


def test_an_unconfigured_service_answers_health_and_refuses_the_rest():
    unconfigured = config(supabase_url="", supabase_key="")
    with TestClient(create_app(None, unconfigured, CATALOG)) as client:
        assert client.get("/v1/health").json()["supabase"] is False
        assert client.get("/v1/me", headers=auth("alice-token")).status_code == 503


def test_no_credential_and_a_wrong_one_are_refused(world):
    client = world[0]
    assert client.get("/v1/me").status_code == 401
    assert client.get("/v1/me", headers=auth("nobody")).status_code == 401
    assert client.get("/v1/me", headers={"Authorization": "Basic abc"}).json()["error"]


def test_a_first_visit_makes_a_profile_with_the_sign_up_credits(world):
    client = world[0]
    world[2].plan_free = False
    me = client.get("/v1/me", headers=auth("alice-token")).json()
    limits = {
        "turn_budget_usd": 15.0, "turn_limit": 200,
        "own": {"turn_budget_usd": None, "turn_limit": None},
        "default": {"turn_budget_usd": 15.0, "turn_limit": 200},
        "max": {"turn_budget_usd": 100.0, "turn_limit": 1000},
    }
    assert me == {"id": ALICE.id, "email": ALICE.email, "name": "", "credits": CATALOG.signup_credits, "max_sessions": None, "limits": limits,
                  "settings": {"video_hyperframes": False, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS}, "plan": None, "has_plan": True, "engines_open": True, "ads_open": False,
                  "own_key": None, "unreal_license": {"version": UNREAL_LICENSE_VERSION, "url": UNREAL_LICENSE_URL, "accepted": True},
                  "usage": {"plan": None, "week": None, "extra": {"credits": CATALOG.signup_credits}}, "perks": [],
                  "chatgpt": {"offered": False, "connected": False, "email": None}, "source": {"asked": False}, "ideas": [],
                  "free": None}


def post_source(client: TestClient, token: str, **body: Any) -> Any:
    """`POST /v1/me/source` as a person's page sends it."""
    return client.post("/v1/me/source", headers=auth(token), json=body)


def landed(**fields: Any) -> dict[str, Any]:
    """An arrival as a browser recorded it an hour ago, before its account was made."""
    return {"at": (moment() - timedelta(hours=1)).isoformat(), **fields}


def test_where_a_person_arrived_from_is_kept_once_and_a_later_arrival_is_left_out(world):
    client, sessions, store, _ = world
    at = (moment() - timedelta(days=2)).isoformat()
    first = {"referrer": "https://www.youtube.com/watch?v=abc", "utm_source": " newsletter ", "utm_medium": "email",
             "utm_campaign": "launch", "ref": "mara", "landing": "/films/?utm_source=newsletter#top", "at": at}
    answered = post_source(client, "alice-token", arrival=first)
    assert answered.status_code == 200 and answered.json() == {"source": {"asked": False}}, "an arrival is not an answer"
    row = store.tables["signup_sources"][ALICE.id]
    assert (row["referrer"], row["utm_source"], row["utm_medium"], row["utm_campaign"], row["ref"], row["landing"]) == (
        "youtube.com", "newsletter", "email", "launch", "mara", "/films/")
    assert datetime.fromisoformat(row["arrived_at"]) == datetime.fromisoformat(at)
    again = post_source(client, "alice-token", arrival=landed(referrer="x.com", utm_source="ads", landing="/pricing"))
    assert again.status_code == 200
    kept = store.tables["signup_sources"][ALICE.id]
    assert (kept["referrer"], kept["utm_source"], kept["landing"]) == ("youtube.com", "newsletter", "/films/"), "the first arrival stands"
    assert client.get("/v1/me", headers=auth("alice-token")).json()["source"] == {"asked": False}


def test_an_arrival_is_kept_only_where_the_browser_recorded_it_before_the_account_was_made(world):
    client, sessions, store, _ = world
    client.get("/v1/me", headers=auth("alice-token"))
    store.profiles[ALICE.id]["created_at"] = (moment() - timedelta(days=5)).isoformat()
    stamped_now = post_source(client, "alice-token", arrival={"landing": "/app/", "at": moment().isoformat()}, answer="search")
    assert stamped_now.json() == {"source": {"asked": True}}, "the answer beside it is still taken, and nothing is said"
    row = store.tables["signup_sources"][ALICE.id]
    assert row["answer"] == "search" and not any(row[column] for column in ("landing", "arrived_at")), (
        "an account made days ago records no visit of now as its first"
    )
    undated = post_source(client, "alice-token", arrival={"referrer": "x.com", "landing": "/"})
    assert undated.status_code == 200 and store.tables["signup_sources"][ALICE.id]["referrer"] is None, "an arrival with no time is left out"

    before = (moment() - timedelta(minutes=30)).isoformat()
    assert post_source(client, "bob-token", arrival={"referrer": "x.com", "landing": "/", "at": before}).status_code == 200
    bob = store.tables["signup_sources"][BOB.id]
    assert (bob["referrer"], bob["landing"]) == ("x.com", "/") and datetime.fromisoformat(bob["arrived_at"]) == datetime.fromisoformat(before), (
        "a new account keeps the arrival its browser recorded before it was made"
    )


def test_an_answer_is_kept_once_with_its_detail_and_a_later_answer_or_skip_is_left_out(world):
    client, sessions, store, _ = world
    answered = post_source(client, "alice-token", answer="friend", detail="  my sister\u0007 told me ")
    assert answered.json() == {"source": {"asked": True}}
    row = store.tables["signup_sources"][ALICE.id]
    assert (row["answer"], row["detail"], row["skipped"]) == ("friend", "my sister told me", False) and row["answered_at"]
    for later in ({"answer": "youtube"}, {"skipped": True}):
        assert post_source(client, "alice-token", **later).json() == {"source": {"asked": True}}
    kept = store.tables["signup_sources"][ALICE.id]
    assert (kept["answer"], kept["detail"], kept["skipped"]) == ("friend", "my sister told me", False), "the first answer stands"
    arrived = post_source(client, "alice-token", arrival=landed(utm_source="late"))
    assert arrived.status_code == 200 and store.tables["signup_sources"][ALICE.id]["utm_source"] == "late", (
        "an arrival still joins a row that has an answer but no arrival"
    )
    assert client.get("/v1/me", headers=auth("alice-token")).json()["source"] == {"asked": True}


def test_a_skip_counts_as_asked_and_a_detail_without_an_answer_is_left_out(world):
    client, sessions, store, _ = world
    together = post_source(client, "alice-token", arrival=landed(landing="/"), skipped=True, detail="nothing to say")
    assert together.json() == {"source": {"asked": True}}
    row = store.tables["signup_sources"][ALICE.id]
    assert (row["landing"], row["answer"], row["detail"], row["skipped"]) == ("/", None, None, True)
    assert post_source(client, "alice-token", answer="search").json() == {"source": {"asked": True}}
    assert store.tables["signup_sources"][ALICE.id]["answer"] is None, "an answer after a skip is left out"
    assert client.get("/v1/me", headers=auth("alice-token")).json()["source"] == {"asked": True}


def test_an_answer_the_catalog_does_not_list_is_refused_and_nothing_is_kept(world):
    client, sessions, store, _ = world
    assert sessions.catalog.signup_sources and "other" in sessions.catalog.signup_sources, "the answers are the catalog's"
    for body in ({"answer": "billboard"}, {"answer": 3}, {"answer": "friend", "detail": ["x"]}, {"skipped": "yes"},
                 {"arrival": "https://x.com"}):
        refused = post_source(client, "alice-token", **{"arrival": {"referrer": "x.com"}, **body})
        assert refused.status_code == 400 and refused.json()["error"], body
    assert store.tables["signup_sources"] == {}, "a refused request keeps nothing, its arrival included"


def test_a_referrer_is_kept_as_a_bare_public_host_and_a_landing_as_a_path(world):
    client, sessions, store, _ = world
    sessions.config = replace(sessions.config, site_url="https://moody-studio.com/app/")
    now = moment()
    cases = [
        ({"referrer": "HTTPS://Old.Reddit.com:443/r/blender?x=1", "landing": "/app?invite=abc"}, ("old.reddit.com", "/app")),
        ({"referrer": "news.ycombinator.com", "landing": "/#pricing"}, ("news.ycombinator.com", "/")),
        ({"referrer": "https://www.moody-studio.com/", "landing": "https://evil.test/x"}, (None, None)),
        ({"referrer": "http://192.168.1.4/", "landing": "films"}, (None, None)),
        ({"referrer": "http://localhost:3000/", "landing": "/" + "a" * 400}, (None, "/" + "a" * 199)),
        ({"referrer": "javascript:alert(1)", "landing": " \u202e/x\u0000y "}, (None, "/xy")),
        ({"referrer": 7, "landing": None, "utm_source": "  ", "ref": "r" * 300}, (None, None)),
    ]
    for index, (given, (host, landing)) in enumerate(cases):
        user = User(id=f"00000000-0000-0000-0000-0000000001{index:02d}", email=f"p{index}@example.test")
        TOKENS[f"case-{index}"] = user
        try:
            assert post_source(client, f"case-{index}", arrival={**landed(), **given}).status_code == 200
        finally:
            del TOKENS[f"case-{index}"]
        row = store.tables["signup_sources"].get(user.id, {})
        assert (row.get("referrer"), row.get("landing")) == (host, landing), given
        if "ref" in given:
            assert row["ref"] == "r" * 100 and row["utm_source"] is None, "a tag is cut to its bound and an empty one is nothing"
    for at, kept in ((now - timedelta(days=89)).isoformat(), True), ((now - timedelta(days=91)).isoformat(), False), (
            (now + timedelta(hours=1)).isoformat(), False), ("yesterday", False), (
            (now - timedelta(days=1)).replace(tzinfo=None).isoformat(), True):
        store.tables["signup_sources"].clear()
        post_source(client, "alice-token", arrival={"at": at, "landing": "/"})
        stored = store.tables["signup_sources"].get(ALICE.id, {}).get("arrived_at")
        assert (stored is not None) is kept, at
        assert kept or ALICE.id not in store.tables["signup_sources"], "an arrival without a usable time keeps nothing"


def test_a_database_without_the_table_asks_nothing_and_keeps_nothing(world):
    client, sessions, store, _ = world
    store.absent.add("signup_sources")
    assert client.get("/v1/me", headers=auth("alice-token")).json()["source"] == {"asked": True}, (
        "a page never asks a question whose answer cannot be kept"
    )
    for body in ({"answer": "friend"}, {"arrival": {"referrer": "x.com"}}, {}):
        answered = post_source(client, "alice-token", **body)
        assert answered.status_code == 200 and answered.json() == {"source": {"asked": True}}
    assert post_source(client, "alice-token", answer="billboard").status_code == 400, "a wrong answer is still refused"


def test_one_account_neither_writes_nor_reads_another_s_source(world):
    client, sessions, store, _ = world
    post_source(client, "alice-token", arrival=landed(referrer="youtube.com"))
    assert post_source(client, "bob-token", answer="x", user_id=ALICE.id, arrival=landed(referrer="x.com")).json() == {"source": {"asked": True}}
    alice, bob = store.tables["signup_sources"][ALICE.id], store.tables["signup_sources"][BOB.id]
    assert (alice["referrer"], alice["answer"]) == ("youtube.com", None), "a request writes its own account's row alone"
    assert (bob["referrer"], bob["answer"]) == ("x.com", "x")
    assert client.get("/v1/me", headers=auth("alice-token")).json()["source"] == {"asked": False}
    assert "youtube" not in client.get("/v1/me", headers=auth("bob-token")).text, "an answer says whether, never what"
    assert client.post("/v1/me/source", json={"answer": "x"}).status_code == 401


def test_nobody_is_turned_away_by_an_invite_list_even_where_the_old_switch_is_still_set(world, monkeypatch):
    client, sessions, store, launcher = world
    monkeypatch.setenv("MOODY_INVITE_ONLY", "true")
    import app

    monkeypatch.setattr(app, "own_address", lambda function="api": "")  # else it asks Modal
    sessions.config = replace(app.config(), **{name: getattr(sessions.config, name) for name in (
        "supabase_url", "supabase_key", "site_url", "play_url", "tiers", "pin_regions", "approval_seconds")})
    store.invites[ALICE.email] = 900
    for method, path, body in (
        ("GET", "/v1/me", None), ("GET", "/v1/projects", None), ("POST", "/v1/projects", {"name": "Film", "discipline": "media"}),
        ("POST", "/v1/sessions", {"app": "blender", "tier": "cpu"}), ("POST", "/v1/api-keys", {"name": "laptop"}),
    ):
        served = client.request(method, path, headers=auth("bob-token"), json=body)
        assert served.status_code == 200, (path, served.text)
    assert launcher.started, "an account on no list starts an engine like any other"
    assert client.get("/v1/me", headers=auth("bob-token")).json()["credits"] > 0
    assert client.get("/v1/me", headers=auth("alice-token")).json()["credits"] == 900, "an invite's credits still name what its account starts with"


def test_settings_are_the_persons_each_one_of_the_catalogs_and_on_its_default_until_changed(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    mine = lambda token="alice-token": client.get("/v1/me", headers=auth(token)).json()
    change = lambda **body: client.patch("/v1/me", headers=auth("alice-token"), json=body)
    entry, versions = CATALOG.data["settings"][:2]
    assert versions == {
        "id": "video_versions", "tab": "Video editing", "label": "Keep versions with v2", "help": versions["help"],
        "kind": "toggle", "default": False, "skills": {"on": "v2"},
    } and "version" in versions["help"]
    assert entry == {
        "id": "video_hyperframes", "tab": "Video editing", "label": "Use HyperFrames for videos edited by code", "help": entry["help"],
        "kind": "toggle", "default": False, "apps": {"on": "hyperframes", "off": "cutroom"},
    } and "Cut Room" in entry["help"] and len(entry["help"]) < 140
    assert set(entry["apps"].values()) <= set(CATALOG.apps), "the setting names the engine each of its values stands for"
    assert (mine()["name"], mine()["settings"]) == ("", {"video_hyperframes": False, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS}), "everyone sees it, and it is off"

    changed = change(name="  Mara   Films ", settings={"video_hyperframes": True})
    assert changed.status_code == 200 and changed.json() == mine(), "the answer is the profile"
    assert (mine()["name"], mine()["settings"]) == ("Mara Films", {"video_hyperframes": True, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS})
    assert mine("bob-token")["settings"] == {"video_hyperframes": False, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS} and mine("bob-token")["name"] == ""
    assert change(turn_limit=300).status_code == 200
    assert (mine()["name"], mine()["settings"], mine()["limits"]["turn_limit"]) == ("Mara Films", {"video_hyperframes": True, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS}, 300), (
        "what a change leaves out is left as it is"
    )
    assert change(settings={}).status_code == 200 and mine()["settings"] == {"video_hyperframes": True, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS}
    for refused in ({"settings": {"video_hyperframe": True}}, {"settings": {"video_hyperframes": "yes"}}, {"settings": {"video_hyperframes": 1}},
                    {"settings": [True]}, {"name": 7}, {"settings": {"video_hyperframes": False, "nope": True}, "name": "Other"},
                    {"settings": {"video_hyperframes": False, "video_versions": False}, "turn_limit": 0}):
        answer = change(**refused)
        assert answer.status_code == 400 and answer.json()["detail"], refused
    assert (mine()["name"], store.profiles[ALICE.id]["settings"]) == ("Mara Films", {"video_hyperframes": True}), "a refused change changes nothing"
    assert change(settings={"video_hyperframe": True}).json()["detail"] == "There is no setting video_hyperframe."
    assert change(settings={"video_hyperframes": "on"}).json()["detail"] == "video_hyperframes is true or false, or null for its default."
    assert change(settings={"video_hyperframes": None}, name=None).status_code == 200
    assert (mine()["name"], mine()["settings"], store.profiles[ALICE.id]["settings"]) == ("", {"video_hyperframes": False, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS}, {}), (
        "null puts a setting back on its default, and the profile keeps only what the person changed"
    )
    assert len(change(name="x" * 200).json()["name"]) == 80

    # A choice is one of its options, and a value the catalog no longer offers is back on the default
    captions = {"id": "captions", "tab": "Video editing", "label": "Captions", "help": "How a video carries its words.", "kind": "choice",
                "options": [{"value": "burned", "label": "Burned in"}, {"value": "file", "label": "A file beside it"}], "default": "burned"}
    monkeypatch.setitem(CATALOG.settings, "captions", captions)
    assert mine()["settings"] == {"video_hyperframes": False, "video_versions": False, "video_without_asking": False, "captions": "burned", **AGENT_DEFAULTS}
    assert change(settings={"captions": "file"}).status_code == 200 and mine()["settings"]["captions"] == "file"
    assert change(settings={"captions": "sung"}).json()["detail"] == "captions is burned, file, or null for its default."
    monkeypatch.setitem(CATALOG.settings, "captions", {**captions, "options": captions["options"][:1]})
    assert mine()["settings"]["captions"] == "burned" and store.profiles[ALICE.id]["settings"] == {"captions": "file"}
    monkeypatch.delitem(CATALOG.settings, "captions")
    assert mine()["settings"] == {"video_hyperframes": False, "video_versions": False, "video_without_asking": False, **AGENT_DEFAULTS}

    # A turn's state names the engine a video is edited by code in, of the engines the catalog has
    film = new_project(client)
    model.script(*[reply(say("Hello."))] * 8)

    def editor() -> str | None:
        message(client, film["id"], "Hi")
        line = next((line for line in said(model.requests[-1])[1].splitlines() if line.startswith("A video edited by code")), None)
        return line and line.removeprefix("A video edited by code is made in: ")

    assert editor() == "Cut Room (app `cutroom`)", "the catalog's own two engines: the Cut Room while the setting is off"
    change(settings={"video_hyperframes": True})
    assert editor() == "HyperFrames (app `hyperframes`)", "and HyperFrames once it is on"
    change(settings={"video_hyperframes": None})
    cut_room, hyperframes = CATALOG.apps["cutroom"], CATALOG.apps["hyperframes"]
    monkeypatch.delitem(CATALOG.apps, "cutroom")
    monkeypatch.delitem(CATALOG.apps, "hyperframes")
    assert editor() is None, "nothing is said of an engine the catalog does not have"
    monkeypatch.setitem(CATALOG.apps, "cutroom", cut_room)
    assert editor() == "Cut Room (app `cutroom`)"
    change(settings={"video_hyperframes": True})
    assert editor() == "Cut Room (app `cutroom`)", "switched on, but the catalog has no such engine"
    monkeypatch.setitem(CATALOG.apps, "hyperframes", {**hyperframes, "status": "soon"})
    assert editor() == "Cut Room (app `cutroom`)", "nor one that cannot be started yet"
    monkeypatch.setitem(CATALOG.apps, "hyperframes", hyperframes)
    assert editor() == "HyperFrames (app `hyperframes`)"
    change(settings={"video_hyperframes": None})
    assert editor() == "Cut Room (app `cutroom`)", "off is the default"


def test_a_setting_that_changes_how_the_agent_works_names_the_skill_it_follows_while_it_is_on(studio):
    client, model, agent = studio.client, studio.model, studio.agent
    change = lambda **settings: client.patch("/v1/me", headers=auth("alice-token"), json={"settings": settings})
    model.script(*[reply(say("Hello."))] * 6)

    def asked(project: dict[str, Any]) -> list[str]:
        message(client, project["id"], "Hi")
        return [line for line in said(model.requests[-1])[1].splitlines() if line.startswith("The person turned on")]

    film = new_project(client)
    change(video_versions=True)
    assert asked(film) == [], "the project is offered no such skill, so a turn is told to follow none"
    folder = studio.tmp / "skills" / "v2"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text("---\nname: v2\ndescription: Keeping versions.\ndisciplines: [media]\n---\nV2-SKILL-TEXT\n")
    agent.skills.append(Skill("v2", "Keeping versions.", frozenset({"media"}), "V2-SKILL-TEXT\n", folder))
    assert asked(film) == ['The person turned on "Keep versions with v2" in Settings: follow the skill `v2`']
    house = new_project(client, name="House", discipline="architecture", format="Building")
    assert asked(house) == [], "a setting about video says nothing to a project that is not one"
    change(video_versions=None)
    assert asked(film) == [], "off is the default, and off asks for nothing"
    change(video_versions=False, video_hyperframes=True)
    assert asked(film) == [], "nor does a setting that chooses an engine and names no skill"


def openrouter_list(*model_ids: str) -> Callable[[str], Any]:
    """OpenRouter's public list of models as the registry reads it, holding these priced models that call tools."""
    body = {
        "data": [
            {"id": model_id, "name": model_id.title(), "context_length": 200_000, "architecture": {"input_modalities": ["text", "image"]},
             "pricing": {"prompt": "0.000001", "completion": "0.000004"}, "top_provider": {"max_completion_tokens": 32_000},
             "supported_parameters": ["tools", "reasoning"]}
            for model_id in model_ids
        ]
    }
    return lambda url: copy.deepcopy(body)


def with_openrouter(sessions: Sessions, *model_ids: str) -> None:
    """The deployment with OpenRouter's key beside Anthropic's, its list holding these models."""
    sessions.config = replace(sessions.config, openrouter_key="sk-or-test")
    sessions.models = Models(CATALOG.data, sessions.config, fetch=openrouter_list(*model_ids))


def test_the_loops_and_models_a_person_may_run_their_agent_on_are_listed_for_whoever_is_signed_in(studio):
    client, sessions = studio.client, studio.sessions
    listed = lambda token="alice-token": client.get("/v1/agent/models", headers=auth(token)).json()
    claude = [entry["id"] for entry in CATALOG.data["agent"]["models"] if entry["provider"] == "anthropic"]
    assert client.get("/v1/agent/models").status_code == 401

    offered = listed()
    assert [loop["value"] for loop in offered["loops"]] == list(LOOPS) and all(loop["label"] and loop["help"] for loop in offered["loops"])
    assert (offered["default_loop"], offered["default_model"]) == (CLAUDE_SDK, CATALOG.data["agent"]["default_model"])
    assert [model["id"] for model in offered["models"]] == claude, "without OpenRouter's key, Anthropic's models alone"
    first = offered["models"][0]
    assert set(first) == {"id", "provider", "label", "context", "price", "can", "loops", "featured", "locked"} and set(first["price"]) == {"input", "output"}
    assert (first["provider"], first["loops"], first["featured"]) == ("anthropic", [CLAUDE_SDK, MOODY], True) and "tools" in first["can"]
    assert listed("bob-token") == offered, "the same for every account"

    with_openrouter(sessions, "zz/late", "anthropic/claude-fable-5.2", "aa/early", "openai/gpt-6.2-astra")
    offered = listed()
    assert [model["id"] for model in offered["models"]] == [*claude, "openai/gpt-6.2-astra", "aa/early", "zz/late"], (
        "the catalog's models first, then the rest by name, and Claude goes to Anthropic directly"
    )
    astra, early = offered["models"][len(claude)], offered["models"][len(claude) + 1]
    assert (astra["provider"], astra["loops"], astra["featured"], early["featured"]) == ("openrouter", [MOODY], True, False)
    assert early["price"] == {"input": 1.2, "output": 4.8} and early["context"] == 200_000 and "images" in early["can"]

    sessions.config = replace(sessions.config, agent_loops=frozenset({CLAUDE_SDK}))
    offered = listed()
    assert [loop["value"] for loop in offered["loops"]] == [CLAUDE_SDK]
    assert [model["id"] for model in offered["models"]] == claude and all(model["loops"] == [CLAUDE_SDK] for model in offered["models"]), (
        "with the Moody loop switched off, no model only it runs is offered"
    )


def test_a_person_chooses_their_agents_engine_and_model_among_those_this_deployment_offers(studio):
    client, sessions, store = studio.client, studio.sessions, studio.store
    mine = lambda token="alice-token": client.get("/v1/me", headers=auth(token)).json()["settings"]
    change = lambda **settings: client.patch("/v1/me", headers=auth("alice-token"), json={"settings": settings})
    kept = lambda: store.profiles[ALICE.id]["settings"]
    assert {name: mine()[name] for name in AGENT_DEFAULTS} == AGENT_DEFAULTS

    assert change(agent_model="claude-opus-5-5", agent_loop=MOODY).status_code == 200
    assert (mine()["agent_model"], mine()["agent_loop"]) == ("claude-opus-5-5", MOODY)
    assert change(agent_model="").status_code == 200 and mine()["agent_model"] == "", "the deployment's default, chosen"
    for refused in ({"agent_model": "claude-nothing"}, {"agent_model": 7}, {"agent_model": True}, {"agent_model": ["claude-opus-5-5"]},
                    {"agent_loop": "own"}, {"agent_loop": [MOODY]}, {"agent_model": "openai/gpt-6.2-astra"}):
        answer = change(**refused)
        assert answer.status_code == 400 and answer.json()["detail"], refused
    assert (mine()["agent_model"], mine()["agent_loop"]) == ("", MOODY), "a refused change changes nothing"
    assert change(agent_model="claude-nothing").json()["detail"] == "agent_model is the id of a model GET /v1/agent/models lists, or null for its default."
    assert change(agent_model=None).status_code == 200 and "agent_model" not in kept() and mine()["agent_model"] == ""

    with_openrouter(sessions, "openai/gpt-6.2-astra", "acme/plain")
    assert change(agent_model="openai/gpt-6.2-astra").status_code == 200, "a model of OpenRouter's once its key is here"
    assert mine()["agent_model"] == "openai/gpt-6.2-astra"
    with_openrouter(sessions, "acme/plain")
    assert mine()["agent_model"] == "" and kept()["agent_model"] == "openai/gpt-6.2-astra", (
        "a model no longer on offer is back on the default, and the person's row is left as it was"
    )
    with_openrouter(sessions, "openai/gpt-6.2-astra")
    assert mine()["agent_model"] == "openai/gpt-6.2-astra", "and it applies again once it is offered again"

    sessions.config = replace(sessions.config, agent_loops=frozenset({CLAUDE_SDK}))
    assert (mine()["agent_loop"], mine()["agent_model"]) == (CLAUDE_SDK, ""), (
        "a loop switched off reads as the deployment's, and a model only it runs as the default"
    )
    assert (kept()["agent_loop"], kept()["agent_model"]) == (MOODY, "openai/gpt-6.2-astra")
    assert change(agent_loop=MOODY).json()["detail"] == "agent_loop is claude_sdk, or null for its default."
    assert change(agent_model="openai/gpt-6.2-astra").status_code == 400
    assert change(agent_loop=CLAUDE_SDK, agent_model="claude-sonnet-5-5").status_code == 200

    sessions.config = replace(sessions.config, agent_loops=frozenset(LOOPS), agent_loop=MOODY)
    assert mine("bob-token")["agent_loop"] == MOODY, "the deployment's loop is the default of whoever has not chosen"
    assert mine()["agent_loop"] == CLAUDE_SDK, "and not of whoever has"
    assert client.get("/v1/agent/models", headers=auth("bob-token")).json()["default_loop"] == MOODY


def test_a_deployment_is_refused_at_startup_where_no_turn_could_run_on_the_loops_it_allows():
    for changes in (
        {"agent_loops": frozenset()},
        {"agent_loops": frozenset({CLAUDE_SDK, "sdk"})},
        {"anthropic_key": "sk-ant-test", "agent_loops": frozenset({MOODY})},
        {"openrouter_key": "sk-or-test"},
    ):
        with pytest.raises(ValueError, match="MOODY_AGENT_LOOP"):
            config(**changes)
    assert config(openrouter_key="sk-or-test", agent_loops=frozenset({MOODY}), agent_loop=MOODY).agent, "OpenRouter's key alone runs the Moody loop"
    assert config(anthropic_key="sk-ant-test", agent_loops=frozenset({CLAUDE_SDK})).agent and not config().agent


def capped(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """What each turn on the SDK's loop may spend, in dollars of its model, as the loop is configured (`agent.loop_settings`)."""
    caps: list[float] = []
    configured = agent_module.loop_settings

    def recorded(*given: Any, **named: Any) -> Settings:
        settings = configured(*given, **named)
        caps.append(settings.budget_usd)
        return settings

    monkeypatch.setattr(agent_module, "loop_settings", recorded)
    return caps


def test_what_a_turn_may_spend_and_how_many_steps_it_may_take_are_the_persons_own_settings(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    caps = capped(monkeypatch)
    mine = lambda token="alice-token": client.get("/v1/me", headers=auth(token)).json()["limits"]
    change = lambda **limits: client.patch("/v1/me", headers=auth("alice-token"), json=limits)
    assert (mine()["turn_budget_usd"], mine()["turn_limit"], mine()["own"]) == (15.0, 200, {"turn_budget_usd": None, "turn_limit": None})

    changed = change(turn_budget_usd=40, turn_limit=350)
    assert changed.status_code == 200 and changed.json() == client.get("/v1/me", headers=auth("alice-token")).json(), "the answer is the profile"
    assert (mine()["turn_budget_usd"], mine()["turn_limit"], mine()["own"]) == (40, 350, {"turn_budget_usd": 40, "turn_limit": 350})
    assert mine()["default"] == {"turn_budget_usd": 15.0, "turn_limit": 200} and mine()["max"] == {"turn_budget_usd": 100.0, "turn_limit": 1000}
    assert mine("bob-token")["own"] == {"turn_budget_usd": None, "turn_limit": None}, "one person's limits are not another's"
    assert change(turn_limit=None).status_code == 200
    assert (mine()["turn_budget_usd"], mine()["turn_limit"], mine()["own"]) == (40, 200, {"turn_budget_usd": 40, "turn_limit": None}), (
        "null puts a limit back on the default, and a limit left out is left as it is"
    )
    assert change().status_code == 200 and mine()["own"]["turn_budget_usd"] == 40
    assert change(turn_budget_usd=0.5, turn_limit=1000.0).status_code == 200 and mine()["own"] == {"turn_budget_usd": 0.5, "turn_limit": 1000}
    for refused in ({"turn_budget_usd": 0}, {"turn_budget_usd": -3}, {"turn_budget_usd": "ten"}, {"turn_budget_usd": True}, {"turn_budget_usd": 100.01},
                    {"turn_limit": 0}, {"turn_limit": 2.5}, {"turn_limit": 1001}, {"turn_limit": [200]}):
        answer = change(**refused)
        assert answer.status_code == 400 and answer.json()["detail"], refused
    assert "at most $100" in change(turn_budget_usd=250).json()["detail"] and "at most 1000 steps" in change(turn_limit=5000).json()["detail"]
    assert mine()["own"] == {"turn_budget_usd": 0.5, "turn_limit": 1000}, "a refused change changes nothing"
    assert client.patch("/v1/me", json={"turn_limit": 5}).status_code == 401

    # A turn runs on its person's limits, and on no more than the deployment's ceiling: what the turn may cost them, so
    # its model may cost the limit over the agent's margin
    film = new_project(client)
    store.profiles[ALICE.id]["credits"] = 100_000
    change(turn_budget_usd=40, turn_limit=350)
    model.script(reply(say("Hello.")), reply(say("Hello.")), reply(say("Hello.")))
    message(client, film["id"], "Hi")
    assert (caps[-1], model.options[-1].max_turns) == (pytest.approx(40 / 1.2), 350)
    assert model.options[-1].max_budget_usd is None, "the loop holds the cap itself, and the program is told nothing of money"
    with_config(studio, turn_budget_max_usd=20.0, turn_limit_max=100, turn_budget_usd=30.0, turn_limit=500)
    assert (mine()["turn_budget_usd"], mine()["turn_limit"], mine()["own"]) == (20.0, 100, {"turn_budget_usd": 40, "turn_limit": 350}), (
        "a setting made before the ceiling came down runs at the ceiling"
    )
    assert mine("bob-token")["default"] == {"turn_budget_usd": 20.0, "turn_limit": 100} and mine("bob-token")["turn_limit"] == 100
    message(client, film["id"], "Hi")
    assert (caps[-1], model.options[-1].max_turns) == (pytest.approx(20 / 1.2), 100)
    store.profiles[ALICE.id].update(turn_budget_usd=None, turn_limit=None)
    with_config(studio, turn_budget_max_usd=100.0, turn_limit_max=1000, turn_budget_usd=15.0, turn_limit=200)
    message(client, film["id"], "Hi")
    assert (caps[-1], model.options[-1].max_turns) == (pytest.approx(15 / 1.2), 200), (
        "an account that set none runs on the default"
    )

    # A turn that reaches one says which and how much, and that it is the person's to change
    wrong = lambda: [
        {key: value for key, value in e["data"].items() if key != "progress"}
        for e in events(client, film["id"])["events"]
        if e["kind"] == "error"
    ]
    change(turn_limit=2)
    model.script(reply(use("library_list")), reply(use("library_list")), reply(say("never")))
    message(client, film["id"], "Loop")
    assert wrong()[-1] == {
        "message": "This turn reached your limit of 2 steps and stopped. You can change the limit in your settings. Send a message to go on.",
        "limit": "steps",
    }
    model.steps.clear()
    change(turn_limit=None, turn_budget_usd=0.0015)
    model.script(reply(use("library_list")), reply(use("library_list")), reply(say("never")))
    message(client, film["id"], "Spend")
    assert wrong()[-1] == {
        "message": "This turn reached your spending limit of $0.0015 and stopped. You can change the limit in your settings. Send a message to go on.",
        "limit": "budget",
    }
    assert len(wrong()) == 2 and kinds(client, film["id"])[-3:] == ["error", "usage", "turn_end"]
    model.steps.clear()

    for none in ({"turn_budget_usd": 0}, {"turn_limit_max": 0}):
        with pytest.raises(ValueError, match="positive"):
            config(**none)


def test_a_session_starts_in_the_users_own_workspace_and_hands_back_a_link(world):
    client, _, _, launcher = world
    session = client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu", "region": "eu"}).json()["session"]
    assert session["status"] == "starting" and "sandbox_id" not in session and session["queue_position"] is None
    started, tier, region = launcher.started[0]
    assert started["user_id"] == ALICE.id and tier["id"] == "cpu"
    assert region is None, "a region is pinned only where the deployment turned pinning on"
    listed = client.get("/v1/sessions", headers=auth("alice-token")).json()["sessions"]
    assert [s["status"] for s in listed] == ["running"]
    link = client.post(f"/v1/sessions/{session['id']}/link", headers=auth("alice-token")).json()["url"]
    assert link.startswith("https://sb-1.")


def test_what_is_not_on_offer_is_refused(world):
    client = world[0]
    post = lambda body: client.post("/v1/sessions", headers=auth("alice-token"), json=body).status_code
    assert post({"app": "effectcraft", "tier": "cpu"}) == 400, "an app that is announced, not offered"
    assert post({"app": "godot", "tier": "cpu"}) == 400, "an app that is coming soon"
    assert post({"app": "blender", "tier": "nope"}) == 400
    assert post({"app": "blender", "tier": "cpu", "region": "mars"}) == 400
    assert post({"app": "blender", "tier": "a10"}) == 409, "a tier the deployment has not switched on"


def test_an_account_runs_machines_while_its_credits_cover_a_first_minute_of_every_one(world):
    client, sessions, store = world[0], world[1], world[2]
    body = {"app": "blender", "tier": "cpu"}
    first = client.post("/v1/sessions", headers=auth("alice-token"), json=body)
    second = client.post("/v1/sessions", headers=auth("alice-token"), json=body)
    assert (first.status_code, second.status_code) == (200, 200), "a second machine starts beside the first"
    per_minute = sessions.minute_credits("cpu")
    store.profiles[ALICE.id]["credits"] = 2 * per_minute
    short = client.post("/v1/sessions", headers=auth("alice-token"), json=body)
    assert short.status_code == 402 and "machines already open" in short.json()["detail"], short.text
    store.profiles[ALICE.id].update(credits=100 * per_minute, max_sessions=2)
    capped = client.post("/v1/sessions", headers=auth("alice-token"), json=body)
    assert capped.status_code == 409 and "limited to 2 machines" in capped.json()["detail"], "an operator's cap still holds"


def test_another_users_session_does_not_exist_for_this_one(world):
    client = world[0]
    session = client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["session"]
    assert client.get("/v1/sessions", headers=auth("bob-token")).json()["sessions"] == []
    assert client.post(f"/v1/sessions/{session['id']}/link", headers=auth("bob-token")).status_code == 404
    assert client.delete(f"/v1/sessions/{session['id']}", headers=auth("bob-token")).status_code == 404


def test_an_id_that_is_not_one_is_a_missing_session_not_a_filter(world):
    client = world[0]
    for strange in ("nope", "1,user_id.eq.x", "(select 1)"):
        assert client.post(f"/v1/sessions/{strange}/link", headers=auth("alice-token")).status_code == 404
        assert client.delete(f"/v1/api-keys/{strange}", headers=auth("alice-token")).status_code == 204


def test_stopping_ends_the_sandbox_and_the_session(world):
    client, _, _, launcher = world
    session = client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["session"]
    client.delete(f"/v1/sessions/{session['id']}", headers=auth("alice-token"))
    assert launcher.stopped == ["sb-1"]
    ended = client.get("/v1/sessions", headers=auth("alice-token")).json()["sessions"][0]
    assert ended["status"] == "ended" and ended["end_reason"] == "stopped"
    assert client.post(f"/v1/sessions/{session['id']}/link", headers=auth("alice-token")).status_code == 409


def test_a_start_at_no_credits_is_refused_with_the_way_on_the_persons_plan_gives(world):
    client, _, store, launcher = world
    client.get("/v1/me", headers=auth("alice-token"))
    store.profiles[ALICE.id]["credits"] = 0
    start = lambda: client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    refused = start()
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Choose a plan to start a session."
    store.profiles[ALICE.id].update(plan="plus", plan_status="active")
    week_spent(store, ALICE, "plus")
    refused = start()
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Top up to start a session."
    assert not launcher.started


def test_a_start_modal_refuses_fails_the_session_with_the_reason(world):
    client, _, _, launcher = world
    launcher.fail_start = True
    client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "t4"})
    failed = client.get("/v1/sessions", headers=auth("alice-token")).json()["sessions"][0]
    assert failed["status"] == "failed" and "payment method" in failed["end_reason"]


def test_sessions_past_capacity_queue_and_start_when_there_is_room(world):
    client, sessions, _, launcher = world
    object.__setattr__(sessions.config, "capacity", 1)
    first = client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["session"]
    queued = client.post("/v1/sessions", headers=auth("bob-token"), json={"app": "blender", "tier": "cpu"}).json()["session"]
    assert queued["status"] == "queued" and queued["queue_position"] == 1 and len(launcher.started) == 1
    launcher.exits["sb-1"] = 0
    assert sessions.reconcile() == {"ended": 1, "out_of_credits": 0, "failed": 0, "started": 1, "restarted": 0, "guest_purged": 0, "orphans_forgotten": 0}
    statuses = {s["id"]: s["status"] for u in ("alice-token", "bob-token") for s in client.get("/v1/sessions", headers=auth(u)).json()["sessions"]}
    assert statuses == {first["id"]: "ended", queued["id"]: "running"}


def test_the_reconciler_names_how_a_sandbox_ended(world):
    client, sessions, store, launcher = world
    client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    client.post("/v1/sessions", headers=auth("bob-token"), json={"app": "blender", "tier": "cpu"})
    launcher.exits.update({"sb-1": 143, "sb-2": 137})
    assert sessions.reconcile() == {"ended": 1, "out_of_credits": 0, "failed": 1, "started": 0, "restarted": 0, "guest_purged": 0, "orphans_forgotten": 0}
    reasons = sorted(s["end_reason"] for s in store.sessions.values())
    assert reasons == ["crashed (exit 137)", "stopped"]


def project_engine(client: TestClient, app: str = "blender", tier: str = "cpu", token: str = "alice-token") -> tuple[dict[str, Any], dict[str, Any]]:
    """A project of the person's, and an engine running in it."""
    project = new_project(client, token)
    response = client.post(f"/v1/projects/{project['id']}/engines", headers=auth(token), json={"app": app, "tier": tier})
    assert response.status_code == 200, response.text
    started = response.json()["engine"]
    listed = client.get(f"/v1/projects/{project['id']}/engines", headers=auth(token)).json()["engines"]
    engine = next(listed_engine for listed_engine in listed if listed_engine["id"] == started["id"])
    assert engine["status"] == "running", engine
    return project, engine


def seconds_from_now(moment: str) -> float:
    """How far a time the API gave is from now, in seconds."""
    return (datetime.fromisoformat(moment) - datetime.now(timezone.utc)).total_seconds()


def test_an_engines_clock_says_when_it_stops_unused_and_reading_it_is_not_use(world):
    client, _, _, launcher = world
    project, engine = project_engine(client)
    route = f"/v1/projects/{project['id']}/engines/{engine['id']}/clock"
    launcher.commands.clear()
    launcher.links.clear()
    launcher.clocks["sb-1"] = {"idle_seconds": 500, "idle_timeout": 600, "lifetime_left": 3600}
    clock = client.get(route, headers=auth("alice-token")).json()["clock"]
    assert 95 <= seconds_from_now(clock["idle_stop_at"]) <= 100, "what is left of the idle timeout"
    assert 3595 <= seconds_from_now(clock["limit_at"]) <= 3600, "the machine's own count to its time limit"
    assert launcher.commands == [] and launcher.links == [], "nothing that counts as use reached the machine"
    launcher.clocks["sb-1"] = {"idle_seconds": 900, "idle_timeout": 600, "lifetime_left": None}
    clock = client.get(route, headers=auth("alice-token")).json()["clock"]
    assert seconds_from_now(clock["idle_stop_at"]) <= 0, "a machine past its timeout stops now, not in the past"
    assert clock["limit_at"] == engine["limit_at"], "without the machine's count, eight hours from when it came up"
    assert datetime.fromisoformat(engine["limit_at"]) - datetime.fromisoformat(engine["started_at"]) == timedelta(hours=8)
    launcher.clocks["sb-1"] = {"idle_seconds": 30, "idle_timeout": 0, "lifetime_left": None}
    assert client.get(route, headers=auth("alice-token")).json()["clock"]["idle_stop_at"] is None, "it never idles out"
    del launcher.clocks["sb-1"]
    assert client.get(route, headers=auth("alice-token")).json()["clock"]["idle_stop_at"] is None, "a machine that cannot say"


def test_keeping_an_engine_counts_as_use_of_its_machine_and_returns_its_clock_after(world):
    client, _, _, launcher = world
    project, engine = project_engine(client)
    launcher.clocks["sb-1"] = {"idle_seconds": 0, "idle_timeout": 600, "lifetime_left": 20000}
    response = client.post(f"/v1/projects/{project['id']}/engines/{engine['id']}/keep", headers=auth("alice-token"))
    assert response.status_code == 200, response.text
    assert launcher.commands == [("sb-1", "true")], "a command run through the session's runner is use of it"
    assert 595 <= seconds_from_now(response.json()["clock"]["idle_stop_at"]) <= 600


def test_the_clock_and_keep_refuse_another_persons_engine_and_one_that_is_not_running(world):
    client, _, _, launcher = world
    project, engine = project_engine(client)
    base = f"/v1/projects/{project['id']}/engines/{engine['id']}"
    assert client.get(f"{base}/clock", headers=auth("bob-token")).status_code == 404
    assert client.post(f"{base}/keep", headers=auth("bob-token")).status_code == 404
    other = new_project(client)
    assert client.get(f"/v1/projects/{other['id']}/engines/{engine['id']}/clock", headers=auth("alice-token")).status_code == 404
    client.delete(f"/v1/sessions/{engine['id']}", headers=auth("alice-token"))
    assert client.get(f"{base}/clock", headers=auth("alice-token")).status_code == 409
    assert client.post(f"{base}/keep", headers=auth("alice-token")).status_code == 409
    assert launcher.commands == [], "nothing ran on a machine that is not the person's or not running"


@pytest.mark.parametrize("status", [75, 124])
def test_an_engine_at_its_time_limit_ends_as_such_and_starts_again_in_its_project(world, status):
    client, sessions, store, launcher = world
    project, engine = project_engine(client, app="blender", tier="t4")
    launcher.exits["sb-1"] = status
    assert sessions.reconcile() == {"ended": 1, "out_of_credits": 0, "failed": 0, "started": 0, "restarted": 1, "guest_purged": 0, "orphans_forgotten": 0}
    assert store.sessions[engine["id"]]["status"] == "ended" and store.sessions[engine["id"]]["end_reason"] == "time limit"
    engines = client.get(f"/v1/projects/{project['id']}/engines", headers=auth("alice-token")).json()["engines"]
    successor = next(listed for listed in engines if listed["id"] != engine["id"])
    assert (successor["app"], successor["tier"], successor["region"], successor["status"]) == ("blender", "t4", "auto", "running")
    assert successor["project_id"] == project["id"] and len(launcher.started) == 2
    logged = [event for event in events(client, project["id"])["events"] if event["kind"] == "engine"]
    assert [event["data"]["engine"]["id"] for event in logged] == [successor["id"]], "the page learns of the new engine"


def test_an_engine_at_its_time_limit_is_not_started_again_without_the_credits_and_the_log_says_why(world):
    client, sessions, store, launcher = world
    project, engine = project_engine(client, app="blender", tier="t4")
    store.profiles[ALICE.id]["credits"] = 1
    launcher.exits["sb-1"] = 75
    assert sessions.reconcile()["restarted"] == 0
    assert store.sessions[engine["id"]]["end_reason"] == "time limit" and len(launcher.started) == 1
    said = [event["data"]["message"] for event in events(client, project["id"])["events"] if event["kind"] == "error"]
    assert len(said) == 1 and "8-hour limit" in said[0] and "work is kept" in said[0] and "credits" in said[0]


def test_a_session_out_of_credits_is_stopped(world):
    client, sessions, store, launcher = world
    client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    store.profiles[ALICE.id]["credits"] = 0
    assert sessions.reconcile()["out_of_credits"] == 1
    assert launcher.stopped == ["sb-1"]
    assert next(iter(store.sessions.values()))["end_reason"] == "out of credits"


def test_a_charge_is_its_cost_plus_its_items_margin(world):
    client, sessions, store, _ = world
    film = new_project(client)
    start = client.get("/v1/me", headers=auth("alice-token")).json()["credits"]
    left = sessions.charge(ALICE.id, "agent", 0.0123, project_id=film["id"], reference="turn-1")
    assert left == round(start - 1.476, 3), "a cent and a quarter of the model, plus the agent's 20%, is a fraction of a credit"
    assert client.get("/v1/me", headers=auth("alice-token")).json()["credits"] == left, "and the account reads it to the fraction"
    (row,) = store.tables["credit_ledger"].values()
    assert (row["delta"], row["reason"], row["cost_usd"], row["project_id"]) == (-1.476, "agent", 0.0123, film["id"])
    assert sessions.charge(ALICE.id, "images", 0.1) == round(left - 14, 3), "a picture is charged at the images' 40%"
    assert sessions.charge(ALICE.id, "agent", 0.0123, reference="turn-1") == round(left - 14, 3), "a reference is charged once"
    assert sessions.charge(ALICE.id, "videos", 0) is None and sessions.charge(ALICE.id, "videos", -1) is None
    assert len(store.tables["credit_ledger"]) == 2, "and a cost that is not positive charges nothing"


def test_an_api_key_is_shown_once_stored_hashed_and_dies_when_revoked(world):
    client, _, store, _ = world
    made = client.post("/v1/api-keys", headers=auth("alice-token"), json={"name": "laptop"}).json()
    secret = made["secret"]
    assert secret.startswith("moody_") and made["key"]["prefix"] == secret[:12] and "key_hash" not in made["key"]
    assert list(store.keys) == [hash_key(secret)], "only the hash is stored"
    assert client.get("/v1/me", headers=auth(secret)).json()["id"] == ALICE.id
    assert client.get("/v1/api-keys", headers=auth("bob-token")).json()["keys"] == []
    assert client.delete(f"/v1/api-keys/{made['key']['id']}", headers=auth("bob-token")).status_code == 204
    assert client.get("/v1/me", headers=auth(secret)).status_code == 200, "another user cannot revoke it"
    assert client.delete(f"/v1/api-keys/{made['key']['id']}", headers=auth("alice-token")).status_code == 204
    assert client.get("/v1/me", headers=auth(secret)).status_code == 401


# Billing: plans and top-ups through Stripe, stood in for by `scripted_stripe.py` behind a real `billing.Stripe`


@pytest.fixture
def paying() -> SimpleNamespace:
    """A deployment that takes payments, with Stripe scripted, and the app's address for what Checkout returns to."""
    store, launcher, jobs, stripe = FakeStore(), FakeLauncher(), InlineJobs(), ScriptedStripe()
    settings = config(stripe_key=STRIPE_KEY, stripe_webhook_secret=WEBHOOK_SECRET)
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, stripe=billing.Stripe(STRIPE_KEY, transport=stripe.transport))
    jobs.sessions = sessions
    with TestClient(create_app(sessions, settings, CATALOG)) as client:
        yield SimpleNamespace(client=client, sessions=sessions, store=store, stripe=stripe)


def deliver(paying: SimpleNamespace, kind: str, found: dict[str, Any], secret: str = WEBHOOK_SECRET, stamp: int | None = None) -> int:
    """Stripe's webhook delivery of an event reporting an object, signed with a secret at a time; its status."""
    payload = ScriptedStripe.event(kind, found)
    headers = {"Stripe-Signature": ScriptedStripe.signature(payload, secret, stamp)}
    return paying.client.post("/v1/billing/webhook", content=payload, headers=headers).status_code


def subscribe(paying: SimpleNamespace, plan: str, token: str = "alice-token") -> dict[str, Any]:
    """Check out a plan, pay it on Stripe's page, and come back to the app: what the account then is."""
    assert paying.client.post("/v1/billing/checkout", headers=auth(token), json={"plan": plan}).status_code == 200
    checkout = paying.stripe.pay(list(paying.stripe.checkouts)[-1])
    synced = paying.client.post("/v1/billing/sync", headers=auth(token), json={"session_id": checkout["id"]})
    assert synced.status_code == 200, synced.text
    return synced.json()


def credits(paying: SimpleNamespace, user: User = ALICE) -> float:
    return paying.store.profiles[user.id]["credits"]


def week_of(plan: str) -> int:
    """The credits a week of a catalog plan's version 1, which a book with no plans table sells."""
    return int(CATALOG.plans[plan]["week_credits"])


def week_spent(store: FakeStore, user: User, plan: str, leave: float = 0.0) -> None:
    """Spend this week's allowance of an account on `plan` down to `leave`, as charges drawn from it would."""
    taken = week_of(plan) - leave
    store.insert("credit_ledger", {"user_id": user.id, "delta": 0, "allowance": taken, "reason": "agent"})


def a_week_passes(store: FakeStore) -> None:
    """Seven days go by: every ledger row is a week older, so the week it was charged in is over."""
    for row in store.tables["credit_ledger"].values():
        row["created_at"] = (datetime.fromisoformat(row["created_at"]) - timedelta(days=7)).isoformat()


def test_every_billing_route_answers_503_until_payments_are_configured(world):
    client = world[0]
    for path, body in (("checkout", {"plan": "plus"}), ("checkout", {"pack": "pack-10"}), ("change", {"plan": "ultra"}),
                       ("portal", None), ("sync", {})):
        assert client.post(f"/v1/billing/{path}", headers=auth("alice-token"), json=body).status_code == 503, path
    payload = ScriptedStripe.event("invoice.paid", {"id": "in_1"})
    assert client.post("/v1/billing/webhook", content=payload,
                       headers={"Stripe-Signature": ScriptedStripe.signature(payload)}).status_code == 503


def test_a_plan_checkout_opens_stripe_in_subscription_mode_on_the_plans_price_and_returns_with_the_checkout(paying):
    me = paying.client.get("/v1/me", headers=auth("alice-token")).json()
    assert me["plan"] is None, "an account starts with no plan"
    for body in ({}, {"plan": "plus", "pack": "pack-10"}, {"plan": "gold"}):
        assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json=body).status_code == 400
    opened = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"})
    assert opened.status_code == 200, opened.text
    (checkout,) = paying.stripe.checkouts.values()
    assert opened.json()["url"] == checkout["url"]
    sent, plan = checkout["sent"], CATALOG.plans["plus"]
    price = paying.stripe.prices[sent["line_items[0][price]"]]
    assert checkout["mode"] == "subscription" and sent["line_items[0][quantity]"] == "1"
    assert price["metadata"]["plan"] == "plus" and price["unit_amount"] == plan["usd"] * 100 and price["recurring"]["interval"] == "month"
    assert str(plan["usd"] * 100) in price["lookup_key"] and "plus" in price["lookup_key"]
    assert checkout["success_url"] == f"{SITE}/app/?billing=plan&session_id={{CHECKOUT_SESSION_ID}}"
    assert checkout["cancel_url"] == f"{SITE}/app/?settings=billing"
    assert checkout["client_reference_id"] == ALICE.id and sent["subscription_data[metadata][user_id]"] == ALICE.id
    customer = paying.stripe.customers[checkout["customer"]]
    assert customer["email"] == ALICE.email and "customer_email" not in sent, "the customer is made before Checkout opens"
    assert paying.store.profiles[ALICE.id]["stripe_customer"] == customer["id"]
    assert {request.headers["stripe-version"] for request in paying.stripe.requests} == {billing.STRIPE_VERSION}

    paying.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "plus"})
    assert len(paying.stripe.products) == 1 and len(paying.stripe.prices) == 1, "the plan's Product and Price are found again"


def test_each_plan_the_site_sells_gives_its_credits_by_the_week_and_the_offers_sell_exactly_those():
    raw = json.loads((Path(__file__).resolve().parent.parent / "catalog.json").read_text())
    assert raw["plans"], "the catalog sells plans"
    book = offers.read_book(FakeStore(), CATALOG)
    for plan in raw["plans"]:
        assert isinstance(plan["week_credits"], int) and plan["week_credits"] > 0, plan["id"]
        assert "credits" not in plan, "a plan has one figure for its credits, its week's"
        assert book.current(plan["id"], moment()).week_credits == plan["week_credits"], plan["id"]


def test_a_paid_plan_sets_the_plan_and_its_weekly_allowance_and_its_invoice_grants_no_credits(paying):
    paying.client.get("/v1/me", headers=auth("alice-token"))
    start = credits(paying)
    paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"})
    checkout = paying.stripe.pay(list(paying.stripe.checkouts)[-1])
    subscription = paying.stripe.subscriptions[checkout["subscription"]]
    invoice = paying.stripe.invoices[subscription["latest_invoice"]]
    # As Stripe may: the invoice first, then the checkout twice, then the person's return
    assert deliver(paying, "invoice.paid", invoice) == 200
    assert deliver(paying, "checkout.session.completed", checkout) == 200
    assert deliver(paying, "checkout.session.completed", checkout) == 200
    assert deliver(paying, "customer.subscription.created", subscription) == 200
    me = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={"session_id": checkout["id"]}).json()
    assert me["credits"] == start == credits(paying), "the plan gives a weekly allowance, not credits into the balance"
    assert not [row for row in paying.store.tables["credit_ledger"].values() if row["reason"] == "plan"]
    assert me["usage"]["plan"] == {"id": "plus", "name": "Plus"}
    assert me["usage"]["week"]["limit"] == week_of("plus") and me["usage"]["week"]["used"] == 0
    began, starts, resets = (
        datetime.fromisoformat(when)
        for when in (billing.stamp(subscription["start_date"]), me["usage"]["week"]["starts_at"], me["usage"]["week"]["resets_at"])
    )
    assert (starts - began) % timedelta(days=7) == timedelta(0), "the weeks count from when the plan began"
    assert starts <= moment() < resets == starts + timedelta(days=7)
    assert me["plan"] == {"id": "plus", "status": "active", "renews_at": billing.stamp(subscription["items"]["data"][0]["current_period_end"]),
                          "ends": False, "interval": "month", "version": 1, "credits_per_week": week_of("plus"), "change": None}
    assert paying.client.get("/v1/me", headers=auth("alice-token")).json()["plan"] == me["plan"]
    assert paying.store.profiles[ALICE.id]["stripe_customer"] == checkout["customer"]

    refused = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"})
    assert refused.status_code == 409 and refused.json()["detail"] == "You already have a plan. Change it from Billing."


def test_a_return_from_checkout_settles_the_plan_without_a_webhook(paying):
    me = subscribe(paying, "lite")
    assert me["plan"]["id"] == "lite" and me["credits"] == CATALOG.signup_credits
    assert me["usage"]["week"]["limit"] == week_of("lite")


def test_a_top_up_needs_an_active_plan_and_is_sold_on_the_accounts_customer(paying):
    refused = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-25"})
    assert refused.status_code == 409 and refused.json()["detail"] == "Choose a plan first. Top-ups come with a plan."
    assert not paying.stripe.checkouts
    subscribe(paying, "lite")
    before = credits(paying)
    opened = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-25"})
    assert opened.status_code == 200, opened.text
    checkout = list(paying.stripe.checkouts.values())[-1]
    assert checkout["mode"] == "payment" and checkout["customer"] == paying.store.profiles[ALICE.id]["stripe_customer"]
    assert checkout["success_url"] == f"{SITE}/app/?billing=topup&session_id={{CHECKOUT_SESSION_ID}}"
    assert checkout["sent"]["line_items[0][price_data][unit_amount]"] == "2500"
    paying.stripe.pay(checkout["id"])
    assert deliver(paying, "checkout.session.completed", checkout) == 200
    paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={"session_id": checkout["id"]})
    assert credits(paying) == before + CATALOG.packs["pack-25"]["credits"]


def test_a_renewal_grants_no_credits_and_keeps_the_weeks_where_they_were(paying):
    week = subscribe(paying, "plus")["usage"]["week"]
    before = credits(paying)
    subscription_id = paying.store.profiles[ALICE.id]["stripe_subscription"]
    invoice = paying.stripe.renew(subscription_id)
    assert deliver(paying, "invoice.paid", invoice) == 200 and deliver(paying, "invoice.paid", invoice) == 200
    assert deliver(paying, "customer.subscription.updated", paying.stripe.subscriptions[subscription_id]) == 200
    assert credits(paying) == before
    me = paying.client.get("/v1/me", headers=auth("alice-token")).json()
    assert me["usage"]["week"] == week, "a renewal moves no week"
    renews = me["plan"]["renews_at"]
    assert renews == billing.stamp(paying.stripe.subscriptions[subscription_id]["items"]["data"][0]["current_period_end"])


def test_an_upgrade_is_confirmed_in_the_portal_and_gives_the_new_plans_allowance_and_no_credits(paying):
    refused = paying.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "ultra"})
    assert refused.status_code == 409, "there is no plan to change yet"
    subscribe(paying, "plus")
    assert paying.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "plus"}).status_code == 400
    opened = paying.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "ultra"})
    assert opened.status_code == 200, opened.text
    session = paying.stripe.portal_sessions[-1]
    assert opened.json()["url"] == session["url"]
    sent = session["sent"]
    subscription_id = paying.store.profiles[ALICE.id]["stripe_subscription"]
    ultra = next(price for price in paying.stripe.prices.values() if price["metadata"]["plan"] == "ultra")
    assert sent["flow_data[type]"] == "subscription_update_confirm"
    assert sent["flow_data[subscription_update_confirm][subscription]"] == subscription_id
    assert sent["flow_data[subscription_update_confirm][items][0][price]"] == ultra["id"]
    assert sent["flow_data[after_completion][redirect][return_url]"] == f"{SITE}/app/?billing=changed"
    (configuration,) = paying.stripe.configurations.values()
    features = configuration["features"]
    assert session["configuration"] == configuration["id"]
    assert features["subscription_update"]["proration_behavior"] == "always_invoice"
    assert features["subscription_update"]["default_allowed_updates"] == ["price"]
    assert len(features["subscription_update"]["products"]) == len(CATALOG.plans)
    assert features["subscription_cancel"] == {"enabled": True, "mode": "at_period_end"}
    assert features["payment_method_update"]["enabled"] and features["invoice_history"]["enabled"]

    before = credits(paying)
    paying.stripe.switch(subscription_id, ultra["id"], used=0.5)
    for _ in range(2):
        me = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert me["plan"]["id"] == "ultra" and me["credits"] == before
    assert me["usage"]["plan"]["name"] == "Ultra" and me["usage"]["week"]["limit"] == week_of("ultra")

    paying.sessions.stripe = billing.Stripe(STRIPE_KEY, transport=paying.stripe.transport)
    assert paying.client.post("/v1/billing/portal", headers=auth("alice-token")).status_code == 200
    assert len(paying.stripe.configurations) == 1, "a new container finds the portal's configuration again"


def test_a_canceled_subscription_clears_the_plan_and_keeps_the_credits(paying):
    assert paying.client.post("/v1/billing/portal", headers=auth("alice-token")).status_code == 409
    subscribe(paying, "plus")
    opened = paying.client.post("/v1/billing/portal", headers=auth("alice-token"))
    assert opened.status_code == 200 and paying.stripe.portal_sessions[-1]["return_url"] == f"{SITE}/app/?settings=billing"
    held = credits(paying)
    subscription_id = paying.store.profiles[ALICE.id]["stripe_subscription"]
    paying.stripe.cancel_at_period_end(subscription_id)
    assert deliver(paying, "customer.subscription.updated", paying.stripe.subscriptions[subscription_id]) == 200
    assert paying.client.get("/v1/me", headers=auth("alice-token")).json()["plan"]["ends"] is True
    paying.stripe.end(subscription_id)
    assert deliver(paying, "customer.subscription.deleted", paying.stripe.subscriptions[subscription_id]) == 200
    me = paying.client.get("/v1/me", headers=auth("alice-token")).json()
    assert me["plan"] is None and me["credits"] == held
    assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-10"}).status_code == 409
    again = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"})
    assert again.status_code == 200 and list(paying.stripe.checkouts.values())[-1]["customer"] == paying.store.profiles[ALICE.id]["stripe_customer"]


def test_sync_refuses_a_checkout_that_is_not_the_accounts_own(paying):
    paying.client.get("/v1/me", headers=auth("bob-token"))
    paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"})
    checkout = paying.stripe.pay(list(paying.stripe.checkouts)[-1])
    for session_id in (checkout["id"], "cs_test_none", "../v1/prices"):
        taken = paying.client.post("/v1/billing/sync", headers=auth("bob-token"), json={"session_id": session_id})
        assert taken.status_code == 404, session_id
    assert credits(paying, BOB) == CATALOG.signup_credits and paying.store.profiles[BOB.id]["plan"] is None
    assert paying.store.profiles[BOB.id]["stripe_customer"] is None, "nothing of Alice's checkout was settled for Bob"


def test_a_webhook_is_settled_only_with_stripes_signature(paying):
    subscribe(paying, "lite")
    paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-10"})
    checkout = paying.stripe.pay(list(paying.stripe.checkouts)[-1])
    before, now = credits(paying), int(time.time())
    assert deliver(paying, "checkout.session.completed", checkout, secret="whsec_wrong") == 400
    assert deliver(paying, "checkout.session.completed", checkout, stamp=now - 3600) == 400, "a delivery replayed an hour later"
    assert credits(paying) == before
    payload = ScriptedStripe.event("checkout.session.completed", checkout)
    rolled = f"{ScriptedStripe.signature(payload, 'whsec_old', now)},v1={ScriptedStripe.signature(payload, stamp=now).split('v1=')[1]}"
    assert paying.client.post("/v1/billing/webhook", content=payload, headers={"Stripe-Signature": rolled}).status_code == 200
    assert deliver(paying, "checkout.session.completed", checkout) == 200
    assert credits(paying) == before + CATALOG.packs["pack-10"]["credits"]
    forged = {**checkout, "id": "cs_test_forged", "metadata": {"credits": "999999"}}
    assert deliver(paying, "checkout.session.completed", forged) == 200, "an event only names what Stripe is asked for"
    assert credits(paying) == before + CATALOG.packs["pack-10"]["credits"]


def test_no_invoice_of_a_plan_grants_credits_a_switch_renewals_or_one_paid_from_the_balance(paying):
    subscribe(paying, "ultra")
    subscription_id = paying.store.profiles[ALICE.id]["stripe_subscription"]
    lite = paying.sessions.plan_prices()["lite"]
    switched = paying.stripe.switch(subscription_id, lite["id"], used=0.1, at_once=True)
    assert deliver(paying, "invoice.paid", switched) == 200
    renewals = [paying.stripe.renew(subscription_id) for _ in range(9)]
    for invoice in renewals:
        assert deliver(paying, "invoice.paid", invoice) == 200
    me = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert renewals[-1]["amount_paid"] > 0, "a renewal the balance did not cover was paid"
    assert me["credits"] == CATALOG.signup_credits, "and still granted nothing into the balance"
    assert me["usage"]["week"]["limit"] == week_of("lite")


def test_a_switch_down_in_the_portal_waits_for_the_period_end_and_a_configuration_of_other_features_is_not_reused(paying):
    subscribe(paying, "ultra")
    prices = paying.sessions.plan_prices()
    stale = {
        "id": "bpc_stale", "object": "billing_portal.configuration", "active": True, "is_default": False,
        "metadata": {billing.PORTAL_MARK: ",".join(sorted(price["id"] for price in prices.values()))},
        "features": {"subscription_update": {"enabled": True, "proration_behavior": "always_invoice", "products": [],
                                             "schedule_at_period_end": {"conditions": []}}},
    }
    paying.stripe.configurations[stale["id"]] = stale
    assert paying.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "lite"}).status_code == 200
    session = paying.stripe.portal_sessions[-1]
    assert session["configuration"] != stale["id"], "a configuration made with other features is not Moody's"
    update = paying.stripe.configurations[session["configuration"]]["features"]["subscription_update"]
    assert update["schedule_at_period_end"]["conditions"] == [{"type": "decreasing_item_amount"}, {"type": "shortening_interval"}]

    subscription_id = paying.store.profiles[ALICE.id]["stripe_subscription"]
    before = credits(paying)
    assert paying.stripe.switch(subscription_id, prices["lite"]["id"], used=0.1) is None, "nothing is invoiced before the period ends"
    me = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert me["plan"]["id"] == "ultra" and me["credits"] == before
    renewal = paying.stripe.renew(subscription_id)
    assert renewal["amount_paid"] == prices["lite"]["unit_amount"]
    me = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert me["plan"]["id"] == "lite" and me["credits"] == before
    assert me["usage"]["week"]["limit"] == week_of("lite")


def test_a_second_plan_checkout_expires_the_first_so_one_account_pays_for_one_subscription(paying):
    for plan in ("plus", "lite"):
        opened_at = int(time.time())
        assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": plan}).status_code == 200
        latest = list(paying.stripe.checkouts.values())[-1]
        assert opened_at + 30 * 60 <= latest["expires_at"] <= int(time.time()) + 32 * 60, "a plan's checkout lasts half an hour"
    first, second = paying.stripe.checkouts.values()
    customer = paying.store.profiles[ALICE.id]["stripe_customer"]
    assert customer is not None and first["customer"] == second["customer"] == customer
    assert "customer_email" not in first["sent"] and "customer_email" not in second["sent"]
    assert paying.stripe.customers[customer]["metadata"] == {"user_id": ALICE.id}
    assert first["status"] == "expired" and second["status"] == "open"
    with pytest.raises(ValueError):
        paying.stripe.pay(first["id"])
    paying.stripe.pay(second["id"])
    assert len(paying.stripe.subscriptions) == 1 and list(paying.stripe.customers) == [customer]
    me = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={"session_id": first["id"]}).json()
    assert me["plan"]["id"] == "lite" and me["credits"] == CATALOG.signup_credits

    # Another container that read the profile before the customer was kept makes no second one, and keeps the first
    unlinked = {**paying.store.profiles[ALICE.id], "stripe_customer": None}
    assert paying.sessions.billing_customer(ALICE, unlinked) == customer and list(paying.stripe.customers) == [customer]
    paying.store.profiles[ALICE.id]["stripe_customer"] = "cus_linked_meanwhile"
    assert paying.sessions.billing_customer(ALICE, unlinked) == "cus_linked_meanwhile", "a customer the profile holds stays"


def test_a_plan_checkout_leaves_an_open_top_up_open(paying):
    subscribe(paying, "lite")
    assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-10"}).status_code == 200
    topup = list(paying.stripe.checkouts.values())[-1]
    paying.stripe.end(paying.store.profiles[ALICE.id]["stripe_subscription"])
    assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"}).status_code == 200
    assert topup["status"] == "open" and list(paying.stripe.checkouts.values())[-1]["status"] == "open"


def test_a_plan_checkout_paid_beside_another_subscription_is_settled_and_both_are_logged(paying, caplog):
    assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"}).status_code == 200
    first = list(paying.stripe.checkouts.values())[-1]
    # Another container opened its checkout before this one's was made, so neither saw the other open
    raced = paying.sessions.stripe.post("/v1/checkout/sessions", {**first["sent"], "line_items[0][price]": paying.sessions.plan_prices()["lite"]["id"]})
    held = paying.stripe.pay(first["id"])
    assert paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={"session_id": held["id"]}).status_code == 200
    second = paying.stripe.pay(raced["id"])
    caplog.set_level("WARNING", logger="service")
    assert deliver(paying, "checkout.session.completed", second) == 200
    warned = [record.getMessage() for record in caplog.records if record.levelname == "WARNING" and record.name == "service"]
    assert len(warned) == 1 and held["subscription"] in warned[0] and second["subscription"] in warned[0] and ALICE.id in warned[0]
    assert ALICE.email not in warned[0]
    assert all(one["status"] == "active" for one in paying.stripe.subscriptions.values()), "nothing is canceled"


def test_a_second_plan_checkout_is_refused_once_the_first_is_paid_even_when_the_profiles_copy_is_stale(paying):
    assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"}).status_code == 200
    checkout = paying.stripe.pay(list(paying.stripe.checkouts)[-1])
    assert paying.store.profiles[ALICE.id]["plan"] is None, "no webhook and no return reached the account"
    refused = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"})
    assert refused.status_code == 409 and refused.json()["detail"] == "You already have a plan. Change it from Billing."
    assert len(paying.stripe.checkouts) == 1 and paying.store.profiles[ALICE.id]["plan"] == "plus"

    subscription = paying.stripe.subscriptions[checkout["subscription"]]
    for status in ("incomplete", "unpaid", "past_due", "trialing"):
        subscription["status"] = status
        held = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"})
        assert held.status_code == 409, status
    subscription["status"] = "active"
    paying.stripe.end(subscription["id"])
    topup = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-10"})
    assert topup.status_code == 409, "a plan Stripe ended sells no top-up, whatever the profile last heard"
    assert paying.store.profiles[ALICE.id]["plan"] is None and len(paying.stripe.checkouts) == 1


def test_an_object_whose_customer_is_not_the_profiles_grants_nothing_and_is_logged(paying, caplog):
    subscribe(paying, "plus")
    before, held = credits(paying), paying.store.profiles[ALICE.id]["stripe_customer"]
    stray = paying.sessions.stripe.post("/v1/customers", {"email": ALICE.email})["id"]
    opened = paying.sessions.stripe.post("/v1/checkout/sessions", {
        "mode": "subscription", "success_url": SITE, "customer": stray, "client_reference_id": ALICE.id,
        "line_items[0][price]": paying.sessions.plan_prices()["lite"]["id"], "line_items[0][quantity]": "1",
        "subscription_data[metadata][user_id]": ALICE.id,
    })
    checkout = paying.stripe.pay(opened["id"])
    subscription = paying.stripe.subscriptions[checkout["subscription"]]
    caplog.set_level("WARNING", logger="service")
    for kind, found in (("invoice.paid", paying.stripe.invoices[subscription["latest_invoice"]]),
                        ("checkout.session.completed", checkout), ("customer.subscription.created", subscription)):
        assert deliver(paying, kind, found) == 200, kind
    profile = paying.store.profiles[ALICE.id]
    assert credits(paying) == before and profile["plan"] == "plus" and profile["stripe_customer"] == held
    warned = [record.getMessage() for record in caplog.records if record.levelname == "WARNING" and record.name == "service"]
    assert warned and all(stray in line and held in line and ALICE.id in line for line in warned)
    assert all(STRIPE_KEY not in line and ALICE.email not in line for line in warned)


def test_a_top_up_paid_by_a_delayed_method_is_credited_when_its_payment_clears(paying):
    subscribe(paying, "lite")
    before = credits(paying)
    assert paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"pack": "pack-10"}).status_code == 200
    checkout = paying.stripe.pay(list(paying.stripe.checkouts)[-1], delayed=True)
    assert deliver(paying, "checkout.session.completed", checkout) == 200
    paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={"session_id": checkout["id"]})
    assert credits(paying) == before, "nothing is credited before the payment clears"
    cleared = paying.stripe.payment_clears(checkout["id"])
    for _ in range(2):
        assert deliver(paying, "checkout.session.async_payment_succeeded", cleared) == 200
    assert credits(paying) == before + CATALOG.packs["pack-10"]["credits"]


def test_sync_asks_stripe_for_no_invoice_and_grants_nothing_for_renewals(paying):
    subscribe(paying, "plus")
    subscription_id = paying.store.profiles[ALICE.id]["stripe_subscription"]
    held, asked = credits(paying), len(paying.stripe.requests)
    for _ in range(3):
        assert deliver(paying, "invoice.paid", paying.stripe.renew(subscription_id)) == 200
    assert paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).status_code == 200
    assert credits(paying) == held
    assert not [r for r in paying.stripe.requests[asked:] if r.url.path.startswith(("/v1/invoices", "/v1/prices/"))]


# A plan's weekly allowance, spent before the extra credits


def usage(client: TestClient, token: str = "alice-token") -> dict[str, Any]:
    return client.get("/v1/me", headers=auth(token)).json()["usage"]


def test_a_charge_takes_the_weeks_allowance_first_then_the_extra_credits_and_the_ledger_says_which(paying):
    subscribe(paying, "lite")
    limit, extra, price = week_of("lite"), credits(paying), paying.sessions.price("agent", 3.0)
    assert 0 < limit - price < price and 2 * price - limit < extra, "the first charge fits in the week, the second spills into the extra"
    first = paying.sessions.charge(ALICE.id, "agent", 3.0, reference="first")
    week = usage(paying.client)["week"]
    assert week["used"] == price and 0 < week["percent"] < 100 and credits(paying) == extra, "the extra credits are untouched"
    second = paying.sessions.charge(ALICE.id, "agent", 3.0, reference="second")
    rows = {row["reference"]: row for row in paying.store.tables["credit_ledger"].values() if row["reference"] in ("first", "second")}
    assert (rows["first"]["allowance"], rows["first"]["delta"]) == (price, 0)
    assert rows["second"]["allowance"] == round(limit - price, 3) and rows["second"]["delta"] == -round(2 * price - limit, 3)
    assert credits(paying) == round(extra - (2 * price - limit), 3)
    assert first == round(limit - price + extra, 3) and second == credits(paying), "a charge answers what is left to spend"
    shown = usage(paying.client)
    assert shown["week"]["used"] == shown["week"]["limit"] == limit and shown["week"]["percent"] == 100
    assert shown["extra"] == {"credits": credits(paying)} and shown["plan"] == {"id": "lite", "name": "Lite"}
    assert paying.sessions.balance(ALICE.id) == credits(paying), "with the week spent, what is left is the extra credits"


def test_a_new_week_restores_the_allowance_and_none_of_the_last_weeks_is_carried_over(paying):
    subscribe(paying, "plus")
    limit, extra = week_of("plus"), credits(paying)
    paying.sessions.charge(ALICE.id, "agent", 1.0)
    assert 0 < usage(paying.client)["week"]["used"] < limit
    a_week_passes(paying.store)
    week = usage(paying.client)["week"]
    assert week["used"] == 0 and week["percent"] == 0 and week["limit"] == limit
    assert paying.sessions.balance(ALICE.id) == limit + extra, "the new week's allowance, and nothing left over from the last"


def test_a_refund_gives_back_to_the_allowance_only_within_the_week_it_was_charged_in(paying):
    subscribe(paying, "lite")
    limit, extra, price = week_of("lite"), credits(paying), paying.sessions.price("agent", 3.0)
    paying.sessions.charge(ALICE.id, "agent", 3.0, reference="kept")
    paying.sessions.charge(ALICE.id, "agent", 3.0, reference="failed")
    assert paying.sessions.refund(ALICE.id, "failed") == price and paying.sessions.refund(ALICE.id, "failed") == 0
    assert credits(paying) == extra and paying.sessions.balance(ALICE.id) == round(limit - price + extra, 3)
    a_week_passes(paying.store)
    assert paying.sessions.refund(ALICE.id, "kept") == 0, "a week gone is not given back"
    assert paying.sessions.balance(ALICE.id) == limit + extra


def test_a_plan_that_is_not_paid_up_gives_no_allowance(world):
    client, sessions, store, _ = world
    extra = client.get("/v1/me", headers=auth("alice-token")).json()["credits"]
    limit = week_of("plus")
    for status, paid_up in (("active", True), ("trialing", True), ("past_due", True), ("incomplete", False), ("unpaid", False),
                            ("canceled", False), (None, False)):
        store.profiles[ALICE.id].update(plan="plus", plan_status=status)
        shown = usage(client)
        assert (shown["plan"] is not None, shown["week"] is not None) == (paid_up, paid_up), status
        assert sessions.balance(ALICE.id) == extra + (limit if paid_up else 0), status
    store.profiles[ALICE.id].update(plan=None, plan_status=None)
    assert usage(client) == {"plan": None, "week": None, "extra": {"credits": extra}}


def test_a_machine_starts_on_the_allowance_left_and_is_refused_just_below_its_first_minute(world):
    client, sessions, store, launcher = world
    client.get("/v1/me", headers=auth("alice-token"))
    store.profiles[ALICE.id].update(credits=0, plan="plus", plan_status="active")
    first_minute = max(sessions.minute_credits("cpu"), 1)
    week_spent(store, ALICE, "plus", leave=first_minute - 0.001)
    start = lambda: client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    refused = start()
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Top up to start a session."
    store.insert("credit_ledger", {"user_id": ALICE.id, "delta": 0, "allowance": -0.001, "reason": "refund"})
    assert start().status_code != 402 and len(launcher.started) == 1, "exactly a first minute of allowance starts it"


def test_a_running_machine_goes_on_while_the_allowance_lasts_and_stops_once_it_and_the_extra_credits_are_spent(world):
    client, sessions, store, launcher = world
    client.get("/v1/me", headers=auth("alice-token"))
    store.profiles[ALICE.id].update(credits=0, plan="plus", plan_status="active")
    client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert sessions.reconcile()["out_of_credits"] == 0 and launcher.stopped == []
    week_spent(store, ALICE, "plus")
    assert sessions.reconcile()["out_of_credits"] == 1 and len(launcher.stopped) == 1


def test_a_minute_of_a_machine_is_charged_to_the_allowance_before_the_extra_credits(world):
    client, sessions, store, _ = world
    client.get("/v1/me", headers=auth("alice-token"))
    store.profiles[ALICE.id].update(plan="plus", plan_status="active")
    week_spent(store, ALICE, "plus", leave=0.1)
    client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    (session,) = store.sessions.values()
    extra = store.profiles[ALICE.id]["credits"]
    session["charged_until"] = (moment() - timedelta(minutes=1, seconds=5)).isoformat()
    left = store.rpc("moody_charge_session", p_session=session["id"], p_final=False)
    (row,) = [row for row in store.tables["credit_ledger"].values() if row["reason"] == "compute"]
    assert row["allowance"] == 0.1 and row["delta"] == -round(session["credits_per_minute"] - 0.1, 3)
    assert left == store.profiles[ALICE.id]["credits"] == round(extra - session["credits_per_minute"] + 0.1, 3)


def test_an_account_may_sync_ten_times_a_minute_and_is_told_to_wait_beyond(paying):
    for _ in range(10):
        assert paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).status_code == 200
    over = paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={})
    assert over.status_code == 429 and over.json()["detail"] == "Too many requests. Try again in a minute."
    assert paying.client.post("/v1/billing/sync", headers=auth("bob-token"), json={}).status_code == 200, "each account counts its own"
    later = time.monotonic() + 61
    paying.sessions.syncs.clock = lambda: later
    assert paying.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).status_code == 200


def test_a_stripe_answer_that_is_not_json_is_a_stripe_error_with_its_status():
    gateway = billing.Stripe(STRIPE_KEY, transport=httpx.MockTransport(lambda _: httpx.Response(502, text="<html>Bad gateway</html>")))
    with pytest.raises(billing.StripeError) as raised:
        gateway.get("/v1/prices")
    assert raised.value.status == 502


# Offers: plan versions, annual billing, promotions, and perks (`offers.py`)

# The plans the pricing migration seeds, at version 1 on the lookup keys today's Prices carry, with the credits a week the
# weekly allowance's migration gives each (the share of a month's), and its effective time
SEEDED_PLANS = (("lite", "Lite", 2000, 462), ("plus", "Plus", 10000, 2423), ("ultra", "Ultra", 20000, 5077))
SEEDED_AT = "2026-12-07T00:00:00+00:00"
# What a year of each plan costs where the tests sell one
ANNUAL = {"lite": 20000, "plus": 100000, "ultra": 200000}
# A fal endpoint a perk covers in the tests of perks, and what one call of it costs Moody
PERKED = "fal-ai/perked-image"
PERKED_USD = 0.04


def migrate(store: FakeStore, annual: dict[str, int] | None = None) -> None:
    """The rows the pricing and weekly allowance migrations seed, with the annual prices an operator set where given."""
    for sort, (plan_id, name, cents, plan_week) in enumerate(SEEDED_PLANS, start=1):
        store.insert("plans", {"id": plan_id, "name": name, "blurb": "", "featured": plan_id == "plus", "sort": sort * 10, "on_sale": True})
        store.insert("plan_versions", {
            "plan_id": plan_id, "version": 1, "monthly_cents": cents, "annual_cents": (annual or {}).get(plan_id),
            "credits": round(offers.month_credits(plan_week)), "week_credits": plan_week,
            "effective_at": SEEDED_AT, "month_lookup_key": f"moody-plan-{plan_id}-{cents}-usd-month",
            "year_lookup_key": f"moody-plan-{plan_id}-v1-year",
        })


@pytest.fixture
def offering(monkeypatch) -> SimpleNamespace:
    """A deployment that takes payments, with the admin password, its offer tables migrated and every plan sold by the year.

    Stripe's periods start an hour ago, so a scheduled change and an annual
    plan's later months are always ahead of now.
    """
    monkeypatch.setattr(scripted_stripe, "START", int(time.time()) - 3600)
    store, launcher, jobs, stripe = FakeStore(), FakeLauncher(), InlineJobs(), ScriptedStripe()
    migrate(store, ANNUAL)
    settings = config(stripe_key=STRIPE_KEY, stripe_webhook_secret=WEBHOOK_SECRET, admin_password=ADMIN_PASSWORD)
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, stripe=billing.Stripe(STRIPE_KEY, transport=stripe.transport))
    jobs.sessions = sessions
    with TestClient(create_app(sessions, settings, CATALOG)) as client:
        yield SimpleNamespace(client=client, sessions=sessions, store=store, stripe=stripe)


def join(target: SimpleNamespace, plan: str, interval: str = "month", token: str = "alice-token", **body: Any) -> dict[str, Any]:
    """Check out a plan on an interval, pay it on Stripe's page, and come back to the app: what the account then is."""
    opened = target.client.post("/v1/billing/checkout", headers=auth(token), json={"plan": plan, "interval": interval, **body})
    assert opened.status_code == 200, opened.text
    checkout = target.stripe.pay(list(target.stripe.checkouts)[-1])
    synced = target.client.post("/v1/billing/sync", headers=auth(token), json={"session_id": checkout["id"]})
    assert synced.status_code == 200, synced.text
    return synced.json()


def promote(target: SimpleNamespace, **fields: Any) -> str:
    """A promotion running now, as the operator made it: 25% off Lite's first two months unless said otherwise."""
    now = datetime.now(timezone.utc)
    row = {
        "name": "Winter", "headline": "Winter sale", "percent_off": 25, "intervals": ["month"], "months": 2, "plan_ids": ["lite"],
        "starts_at": (now - timedelta(hours=1)).isoformat(), "ends_at": (now + timedelta(days=7)).isoformat(), **fields,
    }
    made = target.store.insert("promotions", row)["id"]
    target.sessions.forget_offers()
    return made


def old_price(target: SimpleNamespace, plan_id: str) -> dict[str, Any]:
    """A plan's monthly Price as the billing before versions made it in Stripe: its Product, legacy lookup key, and plan alone."""
    _, name, cents, _ = next(seeded for seeded in SEEDED_PLANS if seeded[0] == plan_id)
    gateway = target.sessions.stripe
    gateway.post("/v1/products", {"id": f"moody-plan-{plan_id}", "name": f"Moody {name}", "metadata[plan]": plan_id})
    return gateway.post("/v1/prices", {
        "product": f"moody-plan-{plan_id}", "currency": "usd", "unit_amount": cents, "recurring[interval]": "month",
        "lookup_key": f"moody-plan-{plan_id}-{cents}-usd-month", "metadata[plan]": plan_id, "nickname": name,
    })


@pytest.mark.parametrize("database", ["unmigrated", "empty", "seeded"])
def test_todays_plans_sell_renew_upgrade_and_end_on_their_existing_prices_whatever_the_offers_database_holds(database):
    store, launcher, jobs, stripe = FakeStore(), FakeLauncher(), InlineJobs(), ScriptedStripe()
    store.unmigrated = database == "unmigrated"
    if database == "seeded":
        migrate(store)
    settings = config(stripe_key=STRIPE_KEY, stripe_webhook_secret=WEBHOOK_SECRET, admin_password=ADMIN_PASSWORD)
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, stripe=billing.Stripe(STRIPE_KEY, transport=stripe.transport))
    jobs.sessions = sessions
    with TestClient(create_app(sessions, settings, CATALOG)) as client:
        target = SimpleNamespace(client=client, sessions=sessions, store=store, stripe=stripe)
        live = {plan_id: old_price(target, plan_id) for plan_id in ("plus", "ultra")}
        me = join(target, "plus")
        assert stripe.checkouts[list(stripe.checkouts)[-1]]["sent"]["line_items[0][price]"] == live["plus"]["id"], "the Price sold today"
        assert len(stripe.prices) == 2 and len(stripe.products) == 2, "no new Price or Product"
        assert me["credits"] == CATALOG.signup_credits, "a plan's invoice grants no credits"
        assert me["plan"] | {"renews_at": None} == {"id": "plus", "status": "active", "renews_at": None, "ends": False, "interval": "month",
                                                     "version": 1, "credits_per_week": week_of("plus"), "change": None}
        weekly = database != "unmigrated"
        assert (me["usage"]["week"] or {}).get("limit") == (week_of("plus") if weekly else None), "a database without its columns keeps no week"
        subscription_id = store.profiles[ALICE.id]["stripe_subscription"]
        assert deliver(target, "invoice.paid", stripe.renew(subscription_id)) == 200
        assert credits(target) == CATALOG.signup_credits
        assert client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "ultra"}).status_code == 200
        assert stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"] == live["ultra"]["id"]
        stripe.switch(subscription_id, live["ultra"]["id"], used=0.5)
        me = client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
        assert me["plan"]["id"] == "ultra" and me["credits"] == CATALOG.signup_credits
        assert (me["usage"]["week"] or {}).get("limit") == (week_of("ultra") if weekly else None)
        stripe.end(subscription_id)
        assert deliver(target, "customer.subscription.deleted", stripe.subscriptions[subscription_id]) == 200
        ended = client.get("/v1/me", headers=auth("alice-token")).json()
        assert ended["plan"] is None and ended["credits"] == me["credits"] and ended["perks"] == [] and ended["usage"]["week"] is None
        offered = client.get("/v1/offers").json()
        assert [(plan["id"], plan["prices"]["month"]["list_cents"], plan["prices"]["year"], plan["credits_per_week"]) for plan in offered["plans"]] == [
            (plan_id, cents, None, plan_week) for plan_id, _, cents, plan_week in SEEDED_PLANS
        ]
        assert offered["default_interval"] == "month" and offered["banner"] is None
        if database == "unmigrated":
            assert all("plan_version" not in profile and "week_credits" not in profile for profile in store.profiles.values()), (
                "no column the database lacks is written"
            )
            refused = client.post("/v1/admin/promotions", headers=admin_auth(), json={
                "name": "Winter", "headline": "Winter", "percent_off": 10, "intervals": ["year"],
                "starts_at": datetime.now(timezone.utc).isoformat(), "ends_at": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()})
            assert refused.status_code == 503 and refused.json()["error"] == offers.NOT_MIGRATED
        else:
            assert store.profiles[ALICE.id]["plan_version"] is None and store.profiles[ALICE.id]["plan_interval"] is None


def test_a_subscriber_from_before_versions_renews_at_version_one_once_the_migration_has_run(offering):
    offering.client.get("/v1/me", headers=auth("alice-token"))
    price = old_price(offering, "plus")
    customer = offering.sessions.stripe.post("/v1/customers", {"metadata[user_id]": ALICE.id})["id"]
    checkout = offering.sessions.stripe.post("/v1/checkout/sessions", {
        "mode": "subscription", "customer": customer, "success_url": f"{SITE}/app/", "line_items[0][price]": price["id"],
        "line_items[0][quantity]": "1", "client_reference_id": ALICE.id, "subscription_data[metadata][user_id]": ALICE.id,
    })
    offering.stripe.pay(checkout["id"])
    subscription_id = offering.stripe.checkouts[checkout["id"]]["subscription"]
    # The profile as the billing before versions left it: a plan, and none of the migration's columns set
    offering.store.profiles[ALICE.id].update(plan="plus", plan_status="active", stripe_customer=customer, stripe_subscription=subscription_id)
    before = credits(offering)
    assert deliver(offering, "invoice.paid", offering.stripe.renew(subscription_id)) == 200
    assert deliver(offering, "customer.subscription.updated", offering.stripe.subscriptions[subscription_id]) == 200
    assert credits(offering) == before, "the renewal grants nothing into the balance"
    me = offering.client.get("/v1/me", headers=auth("alice-token")).json()
    assert (me["plan"]["id"], me["plan"]["version"], me["plan"]["interval"]) == ("plus", 1, "month")
    assert me["usage"]["week"]["limit"] == week_of("plus"), "version 1's credits a week"


def test_anonymous_offers_are_publicly_cacheable_and_an_accounts_offers_are_not_stored(offering):
    anonymous = offering.client.get("/v1/offers")
    assert anonymous.status_code == 200 and anonymous.headers["cache-control"] == "public, max-age=15"
    assert anonymous.json()["default_interval"] == "month", "the toggle opens on monthly unless the operator chooses the year"
    assert "account" not in anonymous.json() and all("current" not in plan for plan in anonymous.json()["plans"])
    mine = offering.client.get("/v1/offers", headers=auth("alice-token"))
    assert mine.status_code == 200 and mine.headers["cache-control"] == "private, no-store"
    assert mine.json()["account"] == {"plan": None, "interval": None, "version": None, "new_subscriber": True, "perks": []}
    assert offering.client.get("/v1/offers", headers=auth("nobody")).status_code == 401, "a bad bearer is refused, not read as anonymous"


def test_offers_with_a_bearer_say_when_a_switch_takes_effect(offering):
    join(offering, "plus")
    plans = {plan["id"]: plan["prices"] for plan in offering.client.get("/v1/offers", headers=auth("alice-token")).json()["plans"]}
    timing = {(plan_id, interval): (price["current"], price["switch"]) for plan_id, prices in plans.items() for interval, price in prices.items()}
    assert timing == {
        ("lite", "month"): (False, "period_end"), ("lite", "year"): (False, "period_end"),
        ("plus", "month"): (True, None), ("plus", "year"): (False, "period_end"),
        ("ultra", "month"): (False, "now"), ("ultra", "year"): (False, "now"),
    }, "a switch costing less a year, or to a shorter interval, waits for the period's end"


def test_a_checkout_attaches_the_running_promotions_coupon_chosen_by_the_server(offering):
    promotion = promote(offering)
    opened = offering.client.post("/v1/billing/checkout", headers=auth("alice-token"),
                                  json={"plan": "lite", "interval": "month", "version": 1, "promotion": promotion})
    assert opened.status_code == 200, opened.text
    sent = list(offering.stripe.checkouts.values())[-1]["sent"]
    coupon = offering.stripe.coupons[sent["discounts[0][coupon]"]]
    assert coupon["id"] == billing.coupon_id(promotion, "month", 1) and coupon["percent_off"] == 25
    assert (coupon["duration"], coupon["duration_in_months"], coupon["applies_to"]["products"]) == ("repeating", 2, ["moody-plan-lite"])
    assert coupon["metadata"] == {"moody_promotion": promotion, "interval": "month"}
    assert sent["metadata[promotion]"] == sent["subscription_data[metadata][promotion]"] == promotion
    assert (sent["metadata[plan_version]"], sent["metadata[interval]"]) == ("1", "month")
    assert offering.store.tables["promotion_coupons"][coupon["id"]]["promotion_id"] == promotion
    left_out = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "lite"})
    assert left_out.status_code == 200 and list(offering.stripe.checkouts.values())[-1]["sent"]["discounts[0][coupon]"] == coupon["id"], (
        "a page that names no promotion gets the one that applies"
    )
    assert len(offering.stripe.coupons) == 1, "the recorded Coupon is used again"


def test_a_raised_version_and_an_introductory_promotion_made_now_sell_together_at_the_new_price_with_its_credits(offering):
    client = offering.client
    raised = client.post("/v1/admin/plans/lite/versions", headers=admin_auth(), json={"monthly_cents": 2500, "week_credits": 508})
    assert raised.status_code == 200, raised.text
    now = datetime.now(timezone.utc)
    made = client.post("/v1/admin/promotions", headers=admin_auth(), json={
        "name": "Introductory", "headline": "Introductory price", "percent_off": 20, "intervals": ["month"], "months": 3,
        "plan_ids": ["lite"], "starts_at": now.isoformat(), "ends_at": (now + timedelta(days=30)).isoformat(),
    })
    assert made.status_code == 200, made.text
    promotion = made.json()["id"]
    lite = next(plan for plan in client.get("/v1/offers").json()["plans"] if plan["id"] == "lite")
    month = lite["prices"]["month"]
    assert (lite["version"], lite["credits_per_week"], month["display_per_month_cents"]) == (2, 508, 2000)
    assert month["compare_at"] == {"cents": 2500, "kind": "regular_price"} and month["then"]["cents"] == 2500
    assert month["promotion"]["reference_cents"] == 2500
    me = join(offering, "lite", version=2, promotion=promotion)
    sent = list(offering.stripe.checkouts.values())[-1]["sent"]
    price = offering.stripe.prices[sent["line_items[0][price]"]]
    assert (price["lookup_key"], price["unit_amount"]) == ("moody-plan-lite-v2-month", 2500)
    coupon = offering.stripe.coupons[sent["discounts[0][coupon]"]]
    assert (coupon["percent_off"], coupon["duration"], coupon["duration_in_months"]) == (20, "repeating", 3)
    assert (me["plan"]["version"], me["credits"], me["usage"]["week"]["limit"]) == (2, CATALOG.signup_credits, 508)
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    renewals = [offering.stripe.renew(subscription_id) for _ in range(3)]
    for invoice in renewals:
        assert deliver(offering, "invoice.paid", invoice) == 200
    first = offering.stripe.invoices[renewals[0]["id"]]
    assert [one["amount_paid"] for one in (first, *renewals[1:])] == [2000, 2000, 2500], "three discounted months, then the regular price"
    assert credits(offering) == CATALOG.signup_credits, "no invoice grants credits, promoted or not"
    assert usage(offering.client)["week"]["limit"] == 508, "version 2's full allowance, before and after the promotion's months"


def test_a_checkout_naming_an_old_version_or_an_ended_promotion_is_refused_412_and_opens_nothing(offering):
    promotion = promote(offering)
    for body in ({"plan": "lite", "version": 2}, {"plan": "lite", "promotion": None}, {"plan": "lite", "promotion": str(uuid.uuid4())}):
        refused = offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json=body)
        assert refused.status_code == 412 and refused.json()["detail"] == service_module.OFFER_CHANGED, body
    offering.store.tables["promotions"][promotion]["ended_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    offering.sessions.forget_offers()
    ended = offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite", "promotion": promotion})
    assert ended.status_code == 412 and not offering.stripe.checkouts and not offering.stripe.coupons
    plain = offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite", "promotion": None})
    assert plain.status_code == 200 and "discounts[0][coupon]" not in list(offering.stripe.checkouts.values())[-1]["sent"]


def test_a_checkout_cannot_name_a_promotion_that_does_not_cover_its_plan_or_interval(offering):
    promotion = promote(offering)
    for body in ({"plan": "plus", "promotion": promotion}, {"plan": "lite", "interval": "year", "promotion": promotion}):
        refused = offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json=body)
        assert refused.status_code == 412, body
    assert not offering.stripe.checkouts and not offering.stripe.coupons


def test_a_missing_coupon_is_made_again_under_a_new_id_and_the_checkout_still_carries_the_offer(offering, caplog):
    promotion = promote(offering)
    assert offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"}).status_code == 200
    first = billing.coupon_id(promotion, "month", 1)
    offering.stripe.delete_coupon(first)
    caplog.set_level("WARNING", logger="service")
    assert offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "lite"}).status_code == 200
    second = billing.coupon_id(promotion, "month", 2)
    assert list(offering.stripe.checkouts.values())[-1]["sent"]["discounts[0][coupon]"] == second
    assert set(offering.store.tables["promotion_coupons"]) == {first, second}
    assert any(first in record.getMessage() and second in record.getMessage() for record in caplog.records if record.levelname == "WARNING")


def test_a_checkout_states_the_offer_and_requires_the_terms(offering):
    promote(offering)
    assert offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"}).status_code == 200
    sent = list(offering.stripe.checkouts.values())[-1]["sent"]
    assert sent["custom_text[submit][message]"] == (
        f"25% off your first 2 months: $15.00 a month, then $20.00 a month. Offer terms: {SITE}{offers.TERMS_URL}."
    )
    assert "consent_collection[terms_of_service]" not in sent, "Stripe refuses consent without a terms URL in its Dashboard"
    offering.sessions.config = replace(offering.sessions.config, checkout_terms=True)
    assert offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"}).status_code == 502, (
        "as Stripe refuses it before the account has a terms URL"
    )
    offering.stripe.terms_of_service = True
    assert offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"}).status_code == 200
    assert list(offering.stripe.checkouts.values())[-1]["sent"]["consent_collection[terms_of_service]"] == "required"


def test_a_promotion_is_recorded_once_per_checkout_with_its_first_discount(offering):
    promotion = promote(offering)
    join(offering, "lite")
    checkout = list(offering.stripe.checkouts.values())[-1]
    assert checkout["total_details"]["amount_discount"] == 500
    assert deliver(offering, "checkout.session.completed", checkout) == 200
    offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={"session_id": checkout["id"]})
    (redeemed,) = offering.store.tables["promotion_redemptions"].values()
    assert (redeemed["checkout"], redeemed["promotion_id"], redeemed["user_id"], redeemed["plan_id"], redeemed["plan_version"],
            redeemed["interval"], redeemed["discount_cents"]) == (checkout["id"], promotion, ALICE.id, "lite", 1, "month", 500)


def test_a_change_while_a_change_is_scheduled_opens_the_plain_portal_and_says_so(offering):
    join(offering, "ultra")
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    opened = offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "lite", "interval": "month"})
    assert opened.status_code == 200 and opened.json()["scheduled"] is False
    lite = offering.stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    assert offering.stripe.switch(subscription_id, lite, used=0.1) is None
    me = offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    end = offering.stripe.subscriptions[subscription_id]["items"]["data"][0]["current_period_end"]
    assert me["plan"]["id"] == "ultra" and me["plan"]["change"] == {"plan": "lite", "interval": "month", "at": billing.stamp(end)}
    again = offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "plus"})
    assert again.status_code == 200 and again.json() == {"url": offering.stripe.portal_sessions[-1]["url"], "scheduled": True}
    assert "flow_data[type]" not in offering.stripe.portal_sessions[-1]["sent"]
    offering.stripe.renew(subscription_id)
    me = offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert me["plan"]["id"] == "lite" and me["plan"]["change"] is None


def test_the_portal_offers_each_plans_month_and_year_prices_and_schedules_shorter_intervals_at_the_period_end(offering):
    join(offering, "plus", "year")
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    assert offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "plus", "interval": "year"}).status_code == 400
    opened = offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "plus", "interval": "month"})
    assert opened.status_code == 200
    session = offering.stripe.portal_sessions[-1]
    update = offering.stripe.configurations[session["configuration"]]["features"]["subscription_update"]
    prices = {price["lookup_key"]: price["id"] for price in offering.stripe.prices.values()}
    assert update["products"] == [
        listed
        for plan_id, _, cents, _ in SEEDED_PLANS
        for listed in (
            {"product": f"moody-plan-{plan_id}", "prices": [prices[f"moody-plan-{plan_id}-{cents}-usd-month"]]},
            {"product": f"moody-annual-{plan_id}", "prices": [prices[f"moody-plan-{plan_id}-v1-year"]]},
        )
    ], "each plan's monthly Product, and its annual one apart"
    assert update["schedule_at_period_end"]["conditions"] == [{"type": "decreasing_item_amount"}, {"type": "shortening_interval"}]
    monthly = session["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    assert offering.stripe.switch(subscription_id, monthly, used=0.2) is None, "a year to a month waits, though the month costs more a year"


def test_a_promoted_subscription_gets_the_plans_full_weekly_allowance_and_no_credits(offering):
    promote(offering)
    me = join(offering, "lite")
    first = offering.stripe.invoices[offering.stripe.subscriptions[offering.store.profiles[ALICE.id]["stripe_subscription"]]["latest_invoice"]]
    assert first["amount_paid"] == 1500 and me["credits"] == CATALOG.signup_credits and me["usage"]["week"]["limit"] == week_of("lite")
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    second, third = offering.stripe.renew(subscription_id), offering.stripe.renew(subscription_id)
    assert (second["amount_paid"], third["amount_paid"]) == (1500, 2000), "the Coupon's two months"
    for invoice in (second, third):
        assert deliver(offering, "invoice.paid", invoice) == 200
    assert credits(offering) == CATALOG.signup_credits and usage(offering.client)["week"]["limit"] == week_of("lite")


def test_the_allowance_is_the_week_credits_of_the_version_the_subscription_pays(offering):
    join(offering, "plus")
    offering.store.insert("plan_versions", {
        "plan_id": "plus", "version": 2, "monthly_cents": 12000, "annual_cents": None, "credits": 3000, "week_credits": 2800,
        "effective_at": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
        "month_lookup_key": "moody-plan-plus-v2-month", "year_lookup_key": "moody-plan-plus-v2-year",
    })
    offering.sessions.forget_offers()
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    before = credits(offering)
    assert deliver(offering, "invoice.paid", offering.stripe.renew(subscription_id)) == 200
    assert deliver(offering, "customer.subscription.updated", offering.stripe.subscriptions[subscription_id]) == 200
    alice = offering.client.get("/v1/me", headers=auth("alice-token")).json()
    assert credits(offering) == before and (alice["plan"]["version"], alice["usage"]["week"]["limit"]) == (1, week_of("plus")), (
        "a subscriber on version 1's Price keeps version 1's week"
    )
    bob = join(offering, "plus", token="bob-token")
    assert (bob["plan"]["version"], bob["plan"]["credits_per_week"], bob["usage"]["week"]["limit"], bob["credits"]) == (
        2, 2800, 2800, CATALOG.signup_credits,
    ), "the version's week_credits, never its monthly column"
    assert offering.store.profiles[BOB.id]["week_credits"] == 2800
    (second,) = [row for row in offering.store.tables["plan_versions"].values() if row["version"] == 2]
    assert second["stripe_price_month"] == offering.stripe.subscriptions[
        offering.store.profiles[BOB.id]["stripe_subscription"]]["items"]["data"][0]["price"]["id"], "the new Price is kept on its version"


def test_an_annual_subscriber_gets_the_same_weekly_allowance_and_nothing_is_scheduled(offering):
    me = join(offering, "plus", "year")
    assert me["credits"] == CATALOG.signup_credits, "a year paid grants nothing into the balance"
    assert (me["plan"]["interval"], me["plan"]["credits_per_week"], me["usage"]["week"]["limit"]) == ("year", week_of("plus"), week_of("plus"))
    assert "next_credits_at" not in me["plan"] and not offering.store.tables["plan_grants"]
    assert offering.store.profiles[ALICE.id]["plan_interval"] == "year"
    week_spent(offering.store, ALICE, "plus")
    assert usage(offering.client)["week"]["percent"] == 100
    a_week_passes(offering.store)
    assert usage(offering.client)["week"]["used"] == 0, "the year's weeks reset as a month's do"


def test_a_switch_to_a_dearer_annual_plan_raises_the_limit_at_once_and_keeps_what_the_week_used(offering):
    join(offering, "plus")
    week_spent(offering.store, ALICE, "plus", leave=423)
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    assert offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "ultra", "interval": "year"}).status_code == 200
    ultra_year = offering.stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    before = credits(offering)
    switched = offering.stripe.switch(subscription_id, ultra_year, used=0.5)
    assert switched is not None and switched["amount_paid"] == 195000
    assert deliver(offering, "invoice.paid", switched) == 200
    me = offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert (me["plan"]["id"], me["plan"]["interval"], me["credits"]) == ("ultra", "year", before)
    week = me["usage"]["week"]
    assert (week["limit"], week["used"]) == (week_of("ultra"), week_of("plus") - 423), "the new limit now, the week's use kept"


def test_a_refund_and_a_lost_dispute_move_no_credits_and_are_recorded_and_logged_for_the_operator(offering, caplog):
    join(offering, "plus", "year")
    join(offering, "plus", "year", token="bob-token")
    week_spent(offering.store, ALICE, "plus", leave=100)
    held, bobs_held = credits(offering), credits(offering, BOB)
    week = usage(offering.client)["week"]
    invoice = offering.stripe.subscriptions[offering.store.profiles[ALICE.id]["stripe_subscription"]]["latest_invoice"]
    charge = offering.stripe.refund(invoice)
    caplog.set_level("WARNING", logger="service")
    assert deliver(offering, "charge.refunded", {**charge, "payment_intent": "pi_someone_elses"}) == 200
    assert credits(offering) == held and usage(offering.client)["week"] == week, "neither the balance nor the week moves"
    assert offering.store.tables["payment_reversals"][invoice]["kind"] == "refund", "read from the charge Stripe holds, not the event"
    assert any(invoice in record.getMessage() and "no credits move" in record.getMessage()
               for record in caplog.records if record.levelname == "WARNING")
    bobs_invoice = offering.stripe.subscriptions[offering.store.profiles[BOB.id]["stripe_subscription"]]["latest_invoice"]
    bobs = offering.stripe.dispute(bobs_invoice)
    assert deliver(offering, "charge.dispute.closed", offering.stripe.close_dispute(bobs["id"], "lost")) == 200
    assert credits(offering, BOB) == bobs_held and usage(offering.client, "bob-token")["week"]["limit"] == week_of("plus")
    assert offering.store.tables["payment_reversals"][bobs_invoice]["kind"] == "dispute"
    assert not [row for row in offering.store.tables["credit_ledger"].values() if row["reason"] in ("plan", "refund")]


def test_an_annual_subscription_ended_early_ends_its_allowance_and_keeps_the_extra_credits(offering):
    join(offering, "plus", "year")
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    held = credits(offering)
    offering.stripe.end(subscription_id)
    assert deliver(offering, "customer.subscription.deleted", offering.stripe.subscriptions[subscription_id]) == 200
    me = offering.client.get("/v1/me", headers=auth("alice-token")).json()
    assert me["plan"] is None and me["usage"]["week"] is None and credits(offering) == held
    assert offering.store.profiles[ALICE.id]["week_credits"] == 0


def perk(target: SimpleNamespace, **fields: Any) -> str:
    """A perk open now, as the operator made it: three free images a day, five a week, on Plus, unless said otherwise."""
    now = datetime.now(timezone.utc)
    row = {
        "name": "Free images", "headline": "Free images on Plus", "model": "perked/image", "model_label": "Perked Image",
        "endpoints": [PERKED], "unit": "image", "plan_ids": ["plus"], "days": 7, "day_cap": 3, "period_cap": 5, "unit_usd": PERKED_USD,
        "starts_at": (now - timedelta(hours=1)).isoformat(), "ends_at": (now + timedelta(days=7)).isoformat(), **fields,
    }
    made = target.store.insert("perks", row)["id"]
    target.sessions.forget_offers()
    return made


def on_plan(target: SimpleNamespace, user: User, plan: str | None, status: str = "active") -> None:
    """An account's profile as its subscription left it."""
    target.client.get("/v1/me", headers=auth(next(token for token, who in TOKENS.items() if who == user)))
    target.store.profiles[user.id].update(plan=plan, plan_status=status if plan else None)


def generate(target: SimpleNamespace, user: User, images: float, reference: str, endpoint: str = PERKED) -> tuple[float, float | None, str | None]:
    """Charge a generation of images at `PERKED_USD` an image, as the agent's call of a fal endpoint is charged."""
    return target.sessions.charge_generation(
        user.id, "images", PERKED_USD * images, endpoint=endpoint, units={"image": images}, reference=reference,
    )


def test_a_perk_makes_a_covered_generation_free_and_records_what_it_cost_moody(offering):
    made = perk(offering)
    on_plan(offering, ALICE, "plus")
    before = credits(offering)
    assert generate(offering, ALICE, 1, "tool:t:1") == (0, before, made)
    (used,) = offering.store.tables["perk_usage"].values()
    assert (used["units"], used["cost_usd"], used["credits"], used["endpoint"]) == (1, PERKED_USD, offering.sessions.price("images", PERKED_USD), PERKED)
    assert credits(offering) == before and not offering.store.tables["credit_ledger"]
    me = offering.client.get("/v1/me", headers=auth("alice-token")).json()
    assert [(one["id"], one["used_today"], one["used_period"]) for one in me["perks"]] == [(made, 1, 1)]


def test_a_perk_stops_at_its_daily_cap_and_charges_the_rest_of_the_call_normally(offering):
    made = perk(offering)
    on_plan(offering, ALICE, "plus")
    price = offering.sessions.price("images", PERKED_USD)
    assert generate(offering, ALICE, 2, "tool:t:1")[0] == 0
    charged, _, used = generate(offering, ALICE, 2, "tool:t:2")
    assert (charged, used) == (round(price, 3), made), "one image within the day's three, one charged"
    assert generate(offering, ALICE, 1, "tool:t:3")[::2] == (round(price, 3), None)
    assert offering.sessions.perk_room(ALICE.id, PERKED) == (made, "image", 0)


def test_a_perk_stops_at_its_period_cap(offering):
    made = perk(offering, day_cap=3, period_cap=4)
    on_plan(offering, ALICE, "plus")
    generate(offering, ALICE, 3, "tool:t:1")
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    offering.store.tables["perk_claims"][(made, ALICE.id)]["started_at"] = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    for row in offering.store.tables["perk_usage"].values():
        row["created_at"] = yesterday
    charged, _, used = generate(offering, ALICE, 3, "tool:t:2")
    assert (charged, used) == (round(2 * offering.sessions.price("images", PERKED_USD), 3), made), "one more of the four, two charged"


def test_a_perk_starts_at_the_first_covered_generation_and_lasts_its_days(offering):
    made = perk(offering, days=3)
    on_plan(offering, ALICE, "plus")
    assert not offering.store.tables["perk_claims"], "nothing is claimed before it is used"
    generate(offering, ALICE, 1, "tool:t:1")
    claim = offering.store.tables["perk_claims"][(made, ALICE.id)]
    started, ends = datetime.fromisoformat(claim["started_at"]), datetime.fromisoformat(claim["ends_at"])
    assert ends - started == timedelta(days=3) and abs((datetime.now(timezone.utc) - started).total_seconds()) < 60
    claim["ends_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    assert offering.sessions.perk_room(ALICE.id, PERKED) is None
    assert generate(offering, ALICE, 1, "tool:t:2")[::2] == (offering.sessions.price("images", PERKED_USD), None)


def test_a_perk_ended_early_still_runs_for_accounts_that_claimed_it_and_claims_no_new_ones(offering):
    made = perk(offering)
    on_plan(offering, ALICE, "plus")
    on_plan(offering, BOB, "plus")
    generate(offering, ALICE, 1, "tool:t:1")
    ended = offering.client.post(f"/v1/admin/perks/{made}/end", headers=admin_auth())
    assert ended.status_code == 200 and ended.json()["state"] == "ended"
    assert generate(offering, ALICE, 1, "tool:t:2")[::2] == (0, made), "Alice's claim runs its days"
    assert generate(offering, BOB, 1, "tool:t:3")[::2] == (offering.sessions.price("images", PERKED_USD), None)
    assert (made, BOB.id) not in offering.store.tables["perk_claims"]
    assert made not in [one["id"] for one in offering.client.get("/v1/offers").json()["perks"]]


def test_a_perk_never_covers_an_account_off_its_plans_or_another_models_endpoints(offering):
    perk(offering)
    price = offering.sessions.price("images", PERKED_USD)
    on_plan(offering, BOB, "lite")
    assert generate(offering, BOB, 1, "tool:t:1")[::2] == (price, None)
    on_plan(offering, ALICE, "plus", "past_due")
    assert generate(offering, ALICE, 1, "tool:t:2")[::2] == (price, None)
    on_plan(offering, ALICE, "plus")
    assert generate(offering, ALICE, 1, "tool:t:3", endpoint="fal-ai/another-image")[::2] == (price, None)
    assert not offering.store.tables["perk_usage"] and not offering.store.tables["perk_claims"]


def test_a_perk_charge_retried_under_its_reference_is_taken_once(offering):
    made = perk(offering)
    on_plan(offering, ALICE, "plus")
    generate(offering, ALICE, 4, "tool:t:1")
    after = credits(offering)
    assert generate(offering, ALICE, 4, "tool:t:1")[0] == 0
    assert credits(offering) == after and len(offering.store.tables["perk_usage"]) == 1
    assert next(iter(offering.store.tables["perk_usage"].values()))["perk_id"] == made


def test_a_perk_call_takes_the_free_room_then_the_weeks_allowance_then_the_extra_credits(offering):
    made = perk(offering, day_cap=1, period_cap=5)
    on_plan(offering, ALICE, "plus")
    price = round(offering.sessions.price("images", PERKED_USD), 3)
    assert usage(offering.client)["week"]["limit"] == week_of("plus")
    week_spent(offering.store, ALICE, "plus", leave=2 * price)
    before = credits(offering)
    charged, _, used = generate(offering, ALICE, 4, "tool:t:1")
    assert (charged, used) == (round(3 * price, 3), made), "one image free, three paid for"
    (free,) = offering.store.tables["perk_usage"].values()
    assert free["units"] == 1
    (row,) = [row for row in offering.store.tables["credit_ledger"].values() if row["reference"] == "tool:t:1"]
    assert (row["allowance"], row["delta"]) == (round(2 * price, 3), -price), "the week's two, then one from the extra credits"
    week = usage(offering.client)["week"]
    assert (week["used"], week["percent"]) == (week_of("plus"), 100), "the week's two images and none for the free one"
    assert credits(offering) == round(before - price, 3)


def test_a_covered_generation_runs_at_no_balance_while_the_perk_has_room(studio, fal_catalog):
    client, model, store = studio.client, studio.model, studio.store
    migrate(store)
    bring_key(studio)
    endpoint = generation.IMAGE_MODELS["nano-banana-2"][0]
    made = perk(studio, endpoints=[endpoint], day_cap=1, period_cap=1, unit_usd=0.15)
    film = new_project(client)
    store.profiles[ALICE.id].update(plan="plus", plan_status="active", credits=0)
    week_spent(store, ALICE, "plus")
    first, second = use("generate_image", prompt="A lamp"), use("generate_image", prompt="A boat")
    model.script(reply(first), reply(second), reply(say("Done.")))
    message(client, film["id"], "Two pictures")
    covered, refused = tool_results(model.requests[1])[first["id"]], tool_results(model.requests[2])[second["id"]]
    assert not covered.get("is_error"), "the perk's room covers it at a balance of nothing"
    assert refused["is_error"] and OUT_OF_CREDITS_CALL in refused["content"], "past the room, as any call"
    covered = ended(client, film["id"])[0]
    assert covered["ok"] and covered["credits"] == 0 and covered["perk"] == made
    assert [row["endpoint"] for row in store.tables["perk_usage"].values()] == [endpoint]


def test_a_perk_on_a_model_no_preset_runs_covers_the_calls_that_name_it_and_never_the_quick_presets(studio, fal_catalog, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    seedream = generation.SEEDREAM[0]
    monkeypatch.setitem(scripted_fal.ENDPOINTS, seedream, {
        **scripted_fal.ENDPOINTS[TEXT_TO_IMAGE], "entry": ("Seedream 5.5", "text-to-image", "Pictures from words.", "active"),
    })
    migrate(store)
    bring_key(studio)
    made = perk(studio, endpoints=list(generation.SEEDREAM), day_cap=5, period_cap=5, unit_usd=0.03)
    film = new_project(client)
    store.profiles[ALICE.id].update(plan="plus", plan_status="active", credits=0)
    week_spent(store, ALICE, "plus")
    named, quick = use("generate_image", prompt="A lamp", model=seedream), use("generate_image", prompt="A lamp", model="quick")
    model.script(reply(named), reply(quick), reply(say("Done.")))
    message(client, film["id"], "A lamp on Seedream")
    told = tool_results(model.requests[-2])[named["id"]]
    assert not told.get("is_error"), told
    assert tool_results(model.requests[-1])[quick["id"]]["is_error"], "the quick preset is another model"
    assert [row["endpoint"] for row in store.tables["perk_usage"].values()] == [seedream]
    assert ended(client, film["id"])[0]["perk"] == made


def test_every_offer_admin_route_needs_the_password_and_is_never_stored(offering):
    client = offering.client
    promotion, made = promote(offering), perk(offering)
    routes = (
        ("GET", "/v1/admin/offers", None), ("POST", "/v1/admin/plans", {}), ("PATCH", "/v1/admin/plans/lite", {}),
        ("POST", "/v1/admin/plans/lite/versions", {}), ("PUT", "/v1/admin/plans/lite/versions/1/annual", {}),
        ("DELETE", "/v1/admin/plans/lite/versions/1", None), ("POST", "/v1/admin/promotions", {}),
        ("PATCH", f"/v1/admin/promotions/{promotion}", {}), ("POST", f"/v1/admin/promotions/{promotion}/end", None),
        ("POST", "/v1/admin/perks", {}), ("PATCH", f"/v1/admin/perks/{made}", {}), ("POST", f"/v1/admin/perks/{made}/end", None),
        ("PUT", "/v1/admin/offers/settings", {}), ("POST", "/v1/admin/offers/stripe", None),
    )
    for method, path, body in routes:
        for headers in ({}, admin_auth("wrong")):
            refused = client.request(method, path, headers=headers, json=body)
            assert refused.status_code == 401 and refused.headers["cache-control"] == "no-store", (method, path)
        client.get("/v1/admin/overview", headers=admin_auth())  # a right password starts the count over
    assert offering.store.tables["promotions"][promotion]["ended_at"] is None and offering.store.tables["perks"][made]["ended_at"] is None
    assert not offering.stripe.requests, "nothing reached Stripe"
    shown = client.get("/v1/admin/offers", headers=admin_auth())
    assert shown.status_code == 200 and shown.headers["cache-control"] == "no-store" and shown.json()["migrated"] is True


def test_the_offer_report_counts_redemptions_and_perk_cost_over_the_period(offering):
    model = offers.CostModel("perked/image", "Perked Image", "image", "image", PERKED_USD, 1.0, (PERKED,))
    offering.sessions._cost_models = (float("inf"), [model])
    now = datetime.now(timezone.utc)
    made = offering.client.post("/v1/admin/promotions", headers=admin_auth(), json={
        "name": "Winter", "headline": "Winter sale", "percent_off": 25, "intervals": ["month"], "months": 2, "plan_ids": ["lite"],
        "starts_at": now.isoformat(), "ends_at": (now + timedelta(days=7)).isoformat(), "accept_below_cost": True,
    })
    assert made.status_code == 200, made.text
    assert made.json()["state"] == "running" and made.json()["redemptions"] == 0
    granted = offering.client.post("/v1/admin/perks", headers=admin_auth(), json={
        "name": "Free images", "headline": "Free images on Plus", "model": model.id, "plan_ids": ["plus"], "days": 7, "day_cap": 3,
        "period_cap": 5, "starts_at": now.isoformat(), "ends_at": (now + timedelta(days=7)).isoformat(),
    })
    assert granted.status_code == 200, granted.text
    join(offering, "lite")
    on_plan(offering, BOB, "plus")
    generate(offering, BOB, 2, "tool:t:1")
    report = offering.client.get("/v1/admin/offers", headers=admin_auth(), params={"days": 7}).json()
    (promotion,) = report["promotions"]
    assert (promotion["redemptions"], promotion["discount_cents"]) == (1, 500)
    assert [coupon["interval"] for coupon in promotion["coupons"]] == ["month"]
    (shown,) = report["perks"]
    assert (shown["claims"], shown["uses"], shown["units"], shown["cost_usd"]) == (1, 1, 2, round(2 * PERKED_USD, 6))
    assert shown["credits_waived"] == round(2 * offering.sessions.price("images", PERKED_USD), 3)


def test_stripe_sync_makes_every_current_price_coupon_and_the_portal_and_reports_each(offering):
    promotion = promote(offering, intervals=["month", "year"], plan_ids=None)
    synced = offering.client.post("/v1/admin/offers/stripe", headers=admin_auth())
    assert synced.status_code == 200, synced.text
    objects = synced.json()["objects"]
    assert all(one["ok"] and one["error"] is None for one in objects)
    assert sorted((one["kind"], one["key"]) for one in objects) == sorted([
        *(("product", f"moody-plan-{plan_id}") for plan_id, _, _, _ in SEEDED_PLANS),
        *(("product", f"moody-annual-{plan_id}") for plan_id, _, _, _ in SEEDED_PLANS), ("webhook", "events"),
        *(("price", f"moody-plan-{plan_id}-{cents}-usd-month") for plan_id, _, cents, _ in SEEDED_PLANS),
        *(("price", f"moody-plan-{plan_id}-v1-year") for plan_id, _, _, _ in SEEDED_PLANS),
        ("coupon", f"{promotion}:month"), ("coupon", f"{promotion}:year"), ("portal", "configuration"),
    ])
    year = offering.stripe.coupons[billing.coupon_id(promotion, "year", 1)]
    assert year["duration"] == "once" and sorted(year["applies_to"]["products"]) == [f"moody-annual-{plan_id}" for plan_id, _, _, _ in SEEDED_PLANS]
    made = (len(offering.stripe.prices), len(offering.stripe.coupons), len(offering.stripe.configurations))
    offering.sessions.stripe = billing.Stripe(STRIPE_KEY, transport=offering.stripe.transport)
    assert offering.client.post("/v1/admin/offers/stripe", headers=admin_auth()).status_code == 200
    assert (len(offering.stripe.prices), len(offering.stripe.coupons), len(offering.stripe.configurations)) == made == (6, 2, 1), (
        "a second sync, in a new container, finds everything"
    )
    assert all(row["stripe_price_month"] and row["stripe_price_year"] for row in offering.store.tables["plan_versions"].values()), (
        "each version keeps its Prices"
    )


def test_a_monthly_promotion_never_discounts_the_annual_price_a_switch_to_the_year_moves_to(offering):
    promotion = promote(offering, percent_off=90, months=3, plan_ids=["lite"])
    join(offering, "lite", promotion=promotion)
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    assert offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "lite", "interval": "year"}).status_code == 200
    year_price = offering.stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    assert offering.stripe.prices[year_price]["product"] == "moody-annual-lite", "the annual Price is on a Product of its own"
    assert offering.stripe.switch(subscription_id, year_price, used=0.5) is None, "a cheaper year waits for the month's end"
    before = credits(offering)
    annual = offering.stripe.renew(subscription_id)
    assert deliver(offering, "invoice.paid", annual) == 200
    assert annual["amount_paid"] == ANNUAL["lite"], "the year is billed in full: the Coupon applies to monthly Products alone"
    me = offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert (me["plan"]["interval"], me["usage"]["week"]["limit"], credits(offering)) == ("year", week_of("lite"), before)


def test_an_every_plan_monthly_promotion_does_not_discount_an_immediate_switch_to_a_dearer_annual_plan(offering):
    promotion = promote(offering, percent_off=90, months=3, plan_ids=None)
    join(offering, "lite", promotion=promotion)
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    assert offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "ultra", "interval": "year"}).status_code == 200
    year_price = offering.stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    before = credits(offering)
    switched = offering.stripe.switch(subscription_id, year_price, used=0.1)
    # The unused 0.9 of Lite's month is credited at 1,800 cents less the 90% its Coupon took off it; Ultra's year is billed whole
    assert switched is not None and switched["amount_paid"] == ANNUAL["ultra"] - 180
    me = offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={}).json()
    assert (me["plan"]["id"], me["usage"]["week"]["limit"], credits(offering)) == ("ultra", week_of("ultra"), before)


def test_an_every_plan_promotion_covers_a_plan_put_on_sale_after_its_coupon_was_made(offering):
    promote(offering, plan_ids=None)
    assert offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite"}).status_code == 200
    made = offering.client.post("/v1/admin/plans", headers=admin_auth(), json={
        "id": "studio", "name": "Studio", "monthly_cents": 40000, "week_credits": 10154,
    })
    assert made.status_code == 200, made.text
    shown = next(plan for plan in offering.client.get("/v1/offers").json()["plans"] if plan["id"] == "studio")
    assert shown["prices"]["month"]["promotion"] is not None, "the page shows the promotion on the new plan"
    join(offering, "studio", token="bob-token")
    sent = list(offering.stripe.checkouts.values())[-1]["sent"]
    assert "moody-plan-studio" in offering.stripe.coupons[sent["discounts[0][coupon]"]]["applies_to"]["products"]
    subscription = offering.stripe.subscriptions[offering.store.profiles[BOB.id]["stripe_subscription"]]
    assert offering.stripe.invoices[subscription["latest_invoice"]]["amount_paid"] == 30000, "and Checkout applies it"


def test_a_promotion_at_its_redemption_limit_refuses_checkout_before_stripe_and_never_mints_a_fresh_coupon(offering):
    promotion = promote(offering, max_redemptions=1)
    join(offering, "lite", promotion=promotion)
    offering.sessions.offers().redemptions[promotion] = 0  # a book read before Alice's redemption was recorded
    coupons, asked = set(offering.stripe.coupons), len(offering.stripe.requests)
    refused = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "lite", "promotion": promotion})
    assert refused.status_code == 412 and len(offering.stripe.requests) == asked, "the exact count refuses it before Stripe"
    offering.store.tables["promotion_redemptions"].clear()  # a redemption the database never heard of: Stripe's count stands
    offering.sessions.forget_offers()
    spent = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "lite", "promotion": promotion})
    assert spent.status_code == 409 and set(offering.stripe.coupons) == coupons, "a spent Coupon is never replaced"


# Fixed-price promotions: Lite $30, Plus $140, and Ultra $300 a month, at $20, $100, and $200 for the first three months
LIST_CENTS = {"lite": 3000, "plus": 14000, "ultra": 30000}
FIXED_CENTS = {"lite": 2000, "plus": 10000, "ultra": 20000}


def fixed_offer(target: SimpleNamespace, **fields: Any) -> str:
    """Each plan's version 2 at its list price, and a fixed-price promotion on all three made now, as the operator makes them."""
    for plan_id, cents in LIST_CENTS.items():
        plan_week = next(week for one, _, _, week in SEEDED_PLANS if one == plan_id)
        raised = target.client.post(f"/v1/admin/plans/{plan_id}/versions", headers=admin_auth(),
                                    json={"monthly_cents": cents, "week_credits": plan_week})
        assert raised.status_code == 200, raised.text
    now = datetime.now(timezone.utc)
    made = target.client.post("/v1/admin/promotions", headers=admin_auth(), json={
        "name": "Launch", "headline": "Launch prices", "prices": FIXED_CENTS, "intervals": ["month"], "months": 3,
        "starts_at": now.isoformat(), "ends_at": (now + timedelta(days=30)).isoformat(), **fields,
    })
    assert made.status_code == 200, made.text
    return made.json()["id"]


def test_a_fixed_price_promotion_is_offered_at_each_plans_price_with_its_list_price_crossed_out(offering):
    promotion = fixed_offer(offering)
    offered = offering.client.get("/v1/offers").json()
    months = {plan["id"]: plan["prices"]["month"] for plan in offered["plans"]}
    assert {plan_id: (one["list_cents"], one["display_per_month_cents"], one["compare_at"]["cents"], one["saving_percent"],
                      one["pay_now_cents"], one["then"]["cents"]) for plan_id, one in months.items()} == {
        "lite": (3000, 2000, 3000, 33, 2000, 3000), "plus": (14000, 10000, 14000, 28, 10000, 14000),
        "ultra": (30000, 20000, 30000, 33, 20000, 30000),
    }
    assert all((one["promotion"]["id"], one["promotion"]["percent_off"], one["promotion"]["prices"]) == (promotion, None, FIXED_CENTS)
               for one in months.values())
    assert offered["banner"]["up_to_percent"] == 33
    (listed,) = offering.client.get("/v1/admin/offers", headers=admin_auth()).json()["promotions"]
    assert (listed["percent_off"], listed["prices"], listed["plan_ids"], listed["intervals"]) == (None, FIXED_CENTS, ["lite", "plus", "ultra"], ["month"])


def test_a_checkout_of_a_fixed_price_promotion_carries_its_plans_own_amount_off_coupon(offering):
    promotion = fixed_offer(offering)
    for token, plan_id in (("alice-token", "plus"), ("bob-token", "lite")):
        opened = offering.client.post("/v1/billing/checkout", headers=auth(token),
                                      json={"plan": plan_id, "interval": "month", "version": 2, "promotion": promotion})
        assert opened.status_code == 200, opened.text
        sent = list(offering.stripe.checkouts.values())[-1]["sent"]
        coupon = offering.stripe.coupons[sent["discounts[0][coupon]"]]
        assert coupon["id"] == billing.coupon_id(promotion, "month", 1, plan_id)
        assert (coupon["amount_off"], coupon["currency"], coupon["percent_off"]) == (LIST_CENTS[plan_id] - FIXED_CENTS[plan_id], "usd", None)
        assert (coupon["duration"], coupon["duration_in_months"], coupon["applies_to"]["products"]) == ("repeating", 3, [f"moody-plan-{plan_id}"])
        recorded = offering.store.tables["promotion_coupons"][coupon["id"]]
        assert (recorded["promotion_id"], recorded["plan_id"], recorded["amount_off"]) == (promotion, plan_id, coupon["amount_off"])
    assert sent["custom_text[submit][message]"] == (
        f"$20.00 a month for your first 3 months, then $30.00 a month. Offer terms: {SITE}{offers.TERMS_URL}."
    )
    synced = offering.client.post("/v1/admin/offers/stripe", headers=admin_auth()).json()["objects"]
    assert sorted(one["key"] for one in synced if one["kind"] == "coupon") == [f"{promotion}:{plan_id}:month" for plan_id in sorted(LIST_CENTS)]
    assert all(one["ok"] for one in synced) and len(offering.stripe.coupons) == 3, "the sync finds the two made and makes Ultra's"


def test_three_months_at_a_fixed_price_then_the_list_price_grant_no_credits_and_keep_the_plans_full_allowance(offering):
    promotion = fixed_offer(offering)
    me = join(offering, "lite", version=2, promotion=promotion)
    assert me["credits"] == CATALOG.signup_credits and me["usage"]["week"]["limit"] == week_of("lite")
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    first = offering.stripe.invoices[offering.stripe.subscriptions[subscription_id]["latest_invoice"]]
    renewals = [offering.stripe.renew(subscription_id) for _ in range(3)]
    assert [one["amount_paid"] for one in (first, *renewals)] == [2000, 2000, 2000, 3000], "three months at $20, then $30"
    for invoice in renewals:
        assert deliver(offering, "invoice.paid", invoice) == 200 and deliver(offering, "invoice.paid", invoice) == 200
    assert credits(offering) == CATALOG.signup_credits, "no month's invoice grants credits, at the fixed price or the list price"
    assert usage(offering.client)["week"]["limit"] == week_of("lite"), "the version's full allowance throughout"
    (redeemed,) = offering.store.tables["promotion_redemptions"].values()
    assert (redeemed["promotion_id"], redeemed["plan_id"], redeemed["discount_cents"]) == (promotion, "lite", 1000)


def test_a_subscriber_who_switches_plan_mid_promotion_pays_the_other_plans_list_price(offering):
    promotion = fixed_offer(offering)
    join(offering, "lite", version=2, promotion=promotion)
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    assert offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "plus"}).status_code == 200
    plus_price = offering.stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    switched = offering.stripe.switch(subscription_id, plus_price, used=0.5)
    assert switched is not None and switched["amount_paid"] == 14000 // 2 - 3000 // 2, "Lite's Coupon takes nothing off Plus"
    offering.client.post("/v1/billing/sync", headers=auth("alice-token"), json={})
    before = credits(offering)
    renewal = offering.stripe.renew(subscription_id)
    assert renewal["amount_paid"] == 14000, "within the Coupon's months, Plus is billed its list price"
    assert deliver(offering, "invoice.paid", renewal) == 200
    assert credits(offering) == before and usage(offering.client)["week"]["limit"] == week_of("plus")


def test_a_list_price_change_remakes_the_fixed_coupon_and_a_plan_at_or_under_its_price_drops_out(offering):
    promotion = fixed_offer(offering)
    join(offering, "lite", version=2, promotion=promotion)
    first = billing.coupon_id(promotion, "month", 1, "lite")
    raised = offering.client.post("/v1/admin/plans/lite/versions", headers=admin_auth(), json={"monthly_cents": 3500, "week_credits": 462})
    lowered = offering.client.post("/v1/admin/plans/plus/versions", headers=admin_auth(), json={"monthly_cents": 10000, "week_credits": 2423})
    assert raised.status_code == lowered.status_code == 200
    months = {plan["id"]: plan["prices"]["month"] for plan in offering.client.get("/v1/offers").json()["plans"]}
    assert (months["lite"]["display_per_month_cents"], months["lite"]["compare_at"]["cents"]) == (2000, 3500)
    assert (months["plus"]["promotion"], months["plus"]["display_per_month_cents"], months["plus"]["compare_at"]) == (None, 10000, None)
    assert months["lite"]["promotion"]["prices"] == {"lite": 2000, "ultra": 20000}
    named = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "plus", "promotion": promotion})
    assert named.status_code == 412 and named.json()["detail"] == service_module.OFFER_CHANGED
    plain = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "plus", "promotion": None})
    assert plain.status_code == 200 and "discounts[0][coupon]" not in list(offering.stripe.checkouts.values())[-1]["sent"]
    join(offering, "lite", token="bob-token", version=3, promotion=promotion)
    second = billing.coupon_id(promotion, "month", 2, "lite")
    assert list(offering.stripe.checkouts.values())[-1]["sent"]["discounts[0][coupon]"] == second
    assert (offering.stripe.coupons[second]["amount_off"], offering.store.tables["promotion_coupons"][second]["amount_off"]) == (1500, 1500)
    bob = offering.stripe.subscriptions[offering.store.profiles[BOB.id]["stripe_subscription"]]
    assert offering.stripe.invoices[bob["latest_invoice"]]["amount_paid"] == 2000
    assert credits(offering, BOB) == CATALOG.signup_credits and usage(offering.client, "bob-token")["week"]["limit"] == week_of("lite")
    before = credits(offering)
    renewal = offering.stripe.renew(offering.store.profiles[ALICE.id]["stripe_subscription"])
    assert renewal["amount_paid"] == 2000 and deliver(offering, "invoice.paid", renewal) == 200
    assert credits(offering) == before, "a discounted renewal grants nothing, as any invoice"
    assert first in offering.store.tables["promotion_coupons"]
    synced = offering.client.post("/v1/admin/offers/stripe", headers=admin_auth()).json()["objects"]
    assert sorted(one["key"] for one in synced if one["kind"] == "coupon") == [f"{promotion}:lite:month", f"{promotion}:ultra:month"]


def test_a_fixed_price_promotion_keeps_its_redemption_limit_across_plans_its_new_subscribers_rule_and_its_early_end(offering):
    promotion = fixed_offer(offering, max_redemptions=1, new_subscribers_only=True)
    join(offering, "lite", version=2, promotion=promotion)
    refused = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "plus", "promotion": promotion})
    assert refused.status_code == 412, "the one redemption, taken on Lite, is the promotion's on every plan"
    offering.store.tables["promotion_redemptions"].clear()
    offering.sessions.forget_offers()
    offers_now = offering.client.get("/v1/offers", headers=auth("alice-token")).json()
    alice_lite = next(plan for plan in offers_now["plans"] if plan["id"] == "lite")["prices"]["month"]
    assert alice_lite["promotion"]["eligible"] is False and alice_lite["display_per_month_cents"] == 3000
    ended = offering.client.post(f"/v1/admin/promotions/{promotion}/end", headers=admin_auth())
    assert ended.status_code == 200 and ended.json()["state"] == "ended"
    assert all(plan["prices"]["month"]["promotion"] is None for plan in offering.client.get("/v1/offers").json()["plans"])
    plain = offering.client.post("/v1/billing/checkout", headers=auth("bob-token"), json={"plan": "plus", "promotion": None})
    assert plain.status_code == 200 and "discounts[0][coupon]" not in list(offering.stripe.checkouts.values())[-1]["sent"]


def test_a_database_without_the_fixed_price_migration_still_serves_percent_promotions_and_refuses_a_fixed_price(offering):
    offering.store.lacking = dict(FIXED_PRICE_COLUMNS)
    promotion = promote(offering)
    lite = next(plan for plan in offering.client.get("/v1/offers").json()["plans"] if plan["id"] == "lite")["prices"]["month"]
    assert (lite["display_per_month_cents"], lite["promotion"]["percent_off"], lite["promotion"]["prices"]) == (1500, 25, None)
    me = join(offering, "lite", version=1, promotion=promotion)
    assert me["credits"] == CATALOG.signup_credits and me["usage"]["week"]["limit"] == week_of("lite")
    (recorded,) = offering.store.tables["promotion_coupons"].values()
    assert "plan_id" not in recorded and recorded["promotion_id"] == promotion
    report = offering.client.get("/v1/admin/offers", headers=admin_auth()).json()
    assert report["promotions"][0]["coupons"] == [{"interval": "month", "id": recorded["stripe_coupon"], "plan_id": None, "amount_off": None}]
    assert offering.client.post("/v1/admin/offers/stripe", headers=admin_auth()).status_code == 200
    now = datetime.now(timezone.utc)
    refused = offering.client.post("/v1/admin/promotions", headers=admin_auth(), json={
        "name": "Launch", "headline": "Launch prices", "prices": {"plus": 9500}, "intervals": ["month"], "months": 3,
        "starts_at": now.isoformat(), "ends_at": (now + timedelta(days=30)).isoformat(),
    })
    assert refused.status_code == 503 and refused.json()["error"] == offers.NOT_MIGRATED
    assert len(offering.store.tables["promotions"]) == 1


def test_a_partial_refund_records_nothing_moves_no_credits_and_is_logged(offering, caplog):
    join(offering, "plus", "year")
    held = credits(offering)
    invoice = offering.stripe.subscriptions[offering.store.profiles[ALICE.id]["stripe_subscription"]]["latest_invoice"]
    caplog.set_level("WARNING", logger="service")
    charge = offering.stripe.refund(invoice, amount=100)
    assert charge["refunded"] is False and deliver(offering, "charge.refunded", charge) == 200
    assert not offering.store.tables["payment_reversals"] and credits(offering) == held
    assert any(charge["id"] in record.getMessage() for record in caplog.records if record.levelname == "WARNING")


def test_a_dispute_is_recorded_only_once_it_is_lost_and_moves_no_credits(offering, caplog):
    join(offering, "plus", "year")
    join(offering, "plus", "year", token="bob-token")
    held = credits(offering)
    caplog.set_level("WARNING", logger="service")
    invoice = offering.stripe.subscriptions[offering.store.profiles[ALICE.id]["stripe_subscription"]]["latest_invoice"]
    opened = offering.stripe.dispute(invoice)
    assert deliver(offering, "charge.dispute.created", opened) == 200
    assert not offering.store.tables["payment_reversals"], "an open dispute may still be won"
    assert any(opened["id"] in record.getMessage() for record in caplog.records if record.levelname == "WARNING")
    assert deliver(offering, "charge.dispute.closed", offering.stripe.close_dispute(opened["id"], "lost")) == 200
    assert list(offering.store.tables["payment_reversals"]) == [invoice] and credits(offering) == held
    won = offering.stripe.dispute(offering.stripe.subscriptions[offering.store.profiles[BOB.id]["stripe_subscription"]]["latest_invoice"])
    assert deliver(offering, "charge.dispute.closed", offering.stripe.close_dispute(won["id"], "won")) == 200
    assert list(offering.store.tables["payment_reversals"]) == [invoice]
    assert usage(offering.client)["week"]["limit"] == usage(offering.client, "bob-token")["week"]["limit"] == week_of("plus")


def test_the_stripe_sync_reports_a_webhook_endpoint_that_does_not_send_every_event_moody_settles(offering):
    offering.stripe.webhook_events = [event for event in billing.EVENT_OBJECTS if event != "charge.dispute.closed"]
    objects = offering.client.post("/v1/admin/offers/stripe", headers=admin_auth()).json()["objects"]
    (webhook,) = [one for one in objects if one["kind"] == "webhook"]
    assert webhook["ok"] is False and "charge.dispute.closed" in webhook["error"]
    offering.stripe.webhook_events = ["*"]
    objects = offering.client.post("/v1/admin/offers/stripe", headers=admin_auth()).json()["objects"]
    assert [(one["key"], one["ok"], one["id"]) for one in objects if one["kind"] == "webhook"] == [("events", True, "we_scripted")]


def test_a_new_subscriber_with_an_abandoned_subscription_is_offered_and_sold_the_same_promotion(offering):
    promotion = promote(offering, new_subscribers_only=True)
    offering.client.get("/v1/me", headers=auth("alice-token"))
    customer = offering.sessions.billing_customer(ALICE, offering.store.profiles[ALICE.id])
    offering.stripe.subscriptions["sub_abandoned"] = {
        "id": "sub_abandoned", "object": "subscription", "customer": customer, "status": "incomplete_expired", "metadata": {},
        "items": {"object": "list", "data": []}, "schedule": None, "cancel_at_period_end": False, "latest_invoice": None,
    }
    mine = offering.client.get("/v1/offers", headers=auth("alice-token")).json()
    lite = next(plan for plan in mine["plans"] if plan["id"] == "lite")
    assert mine["account"]["new_subscriber"] is True and lite["prices"]["month"]["promotion"]["id"] == promotion
    opened = offering.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "lite", "promotion": promotion})
    assert opened.status_code == 200, "Checkout reads eligibility as the page did"


def test_an_upgrade_mid_month_grants_no_credits_and_raises_the_limit_at_once_with_the_weeks_use_kept(offering):
    join(offering, "plus")
    week_spent(offering.store, ALICE, "plus", leave=23)
    subscription_id = offering.store.profiles[ALICE.id]["stripe_subscription"]
    assert offering.client.post("/v1/billing/change", headers=auth("alice-token"), json={"plan": "ultra"}).status_code == 200
    ultra = offering.stripe.portal_sessions[-1]["sent"]["flow_data[subscription_update_confirm][items][0][price]"]
    before = credits(offering)
    assert usage(offering.client)["week"]["percent"] == 99
    switched = offering.stripe.switch(subscription_id, ultra, used=0.5)
    assert switched is not None and [line["amount"] for line in switched["lines"]["data"]] == [-5000, 10000]
    assert switched["amount_paid"] == 5000 and deliver(offering, "invoice.paid", switched) == 200
    assert deliver(offering, "customer.subscription.updated", offering.stripe.subscriptions[subscription_id]) == 200
    assert credits(offering) == before, "the proration grants nothing"
    week = usage(offering.client)["week"]
    assert (week["limit"], week["used"]) == (week_of("ultra"), week_of("plus") - 23)
    assert week["percent"] == math.floor((week_of("plus") - 23) * 100 / week_of("ultra"))


def test_a_perks_room_is_taken_when_a_call_reserves_so_two_turns_cannot_both_spend_it(studio, fal_catalog):
    migrate(studio.store)
    bring_key(studio)
    endpoint = generation.IMAGE_MODELS["best"][0]
    perk(studio, endpoints=[endpoint], day_cap=3, period_cap=3, unit_usd=0.15)
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id].update(plan="plus", plan_status="active", credits=0)
    week_spent(studio.store, ALICE, "plus")
    project = studio.store.rows("projects", id=f"eq.{film['id']}")[0]
    first, second = (agent_module.Turn(studio.sessions, project, f"turn-{name}", 3600) for name in ("a", "b"))
    first.actor.call_id, second.actor.call_id = "call-1", "call-1"
    studio.agent.reserve(first, endpoint, "image", {"image": 3.0, "unit": 3.0})
    with pytest.raises(Refused) as refused:
        studio.agent.reserve(second, endpoint, "image", {"image": 3.0, "unit": 3.0})
    assert refused.value.status == 402, "the first turn's call holds the room, and the balance pays nothing"
    first.release()
    studio.agent.reserve(second, endpoint, "image", {"image": 3.0, "unit": 3.0})


def test_a_perk_counts_a_dearer_call_by_its_cost_and_charges_what_its_room_does_not_cover(offering):
    made = perk(offering, day_cap=3, period_cap=3)
    on_plan(offering, ALICE, "plus")
    charged, _, used = offering.sessions.charge_generation(
        ALICE.id, "images", 4 * PERKED_USD, endpoint=PERKED, units={"image": 1}, reference="tool:t:1",
    )
    assert (charged, used) == (round(offering.sessions.price("images", PERKED_USD), 3), made), "four images' cost, three free"
    assert offering.sessions.perk_room(ALICE.id, PERKED) == (made, "image", 0)


def test_a_perks_room_is_read_in_one_call_and_a_failed_read_of_the_offers_charges_in_full(offering, monkeypatch):
    perk(offering, plan_ids=["ultra"])
    made = perk(offering)
    on_plan(offering, ALICE, "plus")
    calls: list[str] = []
    rpc = offering.store.rpc

    def counted(function: str, **arguments: Any) -> Any:
        calls.append(function)
        return rpc(function, **arguments)

    monkeypatch.setattr(offering.store, "rpc", counted)
    assert offering.sessions.perk_room(ALICE.id, PERKED) == (made, "image", 3)
    assert calls == ["moody_perk_room"]

    def unreadable(*_: Any) -> Any:
        raise httpx.ConnectError("the database is out of reach")

    monkeypatch.setattr(offers, "read_book", unreadable)
    offering.sessions.forget_offers()
    assert generate(offering, ALICE, 1, "tool:t:1")[::2] == (offering.sessions.price("images", PERKED_USD), None)


def test_fal_run_of_an_endpoint_no_perk_covers_is_refused_at_no_balance_and_never_runs(studio, fal_catalog):
    migrate(studio.store)
    bring_key(studio)
    perk(studio, endpoints=[generation.IMAGE_MODELS["best"][0]], day_cap=1, period_cap=1, unit_usd=0.15)
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id].update(plan="plus", plan_status="active", credits=0)
    week_spent(studio.store, ALICE, "plus")
    boat = use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a small wooden boat"})
    studio.model.script(reply(boat), reply(say("Done.")))
    message(studio.client, film["id"], "A boat")
    refused = tool_results(studio.model.requests[1])[boat["id"]]
    assert refused["is_error"] and OUT_OF_CREDITS_CALL in refused["content"]
    assert not [path for path, _ in fal_catalog.runs if path == TEXT_TO_3D]


def test_a_call_a_perk_covers_in_part_is_refused_where_the_balance_cannot_pay_the_rest(studio, fal_catalog):
    migrate(studio.store)
    bring_key(studio)
    made = perk(studio, endpoints=[VIDEO], unit="second", day_cap=5, period_cap=5, unit_usd=0.07)
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id].update(plan="plus", plan_status="active", credits=1)
    week_spent(studio.store, ALICE, "plus")
    longer = use("fal_run", endpoint=VIDEO, input={"prompt": "waves", "duration": 10})
    shorter = use("fal_run", endpoint=VIDEO, input={"prompt": "waves", "duration": 4})
    studio.model.script(reply(longer), reply(shorter), reply(say("Done.")))
    message(studio.client, film["id"], "Two clips")
    refused = tool_results(studio.model.requests[1])[longer["id"]]
    assert refused["is_error"] and OUT_OF_CREDITS_CALL in refused["content"], "five free seconds of ten, and one credit for the rest"
    assert [body.get("duration") for path, body in fal_catalog.runs if path == VIDEO] == [4]
    covered = [end for end in ended(studio.client, film["id"]) if end["ok"]]
    assert [(end["credits"], end["perk"]) for end in covered] == [(0, made)]
    assert studio.store.profiles[ALICE.id]["credits"] == 1


def test_a_webhook_body_over_a_megabyte_is_refused_before_its_signature_is_read(paying):
    payload = b"{" + b" " * (1024 * 1024) + b"}"
    answer = paying.client.post("/v1/billing/webhook", content=payload, headers={"Stripe-Signature": ScriptedStripe.signature(payload)})
    assert answer.status_code == 413


def test_a_stripe_refusal_is_logged_once_with_stripes_reasons_and_the_person_reads_only_the_services_sentence(paying, caplog, monkeypatch):
    def refuse(found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        refused = stripe_refusal(400, "email_invalid", f"Invalid email address: {ALICE.email}", param="email")
        refused.headers["Request-Id"] = "req_scripted123"
        return refused

    monkeypatch.setattr(paying.stripe, "create_checkout", refuse)
    caplog.set_level("WARNING", logger="service")
    answer = paying.client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"})
    assert answer.status_code == 502 and answer.json()["detail"] == "Stripe did not answer as expected. Try again in a moment."
    warned = [record.getMessage() for record in caplog.records if record.levelname == "WARNING" and record.name == "service"]
    assert len(warned) == 1, warned
    (line,) = warned
    for told in ("POST /v1/checkout/sessions", "400", "invalid_request_error", "email_invalid", "email", "Invalid email address",
                 "req_scripted123"):
        assert told in line, told
    assert STRIPE_KEY not in line and ALICE.email not in line and ALICE.id not in line, "neither the key nor the request is logged"


def test_the_secret_keys_mode_is_read_from_its_prefix():
    assert [billing.key_livemode(key) for key in ("sk_live_1", "rk_live_1", "sk_test_1", "rk_test_1", "pk_live_1", "")] == [
        True, True, False, False, None, None,
    ]


def test_an_event_from_the_other_mode_than_the_key_is_answered_500_and_logged_as_an_error(paying, caplog):
    subscribe(paying, "plus")
    subscription = paying.stripe.subscriptions[paying.store.profiles[ALICE.id]["stripe_subscription"]]
    caplog.set_level("WARNING", logger="service")
    payload = ScriptedStripe.event("customer.subscription.updated", subscription, livemode=True)
    answer = paying.client.post("/v1/billing/webhook", content=payload, headers={"Stripe-Signature": ScriptedStripe.signature(payload)})
    assert answer.status_code == 500, "Stripe retries the event and its dashboard shows the failures"
    errors = [record.getMessage() for record in caplog.records if record.levelname == "ERROR" and record.name == "service"]
    assert len(errors) == 1 and "live" in errors[0] and "test" in errors[0] and "webhook" in errors[0]
    assert STRIPE_KEY not in errors[0] and WEBHOOK_SECRET not in errors[0]
    assert deliver(paying, "customer.subscription.updated", subscription) == 200, "an event of the key's own mode settles"


def test_an_event_naming_an_object_stripe_does_not_find_is_taken_and_logged(paying, caplog):
    caplog.set_level("WARNING", logger="service")
    assert deliver(paying, "customer.subscription.updated", {"id": "sub_missing"}) == 200
    warned = [record.getMessage() for record in caplog.records if record.levelname == "WARNING" and record.name == "service"]
    assert len(warned) == 1 and "customer.subscription.updated" in warned[0] and "sub_missing" in warned[0] and "404" in warned[0]


def test_billing_is_off_without_the_sites_address_that_checkout_returns_to():
    store, launcher, jobs = FakeStore(), FakeLauncher(), InlineJobs()
    settings = config(stripe_key=STRIPE_KEY, stripe_webhook_secret=WEBHOOK_SECRET, site_url="")
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, stripe=billing.Stripe(STRIPE_KEY, transport=ScriptedStripe().transport))
    with TestClient(create_app(sessions, settings, CATALOG)) as client:
        assert client.get("/v1/health").json()["billing"] is False
        assert client.post("/v1/billing/checkout", headers=auth("alice-token"), json={"plan": "plus"}).status_code == 503


def mcp(client: TestClient, method: str, params: dict[str, Any], key: str | None) -> dict[str, Any]:
    headers = {"Accept": "application/json, text/event-stream", "Host": "moody.example.test"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def tool(client: TestClient, name: str, arguments: dict[str, Any], key: str | None) -> dict[str, Any]:
    return mcp(client, "tools/call", {"name": name, "arguments": arguments}, key)["result"]


def test_an_agent_with_a_key_starts_a_session_works_in_it_and_stops_it(world):
    client, _, _, launcher = world
    key = client.post("/v1/api-keys", headers=auth("alice-token"), json={"name": "claude"}).json()["secret"]
    names = {t["name"] for t in mcp(client, "tools/list", {}, key)["result"]["tools"]}
    assert names == {"list_apps", "start_session", "list_sessions", "get_session_link", "stop_session", "run_blender_python", "screenshot"}

    started = tool(client, "start_session", {}, key)
    assert not started.get("isError"), started
    session = started["structuredContent"]
    assert session["status"] == "running" and session["link"].startswith("https://sb-1.")
    assert launcher.started[0][0]["user_id"] == ALICE.id

    ran = tool(client, "run_blender_python", {"session_id": session["id"], "code": "print(1)"}, key)
    assert "ran in sb-1: print(1)" in ran["content"][0]["text"]
    raised = tool(client, "run_blender_python", {"session_id": session["id"], "code": "raise X"}, key)
    assert "Traceback" in raised["content"][0]["text"] and "[exit status 1]" in raised["content"][0]["text"]

    picture = tool(client, "screenshot", {"session_id": session["id"]}, key)["content"][0]
    assert picture["type"] == "image" and picture["mimeType"] == "image/jpeg"

    assert not tool(client, "stop_session", {"session_id": session["id"]}, key).get("isError")
    assert launcher.stopped == ["sb-1"]


def test_an_agent_without_a_valid_key_gets_an_error_not_a_session(world):
    client, _, _, launcher = world
    for key in (None, "moody_not-a-real-key"):
        refused = tool(client, "start_session", {}, key)
        assert refused["isError"] and launcher.started == []


def test_an_agent_cannot_reach_another_users_session(world):
    client = world[0]
    session = client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["session"]
    bobs_key = client.post("/v1/api-keys", headers=auth("bob-token"), json={"name": "claude"}).json()["secret"]
    for name, arguments in (("get_session_link", {}), ("run_blender_python", {"code": "print(1)"}), ("screenshot", {}), ("stop_session", {})):
        refused = tool(client, name, {"session_id": session["id"], **arguments}, bobs_key)
        assert refused["isError"] and "No such session" in refused["content"][0]["text"], name


# Moody Studio


def test_health_says_which_integrations_are_configured(studio, world):
    health = studio.client.get("/v1/health").json()
    moody = health.pop("moody")
    assert health == {
        "ok": True, "agent": True, "github": True, "epic": True, "generation": True, "supabase": True, "billing": False,
        "tiers": ["cpu", "t4"], "rates": {"cpu": 44, "t4": 171}, "media_limit_bytes": MEDIA_LIMIT_BYTES, "outside_tools": False,
        "schedule": True, "socials": {"discord": ["webhook"]}, "ads": {}, "guest": {"open": False, "turnstile_site_key": "", "prompt_characters": 2000},
    }
    assert [group["id"] for group in moody] == ["images", "video", "sound", "3d"], "generation alone: Moody's model groups"
    bare = world[0].get("/v1/health").json()
    assert (bare["agent"], bare["github"], bare["epic"], bare["generation"], bare["socials"]) == (False, False, False, False, {})


def test_a_project_is_made_listed_read_changed_and_deleted(studio):
    client, store = studio.client, studio.store
    film = new_project(client)
    assert film["library_sections"] == ["Characters", "Environments", "Props"] and film["plan"] == []
    assert film["github_repo"] is None and film["pinned"] is False
    ad = new_project(client, name="  Spot   30 ", format="Commercials")
    assert ad["name"] == "Spot 30" and ad["library_sections"] == ["Products", "Shots"], "a kind's own sections, from the catalog"
    old = client.post("/v1/projects", headers=auth("alice-token"), json={"name": "Old", "discipline": "media", "format": "Movie"})
    assert old.status_code == 400 and "Media has no format 'Movie'" in old.json()["detail"]
    assert [p["id"] for p in client.get("/v1/projects", headers=auth("alice-token")).json()["projects"]] == [ad["id"], film["id"]]

    pinned = client.patch(f"/v1/projects/{film['id']}", headers=auth("alice-token"), json={"pinned": True}).json()["project"]
    assert pinned["pinned"] is True and pinned["updated_at"] == film["updated_at"], "pinning keeps a project's place"
    renamed = client.patch(f"/v1/projects/{film['id']}", headers=auth("alice-token"),
                           json={"name": "Mara's Light", "library_sections": ["Characters", " characters", "Shots"]}).json()["project"]
    assert renamed["name"] == "Mara's Light" and renamed["library_sections"] == ["Characters", "Shots"]
    assert client.get("/v1/projects", headers=auth("alice-token")).json()["projects"][0]["id"] == film["id"]
    assert client.get(f"/v1/projects/{film['id']}", headers=auth("alice-token")).json()["project"]["name"] == "Mara's Light"
    assert client.patch(f"/v1/projects/{film['id']}", headers=auth("alice-token"), json={"name": "  "}).status_code == 400

    entry = client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"),
                        json={"section": "Characters", "name": "Mara"}).json()["asset"]
    client.post(f"/v1/projects/{film['id']}/library/{entry['id']}/media", headers=auth("alice-token"),
                files={"file": ("mara.png", b"png", "image/png")})
    engine = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "filmcraft", "tier": "cpu"}).json()["engine"]
    assert engine["project_id"] == film["id"] and store.files

    assert client.delete(f"/v1/projects/{film['id']}", headers=auth("alice-token")).status_code == 204
    assert client.get(f"/v1/projects/{film['id']}", headers=auth("alice-token")).status_code == 404
    assert store.files == {}, "the library's files go with the project"
    assert studio.launcher.stopped == ["sb-1"], "and so do its engines"
    assert [p["id"] for p in client.get("/v1/projects", headers=auth("alice-token")).json()["projects"]] == [ad["id"]]


def test_a_project_is_of_a_discipline_and_format_the_catalog_offers(studio):
    client = studio.client
    post = lambda body: client.post("/v1/projects", headers=auth("alice-token"), json=body)
    assert post({"name": "x", "discipline": "cooking"}).status_code == 400
    assert post({"name": "x", "discipline": "media", "format": "Opera"}).status_code == 400
    assert post({"name": "x", "format": "Song"}).status_code == 400, "a kind is one of a discipline's"
    unnamed = post({}).json()["project"]
    assert (unnamed["name"], unnamed["discipline"], unnamed["format"]) == (CATALOG.untitled, "", "")
    assert post({"name": "", "discipline": "music"}).json()["project"]["name"] == CATALOG.untitled


def test_another_users_project_does_not_exist_for_this_one(studio):
    client = studio.client
    film = new_project(client)
    entry = client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"),
                        json={"section": "Characters", "name": "Mara", "tag": "@mara"}).json()["asset"]
    base = f"/v1/projects/{film['id']}"
    bob = auth("bob-token")
    refusals = [
        client.get(base, headers=bob),
        client.patch(base, headers=bob, json={"name": "mine"}),
        client.delete(base, headers=bob),
        client.get(f"{base}/events", headers=bob),
        client.post(f"{base}/messages", headers=bob, json={"text": "do my bidding"}),
        client.post(f"{base}/stop", headers=bob),
        client.get(f"{base}/library", headers=bob),
        client.post(f"{base}/library", headers=bob, json={"section": "Props", "name": "Cup"}),
        client.post(f"{base}/library/{entry['id']}/media", headers=bob, files={"file": ("x.png", b"x", "image/png")}),
        client.patch(f"{base}/library/{entry['id']}", headers=bob, json={"name": "Not Mara"}),
        client.delete(f"{base}/library/{entry['id']}", headers=bob),
        client.get(f"{base}/engines", headers=bob),
        client.post(f"{base}/engines", headers=bob, json={"app": "filmcraft", "tier": "cpu"}),
        client.post(f"{base}/github", headers=bob, json={"repo": "alice-gh/film"}),
        client.delete(f"{base}/github", headers=bob),
    ]
    assert [r.status_code for r in refusals] == [404] * len(refusals), [r.text for r in refusals if r.status_code != 404]
    assert all(r.json()["detail"] == "No such project." for r in refusals)
    assert client.get("/v1/projects", headers=bob).json()["projects"] == []
    assert studio.launcher.started == [] and studio.jobs.turns == []

    # Alice's entry through Bob's own project is no entry either
    theirs = new_project(client, "bob-token")
    assert client.patch(f"/v1/projects/{theirs['id']}/library/{entry['id']}", headers=bob, json={"name": "x"}).status_code == 404
    assert client.delete(f"/v1/projects/{theirs['id']}/library/{entry['id']}", headers=bob).status_code == 404
    assert client.get(f"{base}/library", headers=auth("alice-token")).json()["assets"][0]["name"] == "Mara"
    for strange in ("nope", "1,user_id.eq.x"):
        assert client.get(f"/v1/projects/{strange}", headers=auth("alice-token")).status_code == 404
        assert client.delete(f"{base}/library/{strange}", headers=auth("alice-token")).status_code == 404


def test_a_project_made_without_its_kind_opens_on_the_card_that_asks_it_and_locking_the_card_sets_it(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    make = lambda **body: client.post("/v1/projects", headers=auth("alice-token"), json={"name": "Reel", **body})
    made = make(discipline="architecture")
    assert made.status_code == 200
    reel = made.json()["project"]
    assert reel["format"] == "" and reel["library_sections"] == ["Concepts", "Materials", "Views"]
    log = events(client, reel["id"])
    assert log["running"] is False and [e["kind"] for e in log["events"]] == ["ui"], "the card is the project's first event"
    assert log["events"][0]["turn_id"] is None and model.requests == [], "written with no turn and no model"
    card = log["events"][0]["data"]
    assert (card["title"], card["kind"], card["instant"], card["sets"], card["submit"], card["waits"], card["media"]) == (
        "What are we designing?", "components", True, "format", None, True, [])
    pick = card["spec"]
    assert (pick["type"], pick["id"]) == ("pick", "format") and set(pick) == {"type", "id", "options"}
    assert [option["value"] for option in pick["options"]] == ["Building", "Interior", "Product"], "the kinds, in the catalog's order"
    assert all(option["label"] == option["value"] and option["note"] and len(option["note"]) < 70 for option in pick["options"])
    assert [e["kind"] for e in events(client, new_project(client)["id"])["events"]] == [], "a project made with its kind is not asked it"
    song = make(discipline="music").json()["project"]
    assert [e["kind"] for e in events(client, song["id"])["events"]] == [] and song["library_sections"] == [], (
        "nor is one of a discipline the catalog gives no opening, which starts with the sections the catalog gives it: none"
    )
    video = make(discipline="media").json()["project"]
    assert [e["kind"] for e in events(client, video["id"])["events"]] == [], "nor is a video, whose kind is read from its ask"

    # An icon is the registry's rows where the registry has the kind's icon, and the card is checked as any other is
    tiles = lambda: studio.sessions.opening_card(CATALOG.disciplines["architecture"])["spec"]["options"]
    monkeypatch.setitem(CATALOG.data, "icons", {})
    assert not any("icon" in option for option in tiles())
    building_icon, interior_icon = ["00111100"] * 8, ["11110000"] * 4 + ["00001111"] * 4
    monkeypatch.setitem(CATALOG.data, "icons", {"building": building_icon, "interior": interior_icon})
    assert [option.get("icon") for option in tiles()] == [building_icon, interior_icon, None]
    monkeypatch.setitem(CATALOG.data, "icons", {"building": ["01", "10"]})
    with pytest.raises(genui.Invalid, match="pixel icon"):
        tiles()
    monkeypatch.undo()

    # The message that locks the card sets the kind, or is refused and starts nothing
    lock = lambda value: client.post(f"/v1/projects/{reel['id']}/messages", headers=auth("alice-token"),
                                     json={"text": "", "ui": {"ui_id": card["ui_id"], "value": value}})
    for refused in ({"format": "Movie"}, {"format": 3}, {}, "Interior", None):
        answer = lock(refused)
        assert answer.status_code == 400 and "Architecture has no format" in answer.json()["detail"], refused
    assert store.tables["projects"][reel["id"]]["format"] == "" and kinds(client, reel["id"]) == ["ui"] and model.requests == []
    model.script(reply(say("A building. Where does it stand?")))
    assert lock({"format": "Building"}).status_code == 202
    chosen = client.get(f"/v1/projects/{reel['id']}", headers=auth("alice-token")).json()["project"]
    assert chosen["format"] == "Building" and chosen["library_sections"] == ["Site", "Concepts", "Materials", "Views"], "with that kind's first sections"
    words, state = said(model.requests[-1])
    assert words == '[The person chose this project\'s kind on the card "What are we designing?": Building]'
    assert "Kind: Building" in state and "Library sections: Site, Concepts, Materials, Views" in state, "the first turn already knows the kind"
    opening = next(e["data"] for e in events(client, reel["id"])["events"] if e["kind"] == "user_message")
    assert opening == {"text": "", "ui": {"ui_id": card["ui_id"], "value": {"format": "Building"}}}

    # A project the person wrote to first has no kind until they choose, and keeps the library they arranged
    plain = make(discipline="architecture").json()["project"]
    model.script(reply(say("Hello.")), reply(say("An interior it is.")))
    message(client, plain["id"], "Hello")
    assert "Kind: not chosen yet" in said(model.requests[-1])[1]
    client.patch(f"/v1/projects/{plain['id']}", headers=auth("alice-token"), json={"library_sections": ["Rooms"]})
    asked = next(e["data"] for e in events(client, plain["id"])["events"] if e["kind"] == "ui")
    locked = client.post(f"/v1/projects/{plain['id']}/messages", headers=auth("alice-token"),
                         json={"text": "A loft for two", "ui": {"ui_id": asked["ui_id"], "value": {"format": "Interior"}}})
    assert locked.status_code == 202
    words, state = said(model.requests[-1])
    assert words.startswith("A loft for two\n\n[The person chose this project's kind") and "Kind: Interior" in state
    assert "Library sections: Rooms" in state
    assert "holds that kind's opening" not in model.requests[-1]["system"][0]["text"], "this project has no skill that holds its kinds' cards"
    monkeypatch.setitem(CATALOG.disciplines["architecture"], "opening_skill", "studio-basics")
    model.script(reply(say("Hello.")))
    message(client, plain["id"], "And now?")
    assert "The `studio-basics` skill holds what follows" in " ".join(model.requests[-1]["system"][0]["text"].split()), (
        "a turn's prompt names the skill where the project is offered it"
    )


def test_every_discipline_that_asks_its_kind_has_a_card_the_page_renders_and_a_line_for_each_kind():
    asking = [discipline for discipline in CATALOG.disciplines.values() if discipline.get("opening")]
    assert [discipline["id"] for discipline in asking] == ["games", "architecture"], "a video's kind is read from its ask"
    sessions = Sessions(config(), CATALOG, FakeStore(), FakeLauncher(), InlineJobs())
    for discipline in asking:
        card = sessions.opening_card(discipline)
        assert len(card["title"]) <= genui.catalog().limits["title_chars"] and card["spec"]["options"]
        assert set(discipline["kinds"]) == set(discipline["formats"]), "every kind has its line and its icon's name"
        assert all(kind.get("note") and kind.get("icon") for kind in discipline["kinds"].values())
        # A kind that plays an app names one the page runs in the game frame
        assert all(kind["app"] in CATALOG.game_apps for kind in discipline["kinds"].values() if "app" in kind)
    assert sessions.opening_card(CATALOG.disciplines["music"]) is None


def test_every_skill_a_setting_asks_for_is_one_of_the_repositorys_and_v2_is_for_video_alone():
    skills = {skill.name: skill for skill in read_skills(skills_directory())}
    named = {skill for setting in CATALOG.data["settings"] for skill in setting.get("skills", {}).values()}
    assert named == {"v2"} and named <= set(skills), "a setting names a skill the repository has"
    offered = lambda discipline: {skill.name for skill in skills_for(list(skills.values()), CATALOG, discipline)}
    assert [discipline for discipline in CATALOG.disciplines if "v2" in offered(discipline)] == ["media"]
    v2 = skills["v2"]
    assert "turned on" in v2.description and "Keep versions with v2" in v2.description, "its description says when it applies"
    for said in ("v2 init", "v2 save", "--prompt", "--render", "--change", "v2-versions .", "v2-versions --stop", "v2 comments", "v2 restore",
                 "selkies-modal-project", "preview(", "git rev-parse --git-dir"):
        assert said in v2.body, said
    for refused in ("push", "publish", "login", "clone", "update"):
        assert f"`{refused}`" in v2.body or f"v2 {refused}" in v2.body, f"it says {refused} is not to be run"
    assert "v2.video" in v2.body and "Do not follow them" in v2.body, "and that the tool's own notes for agents are not Moody's"


def test_every_kind_names_an_icon_the_catalog_has_and_the_card_that_asks_the_kind_draws_it():
    icons = CATALOG.data["icons"]
    sessions = Sessions(config(), CATALOG, FakeStore(), FakeLauncher(), InlineJobs())
    named = 0
    for discipline in CATALOG.disciplines.values():
        kinds = discipline.get("kinds", {})
        missing = {name: kind["icon"] for name, kind in kinds.items() if kind["icon"] not in icons}
        assert not missing, f"{discipline['id']} names icons the catalog's icons do not have: {missing}"
        named += len(kinds)
        if discipline.get("opening"):
            # Building the card checks each icon as the cards' catalog asks: a square of 0 and 1, of an allowed side
            options = sessions.opening_card(discipline)["spec"]["options"]
            assert [option["icon"] for option in options] == [icons[kinds[name]["icon"]] for name in discipline["formats"]]
    assert named, "the catalog has kinds to draw"
    # An icon no kind names yet is still one a card would take
    spec = {"type": "pick", "id": "icon", "options": [{"value": name, "icon": rows} for name, rows in icons.items()]}
    genui.card(genui.catalog(), "icons", "Every icon of the catalog", spec, None, None, True, None, {}, instant=True)


def test_a_drawing_a_person_brings_is_a_file_of_the_library_and_never_a_picture(studio):
    client = studio.client
    house = new_project(client, name="House", discipline="architecture", format="Building")
    base = f"/v1/projects/{house['id']}/library"
    # Browsers send a DXF as image/vnd.dxf: a vendor's format is a file whatever family its type is registered under
    plan = client.post(base, headers=auth("alice-token"), json={"section": "Drawings", "name": "Plan", "tag": "plan"}).json()["asset"]
    for name, content_type in (("house.dxf", "image/vnd.dxf"), ("house.dwg", "image/vnd.dwg"), ("board.psd", "image/vnd.adobe.photoshop"),
                               ("sheet.pdf", "application/pdf"), ("sketch.jpg", "image/jpeg")):
        plan = client.post(f"{base}/{plan['id']}/media", headers=auth("alice-token"), files={"file": (name, b"data", content_type)}).json()["asset"]
    assert [(m["name"], m["kind"]) for m in plan["media"]] == [
        ("sketch.jpg", "image"), ("sheet.pdf", "file"), ("board.psd", "file"), ("house.dwg", "file"), ("house.dxf", "file")]
    assert plan["thumbnail_url"] == plan["media"][0]["url"], "the entry's picture is its photograph, not its drawing"
    assert [preview_kind(name) for name in ("house.dxf", "house.dwg", "frame.exr", "board.psd", "clip.mov", "notes.txt")] == [
        "file", "file", "image", "image", "video", "file"], "a preview tells a drawing the same way; what an engine can turn into a picture stays one"


def test_the_library_keeps_entries_and_hands_out_their_files_as_signed_links(studio):
    client, store = studio.client, studio.store
    film = new_project(client)
    base = f"/v1/projects/{film['id']}/library"
    mara = client.post(base, headers=auth("alice-token"), json={
        "section": "Characters", "name": "Mara", "tag": "Mara", "description": "A lighthouse keeper", "metadata": {"age": 34},
    }).json()["asset"]
    assert mara["tag"] == "@mara" and mara["media"] == [] and mara["thumbnail_url"] is None
    assert client.post(base, headers=auth("alice-token"), json={"section": "Props", "name": "Other", "tag": "@mara"}).status_code == 409
    assert client.post(base, headers=auth("alice-token"), json={"section": "Props", "name": "Odd", "tag": "@mara!"}).status_code == 400
    client.post(base, headers=auth("alice-token"), json={"section": "Wardrobe", "name": "Raincoat"})

    uploaded = client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"),
                           files={"file": ("../front view.png", b"\x89PNG", "image/png")}).json()["asset"]
    (front,) = uploaded["media"]
    assert front["kind"] == "image" and front["name"] == "../front view.png"
    assert front["url"].startswith("https://storage.example.test/") and "token=" in front["url"]
    assert uploaded["thumbnail_url"] == front["url"]
    (path,) = store.files
    assert path.startswith(f"{ALICE.id}/{film['id']}/{mara['id']}/") and ".." not in path and " " not in path
    clip = client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"),
                       files={"file": ("walk.mp4", b"mp4", "video/mp4")}).json()["asset"]
    assert [m["kind"] for m in clip["media"]] == ["video", "image"] and clip["thumbnail_url"] == front["url"]
    assert client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"),
                       files={"file": ("empty.png", b"", "image/png")}).status_code == 400

    changed = client.patch(f"{base}/{mara['id']}", headers=auth("alice-token"), json={"tag": "", "section": "Leads"}).json()["asset"]
    assert changed["tag"] is None and changed["section"] == "Leads" and changed["description"] == "A lighthouse keeper"
    library = client.get(base, headers=auth("alice-token")).json()
    assert library["sections"] == ["Characters", "Environments", "Props", "Wardrobe", "Leads"]
    assert [a["name"] for a in library["assets"]] == ["Mara", "Raincoat"]

    assert client.delete(f"{base}/{mara['id']}", headers=auth("alice-token")).status_code == 204
    assert store.files == {} and [a["name"] for a in client.get(base, headers=auth("alice-token")).json()["assets"]] == ["Raincoat"]


def test_a_link_a_page_has_held_is_exchanged_for_one_signed_now_only_to_a_file_of_that_project(studio):
    client, store = studio.client, studio.store
    film, other, theirs = new_project(client), new_project(client, name="Other"), new_project(client, token="bob-token")
    held = {}
    for project, token in ((film, "alice-token"), (other, "alice-token"), (theirs, "bob-token")):
        base = f"/v1/projects/{project['id']}/library"
        take = client.post(base, headers=auth(token), json={"section": "Shots", "name": "Take"}).json()["asset"]
        held[project["id"]] = client.post(f"{base}/{take['id']}/media", headers=auth(token),
                                          files={"file": ("take.mp4", b"mp4", "video/mp4")}).json()["asset"]["media"][0]["url"]
    link, folder = held[film["id"]], f"{ALICE.id}/{film['id']}"
    path = store.signed_path("library", link)
    signed, sign = [], store.sign
    store.sign = lambda bucket, paths, seconds: signed.append(paths) or sign(bucket, paths, seconds)
    fresh = lambda project, url, token="alice-token": client.post(f"/v1/projects/{project['id']}/links", headers=auth(token), json={"url": url})

    assert path.startswith(f"{folder}/") and fresh(film, link).json() == {"url": link}
    assert signed == [[path]], "the file the held link named is signed again"

    # Storage signs whatever path the service asks for, so every one of these would be answered were it asked
    store.files[f"{folder}/../{other['id']}/take.mp4"] = store.files[f"{folder}/shots//take.mp4"] = (b"mp4", "video/mp4")
    for project, url, token in (
        (film, held[other["id"]], "alice-token"),
        (film, held[theirs["id"]], "alice-token"),
        (theirs, held[theirs["id"]], "alice-token"),
        (film, link, "bob-token"),
        (film, f"https://storage.example.test/{folder}/../{other['id']}/take.mp4?token=signed", "alice-token"),
        (film, f"https://storage.example.test/{folder}/%2E%2e%2F{other['id']}/take.mp4?token=signed", "alice-token"),
        (film, f"https://storage.example.test/{folder}/shots//take.mp4?token=signed", "alice-token"),
        (film, f"https://storage.example.test/{folder}?token=signed", "alice-token"),
        (film, f"https://elsewhere.example.test/{path}?token=signed", "alice-token"),
        (film, "", "alice-token"),
    ):
        assert fresh(project, url, token).status_code == 404, url
    assert len(signed) == 1, "nothing is signed for an address that is not a link to a file of the project"
    assert client.post(f"/v1/projects/{film['id']}/links", json={"url": link}).status_code == 401

    del store.files[path]
    assert fresh(film, link).status_code == 404, "a file that is gone has no link"


def test_an_engine_starts_in_its_projects_folder_on_the_users_credits(studio):
    client, launcher = studio.client, studio.launcher
    film = new_project(client)
    other = new_project(client, name="Other")
    engine = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"),
                         json={"app": "filmcraft", "tier": "cpu", "region": "eu"}).json()["engine"]
    session, tier, _ = launcher.started[0]
    assert session["project_id"] == film["id"] and session["app"] == "filmcraft" and tier["id"] == "cpu"
    assert engine["project_id"] == film["id"] and engine["app"] == "filmcraft"
    assert [e["id"] for e in client.get(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token")).json()["engines"]] == [engine["id"]]
    assert client.get(f"/v1/projects/{other['id']}/engines", headers=auth("alice-token")).json()["engines"] == []
    beside = client.post(f"/v1/projects/{other['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert beside.status_code == 200, "a machine in another project starts beside the first"
    assert [e["id"] for e in client.get(f"/v1/projects/{other['id']}/engines", headers=auth("alice-token")).json()["engines"]] == [
        beside.json()["engine"]["id"]], "each project lists its own"
    assert client.post(f"/v1/projects/{other['id']}/engines", headers=auth("alice-token"),
                       json={"app": "effectcraft", "tier": "cpu"}).status_code == 400, "an engine that is announced, not offered"
    assert client.post(f"/v1/sessions/{engine['id']}/link", headers=auth("alice-token")).json()["url"].startswith("https://sb-1.")
    client.delete(f"/v1/sessions/{engine['id']}", headers=auth("alice-token"))
    assert launcher.stopped == ["sb-1"]


def test_nuke_is_for_the_teams_accounts_and_its_seats(studio):
    client, sessions, store = studio.client, studio.sessions, studio.store
    film = new_project(client)
    start = lambda token, project: client.post(f"/v1/projects/{project['id']}/engines", headers=auth(token), json={"app": "nuke", "tier": "cpu"})
    refused = start("alice-token", film)
    assert refused.status_code == 403 and "team" in refused.json()["detail"]
    assert client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "nuke", "tier": "cpu"}).status_code == 403
    assert studio.launcher.started == []

    object.__setattr__(sessions.config, "team_emails", frozenset({"alice@example.test", "bob@example.test"}))
    object.__setattr__(sessions.config, "nuke_seats", 1)
    assert start("alice-token", film).status_code == 200
    theirs = new_project(client, "bob-token")
    taken = start("bob-token", theirs)
    assert taken.status_code == 409 and "seat" in taken.json()["detail"]
    nukes = [s for s in store.sessions.values() if s["app"] == "nuke"]
    client.delete(f"/v1/sessions/{nukes[0]['id']}", headers=auth("alice-token"))
    assert start("bob-token", theirs).status_code == 200, "a freed seat is taken again"
    blender = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert blender.status_code == 200, "the seats hold Nuke alone"


def test_a_message_starts_one_turn_at_a_time_and_stop_ends_it(studio):
    client, jobs, agent = studio.client, studio.jobs, studio.agent
    film = new_project(client)
    jobs.agent = None
    first = message(client, film["id"], "Write me a film")
    assert first.status_code == 202
    turn_id = first.json()["turn_id"]
    assert jobs.turns == [(film["id"], turn_id)]
    log = events(client, film["id"])
    assert log["running"] is True
    assert [(e["kind"], e["data"]) for e in log["events"]] == [("user_message", {"text": "Write me a film"})]
    second = message(client, film["id"], "Hurry up")
    assert second.status_code == 202 and second.json() == {"turn_id": turn_id, "queued": True}, "a message sent meanwhile waits in it"
    assert jobs.turns == [(film["id"], turn_id)]
    studio.sessions.add_event(film["id"], turn_id, "ui", {"ui_id": "card-1", "title": "Pick", "kind": "components", "spec": {}})
    locking = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "", "ui": {"ui_id": "card-1", "value": 1}})
    assert locking.status_code == 409 and "still working" in locking.json()["detail"], "a card is locked in by a turn of its own"
    assert message(client, film["id"], "   ").status_code == 400

    assert client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")).json() == {"stopped": True}
    agent.run(film["id"], turn_id)
    assert studio.model.requests == [], "a turn stopped before it began asks nothing"
    log = events(client, film["id"], after=log["events"][-1]["id"])
    assert [e["kind"] for e in log["events"]] == ["user_message", "ui", "turn_end"] and log["running"] is False, (
        "what the person queued before stopping the turn starts nothing")
    assert client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")).json() == {"stopped": False}

    jobs.agent = agent
    studio.model.script(reply(say("Here we go.")))
    assert message(client, film["id"], "Go on").status_code == 202
    words, state = said(studio.model.requests[0])
    assert words == "Go on" and len(studio.model.requests[0]["messages"]) == 1
    assert "The person: Write me a film" in state, "the model is told what the person said in a turn stopped before it began"


def test_stopping_a_turn_interrupts_the_loop_and_ends_what_it_left_open(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    stop = lambda: client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")).json()

    def stopped_meanwhile(request: dict[str, Any]) -> Reply:
        assert stop() == {"stopped": True}
        return reply(say("Listing the library."), use("library_list"), use("library_upsert", section="Props", name="Lamp"))

    model.script(stopped_meanwhile, reply(say("This is never asked for.")))
    assert message(client, film["id"], "Look around").status_code == 202
    log = events(client, film["id"])
    assert log["running"] is False and len(model.requests) == 1, "the loop was interrupted before it asked the model again"
    assert [e["kind"] for e in log["events"]] == ["user_message", "text", "tool_start", "tool_end", "usage", "turn_end"]
    ends = [e["data"] for e in log["events"] if e["kind"] == "tool_end"]
    assert [(end["ok"], end["summary"]) for end in ends] == [(False, "Stopped")], "no tool ran once the turn was stopped, and the next was never begun"
    assert client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"] == []
    assert not any(e["kind"] == "error" for e in log["events"]), "a turn the person stopped is not a failure"


def queue_on(studio: SimpleNamespace, project_id: str, kind: str, words: str, priority: str = "next",
             until: Callable[[], bool] | None = None, attachments: list[str] | None = None) -> list[Any]:
    """Send a message as the person would while the agent works, once the project's log gets an event of a kind.

    It is sent from inside the write of that event, so the turn is where the
    event left it: a tool's event holds the tool, a `usage` the turn's end.
    `until` holds the writer there until it is true, up to a bound: what the
    test has the turn do with the message before it goes on. `attachments`
    are the library entries the message attaches. Returns the route's
    answers, one once the message is sent.
    """
    answers: list[Any] = []

    def watcher(row: dict[str, Any]) -> None:
        if row["kind"] != kind or row["project_id"] != project_id or answers:
            return
        body = {"text": words, "priority": priority, **({"attachments": attachments} if attachments else {})}
        answers.append(studio.client.post(f"/v1/projects/{project_id}/messages", headers=auth("alice-token"), json=body))
        deadline = time.monotonic() + 30
        while until is not None and not until() and time.monotonic() < deadline:
            time.sleep(0.01)

    studio.store.watching.append(watcher)
    return answers


def given_to(model: ScriptedLoop, words: str) -> Callable[[], bool]:
    """Whether the turn has handed the SDK's stand-in a message of these words."""
    return lambda: any(
        message["message"]["content"] == [{"type": "text", "text": words}] for client in model.clients for message in client.sent
    )


def test_a_message_sent_while_the_agent_works_is_queued_and_read_after_the_calls_in_flight_in_the_same_turn(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    upsert, plan = use("library_upsert", section="Characters", name="Mara"), use("update_plan", items=[{"title": "Cut", "status": "active"}])

    def after_the_call(request: dict[str, Any]) -> Reply:
        back = request["messages"][-1]["content"]
        assert [block["type"] for block in back] == ["tool_result", "text"] and back[0]["tool_use_id"] == upsert["id"]
        assert back[1]["text"] == "Make her older", "the message follows the results of the call it was sent during"
        return reply(say("Older it is."))

    answers = queue_on(studio, film["id"], "library", "Make her older", until=given_to(model, "Make her older"))
    model.script(reply(say("Saving Mara."), upsert), after_the_call)
    first = message(client, film["id"], "Make a film about Mara")
    assert first.status_code == 202 and answers[0].status_code == 202
    assert answers[0].json() == {"turn_id": first.json()["turn_id"], "queued": True}
    log = events(client, film["id"])["events"]
    assert [e["kind"] for e in log] == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read", "text", "usage", "turn_end",
    ], "one turn: the message is read once the call it was sent during has its result"
    queued = log[4]
    assert queued["turn_id"] == first.json()["turn_id"] and queued["data"] == {"text": "Make her older", "queued": True, "priority": "next"}
    assert log[6]["data"] == {"event_id": queued["id"]}
    sent = [given for given in model.clients[-1].sent if "priority" in given]
    assert [(given["priority"], given["message"]) for given in sent] == [
        ("next", {"role": "user", "content": [{"type": "text", "text": "Make her older"}]})]
    assert sent[0]["uuid"] != model.clients[-1].sent[0]["uuid"], "each message the loop is handed is told apart by its uuid"
    assert client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"),
                       json={"text": "When?", "priority": "later"}).status_code == 400

    # Sent to be read at once, it ends the calls in flight where they are, and the turn goes on with it
    film = new_project(client, name="Now")
    answers = queue_on(studio, film["id"], "library", "Stop, no Mara", "now", until=given_to(model, "Stop, no Mara"))
    model.script(reply(say("Saving Mara, then the plan."), upsert, plan), reply(say("No Mara, then.")))
    message(client, film["id"], "Make a film about Mara")
    log = events(client, film["id"])["events"]
    assert answers[0].json()["queued"] and [e["kind"] for e in log] == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read", "text", "usage", "turn_end",
    ], "the plan's call never ran, and the answer to the message is the same turn's"
    assert log[4]["data"]["priority"] == "now" and log[-3]["data"]["text"] == "No Mara, then."
    assert studio.store.tables["projects"][film["id"]]["plan"] == []
    assert len(model.clients[-1].sent) == 2 and model.requests[-1]["messages"][-1]["content"] == [{"type": "text", "text": "Stop, no Mara"}]


def test_a_message_the_turn_never_read_starts_the_next_turn_with_it(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    answers = queue_on(studio, film["id"], "usage", "And a dog")
    model.script(reply(say("A film about Mara.")), reply(say("And a dog.")))
    first = message(client, film["id"], "Make a film about Mara")
    log = events(client, film["id"])["events"]
    turns = list(dict.fromkeys(e["turn_id"] for e in log))
    assert len(turns) == 2 and turns[0] == first.json()["turn_id"] and answers[0].json() == {"turn_id": turns[0], "queued": True}
    assert [(e["kind"], e["turn_id"] == turns[1]) for e in log] == [
        ("user_message", False), ("text", False), ("usage", False), ("user_message", False), ("turn_end", False),
        ("user_message", True), ("message_read", True), ("text", True), ("usage", True), ("turn_end", True),
    ], "the message sent as the turn ended is read by the next, which it starts"
    queued, opening = log[3], log[5]
    assert opening["data"] == {"text": "And a dog", "messages": [queued["id"]]} and log[6]["data"] == {"event_id": queued["id"]}
    words, _ = said(model.requests[-1])
    assert words == "And a dog" and "A film about Mara." in json.dumps(model.requests[-1]["messages"]), "in the same session"
    assert events(client, film["id"])["running"] is False


def test_a_message_waits_for_the_agent_to_be_configured(world):
    client = world[0]
    film = new_project(client)
    refused = message(client, film["id"], "hello")
    assert refused.status_code == 503 and refused.json() == {"detail": "The agent is not switched on yet.",
                                                             "error": "The agent is not switched on yet."}


def test_a_dead_turn_does_not_hold_the_project(studio):
    client, store = studio.client, studio.store
    film = new_project(client)
    studio.jobs.agent = None
    message(client, film["id"], "first")
    store.tables["projects"][film["id"]]["turn_seen_at"] = (moment() - timedelta(minutes=10)).isoformat()
    assert events(client, film["id"])["running"] is False
    assert message(client, film["id"], "second").status_code == 202
    kinds = [e["kind"] for e in events(client, film["id"])["events"]]
    assert kinds == ["user_message", "error", "turn_end", "user_message"]


def test_a_clip_longer_than_its_model_makes_is_refused_before_fal_is_asked(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    model.script(
        reply(use("generate_video", prompt="A wide coast at dusk.", duration_seconds=40, resolution="720p", model="standard")),
        reply(use("generate_video", prompt="A wide coast at dusk.", duration_seconds=20, resolution="720p", model="fast")),
        reply(say("Done.")),
    )
    assert message(client, film["id"], "Make the long shot").status_code == 202
    ends = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"]
    assert not ends[0]["ok"] and "at most 30 seconds" in ends[0]["summary"], "the standard model stops at 30 s"
    assert ends[1]["ok"], "the fast model makes 30 s"
    assert [called for called, _ in fal.calls] == ["bytedance/seedance-2.5/flash/text-to-video"], "words alone run its words-only endpoint"


def test_the_agent_works_through_its_tools_and_its_conversation_is_one_session_in_the_database(studio):
    all_at_once(studio)
    client, fal, model, store = studio.client, studio.fal, studio.model, studio.store
    film = new_project(client)
    store.profiles[ALICE.id]["credits"] = 100_000
    model.script(
        reply({"type": "thinking", "thinking": "", "signature": "sig-1"}, say("I'll set up the library."),
              use("set_library_sections", sections=["Characters", "Shots"]),
              use("library_upsert", section="Characters", name="Mara", tag="@Mara", description="A lighthouse keeper",
                  metadata={"approved": False})),
        reply({"type": "thinking", "thinking": "Making her look.", "signature": "sig-2"},
              use("generate_image", prompt="Turnaround sheet of @mara", count=2, aspect_ratio="16:9", save_to={"tag": "@mara"})),
        reply(use("generate_image", prompt="@mara at the lamp", references=["@mara"], model="quick", aspect_ratio="9:16")),
        reply(use("generate_video", prompt="Wide shot: @mara climbs the stairs.", references=["@mara"], duration_seconds=6, model="standard",
                  resolution="720p", save_to={"section": "Shots", "name": "S01 SH01 T1", "tag": "@s01-sh01-t1"})),
        reply(use("update_plan", items=[{"id": "bible", "title": "Bible", "status": "done"}, {"title": "Shots", "status": "active"}])),
        reply(say("Mara is in the library, and the first shot is ready.")),
    )
    assert message(client, film["id"], "Make a film about Mara").status_code == 202

    log = events(client, film["id"])
    assert log["running"] is False
    assert [e["kind"] for e in log["events"]] == [
        "user_message", "text",
        "tool_start", "library", "tool_end", "tool_start", "library", "tool_end",
        "thinking", "tool_start", "library", "tool_end",
        "tool_start", "tool_end",
        "tool_start", "library", "tool_end",
        "tool_start", "plan", "tool_end",
        "text", "usage", "turn_end",
    ]
    texts = [(e["kind"], e["data"]["text"]) for e in log["events"] if e["kind"] in ("text", "thinking")]
    assert texts == [("text", "I'll set up the library."), ("thinking", "Making her look."),
                     ("text", "Mara is in the library, and the first shot is ready.")], "an empty block is not shown"
    assert all(e["data"]["block"] and "partial" not in e["data"] for e in log["events"] if e["kind"] in ("text", "thinking"))
    ends = [e["data"] for e in log["events"] if e["kind"] == "tool_end"]
    assert all(end["ok"] for end in ends), ends
    assert ends[2]["summary"] == "2 images saved to @mara, about 42 credits" and len(ends[2]["media"]) == 2
    assert ends[3]["summary"] == "1 image, about 21 credits", "an image not saved anywhere"
    assert ends[4]["summary"] == "1 video saved to @s01-sh01-t1, about 326 credits"

    # Every file the conversation shows is kept by where it is and signed for each reading of the log
    signed = "https://storage.example.test/"
    assert all(set(item) == {"kind", "url", "name", "made_with"} and item["url"].startswith(signed) for end in ends[2:5] for item in end["media"])
    assert [item["name"] for end in ends[2:5:2] for item in end["media"]] == ["Mara", "Mara", "S01 SH01 T1"], (
        "a result is named as the library names the entry it was kept in"
    )
    loose = next(path for path in store.files if "/generations/" in path)
    assert ends[3]["media"][0]["name"] == service_module.stored_name(loose) and ends[3]["media"][0]["name"] in loose, (
        "and one kept nowhere by its file's name"
    )
    entries = [e["data"]["asset"] for e in log["events"] if e["kind"] == "library" and "asset" in e["data"]]
    assert [len(entry["media"]) for entry in entries] == [0, 2, 1], "an entry as each event left it"
    assert all(set(item) == {"kind", "url", "name", "size", "made_with"} and item["url"].startswith(signed) for entry in entries for item in entry["media"])
    assert entries[1]["thumbnail_url"] == entries[1]["media"][0]["url"] and entries[0]["thumbnail_url"] is None
    kept = [row["data"] for row in store.tables["project_events"].values() if row["kind"] in ("tool_end", "library")]
    files = [item for data in kept for item in [*data.get("media", []), *data.get("asset", {}).get("media", [])]]
    assert len(files) == 7 and all("url" not in item and item["path"] in store.files for item in files), (
        "the log keeps where a file is, never a link that expires"
    )
    assert "token=signed" not in json.dumps([row["data"] for row in store.tables["project_events"].values()])
    unsaved = next(path for path in store.files if "/generations/" in path)
    held = store.files.pop(unsaved)
    again = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"]
    assert again[3]["media"] == [] and len(again[2]["media"]) == 2, "a result whose file is gone is left out"
    store.files[unsaved] = held
    starts = [e["data"] for e in log["events"] if e["kind"] == "tool_start"]
    assert starts[0] == {"call_id": starts[0]["call_id"], "tool": "set_library_sections", "title": "Arranging the library", "activity": "processing"}
    assert starts[2]["title"] == "Generating 2 images" and starts[2]["activity"] == "creating"
    assert [start["call_id"] for start in starts] == [end["call_id"] for end in ends], "each call's end follows its own start"
    usage = next(e["data"] for e in log["events"] if e["kind"] == "usage")
    assert usage == {"input_tokens": 600, "uncached_tokens": 600, "cache_read_tokens": 0, "cache_write_tokens": 0,
                     "output_tokens": 120, "cost_usd": 0.006, "seconds": usage["seconds"], **waited(usage), "agents": 0,
                     "loop": "claude_sdk", "model": "claude-opus-5-6", "credits": 0.72}, (
        "the cost line names the loop and the model that answered, and what the turn was charged"
    )

    # fal was asked for the right models, the references as positional names and signed links
    (sheet_model, sheet), (still_model, still), (shot_model, shot) = fal.calls
    assert sheet_model == IMAGE_MODELS["nano-banana-2"][0] and "image_urls" not in sheet and sheet["num_images"] == 2
    assert still_model == IMAGE_MODELS["quick"][1] and still["aspect_ratio"] == "9:16"
    assert still["prompt"] == "@Image1 at the lamp\n\n@Image1 is Mara."
    assert shot_model == VIDEO_MODELS["standard"][1] and shot["duration"] == "6" and shot["resolution"] == "720p"
    assert shot["prompt"] == "Wide shot: @Image1 climbs the stairs.\n\n@Image1 is Mara."
    assert shot["image_urls"] == still["image_urls"] and shot["image_urls"][0].startswith("https://storage.example.test/")

    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()
    assert library["sections"] == ["Characters", "Shots"]
    mara, take = library["assets"]
    assert (mara["tag"], mara["description"], mara["metadata"]) == ("@mara", "A lighthouse keeper", {"approved": False})
    assert [m["kind"] for m in mara["media"]] == ["image", "image"] and mara["thumbnail_url"]
    assert (take["tag"], take["section"], [m["kind"] for m in take["media"]]) == ("@s01-sh01-t1", "Shots", ["video"])
    assert any(path.startswith(f"{ALICE.id}/{film['id']}/generations/") for path in store.files), "the unsaved image is kept beside"
    plan = client.get(f"/v1/projects/{film['id']}", headers=auth("alice-token")).json()["project"]["plan"]
    assert plan == [{"id": "bible", "title": "Bible", "status": "done"}, {"id": "2", "title": "Shots", "status": "active"}]

    # The loop is given Moody's prompt and tools, and none of its own file or shell tools
    requests = model.requests
    assert len(requests) == 6
    prompt = requests[0]["system"][0]["text"]
    assert "Discipline: Media" in prompt and "Its kinds: Film & TV, Social Media, Vertical Shows" in prompt and f"projects/{film['id']}" not in prompt
    assert "Kind: Film & TV" in said(requests[0])[1], "which kind the project is, is its state: it can be chosen after the project is made"
    assert "SKILL-TEXT" not in prompt, "no skill's text is in the prompt: the loop loads one when the work calls for it"
    assert all(r["system"] == requests[0]["system"] for r in requests)
    assert requests[0]["tools"] == ["Agent", "WebSearch", "WebFetch", "Skill", "Read", *(f"{PREFIX}{name}" for name in TOOL_NAMES if name not in ("ads", "brand_kit"))]
    words, state = said(requests[0])
    assert words == "Make a film about Mara" and "Library sections: Characters, Environments, Props" in state
    assert "What was said in this project before" not in state, "a project's first turn has nothing before it"

    # The conversation is the loop's session, kept in the database as it is written
    session = store.tables["projects"][film["id"]]["agent_session"]
    options = model.options[0]
    assert (options.session_id, options.resume) == (session, None) and uuid.UUID(session)
    rows = [row for row in store.tables["agent_transcripts"].values() if row["project_id"] == film["id"]]
    assert {row["session_id"] for row in rows} == {session} and {row["subpath"] for row in rows} == {""}
    assert [row["entry"]["message"]["role"] for row in rows] == ["user"] + ["assistant", "user"] * 5 + ["assistant"]

    # The next turn resumes it, from the database alone, with the project's state as it is now
    model.script(reply(say("Shot two next.")))
    message(client, film["id"], "Great, next shot")
    assert (model.options[1].session_id, model.options[1].resume) == (None, session)
    later = model.requests[-1]["messages"]
    assert later[:-1] == [row["entry"]["message"] for row in rows], "the model is sent the conversation as the database kept it"
    words, state = said(model.requests[-1])
    assert words == "Great, next shot"
    assert "- [done] Bible (id bible)" in state and "- @mara: Mara (Characters; 2 image)" in state
    assert "- @s01-sh01-t1: S01 SH01 T1 (Shots; 1 video)" in state and "Library sections: Characters, Shots" in state
    assert "What was said in this project before" not in state, "a resumed session remembers; it is told nothing twice"


def test_ask_user_ends_the_turn_and_the_answer_starts_the_next_on_the_same_session(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    question = use("ask_user", question="Do you have a script, or shall we write one?", options=["I have one", "Let's write one"],
                   recommended="Let's write one")
    model.script(reply(say("Let's begin."), use("library_list"), question), reply(say("This is never asked for.")))
    message(client, film["id"], "Hi")
    log = events(client, film["id"])
    assert [e["kind"] for e in log["events"]] == [
        "user_message", "text", "tool_start", "tool_end", "tool_start", "ask", "tool_end", "usage", "turn_end"]
    asked = next(e["data"] for e in log["events"] if e["kind"] == "ask")
    assert asked == {"question": "Do you have a script, or shall we write one?", "options": ["I have one", "Let's write one"],
                     "recommended": "Let's write one", "decide_seconds": DECIDE_SECONDS}, "the question carries the answer the agent would give"
    assert log["running"] is False and len(model.requests) == 1, "the turn ended at the question: no machine waits for the person"

    model.steps.clear()
    model.script(reply(say("Then let's write it together.")))
    message(client, film["id"], "Let's write one")
    assert model.options[1].resume == model.options[0].session_id
    request = model.requests[-1]["messages"]
    assert request[1]["content"][-1] == question and "The question is with the person now" in tool_results({"messages": request[:3]})[question["id"]]["content"]
    assert said(model.requests[-1])[0] == "Let's write one", "the answer is the next turn's message"


def test_one_question_ends_a_turn_and_a_second_in_it_is_refused(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    first = use("ask_user", question="Color or black and white?", options=["Color", "Black and white"], recommended="Color")
    second = use("ask_user", question="How long?", options=["Short", "Feature"], recommended="Short")
    turn = SimpleNamespace(asked=False, questioned=False, event=lambda kind, data: None, dial=lambda key: DECIDE_SECONDS)
    assert studio.agent.tool_ask_user(turn, **first["input"]).ends_turn
    with pytest.raises(Refused, match="one question at a time"):
        studio.agent.tool_ask_user(turn, **second["input"])
    assert Result("x", "y").ends_turn is False, "a tool's result ends the turn only where it says so"

    model.script(reply(first))
    message(client, film["id"], "Hi")
    assert kinds(client, film["id"]).count("ask") == 1


def test_a_question_about_texts_is_sent_back_while_only_a_library_line_is_on_screen(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    kept = use("library_upsert", section="Rules", name="Posting rule")
    card = use("ask_user", question="Should I post it with these texts to Discord and X?", options=["Post to both", "Discord only"], public=True)
    model.script(reply(kept, card), reply(say("Discord title: Dev Diary #2. X post: The first run is in."), card))
    message(client, film["id"], "Post the first one")
    told = tool_results(model.requests[1])[card["id"]]
    assert told["is_error"] and told["content"] == agent_module.UNSHOWN_REFERENT, "a line naming a library entry is not the texts"
    shown = kinds(client, film["id"])
    assert shown.count("ask") == 1 and shown.index("text") < shown.index("ask"), "the texts reach the person before the question"

    # A request for words is answered in words before any card, as a question is
    model.steps.clear()
    model.script(reply(card), reply(say("Discord title: Dev Diary #2.")))
    message(client, film["id"], "Okay, let's post the first one, but first give me the title for Discord")
    assert tool_results(model.requests[-1])[card["id"]]["content"] == agent_module.UNANSWERED


def test_a_question_the_person_asks_is_answered_in_words_before_any_card_and_a_card_in_its_place_is_sent_back(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    card = use("ask_user", question="How do you want to get the pictures?", options=["From the engine", "Keep the stand-ins"])
    model.script(reply(card), reply(say("They are generated pictures, not captures from the engine.")))
    message(client, film["id"], "How are we getting the pictures now")
    told = tool_results(model.requests[1])[card["id"]]
    assert told["is_error"] and told["content"] == agent_module.UNANSWERED, "the card stood in for the answer"
    assert "ask" not in kinds(client, film["id"]), "no card reached the person"

    # Once the answer is written, a decision that is theirs may follow it in the same turn
    model.steps.clear()
    model.script(reply(say("They are generated pictures, not captures from the engine."), card))
    message(client, film["id"], "But did you make them in the engine?")
    assert kinds(client, film["id"]).count("ask") == 1 and len(model.requests) == 3

    # A message that asks nothing leaves a question free to come first, and a request worded as one only needs a line
    for words, asks in (("Make the poster", False), ("Wait for the real ones", False), ("ok, what next", True),
                        ("Can you make it warmer", True), ("Again... why is it gray?", True), ("Keep the second one", False),
                        ("Let's post it, but first give me the title", True), ("Tell me which ones", True)):
        assert bool(agent_module.ASKING.search(words)) is asks, words


def test_a_question_may_name_the_option_the_agent_would_choose_and_one_named_wrongly_is_sent_back(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    other = use("ask_user", question="Color or black and white?", options=["Color", "Black and white"], recommended="Sepia")
    marked = use("ask_user", question="Color or black and white?", options=["Color (Recommended for a comedy)", "Black and white"],
                 recommended="Color (Recommended for a comedy)")
    spaced = use("ask_user", question="Color or black and white?", options=["Color", "Black and white"], recommended=" Black and white ")
    model.script(reply(other), reply(marked), reply(spaced))
    message(client, film["id"], "Hi")
    told = [next(iter(tool_results(request).values())) for request in model.requests[1:]]
    assert all(result["is_error"] for result in told) and len(model.requests) == 3, "each is answered, and the turn goes on"
    assert "recommended has to be one of the options, written exactly as it is there: Color / Black and white" in told[0]["content"]
    assert "An option's text is only the option" in told[1]["content"] and "name that option in recommended" in told[1]["content"]
    log = events(client, film["id"])["events"]
    assert [e["data"] for e in log if e["kind"] == "ask"] == [
        {"question": "Color or black and white?", "options": ["Color", "Black and white"], "recommended": "Black and white",
         "decide_seconds": DECIDE_SECONDS}
    ], "one question reached the person, its recommendation as the option is written"
    assert [e["kind"] for e in log][-3:] == ["tool_end", "usage", "turn_end"]

    # A question the agent has no preference on names none, and reaches the person as it is
    model.steps.clear()
    model.script(reply(use("ask_user", question="What is the story?", options=["I have a script", "I have an idea"])))
    message(client, film["id"], "Black and white")
    asked = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "ask"]
    assert asked[-1] == {"question": "What is the story?", "options": ["I have a script", "I have an idea"]}


def test_a_question_or_card_the_page_can_answer_as_it_stands_decides_itself_and_one_others_will_see_waits(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    asks = [
        (use("ask_user", question="Color or black and white?", options=["Color", "Black and white"], recommended="Color"), True),
        (use("ask_user", question="Post the trailer now?", options=["Post it", "Not yet"], recommended="Post it", public=True), False),
        (use("ask_user", question="What is the story?", options=["I have a script", "I have an idea"]), False),
    ]
    for question, _ in asks:
        model.script(reply(question))
        message(client, film["id"], "Go on")
    asked = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "ask"]
    assert [("decide_seconds" in data) for data in asked] == [decides for _, decides in asks]
    assert asked[0]["decide_seconds"] == DECIDE_SECONDS and asked[1]["recommended"] == "Post it", (
        "a public question keeps its recommendation and waits"
    )

    chosen = {"type": "pick", "id": "lead", "options": ["Mara", "Iris"], "value": "Iris"}
    unchosen = {"type": "pick", "id": "lead", "options": ["Mara", "Iris"]}
    cards = [
        (use("show_ui", title="Cast the lead", components=chosen, submit="Cast her"), True),
        (use("show_ui", title="Cast the lead", components=unchosen, submit="Cast her"), False),
        (use("show_ui", title="Where it goes", components=chosen, submit="Post it", public=True), False),
        (use("show_ui", title="A sketch", html="<script>moody.setState(1)</script>", submit="Keep it"), False),
    ]
    model.script(reply(*(card for card, _ in cards)), reply(say("Pick when you like.")))
    message(client, film["id"], "Show me")
    shown = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "ui"]
    assert [("decide_seconds" in data) for data in shown] == [decides for _, decides in cards]
    assert shown[0]["decide_seconds"] == DECIDE_SECONDS


def test_a_tool_input_that_fails_its_schema_is_answered_not_run(studio):
    client, model, fal = studio.client, studio.model, studio.fal
    film = new_project(client)
    bad = use("generate_image", prompt="A lighthouse", count="two")
    cut = use("library_upsert", section="Characters")
    model.script(reply(bad), reply(cut), reply(use("nonsense")), reply(say("Sorry.")))
    message(client, film["id"], "Make a picture")
    assert fal.calls == []
    first, second, third = (tool_results(r) for r in model.requests[1:])
    assert first[bad["id"]]["is_error"] and "Input validation error" in first[bad["id"]]["content"] and "'two'" in first[bad["id"]]["content"]
    assert second[cut["id"]]["is_error"] and "'name' is a required property" in second[cut["id"]]["content"]
    assert third and all(result["is_error"] for result in third.values())
    log = events(client, film["id"])["events"]
    assert [e["kind"] for e in log] == ["user_message", "tool_start", "tool_end", "tool_start", "tool_end", "text", "usage", "turn_end"]
    ends = [e["data"] for e in log if e["kind"] == "tool_end"]
    assert not any(end["ok"] for end in ends) and "Input validation error" in ends[0]["summary"], "the page sees the call fail"
    assert client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"] == []


def test_a_turn_the_model_could_not_finish_ends_with_an_error_the_person_can_read(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    told = lambda: [e["data"]["message"] for e in events(client, film["id"])["events"] if e["kind"] == "error"]
    model.script(reply(say("I can't help with that."), stop="refusal"))
    message(client, film["id"], "Something")
    assert kinds(client, film["id"])[-3:] == ["error", "usage", "turn_end"] and "declined" in told()[-1]
    model.script(Reply(content=[], error="rate_limit"))
    message(client, film["id"], "Again")
    assert told()[-1] == "The model is busy right now. Try again in a minute."
    assert not any("API Error" in e["data"].get("text", "") for e in events(client, film["id"])["events"]), "the loop's own words for a failure are not the agent's"
    model.script(Reply(content=[], error="server_error"))
    message(client, film["id"], "Again")
    assert told()[-1] == "The model could not be reached. Try again."

    # A loop that breaks is told too, and none of these names a limit of the person's
    assert not any("limit" in e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "error")
    model.may_run_dry = True
    message(client, film["id"], "The script is empty, which breaks the loop")
    assert told()[-1] == "Something went wrong on our side, and this turn stopped."
    assert kinds(client, film["id"])[-3:] == ["usage", "error", "turn_end"] and events(client, film["id"])["running"] is False


def test_the_engine_tools_act_in_the_projects_own_running_engine(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 3
    film = new_project(client)
    other = new_project(client, name="Other")
    elsewhere = client.post(f"/v1/projects/{other['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["engine"]
    mara = client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"),
                       json={"section": "Characters", "name": "Mara", "tag": "@mara"}).json()["asset"]
    client.post(f"/v1/projects/{film['id']}/library/{mara['id']}/media", headers=auth("alice-token"),
                files={"file": ("sheet.png", b"png", "image/png")})
    started = use("engine_start", app="filmcraft", tier="cpu")

    def drive(request: dict[str, Any]) -> Reply:
        engine = json.loads(tool_results(request)[started["id"]]["content"])
        assert engine["status"] == "running" and engine["project_id"] == film["id"]
        eid = engine["id"]
        return reply(
            use("filmcraft", engine_id=eid, method="engine.execute", params={"command": "file.save", "params": {}}),
            use("engine_screenshot", engine_id=eid),
            use("engine_import", engine_id=eid, tags=["@mara"]),
            use("engine_exec", engine_id=eid, command="ls library"),
            use("engine_list"),
            use("engine_stop", engine_id=elsewhere["id"]),
            use("engine_stop", engine_id=eid),
        )

    model.script(reply(started), drive, reply(say("Saved and stopped.")))
    message(client, film["id"], "Open FilmCraft")

    session, _, _ = launcher.started[1]
    assert session["app"] == "filmcraft" and session["project_id"] == film["id"]
    assert launcher.calls == [("sb-2", "filmcraft", "engine.execute", {"command": "file.save", "params": {}})]
    (sandbox, script), (_, listing) = launcher.commands
    assert sandbox == "sb-2" and listing == "ls library"
    folder = f"/home/ubuntu/workspace/projects/{film['id']}/library/mara/"
    assert folder in script and "https://storage.example.test/" in script and script.startswith("set -e")
    results = list(tool_results(model.requests[2]).values())
    assert [r.get("is_error", False) for r in results] == [False, False, False, False, False, True, False]
    picture = results[1]["content"][0]
    assert picture["type"] == "image" and base64.b64decode(picture["source"]["data"]) == launcher.screenshot("sb-2")
    assert json.loads(results[2]["content"])["files"] == [f"{folder}01-sheet.png"]
    assert "No such engine in this project" in results[5]["content"]
    assert launcher.stopped == ["sb-2"], "the other project's engine was left alone"
    engine_events = [e["data"]["engine"]["status"] for e in events(client, film["id"])["events"] if e["kind"] == "engine"]
    assert engine_events == ["starting", "running", "ended"]


def start_engine(studio: SimpleNamespace, project_id: str, app: str = "filmcraft", token: str = "alice-token", runs: str | None = None) -> dict[str, Any]:
    """Start an engine of a project; `runs` makes it one of an app that is not on offer yet, by its row."""
    response = studio.client.post(f"/v1/projects/{project_id}/engines", headers=auth(token), json={"app": app, "tier": "cpu"})
    assert response.status_code == 200, response.text
    engine = response.json()["engine"]
    if runs:
        studio.store.sessions[engine["id"]]["app"] = runs
    return engine


def tools_shown(client: TestClient, project_id: str) -> list[tuple[str, str, bool]]:
    """Each call the page was shown, in order: its title, its summary, and whether it worked."""
    shown = events(client, project_id)["events"]
    ends = {event["data"]["call_id"]: event["data"] for event in shown if event["kind"] == "tool_end"}
    return [
        (event["data"]["title"], ends[event["data"]["call_id"]]["summary"], ends[event["data"]["call_id"]]["ok"])
        for event in shown
        if event["kind"] == "tool_start"
    ]


def test_engine_call_reaches_the_command_channel_of_whichever_app_an_engine_runs(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    for user in (ALICE, BOB):
        store.moody_ensure_profile(user.id, user.email, 60)["max_sessions"] = 5
    launcher.channels = {"filmcraft", "soundcraft", "cadcraft"}
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    score = start_engine(studio, film["id"], runs="soundcraft")
    plan = start_engine(studio, film["id"], runs="cadcraft")
    scene = start_engine(studio, film["id"], app="blender")
    bobs = start_engine(studio, new_project(client, "bob-token")["id"], token="bob-token")
    model.script(
        reply(
            use("engine_call", engine_id=cut["id"], method="timeline.place", params={"clip": "a"}),
            use("engine_call", engine_id=score["id"], method="transport.play"),
            use("engine_call", engine_id=plan["id"], method="document.export", params={"format": "step"}),
            use("engine_call", engine_id=scene["id"], method="scene.save"),
            use("engine_call", engine_id=bobs["id"], method="timeline.place"),
            use("filmcraft", engine_id=score["id"], method="timeline.place"),
            use("engine_list"),
        ),
        reply(say("Done.")),
    )
    message(client, film["id"], "Play it")

    assert launcher.calls == [
        ("sb-1", "filmcraft", "timeline.place", {"clip": "a"}),
        ("sb-2", "soundcraft", "transport.play", None),
        ("sb-3", "cadcraft", "document.export", {"format": "step"}),
    ], "each call went to its engine's own app, and none to the engine without a channel or to another user's"
    results = list(tool_results(model.requests[1]).values())
    assert [r.get("is_error", False) for r in results] == [False, False, False, True, True, True, False]
    assert json.loads(results[1]["content"]) == {"ok": True, "app": "soundcraft", "method": "transport.play"}
    assert "This engine has no command channel" in results[3]["content"] and "engine_exec" in results[3]["content"]
    assert "No such" in results[4]["content"]
    assert results[5]["content"] == "That engine is not FilmCraft."
    listed = {engine["id"]: engine["command_channel"] for engine in json.loads(results[6]["content"])}
    assert listed == {cut["id"]: True, score["id"]: True, plan["id"]: True, scene["id"]: False}
    assert tools_shown(client, film["id"])[:6] == [
        ("FilmCraft: timeline.place", "FilmCraft: timeline.place done", True),
        ("SoundCraft: transport.play", "SoundCraft: transport.play done", True),
        ("CADCraft: document.export", "CADCraft: document.export done", True),
        ("Blender: scene.save", results[3]["content"], False),
        ("Engine: timeline.place", results[4]["content"], False),
        ("FilmCraft: timeline.place", "That engine is not FilmCraft.", False),
    ]


def test_a_command_channel_call_is_titled_by_the_command_engine_execute_runs(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 3
    launcher.channels = {"filmcraft", "soundcraft"}
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    score = start_engine(studio, film["id"], runs="soundcraft")
    model.script(
        reply(
            use("filmcraft", engine_id=cut["id"], method="engine.execute", params={"command": "timeline.place", "params": {"clip": "a"}}),
            use("engine_call", engine_id=score["id"], method="engine.execute", params={"command": "transport.play"}),
            use("engine_call", engine_id=cut["id"], method="engine.execute", params={}),
            use("engine_call", engine_id=cut["id"], method="project.inspect", params={"command": "file.save"}),
        ),
        reply(say("Done.")),
    )
    message(client, film["id"], "Place it")

    assert [method for _, _, method, _ in launcher.calls] == ["engine.execute"] * 3 + ["project.inspect"], "the calls ran as given"
    assert tools_shown(client, film["id"]) == [
        ("FilmCraft: timeline.place", "FilmCraft: timeline.place done", True),
        ("SoundCraft: transport.play", "SoundCraft: transport.play done", True),
        ("FilmCraft: engine.execute", "FilmCraft: engine.execute done", True),
        ("FilmCraft: project.inspect", "FilmCraft: project.inspect done", True),
    ], "each call is named by the command engine.execute ran, and only engine.execute is read for one"


def test_a_command_channels_answer_reaches_the_model_without_the_picture_it_carries(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    launcher.channels = {"cadcraft"}
    plan = new_project(client, name="Room", discipline="architecture", format="Interior")
    engine = start_engine(studio, plan["id"], app="cadcraft")
    picture = base64.b64encode(os.urandom(30_000)).decode()
    prose = "The wall on grid line A is 4600 long. " * 60
    rendered = {"bytes": 30_000, "path": "previews/plan.png", "pngBase64": picture, "note": prose, "pages": [{"thumb": picture}], "width": 1500}
    launcher.engine_call = lambda sandbox, app, method, params: rendered
    model.script(reply(use("engine_call", engine_id=engine["id"], method="ui.render", params={"path": "previews/plan.png"})), reply(say("Shown.")))
    message(client, plan["id"], "Show the plan")

    (result,) = tool_results(model.requests[1]).values()
    told = json.loads(result["content"])
    left_out = f"[{len(picture)} characters of base64 left out]"
    assert told == {**rendered, "pngBase64": left_out, "pages": [{"thumb": left_out}]}, "the facts around the picture arrive whole, words included"
    assert len(result["content"]) < 4000 and "[cut]" not in result["content"]
    assert without_encoded_files("QUJD" * 100) == "QUJD" * 100, "a short string is not a file"


def test_engine_files_lists_the_project_folder_as_an_engine_sees_it(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    engine = start_engine(studio, film["id"])
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    launcher.answers += [
        ("./handoff/missing", (44, "")),
        ("find", (0, "f\t2048\t1795582875.75\tplan v2.glb\nd\t4096\t1795582800.0\ttextures\nf\t17\t1795582000.0\tNOTES.md\nnot an entry\n")),
    ]
    model.script(
        reply(
            use("engine_files", engine_id=engine["id"], path="handoff/cadcraft-to-blender"),
            use("engine_files", engine_id=engine["id"]),
            use("engine_files", engine_id=engine["id"], path=f"{folder}/handoff/cadcraft-to-blender/"),
            use("engine_files", engine_id=engine["id"], path="handoff/missing"),
            use("engine_files", engine_id=engine["id"], path="../another-project"),
            use("engine_files", engine_id=engine["id"], path="/etc"),
        ),
        reply(say("It is there.")),
    )
    message(client, film["id"], "Is the plan there?")

    results = list(tool_results(model.requests[1]).values())
    assert [r.get("is_error", False) for r in results] == [False, False, False, True, True, True]
    assert json.loads(results[0]["content"]) == {
        "folder": folder,
        "path": "handoff/cadcraft-to-blender",
        "entries": [
            {"name": "NOTES.md", "kind": "file", "size": 17, "modified": "2026-11-25T04:46:40+00:00"},
            {"name": "plan v2.glb", "kind": "file", "size": 2048, "modified": "2026-11-25T05:01:15+00:00"},
            {"name": "textures", "kind": "folder", "modified": "2026-11-25T05:00:00+00:00"},
        ],
    }
    assert json.loads(results[1]["content"])["path"] == "" and json.loads(results[2]["content"])["path"] == "handoff/cadcraft-to-blender"
    assert "There is no handoff/missing" in results[3]["content"]
    assert "outside the project's folder" in results[4]["content"] and "outside the project's folder" in results[5]["content"]
    commands = [command for _, command in launcher.commands]
    assert len(commands) == 4, "a path outside the folder never reaches the machine"
    assert all(command.startswith(f"cd {folder} ") for command in commands)
    # The reads of one step run at once, so the machine hears them in no set order
    assert any("find ./handoff/cadcraft-to-blender -mindepth 1 -maxdepth 1" in command for command in commands)
    assert any("find ./ -mindepth 1" in command for command in commands)
    assert ("Listing handoff/cadcraft-to-blender", "3 entries in handoff/cadcraft-to-blender", True) in tools_shown(client, film["id"])


# How a probe's ffprobe line ends, after the path of the file it reads
PROBED = " 2>/dev/null || true"
MB = 1024 * 1024
PNG = {"streams": [{"codec_type": "video", "codec_name": "png", "width": 1920, "height": 1080}], "format": {"format_name": "png_pipe"}}
WAV = {
    "streams": [{"codec_type": "audio", "codec_name": "pcm_s24le", "sample_rate": "48000", "channels": 2}],
    "format": {"format_name": "wav", "duration": "5.000000"},
}
H264 = {
    "streams": [
        {"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p", "width": 1280, "height": 720},
        {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2},
    ],
    "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "duration": "12.480000"},
}
PRORES = {
    "streams": [{"codec_type": "video", "codec_name": "prores", "pix_fmt": "yuv422p10le", "width": 3840, "height": 2160}],
    "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "duration": "2.000000"},
}


def probe(path: str, size: int, answer: dict[str, Any] | None) -> tuple[str, tuple[int, str]]:
    """What an engine answers a preview's probe of a file: its size, and ffprobe's words or that it has no ffmpeg."""
    return f"{shlex.quote('./' + path)}{PROBED}", (0, f"{size}\n{'NO-FFMPEG' if answer is None else json.dumps(answer)}\n")


def previews(client: TestClient, project_id: str) -> list[dict[str, Any]]:
    """The previews the page was shown, in order."""
    return [event["data"] for event in events(client, project_id)["events"] if event["kind"] == "preview"]


def stored_previews(studio: SimpleNamespace, project_id: str) -> dict[str, tuple[bytes, str]]:
    """The files the bucket holds under the project's previews folder, by their names without the random start."""
    prefix = f"{ALICE.id}/{project_id}/previews/"
    return {path[len(prefix) + 13 :]: kept for path, kept in studio.store.files.items() if path.startswith(prefix)}


def with_config(studio: SimpleNamespace, **changes: Any) -> None:
    """Configure the deployment anew, and its registry of models, which keeps the configuration it was made with."""
    studio.sessions.config = replace(studio.sessions.config, **changes)
    studio.sessions.models = Models(CATALOG.data, studio.sessions.config)


def test_a_preview_shows_each_kind_of_file_as_a_card_and_tells_the_model_only_its_facts(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    launcher.answers += [
        probe("previews/frame.png", 240_000, PNG),
        probe("previews/chorus.wav", 1_440_078, WAV),
        probe("previews/cut.mp4", 3 * MB, H264),
        probe("previews/plan.pdf", 88_000, {"streams": [{"codec_type": "video", "codec_name": "ansi"}]}),
        ("ebur128", (1, "    I:         -14.2 LUFS\n    Peak:       -1.1 dBFS\n")),
    ]
    model.script(
        reply(
            use("preview", engine_id=eid, path="previews/frame.png", caption="Shot 3 after the grade"),
            use("preview", engine_id=eid, path="previews/chorus.wav", caption="The chorus with the new bass"),
            use("preview", engine_id=eid, path=f"{folder}/previews/cut.mp4", caption="The first twelve seconds of the cut"),
            use("preview", engine_id=eid, paths=["previews/plan.pdf", "previews/frame.png"], caption="The plan and the frame it is for"),
        ),
        reply(say("Shown.")),
    )
    message(client, film["id"], "Show me where it is")

    results = list(tool_results(model.requests[1]).values())
    assert not any(r.get("is_error") for r in results), results
    assert all(isinstance(r["content"], str) for r in results), "the model is given no pixels and no sound unless it asks to look"
    frame, chorus, cut, pair = (json.loads(r["content"]) for r in results)
    assert frame["shown"] == "Shot 3 after the grade" and "look: true" in frame["note"]
    assert frame["files"] == [{"path": "previews/frame.png", "kind": "image", "size": "234 KB", "width": 1920, "height": 1080, "codec": "png"}]
    assert chorus["files"] == [{
        "path": "previews/chorus.wav", "kind": "audio", "size": "1.4 MB", "seconds": 5.0, "codec": "pcm_s24le",
        "sample_rate": 48000, "channels": 2, "loudness_lufs": -14.2, "true_peak_dbfs": -1.1,
    }]
    assert cut["files"][0]["seconds"] == 12.48 and cut["files"][0]["width"] == 1280 and "shown_as" not in cut["files"][0]
    assert [f["kind"] for f in pair["files"]] == ["file", "image"], "a PDF is a file whatever ffprobe makes of it"

    shown = previews(client, film["id"])
    link = f"https://storage.example.test/{ALICE.id}/{film['id']}/previews/"
    assert [(p["caption"], p["engine_id"], p["compare"]) for p in shown] == [
        ("Shot 3 after the grade", eid, False), ("The chorus with the new bass", eid, False),
        ("The first twelve seconds of the cut", eid, False), ("The plan and the frame it is for", eid, False),
    ]
    items = [item for p in shown for item in p["items"]]
    assert all(item["url"].startswith(link) and "path" not in item for item in items)
    assert [{k: v for k, v in item.items() if k != "url"} for item in items] == [
        {"kind": "image", "name": "frame.png", "width": 1920, "height": 1080},
        {"kind": "audio", "name": "chorus.wav", "seconds": 5.0},
        {"kind": "video", "name": "cut.mp4", "seconds": 12.48, "width": 1280, "height": 720, "sound": "aac"},
        {"kind": "file", "name": "plan.pdf"},
        {"kind": "image", "name": "frame.png", "width": 1920, "height": 1080},
    ]
    kept = stored_previews(studio, film["id"])
    assert {name: kind for name, (_, kind) in kept.items()} == {
        "frame.png": "image/png", "chorus.wav": "audio/x-wav", "cut.mp4": "video/mp4", "plan.pdf": "application/pdf",
    }
    assert kept["cut.mp4"][0] == b"bytes of cut.mp4" and (launcher.reads[2] == ("sb-1", f"{folder}/previews/cut.mp4"))
    commands = [command for _, command in launcher.commands]
    assert not any(" -c:v " in command or " -c:a " in command for command in commands), "light files browsers play are shown as they are"
    assert client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"] == []
    assert not studio.store.tables["assets"], "a preview is never a library entry"
    kinds = [event["kind"] for event in events(client, film["id"])["events"]]
    assert kinds[1:4] == ["tool_start", "preview", "tool_end"] and "library" not in kinds
    assert tools_shown(client, film["id"])[1] == ("Preparing a preview", "Showed 1 audio: The chorus with the new bass", True)
    assert tools_shown(client, film["id"])[3][1] == "Showed 1 file, 1 image: The plan and the frame it is for"


def test_a_before_and_after_pair_is_two_files_of_one_kind(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [probe(f"previews/{name}", 200_000, answer) for name, answer in (("before.png", PNG), ("after.png", PNG), ("mix.wav", WAV))]
    model.script(
        reply(
            use("preview", engine_id=eid, paths=["previews/before.png", "previews/after.png"], caption="The sky, before and after the grade", compare=True),
            use("preview", engine_id=eid, path="previews/after.png", caption="Only one", compare=True),
            use("preview", engine_id=eid, paths=["previews/before.png", "previews/mix.wav"], caption="Two kinds", compare=True),
            use("preview", engine_id=eid, caption="Nothing named"),
            use("preview", engine_id=eid, paths=["previews/after.png"] * 13, caption="Too many"),
        ),
        reply(say("Shown.")),
    )
    message(client, film["id"], "Compare them")

    results = list(tool_results(model.requests[1]).values())
    assert [r.get("is_error", False) for r in results] == [False, True, True, True, True]
    assert "exactly two files" in results[1]["content"] and "of one kind" in results[2]["content"]
    assert "Name the file" in results[3]["content"] and "at most 12 files" in results[4]["content"]
    (pair,) = previews(client, film["id"])
    assert pair["compare"] is True and [item["name"] for item in pair["items"]] == ["before.png", "after.png"]
    assert len(stored_previews(studio, film["id"])) == 2, "a refused preview stores nothing"
    assert tools_shown(client, film["id"])[0][1] == "Showed 2 images as before and after: The sky, before and after the grade"


def test_a_heavy_file_is_shown_as_a_lighter_copy_the_engine_encodes_and_the_original_is_left_alone(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    launcher.answers += [
        probe("bounces/full mix.wav", 310 * MB, WAV),
        probe("exports/shot 3.mov", 5 * MB, PRORES),
        probe("renders/hero.exr", 60 * MB, {"streams": [{"codec_type": "video", "codec_name": "exr", "width": 4096, "height": 2160}]}),
        probe("renders/broken.mov", 5 * MB, PRORES | {"format": {"duration": "9"}}),
        ("-c:a aac -b:a 160k", (0, "6200000\n")),
        ("ebur128", (1, "    I:         -9.8 LUFS\n    Peak:       0.3 dBFS\n")),
        ("broken.mov -vf", (1, "Invalid data found when processing input\n")),
        ("-c:v libx264", (0, "480000\n")),
        ("-c:v libwebp", (0, "350000\n")),
    ]
    model.script(
        reply(
            use("preview", engine_id=eid, path="bounces/full mix.wav", caption="The whole track, mastered"),
            use("preview", engine_id=eid, path="exports/shot 3.mov", caption="The dissolve into shot 3"),
            use("preview", engine_id=eid, path="renders/hero.exr", caption="The hero render"),
            use("preview", engine_id=eid, path="renders/broken.mov", caption="A file ffmpeg cannot read"),
        ),
        reply(say("Shown.")),
    )
    message(client, film["id"], "Play me the master")

    results = list(tool_results(model.requests[1]).values())
    assert [r.get("is_error", False) for r in results] == [False, False, False, True]
    mix, shot, hero = (json.loads(r["content"])["files"][0] for r in results[:3])
    assert mix["size"] == "310.0 MB" and mix["shown_as"] == "an AAC copy of 5.9 MB; the original is untouched"
    assert mix["loudness_lufs"] == -9.8 and mix["true_peak_dbfs"] == 0.3, "measured on the original, not the copy"
    assert shot["codec"] == "prores" and "H.264 copy of 469 KB" in shot["shown_as"], "light, but no browser plays ProRes"
    assert "WebP copy" in hero["shown_as"]
    assert "ffmpeg could not encode a preview copy of renders/broken.mov: Invalid data" in results[3]["content"]
    kept = stored_previews(studio, film["id"])
    assert {name: kind for name, (_, kind) in kept.items()} == {"full-mix.m4a": "audio/mp4", "shot-3.mp4": "video/mp4", "hero.webp": "image/webp"}
    assert [item["name"] for p in previews(client, film["id"]) for item in p["items"]] == ["full mix.wav", "shot 3.mov", "hero.exr"]
    commands = [command for sandbox, command in launcher.commands if sandbox == "sb-1"]
    encodes = [command for command in commands if " -c:v " in command or " -c:a " in command]
    assert len(encodes) == 4 and all(command.startswith(f"cd {folder} && mkdir -p /tmp/moody-preview/") for command in encodes)
    assert "-i './bounces/full mix.wav' -vn -c:a aac" in encodes[0] and ".m4a 2>&1 && stat -c %s /tmp/moody-preview/" in encodes[0]
    assert "scale=trunc(min(1280\\,iw)/2)*2:-2" in encodes[1] and "-pix_fmt yuv420p" in encodes[1]
    scratch = [path for _, path in launcher.reads]
    assert all(path.startswith("/tmp/moody-preview/") for path in scratch), "the copy is what is read, from outside the project's folder"
    removed = [command for command in commands if command.startswith("rm -rf /tmp/moody-preview/")]
    assert len(removed) == 4, "the copies are removed from the engine whether the preview was shown or refused"
    assert not any(command.startswith("rm") and folder in command for command in commands)


def test_a_preview_over_the_limit_is_refused_with_what_to_render_instead(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    with_config(studio, preview_limit_bytes=20 * MB, preview_original_bytes=4 * MB)
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [
        probe("exports/film.mp4", 900 * MB, H264),
        probe("exports/trailer.mp4", 6 * MB, H264),
        probe("handoff/scene.blend", 64 * MB, {}),
        ("film.mp4 -vf", (0, f"{31 * MB}\n")),
        ("trailer.mp4 -vf", (0, f"{2 * MB}\n")),
    ]
    model.script(
        reply(
            use("preview", engine_id=eid, path="exports/film.mp4", caption="The whole film"),
            use("preview", engine_id=eid, path="handoff/scene.blend", caption="The scene file"),
            use("preview", engine_id=eid, paths=["exports/trailer.mp4", "exports/film.mp4"], caption="The trailer and the film"),
            use("preview", engine_id=eid, path="exports/trailer.mp4", caption="The trailer"),
        ),
        reply(say("The film is too long to show whole.")),
    )
    message(client, film["id"], "Show me the film")

    results = list(tool_results(model.requests[1]).values())
    assert [r.get("is_error", False) for r in results] == [True, True, True, False]
    assert results[0]["content"] == (
        "exports/film.mp4 is 31.0 MB as a preview, over the 20.0 MB a preview may be. Render or export something lighter "
        "and preview that: a shorter range, a lower resolution, or a lower bitrate. The file itself stays where it is."
    )
    assert "handoff/scene.blend is 64.0 MB as a preview" in results[1]["content"]
    (trailer,) = previews(client, film["id"])
    assert trailer["caption"] == "The trailer", "a preview with one file refused shows none of its files"
    assert list(stored_previews(studio, film["id"])) == ["trailer.mp4"]
    assert "copy of 2.0 MB" in json.loads(results[3]["content"])["files"][0]["shown_as"], "over what is shown as it is, under the limit"


def test_look_hands_the_model_a_small_picture_of_what_it_previews(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [
        probe("previews/frame.png", 240_000, PNG), probe("previews/cut.mp4", 3 * MB, H264), probe("previews/chorus.wav", 900_000, WAV),
        probe("notes/plan.md", 900, {}),
    ]
    model.script(
        reply(
            use("preview", engine_id=eid, paths=["previews/frame.png", "previews/cut.mp4", "previews/chorus.wav"], caption="Where the scene is", look=True),
            use("preview", engine_id=eid, path="notes/plan.md", caption="The plan", look=True),
        ),
        reply(say("The frame is too dark.")),
    )
    message(client, film["id"], "Is it right?")

    looked, plain = tool_results(model.requests[1]).values()
    assert [block["type"] for block in looked["content"]] == ["image", "image", "image", "text"]
    assert [base64.b64decode(block["source"]["data"]) for block in looked["content"][:3]] == [b"bytes of 0-look.jpg", b"bytes of 1-look.jpg", b"bytes of 2-look.jpg"]
    assert "yours to judge by" in json.loads(looked["content"][3]["text"])["note"]
    looks = [command for _, command in launcher.commands if "-look.jpg" in command]
    assert "scale=min(1280\\,iw):-2" in looks[0] and "fps=4/12.480,scale=640:-2,tile=2x2" in looks[1] and "showwavespic" in looks[2]
    assert isinstance(plain["content"], str) and "not an image, a video, or a sound" in json.loads(plain["content"])["files"][0]["look"]
    assert len(previews(client, film["id"])) == 2 and len(stored_previews(studio, film["id"])) == 4, "the person is shown the files, not the model's pictures"


def test_an_engine_without_ffmpeg_shows_the_file_as_it_is_and_says_so(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [
        probe("bounces/mix.wav", 30 * MB, None), probe("exports/shot.mov", 5 * MB, None), probe("previews/frame.png", 240_000, None),
        probe("bounces/master.wav", 300 * MB, None), probe("logo/mark.svg", 4_000, {}),
    ]
    model.script(
        reply(
            use("preview", engine_id=eid, paths=["bounces/mix.wav", "exports/shot.mov", "previews/frame.png", "logo/mark.svg"], caption="What there is", look=True),
            use("preview", engine_id=eid, path="bounces/master.wav", caption="The master"),
        ),
        reply(say("Shown as they are.")),
    )
    message(client, film["id"], "Show me")

    shown, master = tool_results(model.requests[1]).values()
    mix, shot, frame, mark = json.loads(shown["content"])["files"]
    assert "This engine has no ffmpeg, so no lighter copy was encoded and nothing was measured: it is shown as it is." == mix["note"]
    assert shot["note"].endswith("as a file to open, since browsers do not play it.") and "note" not in frame
    assert "seconds" not in mix and "loudness_lufs" not in mix
    assert [item["kind"] for item in previews(client, film["id"])[0]["items"]] == ["audio", "file", "image", "image"]
    assert mark["kind"] == "image" and "ffmpeg does not read it" in mark["look"], "a browser draws an SVG whatever ffmpeg reads"
    assert master["is_error"] and "300.0 MB as a preview, over the 50.0 MB" in master["content"]
    assert not any("ffmpeg -nostdin" in command for _, command in launcher.commands)


def test_a_preview_reaches_only_the_projects_own_running_engine_and_its_folder(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    for user in (ALICE, BOB):
        store.moody_ensure_profile(user.id, user.email, 60)["max_sessions"] = 5
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    other = start_engine(studio, new_project(client, name="Other")["id"], app="blender")
    bobs = start_engine(studio, new_project(client, "bob-token")["id"], token="bob-token")
    ended = start_engine(studio, film["id"], app="blender")
    client.delete(f"/v1/sessions/{ended['id']}", headers=auth("alice-token"))
    launcher.answers += [("./previews/missing.png ] || exit 44", (44, "")), ("[ -f ./previews ] || exit 45", (45, ""))]
    model.script(
        reply(
            use("preview", engine_id=bobs["id"], path="previews/frame.png", caption="Another user's engine"),
            use("preview", engine_id=other["id"], path="previews/frame.png", caption="Another project's engine"),
            use("preview", engine_id=ended["id"], path="previews/frame.png", caption="An engine that stopped"),
            use("preview", engine_id=eid, path="../../other/secret.png", caption="Outside the folder"),
            use("preview", engine_id=eid, path="/etc/passwd", caption="Outside the folder"),
            use("preview", engine_id=eid, path="previews/missing.png", caption="Not there"),
            use("preview", engine_id=eid, path="previews", caption="A folder"),
            use("preview", engine_id=eid, path="previews/frame.png", caption="A sound that is a picture", kind="audio"),
        ),
        reply(say("None of those can be shown.")),
    )
    launcher.answers.append(probe("previews/frame.png", 240_000, PNG))
    message(client, film["id"], "Show me Bob's frame")

    results = list(tool_results(model.requests[1]).values())
    assert all(r.get("is_error") for r in results)
    assert "No such session" in results[0]["content"] and "No such engine in this project" in results[1]["content"]
    assert "not running" in results[2]["content"]
    assert "outside the project's folder" in results[3]["content"] and "outside the project's folder" in results[4]["content"]
    assert "There is no previews/missing.png" in results[5]["content"] and "previews is a folder" in results[6]["content"]
    assert results[7]["content"] == "previews/frame.png is not an audio file, as far as ffprobe reads it."
    assert previews(client, film["id"]) == [] and not launcher.reads and not store.files
    assert {sandbox for sandbox, _ in launcher.commands} == {"sb-1"}, "no other engine was asked anything"


def test_a_desktop_screenshot_is_handed_to_the_model_alone_and_previews_are_signed_at_each_reading(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    studio.launcher.answers.append(probe("previews/frame.png", 240_000, PNG))
    model.script(
        reply(use("engine_screenshot", engine_id=eid), use("preview", engine_id=eid, paths=["previews/frame.png", "previews/frame.png"], caption="Twice")),
        reply(say("Seen.")),
    )
    message(client, film["id"], "What is on screen?")
    studio.launcher.answers += [probe("previews/frame.png", 240_000, PNG)] * 2
    model.script(
        reply(use("preview", engine_id=eid, path="previews/frame.png", caption="The whole cut", version="  Rough   cut "),
              use("preview", engine_id=eid, path="previews/frame.png", caption="The whole cut", version="x" * 90)),
        reply(say("Shown.")),
    )
    message(client, film["id"], "Show the cut")

    twice, rough, long = previews(client, film["id"])
    assert "version" not in twice, "a step along the way is no version of the piece"
    assert rough["version"] == "Rough cut" and long["version"] == "x" * 40, "a version carries its label, kept short"
    ended = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"]
    assert not any("media" in end for end in ended), "the program's window reaches the person neither as a card nor under the call"
    looked = tool_results(model.requests[1])[model.requests[1]["messages"][-2]["content"][0]["id"]]["content"]
    assert looked[0]["type"] == "image" and "nothing was shown to the person" in looked[1]["text"], "the model sees it, and is told so"
    rows = [row["data"] for row in store.tables["project_events"].values() if row["kind"] == "preview"]
    assert all("url" not in item and item["path"].startswith(f"{ALICE.id}/{film['id']}/previews/") for row in rows for item in row["items"]), (
        "the log keeps where a file is, never a link that expires"
    )
    del store.files[rows[0]["items"][0]["path"]]
    assert [len(p["items"]) for p in previews(client, film["id"])] == [1, 1, 1], "a file that is gone is left out of its preview"
    client.delete(f"/v1/projects/{film['id']}", headers=auth("alice-token"))
    assert not store.files, "a project's previews go with it"


def test_every_module_the_control_plane_imports_from_its_own_folder_is_carried_onto_its_image():
    here = Path(__file__).resolve().parent
    app = ast.parse((here / "app.py").read_text())
    carried = next(
        set(ast.literal_eval(node.value)) for node in app.body
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "MODULES" for target in node.targets)
    )
    own = {path.name for path in here.glob("*.py")}
    # The data carried beside the code (a catalog, a page) imports nothing
    for module in sorted(name for name in carried if name.endswith(".py")):
        tree = ast.parse((here / module).read_text())
        names = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        names |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module and not node.level}
        missing = {f"{name}.py" for name in names} & own - carried
        assert not missing, f"{module} imports {sorted(missing)}, which the deployed image would not have"


def test_a_preview_of_a_version_kept_with_v2_carries_its_tracks_and_any_other_asks_the_engine_nothing_more(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    saved = {
        "version": "v2", "message": "The slam, with the hook", "prompts": ["make a short of the boss slam"], "model": "a-model",
        "changes": [
            {"from": 0, "to": 12.48, "kind": "video", "src": "renders/short.mp4", "text": "the slam, cropped to 9:16"},
            {"from": 1, "to": 9, "kind": "voice", "src": "narration/voice.wav", "text": "six lines"},
        ],
        "render": "renders/short.mp4", "saved_at": "2026-11-28T14:51:05Z",
    }
    peaks = "".join(f"lavfi.astats.Overall.Peak_level={level}\n" for level in ("-inf", "-6.0206", "0.0"))
    launcher.answers += [
        probe("renders/short.mp4", 3 * MB, H264),
        probe("sheets/frame.png", 240_000, PNG),
        ("git show v2:./.v2/commit.json", (0, json.dumps(saved))),
        ("lavfi.astats.Overall.Peak_level", (0, peaks)),
    ]
    model.script(
        reply(
            use("preview", engine_id=eid, paths=["sheets/frame.png", "renders/short.mp4"], caption="The slam with the new hook", version=" v2 "),
            use("preview", engine_id=eid, path="sheets/frame.png", caption="A frame of it", version="v2"),
            use("preview", engine_id=eid, path="renders/short.mp4", caption="The same file under a name of the agent's", version="Rough cut"),
            use("preview", engine_id=eid, path="renders/short.mp4", caption="A step on the way"),
            use("preview", engine_id=eid, path="renders/short.mp4", caption="A version v2 has no record of", version="v3"),
        ),
        reply(say("Shown.")),
    )
    message(client, film["id"], "Show me the slam")

    results = [json.loads(r["content"]) for r in tool_results(model.requests[1]).values()]
    assert "with its tracks" in results[0]["screen"] and "(2 changes)" in results[0]["screen"] and "no engine running" in results[0]["screen"]
    assert not any("screen" in result for result in results[1:]), "the model is told of tracks only where the page has them"
    version, frame, named, step, unsaved = previews(client, film["id"])
    picture, video = version["items"]
    assert version["version"] == "v2" and "edit" not in picture, "the edit is the render's, not every file's the preview shows"
    assert video["edit"] == {
        "message": "The slam, with the hook",
        "prompts": ["make a short of the boss slam"],
        "changes": [
            {"text": "the slam, cropped to 9:16", "kind": "video", "from": 0.0, "to": 12.48, "src": "renders/short.mp4"},
            {"text": "six lines", "kind": "voice", "from": 1.0, "to": 9.0, "src": "narration/voice.wav"},
        ],
        "saved_at": "2026-11-28T14:51:05+00:00",
        "sound": [0, 50, 100],
    }
    assert not any("edit" in item for shown in (frame, named, step, unsaved) for item in shown["items"]), (
        "a record is taken only for the file it names as its render, under the name v2 gave the version"
    )
    asked = [command for _, command in launcher.commands if "git show" in command or "Peak_level" in command]
    assert [("git show v2:" in c, "git show v3:" in c, "Peak_level" in c) for c in asked] == [
        (True, False, False), (False, False, True), (True, False, False), (False, True, False),
    ], "only a label that is a v2 version's name asks for a record, and only a record found has its sound measured"


def test_engine_send_carries_a_file_between_two_running_engines_of_one_project(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    for user in (ALICE, BOB):
        store.moody_ensure_profile(user.id, user.email, 60)["max_sessions"] = 5
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    score = start_engine(studio, film["id"], runs="soundcraft")
    other = start_engine(studio, new_project(client, name="Other")["id"], app="blender")
    bobs = start_engine(studio, new_project(client, "bob-token")["id"], token="bob-token")
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    mix = "handoff/soundcraft-to-filmcraft/mix.wav"
    launcher.absent.add(f"{folder}/handoff/gone.wav")
    launcher.answers += [
        ("./handoff/missing.wav ] || exit 44", (44, "")),
        ("stat -c %s ./handoff/stems; fi", (0, f"{5 * 1024 * MB}\n")),
        ("; fi", (0, "2048\n")),
        (f"find ./{mix} -maxdepth 0", (0, "f\t2048\t1795582875.75\tmix.wav\n")),
        ("find ./audio/score.wav -maxdepth 0", (0, "f\t2048\t1795582875.75\tscore.wav\n")),
    ]
    model.script(
        reply(
            use("engine_send", from_engine_id=score["id"], path=mix, to_engine_id=cut["id"]),
            use("engine_send", from_engine_id=score["id"], path=f"{folder}/{mix}", to_engine_id=cut["id"], to_path="audio/score.wav"),
            use("engine_send", from_engine_id=score["id"], path=mix, to_engine_id=other["id"]),
            use("engine_send", from_engine_id=score["id"], path=mix, to_engine_id=bobs["id"]),
            use("engine_send", from_engine_id=bobs["id"], path=mix, to_engine_id=cut["id"]),
            use("engine_send", from_engine_id=score["id"], path="handoff/stems", to_engine_id=cut["id"]),
            use("engine_send", from_engine_id=score["id"], path="handoff/missing.wav", to_engine_id=cut["id"]),
            use("engine_send", from_engine_id=score["id"], path="handoff/gone.wav", to_engine_id=cut["id"]),
            use("engine_send", from_engine_id=score["id"], path=mix, to_engine_id=score["id"]),
            use("engine_send", from_engine_id=score["id"], path=mix, to_engine_id=cut["id"], to_path="../../elsewhere/mix.wav"),
            use("engine_send", from_engine_id=score["id"], path="", to_engine_id=cut["id"]),
        ),
        reply(say("The mix is in FilmCraft.")),
    )
    message(client, film["id"], "Bring the mix into the cut")

    results = list(tool_results(model.requests[1]).values())
    assert [r.get("is_error", False) for r in results] == [False, False, True, True, True, True, True, True, True, True, True]
    assert launcher.sent == [
        ("sb-2", f"{folder}/{mix}", "sb-1", f"{folder}/{mix}"),
        ("sb-2", f"{folder}/{mix}", "sb-1", f"{folder}/audio/score.wav"),
    ], "only between the project's own two engines, and to the same path unless another is given"
    sent = json.loads(results[0]["content"])
    assert sent["to"] == {"engine_id": cut["id"], "app": "filmcraft", "path": mix} and sent["bytes"] == 2048
    assert sent["entry"] == {"name": mix, "kind": "file", "size": 2048, "modified": "2026-11-25T05:01:15+00:00"}, (
        "the entry is the receiving engine's own listing of it"
    )
    assert json.loads(results[1]["content"])["entry"]["name"] == "audio/score.wav"
    assert "No such engine in this project" in results[2]["content"] and all("No such session" in results[index]["content"] for index in (3, 4))
    assert results[5]["content"].startswith("handoff/stems is 5.0 GB, over the 4.0 GB that passes between running engines.")
    assert "stop the FilmCraft engine and start it again" in results[5]["content"]
    assert "There is no handoff/missing.wav in the project's folder on the SoundCraft engine" in results[6]["content"]
    assert "There is no handoff/gone.wav" in results[7]["content"]
    assert "one engine" in results[8]["content"] and "outside the project's folder" in results[9]["content"]
    assert "not the folder itself" in results[10]["content"]
    assert {sandbox for sandbox, _ in launcher.commands} == {"sb-1", "sb-2"}, "no other project's or user's engine was asked anything"
    shown = tools_shown(client, film["id"])[0]
    assert shown[0] == "Sending mix.wav to another engine" and shown[1].startswith("mix.wav is in FilmCraft's folder: 2 KB in ")


def test_a_file_an_engine_made_is_kept_as_an_entrys_newest_media_and_engine_import_brings_it_into_another_app(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 3
    with_config(studio, library_file_limit_bytes=20 * MB)
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    score = start_engine(studio, film["id"], runs="soundcraft")
    tab = Tab(studio, film["id"])
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    launcher.files.update({f"{folder}/exports/mix.wav": b"the mix", f"{folder}/exports/mix-v2.wav": b"the second mix"})
    launcher.answers += [
        ("stat -c %s ./exports/mix.wav", (0, "7\n")),
        ("stat -c %s ./exports/mix-v2.wav", (0, "14\n")),
        ("stat -c %s ./exports/master.mov", (0, f"{300 * MB}\n")),
        ("./exports/missing.wav ] || exit 44", (44, "")),
        ("[ -f ./exports ] || exit 45", (45, "")),
    ]
    made = use("library_keep", engine_id=score["id"], path="exports/mix.wav", save_to={"section": "Sound", "name": "Mix", "tag": "@mix"})
    again = use("library_keep", engine_id=score["id"], path=f"{folder}/exports/mix-v2.wav", save_to={"tag": "mix"})
    refused = [
        use("library_keep", engine_id=score["id"], path="exports/missing.wav", save_to={"tag": "@mix"}),
        use("library_keep", engine_id=score["id"], path="exports", save_to={"tag": "@mix"}),
        use("library_keep", engine_id=score["id"], path="exports/master.mov", save_to={"tag": "@mix"}),
        use("library_keep", engine_id=score["id"], path="../elsewhere/mix.wav", save_to={"tag": "@mix"}),
        use("library_keep", engine_id=score["id"], path="exports/mix.wav", save_to={"tag": "@nothing"}),
        use("library_keep", engine_id=score["id"], path="exports/mix.wav", save_to={}),
        use("library_keep", engine_id=score["id"], path="exports/mix.wav", save_to={"section": "Sound", "name": "Untagged"}),
    ]
    into_cut, into_tab = use("engine_import", engine_id=cut["id"], tags=["@mix"]), use("engine_import", engine_id="browser:filmcraft", tags=["@mix"])
    model.script(reply(made, again, *refused), reply(into_cut, into_tab), reply(say("The mix is in both cuts.")))
    message(client, film["id"], "Bring the mix into the cut")

    results = tool_results(model.requests[1])
    kept = json.loads(results[made["id"]]["content"])
    assert {key: kept[key] for key in ("tag", "section", "name", "kept")} == {
        "tag": "@mix", "section": "Sound", "name": "Mix", "kept": {"name": "mix.wav", "kind": "audio", "size": "1 KB"}}
    assert "engine_import brings it into any app by the entry's tag" in kept["note"]
    assert json.loads(results[again["id"]]["content"])["kept"] == {"name": "mix-v2.wav", "kind": "audio", "size": "1 KB"}
    told = [results[call["id"]] for call in refused]
    assert all(result.get("is_error") for result in told)
    assert told[0]["content"] == "There is no exports/missing.wav in the project's folder on this engine. Export or render it there first."
    assert told[1]["content"] == "exports is a folder; name the file in it to keep."
    assert told[2]["content"].startswith("exports/master.mov is 300.0 MB, over the 20.0 MB the library keeps from an engine. The file stays where it is")
    assert "engine_send carries large files between machines" in told[2]["content"]
    assert "outside the project's folder" in told[3]["content"]
    assert told[4]["content"] == "No library entry is tagged @nothing; give a section and a name to make it."
    assert told[5]["content"] == "save_to names an entry by its tag, or gives a section and a name for a new one."
    assert told[6]["content"].startswith("A new entry needs a tag, which is how engine_import names it")

    # Only the files kept were read, and a call refused for its entry or its path asked the engine nothing
    assert launcher.reads == [("sb-2", f"{folder}/exports/mix.wav"), ("sb-2", f"{folder}/exports/mix-v2.wav")]
    assert len([command for sandbox, command in launcher.commands if sandbox == "sb-2"]) == 5
    (row,) = [asset for asset in store.tables["assets"].values() if asset["project_id"] == film["id"]]
    assert [item["name"] for item in row["media"]] == ["mix-v2.wav", "mix.wav"], "the newest first, and no entry made by a refused call"
    assert [store.files[item["path"]] for item in row["media"]] == [(b"the second mix", "audio/x-wav"), (b"the mix", "audio/x-wav")]
    assert [(said_so["asset"]["tag"], said_so["asset"]["media"]) for said_so in log_of(studio, film["id"], "library")] == [
        ("@mix", row["media"][1:]), ("@mix", row["media"])], "the person's page is told of the entry each time it changes"
    assert tools_shown(client, film["id"])[0] == ("Keeping mix.wav in the library", "Kept mix.wav in @mix (Sound), 1 KB", True)

    # The entry is what engine_import takes into any app: a cloud engine's folder, and an app in the person's browser
    imported = tool_results(model.requests[2])
    assert json.loads(imported[into_cut["id"]]["content"])["files"] == [f"{folder}/library/mix/02-mix-v2.wav", f"{folder}/library/mix/01-mix.wav"]
    (script,) = [command for sandbox, command in launcher.commands if sandbox == "sb-1"]
    assert all(f"https://storage.example.test/{item['path']}?token=signed" in script for item in row["media"])
    assert [(one["tag"], one["path"]) for one in json.loads(imported[into_tab["id"]]["content"])["imported"]] == [("@mix", "/files/mix-v2.wav")]
    assert tab.table["/files/mix-v2.wav"] == f"fetched from https://storage.example.test/{row['media'][0]['path']}?token=signed".encode()


def test_a_kept_files_event_says_it_was_asked_for_only_where_the_call_says_so(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    engine = start_engine(studio, film["id"])
    tab = Tab(studio, film["id"])
    tab.table["/exports/notes.pdf"] = b"%PDF the notes"
    launcher.answers.append(("stat -c %s ./exports/boards.zip", (0, "9\n")))
    boards = {"engine_id": engine["id"], "path": "exports/boards.zip", "save_to": {"section": "Exports", "name": "Boards", "tag": "@boards"}}
    notes = {"engine_id": "browser:filmcraft", "path": "/exports/notes.pdf", "save_to": {"section": "Exports", "name": "Notes", "tag": "@notes"}}
    calls = [use("library_keep", **boards), use("library_keep", **boards, asked=False), use("library_keep", **boards, asked=True),
             use("library_keep", **notes), use("library_keep", **notes, asked=True)]
    model.script(reply(*calls), reply(say("boards.zip holds the boards, and notes.pdf the notes.")))
    message(client, film["id"], "Send me the boards as a zip and the notes as a PDF")

    results = tool_results(model.requests[-1])
    assert not any(results[call["id"]].get("is_error") for call in calls), results
    kept = [event["data"] for event in events(client, film["id"])["events"] if event["kind"] == "library"]
    assert [data["asset"]["tag"] for data in kept] == ["@boards", "@boards", "@boards", "@notes", "@notes"]
    assert ["asked" in data for data in kept] == [False, False, True, False, True], "a file kept for the work carries no such key"
    assert kept[2]["asked"] is True and kept[4]["asked"] is True, "from a machine and from the person's browser alike"
    told = [json.loads(results[call["id"]]["content"])["note"] for call in calls]
    assert ["in the chat with its download" in note for note in told] == [False, False, True, False, True]


def test_library_keeps_description_says_only_a_file_asked_for_is_handed_over():
    spec = SPECS["library_keep"]
    asked = spec["input_schema"]["properties"]["asked"]
    assert asked["type"] == "boolean" and "asked" not in spec["input_schema"]["required"]
    assert "only for a file kept with asked true" in " ".join(spec["description"].split())
    assert "True only when the person asked for this file itself" in asked["description"]


def test_a_subagent_keeps_a_file_in_the_library_as_the_agent_does(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    song = new_project(client, name="Tide", discipline="music", format="Song")
    engine = start_engine(studio, song["id"])
    launcher.answers.append(("stat -c %s ./bounces/chorus.wav", (0, "11\n")))
    keep = use("library_keep", engine_id=engine["id"], path="bounces/chorus.wav", save_to={"section": "Songs", "name": "Chorus", "tag": "@chorus"})
    model.script(reply(use("Agent", subagent_type="lyricist", description="Keep the chorus", prompt="Keep the chorus bounce.")), reply(say("Kept.")))
    model.script_agent("lyricist", reply(keep), reply(say("REPORT: kept as @chorus.")))
    message(client, song["id"], "Keep the chorus")

    log = events(client, song["id"])["events"]
    card = next(e["data"] for e in log if e["kind"] == "agent")
    ended = next(e["data"] for e in log if e["kind"] == "tool_end" and e["data"]["call_id"] == keep["id"])
    assert ended["ok"] and ended["agent_id"] == card["agent_id"] and ended["summary"] == "Kept chorus.wav in @chorus (Songs), 1 KB"
    (kept,) = log_of(studio, song["id"], "library")
    assert kept["agent_id"] == card["agent_id"] and kept["asset"]["tag"] == "@chorus", "what a subagent's tool writes is marked as its own"


def test_the_launcher_reads_a_file_and_carries_one_between_two_sandboxes_through_its_module():
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app")
    launcher.sandbox = lambda sandbox_id: f"sandbox:{sandbox_id}"
    carried = []
    module.read_file = lambda sandbox, path, limit: f"{sandbox} {path} {limit}".encode()
    module.send_file = lambda source, path, target, to_path, keep_going: carried.append((source, path, target, to_path, keep_going())) or 7
    assert launcher.read_file("sb-1", "/tmp/a.m4a", 99) == b"sandbox:sb-1 /tmp/a.m4a 99"
    assert launcher.send("sb-1", "/w/a.wav", "sb-2", "/w/b.wav", lambda: True) == 7
    assert carried == [("sandbox:sb-1", "/w/a.wav", "sandbox:sb-2", "/w/b.wav", True)]


def test_a_turn_starts_knowing_each_engines_app_its_command_channel_and_the_shared_folder(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 3
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    started = use("engine_start", app="blender", tier="cpu")
    model.script(reply(started), reply(say("Blender is open.")), reply(say("Both run.")))
    message(client, film["id"], "Open Blender beside the edit")
    scene = json.loads(tool_results(model.requests[1])[started["id"]]["content"])
    assert [session["project_id"] for session, _, _ in launcher.started] == [film["id"], film["id"]], (
        "the engine the agent starts opens on the project the running one is on")
    assert f"/home/ubuntu/workspace/projects/{film['id']}" not in model.requests[0]["system"][0]["text"], (
        "the instructions are the same bytes in every project, so one cached copy serves them all")

    message(client, film["id"], "What runs?")
    state = turn_state(model.requests[2]).splitlines()
    assert f"Project folder, which every engine of this project opens in and shares: /home/ubuntu/workspace/projects/{film['id']}" in state
    assert f"- {cut['id']}: FilmCraft (app `filmcraft`), running, tier cpu, has a command channel (engine_call)" in state
    assert f"- {scene['id']}: Blender (app `blender`), running, tier cpu, no command channel (engine_exec, or the person on its screen)" in state


def test_the_agent_saves_only_to_a_branch_of_its_own_made_from_the_default_head(studio):
    client, model, github = studio.client, studio.model, studio.github
    film = new_project(client)
    unlinked = use("github_save", path="script.fountain", content="FADE IN:", message="Script")
    model.script(reply(unlinked), reply(say("Link a repository first.")))
    message(client, film["id"], "Save the script")
    assert "connect" in tool_results(model.requests[1])[unlinked["id"]]["content"].lower()

    connect_alice(studio)
    link_repo(studio, film["id"], "alice-gh/film")
    repo, branch = "alice-gh/film", agent_branch(film["id"])
    main_head, main_files = github.refs[(repo, "main")], dict(github.branch_files(repo, "main"))
    # A teammate's project of the same name, linked to the same repository, made its own branch first
    theirs = github.commit(repo, "moody/mara-0000beef", {**main_files, "notes.md": "theirs"})

    saved = use("github_save", path="/script.fountain", content="FADE IN:", message="Lock the script")
    escape = use("github_read", path="../secrets")
    on_default = use("github_read", path="script.fountain")
    on_own = use("github_read", path="script.fountain", ref="agent")
    model.script(reply(saved, escape, on_default, on_own), reply(say("Saved.")))
    message(client, film["id"], "Save the script")
    results = tool_results(model.requests[-1])
    first = json.loads(results[saved["id"]]["content"])
    assert (first["branch"], first["branch_made_now"], first["default_branch"]) == (branch, True, "main")
    assert first["compare"] == f"https://github.com/{repo}/compare/main...{branch}?expand=1"
    assert github.made_branches == [(repo, branch, main_head)], "made once, from the default branch's head"
    assert results[escape["id"]]["is_error"]
    assert results[on_default["id"]]["is_error"], "what the agent saved is not on the default branch"
    assert results[on_own["id"]]["content"] == "FADE IN:"

    # Renamed since, the project still saves to the branch it made
    client.patch(f"/v1/projects/{film['id']}", headers=auth("alice-token"), json={"name": "Mara's Light"})
    again = use("github_save", path="shotlist.md", content="| 1 | wide |", message="Shot list")
    model.script(reply(again), reply(say("Saved again.")))
    message(client, film["id"], "Save the shot list")
    second = json.loads(tool_results(model.requests[-1])[again["id"]]["content"])
    assert (second["branch"], second["branch_made_now"]) == (branch, False)
    assert len(github.made_branches) == 1
    assert github.branch_files(repo, branch) == {**main_files, "script.fountain": "FADE IN:", "shotlist.md": "| 1 | wide |"}
    assert github.refs[(repo, "main")] == main_head and github.branch_files(repo, "main") == main_files, "the default branch never changed"
    assert github.refs[(repo, "moody/mara-0000beef")] == theirs, "nor did the teammate's branch"
    assert github.tokens[-1] == "ghu_alice_1", "with her GitHub App token"
    log = events(client, film["id"])["events"]
    ends = [e["data"]["summary"] for e in log if e["kind"] == "tool_end"]
    assert f"Committed script.fountain to {branch}, a new branch" in ends and f"Committed shotlist.md to {branch}" in ends


def test_the_agents_work_reaches_the_default_branch_by_a_pull_request_merged_only_once_its_checks_pass(studio):
    client, model, github = studio.client, studio.model, studio.github
    film = new_project(client)
    connect_alice(studio)
    link_repo(studio, film["id"], "alice-gh/film")
    repo, branch = "alice-gh/film", agent_branch(film["id"])
    main_before = github.refs[(repo, "main")]

    early = use("github_pr", title="Script", body="The script.")
    model.script(reply(early), reply(say("Nothing saved yet.")))
    message(client, film["id"], "Open a pull request")
    assert "no branch" in tool_results(model.requests[-1])[early["id"]]["content"] and not github.pull_requests

    saved = use("github_save", path="script.fountain", content="FADE IN:", message="Lock the script")
    opened = use("github_pr", title="Lock the script", body="The locked script.")
    model.script(reply(saved), reply(opened), reply(say("Opened.")))
    message(client, film["id"], "Save the script and open a pull request")
    first = json.loads(tool_results(model.requests[-1])[opened["id"]]["content"])
    (pull,) = github.pull_requests.values()
    assert (pull["branch"], pull["base"], first["opened_now"], first["number"]) == (branch, "main", True, 1)
    assert "Moody" in pull["body"] and pull["body"].startswith("The locked script."), "the body says where it came from"
    again = use("github_pr", title="Again", body="Again.")
    model.script(reply(again), reply(say("Already open.")))
    message(client, film["id"], "Open it again")
    assert json.loads(tool_results(model.requests[-1])[again["id"]]["content"])["opened_now"] is False
    assert len(github.pull_requests) == 1, "one pull request from one branch"

    head = github.refs[(repo, branch)]
    github.check_results[head] = [{"name": "build", "state": "passed", "url": None}, {"name": "tests", "state": "pending", "url": None}]
    checked, early_merge = use("github_checks"), use("github_merge", head=head)
    model.script(reply(checked, early_merge), reply(say("Still running.")))
    message(client, film["id"], "Merge it")
    results = tool_results(model.requests[-1])
    assert json.loads(results[checked["id"]]["content"])["verdict"] == "1 of 2 checks still running"
    assert results[early_merge["id"]]["is_error"] and "tests" in results[early_merge["id"]]["content"]
    assert not github.merges and github.refs[(repo, "main")] == main_before, "never merged on a pending check"

    github.check_results[head][1]["state"] = "failed"
    red = use("github_merge", head=head)
    model.script(reply(red), reply(say("A check failed.")))
    message(client, film["id"], "Merge it anyway")
    assert tool_results(model.requests[-1])[red["id"]]["is_error"] and not github.merges, "nor on a failing one"

    github.check_results[head][1]["state"] = "passed"
    moved = github.commit(repo, branch, {**github.branch_files(repo, branch), "notes.md": "late"})
    github.check_results[moved] = [{"name": "build", "state": "passed", "url": None}]
    stale = use("github_merge", head=head)
    model.script(reply(stale), reply(say("It moved.")))
    message(client, film["id"], "Merge it")
    content = tool_results(model.requests[-1])[stale["id"]]["content"]
    assert "moved on" in content and not github.merges, "a head the person did not see is not merged"

    merged = use("github_merge", head=moved)
    model.script(reply(merged), reply(say("Merged.")))
    message(client, film["id"], "Merge it")
    outcome = json.loads(tool_results(model.requests[-1])[merged["id"]]["content"])
    assert github.merges == [(repo, 1, moved, outcome["merge_commit"])]
    assert github.branch_files(repo, "main")["script.fountain"] == "FADE IN:"
    assert outcome["branch_deleted"] and (repo, branch) not in github.refs, "the next save starts a fresh branch"


def test_a_picture_in_the_repository_is_brought_into_the_library_to_be_a_reference(studio):
    client, model, github = studio.client, studio.model, studio.github
    film = new_project(client)
    connect_alice(studio)
    github.commit("alice-gh/film", "main", {**github.branch_files("alice-gh/film", "main"), "art/notes.md": "art",
                                             "art/coach.png": "", "art/big.png": "", "art/lfs.png": ""})
    github.binaries[("alice-gh/film", "art/coach.png")] = b"\x89PNG\r\n\x1a\n" + bytes(64)
    github.binaries[("alice-gh/film", "art/lfs.png")] = b"version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 9\n"
    link_repo(studio, film["id"], "alice-gh/film")
    coach = {"section": "Characters", "name": "Coach Waters", "tag": "@coach-waters"}
    brought, folder, lfs = use("github_import", path="art/coach.png", save_to=coach), use("github_import", path="art", save_to=coach), use(
        "github_import", path="art/lfs.png", save_to=coach)
    model.script(reply(brought, folder, lfs), reply(say("Coach Waters is in the library.")))
    message(client, film["id"], "Bring in Coach Waters' picture")
    results = tool_results(model.requests[-1])
    kept = json.loads(results[brought["id"]]["content"])
    assert (kept["tag"], kept["kept"]["kind"]) == ("@coach-waters", "image")
    assert results[folder["id"]]["is_error"] and "folder" in results[folder["id"]]["content"]
    assert results[lfs["id"]]["is_error"] and "Git LFS" in results[lfs["id"]]["content"]
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    assert [m["kind"] for m in next(a for a in library if a["tag"] == "@coach-waters")["media"]] == ["image"], "one picture, kept once"


def test_machines_run_in_several_projects_at_once_and_a_cap_names_the_machines_that_hold_it(studio):
    client, model = studio.client, studio.model
    capyverse = new_project(client, name="capyverse", discipline="games", format="Unreal Engine game")
    film = new_project(client)
    held = client.post(f"/v1/projects/{capyverse['id']}/engines", headers=auth("alice-token"), json={"app": "filmcraft", "tier": "cpu"})
    assert held.status_code == 200, held.text
    beside = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "filmcraft", "tier": "cpu"})
    again = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert (beside.status_code, again.status_code) == (200, 200), "another project, and a second machine in it, start too"
    for opened in (beside, again):
        assert client.delete(f"/v1/sessions/{opened.json()['engine']['id']}", headers=auth("alice-token")).status_code == 200
    # An operator capped this account at one machine
    studio.store.profiles[ALICE.id]["max_sessions"] = 1
    started, listed = use("engine_start", app="blender", tier="cpu"), use("engine_list")
    model.script(reply(started, listed), reply(say("Another machine is open.")))
    message(client, film["id"], "Open Blender")
    results = tool_results(model.requests[-1])
    refusal = results[started["id"]]["content"]
    assert "FilmCraft" in refusal and "capyverse" in refusal and held.json()["engine"]["id"] in refusal, refusal
    (other,) = json.loads(results[listed["id"]]["content"])
    assert (other["id"], other["elsewhere"]) == (held.json()["engine"]["id"], "capyverse"), "the blocker is listed, marked"
    assert ended(client, film["id"])[-1]["summary"] == "No engines open, 1 open in another project"
    direct = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert direct.status_code == 409 and "capyverse" in direct.json()["detail"], "the page is told the same"


def test_a_repository_the_account_cannot_push_to_is_refused_and_left_as_it_is(studio):
    client, model, github = studio.client, studio.model, studio.github
    film = new_project(client)
    connect_alice(studio)
    link_repo(studio, film["id"], "alice-gh/film")
    # The account's access was lowered to read after the project was linked
    github.repositories["alice-gh/film"]["permissions"]["push"] = False
    before = dict(github.refs)
    saved = use("github_save", path="script.fountain", content="FADE IN:", message="Script")
    read = use("github_read", path="README.md")
    model.script(reply(saved, read), reply(say("I cannot save there.")))
    message(client, film["id"], "Save the script")
    results = tool_results(model.requests[-1])
    assert results[saved["id"]]["is_error"] and "cannot push to alice-gh/film" in results[saved["id"]]["content"]
    assert "saved nothing" in results[saved["id"]]["content"]
    assert github.refs == before and github.made_branches == []
    assert results[read["id"]]["content"] == "# alice-gh/film\n", "reading still works"


def test_the_github_client_names_the_branch_on_every_write():
    """The real client over a recorded GitHub: a save reads and commits on the branch it is given, never the default."""
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        path = request.url.path
        if request.method == "GET" and path == "/repos/o/r/contents/notes.md":
            return httpx.Response(200, json={"encoding": "base64", "content": base64.b64encode(b"old").decode(), "sha": "blob1"})
        if request.method == "PUT" and path == "/repos/o/r/contents/notes.md":
            return httpx.Response(201, json={"commit": {"html_url": "https://github.com/o/r/commit/c2"}})
        if path == "/repos/o/r/git/ref/heads/main":
            return httpx.Response(200, json={"object": {"sha": "c1"}})
        if path == "/repos/o/r/git/matching-refs/heads/moody":
            return httpx.Response(200, json=[{"ref": "refs/heads/moody-old"}, {"ref": "refs/heads/moody/mara-0123abcd"}])
        if request.method == "POST" and path == "/repos/o/r/git/refs":
            return httpx.Response(201, json={"ref": "refs/heads/moody/mara-0123abcd"})
        if path == "/repos/o/r/git/trees/c1":
            return httpx.Response(200, json={"tree": [{"path": "Game.uproject", "type": "blob", "sha": "b"}], "truncated": False})
        return httpx.Response(404, json={"message": "Not Found"})

    github = GitHub()
    github.http = httpx.Client(headers=github.http.headers, transport=httpx.MockTransport(answer))
    branch = "moody/mara-0123abcd"
    assert github.save("gho_t", "o/r", "notes.md", "new", "Notes", branch) == {"html_url": "https://github.com/o/r/commit/c2"}
    read, write = seen
    assert read.url.params["ref"] == branch
    assert json.loads(write.content) == {
        "message": "Notes", "content": base64.b64encode(b"new").decode(), "branch": branch, "sha": "blob1"}
    assert github.head("gho_t", "o/r", "main") == "c1" and github.head("gho_t", "o/r", "gone") is None
    assert github.branches_under("gho_t", "o/r", "moody/") == [branch]
    github.create_branch("gho_t", "o/r", branch, "c1")
    assert json.loads(seen[-1].content) == {"ref": f"refs/heads/{branch}", "sha": "c1"}
    assert github.files("gho_t", "o/r", "c1") == ([{"path": "Game.uproject", "type": "blob", "sha": "b"}], True)
    assert seen[-1].url.params["recursive"] == "1"


CAPYVERSE = "capy-studio/capyverse-odyssey"
LFS_POINTER = "version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 1\n"
CAPYVERSE_FILES = {
    ".gitattributes": "*.uasset filter=lfs diff=lfs merge=lfs -text\n*.umap filter=lfs diff=lfs merge=lfs -text\n"
                      "# art sources\n*.psd filter=lfs diff=lfs merge=lfs -text\n*.ini text eol=lf\n",
    "README.md": "# Capyverse Odyssey\n",
    # The editor writes some with a byte order mark
    "CapyverseOdyssey.uproject": "\ufeff" + json.dumps({
        "FileVersion": 3, "EngineAssociation": "5.8", "Category": "",
        "Modules": [{"Name": "CapyverseOdyssey", "Type": "Runtime", "LoadingPhase": "Default"}],
        "Plugins": [{"Name": "ModelingToolsEditorMode", "Enabled": True, "TargetAllowList": ["Editor"]},
                    {"Name": "CapyAbilities", "Enabled": True}, {"Name": "Bridge", "Enabled": False}],
    }, indent="\t"),
    "Config/DefaultEngine.ini": "[/Script/EngineSettings.GameMapsSettings]\n",
    "Source/CapyverseOdyssey/CapyverseOdyssey.cpp": "// The game's module\n",
    **{f"Content/{path}": LFS_POINTER for path in (
        "Maps/L_Burrow.umap", "Maps/L_Burrow_BuiltData.uasset", "Maps/L_Swamp.umap",
        "__ExternalActors__/Maps/L_Swamp/0/AB/3XK9QZ.uasset", "__ExternalActors__/Maps/L_Swamp/1/C4/9Y2M1P.uasset",
        "Blueprints/BP_Capy.uasset",
        "Characters/Capy/SK_Capy.uasset", "Characters/Capy/SKEL_Capy.uasset",
        "Characters/Capy/Animations/A_Capy_Idle.uasset", "Characters/Capy/Animations/A_Capy_Run.uasset",
        "Characters/Capy/Animations/AM_Capy_Bite.uasset", "Characters/Capy/Animations/BS_Capy_Locomotion.uasset",
        "Characters/Capy/Animations/ABP_Capy.uasset", "Characters/Capy/Animations/Capy_Dodge.uasset",
        "Environment/Swamp/SM_Lily.uasset", "Environment/Swamp/SM_Log.uasset",
        "Environment/Swamp/T_Lily_D.uasset", "Environment/Swamp/T_Lily_N.uasset",
        "Environment/Swamp/M_Swamp.uasset", "Environment/Swamp/MI_Lily_Wet.uasset",
        "UI/WBP_MainMenu.uasset", "UI/WBP_HUD.uasset",
        "Audio/S_Splash.uasset", "Audio/A_Wind.uasset", "Audio/SC_Swamp.uasset",
        "VFX/NS_Splash.uasset",
        "Data/DT_Loot.uasset",
        "Developers/alice/Scratch.uasset",
    )},
    "Plugins/Gameplay/CapyAbilities/CapyAbilities.uplugin": "{\"FriendlyName\": \"Capy Abilities\"}",
    "Plugins/Gameplay/CapyAbilities/Content/Abilities/BP_Dash.uasset": LFS_POINTER,
    "Plugins/Gameplay/CapyAbilities/Content/Animations/AS_Dash.uasset": LFS_POINTER,
    "Plugins/Gameplay/CapyAbilities/Source/CapyAbilities/CapyAbilities.cpp": "// The plugin's module\n",
    "Samples/Demo/Demo.uproject": "{\"EngineAssociation\": \"5.3\"}",
    "Samples/Demo/Content/SM_Cube.uasset": LFS_POINTER,
}
CAPYVERSE_COUNTS = {
    "maps": 2, "animations": 8, "textures": 2, "meshes": 3, "materials": 2, "blueprints": 2, "sounds": 3,
    "effects": 1, "ui": 2, "data": 1, "other": 2,
}


def unreal_project(studio: SimpleNamespace) -> dict[str, Any]:
    """A Games project linked to the team's Unreal repository, which the account can push to."""
    studio.github.add_repository(CAPYVERSE, push=True, files=CAPYVERSE_FILES)
    connect_alice(studio)
    game = new_project(studio.client, name="Capyverse Odyssey", discipline="games", format="Unreal Engine game")
    link_repo(studio, game["id"], CAPYVERSE)
    return game


def test_unreal_assets_are_read_from_the_repository_by_their_names(studio):
    client, model, github = studio.client, studio.model, studio.github
    game = unreal_project(studio)
    before = dict(github.refs)
    everything = use("unreal_assets")
    animations = use("unreal_assets", kind="animations")
    environment = use("unreal_assets", path="Content/Environment")
    model.script(reply(everything, animations, environment), reply(say("There are 28 assets.")))
    message(client, game["id"], "List me all the assets")
    results = tool_results(model.requests[-1])
    assert not any(result.get("is_error") for result in results.values()), results

    whole = json.loads(results[everything["id"]]["content"])
    assert whole["counts"] == CAPYVERSE_COUNTS
    project = whole["project"]
    assert (project["file"], project["engine_association"], project["engine"]) == (
        "CapyverseOdyssey.uproject", "5.8", "Unreal Engine 5.8")
    assert project["plugins_enabled"] == ["ModelingToolsEditorMode", "CapyAbilities"] and project["plugins_disabled"] == ["Bridge"]
    assert project["project_plugins"] == ["CapyAbilities"] and project["cpp_modules"] == ["CapyverseOdyssey"]
    assert whole["other_projects"] == ["Samples/Demo/Demo.uproject"]
    assert whole["content_roots"] == ["Content", "Plugins/Gameplay/CapyAbilities/Content"]
    assert whole["git_lfs"] == ["*.psd", "*.uasset", "*.umap"]
    listed = [path for kind in whole["assets"].values() for path in kind["paths"]]
    assert not any(path.startswith("Samples/") or "__ExternalActors__" in path for path in listed), "another project's and a map's data"
    assert whole["assets"]["maps"]["paths"] == ["Content/Maps/L_Burrow.umap", "Content/Maps/L_Swamp.umap"]
    assert "Content/Maps/L_Burrow_BuiltData.uasset" in whole["assets"]["other"]["paths"], "a .uasset is never a map"
    assert whole["assets"]["sounds"]["types"] == {"Sound Wave": 2, "Sound Cue": 1}, "A_ in Audio/ is a sound, not an animation"
    assert whole["assets"]["meshes"]["types"] == {"Static Mesh": 2, "Skeletal Mesh": 1}
    notes = " ".join(whole["notes"])
    assert "Asset Registry" in notes and "dev.epicgames.com" in notes and "Git LFS" in notes and "2 files are World Partition" in notes

    one = json.loads(results[animations["id"]]["content"])
    assert one["counts"] == {"animations": 8} and list(one["assets"]) == ["animations"]
    assert "Plugins/Gameplay/CapyAbilities/Content/Animations/AS_Dash.uasset" in one["assets"]["animations"]["paths"]
    assert one["assets"]["animations"]["types"]["named by its folder"] == 1, "Capy_Dodge, in Animations/"
    assert one["assets"]["animations"]["types"]["Animation Sequence"] == 3

    swamp = json.loads(results[environment["id"]]["content"])
    assert {kind: count for kind, count in swamp["counts"].items() if count} == {"textures": 2, "meshes": 2, "materials": 2}

    log = events(client, game["id"])["events"]
    titles = [e["data"]["title"] for e in log if e["kind"] == "tool_start"]
    # The reads of one step run at once, so they start in no set order
    assert sorted(titles) == ["Listing the Unreal project's animations", "Listing the Unreal project's assets",
                              "Listing the Unreal project's assets in Content/Environment"]
    ends = {e["data"]["call_id"]: e["data"]["summary"] for e in log if e["kind"] == "tool_end"}
    assert ends[everything["id"]].startswith("28 assets: 2 maps, 8 animations") and ends[animations["id"]] == "8 animations"
    assert github.refs == before and github.made_branches == [], "reading the team's repository changed nothing"


def test_a_tree_github_truncates_is_walked_a_subtree_at_a_time(studio):
    client, model, github = studio.client, studio.model, studio.github
    game = unreal_project(studio)
    listings = []
    for limit in (100_000, 12):
        github.tree_limit = limit
        calls = len(github.tree_calls)
        listing = use("unreal_assets")
        model.script(reply(listing), reply(say("Listed.")))
        message(client, game["id"], "All the assets")
        listings.append((json.loads(tool_results(model.requests[-1])[listing["id"]]["content"]), github.tree_calls[calls:]))
    (whole, untruncated), (walked, truncated) = listings
    assert untruncated == [(github.refs[(CAPYVERSE, "main")], True)], "one recursive listing where GitHub gives it all"
    assert any(not recursive for _, recursive in truncated) and len(truncated) > len(untruncated)
    assert walked == whole, "the walk finds every asset the whole listing does"


def test_unreal_assets_cuts_long_lists_and_says_how_many_more(studio, monkeypatch):
    client, model = studio.client, studio.model
    game = unreal_project(studio)
    monkeypatch.setattr("agent.ASSET_PATHS_EACH", 2)
    listing = use("unreal_assets")
    model.script(reply(listing), reply(say("Listed.")))
    message(client, game["id"], "All the assets")
    found = json.loads(tool_results(model.requests[-1])[listing["id"]]["content"])
    animations = found["assets"]["animations"]
    assert len(animations["paths"]) == 2 and animations["count"] == 8 and animations["more"] == 6
    assert found["counts"] == CAPYVERSE_COUNTS, "the counts are of everything"
    assert any("left out" in note for note in found["notes"])


def test_unreal_assets_says_when_the_repository_is_not_an_unreal_project(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    connect_alice(studio)
    link_repo(studio, film["id"], "alice-gh/film")
    listing = use("unreal_assets")
    model.script(reply(listing), reply(say("No Unreal project there.")))
    message(client, film["id"], "List the maps")
    result = tool_results(model.requests[-1])[listing["id"]]
    assert result["is_error"] and "no .uproject" in result["content"]


def test_the_unreal_skill_is_read_for_the_disciplines_that_use_unreal():
    skills = read_skills(skills_directory())
    chosen = {discipline: [skill.name for skill in skills_for(skills, CATALOG, discipline)]
              for discipline in ("games", "architecture", "experiences", "media")}
    assert all("unreal" in chosen[discipline] for discipline in ("games", "architecture", "experiences"))
    assert "unreal" not in chosen["media"] and "filmcraft" in chosen["media"] and "filmcraft" not in chosen["games"]
    text = next(skill for skill in skills if skill.name == "unreal").body
    assert all(name in text for name in ("unreal_assets", "github_save", "unreal_projects", "unreal_open", "engine_show"))


def connect(
    studio: SimpleNamespace, flow: str = "github", code: str = "good-code", token: str = "alice-token",
    return_to: str = f"{SITE}/app/",
) -> Any:
    """Connect an account through one flow's authorization page and callback, as a browser would."""
    url = studio.client.post(f"/v1/{flow}/connect", headers=auth(token), json={"return_to": return_to}).json()["url"]
    state = parse_qs(urlsplit(url).query)["state"][0]
    return studio.client.get(f"/v1/{flow}/callback", params={"code": code, "state": state}, follow_redirects=False)


def connect_alice(studio: SimpleNamespace, return_to: str = f"{SITE}/app/", code: str = "good-code") -> Any:
    return connect(studio, "github", code, "alice-token", return_to)


@pytest.fixture
def unreal_on_epic_link(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unreal as a person's own license (`byol`) of a pinned release: the route where their Epic connection pulls the
    editor, which the catalog does not offer while the editor comes installed on every Unreal machine."""
    monkeypatch.setitem(CATALOG.apps["unreal"], "status", "byol")
    monkeypatch.setitem(CATALOG.apps["unreal"], "version", "5.8")


@pytest.fixture
def unreal_for_everyone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unreal open to every account, as it is once it leaves the team's (`available`)."""
    monkeypatch.setitem(CATALOG.apps["unreal"], "status", "available")


def connect_epic(studio: SimpleNamespace, code: str = "epic-code", token: str = "alice-token") -> Any:
    return connect(studio, "epic", code, token)


def expire(store: FakeStore, user: User, seconds_left: float) -> None:
    """Move a GitHub connection's token to expire that many seconds from now."""
    store.tables["github_connections"][user.id]["token_expires_at"] = (moment() + timedelta(seconds=seconds_left)).isoformat()


def plain_tokens(github: FakeGitHub) -> set[str]:
    """Every token and refresh token GitHub granted, as they would read in the clear."""
    return set(github.owners) | {f"ghr_{who}_{number}" for who in ("alice", "bob") for number in range(1, 30)}


def test_github_connects_as_the_apps_user_authorization_and_links_projects(studio):
    client, store, github = studio.client, studio.store, studio.github
    assert client.get("/v1/github", headers=auth("alice-token")).json() == {"configured": True, "connected": False}
    assert client.get("/v1/github/repos", headers=auth("alice-token")).status_code == 409
    url = client.post("/v1/github/connect", headers=auth("alice-token"), json={"return_to": f"{SITE}/app/?p=1#top"}).json()["url"]
    parts = urlsplit(url)
    query = parse_qs(parts.query)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == "https://github.com/login/oauth/authorize"
    assert query["client_id"] == [APP_CLIENT] and "scope" not in query, "a GitHub App asks for its permissions, not scopes"
    assert query["redirect_uri"] == ["http://testserver/v1/github/callback"]
    assert read_state(SECRET, query["state"][0])["u"] == ALICE.id
    assert read_state(SECRET, query["state"][0], flow=EPIC_FLOW) is None, "a GitHub state is no Epic state"

    back = client.get("/v1/github/callback", params={"code": "good-code", "state": query["state"][0]}, follow_redirects=False)
    assert back.status_code == 303 and back.headers["location"] == f"{SITE}/app/?p=1&github=connected#top"
    assert github.redirects == ["http://testserver/v1/github/callback"]
    (row,) = store.tables["github_connections"].values()
    assert not plain_tokens(github) & set(json.dumps(row).replace('"', " ").split()), "no token in the clear"
    assert unseal(SECRET, row["token_encrypted"]) == "ghu_alice_1" and unseal(SECRET, row["refresh_token_encrypted"]) == "ghr_alice_1"
    hours = (datetime.fromisoformat(row["token_expires_at"]) - moment()).total_seconds() / 3600
    months = (datetime.fromisoformat(row["refresh_expires_at"]) - moment()).days / 30
    assert 7.9 < hours <= 8 and 6 <= months < 6.2, "eight hours for the token, six months for its refresh"
    assert (row["github_id"], row["name"]) == (1001, "Alice Example")
    assert client.get("/v1/github", headers=auth("alice-token")).json() == {
        "configured": True, "connected": True, "login": "alice-gh", "avatar_url": "https://avatars.example.test/alice"}
    assert client.get("/v1/github", headers=auth("bob-token")).json()["connected"] is False
    repos = client.get("/v1/github/repos", headers=auth("alice-token")).json()["repos"]
    assert repos == [{"full_name": "alice-gh/film", "private": True, "html_url": "https://github.com/alice-gh/film",
                      "updated_at": "2026-11-20T00:00:00Z"}], "the app's installations only: not a public repository it is not on"

    film = new_project(client)
    link = lambda body: client.post(f"/v1/projects/{film['id']}/github", headers=auth("alice-token"), json=body)
    # Each new repository starts the agent's short turn about it: two below
    studio.model.script(*[reply(say("A repository. Shall I scan it all?"))] * 2)
    linked = link({"repo": "alice-gh/film"}).json()["project"]
    assert (linked["github_repo"], linked["github_branch"]) == ("alice-gh/film", None)
    github.add_repository("someone/sealed", push=False, pull=False)
    assert link({"repo": "someone/sealed"}).status_code == 403, "a repository the account cannot read"
    read_only = link({"repo": "someone/theirs"})
    assert read_only.json()["project"]["github_repos"][-1] == "someone/theirs", "reading is enough to link and ask about it"
    assert link({"repo": "someone/missing"}).status_code == 404
    assert link({"repo": "not a repo"}).status_code == 400
    assert link({}).status_code == 400
    made = link({"create": {"name": "mara-film"}})
    assert made.status_code == 400 and "create it on GitHub" in made.json()["detail"], "the app makes no repository"
    github.commit("alice-gh/film", "release", {"README.md": "release"})
    assert link({"repo": "alice-gh/film", "branch": "release"}).json()["project"]["github_branch"] == "release"
    assert link({"repo": "alice-gh/film", "branch": "nope"}).status_code == 404
    assert link({"repo": "alice-gh/film", "branch": "a b"}).status_code == 400
    assert client.post(f"/v1/projects/{film['id']}/github", headers=auth("bob-token"), json={"repo": "alice-gh/film"}).status_code == 404
    unlinked = client.delete(f"/v1/projects/{film['id']}/github", headers=auth("alice-token")).json()["project"]
    assert (unlinked["github_repo"], unlinked["github_branch"]) == (None, None)
    assert client.delete("/v1/github", headers=auth("alice-token")).json() == {"configured": True, "connected": False}
    assert store.tables["github_connections"] == {}


def test_an_expiring_token_is_refreshed_before_use_and_a_refused_refresh_asks_to_connect_again(studio):
    client, store, github, sessions = studio.client, studio.store, studio.github, studio.sessions
    connect_alice(studio)
    listed = lambda: client.get("/v1/github/repos", headers=auth("alice-token"))
    assert listed().status_code == 200 and github.refreshes == [], "a token with hours left is used as it is"

    expire(store, ALICE, 120)
    assert listed().status_code == 200
    assert github.refreshes == ["ghr_alice_1"], "refreshed once, minutes before it would expire"
    row = store.tables["github_connections"][ALICE.id]
    renewed = unseal(SECRET, row["token_encrypted"])
    assert renewed != "ghu_alice_1" and renewed in github.live and "ghu_alice_1" not in github.live
    assert unseal(SECRET, row["refresh_token_encrypted"]) != "ghr_alice_1", "the new refresh token is the one kept"
    assert datetime.fromisoformat(row["token_expires_at"]) > moment() + timedelta(hours=7)
    assert listed().status_code == 200 and len(github.refreshes) == 1

    # Another refresh uses the same refresh token first, as two engines starting at once would
    expire(store, ALICE, -60)
    used = unseal(SECRET, store.tables["github_connections"][ALICE.id]["refresh_token_encrypted"])

    def race() -> None:
        winner = github.refresh(APP_CLIENT, SECRETS[APP_CLIENT], used)
        store.update("github_connections", Sessions.sealed_grant(SECRET, winner), user_id=f"eq.{ALICE.id}")

    github.racer = race
    token = sessions.github_token(ALICE.id)
    assert token == unseal(SECRET, store.tables["github_connections"][ALICE.id]["token_encrypted"]) and token in github.live, (
        "the loser of the race takes the pair the winner stored"
    )

    expire(store, ALICE, -60)
    github.refresh_tokens.clear()
    refused = listed()
    assert refused.status_code == 409 and "Connect GitHub again" in refused.json()["detail"]


def test_the_repositories_offered_are_the_apps_installations_and_a_missing_one_has_an_install_link(studio):
    client, store, github = studio.client, studio.store, studio.github
    github.add_repository("studio/multiverse-br", push=True, updated="2026-11-23T00:00:00Z", installation=None)
    github.install("studio/multiverse-br", 3, "studio", {"alice-gh", "bob-gh"})
    github.add_repository("bob-gh/drafts", push=True, installation=2)
    github.add_repository("other-org/game", push=True, updated="2026-11-24T00:00:00Z", installation=None)
    connect_alice(studio)
    names = lambda: [repo["full_name"] for repo in client.get("/v1/github/repos", headers=auth("alice-token")).json()["repos"]]
    assert names() == ["studio/multiverse-br", "alice-gh/film"], "her account's and her organization's, newest first"

    page = f"{SITE}/app/?project=p1"
    url = client.post("/v1/github/install", headers=auth("alice-token"), json={"return_to": page}).json()["url"]
    parts = urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == f"https://github.com/apps/{SLUG}/installations/new"
    state = parse_qs(parts.query)["state"][0]
    assert (read_state(SECRET, state)["u"], read_state(SECRET, state)["r"]) == (ALICE.id, page)
    assert client.post("/v1/github/install", headers=auth("alice-token"), json={"return_to": "https://evil.example/"}).status_code == 400
    game = new_project(client, discipline="games", format="Unreal Engine game")
    missing = client.post(f"/v1/projects/{game['id']}/github", headers=auth("alice-token"), json={"repo": "other-org/game"})
    assert missing.status_code == 404 and "not installed" in missing.json()["detail"]

    # The owner installs the app there; GitHub brings the state back with the authorization it asks for
    github.install("other-org/game", 4, "other-org", {"alice-gh"})
    back = client.get("/v1/github/callback", params={"code": "next-code", "state": state, "setup_action": "install",
                                                     "installation_id": "4"}, follow_redirects=False)
    assert back.headers["location"] == f"{page}&github=installed"
    assert names() == ["other-org/game", "studio/multiverse-br", "alice-gh/film"]
    exchanged = len(github.redirects)
    before = copy.deepcopy(store.tables["github_connections"])
    for arrival in ({"code": "c", "setup_action": "install", "installation_id": "5"},
                    {"setup_action": "request"},
                    {"code": "good-code", "state": sign_state("not-our-secret", BOB.id, SITE), "setup_action": "update"}):
        landed = client.get("/v1/github/callback", params=arrival, follow_redirects=False)
        outcome = "requested" if arrival["setup_action"] == "request" else "installed"
        assert landed.status_code == 303 and landed.headers["location"] == f"{SITE}/app/?github={outcome}", arrival
    assert len(github.redirects) == exchanged and store.tables["github_connections"] == before, (
        "an installation that comes back without Moody's state connects nobody and exchanges nothing"
    )
    asked = client.get("/v1/github/callback", params={"state": sign_state(SECRET, ALICE.id, page), "setup_action": "request"},
                       follow_redirects=False)
    assert asked.headers["location"] == f"{page}&github=requested", "a member's request, waiting for the owner"


def test_a_newly_linked_repository_is_read_by_the_agent_which_says_what_it_is_and_offers_to_scan_it(studio):
    client, model, jobs, store = studio.client, studio.model, studio.jobs, studio.store
    connect_alice(studio)
    film = new_project(client)
    top = use("github_read", path="")
    model.script(reply(top), reply(say("It's the film's repository: a script and a shot list. Want me to scan the whole project?")))
    linked = client.post(f"/v1/projects/{film['id']}/github", headers=auth("alice-token"), json={"repo": "alice-gh/film"})
    assert linked.status_code == 200 and linked.json()["project"]["github_repo"] == "alice-gh/film"
    turns = len(jobs.turns)
    log = events(client, film["id"])
    (note,) = [e for e in log["events"] if e["kind"] == "user_message"]
    assert note["data"]["linked"] == "alice-gh/film" and "alice-gh/film" in note["data"]["text"]
    assert "not the person's words" in note["data"]["text"] and "scan the whole project" in note["data"]["text"]
    assert any(e["kind"] == "tool_end" and e["data"]["call_id"] == top["id"] for e in log["events"]), "it read the top level"
    said = [e["data"]["text"] for e in log["events"] if e["kind"] == "text"]
    assert said and said[-1].endswith("Want me to scan the whole project?")
    assert not log["running"], "the turn is over: the person answers when they like"

    branch = client.post(f"/v1/projects/{film['id']}/github", headers=auth("alice-token"),
                         json={"repo": "alice-gh/film", "branch": "main"})
    assert branch.status_code == 200 and len(jobs.turns) == turns, "the repository it already had starts nothing"

    store.moody_begin_turn(film["id"], ALICE.id, "Cut it", 120)
    studio.github.add_repository("alice-gh/other", push=True)
    busy = client.post(f"/v1/projects/{film['id']}/github", headers=auth("alice-token"), json={"repo": "alice-gh/other"})
    assert busy.status_code == 200 and busy.json()["project"]["github_repos"][-1] == "alice-gh/other", "the link stands"
    assert len(jobs.turns) == turns, "no turn starts beside the one that runs"
    assert not [e for e in events(client, film["id"])["events"] if e["data"].get("linked") == "alice-gh/other"]


def test_connecting_an_account_the_app_is_installed_nowhere_for_goes_on_to_pick_its_repositories(studio):
    client, github = studio.client, studio.github
    del github.installed[1]
    page = f"{SITE}/app/?settings=connections"
    url = client.post("/v1/github/connect", headers=auth("alice-token"), json={"return_to": page}).json()["url"]
    back = client.get("/v1/github/callback", params={"code": "good-code", "state": parse_qs(urlsplit(url).query)["state"][0]},
                      follow_redirects=False)
    parts = urlsplit(back.headers["location"])
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == f"https://github.com/apps/{SLUG}/installations/new"
    state = parse_qs(parts.query)["state"][0]
    assert (read_state(SECRET, state)["u"], read_state(SECRET, state)["r"]) == (ALICE.id, page)
    assert client.get("/v1/github", headers=auth("alice-token")).json()["connected"] is True, "connected before picking"

    github.install("alice-gh/film", 1, "alice-gh", {"alice-gh"})
    installed = client.get("/v1/github/callback", params={"code": "next-code", "state": state, "setup_action": "install",
                                                          "installation_id": "1"}, follow_redirects=False)
    assert installed.headers["location"] == f"{page}&github=installed", "back on the page it left, once"


def test_a_github_callback_whose_state_was_not_signed_here_is_refused(studio):
    client, store, github = studio.client, studio.store, studio.github
    page = f"{SITE}/app/"
    genuine = sign_state(SECRET, ALICE.id, page)
    body, _, mac = genuine.partition(".")
    payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    swapped = base64.urlsafe_b64encode(json.dumps({**payload, "u": BOB.id}).encode()).rstrip(b"=").decode()
    forgeries = {
        "another secret": sign_state("not-our-secret", ALICE.id, page),
        "a payload changed under its signature": f"{swapped}.{mac}",
        "an expired state": sign_state(SECRET, ALICE.id, page, now=time.time() - 3600),
        "another flow's state": sign_state(SECRET, ALICE.id, page, flow=EPIC_FLOW),
        "no signature": body,
        "nothing": "",
        "garbage": "x.y",
    }
    for name, state in forgeries.items():
        refused = client.get("/v1/github/callback", params={"code": "good-code", "state": state}, follow_redirects=False)
        assert refused.status_code == 400 and "location" not in refused.headers, name
        refused = client.get("/v1/epic/callback", params={"code": "epic-code", "state": state if name != "another flow's state"
                                                          else genuine}, follow_redirects=False)
        assert refused.status_code == 400 and "location" not in refused.headers, f"Epic: {name}"
    assert github.redirects == [], "no code was exchanged"
    assert store.tables["github_connections"] == {} and store.tables["epic_connections"] == {}


def test_github_never_sends_anyone_off_the_site(studio):
    client, store = studio.client, studio.store
    for elsewhere in ("https://evil.example/", "https://site.example.test.evil.example/app/", "https://site.example.test@evil.example/",
                      "//evil.example/", "javascript:alert(1)", f"{SITE}\\@evil.example", "http://site.example.test/app/"):
        for route in ("/v1/github/connect", "/v1/github/install", "/v1/epic/connect"):
            refused = client.post(route, headers=auth("alice-token"), json={"return_to": elsewhere})
            assert refused.status_code == 400, (route, elsewhere)
    # A state this deployment signed can still not name a page off the site
    signed_elsewhere = sign_state(SECRET, ALICE.id, "https://evil.example/")
    refused = client.get("/v1/github/callback", params={"code": "good-code", "state": signed_elsewhere}, follow_redirects=False)
    assert refused.status_code == 400 and "location" not in refused.headers
    declined = client.get("/v1/github/callback", params={"error": "access_denied", "state": sign_state(SECRET, ALICE.id, SITE)},
                          follow_redirects=False)
    assert declined.status_code == 303 and declined.headers["location"] == f"{SITE}?github=failed"
    bad_code = client.get("/v1/github/callback", params={"code": "stolen", "state": sign_state(SECRET, ALICE.id, f"{SITE}/app/")},
                          follow_redirects=False)
    assert bad_code.headers["location"] == f"{SITE}/app/?github=failed" and store.tables["github_connections"] == {}


def test_github_and_epic_wait_for_their_apps(world):
    client = world[0]
    assert client.get("/v1/github", headers=auth("alice-token")).json() == {"configured": False, "connected": False}
    assert client.get("/v1/epic", headers=auth("alice-token")).json() == {"configured": False, "connected": False, "linked": None}
    for route in ("/v1/github/connect", "/v1/github/install", "/v1/epic/connect"):
        assert client.post(route, headers=auth("alice-token"), json={"return_to": f"{SITE}/app/"}).status_code == 503, route
    refused = client.get("/v1/github/callback", params={"code": "c", "state": sign_state("", ALICE.id, SITE), "setup_action": "install"},
                         follow_redirects=False)
    assert refused.status_code == 400
    refused = client.get("/v1/epic/callback", params={"code": "c", "state": sign_state("", ALICE.id, SITE, flow=EPIC_FLOW)},
                         follow_redirects=False)
    assert refused.status_code == 400


def test_epic_is_a_connection_of_its_own_that_reads_packages_and_nothing_else(studio):
    client, store, github, launcher = studio.client, studio.store, studio.github, studio.launcher
    status = lambda token="alice-token": client.get("/v1/epic", headers=auth(token)).json()
    assert status() == {"configured": True, "connected": False, "linked": None}
    url = client.post("/v1/epic/connect", headers=auth("alice-token"), json={"return_to": f"{SITE}/app/"}).json()["url"]
    query = parse_qs(urlsplit(url).query)
    assert query["client_id"] == [EPIC_CLIENT] and query["scope"] == ["read:packages"]
    assert query["redirect_uri"] == ["http://testserver/v1/epic/callback"]
    assert read_state(SECRET, query["state"][0], flow=EPIC_FLOW)["u"] == ALICE.id and read_state(SECRET, query["state"][0]) is None

    wrong_app = client.get("/v1/epic/callback", params={"code": "good-code", "state": query["state"][0]}, follow_redirects=False)
    assert wrong_app.headers["location"] == f"{SITE}/app/?epic=failed", "a GitHub App code is not the Epic app's"
    assert connect_epic(studio).headers["location"] == f"{SITE}/app/?epic=connected"
    (row,) = store.tables["epic_connections"].values()
    epic_token = unseal(SECRET, row["token_encrypted"])
    assert epic_token.startswith("gho_alice_epic") and epic_token not in json.dumps(row) and row["scope"] == "read:packages"
    assert store.tables["github_connections"] == {}, "Epic connects no repositories"
    assert client.get("/v1/github", headers=auth("alice-token")).json()["connected"] is False

    assert status() == {"configured": True, "connected": True, "login": "alice-gh", "linked": False}
    assert github.registry_checks[-1] == ("alice-gh", epic_token), "asked with her login and token"
    github.pullers.add(epic_token)
    assert status()["linked"] is True
    github.registry_refusal = GitHubError(502, "ghcr.io answered 502")
    unknown = status()
    assert unknown["linked"] is None and "502" in unknown["detail"]
    github.registry_refusal = None
    github.live.discard(epic_token)
    revoked = status()
    assert revoked["linked"] is None and "Connect Epic again" in revoked["detail"], "a refusal of a dead token is no answer"
    assert status("bob-token") == {"configured": True, "connected": False, "linked": None}

    launcher.credentials[ALICE.id] = {"REGISTRY_USERNAME": "alice-gh", "REGISTRY_PASSWORD": epic_token}
    connect_epic(studio, "epic-next-code")
    renewed = unseal(SECRET, store.tables["epic_connections"][ALICE.id]["token_encrypted"])
    assert launcher.credentials[ALICE.id]["REGISTRY_PASSWORD"] == renewed != epic_token, "connecting again refreshes the pull"
    connect_alice(studio)
    client.delete("/v1/github", headers=auth("alice-token"))
    assert ALICE.id in launcher.credentials, "disconnecting GitHub leaves the Epic connection as it is"
    assert client.delete("/v1/epic", headers=auth("alice-token")).json() == {"configured": True, "connected": False, "linked": None}
    assert launcher.credentials == {} and store.tables["epic_connections"] == {}


def test_unreal_starts_for_anyone_and_brings_the_editor_only_for_an_epic_connection_the_registry_lets_pull(studio, unreal_on_epic_link):
    client, github, launcher, store = studio.client, studio.github, studio.launcher, studio.store
    game = new_project(client, discipline="games", format="World")

    def start(token: str = "alice-token", project: dict[str, Any] = game) -> dict[str, Any]:
        response = client.post(f"/v1/projects/{project['id']}/engines", headers=auth(token), json={"app": "unreal", "tier": "t4"})
        assert response.status_code == 200, response.text
        engine = response.json()["engine"]
        assert store.sessions[engine["id"]]["status"] == "running"
        return engine

    def stop(engine: dict[str, Any], token: str = "alice-token") -> None:
        client.delete(f"/v1/sessions/{engine['id']}", headers=auth(token))

    small = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "cpu"})
    assert small.status_code == 400 and small.json()["detail"] == "Unreal Engine needs a machine with 16 GB of memory or more.", (
        "Unreal needs no GPU, but its editor and its builds need the memory"
    )

    stop(start())
    connect_alice(studio)
    stop(start())
    assert github.registry_checks == [], "a GitHub App connection is not asked about Epic"
    connect_epic(studio)
    stop(start())
    github.registry_refusal = GitHubError(502, "ghcr.io answered 502")
    stop(start())
    github.registry_refusal = None
    assert launcher.own_copies == [None] * 4, (
        "without Epic, with GitHub alone, unlinked, and while the registry fails, the engine starts without the editor"
    )
    assert launcher.credentials == {}, "a start without the editor keeps no credential for a pull"

    epic_token = unseal(SECRET, store.tables["epic_connections"][ALICE.id]["token_encrypted"])
    github.pullers.add(epic_token)
    engine = start()
    assert launcher.own_copies[-1] == OwnCopy("5.8")
    assert launcher.credentials == {ALICE.id: {"REGISTRY_USERNAME": "alice-gh", "REGISTRY_PASSWORD": epic_token}}, (
        "pulled with her own Epic connection's login and token, kept for her before the start"
    )
    assert epic_token not in json.dumps(store.sessions) + json.dumps(engine), "the token is kept nowhere with the session"
    theirs = new_project(client, "bob-token", discipline="games", format="World")
    stop(start("bob-token", theirs), "bob-token")
    assert launcher.own_copies[-1] is None and BOB.id not in launcher.credentials, "another user's link is not Bob's"
    stop(engine)
    client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "t4"})
    assert launcher.own_copies[-1] is None, "an app on Moody's own license gets no credential"
    client.delete("/v1/epic", headers=auth("alice-token"))
    assert launcher.credentials == {}, "disconnecting Epic deletes it"


def test_a_queued_unreal_start_reads_the_epic_link_it_has_when_it_starts(studio, unreal_on_epic_link):
    client, sessions, store, github = studio.client, studio.sessions, studio.store, studio.github
    connect_epic(studio)
    github.pullers.add(unseal(SECRET, store.tables["epic_connections"][ALICE.id]["token_encrypted"]))
    object.__setattr__(sessions.config, "capacity", 0)
    game = new_project(client, discipline="games", format="World")
    queued = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
    assert queued.json()["engine"]["status"] == "queued"
    client.delete("/v1/epic", headers=auth("alice-token"))
    object.__setattr__(sessions.config, "capacity", 10)
    sessions.reconcile()
    (session,) = store.sessions.values()
    assert session["status"] == "running", "the desktop starts without the editor the disconnect took away"
    assert studio.launcher.own_copies == [None] and studio.launcher.credentials == {}


MULTIVERSE = "studio/multiverse-br"


def test_an_unreal_start_of_a_linked_project_clones_with_a_fresh_token_no_row_keeps(studio, unreal_for_everyone):
    client, store, github, launcher, model = studio.client, studio.store, studio.github, studio.launcher, studio.model
    github.add_repository(MULTIVERSE, push=True, installation=None)
    github.install(MULTIVERSE, 3, "studio", {"alice-gh"})
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 2
    connect_alice(studio)
    imported = client.post("/v1/projects", headers=auth("alice-token"),
                           json={"name": "MultiverseBR", "discipline": "games", "format": "Unreal Engine game", "github_repo": MULTIVERSE})
    game = imported.json()["project"]
    assert (game["github_repo"], game["github_branch"]) == (MULTIVERSE, None), "imported from GitHub, it starts linked"
    refused = client.post("/v1/projects", headers=auth("alice-token"),
                          json={"name": "x", "discipline": "games", "github_repo": "other-org/missing"})
    assert refused.status_code == 404 and len(store.tables["projects"]) == 1, "nothing is made for a repository it cannot reach"

    expire(store, ALICE, 3600)
    response = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
    engine = response.json()["engine"]
    clone = launcher.clones[-1]
    token = unseal(SECRET, store.tables["github_connections"][ALICE.id]["token_encrypted"])
    assert github.refreshes == ["ghr_alice_1"] and token != "ghu_alice_1", "an hour left is not fresh enough to clone with"
    assert clone == Clone(repo=MULTIVERSE, branch="main", name="Alice Example", email="1001+alice-gh@users.noreply.github.com",
                          token=token)
    assert clone.environment() == {"MOODY_GIT_TOKEN": token, "MOODY_GIT_REPO": MULTIVERSE, "MOODY_GIT_BRANCH": "main",
                                   "MOODY_GIT_NAME": "Alice Example", "MOODY_GIT_EMAIL": "1001+alice-gh@users.noreply.github.com"}
    assert token not in repr(clone)

    sandbox = store.sessions[engine["id"]]["sandbox_id"]
    path = f"/home/ubuntu/workspace/projects/{game['id']}/multiverse-br"
    listing = lambda: next(e for e in client.get(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token")).json()["engines"]
                           if e["id"] == engine["id"])
    assert "clone" not in listing(), "a machine that reports no clone shows none"
    launcher.clone_states[sandbox] = {"state": "cloning", "path": path, "detail": "Git LFS: 812 of 4,210 files"}
    assert listing()["clone"] == {"state": "cloning", "path": path, "detail": "Git LFS: 812 of 4,210 files"}
    model.script(reply(say("It is still cloning.")))
    message(client, game["id"], "Is my game there?")
    assert f"still cloning {MULTIVERSE}" in turn_state(model.requests[-1])
    launcher.clone_states[sandbox] = {"state": "failed", "path": path, "detail": "fatal: Authentication failed"}
    model.script(reply(say("It did not clone.")))
    message(client, game["id"], "And now?")
    assert "could not clone" in turn_state(model.requests[-1]) and "Authentication failed" in turn_state(model.requests[-1])
    launcher.clone_states[sandbox] = {"state": "done", "path": path, "detail": ""}
    model.script(reply(say("Here it is.")))
    message(client, game["id"], "And now?")
    assert listing()["clone"]["state"] == "done" and "clon" not in turn_state(model.requests[-1])
    launcher.clone_states[sandbox] = {"state": "lost", "path": 3}
    assert "clone" not in listing(), "an answer outside the machine's contract is not shown"

    granted = plain_tokens(github)
    kept = json.dumps({table: rows for table, rows in store.tables.items()}, default=str) + json.dumps(listing())
    assert not {word for word in granted if word in kept}, "no token in any row, event, message, or listing"

    client.delete(f"/v1/sessions/{engine['id']}", headers=auth("alice-token"))
    github.commit(MULTIVERSE, "release", {"README.md": "release"})
    link_repo(studio, game["id"], MULTIVERSE, branch="release")
    client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
    assert launcher.clones[-1].branch == "release", "the branch the project chose"
    assert len(github.refreshes) == 1, "a token with most of its hours left is not refreshed again"
    client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "t4"})
    assert launcher.clones[-1] is None, "only Unreal clones"
    for engine_row in list(store.sessions.values()):
        client.delete(f"/v1/sessions/{engine_row['id']}", headers=auth("alice-token"))

    unlinked = new_project(client, discipline="games", format="Unreal Engine game")
    client.post(f"/v1/projects/{unlinked['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
    assert launcher.clones[-1] is None, "a project with no repository clones nothing"
    for engine_row in list(store.sessions.values()):
        client.delete(f"/v1/sessions/{engine_row['id']}", headers=auth("alice-token"))
    expire(store, ALICE, -60)
    github.refresh_tokens.clear()
    started = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"})
    assert store.sessions[started.json()["engine"]["id"]]["status"] == "running" and launcher.clones[-1] is None, (
        "where GitHub will not renew the token, the engine starts without the clone rather than not at all"
    )


def test_one_users_github_and_epic_connections_never_reach_another(studio, unreal_on_epic_link):
    client, store, github, launcher = studio.client, studio.store, studio.github, studio.launcher
    github.add_repository(MULTIVERSE, push=True, installation=None)
    github.install(MULTIVERSE, 3, "studio", {"alice-gh"})
    github.add_repository("bob-gh/drafts", push=True, installation=2, updated="2026-11-22T00:00:00Z")
    connect_alice(studio)
    connect_epic(studio)
    assert connect(studio, "github", "bob-code", "bob-token").headers["location"].endswith("github=connected")
    assert set(store.tables["github_connections"]) == {ALICE.id, BOB.id} and set(store.tables["epic_connections"]) == {ALICE.id}

    bobs = lambda path, **kwargs: client.request(kwargs.pop("method", "GET"), path, headers=auth("bob-token"), **kwargs)
    assert [repo["full_name"] for repo in bobs("/v1/github/repos").json()["repos"]] == ["bob-gh/drafts"]
    assert bobs("/v1/github").json()["login"] == "bob-gh" and bobs("/v1/epic").json()["connected"] is False
    project = bobs("/v1/projects", method="POST", json={"name": "Mine", "discipline": "games", "format": "Unreal Engine game"}).json()["project"]
    stolen = bobs(f"/v1/projects/{project['id']}/github", method="POST", json={"repo": MULTIVERSE})
    assert stolen.status_code == 404, "Alice's organization's repository is not Bob's to link"
    studio.model.script(reply(say("Bob's drafts. Shall I scan them?")))
    bobs(f"/v1/projects/{project['id']}/github", method="POST", json={"repo": "bob-gh/drafts"})
    bobs(f"/v1/projects/{project['id']}/engines", method="POST", json={"app": "unreal", "tier": "t4"})
    clone = launcher.clones[-1]
    bob_token = unseal(SECRET, store.tables["github_connections"][BOB.id]["token_encrypted"])
    assert (clone.repo, clone.token, clone.name, clone.email) == ("bob-gh/drafts", bob_token, "bob-gh", "1002+bob-gh@users.noreply.github.com")
    assert launcher.own_copies[-1] is None and BOB.id not in launcher.credentials, "Alice's Epic link is not Bob's"

    # Alice's callback state cannot connect Bob, nor Bob's Alice
    state = parse_qs(urlsplit(client.post("/v1/github/connect", headers=auth("alice-token"),
                                          json={"return_to": f"{SITE}/app/"}).json()["url"]).query)["state"][0]
    client.get("/v1/github/callback", params={"code": "next-code", "state": state}, follow_redirects=False)
    assert unseal(SECRET, store.tables["github_connections"][BOB.id]["token_encrypted"]) == bob_token
    client.delete("/v1/github", headers=auth("alice-token"))
    client.delete("/v1/epic", headers=auth("alice-token"))
    assert set(store.tables["github_connections"]) == {BOB.id}, "a disconnect is the user's own"
    assert bobs("/v1/github/repos").status_code == 200


def running_unreal(studio: SimpleNamespace, linked: bool = True, sessions: int = 1) -> tuple[dict[str, Any], dict[str, Any], str]:
    """A Games project with a running Unreal engine, its Epic connection linked or not: the project, the engine, its Sandbox."""
    studio.store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = sessions
    connect_alice(studio)
    connect_epic(studio)
    if linked:
        studio.github.pullers.add(unseal(SECRET, studio.store.tables["epic_connections"][ALICE.id]["token_encrypted"]))
    game = new_project(studio.client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    engine = studio.client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "unreal", "tier": "t4"}).json()["engine"]
    return game, engine, studio.store.sessions[engine["id"]]["sandbox_id"]


def uproject(path: str, association: str = "5.9", not_fetched: int = 0) -> dict[str, Any]:
    """A .uproject as the machine reports what it found (`addons/modal/unreal/projects.py`): a C++ game in Git LFS.

    Its plugins are one of the engine's, one in the repository with its source, one in the
    repository as binaries only, and one from the marketplace that the repository does not carry.
    """
    def plugin(name: str, **where: Any) -> dict[str, Any]:
        return {"name": name, "in_repository": False, "source_in_repository": False, "path": None, "marketplace": False, **where}

    return {
        "path": path, "name": PurePosixPath(path).stem, "folder": str(PurePosixPath(path).parent),
        "engine_association": association, "engine_version": association,
        "modules": [{"name": "EmberRidge", "type": "Runtime", "loading_phase": "Default"}],
        "plugins": [
            plugin("ModelingToolsEditorMode"),
            plugin("RidgeTools", in_repository=True, source_in_repository=True, path="Plugins/RidgeTools"),
            plugin("Wwise", in_repository=True, path="Plugins/Wwise"),
            plugin("VoxelPro", marketplace=True),
        ],
        "repository": {"root": str(PurePosixPath(path).parent), "branch": "main", "remote": "https://github.com/studio/game",
                       "submodules": [], "lfs": {"uses_lfs": True, "files": 109, "fetched": 109 - not_fetched,
                                                 "not_fetched": not_fetched}},
        "size_bytes": 2_400_000_000, "size": "2.4 GB",
    }


def screens(client: TestClient, project_id: str) -> list[dict[str, Any]]:
    """What the agent put on the person's screen, in order."""
    return [event["data"] for event in events(client, project_id)["events"] if event["kind"] == "screen"]


def turn_state(request: dict[str, Any]) -> str:
    """The project's state a request's turn started with."""
    return said(request)[1]


def test_a_running_unreal_engine_reports_both_pictures_with_links_minted_for_the_page(studio, unreal_for_everyone):
    client, launcher, model, store = studio.client, studio.launcher, studio.model, studio.store
    game, engine, sandbox = running_unreal(studio, sessions=2)
    blender = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["engine"]
    listing = lambda: {e["id"]: e for e in client.get(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token")).json()["engines"]}
    shown = listing()
    assert "streams" not in shown[blender["id"]], "an engine that streams its desktop alone"
    assert [stream["name"] for stream in shown[engine["id"]]["streams"]] == ["Desktop", "Unreal"]
    desktop, view = (stream["url"] for stream in shown[engine["id"]]["streams"])
    assert desktop.startswith(f"https://{sandbox}.") and view.startswith(f"https://{sandbox}-unreal.")
    listing()
    assert launcher.links == [(sandbox, "Desktop"), (sandbox, "Unreal")] * 2, "minted afresh for each listing"

    link = lambda body=None, token="alice-token": client.post(f"/v1/sessions/{engine['id']}/link", headers=auth(token), json=body)
    assert link().json()["url"].startswith(f"https://{sandbox}.") and link({"stream": "Desktop"}).json()["url"].startswith(f"https://{sandbox}.")
    assert link({"stream": "Unreal"}).json()["url"].startswith(f"https://{sandbox}-unreal.")
    assert link({"stream": "Sequencer"}).status_code == 404
    assert link({"stream": "Unreal"}, "bob-token").status_code == 404, "another user's engine does not exist for Bob"
    unreal_link = client.post(f"/v1/sessions/{blender['id']}/link", headers=auth("alice-token"), json={"stream": "Unreal"})
    assert unreal_link.status_code == 404

    minted = len(launcher.links)
    model.script(reply(use("engine_list"), use("engine_show", engine_id=engine["id"], stream="Unreal")), reply(say("Both run.")))
    message(client, game["id"], "What runs?")
    assert len(launcher.links) == minted, "the agent's listing and its view switch mint nothing"
    kept = json.dumps(store.tables["project_events"]) + json.dumps(store.tables["agent_transcripts"])
    assert "connect_token" not in kept, "no link is written to the log or the conversation"


def test_the_agent_is_told_of_an_unreal_project_until_it_has_looked_at_it(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Hello")
    assert launcher.project_reads == [], "no machine is asked where no Unreal engine runs"

    game, engine, sandbox = running_unreal(studio)
    model.script(reply(say("Nothing cloned yet.")))
    message(client, game["id"], "Hi")
    assert "none yet" in turn_state(model.requests[-1])

    path = f"/home/ubuntu/workspace/projects/{game['id']}/ember-ridge/EmberRidge.uproject"
    launcher.uprojects[sandbox] = [uproject(path)]
    model.script(reply(say("Shall we look?")))
    message(client, game["id"], "I cloned the game")
    state = turn_state(model.requests[-1])
    assert path in state and "not reported yet" in state and "unreal_projects" in state

    looking = use("unreal_projects", engine_id=engine["id"])
    model.script(reply(looking), reply(say("Ember Ridge, Unreal Engine 5.9, C++.")))
    message(client, game["id"], "What did you find?")
    found = json.loads(tool_results(model.requests[-1])[looking["id"]]["content"])
    (project,) = found["projects"]
    assert (project["path"], project["engine_association"], project["version"]) == (path, "5.9", "same")
    assert project["cpp_modules"] == ["EmberRidge"] and project["plugins"] == ["ModelingToolsEditorMode", "RidgeTools", "Wwise", "VoxelPro"]
    assert project["plugins_to_check"] == ["Wwise", "VoxelPro"]
    assert project["lfs"] is True and project["size_bytes"] == 2_400_000_000

    model.script(reply(say("Open it?")))
    message(client, game["id"], "Thanks")
    state = turn_state(model.requests[-1])
    assert path in state and "not reported yet" not in state, "what the agent looked at is not raised again"
    assert launcher.project_reads == [sandbox] * 5, "once at each turn's start where Unreal runs, and once for the call"


def project_file(path: str, app: str = "blender", modified: int = 1_796_000_000, size_bytes: int = 3_145_728) -> dict[str, Any]:
    """A project file as the machine lists it (`addons/modal/project_index.py`)."""
    name = PurePosixPath(path)
    return {"app": app, "path": path, "name": name.stem, "folder": str(name.parent), "modified": modified, "size_bytes": size_bytes}


def test_a_turn_starts_with_the_files_a_running_engine_opens_in_the_project_folder_newest_first(studio, unreal_for_everyone):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    game, unreal_engine, unreal_sandbox = running_unreal(studio, sessions=2)
    engine = start_engine(studio, game["id"], "blender")
    sandbox = store.sessions[engine["id"]]["sandbox_id"]
    model.script(reply(say("Hello.")))
    message(client, game["id"], "Hi")
    state = turn_state(model.requests[-1])
    assert "Files Blender opens" not in state and "project files" not in state, "a machine without the listing says nothing"

    folder = f"/home/ubuntu/workspace/projects/{game['id']}"
    scenes = [project_file(f"{folder}/shots/s{n:02}.blend", modified=1_796_000_000 + 60 * n) for n in range(23)]
    launcher.project_files[sandbox] = [
        *scenes,
        project_file(f"{folder}/comp/Main.nk", app="nuke"),
        project_file("/home/ubuntu/workspace/projects/other/elsewhere.blend", modified=1_797_000_000),
    ]
    path = f"{folder}/ember-ridge/EmberRidge.uproject"
    launcher.uprojects[unreal_sandbox] = [uproject(path)]
    model.script(reply(say("Hello.")))
    message(client, game["id"], "Hi again")
    lines = turn_state(model.requests[-1]).splitlines()
    heading = next(index for index, line in enumerate(lines) if line.startswith("Files Blender opens"))
    assert engine["id"] in lines[heading] and "engine_files" in lines[heading]
    listed = lines[heading + 1 : heading + 22]
    assert listed[0] == "- shots/s22.blend (2026-11-30 01:15 UTC, 3.0 MB)", "newest first, relative to the project folder"
    assert [line.split()[1] for line in listed[:20]] == [f"shots/s{n:02}.blend" for n in range(22, 2, -1)]
    assert listed[20] == "- and 3 more"
    assert not any("elsewhere" in line or "Main.nk" in line for line in lines), "another project's files and another app's are not said"
    assert f"- {path} (EmberRidge), not reported yet" in lines, "Unreal's lines are as they were"
    assert unreal_engine["id"] not in lines[heading]


def test_a_project_file_with_a_time_no_date_holds_is_still_listed_and_the_turn_starts(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film = new_project(client)
    engine = start_engine(studio, film["id"], "blender")
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    scene = project_file(f"{folder}/scene.blend", modified=300_000_000_000)
    launcher.project_files[store.sessions[engine["id"]]["sandbox_id"]] = [scene]
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Hi")
    assert "- scene.blend (an unknown time, 3.0 MB)" in turn_state(model.requests[-1]).splitlines()


def test_unreal_open_opens_the_editor_on_the_agents_branch_for_an_older_project_and_shows_it(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    folder = f"/home/ubuntu/workspace/projects/{game['id']}"
    same, older, newer = (f"{folder}/{name}/{name}.uproject" for name in ("EmberRidge", "OldRidge", "NextRidge"))
    launcher.uprojects[sandbox] = [uproject(same), uproject(older, "5.4"), uproject(newer, "6.0")]
    branch = agent_branch(game["id"])
    launcher.answers.append(("git branch --show-current", (0, f"branch={branch}\n")))
    calls = [use("unreal_open", engine_id=engine["id"], path=path) for path in (same, older, newer, f"{folder}/Missing.uproject")]
    model.script(reply(*calls), reply(say("Opened.")))
    message(client, game["id"], "Open them in Unreal")

    results = [tool_results(model.requests[-1])[call["id"]] for call in calls]
    assert [result.get("is_error", False) for result in results] == [False, False, True, True]
    assert json.loads(results[0]["content"])["branch"] is None, "the engine's version opens as it is"
    assert json.loads(results[1]["content"])["branch"] == branch
    assert "older editor" in results[2]["content"]
    assert all(listed in results[3]["content"] for listed in (same, older, newer)), "a path it lacks is answered with those it has"
    commands = [command for _, command in launcher.commands]
    opened = [command for command in commands if command.startswith("selkies-modal-unreal-open")]
    assert opened == [f"selkies-modal-unreal-open {same}", f"selkies-modal-unreal-open {older}"], "nothing newer is opened"
    switch = next(index for index, command in enumerate(commands) if "git symbolic-ref HEAD" in command)
    assert f"cd {folder}/OldRidge" in commands[switch] and f"git branch {branch}" in commands[switch], (
        "a new branch where the clone stands is named and made current, with no checkout over the Volume")
    assert commands.index(opened[1]) > switch, "the clone is on the agent's branch before the editor saves anything"
    assert not any(word in command for command in commands for word in ("git commit", "git push", "git reset")), (
        "nothing of the team's is written"
    )
    assert screens(client, game["id"]) == [{"engine_id": engine["id"], "stream": "Unreal"}] * 2


def test_unreal_open_takes_a_path_that_names_one_listed_project_and_lists_them_where_none_or_several_match(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    folder = f"/home/ubuntu/workspace/projects/{game['id']}"
    ridge, tools, copy_of = (f"{folder}/{path}" for path in ("ember-ridge/EmberRidge.uproject", "RidgeTools/RidgeTools.uproject",
                                                             "backup/RidgeTools/RidgeTools.uproject"))
    launcher.uprojects[sandbox] = [uproject(ridge), uproject(tools), uproject(copy_of)]
    given = ["./ember-ridge/EmberRidge.uproject", f"projects/{game['id']}/ember-ridge/EmberRidge.uproject",
             f"{folder}/EmberRidge.uproject", "emberridge", "RidgeTools", f"{folder}/Elsewhere.uproject"]
    calls = [use("unreal_open", engine_id=engine["id"], path=path) for path in given]
    model.script(reply(*calls), reply(say("Opened.")))
    message(client, game["id"], "Open the game")

    results = [tool_results(model.requests[-1])[call["id"]] for call in calls]
    assert [json.loads(result["content"])["opened"] for result in results[:4]] == [ridge] * 4, (
        "with ./, from the workspace, without its clone folder, and by its bare name"
    )
    assert all(result.get("is_error") for result in results[4:]), "a name two projects share, and a path none has, open nothing"
    assert all(path in results[-1]["content"] for path in (ridge, tools, copy_of)) and "unreal_projects" not in results[-1]["content"]
    opened = [command for _, command in launcher.commands if command.startswith("selkies-modal-unreal-open")]
    assert opened == [f"selkies-modal-unreal-open {ridge}"] * 4, "the machine is given the path it listed"


def test_unreal_open_says_plainly_where_the_machine_has_no_editor_yet(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio, linked=False)
    path = f"/home/ubuntu/workspace/projects/{game['id']}/EmberRidge/EmberRidge.uproject"
    launcher.uprojects[sandbox] = [uproject(path)]
    launcher.answers.append(("selkies-modal-unreal-open", (3, "The Unreal Editor is not installed in this engine.\n")))

    opening = use("unreal_open", engine_id=engine["id"], path=path)
    model.script(reply(opening), reply(say("No editor on this machine yet.")))
    message(client, game["id"], "Open it in Unreal")
    told = tool_results(model.requests[-1])[opening["id"]]
    assert told["is_error"] and "not installed" in told["content"] and "no Unreal Editor yet" in told["content"]
    assert "Epic" not in told["content"].replace("Epic's Linux download", ""), "nothing about Epic is the person's to do"
    assert screens(client, game["id"]) == [], "the screen stays where it is"
    log = events(client, game["id"])["events"]
    assert [e["data"]["summary"] for e in log if e["kind"] == "tool_end"] == ["The Unreal Editor did not open"]


def editor_report(state: str, **fields: Any) -> str:
    """What an Unreal machine prints for `selkies-modal-unreal-mcp status` (`readiness.state`), as one line of JSON."""
    report = {"ok": True, "editor": state, "project": "EmberRidge", "project_path": None, "phase": "", "mcp": False,
              "remote_control": False, "seconds": None, "ready_in_seconds": None, "detail": "", **fields}
    return json.dumps(report) + "\n"


def test_engine_start_says_what_an_unreal_machine_is_reopening_and_that_its_tools_wait_for_it(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    studio.store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 2
    connect_alice(studio)
    connect_epic(studio)
    game = new_project(client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    launcher.answers.append(("selkies-modal-unreal-mcp status", (0, editor_report(
        "reopening", phase="waiting for the clone", ready_in_seconds=60))))
    starting = [use("engine_start", app="unreal", tier="t4"), use("engine_start", app="cutroom", tier="cpu")]
    model.script(reply(*starting), reply(say("Both run.")))
    message(client, game["id"], "Start Unreal and the Cut Room")
    unreal, cutroom = (json.loads(tool_results(model.requests[-1])[call["id"]]["content"]) for call in starting)
    assert "reopening, as the last session left it, EmberRidge (waiting for the clone)" in unreal["ready"]
    assert "about 60 s" in unreal["ready"] and "never poll" in unreal["ready"], "the agent is told not to write its own wait"
    assert cutroom["ready"] == "Cut Room is up on the project folder; its tools work now."
    asked = [command for _, command in launcher.commands if command.startswith("selkies-modal-unreal-mcp")]
    assert asked == ["selkies-modal-unreal-mcp status"], "the Unreal machine is asked once, without waiting; no other machine is"


def test_an_engine_started_with_no_tier_named_starts_on_the_machine_its_app_starts_on_by_default(
    studio, unreal_for_everyone, monkeypatch
):
    client, model, sessions = studio.client, studio.model, studio.sessions
    monkeypatch.setattr(sessions, "config", replace(sessions.config, tiers=frozenset({"cpu", "builder", "t4"})))
    studio.store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 2
    connect_alice(studio)
    connect_epic(studio)
    game = new_project(client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    studio.launcher.answers.append(("selkies-modal-unreal-mcp status", (0, editor_report("not_open"))))
    starting = [use("engine_start", app="unreal"), use("engine_start", app="cutroom")]
    model.script(reply(*starting), reply(say("Both run.")))
    message(client, game["id"], "Start Unreal and the Cut Room")
    unreal, cutroom = (json.loads(tool_results(model.requests[-1])[call["id"]]["content"]) for call in starting)
    assert (unreal["tier"], cutroom["tier"]) == ("builder", "cpu"), "Unreal on its Builder, never a GPU it was not asked for"


def test_an_overdue_unreal_start_is_told_as_late_with_what_to_tell_the_person_and_never_as_about_to_answer(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    path = f"/home/ubuntu/workspace/projects/{game['id']}/EmberRidge/EmberRidge.uproject"
    launcher.uprojects[sandbox] = [uproject(path)]
    late = "The Unreal Editor is starting on EmberRidge, 584 s so far. That is past the 60 s a start usually takes."
    launcher.answers.append(("selkies-modal-unreal-mcp status --wait", (0, editor_report(
        "opening", phase="starting the editor", seconds=584, overdue=True, detail=late))))
    opening = use("unreal_open", engine_id=engine["id"], path=path)
    model.script(reply(opening), reply(say("It is slow to start.")))
    message(client, game["id"], "Open it")
    told = json.loads(tool_results(model.requests[-1])[opening["id"]]["content"])
    note = next(note for note in told["notes"] if late in note)
    assert "Tell the person now" in note and "never poll" not in note and "usually answers in about" not in note


def test_unreal_open_lists_quickly_and_answers_once_the_editor_answers_or_with_how_far_it_is(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    path = f"/home/ubuntu/workspace/projects/{game['id']}/EmberRidge/EmberRidge.uproject"
    launcher.uprojects[sandbox] = [uproject(path)]
    launcher.answers.append(("selkies-modal-unreal-mcp status --wait", (0, editor_report(
        "open", phase="compiling shaders", mcp=True, remote_control=True, seconds=64))))
    opening = use("unreal_open", engine_id=engine["id"], path=path)
    model.script(reply(opening), reply(say("Open.")))
    message(client, game["id"], "Open it")
    told = json.loads(tool_results(model.requests[-1])[opening["id"]]["content"])
    assert told["ready"] is True and told["editor"]["phase"] == "compiling shaders"
    assert any("answer now" in note and "holds up nothing" in note for note in told["notes"])
    assert launcher.quick_reads[-1] is True, "opening reads the descriptors alone, never every asset on the Volume"
    assert f"selkies-modal-unreal-mcp status --wait {agent_module.UNREAL_OPEN_WAIT_SECONDS}" in [command for _, command in launcher.commands]
    log = events(client, game["id"])["events"]
    assert "EmberRidge is open in Unreal" in [e["data"]["summary"] for e in log if e["kind"] == "tool_end"]

    launcher.answers.insert(0, ("selkies-modal-unreal-mcp status --wait", (0, editor_report(
        "opening", phase="building C++ modules"))))
    again = use("unreal_open", engine_id=engine["id"], path=path)
    model.script(reply(again), reply(say("Still building.")))
    message(client, game["id"], "Open it again")
    later = json.loads(tool_results(model.requests[-1])[again["id"]]["content"])
    assert later["ready"] is False and any("wait for it on their own" in note for note in later["notes"])
    log = events(client, game["id"])["events"]
    assert "EmberRidge is opening in Unreal: building C++ modules" in [e["data"]["summary"] for e in log if e["kind"] == "tool_end"]


def test_an_editor_that_takes_no_call_or_crashed_is_said_in_the_machines_words_with_the_next_step():
    def note(state: str, phase: str, detail: str) -> str:
        return agent_module.editor_note(json.loads(editor_report(state, phase=phase, detail=detail)))

    busy = note("open", "busy", "The Unreal Editor is busy building shaders and takes no call until it finishes.")
    assert "busy building shaders" in busy and "answer now" not in busy and "never wait inside one call" in busy
    silent = note("open", "not answering", "The Unreal Editor does not answer and its log has been still for 180 s.")
    assert "still for 180 s" in silent and "answer now" not in silent and "selkies-modal-job stop unreal-editor" in silent
    assert silent.index("let it finish") < silent.index("selkies-modal-job stop unreal-editor"), (
        "a long call of the agent's own writes nothing to the log either, so it is let finish before a restart"
    )
    crashed = note("ended", "crashed", "The Unreal Editor crashed: Assertion failed: Fur.Num() > 0")
    assert "Assertion failed: Fur.Num() > 0" in crashed and "unreal_open opens EmberRidge again" in crashed


def test_the_listing_at_each_turns_start_is_quick_and_an_editor_call_with_none_open_says_unreal_open_opens_one(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    closed = {"ok": False, "error": "The Unreal Editor's MCP server is not answering (after waiting 150 s).",
              "editor": json.loads(editor_report("not_open", project=None))}
    launcher.answers.append(("selkies-modal-unreal-mcp call", (3, json.dumps(closed) + "\n")))
    calling = use("unreal_mcp", engine_id=engine["id"], action="call", tool="EditorToolset.LevelToolset.GetCurrentLevel")
    model.script(reply(calling), reply(say("Nothing is open.")))
    message(client, game["id"], "Which level is open?")
    assert launcher.quick_reads and all(launcher.quick_reads), "the turn's own listing walks no asset"
    told = tool_results(model.requests[-1])[calling["id"]]
    assert told["is_error"] and "unreal_open opens one" in told["content"]


def test_unreal_mcp_runs_the_editors_own_tools_on_the_machine_with_arguments_never_quoted_for_a_shell(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    listed = {"ok": True, "count": 1, "of": 111, "toolsets": ["SequencerScripting.MovieSceneSectionExtensions: Reads and edits keys"]}
    launcher.answers.append(("selkies-modal-unreal-mcp toolsets", (0, json.dumps(listed) + "\n")))
    launcher.answers.append(("GetPlaybackEnd", (0, json.dumps({"ok": True, "files": [], "structured": {"returnValue": 48}}) + "\n")))
    launcher.answers.append(("SetLabel", (1, json.dumps({"ok": False, "files": [], "text": "No actor named Door"}) + "\n")))
    arguments = {"sequence": {"refPath": "/Game/Shots/SEQ_A.SEQ_A'; touch /tmp/owned; '"}}
    calls = [
        use("unreal_mcp", engine_id=engine["id"], action="toolsets", match="keys  section"),
        use("unreal_mcp", engine_id=engine["id"], action="call", tool="SequencerScripting.MovieSceneSequenceExtensions.GetPlaybackEnd", arguments=arguments),
        use("unreal_mcp", engine_id=engine["id"], action="call", tool="EditorToolset.ActorToolset.SetLabel", arguments={}),
        use("unreal_mcp", engine_id=engine["id"], action="describe"),
    ]
    model.script(reply(*calls), reply(say("The shot is 48 frames.")))
    message(client, game["id"], "How long is the shot?")

    results = [tool_results(model.requests[-1])[call["id"]] for call in calls]
    assert [result.get("is_error", False) for result in results] == [False, False, True, True]
    assert json.loads(results[1]["content"])["structured"] == {"returnValue": 48}
    assert "No actor named Door" in results[2]["content"] and "names" in results[3]["content"]
    # The turn's state asks the editor what it is doing as the turn starts, which is no request of the tool's
    ran = [command for _, command in launcher.commands if command.startswith("selkies-modal-unreal-mcp") and command != "selkies-modal-unreal-mcp status"]
    encoded = base64.b64encode(json.dumps(arguments).encode()).decode()
    assert ran == [
        "selkies-modal-unreal-mcp toolsets --match keys section --wait 30",
        f"selkies-modal-unreal-mcp call SequencerScripting.MovieSceneSequenceExtensions.GetPlaybackEnd --arguments-base64 {encoded} --wait 150",
        f"selkies-modal-unreal-mcp call EditorToolset.ActorToolset.SetLabel --arguments-base64 {base64.b64encode(b'{}').decode()} --wait 150",
    ], "a request missing what its action needs never reaches the machine; an editor still opening is waited for there"
    log = events(client, game["id"])["events"]
    assert "Unreal Editor: GetPlaybackEnd" in [e["data"]["summary"] for e in log if e["kind"] == "tool_end"]


def test_unreal_mcp_reads_the_catalog_while_the_editor_is_not_answering_and_a_call_says_so(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    closed = {"ok": False, "error": "The Unreal Editor's MCP server is not answering: no project is open in the editor yet"}
    launcher.answers += [("selkies-modal-unreal-mcp", (3, json.dumps(closed) + "\n"))] * 2
    asking = use("unreal_mcp", engine_id=engine["id"], action="toolsets", match="actors")
    calling = use("unreal_mcp", engine_id=engine["id"], action="call", tool="EditorToolset.ActorToolset.GetActorTransform")
    model.script(reply(asking), reply(calling), reply(say("The editor is not open yet.")))
    message(client, game["id"], "What can the editor do?")
    listed = tool_results(model.requests[1])[asking["id"]]
    answer = json.loads(listed["content"])
    assert not listed.get("is_error") and answer["source"] == "catalog" and answer["count"] >= 1
    assert "not answering" in answer["editor"], "the answer says it came from the catalog because the editor is not up yet"
    told = tool_results(model.requests[-1])[calling["id"]]
    assert told["is_error"] and "not answering" in told["content"], "a tool runs only in the editor"


def test_a_command_is_said_cut_off_only_where_it_ran_to_its_limit_and_any_other_status_is_given_as_it_is(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [
        ("render-all", (agent_module.CUT_OFF_STATUS, "frame 212\n")),
        ("killed-job", (agent_module.CUT_OFF_STATUS, "frame 9\n")),
        ("wait-job", (124, "still running\n")),
    ]
    launcher.durations["render-all"] = 1.0
    cut = use("workspace", command="render-all", description="Rendering every shot", seconds=1)
    ended, waited = use("engine_exec", engine_id=eid, command="killed-job"), use("engine_exec", engine_id=eid, command="wait-job")
    model.script(reply(cut, ended, waited), reply(say("The render runs past the limit.")))
    message(client, film["id"], "Render it")
    results = tool_results(model.requests[-1])
    told = results[cut["id"]]
    assert told["is_error"] and "cut off" in told["content"].lower() and "1-second limit" in told["content"]
    assert "may still be running" in told["content"] and "selkies-modal-job start" in told["content"] and "frame 212" in told["content"]
    early = results[ended["id"]]
    assert early["is_error"] and "without an exit status" in early["content"] and "before its 5-minute limit" in early["content"]
    assert "cut off" not in early["content"].lower() and "frame 9" in early["content"], "a shell that ended early was not stopped at its limit"
    assert results[waited["id"]]["content"].startswith("exit status 124"), "a status Modal did not give for its limit means what the command says"
    summaries = [summary for _, summary, _ in tools_shown(client, film["id"])]
    assert "Stopped at the 1-second limit" in summaries and "Ended without an exit status" in summaries


def test_a_command_near_the_end_of_the_turns_time_runs_no_further_than_that_end(studio, monkeypatch):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    limits: list[tuple[str, int]] = []
    running = launcher.exec

    def exec(sandbox_id: str, command: str, timeout: int, env: dict[str, str] | None = None, **_: Any) -> tuple[int, str]:
        limits.append((command, timeout))
        return running(sandbox_id, command, timeout, env)

    monkeypatch.setattr(launcher, "exec", exec)
    monkeypatch.setattr(agent_module.Turn, "time_left", lambda turn: 90.5)
    model.script(
        reply(use("engine_exec", engine_id=eid, command="render-long"),
              use("workspace", command="train-long", description="Training", seconds=1800)),
        reply(say("Done.")),
    )
    message(client, film["id"], "Render and train")
    held = [timeout for command, timeout in limits if "render-long" in command or "train-long" in command]
    assert held == [90, 90], "a command is not left to hold the turn past its end, where its worker would cut it off unsaid"


def test_a_step_is_titled_in_the_agents_words_and_derived_where_it_gives_none_and_the_words_never_reach_the_tool(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    calls = [
        use("engine_exec", engine_id=eid, command="ls renders", description="  Listing the capybara's animations "),
        use("engine_exec", engine_id=eid, command="ls renders"),
        use("engine_call", engine_id=eid, method="timeline.place", params={"clip": "a"}, description="Placing the interview on the timeline"),
        use("engine_call", engine_id=eid, method="timeline.place"),
        use("filmcraft", engine_id=eid, method="project.inspect", description="Reading the cut's tracks"),
        use("engine_screenshot", engine_id=eid),
        use("library_upsert", section="Characters", name="Mara", tag="mara", description="A climber in a red coat"),
    ]
    model.script(reply(*calls), reply(say("Done.")))
    message(client, film["id"], "Go")
    shown = tools_shown(client, film["id"])
    assert [title for title, _, _ in shown] == [
        "Listing the capybara's animations", "Running a command", "Placing the interview on the timeline",
        "FilmCraft: timeline.place", "Reading the cut's tracks", "Looking at FilmCraft", "Saving mara to the library",
    ]
    assert all(ok for _, _, ok in shown), "a step's words are its title alone, never an input the tool refuses"
    assert [params for *_, params in launcher.calls] == [{"clip": "a"}, None, None]
    entry = next(row for row in studio.store.tables["assets"].values() if row["tag"] == "@mara")
    assert entry["description"] == "A climber in a red coat", "an entry's description is its own, never a title"
    assert agent_module.TITLED == {"workspace", "engine_exec", "engine_call", "filmcraft", "unreal_mcp"}


def test_a_preview_marked_as_a_step_is_a_look_at_work_in_progress_and_a_version_never_is(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [probe("previews/frame.png", 240_000, PNG)] * 3
    model.script(
        reply(
            use("preview", engine_id=eid, path="previews/frame.png", caption="The grade so far", step=True),
            use("preview", engine_id=eid, path="previews/frame.png", caption="The graded shot"),
            use("preview", engine_id=eid, path="previews/frame.png", caption="The cut", version="v3", step=True),
        ),
        reply(say("Shown.")),
    )
    message(client, film["id"], "Grade it")
    draft, result, version = previews(client, film["id"])
    assert draft["step"] is True, "a look at the work on its way is drawn small"
    assert "step" not in result and "step" not in version and version["version"] == "v3", "a result and a version are cards"


def test_a_preview_is_counted_under_the_lock_that_keeps_the_unseen_work_as_tools_run_on_several_threads(studio):
    film = new_project(studio.client)
    turn = agent_module.Turn(studio.sessions, studio.store.rows("projects", id=f"eq.{film['id']}")[0], "turn-count", 3600)
    shown = agent_module.Shown({"kind": "file", "name": "notes.txt"}, b"the shot list", "text/plain", "notes.txt", {})
    showing = threading.Thread(target=studio.agent.show_preview, args=(turn, "eng-1", "The shot list", [shown], False))
    with turn.unseen_lock:
        showing.start()
        showing.join(0.5)
        assert showing.is_alive() and turn.pictures == 0, "the count waits while another thread holds the unseen work"
    showing.join(5)
    assert not showing.is_alive() and turn.pictures == 1


def editor_view_answers(studio: SimpleNamespace, game: dict[str, Any]) -> bytes:
    """Have the Unreal machine's editor answer its view with a picture; returns the picture's bytes."""
    captured = f"/home/ubuntu/workspace/projects/{game['id']}/renders/mcp/CaptureActiveEditorView-0.png"
    studio.launcher.files[captured] = PNG_START + b" the level from the editor's camera"
    studio.launcher.answers.insert(0, ("CaptureActiveEditorView", (0, json.dumps({"ok": True, "files": [captured]}) + "\n")))
    return studio.launcher.files[captured]


def test_an_unreal_view_is_shown_to_the_person_only_under_the_agents_caption_and_is_always_the_models(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    view = editor_view_answers(studio, game)
    captioned = use("engine_screenshot", engine_id=engine["id"], caption="The capybara in place")
    plain = use("engine_screenshot", engine_id=engine["id"])
    model.script(reply(captioned, plain), reply(say("The capybara stands by the door.")))
    message(client, game["id"], "Show me the capybara")
    asked = [command for _, command in launcher.commands if "selkies-modal-unreal-mcp call" in command]
    assert len(asked) == 2 and agent_module.EDITOR_VIEW_TOOL in asked[0] and "--wait" not in asked[0], (
        "the editor is asked for its view at once, never waited on"
    )
    (shown,) = previews(client, game["id"])
    assert shown["step"] is True and shown["caption"] == "The capybara in place" and shown["items"][0]["name"] == "screen.png"
    assert any(command.startswith("rm -f ") and "CaptureActiveEditorView-0.png" in command for _, command in launcher.commands), (
        "the conversation keeps the picture, not the project's folder"
    )
    results = tool_results(model.requests[-1])
    for call in (captioned, plain):
        picture = results[call["id"]]["content"][0]
        assert picture["source"]["media_type"] == "image/png" and base64.b64decode(picture["source"]["data"]) == view
    assert "nothing was shown to the person" in results[plain["id"]]["content"][1]["text"], "without a caption the look is the agent's"


def test_an_unreal_editor_that_gives_no_view_shows_nothing_and_the_desktop_only_where_no_editor_is_open(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    launcher.answers.insert(0, ("CaptureActiveEditorView", (agent_module.CUT_OFF_STATUS, "")))
    busy = use("engine_screenshot", engine_id=engine["id"], caption="The lobby")
    model.script(reply(busy), reply(say("The editor is building the new level's textures.")))
    message(client, game["id"], "Show me the lobby")
    told = tool_results(model.requests[-1])[busy["id"]]
    assert not told.get("is_error") and isinstance(told["content"], str), "no picture, not even the desktop"
    assert "busy" in told["content"] and "Nothing was shown to the person" in told["content"] and "look again" in told["content"]
    assert f"{agent_module.VIEW_SECONDS} s" in told["content"] and previews(client, game["id"]) == []

    opening = {"ok": False, "error": "The Unreal Editor's MCP server is not answering.", "editor": json.loads(editor_report(
        "opening", phase="building C++ modules"))}
    launcher.answers.insert(0, ("CaptureActiveEditorView", (3, json.dumps(opening) + "\n")))
    again = use("engine_screenshot", engine_id=engine["id"], caption="The lobby")
    model.script(reply(again), reply(say("Still opening.")))
    message(client, game["id"], "And now?")
    told = tool_results(model.requests[-1])[again["id"]]
    assert isinstance(told["content"], str) and "building C++ modules" in told["content"], "what the machine said of its editor"

    closed = {**opening, "editor": json.loads(editor_report("not_open", project=None))}
    launcher.answers.insert(0, ("CaptureActiveEditorView", (3, json.dumps(closed) + "\n")))
    desktop = use("engine_screenshot", engine_id=engine["id"], caption="The lobby")
    model.script(reply(desktop), reply(say("No project is open.")))
    message(client, game["id"], "And now?")
    told = tool_results(model.requests[-1])[desktop["id"]]["content"]
    assert base64.b64decode(told[0]["source"]["data"]) == launcher.screenshot(sandbox), "with no editor open, the desktop"
    assert "nothing was shown to the person" in told[1]["text"] and previews(client, game["id"]) == [], "and only to the model"

    crashed = {**opening, "editor": json.loads(editor_report(
        "ended", phase="crashed", detail="The Unreal Editor crashed: Assertion failed: Fur.Num() > 0"))}
    launcher.answers.insert(0, ("CaptureActiveEditorView", (3, json.dumps(crashed) + "\n")))
    after = use("engine_screenshot", engine_id=engine["id"], caption="The lobby")
    model.script(reply(after), reply(say("The editor crashed.")))
    message(client, game["id"], "And now?")
    told = tool_results(model.requests[-1])[after["id"]]["content"]
    assert base64.b64decode(told[0]["source"]["data"]) == launcher.screenshot(sandbox), "a crashed editor's desktop, to the model"
    assert "Assertion failed: Fur.Num() > 0" in told[1]["text"] and "nothing was shown to the person" in told[1]["text"], (
        "with the crash in the machine's words"
    )


def test_an_unreal_capture_that_failed_in_an_answering_editor_says_the_editors_error_not_that_it_is_busy(studio, unreal_for_everyone):
    client, model, launcher = studio.client, studio.model, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    failed = {"ok": False, "error": "No active level viewport: the editor is playing the game."}
    launcher.answers.insert(0, ("CaptureActiveEditorView", (1, json.dumps(failed) + "\n")))
    look = use("engine_screenshot", engine_id=engine["id"], caption="The lobby")
    model.script(reply(look), reply(say("The editor is playing the game.")))
    message(client, game["id"], "Show me the lobby")
    told = tool_results(model.requests[-1])[look["id"]]
    assert isinstance(told["content"], str) and "No active level viewport: the editor is playing the game." in told["content"]
    assert "busy" not in told["content"] and "Nothing was shown to the person" in told["content"] and previews(client, game["id"]) == []


def test_the_unreal_tools_say_how_to_start_unreal_where_none_runs(studio):
    client, model = studio.client, studio.model
    studio.store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 2
    game = new_project(client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    blender = client.post(f"/v1/projects/{game['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"}).json()["engine"]
    calls = [
        use("unreal_open", engine_id=blender["id"], path="/home/ubuntu/workspace/Game.uproject"),
        use("unreal_projects", engine_id=str(uuid.uuid4())),
        use("engine_show", engine_id=blender["id"], stream="Unreal"),
    ]
    model.script(reply(*calls), reply(say("Start Unreal first.")))
    message(client, game["id"], "Open my game")
    results = [tool_results(model.requests[-1])[call["id"]] for call in calls]
    assert all(result["is_error"] for result in results)
    assert "is not Unreal Engine" in results[0]["content"] and "No such engine" in results[1]["content"]
    assert all("Start Unreal Engine first (on t4)" in result["content"] for result in results[:2]), (
        "the tiers Unreal starts on here, the one it starts on first"
    )
    assert "desktop only" in results[2]["content"] and screens(client, game["id"]) == []


def test_the_studio_reads_the_unreal_projects_of_a_running_unreal_engine(studio, unreal_for_everyone):
    client, launcher = studio.client, studio.launcher
    game, engine, sandbox = running_unreal(studio)
    path = f"/home/ubuntu/workspace/projects/{game['id']}/OldRidge/OldRidge.uproject"
    newer = uproject(f"/home/ubuntu/workspace/projects/{game['id']}/Next/Next.uproject", "6.0", not_fetched=9)
    launcher.uprojects[sandbox] = [uproject(path, "5.4"), newer, "not a project"]
    route = f"/v1/projects/{game['id']}/engines/{engine['id']}/unreal-projects"
    project, later = client.get(route, headers=auth("alice-token")).json()["projects"]
    assert project["version"] == "older" and "agent's branch" in project["opens"]
    assert project["cpp_modules"] == ["EmberRidge"] and project["size_bytes"] == 2_400_000_000
    assert project["plugins"] == ["ModelingToolsEditorMode", "RidgeTools", "Wwise", "VoxelPro"]
    assert project["plugins_to_check"] == ["Wwise", "VoxelPro"], "binaries only, and a marketplace plugin the repository lacks"
    assert project["lfs"] is True
    assert (later["name"], later["version"]) == ("Next", "newer")
    assert later["lfs"] == "used, but 9 of its 109 files are not fetched yet", "pointers the editor cannot open"
    assert client.get(route, headers=auth("bob-token")).status_code == 404
    client.delete(f"/v1/sessions/{engine['id']}", headers=auth("alice-token"))
    assert client.get(route, headers=auth("alice-token")).status_code == 409, "a stopped engine has no workspace to read"


def test_a_project_opens_as_the_version_it_was_saved_with_says():
    verdicts = {saved: unreal.version_verdict(saved, "5.8")[0] for saved in ("5.8", "5.4", "4.27", "5.9", "6.0", "{0A1B2C3D}", "")}
    assert verdicts == {
        "5.8": "same", "5.4": "older", "4.27": "older", "5.9": "newer", "6.0": "newer", "{0A1B2C3D}": "source", "": "unknown",
    }
    preview = {saved: unreal.version_verdict(saved, "5.9 Preview")[0] for saved in ("5.9", "5.8", "5.10", "6.0")}
    assert preview == {"5.9": "same", "5.8": "older", "5.10": "newer", "6.0": "newer"}, "a preview is its release, by number"


def test_a_sealed_token_opens_only_under_its_secret():
    sealed = seal(SECRET, "gho_token")
    assert unseal(SECRET, sealed) == "gho_token" and unseal("another", sealed) is None


# The person's own Anthropic key: made of what a key is made of, and found nowhere in what a test reads unless asked for
OWN = "sk-ant-own-key-for-tests-wxyz"


def bring_key(studio: SimpleNamespace, key: str = OWN, accepted: tuple[str, ...] = (OWN,)) -> tuple[Any, ScriptedKeys]:
    """Send a key to `PUT /v1/me/anthropic-key` as Alice, with Anthropic's check scripted to accept `accepted`."""
    keys = ScriptedKeys(*accepted)
    studio.sessions.key_check = keys.check
    return studio.client.put("/v1/me/anthropic-key", headers=auth("alice-token"), json={"key": key}), keys


def test_a_key_anthropic_accepts_is_kept_sealed_and_me_shows_only_its_last_four(studio):
    client, store = studio.client, studio.store
    assert client.get("/v1/me", headers=auth("alice-token")).json()["own_key"] is None
    response, keys = bring_key(studio, f"  {OWN}\n")
    assert response.status_code == 200 and response.json() == {"own_key": {"hint": "wxyz"}}
    checked, = keys.requests
    assert (checked.method, checked.url.host, checked.url.path) == ("GET", "api.anthropic.com", "/v1/models")
    assert ScriptedKeys.key_of(checked) == OWN and checked.headers["anthropic-version"], "the key itself is what was checked"

    row = store.tables["profiles"][ALICE.id]
    assert row["anthropic_key_hint"] == "wxyz" and OWN not in row["anthropic_key_encrypted"]
    assert unseal(SECRET, row["anthropic_key_encrypted"], OWN_KEY) == OWN
    assert unseal(SECRET, row["anthropic_key_encrypted"]) is None, "sealed for its own purpose, it opens as no GitHub token"
    me = client.get("/v1/me", headers=auth("alice-token"))
    assert me.json()["own_key"] == {"hint": "wxyz"} and OWN not in me.text and OWN not in response.text
    assert studio.sessions.own_key(ALICE.id) == OWN and studio.sessions.own_key(BOB.id) is None


def test_a_key_anthropic_refuses_is_not_kept_and_a_kept_one_stays_in_its_place(studio):
    client, store = studio.client, studio.store
    response, _ = bring_key(studio, "sk-ant-refused-key-abcd")
    assert response.status_code == 400 and response.json()["detail"] == "Anthropic did not accept that key."
    assert "sk-ant-refused-key-abcd" not in response.text and not store.tables["profiles"].get(ALICE.id, {}).get("anthropic_key_encrypted")

    assert bring_key(studio)[0].status_code == 200
    refused, _ = bring_key(studio, "sk-ant-refused-key-abcd")
    assert refused.status_code == 400 and studio.sessions.own_key(ALICE.id) == OWN, "a refused key replaces nothing"

    unreachable = ScriptedKeys(OWN)
    unreachable.reachable = False
    studio.sessions.key_check = unreachable.check
    answer = client.put("/v1/me/anthropic-key", headers=auth("alice-token"), json={"key": "sk-ant-another-key-efgh"})
    assert answer.status_code == 502 and "could not be reached" in answer.json()["detail"]
    assert studio.sessions.own_key(ALICE.id) == OWN

    for text in ("not a key at all", "", None, 42):
        malformed, keys = bring_key(studio, text)
        assert malformed.status_code == 400 and keys.requests == [], "what is no key is not sent to Anthropic"

    with_config(studio, secret_key="")
    assert bring_key(studio)[0].status_code == 503, "a key is kept only where it can be sealed"


def test_a_key_without_anthropics_prefix_is_refused_before_anthropic_is_asked(studio):
    for text in ("sk-proj-not-anthropics-key", "abcdefghijklmnop", "sk-ant-"):
        refused, keys = bring_key(studio, text)
        assert refused.status_code == 400 and keys.requests == [], text


def test_an_account_may_try_ten_keys_an_hour_accepted_or_not(studio):
    for attempt in range(10):
        key = OWN if attempt % 2 else f"sk-ant-refused-key-{attempt:04d}"
        assert bring_key(studio, key)[0].status_code in (200, 400)
    over, keys = bring_key(studio)
    assert over.status_code == 429 and over.json()["detail"] == "Too many tries. Try again in an hour."
    assert keys.requests == [], "a try past the bound reaches no Anthropic"
    answer = studio.client.put("/v1/me/anthropic-key", headers=auth("bob-token"), json={"key": OWN})
    assert answer.status_code == 200, "each account counts its own"
    later = time.monotonic() + 3601
    studio.sessions.key_tries.clock = lambda: later
    assert bring_key(studio)[0].status_code == 200


def test_removing_the_key_returns_the_account_to_moodys_key(studio):
    client = studio.client
    bring_key(studio)
    response = client.delete("/v1/me/anthropic-key", headers=auth("alice-token"))
    assert response.status_code == 204 and response.content == b""
    assert client.get("/v1/me", headers=auth("alice-token")).json()["own_key"] is None
    assert studio.sessions.own_key(ALICE.id) is None and not studio.store.tables["profiles"][ALICE.id]["anthropic_key_hint"]
    assert client.delete("/v1/me/anthropic-key", headers=auth("alice-token")).status_code == 204, "removing none is no error"


def test_a_key_sealed_under_a_secret_the_deployment_no_longer_has_is_treated_as_none(studio):
    bring_key(studio)
    with_config(studio, secret_key="a-secret-rotated-since")
    assert studio.client.get("/v1/me", headers=auth("alice-token")).json()["own_key"] is None
    assert studio.sessions.own_key(ALICE.id) is None


# The person's own ChatGPT plan: OpenAI's side stood in for by `FakeChatGPT`, Alice on the team, Bob neither on it nor
# marked until a test marks him
PLAN_MODEL = "chatgpt:gpt-5.5"


@pytest.fixture
def plan(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio with Alice's address on the team and OpenAI's side of the plan stood in for."""
    with_config(studio, team_emails=frozenset({ALICE.email}))
    studio.chatgpt = studio.sessions.chatgpt = FakeChatGPT()
    return studio


def sign_in(studio: SimpleNamespace, token: str = "alice-token") -> Any:
    """Begin a sign-in with ChatGPT through the route the page calls."""
    return studio.client.post("/v1/me/chatgpt/sign-in", headers=auth(token))


def connect_plan(studio: SimpleNamespace, token: str = "alice-token", account: str = "alice", allowed: bool = True) -> Any:
    """Sign in with ChatGPT as a ChatGPT account and paste the address OpenAI sent the browser to; the finish's answer."""
    began = sign_in(studio, token)
    assert began.status_code == 200, began.text
    pasted = studio.chatgpt.browse(began.json()["url"], account, allowed)
    return studio.client.post("/v1/me/chatgpt/callback", headers=auth(token), json={"url": pasted})


def plan_row(studio: SimpleNamespace, user: User = ALICE) -> dict[str, Any]:
    return studio.store.tables["chatgpt_connections"][user.id]


def plan_tokens(studio: SimpleNamespace, user: User = ALICE) -> dict[str, str] | None:
    """The tokens a connection keeps, unsealed under their own purpose, or none."""
    sealed = plan_row(studio, user)["credentials_encrypted"]
    return json.loads(unseal(SECRET, sealed, service_module.CHATGPT_TOKENS)) if sealed else None


def plan_status(studio: SimpleNamespace, token: str = "alice-token") -> dict[str, Any]:
    return studio.client.get("/v1/me", headers=auth(token)).json()["chatgpt"]


def mark_bob(studio: SimpleNamespace, marked: bool = True) -> None:
    """Have an operator mark Bob's account, or take the mark off, as the migration's one statement does."""
    studio.client.get("/v1/me", headers=auth("bob-token"))
    studio.store.tables["profiles"][BOB.id]["chatgpt_plan"] = marked


def expiring(studio: SimpleNamespace, seconds: float = 60) -> None:
    """Move the plan's clock to `seconds` before Alice's access token expires."""
    expires = datetime.fromisoformat(plan_row(studio)["access_expires_at"]).timestamp()
    studio.sessions.chatgpt_clock = lambda: expires - seconds


def choose(studio: SimpleNamespace, model_id: str, token: str = "alice-token") -> Any:
    return studio.client.patch("/v1/me", headers=auth(token), json={"settings": {"agent_loop": MOODY, "agent_model": model_id}})


def test_only_an_account_the_operator_names_is_offered_its_own_chatgpt_plan(plan):
    client = plan.client
    assert plan_status(plan, "bob-token") == {"offered": False, "connected": False, "email": None}
    assert sign_in(plan, "bob-token").status_code == 404
    assert client.post("/v1/me/chatgpt/callback", headers=auth("bob-token"), json={"url": "http://x"}).status_code == 404
    assert not plan.store.tables["chatgpt_connections"], "an account not offered the plan gets no row"
    assert plan_status(plan) == {"offered": True, "connected": False, "email": None}, "a team address is offered"

    mark_bob(plan)
    assert plan_status(plan, "bob-token")["offered"] and sign_in(plan, "bob-token").status_code == 200, "a marked account is"
    assert "chatgpt_plan" not in client.get("/v1/me", headers=auth("bob-token")).text, "the mark is the operator's, not the page's"

    with_config(plan, secret_key="")
    assert not plan_status(plan)["offered"] and sign_in(plan).status_code == 404, "nothing can be sealed without the secret"


def test_a_first_sign_in_registers_a_client_and_a_later_one_returns_as_it_with_its_hints(plan):
    first = parse_qs(urlsplit(sign_in(plan).json()["url"]).query)
    assert first["client_id"] == [chatgpt_plan.REGISTRATION_CLIENT] and first["agent_name_hint"] == [CATALOG.data["brand"]]
    host = first["ext_agent_host_id"][0]
    assert host.startswith("urn:uuid:") and plan_row(plan)["host_id"] == host and "prompt" not in first

    assert connect_plan(plan).status_code == 200
    issued = plan_row(plan)["client_id"]
    again = parse_qs(urlsplit(sign_in(plan).json()["url"]).query)
    assert again["client_id"] == [issued] and "agent_name_hint" not in again and again["ext_agent_host_id"] == [host]
    assert again["id_token_hint"] == [plan_tokens(plan)["id"]] and again["login_hint"] == ["alice@chatgpt.example.test"]
    assert "prompt" not in again, "a returning sign-in asks for no consent it was given"


def test_an_account_may_begin_ten_sign_ins_an_hour(plan):
    for _ in range(10):
        assert sign_in(plan).status_code == 200
    assert sign_in(plan).status_code == 429 and sign_in(plan, "bob-token").status_code == 404


def test_finishing_keeps_the_tokens_sealed_with_the_plans_models_and_answers_no_token(plan):
    response = connect_plan(plan)
    assert response.status_code == 200
    assert response.json() == {"chatgpt": {"offered": True, "connected": True, "email": "alice@chatgpt.example.test"}}
    row, tokens = plan_row(plan), plan_tokens(plan)
    assert tokens is not None and set(tokens) == {"access", "refresh", "id"}
    assert all(secret not in row["credentials_encrypted"] for secret in tokens.values())
    assert unseal(SECRET, row["credentials_encrypted"]) is None, "sealed for its own purpose, it opens as no GitHub token"
    assert (row["version"], row["attempt_encrypted"], row["refreshing_until"]) == (1, None, None)
    assert (row["subject"], row["email"]) == ("chatgpt-user-alice", "alice@chatgpt.example.test")
    assert [model["slug"] for model in row["models"]] == ["gpt-5.5", "gpt-5.5-mini"] and row["models_at"]
    me = plan.client.get("/v1/me", headers=auth("alice-token"))
    listing = plan.client.get("/v1/agent/models", headers=auth("alice-token"))
    for text in (response.text, me.text, listing.text):
        assert all(secret not in text for secret in tokens.values())


def test_a_list_of_models_that_cannot_be_read_leaves_the_plan_connected_with_none_until_the_next_listing(plan):
    listing = plan.chatgpt.models

    def unreachable(token: str) -> list[chatgpt_plan.Listed]:
        raise chatgpt_plan.Unreachable("OpenAI could not be reached. Try again in a moment.")

    plan.chatgpt.models = unreachable
    assert connect_plan(plan).json()["chatgpt"]["connected"]
    assert plan_row(plan)["models"] == [] and plan.sessions.plan_models(ALICE.id) == {}
    plan.chatgpt.models = listing
    offered = [model["id"] for model in plan.client.get("/v1/agent/models", headers=auth("alice-token")).json()["models"]]
    assert PLAN_MODEL in offered, "the next listing reads them"


def test_each_refused_finish_stores_no_credentials(plan):
    client = plan.client

    def finish(url: str) -> Any:
        return client.post("/v1/me/chatgpt/callback", headers=auth("alice-token"), json={"url": url})

    assert finish("http://127.0.0.1:1455/auth/callback?code=c&state=s").status_code == 400, "no sign-in under way"
    pasted = plan.chatgpt.browse(sign_in(plan).json()["url"])
    assert finish(pasted.replace("state=", "state=x")).status_code == 400, "another sign-in's address"
    started = plan.sessions.chatgpt_clock()
    plan.sessions.chatgpt_clock = lambda: started + chatgpt_plan.SIGN_IN_SECONDS + 5
    late = finish(pasted)
    assert late.status_code == 400 and late.json()["detail"] == service_module.CHATGPT_START_AGAIN
    plan.sessions.chatgpt_clock = time.time
    plan.chatgpt.reachable = False
    assert finish(plan.chatgpt.browse(sign_in(plan).json()["url"])).status_code == 502
    plan.chatgpt.reachable = True
    assert finish("x" * 5000).status_code == 422, "the pasted address is bounded"
    assert plan_row(plan)["credentials_encrypted"] is None and plan_row(plan)["client_id"] is None

    declined = connect_plan(plan, allowed=False)
    assert declined.status_code == 409 and "did not allow its plan" in declined.json()["detail"]
    row = plan_row(plan)
    assert row["credentials_encrypted"] is None and row["client_id"] and not chatgpt_plan.granted(row["scope"])
    assert len(plan.chatgpt.revoked) == 1, "the grant it will not keep is revoked"

    assert connect_plan(plan).status_code == 200
    kept = plan_tokens(plan)
    other = connect_plan(plan, account="mallory")
    assert other.status_code == 409 and "different ChatGPT account" in other.json()["detail"]
    assert plan_tokens(plan) == kept and plan_row(plan)["subject"] == "chatgpt-user-alice", "a live connection never changes hands"


def test_a_returning_sign_in_whose_last_grant_lacked_the_plan_asks_openai_for_consent_again(plan):
    assert connect_plan(plan, allowed=False).status_code == 409
    issued = plan_row(plan)["client_id"]
    again = parse_qs(urlsplit(sign_in(plan).json()["url"]).query)
    assert again["client_id"] == [issued] and again["prompt"] == ["consent"]
    pasted = plan.chatgpt.browse(sign_in(plan).json()["url"])
    finished = plan.client.post("/v1/me/chatgpt/callback", headers=auth("alice-token"), json={"url": pasted})
    assert finished.status_code == 200 and plan_row(plan)["client_id"] == issued
    assert "prompt" not in parse_qs(urlsplit(sign_in(plan).json()["url"]).query), "consent given is not asked again"


def test_a_cleared_connection_takes_whichever_chatgpt_account_signs_in(plan):
    connect_plan(plan)
    plan.chatgpt.live.clear()
    expiring(plan)
    with pytest.raises(chatgpt_plan.Unusable):
        plan.sessions.chatgpt_token(ALICE.id)
    plan.sessions.chatgpt_clock = time.time
    assert connect_plan(plan, account="mallory").status_code == 200
    assert (plan_row(plan)["subject"], plan_row(plan)["email"]) == ("chatgpt-user-mallory", "m@example.test")


def test_disconnecting_revokes_the_grant_then_forgets_it_and_keeps_it_where_openai_cannot_be_reached(plan):
    client = plan.client
    connect_plan(plan)
    refresh = plan_tokens(plan)["refresh"]
    plan.chatgpt.reachable = False
    kept = client.delete("/v1/me/chatgpt", headers=auth("alice-token"))
    assert kept.status_code == 502 and plan_status(plan)["connected"] and refresh in plan.chatgpt.live
    plan.chatgpt.reachable = True
    gone = client.delete("/v1/me/chatgpt", headers=auth("alice-token"))
    assert gone.status_code == 204 and plan.chatgpt.revoked == [refresh] and refresh not in plan.chatgpt.live
    assert ALICE.id not in plan.store.tables["chatgpt_connections"] and not plan_status(plan)["connected"]

    sign_in(plan)
    plan.chatgpt.reachable = False
    assert client.delete("/v1/me/chatgpt", headers=auth("alice-token")).status_code == 204, "a sign-in begun is simply forgotten"
    assert ALICE.id not in plan.store.tables["chatgpt_connections"]


def test_a_fresh_plan_token_is_answered_as_it_is_and_one_near_expiry_is_refreshed_once_at_the_next_version(plan):
    connect_plan(plan)
    sessions, first = plan.sessions, plan_tokens(plan)
    assert sessions.chatgpt_token(ALICE.id) == first["access"] and plan.chatgpt.refreshes == []
    expiring(plan)
    renewed = sessions.chatgpt_token(ALICE.id)
    stored = plan_tokens(plan)
    assert plan.chatgpt.refreshes == [first["refresh"]] and first["refresh"] not in plan.chatgpt.live
    assert renewed == stored["access"] != first["access"] and stored["refresh"] != first["refresh"]
    assert stored["id"] == first["id"], "a refresh that sends no ID token keeps the one stored"
    assert (plan_row(plan)["version"], plan_row(plan)["refreshing_until"]) == (2, None)
    sessions.chatgpt_clock = time.time
    assert sessions.chatgpt_token(ALICE.id) == renewed and len(plan.chatgpt.refreshes) == 1


def test_a_refresh_that_answers_only_an_access_token_keeps_the_rest_and_raises_the_version(plan):
    connect_plan(plan)
    before, scope = plan_tokens(plan), plan_row(plan)["scope"]
    plan.chatgpt.partial = True
    expiring(plan)
    renewed = plan.sessions.chatgpt_token(ALICE.id)
    assert plan_tokens(plan) == {**before, "access": renewed} and renewed != before["access"]
    assert plan_row(plan)["scope"] == scope and plan_row(plan)["version"] == 2


def test_two_callers_racing_on_a_token_near_expiry_make_one_refresh_and_both_get_the_new_token(plan):
    connect_plan(plan)
    expiring(plan)
    waiting = threading.Event()
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        waiting.set()
        time.sleep(0.01)

    plan.sessions.chatgpt_sleep = sleep
    # The refresh holds until the other caller has found the lease taken and waits
    plan.chatgpt.racer = lambda: waiting.wait(10)
    got: list[str] = []
    callers = [threading.Thread(target=lambda: got.append(plan.sessions.chatgpt_token(ALICE.id))) for _ in range(2)]
    for caller in callers:
        caller.start()
    for caller in callers:
        caller.join(20)
    assert len(plan.chatgpt.refreshes) == 1 and sleeps, "one refreshed while the other waited on it"
    assert len(got) == 2 and got[0] == got[1] == plan_tokens(plan)["access"] and plan_row(plan)["version"] == 2


def test_a_dead_grant_clears_the_credentials_but_keeps_the_client_so_the_next_sign_in_returns(plan):
    connect_plan(plan)
    client_id = plan_row(plan)["client_id"]
    plan.chatgpt.live.clear()
    expiring(plan)
    with pytest.raises(chatgpt_plan.Unusable):
        plan.sessions.chatgpt_token(ALICE.id)
    row = plan_row(plan)
    assert row["credentials_encrypted"] is None and row["client_id"] == client_id and row["refreshing_until"] is None
    assert not plan_status(plan)["connected"]
    assert parse_qs(urlsplit(sign_in(plan).json()["url"]).query)["client_id"] == [client_id]


def test_a_client_openai_no_longer_knows_is_forgotten_so_the_next_sign_in_registers_anew_on_the_same_host(plan):
    connect_plan(plan)
    host = plan_row(plan)["host_id"]
    plan.chatgpt.client_gone = True
    expiring(plan)
    with pytest.raises(chatgpt_plan.Unusable):
        plan.sessions.chatgpt_token(ALICE.id)
    row = plan_row(plan)
    assert row["credentials_encrypted"] is None and row["client_id"] is None and row["host_id"] == host
    again = parse_qs(urlsplit(sign_in(plan).json()["url"]).query)
    assert again["client_id"] == [chatgpt_plan.REGISTRATION_CLIENT] and again["ext_agent_host_id"] == [host]


def test_a_refresh_lost_to_another_callers_is_not_taken_for_a_dead_grant(plan):
    connect_plan(plan)
    expiring(plan)
    others: list[str] = []

    def another_wins() -> None:
        # Another caller, whose claim came after this one's lease ran out, refreshes first and rotates the token
        plan_row(plan)["refreshing_until"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        others.append(plan.sessions.chatgpt_token(ALICE.id))

    plan.chatgpt.racer = another_wins
    mine = plan.sessions.chatgpt_token(ALICE.id)
    assert mine == others[0] == plan_tokens(plan)["access"] and plan_row(plan)["version"] == 2


def test_an_openai_that_cannot_be_reached_releases_the_lease_and_a_caller_waits_on_another_only_so_long(plan):
    connect_plan(plan)
    expiring(plan)
    kept = plan_tokens(plan)
    plan.chatgpt.reachable = False
    with pytest.raises(chatgpt_plan.Unreachable):
        plan.sessions.chatgpt_token(ALICE.id)
    assert plan_row(plan)["refreshing_until"] is None and plan_tokens(plan) == kept and plan_row(plan)["version"] == 1

    plan_row(plan)["refreshing_until"] = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    now = [plan.sessions.chatgpt_clock()]
    plan.sessions.chatgpt_clock = lambda: now[0]
    plan.sessions.chatgpt_sleep = lambda seconds: now.__setitem__(0, now[0] + seconds)
    with pytest.raises(chatgpt_plan.Unreachable):
        plan.sessions.chatgpt_token(ALICE.id)
    assert len(plan.chatgpt.refreshes) == 1, "a lease another holds is waited on, never refreshed beside"


def test_a_plans_models_are_listed_choosable_and_run_only_for_their_own_account_at_no_price(plan):
    client = plan.client
    connect_plan(plan)
    listed = {model["id"]: model for model in client.get("/v1/agent/models", headers=auth("alice-token")).json()["models"]}
    model = listed[PLAN_MODEL]
    assert model["provider"] == "chatgpt" and model["price"] == {"input": 0, "output": 0} and model["loops"] == [MOODY]
    assert "images" in model["can"] and "images" not in listed["chatgpt:gpt-5.5-mini"]["can"]
    assert list(listed)[-2:] == [PLAN_MODEL, "chatgpt:gpt-5.5-mini"], "after the deployment's"
    assert PLAN_MODEL not in [one["id"] for one in client.get("/v1/agent/models", headers=auth("bob-token")).json()["models"]]

    assert choose(plan, PLAN_MODEL, "bob-token").status_code == 400, "another account's plan is none of Bob's"
    me = choose(plan, PLAN_MODEL)
    assert me.status_code == 200 and me.json()["settings"]["agent_model"] == PLAN_MODEL
    profile = plan.store.tables["profiles"][ALICE.id]
    assert plan.sessions.agent_choice(plan.sessions.settings(profile), ALICE.id)[1].id == PLAN_MODEL
    assert plan.sessions.agent_choice({"agent_loop": MOODY, "agent_model": PLAN_MODEL}, BOB.id)[1].id != PLAN_MODEL
    assert plan.sessions.agent_choice({"agent_loop": MOODY, "agent_model": PLAN_MODEL})[1].id != PLAN_MODEL, "nor anyone unnamed"


def test_an_account_that_leaves_the_team_or_disconnects_is_back_on_the_default_without_its_row_rewritten(plan):
    client = plan.client
    connect_plan(plan)
    choose(plan, PLAN_MODEL)
    with_config(plan, team_emails=frozenset())
    plan.sessions.chatgpt = plan.chatgpt
    assert client.get("/v1/me", headers=auth("alice-token")).json()["settings"]["agent_model"] == ""
    with pytest.raises(chatgpt_plan.Unusable):
        plan.sessions.chatgpt_token(ALICE.id)
    assert plan.store.tables["profiles"][ALICE.id]["settings"]["agent_model"] == PLAN_MODEL, "the choice is kept"

    with_config(plan, team_emails=frozenset({ALICE.email}))
    assert client.get("/v1/me", headers=auth("alice-token")).json()["settings"]["agent_model"] == PLAN_MODEL, "and comes back"
    client.delete("/v1/me/chatgpt", headers=auth("alice-token"))
    assert client.get("/v1/me", headers=auth("alice-token")).json()["settings"]["agent_model"] == ""


def test_a_marked_account_uses_its_own_plan_until_the_mark_is_taken_off(plan):
    connect_plan(plan)
    mark_bob(plan)
    assert connect_plan(plan, "bob-token", account="mallory").status_code == 200
    assert plan.sessions.chatgpt_token(BOB.id) == plan_tokens(plan, BOB)["access"] != plan_tokens(plan)["access"]
    assert plan.sessions.plan_models(BOB.id), "Bob's own plan, not Alice's"
    mark_bob(plan, False)
    with pytest.raises(chatgpt_plan.Unusable):
        plan.sessions.chatgpt_token(BOB.id)
    assert plan.sessions.plan_models(BOB.id) == {} and not plan_status(plan, "bob-token")["offered"]
    assert plan.sessions.chatgpt_token(ALICE.id) == plan_tokens(plan)["access"], "Alice's stays hers"


def test_a_message_is_taken_at_a_balance_of_nothing_where_the_persons_model_is_their_plans(plan):
    client = plan.client
    connect_plan(plan)
    film = new_project(client)
    plan.store.tables["profiles"][ALICE.id]["credits"] = 0
    refused = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Hello"})
    assert refused.status_code == 402, "on the deployment's model the balance is what pays"
    choose(plan, PLAN_MODEL)
    assert plan.sessions.runs_on_own_key(plan.store.tables["profiles"][ALICE.id])
    assert plan.sessions.turn_cap(15.0, 0.0, True) == (15.0, False)


def test_the_guide_planner_is_given_its_model_only_on_the_asking_accounts_own_plan(plan):
    astra = guide_openai.MODEL_ID
    resolve = agent_module.guide_source(plan.sessions)

    async def opened(user_id: str, model_id: str) -> tuple[str, str, str, str] | None:
        found = await resolve(user_id, model_id)
        if found is None:
            return None
        model, provider = found
        try:
            return model.id, model.provider, provider.name, await anyio.to_thread.run_sync(provider.token)
        finally:
            await provider.aclose()

    def ask(user_id: str, model_id: str = astra) -> tuple[str, str, str, str] | None:
        return anyio.run(opened, user_id, model_id)

    assert ask(ALICE.id) is None and not resolve.ready(ALICE.id), "no plan is connected"
    connect_plan(plan)
    assert resolve.ready(ALICE.id) and not resolve.ready(BOB.id), "a connected plan is known without asking OpenAI"
    assert ask(ALICE.id) is None, "the plan's list has no such model"
    plan.chatgpt.listing.append(chatgpt_plan.Listed("gpt-6.3-astra", "GPT-6.3 Astra", 256_000, True, ("high", "medium", "low")))
    assert ask(ALICE.id) is None, "the list is read again only once its copy is an hour old"
    plan_row(plan)["models_at"] = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    name = guide_openai.PROVIDER_NAME
    assert ask(ALICE.id) == (astra, name, name, plan_tokens(plan)["access"]), "the model, asked on Alice's own grant"
    assert ask(BOB.id) is None and ask("") is None, "Alice's plan is no other account's, and nobody's unnamed"
    assert ask(ALICE.id, "claude-opus-5-5") is None, "a model that is no plan's is none of this source's"
    mark_bob(plan)
    assert connect_plan(plan, "bob-token", account="mallory").status_code == 200
    assert ask(BOB.id) == (astra, name, name, plan_tokens(plan, BOB)["access"]), "Bob's own plan answers Bob"
    with_config(plan, team_emails=frozenset())
    plan.sessions.chatgpt = plan.chatgpt
    assert ask(ALICE.id) is None, "an account that may no longer use a plan is given nothing"


def test_the_deployed_agent_gives_the_guide_planner_the_plan_only_where_tokens_can_be_kept(studio):
    assert studio.sessions.guide_openai_connection is None and not guide_openai.configured(studio.sessions)
    with_config(studio, secret_key="")
    Agent.for_deployment(studio.sessions)
    assert not guide_openai.configured(studio.sessions), "a deployment that keeps no plan has no source"
    with_config(studio, secret_key=SECRET)
    Agent.for_deployment(studio.sessions)
    assert guide_openai.configured(studio.sessions)

    async def other(user_id: str, model_id: str) -> None:
        return None

    studio.sessions.guide_openai_connection = other
    Agent.for_deployment(studio.sessions)
    assert studio.sessions.guide_openai_connection is other, "a source the deployment was given is kept"


# The agent's parts


def test_tags_become_their_references_names_longest_first():
    labels = {"@mara": "@Image1", "@mara-young": "@Image2"}
    assert replace_tags("@Mara meets @mara-young; @mara.", labels) == "@Image1 meets @Image2; @Image1."


def test_every_tool_says_how_it_looks_whether_it_only_reads_and_whether_the_person_approves_it(studio, tmp_path):
    client, model = studio.client, studio.model
    known = {activity["id"] for activity in CATALOG.data["activities"]}
    assert all(definition["activity"] in known for definition in TOOLS) and all(built_in.activity in known for built_in in BUILT_INS.values())
    assert {name for name, definition in SPECS.items() if definition["approval"] == "ask"} == {
        "github_pr", "github_merge", "social_post", "schedule", "http_request", "ads"}, (
        "only what others see done in the person's name, or what changes their ads, asks; spending never does")
    assert [name for name, definition in SPECS.items() if not definition["always"]] == ["schedule", "ads"], (
        "an ad change, and a task that posts or makes video, ask every time")
    assert {name for name, definition in SPECS.items() if definition["read_only"]} == {
        "library_list", "library_look", "library_read", "engine_list", "engine_files", "github_read", "github_checks",
        "unreal_assets", "unreal_projects", "media_route", "fal_models", "fal_model", "catalog_search", "video_styles", "treg_search", "treg_tool",
        "connectors", "credits", "memory_list", "sessions_list", "session_read", "session_look"}
    assert [name for name, definition in SPECS.items() if definition["main_only"]] == [
        "ask_user", "media_feedback", "cinematic_guide", "show_take", "voice_clone", "voice_delete", "game_character", "game_prop",
        "project_kind", "brand_kit", "credits", "show_ui", "artifact", "shader_check", "github_pr", "github_merge", "social_post", "schedule",
        "unreal_templates",
        "memory_save", "memory_forget", "memory_list", "skill_save",
        "sessions_list", "session_read", "session_look", "session_bring"]
    assert [name for name, definition in SPECS.items() if definition["by_name"]] == ["ads"], "a subagent has it only where its definition writes its name"
    fewer = tmp_path / "catalog.json"
    fewer.write_text(json.dumps({**CATALOG.data, "activities": [a for a in CATALOG.data["activities"] if a["id"] != "creating"]}))
    with pytest.raises(ValueError, match="generate_image"):
        check_activities(Catalog(fewer))

    # The loop is served each tool with its schema, told which only read, and keeps every result in the conversation
    film = new_project(client, asks=True)
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Hi")
    served = model.clients[0].tools
    assert list(served) == [f"{PREFIX}{name}" for name in TOOL_NAMES if name not in ("ads", "brand_kit")], "ads only where Pipeboard's key is set, brand_kit only where treg is"
    listing, stopping = served[f"{PREFIX}library_list"], served[f"{PREFIX}engine_stop"]
    assert listing["inputSchema"] == SPECS["library_list"]["input_schema"] and listing["description"] == SPECS["library_list"]["description"]
    assert listing["annotations"]["readOnlyHint"] is True and stopping["annotations"]["readOnlyHint"] is False
    assert all(tool["_meta"]["anthropic/maxResultSizeChars"] >= 100000 for tool in served.values()), "no result is put in a file the agent cannot read"
    allowed = model.options[0].allowed_tools
    assert f"{PREFIX}library_upsert" in allowed and "WebSearch" in allowed and "WebFetch" in allowed
    assert f"{PREFIX}engine_start" in allowed and f"{PREFIX}generate_video" in allowed, "spending is never asked about"
    assert not {f"{PREFIX}{name}" for name in ("github_pr", "github_merge", "social_post", "http_request")} & set(allowed), (
        "what the person approves is not run unasked")


def test_the_loop_is_configured_by_the_deployment_and_keeps_none_of_its_own_file_or_shell_tools(studio, monkeypatch):
    client, model = studio.client, studio.model
    caps = capped(monkeypatch)
    film = new_project(client)
    with_config(studio, agent_model="claude-opus-5-5", agent_effort="max", agent_fallback_model="claude-sonnet-5-5",
                turn_budget_usd=2.5, turn_limit=40)
    model.script(reply(say("Hello.")), reply(say("Hello again.")))
    message(client, film["id"], "Hi")
    options = model.options[0]
    assert options.tools == ["Agent", "WebSearch", "WebFetch", "Skill", "ToolSearch", "Read"], "no shell, and no tool that writes a file"
    assert (options.model, options.effort, options.fallback_model, caps[0], options.max_turns) == (
        "claude-opus-5-5", "max", "claude-sonnet-5-5", pytest.approx(2.5 / 1.2), 40)
    assert options.max_budget_usd is None, "the turn holds its cap, which the program would write into the model's context"
    assert options.thinking == {"type": "adaptive", "display": "summarized"}, "the model's reasoning comes back summarized, for the page"
    assert options.permission_mode == "default" and options.setting_sources == ["project"] and options.strict_mcp_config
    assert options.verbatim_prompts, "the person's words are never read as a command of the loop or a file to attach"
    assert options.include_partial_messages and options.forward_subagent_text and options.session_store_flush == "eager"
    assert options.disallowed_tools == ["Agent(fork)"] and options.cwd == str(studio.tmp / "loop" / film["id"])

    with_config(studio, agent_model="", agent_thinking=False, agent_fallback_model="")
    message(client, film["id"], "Hi")
    options = model.options[1]
    assert (options.model, options.fallback_model) == ("claude-opus-5-6", None)
    assert options.thinking == {"type": "disabled"}

    with_config(studio, agent_effort="enormous")
    message(client, film["id"], "Hi")
    assert kinds(client, film["id"])[-2:] == ["error", "turn_end"], "an effort the loop does not know is the deployment's mistake, and the turn says it failed"


def test_the_loops_process_is_started_with_the_key_and_the_turns_own_directories_and_nothing_else_of_the_worker(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_never")
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "as-never")
    monkeypatch.setenv("FAL_KEY", "fal-never")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example.test:3128")
    settings = Settings(key="sk-ant-test", model="claude-fable-5-2", effort="high", opening_effort="medium", thinking=True,
                        fallback_model="", budget_usd=1.0, turn_limit=10, context_tokens=150_000, base_url="http://127.0.0.1:9", passed=frozenset({"HTTPS_PROXY", "NOT_SET_ANYWHERE"}), cli="",
                        helper_effort="same")
    with Workspace(str(tmp_path / "loop"), "project-1") as workspace:
        variables = child_environment(settings, workspace)
        assert variables["ANTHROPIC_API_KEY"] == "sk-ant-test" and variables["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:9"
        assert variables["HTTPS_PROXY"] == "http://proxy.example.test:3128" and "NOT_SET_ANYWHERE" not in variables
        private = workspace.config.parent
        assert {variables["HOME"], variables["CLAUDE_CONFIG_DIR"], variables["TMPDIR"]} == {str(private / name) for name in ("home", "config", "tmp")}
        assert workspace.directory == tmp_path / "loop" / "project-1" and private != workspace.directory

        # The SDK starts its program with the worker's whole environment under these; the launcher lets only these through
        own = {"CLAUDE_CODE_ENTRYPOINT": "sdk-py", "CLAUDE_AGENT_SDK_VERSION": "0.0.0", "CLAUDE_CODE_SDK_READS_SESSION_STATE": "1",
               "PWD": str(workspace.directory)}
        assert set(own) == set(SDK_VARIABLES)
        handed = {**os.environ, **variables, **own, "CLAUDECODE": "1", "CLAUDE_CODE_OAUTH_TOKEN": "oauth-never"}
        assert handed["SUPABASE_SECRET_KEY"] == "sb_secret_never"
        launcher = workspace.launcher("/usr/bin/env", [*variables, *SDK_VARIABLES])
        printed = subprocess.run([launcher], env=handed, cwd=workspace.directory, capture_output=True, text=True, check=True).stdout
        seen = dict(line.split("=", 1) for line in printed.splitlines())
        assert seen == {**{name: value for name, value in variables.items() if name != "MOODY_LOOP_TURN"}, **own}
        assert "never" not in printed and "MODAL_TOKEN_SECRET" not in seen and "FAL_KEY" not in seen
        assert "sk-ant-test" not in Path(launcher).read_text(), "the launcher names variables; no value is written to a file"
        echoed = subprocess.run([workspace.launcher("/bin/echo", ["HOME"]), "--resume=x", "a b"], env=handed, capture_output=True, text=True, check=True)
        assert echoed.stdout == "--resume=x a b\n", "what the SDK passes its program reaches it unchanged"
        # Started outside the turn, as the SDK does once to ask the program's version, it hands over nothing at all
        outside = {**handed, "MOODY_LOOP_TURN": "another-turn"}
        launcher = workspace.launcher("/usr/bin/env", [*variables, *SDK_VARIABLES])
        assert subprocess.run([launcher], env=outside, capture_output=True, text=True, check=True).stdout == ""
        with pytest.raises(ValueError):
            workspace.launcher("/usr/bin/env", ["HOME; rm -rf /"])
    assert not workspace.directory.exists() and not private.exists(), "a turn leaves nothing on the machine it ran on"


def test_an_answer_is_shown_while_it_is_written_about_once_a_second_and_then_whole():
    shown: list[tuple[str, dict[str, Any]]] = []
    now = [100.0]

    async def emit(kind: str, data: dict[str, Any]) -> None:
        shown.append((kind, data))

    async def play() -> None:
        blocks = Blocks(emit, lambda: now[0])
        await blocks.stream({"type": "message_start", "message": {"id": "msg_1"}})
        await blocks.stream({"type": "content_block_start", "index": 0, "content_block": {"type": "thinking"}})
        for word in ("Looking ", "at ", "the ", "library ", "first."):
            now[0] += 0.4
            await blocks.stream({"type": "content_block_delta", "index": 0, "delta": {"type": "thinking_delta", "thinking": word}})
        await blocks.stream({"type": "content_block_delta", "index": 0, "delta": {"type": "signature_delta", "signature": "sig"}})
        await blocks.finished("msg_1", "thinking", "Looking at the library first.")
        await blocks.stream({"type": "content_block_stop", "index": 0})
        await blocks.stream({"type": "content_block_start", "index": 1, "content_block": {"type": "text"}})
        await blocks.stream({"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": "On it."}})
        await blocks.finished("msg_1", "text", "On it.")
        await blocks.stream({"type": "content_block_stop", "index": 1})
        await blocks.stream({"type": "content_block_start", "index": 2, "content_block": {"type": "tool_use"}})
        await blocks.stream({"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": "{}"}})
        await blocks.stream({"type": "content_block_stop", "index": 2})
        # A stream cut before its block was reported whole still ends with what was written
        await blocks.stream({"type": "message_start", "message": {"id": "msg_2"}})
        await blocks.stream({"type": "content_block_start", "index": 0, "content_block": {"type": "text"}})
        await blocks.stream({"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Cut sh"}})
        await blocks.stream({"type": "content_block_stop", "index": 0})
        # And an answer that was never streamed is a block of its own
        await blocks.finished("msg_3", "text", "Not streamed.")
        await blocks.finished("msg_3", "text", "   ")

    anyio.run(play)
    assert shown == [
        ("thinking", {"text": "Looking at the ", "block": "msg_1:0", "partial": True}),
        ("thinking", {"text": "Looking at the library first.", "block": "msg_1:0"}),
        ("text", {"text": "On it.", "block": "msg_1:1"}),
        ("text", {"text": "Cut sh", "block": "msg_2:0"}),
        ("text", {"text": "Not streamed.", "block": "msg_3:whole-1"}),
    ], "a later event of a block replaces the earlier one, and the last is the whole block"


def test_an_answers_words_are_shown_from_the_first_few_then_four_times_a_second_and_its_snapshots_go_once_it_is_whole():
    shown: list[tuple[str, dict[str, Any]]] = []
    forgotten: list[str] = []
    now = [100.0]

    async def emit(kind: str, data: dict[str, Any]) -> None:
        shown.append((kind, data))

    async def forget(block: str) -> None:
        forgotten.append(block)

    async def grow(index: int, kind: str, *pieces: str, every: float = 0.0) -> None:
        delta = "text_delta" if kind == "text" else "thinking_delta"
        for piece in pieces:
            now[0] += every
            await blocks.stream({"type": "content_block_delta", "index": index, "delta": {"type": delta, kind: piece}})

    blocks = Blocks(emit, lambda: now[0], forget)

    async def play() -> None:
        await blocks.stream({"type": "message_start", "message": {"id": "msg_1"}})
        await blocks.stream({"type": "content_block_start", "index": 0, "content_block": {"type": "text"}})
        # No time passes: the first words are shown as soon as they are whole, the last one only once another began
        await grow(0, "text", "Here ", "is ", "the", " plan")
        await grow(0, "text", " for ", "the ", "film.", every=0.1)
        await grow(0, "text", " It ", "opens ", "on ", "Mara.", every=0.1)
        await blocks.stream({"type": "content_block_stop", "index": 0})
        # A short block over before its first words are whole is written once, and has nothing to forget
        await blocks.stream({"type": "content_block_start", "index": 1, "content_block": {"type": "text"}})
        await grow(1, "text", "Done.")
        await blocks.stream({"type": "content_block_stop", "index": 1})
        # Reasoning keeps its own, slower pace
        await blocks.stream({"type": "content_block_start", "index": 2, "content_block": {"type": "thinking"}})
        await grow(2, "thinking", "Looking ", "at ", "the ", "library ", "first.", every=0.3)
        await blocks.stream({"type": "content_block_stop", "index": 2})

    anyio.run(play)
    words = [data["text"] for kind, data in shown if kind == "text" and data["block"] == "msg_1:0"]
    assert words[0] == "Here is the plan", "the answer shows from its first words, before any time has passed"
    assert words[1:] == [
        "Here is the plan for the film.", "Here is the plan for the film. It opens on ", "Here is the plan for the film. It opens on Mara.",
    ], "then at most once a quarter of a second as it grows, and whole at its end"
    assert [(kind, data) for kind, data in shown if data["block"] == "msg_1:1"] == [("text", {"text": "Done.", "block": "msg_1:1"})]
    reasoning = [data for kind, data in shown if kind == "thinking"]
    assert [data.get("partial", False) for data in reasoning] == [True, False], "reasoning grows about once a second"
    assert forgotten == ["msg_1:0", "msg_1:2"], "a block's snapshots go once it is whole, and only a block that had some"


def test_a_turns_usage_says_how_long_the_person_waited_from_their_message_for_its_worker_its_first_event_and_its_words(studio):
    client, model, store, jobs = studio.client, studio.model, studio.store, studio.jobs
    film = new_project(client)
    model.script(reply(use("update_plan", items=[{"title": "Cut", "status": "active"}])), reply(say("The plan is set.")))
    # The message waits five seconds for its worker, as one does for a machine that has to start
    jobs.agent = None
    turn_id = message(client, film["id"], "Plan the cut").json()["turn_id"]
    sent = next(row for row in store.tables["project_events"].values() if row["kind"] == "user_message")
    sent["created_at"] = (datetime.fromisoformat(sent["created_at"]) - timedelta(seconds=5)).isoformat()
    studio.agent.run(film["id"], turn_id)
    log = events(client, film["id"])["events"]
    usage = next(e["data"] for e in log if e["kind"] == "usage")
    waits = waited(usage)
    assert list(waits) == ["start_seconds", "first_event_seconds", "first_text_seconds"]
    assert 5 <= waits["start_seconds"] < 10, "the wait is counted from the person's message, not from the worker's start"
    assert kinds(client, film["id"])[1:3] == ["tool_start", "plan"], "the turn's first event was the plan's call, its words after"


def test_a_page_about_to_send_a_message_starts_a_worker_for_the_turn_once_a_minute_and_never_for_another(studio):
    client, jobs = studio.client, studio.jobs

    def minute_passes() -> None:
        studio.sessions._warmed[ALICE.id] -= service_module.WARM_SECONDS

    film = new_project(client)
    warm = lambda token="alice-token": client.post(f"/v1/projects/{film['id']}/warm", headers=auth(token))
    first = warm()
    assert (first.status_code, first.json(), jobs.warmed) == (202, {"warming": True}, 1)
    assert warm().json() == {"warming": False} and jobs.warmed == 1, "a page that says so again soon starts nothing more"
    assert warm("bob-token").status_code == 404 and jobs.warmed == 1, "nobody warms a worker through another's project"
    minute_passes()
    assert warm().json() == {"warming": True} and jobs.warmed == 2
    # While a turn runs, a message is queued in it and its worker reads it: nothing is started
    studio.store.tables["projects"][film["id"]].update(turn_id="running", turn_seen_at=moment().isoformat())
    minute_passes()
    assert warm().json() == {"warming": False} and jobs.warmed == 2


def test_the_transcript_store_keeps_the_sdks_contract_and_one_projects_rows_from_anothers():
    async def check() -> None:
        await run_session_store_conformance(lambda: Transcript(FakeStore(), "project-a"))
        store = FakeStore()
        ours, theirs = Transcript(store, "project-a"), Transcript(store, "project-b")
        key = {"project_key": "-tmp-loop-project-a", "session_id": "0b0c4f0e-0000-4000-8000-000000000001"}
        first, title = {"type": "user", "uuid": "u-1", "message": {"role": "user", "content": "Hi"}}, {"type": "custom-title", "title": "Mara"}
        await ours.append(key, [first, first, title, title])
        await ours.append(key, [first])
        assert await ours.load(key) == [first, title, title], "an entry is kept once by its uuid, and one without a uuid always"
        assert ours.has(key) and not theirs.has(key) and await theirs.load(key) is None
        assert await theirs.list_sessions(key["project_key"]) == [] and [s["session_id"] for s in await ours.list_sessions(key["project_key"])] == [key["session_id"]]
        store.delete("projects", id="eq.none")
        assert all(row["project_id"] == "project-a" for row in store.tables["agent_transcripts"].values())

    anyio.run(check)


def test_a_transcript_is_read_in_pages_bounded_by_bytes_and_an_entry_heavier_than_a_page_is_a_page_alone():
    store = FakeStore()
    transcript = Transcript(store, "project-a")
    key = {"project_key": "-tmp-loop-project-a", "session_id": "0b0c4f0e-0000-4000-8000-000000000001"}
    entries = [{"type": "progress", "uuid": f"e-{n}", "data": "x" * 100_000} for n in range(60)]
    entries.insert(10, {"type": "progress", "uuid": "heavy", "data": "y" * (2 * PAGE_BYTES)})
    pages: list[list[dict[str, Any]]] = []
    page_of = store.moody_transcript_page

    def recorded(**arguments: Any) -> list[dict[str, Any]]:
        pages.append(page_of(**arguments))
        return pages[-1]

    store.moody_transcript_page = recorded
    anyio.run(transcript.append, key, entries)
    assert anyio.run(transcript.load, key) == entries
    weights = [[len(json.dumps(row["entry"])) for row in page] for page in pages]
    assert weights[-1] == [] and len(weights) > 4, "the transcript is read a page at a time until a page is empty"
    assert all(sum(page) <= PAGE_BYTES or len(page) == 1 for page in weights), "a page holds no more than its budget"
    assert [w for w in weights if w and w[0] > PAGE_BYTES] == [[len(json.dumps(entries[10]))]], "an entry heavier than a page is read alone"


def compacted_sdk_transcript(compactions: int, turns: int = 3) -> list[dict[str, Any]]:
    """A transcript as Claude Code writes one, in the shape it has: turns of parallel calls, a compaction amid the last.

    A turn is the person's message and an attachment, a reply whose two calls
    are two entries of one message, their results, metadata without a `uuid`,
    and a closing reply. A compaction comes before the closing reply of a
    round's last turn and keeps that turn's calls and results as they were:
    the boundary follows them and names them (`preservedSegment`,
    `preservedMessages`), and the summary, which the program links them back
    after, comes next.
    """
    entries: list[dict[str, Any]] = []
    parent: str | None = None
    counter = itertools.count(1)

    def add(kind: str, **fields: Any) -> dict[str, Any]:
        nonlocal parent
        entry = {"type": kind, "uuid": f"{kind}-{next(counter):04d}", "parentUuid": parent, "isSidechain": False, **fields}
        entries.append(entry)
        parent = entry["uuid"]
        return entry

    def answer(label: str) -> None:
        add("assistant", message={"id": f"msg_{label}.end", "role": "assistant", "content": [{"type": "text", "text": "Done."}]})

    for round_ in range(compactions + 1):
        for step in range(turns):
            label = f"{round_}.{step}"
            entries.append({"type": "queue-operation", "operation": "enqueue", "content": f"Turn {label}"})
            add("user", message={"role": "user", "content": [{"type": "text", "text": f"Turn {label}"}]})
            add("attachment", attachment={"type": "skill_listing"})
            calls = [
                add("assistant", message={"id": f"msg_{label}", "role": "assistant", "content": [
                    {"type": "tool_use", "id": f"toolu_{label}.{n}", "name": "mcp__moody__library_list", "input": {}}]})
                for n in range(2)
            ]
            for n, call in enumerate(calls):
                parent = call["uuid"]
                add("user", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"toolu_{label}.{n}", "content": "[]"}]})
            entries += [{"type": "last-prompt", "lastPrompt": f"Turn {label}"}, {"type": "mode", "mode": "normal"}]
            if round_ == compactions or step < turns - 1:
                answer(label)
        if round_ == compactions:
            break
        kept = [entry["uuid"] for entry in entries if entry.get("uuid")][-4:]
        tail, parent = parent, None
        add("system", subtype="compact_boundary", logicalParentUuid=tail, compactMetadata={
            "trigger": "auto", "preTokens": 95_000, "postTokens": 1_200,
            "preservedSegment": {"headUuid": kept[0], "anchorUuid": f"summary-{round_}", "tailUuid": tail},
            "preservedMessages": {"anchorUuid": f"summary-{round_}", "uuids": kept},
        })
        add("attachment", attachment={"type": "plan_mode"})
        entries.append({"type": "user", "uuid": f"summary-{round_}", "parentUuid": parent, "isCompactSummary": True,
                        "message": {"role": "user", "content": f"Summary {round_}"}})
        parent = f"summary-{round_}"
        answer(f"{round_}.summarized")
    return entries


def recorded_pages(store: FakeStore) -> list[int]:
    """Record the row each page of a transcript read starts after, in the list returned."""
    afters: list[int] = []
    page_of = store.moody_transcript_page

    def recorded(**arguments: Any) -> list[dict[str, Any]]:
        afters.append(arguments["p_after"])
        return page_of(**arguments)

    store.moody_transcript_page = recorded
    return afters


SDK_KEY = {"project_key": "-tmp-loop-project-a", "session_id": "0b0c4f0e-0000-4000-8000-000000000001"}


def test_a_compacted_transcript_is_read_from_its_last_compaction_with_the_messages_it_keeps_and_nothing_before():
    store = FakeStore()
    transcript = Transcript(store, "project-a")
    entries = compacted_sdk_transcript(compactions=3)
    anyio.run(transcript.append, SDK_KEY, entries)
    afters = recorded_pages(store)
    boundary = max(index for index, entry in enumerate(entries) if entry.get("subtype") == "compact_boundary")
    head = next(index for index, entry in enumerate(entries)
                if entry.get("uuid") == entries[boundary]["compactMetadata"]["preservedSegment"]["headUuid"])
    assert head < boundary
    assert anyio.run(transcript.load, SDK_KEY) == entries[head:], "the read starts at the messages the last compaction keeps"
    rows = sorted(store.tables["agent_transcripts"].values(), key=lambda row: row["id"])
    assert afters[0] == rows[head]["id"] - 1, "no row before them is asked for"
    assert len(entries[head:]) < len(entries) / 3


def test_a_transcript_never_compacted_is_read_whole_and_the_moody_loops_compaction_starts_its_read():
    store = FakeStore()
    transcript = Transcript(store, "project-a")
    whole = compacted_sdk_transcript(compactions=0)
    anyio.run(transcript.append, SDK_KEY, whole)
    assert anyio.run(transcript.load, SDK_KEY) == whole

    conversation = History(transcript, "0b0c4f0e-0000-4000-8000-000000000002")
    said = [{"id": f"m-{n}", "role": role, "parts": [{"type": "text", "text": f"Said {n}"}]}
            for n, role in enumerate(["user", "assistant"] * 3)]
    anyio.run(conversation.append, said[:4])
    anyio.run(conversation.compact, "They spoke of Mara.", "a-model")
    anyio.run(conversation.append, said[4:])
    afters = recorded_pages(store)
    read = anyio.run(transcript.load, conversation.key)
    assert [entry["type"] for entry in read] == [COMPACTION, "user", "assistant"], "the read starts at the compaction"
    assert afters[0] > 0
    told = anyio.run(conversation.load)
    assert told[0]["parts"][0]["text"].startswith(SUMMARIZED) and [m["id"] for m in told[1:]] == ["m-4", "m-5"]


def test_a_subagents_transcript_is_read_from_its_own_last_compaction_and_the_sessions_from_its_own():
    store = FakeStore()
    transcript = Transcript(store, "project-a")
    subagent = {**SDK_KEY, "subpath": "subagents/agent-1"}
    own, theirs = compacted_sdk_transcript(compactions=0), compacted_sdk_transcript(compactions=2)
    anyio.run(transcript.append, subagent, theirs)
    anyio.run(transcript.append, SDK_KEY, own)
    assert anyio.run(transcript.load, SDK_KEY) == own, "a subagent's compaction is not the session's"
    read = anyio.run(transcript.load, subagent)
    assert read == theirs[-len(read):] and len(read) < len(theirs) / 2


def test_a_compaction_whose_kept_messages_are_missing_has_its_transcript_read_whole():
    store = FakeStore()
    transcript = Transcript(store, "project-a")
    entries = compacted_sdk_transcript(compactions=2)
    boundary = max(index for index, entry in enumerate(entries) if entry.get("subtype") == "compact_boundary")
    head = entries[boundary]["compactMetadata"]["preservedSegment"]["headUuid"]
    without_head = [entry for entry in entries if entry.get("uuid") != head]
    anyio.run(transcript.append, SDK_KEY, without_head)
    assert anyio.run(transcript.load, SDK_KEY) == without_head


def test_the_sdks_reader_finds_the_same_conversation_in_the_shortened_read_as_in_the_whole_transcript():
    store = FakeStore()
    shortened = Transcript(store, "project-a")
    entries = compacted_sdk_transcript(compactions=3)
    anyio.run(shortened.append, SDK_KEY, entries)

    class Whole(Transcript):
        async def load(self, key: dict[str, str]) -> list[dict[str, Any]]:
            return [row["entry"] for row in sorted(store.tables["agent_transcripts"].values(), key=lambda row: row["id"])]

    directory = "/tmp/loop/project-a"
    key = {**SDK_KEY, "project_key": project_key_for_directory(directory)}
    for row in store.tables["agent_transcripts"].values():
        row["project_key"] = key["project_key"]
    found = anyio.run(get_session_messages_from_store, Whole(store, "project-a"), key["session_id"], directory)
    assert len(anyio.run(shortened.load, key)) < len(entries) / 3
    assert found and [(m.type, m.uuid, m.message) for m in found] == [
        (m.type, m.uuid, m.message)
        for m in anyio.run(get_session_messages_from_store, shortened, key["session_id"], directory)
    ]


def test_a_session_whose_transcript_outweighs_one_read_of_the_data_api_still_resumes_whole(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    model.script(reply(say("Shot one is cut.")))
    message(client, film["id"], "Cut shot one")
    first = sorted((row for row in store.tables["agent_transcripts"].values() if row["project_id"] == film["id"]), key=lambda row: row["id"])
    # Tool results of megabytes, as a long project's transcript has: more than one read of a fixed number of rows carries
    heavy = [{"type": "progress", "uuid": f"heavy-{n}", "data": "x" * 40_000} for n in range(300)]
    store.moody_append_transcript(film["id"], first[0]["project_key"], first[0]["session_id"], "", heavy)
    with pytest.raises(httpx.HTTPStatusError):
        store.every("agent_transcripts", project_id=f"eq.{film['id']}", order="id.asc")

    model.script(reply(say("Shot two next.")))
    message(client, film["id"], "Great, next shot")
    assert "error" not in kinds(client, film["id"]), "the turn resumed the session rather than stopping"
    assert model.options[-1].resume == first[0]["session_id"]
    assert model.requests[-1]["messages"][:-1] == [row["entry"]["message"] for row in first], "the whole conversation is remembered"
    assert said(model.requests[-1])[0] == "Great, next shot"


def test_a_projects_skills_are_offered_by_name_and_read_with_their_reference_files_when_the_work_calls_for_them(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    opening = use("skill", skill="filmcraft")
    during: dict[str, Any] = {}

    def follow_the_skill(request: dict[str, Any]) -> Reply:
        text = tool_results(request)[opening["id"]]["content"]
        base = re.search(r"Base directory for this skill: (\S+)", text).group(1)
        offered = Path(request["options"].cwd) / ".claude" / "skills"
        during.update(text=text, folders=sorted(path.name for path in offered.iterdir()), base=base, offered=str(offered))
        return reply(
            use("read", file_path=f"{base}/references/color.md"),
            use("read", file_path="references/color.md"),
            use("read", file_path="/etc/hostname"),
            use("read", file_path=f"{base}/../../../../../../etc/hostname"),
            use("read", file_path=str(studio.tmp / "skills" / "songwriting" / "SKILL.md")),
            use("skill", skill="songwriting"),
            use("web_fetch", url="http://169.254.169.254/latest/meta-data/"),
            use("web_fetch", url="https://example.com/lighthouses"),
            use("web_search", query="lighthouse films"),
        )

    model.script(reply(opening), follow_the_skill, reply(say("Done.")))
    message(client, film["id"], "Grade the film")
    options = model.options[0]
    assert options.skills == ["filmcraft", "studio-basics"], "a Media project is offered its discipline's skills and the general ones"
    assert during["folders"] == ["filmcraft", "studio-basics"] and during["base"] == f"{during['offered']}/filmcraft"
    assert "FILMCRAFT-SKILL-TEXT" in during["text"] and "FILMCRAFT-REFERENCE-TEXT" not in during["text"], "a reference is read when the text sends the agent to it"
    results = list(tool_results(model.requests[2]).values())
    assert "FILMCRAFT-REFERENCE-TEXT" in results[0]["content"] and not results[0].get("is_error")
    assert all(r["is_error"] and "Only the files of a skill can be read" in r["content"] for r in results[1:5]), results[1:5]
    assert results[5]["is_error"], "a skill the project is not offered is not opened"
    assert results[6]["is_error"] and "Only public web addresses" in results[6]["content"]
    assert not results[7].get("is_error") and not results[8].get("is_error")
    shown = tools_shown(client, film["id"])
    assert [title for title, _, _ in shown] == [
        "Opening the filmcraft skill", "Reading color.md", "Opening the songwriting skill",
        "Reading example.com", "Searching the web for lighthouse films",
    ], "a read or a fetch that is refused never starts"
    starts = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert [(start["tool"], start["activity"]) for start in starts][:2] == [("skill", "analyzing"), ("read", "analyzing")]
    assert not (studio.tmp / "loop" / film["id"]).exists(), "the working directory goes when the turn does"

    # The same checks, as the functions that make them
    root = studio.tmp / "skills"
    assert inside("filmcraft/references/color.md", root, root) and inside(str(root / "filmcraft" / "SKILL.md"), root, Path("/"))
    assert not inside("../agents/research.md", root, root) and not inside(str(root), root, root) and not inside("/etc/passwd", root, root)
    (root / "escape").symlink_to("/etc")
    assert not inside("escape/hostname", root, root), "a link out of the skills is followed before the check"
    assert fetchable("https://example.com/a") and fetchable("http://8.8.8.8/")
    assert not any(map(fetchable, ("http://localhost:8000/", "http://127.0.0.1/", "http://10.1.2.3/", "http://[::1]/", "file:///etc/passwd",
                                    "http://169.254.169.254/", "https://metadata.internal/", "ftp://example.com/", "http://intranet/", "")))


# A test that takes real media (`media` in `conftest.py`) and has the worker make pictures of it
looks = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg, which makes the pictures the agent looks at, is not installed here")


def jpeg_size(data: bytes) -> tuple[int, int]:
    """A JPEG's width and height, from its frame header."""
    assert data[:2] == b"\xff\xd8", "not a JPEG"
    at = 2
    while at < len(data):
        marker, length = data[at + 1], int.from_bytes(data[at + 2 : at + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(data[at + 7 : at + 9], "big"), int.from_bytes(data[at + 5 : at + 7], "big")
        at += 2 + length
    raise AssertionError("no frame header")


def handed(content: Any) -> list[tuple[str, Any]]:
    """A result's blocks as what the model is handed: each line of text, and each picture as its width and height."""
    if isinstance(content, str):
        return [("text", content)]
    return [
        ("picture", jpeg_size(base64.b64decode(block["source"]["data"]))) if block["type"] == "image" else ("text", block["text"])
        for block in content
    ]


@looks
def test_the_agent_is_handed_pictures_of_what_it_generates_and_of_the_library_when_it_asks_to_look(studio, media):
    client, fal, model, store = studio.client, studio.fal, studio.model, studio.store
    fal.files = media
    film = new_project(client)
    store.profiles[ALICE.id]["credits"] = 100_000
    sheet = use("generate_image", prompt="Mara, two ways", count=2, look=True, save_to={"section": "Characters", "name": "Mara", "tag": "@mara"})
    shot = use("generate_video", prompt="Mara climbs", duration_seconds=6, model="standard", look=True, save_to={"section": "Shots", "name": "Climb", "tag": "@climb"})
    plain = use("generate_image", prompt="A lamp")
    again = use("library_look", tags=["@mara", "@climb"], each=2)
    model.script(reply(sheet), reply(shot), reply(plain), reply(again), reply(say("Seen.")))
    message(client, film["id"], "Design Mara")
    results = [tool_results(model.requests[index])[call["id"]] for index, call in enumerate((sheet, shot, plain, again), start=1)]
    assert not any(result.get("is_error") for result in results)

    made = handed(results[0]["content"])
    assert [kind for kind, _ in made] == ["text", "picture", "text", "picture", "text"]
    assert (made[0][1], made[2][1]) == ("image 1 of 2", "image 2 of 2") and made[1][1] == made[3][1] == (1280, 720), (
        "each image itself, no wider than 1280 pixels, after the line that names it"
    )
    assert "The pictures above are yours to judge by" in made[4][1] and "no_picture" not in made[4][1]
    moving = handed(results[1]["content"])
    assert moving[:2] == [("text", "video 1 of 1"), ("picture", (1280, 720))], "four frames of the video on one sheet"
    assert handed(results[2]["content"])[0][0] == "text" and len(handed(results[2]["content"])) == 1, "without look, the facts alone"
    kept = handed(results[3]["content"])
    assert [value for kind, value in kept if kind == "picture"] == [(1280, 720)] * 3
    assert [value.split(":")[0] for kind, value in kept[:-1] if kind == "text"] == ["@mara, image 1 of 2", "@mara, image 2 of 2", "@climb, video 1 of 1"]
    assert json.loads(kept[-1][1])["no_picture"] == {} and json.loads(kept[-1][1])["no_media"] == []

    log = events(client, film["id"])["events"]
    looked = next(e["data"] for e in log if e["kind"] == "tool_start" and e["data"]["tool"] == "library_look")
    assert (looked["title"], looked["activity"]) == ("Looking at @mara, @climb", "analyzing")
    after = [e["kind"] for e in log[next(i for i, e in enumerate(log) if e["data"].get("call_id") == looked["call_id"]) :]]
    assert after == ["tool_start", "tool_end", "text", "usage", "turn_end"], "looking shows the person nothing new"
    assert next(e["data"] for e in log if e["kind"] == "tool_end" and e["data"]["call_id"] == looked["call_id"])["summary"] == "Looked at 3 files"

    # What cannot be looked at is said, with why, and the rest still is
    store.files[next(path for path in store.files if "climb" in path)] = (b"not a video at all", "video/mp4")
    client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"), json={"section": "Props", "name": "Lamp", "tag": "@lamp"})
    some, none, many, lost = (
        use("library_look", tags=["@climb", "@mara", "@lamp"]),
        use("library_look", tags=["@lamp"]),
        use("library_look", tags=["@mara"] * 5, each=2),
        use("library_look", tags=["@nobody"]),
    )
    model.script(reply(some, none, many, lost), reply(say("Seen.")))
    message(client, film["id"], "Look again")
    told = tool_results(model.requests[-1])
    partly = handed(told[some["id"]]["content"])
    answer = json.loads(partly[-1][1])
    assert [kind for kind, _ in partly] == ["text", "picture", "text"] and answer["no_media"] == ["@lamp"]
    ((unmade, why),) = answer["no_picture"].items()
    assert unmade.startswith("@climb, video 1 of 1: ") and why.startswith("No picture could be made of it: ") and len(why) > 40, (
        "with what ffmpeg said of the file"
    )
    assert [label.split(":")[0] for label in answer["looked_at"]] == ["@mara, image 1 of 2"]
    assert told[none["id"]]["is_error"] and told[many["id"]]["is_error"] and "at most 8" in told[many["id"]]["content"]
    assert told[lost["id"]]["is_error"] and "No library entry is tagged @nobody" in told[lost["id"]]["content"]


def test_sound_is_generated_by_kind_shown_with_a_player_and_kept_like_pictures(studio):
    client, fal, model, store = studio.client, studio.fal, studio.model, studio.store
    film = new_project(client, style="mo-map")
    lyrics = "[verse]\nThe lamp turns over the water\n[chorus]\nCome home, come home"
    song = use("generate_audio", kind="music", prompt="Genre: sea shanty. BPM: 96. A low male lead and a fiddle.", lyrics=lyrics, seconds=45,
               save_to={"section": "Music", "name": "The keeper's song", "tag": "@song"})
    bed = use("generate_audio", kind="music", prompt="Slow strings under a storm", instrumental=True, count=3)
    door = use("generate_audio", kind="sound", prompt="A heavy wooden door creaks open in a stone hallway", seconds=3, count=2)
    wave = use("generate_audio", kind="sound", prompt="One wave breaks on rock")
    line = use("generate_audio", kind="speech", prompt="Three cuts, one hook, and you are done.", voice="Fenrir", style="Warm, at a brisk pace.")
    plain = use("generate_audio", kind="speech", prompt="Keep the light.")
    shown = say("The lines: “Three cuts, one hook, and you are done.” and “Keep the light.”")
    model.script(reply(shown, song), reply(bed), reply(door), reply(wave), reply(line), reply(plain), reply(say("Listen.")))
    message(client, film["id"], "Make the sound")

    # Each model is asked as its own page on fal says, and a take is a call
    asked = [(called, arguments) for called, arguments in fal.calls]
    assert [called for called, _ in asked] == [
        "minimax/music-3", *["minimax/music-3"] * 3, *["elevenlabs/sound-effects/v3"] * 2, "elevenlabs/sound-effects/v3",
        "google/gemini-3.8-flash-tts", "google/gemini-3.8-flash-tts"]
    assert asked[0][1] == {"prompt": "Genre: sea shanty. BPM: 96. A low male lead and a fiddle.", "lyrics": lyrics, "duration": 45}
    assert asked[1][1] == {"prompt": "Slow strings under a storm", "lyrics": "[instrumental]"}, "the model requires lyrics, so no singing is a lyric sheet of one tag"
    assert asked[4][1] == {"text": "A heavy wooden door creaks open in a stone hallway", "duration_seconds": 3} and asked[6][1] == {"text": "One wave breaks on rock"}
    assert asked[7][1] == {"prompt": "Three cuts, one hook, and you are done.", "voice": "Fenrir", "style_instructions": "Warm, at a brisk pace."}
    assert asked[8][1] == {"prompt": "Keep the light.", "voice": "Kore"}
    assert set(AUDIO_MODELS) == {"music", "sound", "speech", "loop", "song"} and len(SPEECH_VOICES) == 30 and {"Fenrir", "Puck", "Kore", "Charon"} <= set(SPEECH_VOICES)
    assert audio_arguments("speech", "Hi", None, None, None, None) == ("google/gemini-3.8-flash-tts", {"prompt": "Hi", "voice": "Kore"})
    assert audio_units("speech", "x" * 500, None) == {"1000 character": 0.5} and audio_units("sound", "x", None) == {} and audio_units("music", "x", 42.5) == {"second": 42.5}

    # The person hears each take with a player, and what was saved is in the library
    log = events(client, film["id"])["events"]
    starts = [e["data"] for e in log if e["kind"] == "tool_start"]
    assert [start["title"] for start in starts] == [
        "Generating 1 song", "Generating 3 instrumentals", "Generating 2 sounds", "Generating 1 sound", "Generating 1 spoken line",
        "Generating 1 spoken line"]
    assert {start["activity"] for start in starts} == {"creating"} and not any(e["kind"] == "approval" for e in log)
    ends = [e["data"] for e in log if e["kind"] == "tool_end"]
    assert all(end["ok"] for end in ends), ends
    assert [[item["kind"] for item in end["media"]] for end in ends] == [["audio"], ["audio"] * 3, ["audio"] * 2, ["audio"], ["audio"], ["audio"]]
    assert all(item["url"].startswith("https://storage.example.test/") for end in ends for item in end["media"])
    assert [end["summary"] for end in ends] == [
        "1 song saved to @song, about 11 credits", "3 instrumentals, about 33 credits", "2 sounds, about 2 credits", "1 sound, under 1 credit",
        "1 spoken line, under 1 credit", "1 spoken line, under 1 credit"], (
        "a song is costed by the seconds fal says it made, a sound by those asked for, a line by its characters")
    entry = next(e["data"]["asset"] for e in log if e["kind"] == "library")
    assert (entry["tag"], entry["section"], [item["kind"] for item in entry["media"]]) == ("@song", "Music", ["audio"])
    assert entry["media"][0]["name"].endswith(".wav") and sum("/generations/" in path for path in store.files) == 8
    told = [tool_results(model.requests[index])[call["id"]]["content"] for index, call in enumerate((song, bed, door, wave, line, plain), start=1)]
    assert "Generated 1 song. Saved to @song (Music)" in told[0] and '"seed": 41' in told[0] and ends[0]["credits"] == 11.05
    assert "Generated 3 instrumentals." in told[1] and '"model": "minimax/music-3"' in told[1]
    assert ends[3]["credits"] == 0.26, "a sound whose length the model chose, which nothing counts, is charged one unit of its price"
    assert not any("credit" in said for said in told), "the page says what each cost, and the agent is told none of it"

    # What a kind does not take is sent back before anything is paid for
    spent = len(fal.calls)
    wrong = [
        use("generate_audio", kind="music", prompt="A waltz"),
        use("generate_audio", kind="music", prompt="A waltz", lyrics="[verse]\nOne two three", instrumental=True),
        use("generate_audio", kind="sound", prompt="A bell", lyrics="[verse]\nDing"),
        use("generate_audio", kind="music", prompt="A waltz", instrumental=True, voice="Puck"),
        use("generate_audio", kind="speech", prompt="Hello.", seconds=4),
        use("generate_audio", kind="sound", prompt="rain " * 100),
        use("generate_audio", kind="sound", prompt="A bell", seconds=45),
        use("generate_audio", kind="music", prompt="A waltz", instrumental=True, seconds=301),
        use("generate_audio", kind="speech", prompt="Hello.", voice="Mara"),
        use("generate_audio", kind="noise", prompt="Hiss"),
    ]
    model.script(reply(say("“Hello.”"), *wrong), reply(say("Sorry.")))
    message(client, film["id"], "More")
    refused = tool_results(model.requests[-1])
    assert all(refused[call["id"]]["is_error"] for call in wrong) and len(fal.calls) == spent
    words = [refused[call["id"]]["content"] for call in wrong]
    assert "give lyrics" in words[0] and "not both" in words[1] and "lyrics and instrumental are for kind music" in words[2]
    assert "voice and style are for kind speech" in words[3] and "as long as its words" in words[4]
    assert "at most 450 characters; this one is 500" in words[5] and "from 0.5 to 30 for kind sound" in words[6] and "from 1 to 300 for kind music" in words[7]

    # A take that does not come back does not cost the person the ones that did, and one take of none fails the call
    fal.failures = [RuntimeError("fal could not generate it: busy")]
    some = use("generate_audio", kind="sound", prompt="A bell", seconds=1, count=3)
    fal_failed = RuntimeError("fal refused the request: no credit")
    none = use("generate_audio", kind="sound", prompt="A bell", seconds=1, count=2)
    model.script(reply(some), reply(none), reply(say("Two of three.")))
    message(client, film["id"], "Bells")
    partly = tool_results(model.requests[-2])[some["id"]]
    assert not partly.get("is_error") and "Generated 2 sounds." in partly["content"]
    assert "1 of 3 takes did not come back, and nothing was kept of them: fal could not generate it: busy" in partly["content"]
    fal.failures = [fal_failed, fal_failed]
    model.script(reply(none), reply(say("None.")))
    message(client, film["id"], "Again")
    assert tool_results(model.requests[-1])[none["id"]]["is_error"] and "no credit" in tool_results(model.requests[-1])[none["id"]]["content"]
    last = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"]
    assert (last[-1]["ok"], "media" in last[-1]) == (False, False) and last[-3]["summary"] == "2 sounds, under 1 credit; 1 failed"


def test_a_look_where_no_picture_can_be_made_says_why_and_the_generation_stands(studio, monkeypatch):
    client, model = studio.client, studio.model
    film = new_project(client)
    monkeypatch.setattr("looking.shutil.which", lambda name: None)
    call = use("generate_image", prompt="A lamp", look=True)
    model.script(reply(call), reply(say("Made.")))
    message(client, film["id"], "A lamp")
    result = tool_results(model.requests[1])[call["id"]]
    assert not result.get("is_error") and isinstance(result["content"], str), "the image was generated and is shown to the person"
    facts = json.loads(result["content"].split("\n", 1)[1])
    assert facts["no_picture"] == {"image 1 of 1": "No picture could be made of it: the machine this turn runs on has no ffmpeg"}
    assert [e["data"]["ok"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"] == [True]


def test_the_program_that_reads_a_file_for_a_look_gets_nothing_of_the_worker(monkeypatch):
    # In place of ffmpeg, a program that writes who it runs as and what it was handed where the picture goes
    folder = Path(tempfile.mkdtemp(prefix="moody-test-look-"))
    folder.chmod(0o755)
    program = folder / "ffmpeg"
    program.write_text('#!/bin/sh\nfor last; do :; done\n{ id -u; pwd; env; echo "ARGUMENTS $*"; cat source; } > "$last"\n')
    program.chmod(0o755)
    monkeypatch.setattr("looking.shutil.which", lambda name: str(program) if name == "ffmpeg" else None)
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "service-key-of-the-deployment")
    try:
        user, where, *rest = picture_of(b"THE-FILE", "image").decode().splitlines()
    finally:
        shutil.rmtree(folder)
    handed_over = [line for line in rest if "=" in line and not line.startswith("ARGUMENTS")]
    assert {line.split("=")[0] for line in handed_over} <= {"PATH", "PWD", "OLDPWD", "SHLVL", "_"}, "its environment is empty but for a PATH"
    assert "service-key-of-the-deployment" not in "\n".join(rest) and rest[-1] == "THE-FILE"
    assert "-protocol_whitelist file" in next(line for line in rest if line.startswith("ARGUMENTS")), "it reads files and nothing over the network"
    assert where.startswith(tempfile.gettempdir()) and not Path(where).exists(), "in a directory made for the one file, gone afterwards"
    if os.geteuid() == 0:
        assert user != "0", "a worker that is root runs it as another user"
    monkeypatch.setattr("looking.shutil.which", lambda name: "/bin/false")
    with pytest.raises(NoPicture, match="made nothing of it"):
        picture_of(b"THE-FILE", "image")


# An engine in the person's browser

# How a PNG begins, and the picture a tab's app shows of itself
PNG_START = b"\x89PNG\r\n\x1a\n"
# What the page answers for a tab that is not in front, where the app gets no frames
BACKGROUND = "FilmCraft cannot answer while this tab is in the background. Bring it to the front."


class Tab:
    """A browser tab open on a project, as the studio's page behaves in one that hosts an engine.

    It reaches the control plane only by the routes the page has: it reads
    the project's events from where it left off, claims each request of the
    agent it finds there, does what the request asks of the app it hosts,
    uploads the files that makes, and answers. The app is a stand-in that
    keeps the calls it was given and a file table. The tab reads the log
    whenever the store takes a request (`FakeStore.watching`), which is the
    page's poll without the wait, so a tool finds its answer at its first
    look.
    """

    class Failed(Exception):
        """The app could not do what was asked, in the words the page answers with."""

    def __init__(self, studio: SimpleNamespace, project_id: str, name: str = "tab-1", token: str = "alice-token", app: str = "filmcraft") -> None:
        self.client, self.project_id, self.name, self.token, self.app = studio.client, project_id, name, token, app
        self.base = f"/v1/projects/{project_id}/browser"
        self.seen = 0
        # Whether the tab is in front, and whether it answers what it claims
        self.front, self.answers = True, True
        # Every request it claimed, as the log showed it, and the calls that reached the app
        self.requests: list[dict[str, Any]] = []
        self.calls: list[tuple[str, Any]] = []
        self.replies: dict[str, Any] = {}
        # Whether a file it sends for a request is named apart from every other, which a careful page does
        self.names_apart = True
        # The app's own file table, by path, the project file it reopens, and its screen
        self.table: dict[str, bytes] = {}
        self.document: str | None = None
        self.screen = PNG_START + b"the app's screen"
        # For an app with no import of its own (every app but FilmCraft), the endings of the files it opens when handed
        # one, and the names of those it already holds and so shows no sign of taking
        self.opens: tuple[str, ...] | None = None
        self.held: set[str] = set()
        studio.store.watching.append(self.noticed)

    def noticed(self, row: dict[str, Any]) -> None:
        if row["project_id"] == self.project_id and row["kind"] == "browser_request":
            self.poll()

    def post(self, path: str, **body: Any) -> Any:
        return self.client.post(f"{self.base}/{path}", headers=auth(self.token), json=body)

    def poll(self) -> None:
        """Read the log from where this tab left off, and take every request for its app."""
        for event in events(self.client, self.project_id, self.token, after=self.seen)["events"]:
            self.seen = event["id"]
            if event["kind"] == "browser_request" and event["data"]["app"] == self.app:
                self.take(event["data"])

    def take(self, asked: dict[str, Any]) -> None:
        claim = self.post(f"requests/{asked['request']}/claim", client=self.name)
        assert claim.status_code == 200, claim.text
        if not claim.json()["claimed"]:
            return
        self.requests.append(asked)
        if not self.answers:
            return
        try:
            if not self.front:
                raise Tab.Failed(BACKGROUND)
            answer = {"ok": True, **getattr(self, f"do_{asked['op']}")(asked)}
        except Tab.Failed as failed:
            answer = {"ok": False, "error": str(failed)}
        done = self.post(f"requests/{asked['request']}/result", client=self.name, **answer)
        assert done.status_code == 204, done.text

    def say(self, state: str) -> None:
        assert self.post("state", app=self.app, state=state).status_code == 204

    def upload(self, name: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Send a file for the app, and return the name it is kept under."""
        sent = self.client.put(f"{self.base}/{self.app}/files/{name}", headers={**auth(self.token), "Content-Type": content_type}, content=data)
        assert sent.status_code == 200, sent.text
        return sent.json()["name"]

    def save(self, document: str, data: bytes, media: list[dict[str, Any]]) -> None:
        """Keep the project file the app saved, and the manifest of what the project uses, as the page does."""
        manifest = {"document": self.upload(document, data), "media": media}
        self.upload("manifest.json", json.dumps(manifest).encode(), "application/json")

    def do_open(self, asked: dict[str, Any]) -> dict[str, Any]:
        self.say("ready")
        return {"result": {"state": "ready", "version": "0.20.1", "backend": "webgl2", "document": self.document}}

    def do_close(self, asked: dict[str, Any]) -> dict[str, Any]:
        self.say("closed")
        return {"result": {"state": "closed"}}

    def do_call(self, asked: dict[str, Any]) -> dict[str, Any]:
        """The app's answer to a method: a reply set for it, which a function makes from the call's params, or an echo."""
        self.calls.append((asked["method"], asked["params"]))
        reply = self.replies.get(asked["method"], {"ok": True, "result": {"method": asked["method"]}})
        return {"result": {"result": reply(asked["params"]) if callable(reply) else reply}}

    def do_screenshot(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {"files": [self.upload(f"screen-{asked['request']}.png", self.screen, "image/png")], "result": {"width": 1280, "height": 720}}

    def do_read(self, asked: dict[str, Any]) -> dict[str, Any]:
        if asked["path"] not in self.table:
            raise Tab.Failed(f"FilmCraft has no file {asked['path']}.")
        data, name = self.table[asked["path"]], PurePosixPath(asked["path"]).name
        return {"files": [self.upload(f"{asked['request']}-{name}" if self.names_apart else name, data)], "result": {"path": asked["path"], "size": len(data)}}

    def do_import(self, asked: dict[str, Any]) -> dict[str, Any]:
        if self.opens is not None:
            return self.hand_over(asked)
        imported = []
        for place, file in enumerate(asked["files"], start=1):
            self.table[f"/files/{file['name']}"] = f"fetched from {file['url']}".encode()
            imported.append({"tag": file["tag"], "name": file["name"], "path": f"/files/{file['name']}", "item": f"item-{place}"})
        return {"result": {"imported": imported, "errors": []}}

    def hand_over(self, asked: dict[str, Any]) -> dict[str, Any]:
        """Hand each file to an app with no import of its own, as a dropped file is: what it opened, and what it refused."""
        imported, errors = [], []
        for file in asked["files"]:
            if PurePosixPath(file["name"]).suffix not in (self.opens or ()):
                errors.append(f"{file['tag']}: did not open {file['name']} within 30 seconds: it does not read such a file.")
                continue
            imported.append({"tag": file["tag"], "name": file["name"], "path": None, "item": None, "opened": file["name"] not in self.held})
        how = "It has no import of its own in the browser: each file was opened as a file dropped on it opens."
        return {"result": {"imported": imported, "errors": errors, "how": how}}


def log_of(studio: SimpleNamespace, project_id: str, kind: str) -> list[dict[str, Any]]:
    """The data of a project's events of one kind as the log keeps them, oldest first."""
    rows = sorted(studio.store.tables["project_events"].values(), key=lambda row: row["id"])
    return [row["data"] for row in rows if row["project_id"] == project_id and row["kind"] == kind]


def entry(client: TestClient, project_id: str, tag: str, *files: tuple[str, bytes, str]) -> dict[str, Any]:
    """Add an entry to a project's library with files, the last of them its newest; returns the entry."""
    base = f"/v1/projects/{project_id}/library"
    made = client.post(base, headers=auth("alice-token"), json={"section": "Shots", "name": tag.lstrip("@"), "tag": tag}).json()["asset"]
    for name, data, content_type in files:
        made = client.post(f"{base}/{made['id']}/media", headers=auth("alice-token"), files={"file": (name, data, content_type)}).json()["asset"]
    return made


def test_a_request_to_a_page_is_claimed_once_and_answered_once_by_the_page_that_claimed_it(studio):
    client, sessions, store = studio.client, studio.sessions, studio.store
    film, other = new_project(client), new_project(client, name="Other")
    base = f"/v1/projects/{film['id']}/browser/requests"
    first, second, third, fourth = (uuid.uuid4().hex for _ in range(4))
    turn = store.moody_begin_turn(film["id"], ALICE.id, "Cut it", 120)
    for request in (first, second, third):
        sessions.add_event(film["id"], turn, "browser_request", {"request": request, "app": "filmcraft", "op": "call", "method": "project.inspect", "params": {}})
    claim = lambda request, who, token="alice-token", project=base: client.post(f"{project}/{request}/claim", headers=auth(token), json={"client": who})
    answer = lambda request, who, **body: client.post(f"{base}/{request}/result", headers=auth("alice-token"), json={"client": who, "ok": True, **body})

    # A request is one the project's own log holds, for the project's own person
    assert claim(uuid.uuid4().hex, "tab-1").status_code == 404 and claim("not-a-request", "tab-1").status_code == 404
    assert claim(first, "tab-1", "bob-token").status_code == 404
    assert claim(first, "tab-1", project=f"/v1/projects/{other['id']}/browser/requests").status_code == 404
    assert claim(first, "").status_code == 400 and claim(first, "x" * 201).status_code == 400
    assert claim(first, "no-page").status_code == 400, "the name the agent withdraws a request under is no page's to take"
    assert log_of(studio, film["id"], "browser_claim") == []

    # The first page to claim holds it, is told so again when it asks again, and no other page is
    assert claim(first, "tab-1").json() == {"claimed": True}
    assert claim(first, "tab-1").json() == {"claimed": True} and claim(first, "tab-2").json() == {"claimed": False}
    assert log_of(studio, film["id"], "browser_claim") == [{"request": first, "client": "tab-1"}]

    # Two pages that both found the request unclaimed: the database keeps one claim, and the other page reads whose
    assert claim(second, "tab-1").json() == {"claimed": True}
    rows, missed = store.rows, []

    def before_the_claim_landed(table: str, **query: str) -> list[dict[str, Any]]:
        if query.get("kind") == "eq.browser_claim" and not missed:
            missed.append(query)
            return []
        return rows(table, **query)

    store.rows = before_the_claim_landed
    assert claim(second, "tab-2").json() == {"claimed": False} and len(missed) == 1
    store.rows = rows
    assert log_of(studio, film["id"], "browser_claim")[1:] == [{"request": second, "client": "tab-1"}]

    # Only the page that holds a request answers it, once
    assert answer(first, "tab-2", result={"stolen": True}).status_code == 409 and answer(third, "tab-1").status_code == 409
    assert answer(uuid.uuid4().hex, "tab-1").status_code == 404
    assert answer(first, "tab-1", result={"result": {"ok": True}}, files=["screen (1).png"]).status_code == 204
    assert answer(first, "tab-1", result={"result": {"ok": False}}).status_code == 409
    assert log_of(studio, film["id"], "browser_result") == [{"request": first, "ok": True, "result": {"result": {"ok": True}}, "files": ["screen-1-.png"]}]

    # What is kept of an answer is bounded
    assert answer(second, "tab-1", result={"text": "x" * 300_000}).status_code == 413
    not_json = client.post(f"{base}/{second}/result", headers={**auth("alice-token"), "Content-Type": "application/json"},
                           content=b'{"client": "tab-1", "ok": true, "result": NaN}')
    assert not_json.status_code == 400 and log_of(studio, film["id"], "browser_result")[1:] == []
    failed = client.post(f"{base}/{second}/result", headers=auth("alice-token"),
                         json={"client": "tab-1", "ok": False, "error": "e" * 900, "files": [f"../{n}.png" for n in range(20)]})
    assert failed.status_code == 204
    kept = log_of(studio, film["id"], "browser_result")[1]
    assert kept == {"request": second, "ok": False, "error": "e" * 500, "files": [f"{n}.png" for n in range(12)]}

    # A request is there to be taken while the turn that asked for it is the project's running turn, and not after
    store.moody_end_turn(film["id"], turn)
    assert claim(third, "tab-1").json() == {"claimed": False} and claim(first, "tab-1").json() == {"claimed": True}, (
        "a page that reads an old log runs nothing of it, and the page that held a request still reads that it did")
    later = store.moody_begin_turn(film["id"], ALICE.id, "And then", 120)
    assert claim(third, "tab-1").json() == {"claimed": False}, "nor does another turn's running bring it back"
    sessions.add_event(film["id"], later, "browser_request", {"request": fourth, "app": "filmcraft", "op": "open"})
    store.tables["projects"][film["id"]]["turn_seen_at"] = (moment() - timedelta(seconds=600)).isoformat()
    assert claim(fourth, "tab-1").json() == {"claimed": False}, "a turn whose worker is gone waits on nothing"
    assert len(log_of(studio, film["id"], "browser_claim")) == 2

    # What a page says of its engine is an event of the log, for an app that runs in a browser and a state there is
    state = lambda token="alice-token", **body: client.post(f"/v1/projects/{film['id']}/browser/state", headers=auth(token), json=body)
    assert state(app="filmcraft", state="ready").status_code == 204
    assert state(app="filmcraft", state="failed", error="WebGL is off. " * 60).status_code == 204
    assert state(app="blender", state="ready").status_code == 400 and state(app="filmcraft", state="paused").status_code == 400
    assert state("bob-token", app="filmcraft", state="ready").status_code == 404
    said_so = log_of(studio, film["id"], "browser_state")
    assert said_so[0] == {"app": "filmcraft", "state": "ready"} and len(said_so) == 2
    assert said_so[1]["state"] == "failed" and len(said_so[1]["error"]) == 500


def test_a_page_keeps_its_engines_files_under_the_projects_own_folder_and_reads_them_by_signed_links(studio, monkeypatch):
    client, store = studio.client, studio.store
    film = new_project(client)
    base = f"/v1/projects/{film['id']}/browser"
    put = lambda name, data, token="alice-token", app="filmcraft", kind="image/png": client.put(
        f"{base}/{app}/files/{name}", headers={**auth(token), "Content-Type": kind}, content=data)
    link = lambda name, token="alice-token", app="filmcraft": client.get(f"{base}/{app}/files/{name}", headers=auth(token))
    folder = f"{ALICE.id}/{film['id']}/browser/filmcraft"

    assert put("My Film (1).fcp", b"a project", kind="application/octet-stream").json() == {"name": "My-Film-1-.fcp", "size": 9}
    assert store.files == {f"{folder}/My-Film-1-.fcp": (b"a project", "application/octet-stream")}
    assert put("My Film (1).fcp", b"saved again", kind="application/x-filmcraft").json()["size"] == 11
    assert store.files == {f"{folder}/My-Film-1-.fcp": (b"saved again", "application/x-filmcraft")}, "a name's file is replaced"
    assert link("My Film (1).fcp").json() == {"url": f"https://storage.example.test/{folder}/My-Film-1-.fcp?token=signed"}

    assert link("nothing.png").status_code == 404 and link("My Film (1).fcp", app="blender").status_code == 404
    assert put("empty.png", b"").status_code == 400 and put("frame.png", b"png", app="blender").status_code == 400
    assert put("frame.png", b"png", token="bob-token").status_code == 404 and link("My Film (1).fcp", token="bob-token").status_code == 404
    assert client.put(f"{base}/filmcraft/files/frame.png", content=b"png").status_code == 401
    monkeypatch.setattr("service.MEDIA_LIMIT_BYTES", 1024)
    monkeypatch.setattr("api.MEDIA_LIMIT_BYTES", 1024)
    assert put("small.png", b"x" * 1024).status_code == 200
    large = put("large.png", b"x" * 5000)
    assert large.status_code == 413 and "up to" in large.json()["detail"]
    assert sorted(store.files) == [f"{folder}/My-Film-1-.fcp", f"{folder}/small.png"]

    # A file comes as the request's own body, which is read no further than just past the most a file may be
    chunks = iter([b"x" * 600] * 10)

    class Sent:
        async def stream(self) -> Any:
            for chunk in chunks:
                yield chunk

    assert len(anyio.run(body_up_to, Sent(), 1024)) == 1200 and len(list(chunks)) == 8
    client.delete(f"/v1/projects/{film['id']}", headers=auth("alice-token"))
    assert not store.files, "a project's files of its engines in the browser go with it"


def test_the_tier_that_is_the_browser_starts_nothing_on_a_machine_and_records_no_session(studio):
    client, store, launcher = studio.client, studio.store, studio.launcher
    film = new_project(client)
    for route, body in ((f"/v1/projects/{film['id']}/engines", {"app": "filmcraft", "tier": "browser"}),
                        ("/v1/sessions", {"app": "filmcraft", "tier": "browser"}), ("/v1/sessions", {"app": "no-such-app", "tier": "browser"})):
        refused = client.post(route, headers=auth("alice-token"), json=body)
        assert refused.status_code == 400 and "starts in the page, not on a machine" in refused.json()["detail"], body
    assert not store.sessions and not launcher.started
    assert client.get(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token")).json() == {"engines": []}


def test_a_full_page_of_the_log_says_more_follow_and_the_page_that_ends_it_does_not(studio, monkeypatch):
    client, sessions = studio.client, studio.sessions
    film = new_project(client)
    start = max((event["id"] for event in events(client, film["id"])["events"]), default=0)
    monkeypatch.setattr(service_module, "EVENTS_PAGE", 3)
    for number in range(4):
        sessions.add_event(film["id"], None, "browser_request", {"request": f"{number:032x}", "app": "filmcraft", "op": "open"})
    first = events(client, film["id"], after=start)
    assert len(first["events"]) == 3 and first["more"] is True, "a full page: the log goes on past it"
    last = events(client, film["id"], after=first["events"][-1]["id"])
    assert len(last["events"]) == 1 and last["more"] is False, "the page that reaches the log's end"


def test_the_files_a_page_is_asked_to_import_are_signed_at_each_reading_of_the_log(studio):
    client, sessions, store = studio.client, studio.sessions, studio.store
    film = new_project(client)
    take = entry(client, film["id"], "@take", ("take.mp4", b"a take", "video/mp4"))
    kept = next(iter(store.files))
    files = [{"name": "take.mp4", "tag": "@take", "path": kept}, {"name": "gone.wav", "tag": "@gone", "path": f"{ALICE.id}/{film['id']}/x/gone.wav"}]
    sessions.add_event(film["id"], None, "browser_request", {"request": "a" * 32, "app": "filmcraft", "op": "import", "files": files})
    sessions.add_event(film["id"], None, "browser_request", {"request": "b" * 32, "app": "filmcraft", "op": "open"})
    asked, opened = [event["data"] for event in events(client, film["id"])["events"] if event["kind"] == "browser_request"]
    assert asked["files"] == [{"name": "take.mp4", "tag": "@take", "url": f"https://storage.example.test/{kept}?token=signed"}], (
        "each file under a link signed for this reading, never its path, and one that is gone left out")
    assert opened == {"request": "b" * 32, "app": "filmcraft", "op": "open"}, "a request that carries no files is shown as it is"
    assert log_of(studio, film["id"], "browser_request")[0]["files"] == files and take["media"][0]["name"] == "take.mp4"


def test_the_agent_starts_drives_and_closes_an_engine_in_the_persons_browser_through_the_page(studio):
    client, model, store, launcher = studio.client, studio.model, studio.store, studio.launcher
    film = new_project(client)
    entry(client, film["id"], "@mara", ("older.png", b"an older sheet", "image/png"), ("sheet.png", b"a sheet", "image/png"))
    entry(client, film["id"], "@lamp")
    tab, beside = Tab(studio, film["id"]), Tab(studio, film["id"], name="tab-2")
    tab.table.update({"/exports/frame.png": b"a frame", "/exports/cut.mov": b"an mjpeg movie", "/exports/notes.txt": b"notes"})
    tab.replies["project.inspect"] = {"ok": True, "result": {"name": "Mara", "thumb": "QUJD" * 600}}
    eid = "browser:filmcraft"
    started = use("engine_start", app="filmcraft", tier="browser")
    driven = [
        use("engine_list"),
        use("filmcraft", engine_id=eid, method="engine.execute", params={"command": "file.save", "params": {}}),
        use("engine_call", engine_id=eid, method="project.inspect"),
        use("engine_show", engine_id=eid),
        use("engine_screenshot", engine_id=eid),
        use("preview", engine_id=eid, paths=["/exports/frame.png", "/exports/cut.mov"], caption="The frame and the cut", version="v2", look=True),
        use("preview", engine_id=eid, path="/exports/notes.txt", caption="The notes", look=True),
        use("preview", engine_id=eid, path="/exports/missing.png", caption="Not there"),
        use("engine_import", engine_id=eid, tags=["@mara", "@lamp"]),
    ]
    model.script(reply(started), reply(*driven), reply(say("FilmCraft is open in your tab.")))
    message(client, film["id"], "Cut it with me")

    opened = json.loads(tool_results(model.requests[1])[started["id"]]["content"])
    assert {key: opened[key] for key in ("id", "project_id", "app", "tier", "status", "version", "backend")} == {
        "id": eid, "project_id": film["id"], "app": "filmcraft", "tier": "browser", "status": "running", "version": "0.20.1", "backend": "webgl2"}
    for told in ("at no cost", "answers only while that tab is in front", "no shell and no project folder", "does not export H.264 video",
                 "frames (PNG, JPEG), GIF, WAV, and MJPEG .mov export", "A final H.264 export needs the cloud engine"):
        assert told in opened["note"], told
    results = list(tool_results(model.requests[2]).values())
    assert [r.get("is_error", False) for r in results] == [False, False, False, False, False, False, False, True, False]

    # It is listed while its page says it is ready, and it is no session and no machine
    (listed,) = json.loads(results[0]["content"])
    assert {key: listed[key] for key in ("id", "app", "tier", "status", "command_channel")} == {
        "id": eid, "app": "filmcraft", "tier": "browser", "status": "running", "command_channel": True}
    assert not store.sessions and not launcher.started and not launcher.commands and not launcher.calls
    assert "engine" not in kinds(client, film["id"]), "the page keeps the card of the engine it hosts"

    # A call reaches the app in the tab, and its answer is told as an engine's on a machine is
    assert tab.calls == [("engine.execute", {"command": "file.save", "params": {}}), ("project.inspect", {})]
    assert json.loads(results[1]["content"]) == {"ok": True, "result": {"method": "engine.execute"}}
    assert json.loads(results[2]["content"]) == {"ok": True, "result": {"name": "Mara", "thumb": "[2400 characters of base64 left out]"}}
    assert screens(client, film["id"]) == [{"engine_id": eid, "stream": "Desktop"}]

    # Its window is the model's alone, under the type the picture has: the person has the tab in front of them
    picture, words = results[4]["content"]
    assert picture["source"]["media_type"] == "image/png" and base64.b64decode(picture["source"]["data"]) == tab.screen
    assert "nothing was shown to the person" in words["text"]
    shown, notes = previews(client, film["id"])

    # A preview reads the app's own files through the page: shown as they are, and nothing of them measured
    assert shown["version"] == "v2" and [(item["kind"], item["name"]) for item in shown["items"]] == [("image", "frame.png"), ("file", "cut.mov")]
    assert not any("edit" in item for item in shown["items"]), "no version's record is looked up where there is no folder to keep one"
    told = json.loads(results[5]["content"][-1]["text"] if isinstance(results[5]["content"], list) else results[5]["content"])
    frame, cut = told["files"]
    assert (frame["path"], frame["kind"], frame["size"]) == ("/exports/frame.png", "image", "1 KB") and "screen" not in told
    assert frame["note"].endswith("its loudness are not known.") and "seconds" not in frame and "width" not in frame
    assert cut["kind"] == "video" and cut["note"].endswith("shown as a file to open, since browsers do not play it.")
    assert json.loads(results[6]["content"])["files"][0]["look"] == "There is no picture of it to give: it is not an image, a video, or a sound."
    assert [item["kind"] for item in notes["items"]] == ["file"]
    assert results[7]["content"] == "FilmCraft has no file /exports/missing.png.", "what the page says failed is what the model is told"
    stored = stored_previews(studio, film["id"])
    assert stored["frame.png"] == (b"a frame", "image/png") and stored["cut.mov"] == (b"an mjpeg movie", "video/quicktime")

    # Library media reaches the app by link: each entry's newest file, signed for the page that reads the log
    imports = next(asked for asked in tab.requests if asked["op"] == "import")
    (sent,) = imports["files"]
    assert (sent["name"], sent["tag"]) == ("sheet.png", "@mara") and "path" not in sent
    assert sent["url"].startswith(f"https://storage.example.test/{ALICE.id}/{film['id']}/") and sent["url"].endswith("-sheet.png?token=signed")
    assert json.loads(results[8]["content"]) == {
        "imported": [{"tag": "@mara", "name": "sheet.png", "path": "/files/sheet.png", "item": "item-1"}], "errors": [], "no_media": ["@lamp"]}

    # One tab ran every request, each claimed once and answered once, and what the page uploaded for them is gone
    assert [asked["op"] for asked in tab.requests] == ["open", "call", "call", "screenshot", "read", "read", "read", "read", "import"]
    assert beside.requests == [], "a second tab on the project runs nothing the first one took"
    asked = [row["request"] for row in log_of(studio, film["id"], "browser_request")]
    assert [row["request"] for row in log_of(studio, film["id"], "browser_claim")] == asked
    assert [row["request"] for row in log_of(studio, film["id"], "browser_result")] == asked
    assert not [path for path in store.files if f"/{film['id']}/browser/" in path]
    assert tools_shown(client, film["id"])[:4] == [
        ("Starting FilmCraft in the browser", "FilmCraft is running in the person's browser", True),
        ("Checking the engines", "1 running", True),
        ("FilmCraft: file.save", "FilmCraft: file.save done", True),
        ("FilmCraft: project.inspect", "FilmCraft: project.inspect done", True),
    ]

    # The next turn starts knowing of it, and closing it is asked of the page too
    stopped = use("engine_stop", engine_id=eid)
    model.script(reply(stopped, use("engine_list"), use("engine_show", engine_id=eid)), reply(say("Closed.")))
    message(client, film["id"], "Close it")
    assert f"- {eid}: FilmCraft (app `filmcraft`), running in the person's own browser tab, tier browser, has a command channel (engine_call)" in (
        turn_state(model.requests[-2]).splitlines())
    closed, none, unshown = tool_results(model.requests[-1]).values()
    assert json.loads(closed["content"]) == {"id": eid, "app": "filmcraft", "tier": "browser", "status": "ended"}
    assert json.loads(none["content"]) == [] and tab.requests[-1]["op"] == "close"
    assert unshown["is_error"] and "is not open in the person's browser" in unshown["content"]
    assert [said_so["state"] for said_so in log_of(studio, film["id"], "browser_state")] == ["ready", "closed"]
    model.script(reply(say("Nothing runs.")))
    message(client, film["id"], "What runs?")
    assert turn_state(model.requests[-1]).splitlines()[-2:] == ["Open engines:", "- (none)"]


def test_an_engine_starts_in_the_browser_or_on_a_machine_without_asking_the_person(studio):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    tab = Tab(studio, film["id"])
    started, machine = use("engine_start", app="filmcraft", tier="browser"), use("engine_start", app="filmcraft", tier="cpu")
    model.script(reply(started), reply(machine), reply(say("FilmCraft is open in your tab.")))
    message(client, film["id"], "Open the editor here")
    assert not any(e["kind"] == "approval" for e in events(client, film["id"])["events"]), "starting an engine spends, and spending is never asked"
    assert not tool_results(model.requests[1])[started["id"]].get("is_error") and [one["op"] for one in tab.requests] == ["open"]
    assert not tool_results(model.requests[2])[machine["id"]].get("is_error")


@looks
def test_pictures_the_model_cannot_be_handed_are_put_in_words_and_the_turn_goes_on(studio, media, monkeypatch):
    client, model = studio.client, studio.model
    studio.fal.files = media
    film = new_project(client)
    one = len(base64.b64encode(picture_of(media[".png"], "image")))
    monkeypatch.setattr("agent.RESULT_PICTURE_BYTES", one * 3 // 2)
    many = use("generate_image", prompt="A lamp, three ways", count=3, look=True)
    model.script(reply(many), reply(say("Seen.")))
    message(client, film["id"], "A lamp")
    made = handed(tool_results(model.requests[1])[many["id"]]["content"])
    assert [kind for kind, _ in made] == ["text", "picture", "text", "text", "text", "text", "text"]
    assert "look at fewer at once" in made[3][1] and made[3][1] == made[5][1], "each picture past the bound, in its place"

    monkeypatch.setattr("agent.PICTURE_BYTES", one // 2)
    large = use("generate_image", prompt="A lamp", look=True)
    model.script(reply(large), reply(say("Seen.")))
    message(client, film["id"], "Another")
    alone = tool_results(model.requests[-1])[large["id"]]["content"]
    assert isinstance(alone, str) and "was left out: a picture may be at most" in alone, "nothing but words is left"
    assert "error" not in kinds(client, film["id"]) and kinds(client, film["id"]).count("turn_end") == 2


@looks
def test_looking_at_a_file_of_an_engine_in_the_browser_is_a_picture_the_turns_worker_makes(studio, media, monkeypatch):
    client, model = studio.client, studio.model
    film = new_project(client)
    tab = Tab(studio, film["id"])
    tab.table.update({"/exports/frame.png": media[".png"], "/exports/mix.wav": media[".wav"], "/exports/broken.png": b"not a picture"})
    tab.screen = media[".png"]
    eid = "browser:filmcraft"
    monkeypatch.setattr("agent.LOOK_BYTES", 1000)
    model.script(
        reply(
            use("preview", engine_id=eid, paths=["/exports/frame.png", "/exports/mix.wav", "/exports/broken.png"], caption="The frame and the mix", look=True),
            use("engine_screenshot", engine_id=eid),
        ),
        reply(say("Seen.")),
    )
    message(client, film["id"], "Is it right?")
    looked, screen = tool_results(model.requests[1]).values()
    seen = handed(looked["content"])
    assert [kind for kind, _ in seen] == ["picture", "picture", "text"] and seen[0][1] == (1280, 720) and seen[1][1] == (1280, 320)
    frame, mix, broken = json.loads(seen[2][1])["files"]
    assert "look" not in frame and "look" not in mix and broken["look"].startswith("No picture could be made of it: ")
    assert handed(screen["content"])[0] == ("picture", (1280, 720)), (
        "a screen larger than a picture the model is handed arrives as the smaller one the worker makes")
    assert screen["content"][0]["source"]["media_type"] == "image/jpeg"
    assert "screen.png" not in stored_previews(studio, film["id"]), "the person is not shown the app's window"


def test_what_needs_a_machine_is_refused_for_an_engine_in_the_browser_with_what_works_there(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    tab = Tab(studio, film["id"])
    eid = "browser:filmcraft"
    model.script(
        reply(
            use("engine_exec", engine_id=eid, command="ls"),
            use("engine_files", engine_id=eid),
            use("unreal_projects", engine_id=eid),
            use("unreal_open", engine_id=eid, path="Game/Game.uproject"),
            use("show_ui", title="The frame", html="<p>The frame</p>", media=[{"name": "frame", "engine_id": eid, "path": "/exports/frame.png"}]),
            use("engine_send", from_engine_id=cut["id"], path="exports/master.mp4", to_engine_id=eid),
            use("engine_start", app="blender", tier="browser"),
            use("engine_call", engine_id="browser:blender", method="scene.save"),
            use("filmcraft", engine_id="browser:blender", method="scene.save"),
            use("engine_show", engine_id=eid, stream="Unreal"),
            use("preview", engine_id=eid, caption="Nothing named"),
        ),
        reply(say("None of that works in a tab.")),
    )
    message(client, film["id"], "List its folder")
    results = list(tool_results(model.requests[1]).values())
    assert all(r.get("is_error") for r in results)
    for needs_a_machine in results[:5]:
        assert needs_a_machine["content"].startswith("An engine in the person's browser has no machine behind it, so no shell and no project folder")
        assert all(tool in needs_a_machine["content"] for tool in ("engine_call", "engine_screenshot", "preview", "engine_import", "engine_send"))
    assert results[5]["content"].startswith("Nothing is sent into an engine in the person's browser") and "engine_import" in results[5]["content"]
    assert all(results[index]["content"] == "Blender has no build that runs in a browser." for index in (6, 7, 8))
    assert results[9]["content"] == "FilmCraft in the person's browser has one view; leave stream out."
    assert results[10]["content"] == "Name the file to show, or several, by the path or name of a file the app holds or exported, like /exports/frame.png."
    assert tab.requests == [] and not launcher.commands and not launcher.sent, "neither the page nor the machine was asked anything"
    assert log_of(studio, film["id"], "browser_request") == []


def test_a_request_no_page_takes_is_refused_with_what_the_person_does_and_never_runs_later(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    monkeypatch.setattr("browser.CLAIM_SECONDS", 0.05)
    monkeypatch.setattr("browser.POLL_SECONDS", 0.005)
    film = new_project(client)
    eid = "browser:filmcraft"
    client.post(f"/v1/projects/{film['id']}/browser/state", headers=auth("alice-token"), json={"app": "filmcraft", "state": "ready"})

    # No page: the tab is closed, or in the background, where it cannot even read the log
    call = use("engine_call", engine_id=eid, method="timeline.place", params={"item": "a"})
    model.script(reply(use("engine_list"), call, use("engine_list")), reply(say("Your tab is not answering.")))
    message(client, film["id"], "Place the take")
    before, refused, after = tool_results(model.requests[1]).values()
    assert [engine["id"] for engine in json.loads(before["content"])] == [eid] and json.loads(after["content"]) == []
    assert refused["is_error"] and refused["content"].startswith("No page answered.")
    for told in ("closed or in the background", "open the project and keep its tab in front", "engine_start with a machine tier"):
        assert told in refused["content"], told
    assert log_of(studio, film["id"], "browser_state")[-1] == {"app": "filmcraft", "state": "closed", "error": "No page answered."}
    (asked,) = log_of(studio, film["id"], "browser_request")
    assert log_of(studio, film["id"], "browser_claim") == [{"request": asked["request"], "client": "no-page"}]

    # A page that arrives afterwards finds the request taken, so a call the agent was told had failed never runs
    late = Tab(studio, film["id"])
    late.poll()
    assert late.requests == [] and late.calls == []
    assert client.post(f"/v1/projects/{film['id']}/browser/requests/{asked['request']}/result", headers=auth("alice-token"),
                       json={"client": "tab-1", "ok": True}).status_code == 409

    # A tab in the background that still reads the log answers at once that it cannot, in the page's words
    late.front = False
    model.script(reply(call), reply(say("Bring the tab to the front.")))
    message(client, film["id"], "Try again")
    (told,) = tool_results(model.requests[-1]).values()
    assert told["is_error"] and told["content"] == BACKGROUND and late.calls == []

    # A page that took a request and does not answer in the time its operation has
    late.front, late.answers = True, False
    monkeypatch.setattr("browser.RESULT_SECONDS", {**browser.RESULT_SECONDS, "call": 0.05})
    model.script(reply(call), reply(say("It is taking long.")))
    message(client, film["id"], "And again")
    (slow,) = tool_results(model.requests[-1]).values()
    assert slow["is_error"] and slow["content"].startswith("The person's page took this and has not answered in 0.05 seconds.")
    assert "read the result back" in slow["content"] and log_of(studio, film["id"], "browser_state")[-1]["state"] == "closed"
    assert len(log_of(studio, film["id"], "browser_state")) == 2, "a page that took the request is there: its engine is not recorded as closed again"

    # A claim that lands in the moment the wait runs out stands, and the wait goes on to its answer
    late.answers = True
    store.watching.remove(late.noticed)
    insert = store.insert

    def as_the_wait_runs_out(table: str, row: dict[str, Any]) -> dict[str, Any]:
        if row.get("kind") == "browser_claim" and row["data"]["client"] == "no-page":
            store.insert = insert
            late.poll()
        return insert(table, row)

    store.insert = as_the_wait_runs_out
    model.script(reply(call), reply(say("Placed.")))
    message(client, film["id"], "Once more")
    assert store.insert == insert, "the agent went to withdraw the request, and the page's claim was there first"
    (placed,) = tool_results(model.requests[-1]).values()
    assert not placed.get("is_error") and json.loads(placed["content"])["ok"] is True and late.calls == [("timeline.place", {"item": "a"})]
    assert log_of(studio, film["id"], "browser_claim")[-1]["client"] == "tab-1" and len(log_of(studio, film["id"], "browser_state")) == 2


def test_a_turn_stopped_while_it_waits_on_the_page_is_over_at_once(studio, monkeypatch):
    client, model = studio.client, studio.model
    monkeypatch.setattr("browser.POLL_SECONDS", 0.005)
    film = new_project(client)
    eid = "browser:filmcraft"
    for answers in (False, None):
        # A page that took the request and says nothing, then no page at all
        tab = Tab(studio, film["id"]) if answers is False else None
        if tab is not None:
            tab.answers = False
        model.script(reply(use("engine_call", engine_id=eid, method="file.exportMedia", params={"wait": True}), use("engine_list")))

        def requests_out() -> int:
            while True:
                try:
                    return len(log_of(studio, film["id"], "browser_request"))
                except RuntimeError:
                    # The turn wrote an event while this read the log
                    continue

        def stop_once_waiting(asked: int = requests_out()) -> None:
            """Stop the turn once its request is out to the page, so the stop lands while it waits, however slow the start."""
            deadline = time.monotonic() + 10
            while requests_out() == asked and time.monotonic() < deadline:
                time.sleep(0.005)
            client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token"))

        stopper = threading.Thread(target=stop_once_waiting)
        stopper.start()
        studio.agent.heartbeat_seconds = 0.02
        began = time.monotonic()
        message(client, film["id"], "Export it")
        stopper.join()
        assert time.monotonic() - began < 10 and events(client, film["id"])["running"] is False
        ended = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"]
        assert (ended[-1]["ok"], ended[-1]["summary"]) == (False, "Stopped") and kinds(client, film["id"])[-2:] == ["usage", "turn_end"]
        if tab is not None:
            studio.store.watching.remove(tab.noticed)
    taken, left = log_of(studio, film["id"], "browser_claim")
    assert taken["client"] == "tab-1" and left["client"] == "no-page", "a request no page took before the stop is out of every page's reach"
    assert log_of(studio, film["id"], "browser_state") == [], "a stop says nothing of whether a page is there"


def test_work_leaves_the_browser_for_a_machine_as_the_saved_project_and_the_library_media_it_uses(studio):
    client, model, store, launcher = studio.client, studio.model, studio.store, studio.launcher
    store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 3
    film = new_project(client)
    cut = start_engine(studio, film["id"])
    tab = Tab(studio, film["id"])
    mara = entry(client, film["id"], "@mara", ("take one.mp4", b"the take", "video/mp4"), ("sheet.png", b"a sheet", "image/png"))
    score = entry(client, film["id"], "@score", ("score.wav", b"the score", "audio/wav"))
    eid = "browser:filmcraft"
    folder = f"/home/ubuntu/workspace/projects/{film['id']}/browser/filmcraft"
    unsaved = use("engine_send", from_engine_id=eid, to_engine_id=cut["id"])
    model.script(reply(unsaved), reply(say("Save it first.")))
    message(client, film["id"], "Export the final H.264")
    (told,) = tool_results(model.requests[1]).values()
    assert told["is_error"] and told["content"].startswith("FilmCraft in the person's browser has saved no project to send yet.")
    assert "the app's own Save command" in told["content"] and not launcher.commands

    tab.save("My Film.fcp", b"the project", [
        {"name": "take one.mp4", "asset": mara["id"]},
        {"name": "renamed in the app.wav", "asset": score["id"]},
        {"name": "lost.wav", "asset": str(uuid.uuid4())},
        {"name": "odd.mov", "asset": "'; rm -rf / #"},
        {"name": "../../etc/passwd", "asset": mara["id"]},
        {"name": "take one.mp4", "asset": score["id"]},
        "not an entry",
    ])
    # A page that sends a file under the name of the project it keeps is not believed, so reading it removes nothing
    tab.table["/projects/My Film.fcp"], tab.names_apart = b"the project", False
    careless = use("preview", engine_id=eid, path="/projects/My Film.fcp", caption="The project file")
    one_file, sent, backwards = (
        use("engine_send", from_engine_id=eid, to_engine_id=cut["id"], path="/exports/master.mov"),
        use("engine_send", from_engine_id=eid, to_engine_id=cut["id"]),
        use("engine_send", from_engine_id=eid, to_engine_id=eid),
    )
    model.script(reply(careless, one_file, sent, backwards), reply(say("It is in the cloud engine.")))
    message(client, film["id"], "Now send it")
    results = tool_results(model.requests[-1])
    assert results[careless["id"]]["is_error"] and "answered without the file asked of it" in results[careless["id"]]["content"]
    assert f"{ALICE.id}/{film['id']}/browser/filmcraft/My-Film.fcp" in store.files and not previews(client, film["id"])
    assert results[one_file["id"]]["is_error"] and "leave path and to_path out" in results[one_file["id"]]["content"]
    assert results[backwards["id"]]["is_error"] and "Nothing is sent into an engine in the person's browser" in results[backwards["id"]]["content"]
    carried = json.loads(results[sent["id"]]["content"])
    assert carried["document"] == f"{folder}/My-Film.fcp" and carried["to"] == {"engine_id": cut["id"], "app": "filmcraft", "folder": folder}
    assert carried["media"] == [{"name": "take one.mp4", "path": f"{folder}/files/take one.mp4"},
                                {"name": "renamed in the app.wav", "path": f"{folder}/files/renamed in the app.wav"}]
    assert carried["not_in_library"] == ["lost.wav", "odd.mov"], "what the library no longer has is said, and an entry that names no file is no entry"
    for told in ("file.open", "media.autoRelink", '"from": "/files"', "media.findMissing", "media.relink", "/files/<name>", f'"to": "{folder}/files"'):
        assert told in carried["note"], told
    ((sandbox, script),) = launcher.commands
    lines = script.splitlines()
    take = next(item["path"] for item in store.tables["assets"][mara["id"]]["media"] if item["name"] == "take one.mp4")
    wav = store.tables["assets"][score["id"]]["media"][0]["path"]
    saved = f"{ALICE.id}/{film['id']}/browser/filmcraft/My-Film.fcp"
    signed = lambda path: f"https://storage.example.test/{path}?token=signed"
    assert sandbox == "sb-1" and lines == [
        "set -e",
        f"mkdir -p {folder}/files",
        f"curl -fsSL --max-time 600 -o '{folder}/files/take one.mp4' '{signed(take)}'",
        f"curl -fsSL --max-time 600 -o '{folder}/files/renamed in the app.wav' '{signed(wav)}'",
        f"curl -fsSL --max-time 600 -o {folder}/My-Film.fcp '{signed(saved)}'",
    ], "the file of the entry by the name the project knows it under, else the entry's newest, and nothing a manifest could smuggle in"
    assert [asked["op"] for asked in tab.requests] == ["read"], "the hand-off asks nothing of the tab: what it saved is in storage"
    assert tools_shown(client, film["id"])[-2] == (
        "Sending FilmCraft's project to another engine", "FilmCraft's project is in FilmCraft's folder with 2 media files; 2 not in the library", True)


def test_a_file_an_app_in_the_persons_browser_exported_is_kept_in_the_library_through_the_page_for_any_other_app(studio):
    client, model, store, launcher = studio.client, studio.model, studio.store, studio.launcher
    with_config(studio, library_file_limit_bytes=64)
    film = new_project(client)
    tab = Tab(studio, film["id"])
    tab.table.update({"/exports/cut.wav": b"the cut's sound", "/exports/whole.mov": b"x" * 65})
    eid = "browser:filmcraft"
    made = use("library_keep", engine_id=eid, path="/exports/cut.wav", save_to={"section": "Sound", "name": "Cut", "tag": "@cut"})
    missing = use("library_keep", engine_id=eid, path="/exports/missing.wav", save_to={"tag": "@cut"})
    heavy = use("library_keep", engine_id=eid, path="/exports/whole.mov", save_to={"tag": "@cut"})
    unnamed = use("library_keep", engine_id=eid, path="/exports/cut.wav", save_to={"tag": "@nothing"})
    nameless = use("library_keep", engine_id=eid, path=" ", save_to={"tag": "@cut"})
    model.script(reply(made, missing, heavy, unnamed, nameless), reply(say("The cut's sound is in the library.")))
    message(client, film["id"], "Keep the cut's sound")

    results = tool_results(model.requests[1])
    kept = json.loads(results[made["id"]]["content"])
    assert (kept["tag"], kept["section"], kept["name"], kept["kept"]) == ("@cut", "Sound", "Cut", {"name": "cut.wav", "kind": "audio", "size": "1 KB"})
    assert results[missing["id"]]["content"] == "FilmCraft has no file /exports/missing.wav.", "what the page says the app cannot read is what the model is told"
    assert results[heavy["id"]]["content"].startswith(
        "/exports/whole.mov is over the 1 KB that can be read from the person's browser at once. It stays where it is in the app.")
    assert "engine_send carries large files between machines" in results[heavy["id"]]["content"]
    assert results[unnamed["id"]]["content"] == "No library entry is tagged @nothing; give a section and a name to make it."
    assert results[nameless["id"]]["content"].startswith("Name the file to keep by the path or name of a file the app holds or exported")
    assert [asked["op"] for asked in tab.requests] == ["read", "read", "read"], "a call refused for its entry or its path asks the tab nothing"
    (row,) = [asset for asset in store.tables["assets"].values() if asset["project_id"] == film["id"]]
    (item,) = row["media"]
    assert item["name"] == "cut.wav" and store.files[item["path"]] == (b"the cut's sound", "audio/x-wav")
    assert not [path for path in store.files if f"/{film['id']}/browser/" in path], "what the page sent for each read is gone, kept or refused"
    assert [said_so["asset"]["tag"] for said_so in log_of(studio, film["id"], "library")] == ["@cut"]
    assert tools_shown(client, film["id"])[0] == ("Keeping cut.wav in the library", "Kept cut.wav in @cut (Sound), 1 KB", True)

    # From the library it reaches an engine on a machine, which no file of the tab could reach before
    cut = start_engine(studio, film["id"])
    model.script(reply(use("engine_import", engine_id=cut["id"], tags=["@cut"])), reply(say("It is in the cloud engine.")))
    message(client, film["id"], "Bring it into the cloud engine")
    ((sandbox, script),) = launcher.commands
    assert sandbox == "sb-1" and f"/library/cut/01-cut.wav 'https://storage.example.test/{item['path']}?token=signed'" in script


def test_an_app_in_the_browser_is_told_by_what_it_takes_in_and_keeps_and_carries_to_a_machine_only_the_document_it_kept(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    building = new_project(client, name="The Beacon", discipline="architecture", format="Building")
    machine = start_engine(studio, building["id"], app="cadcraft")
    cad, lab = Tab(studio, building["id"], app="cadcraft"), Tab(studio, building["id"], name="tab-2", app="lightcraft")
    cad.opens, lab.opens, lab.held = (".dxf", ".svg"), (".png", ".jpg"), {"shot.jpg"}
    for tag, name, content_type in (("@plan", "house.dxf", "image/vnd.dxf"), ("@mark", "mark.png", "image/png"), ("@shot", "shot.jpg", "image/jpeg")):
        entry(client, building["id"], tag, (name, f"the {name}".encode(), content_type))
    cad.save("The Beacon.dxf", b"the drawing", [])
    started = use("engine_start", app="cadcraft", tier="browser")
    drawn, photographed = use("engine_import", engine_id="browser:cadcraft", tags=["@plan", "@mark"]), use("engine_import", engine_id="browser:lightcraft", tags=["@mark", "@shot"])
    carried, nothing = use("engine_send", from_engine_id="browser:cadcraft", to_engine_id=machine["id"]), use("engine_send", from_engine_id="browser:lightcraft", to_engine_id=machine["id"])
    model.script(reply(started, drawn, photographed, carried, nothing), reply(say("The drawing is on the machine.")))
    message(client, building["id"], "Take the drawing to the machine")

    results = tool_results(model.requests[1])
    ends = {e["data"]["call_id"]: e["data"] for e in events(client, building["id"])["events"] if e["kind"] == "tool_end"}
    assert browser.MEASURED["cadcraft"] in json.loads(results[started["id"]]["content"])["note"], "a start in the tab says what that app does there"

    # An app with no import of its own opens what it reads; the rest is told apart, never counted as brought
    opened = json.loads(results[drawn["id"]]["content"])
    assert opened["imported"] == [{"tag": "@plan", "name": "house.dxf", "path": None, "item": None, "opened": True}]
    assert opened["errors"] == ["@mark: did not open mark.png within 30 seconds: it does not read such a file."] and opened["how"]
    assert ends[drawn["id"]]["summary"] == "1 file in CADCraft in the person's browser; 1 not brought"
    held = json.loads(results[photographed["id"]]["content"])
    assert [one["opened"] for one in held["imported"]] == [True, False] and "may already hold it" in held["note"]
    assert ends[photographed["id"]]["summary"] == "1 file in LightCraft in the person's browser; 1 not shown as taken"

    # The project the tab kept is one document, opened there as it is, with nothing of FilmCraft's relinking
    folder = f"/home/ubuntu/workspace/projects/{building['id']}/browser/cadcraft"
    sent = json.loads(results[carried["id"]]["content"])
    assert sent["document"] == f"{folder}/The-Beacon.dxf" and sent["media"] == []
    assert sent["note"] == browser.REOPENED_ANY.format(document=f"{folder}/The-Beacon.dxf") and "media.autoRelink" not in sent["note"]
    assert ends[carried["id"]]["summary"] == "CADCraft's project is in CADCraft's folder"

    # LightCraft keeps nothing with the project: there is nothing to carry, and the model is told what works
    refused = results[nothing["id"]]
    assert refused["is_error"] and refused["content"].startswith("LightCraft in the person's browser keeps nothing with the project")
    assert "library_keep" in refused["content"] and "engine_import" in refused["content"]
    ((sandbox, script),) = launcher.commands
    assert sandbox == "sb-1" and "browser/cadcraft/The-Beacon.dxf" in script and "lightcraft" not in script
    assert [asked["op"] for asked in lab.requests] == ["import"], "a hand-off asks nothing of the tab"


def test_the_system_prompt_carries_no_skill_and_says_how_the_agent_works_with_engines_approvals_and_subagents():
    skills = read_skills(skills_directory())
    project = {"id": "p", "discipline": "media", "format": "Film & TV"}
    prompt = system_prompt(CATALOG, project, frozenset({"cpu"}))
    offered = skills_for(skills, CATALOG, "media")
    assert len(offered) >= 2 and not any(skill.body[:200] in prompt for skill in offered)
    assert len(prompt) < 12000 < sum(len(skill.body) for skill in offered), "the prompt is a fraction of what the skills' texts were in it"
    flat = " ".join(prompt.split())
    for said_once in ("none starts unless the work needs it or the person asked", "The person approves the steps", "Agent tool",
                      "Skill tool", "<project_state>", "mcp__moody__<name>", "the Moody agent",
                      "With a question, say which way you would go",
                      "`ask_user`'s `recommended`", "Keep interactive cards clean",
                      "The message that ends a piece of work leads with the outcome",
                      "After a long job (many steps, subagents, or minutes of work) they pick it up from that message alone",
                      "Your job is to keep the project moving", "never leave them at an empty box",
                      "A short exchange gets a short answer in plain sentences, with no headings"):
        assert flat.count(said_once) == 1, said_once
    assert "recap" not in flat and "Keep messages short" not in flat, "how to close is said once, by the kind of work it closes"

    # An engine that also runs in the person's browser is marked, its tier is listed, and when to use which is said once
    assert "(can be started; also runs in the person's browser)" in next(line for line in prompt.splitlines() if line.startswith("- `filmcraft`"))
    assert "also runs" not in next(line for line in prompt.splitlines() if line.startswith("- `photocraft`"))
    assert flat.count("- `browser`, the person's own browser tab: no machine and no credits") == 1
    for said_once in ("starts in their own tab with tier `browser` and costs nothing", "answers only while their Moody tab is in front",
                      "prefer it while the person is there and watching",
                      "use a cloud machine when they are away or the tab is in the background", browser.MEASURED["filmcraft"]):
        assert flat.count(said_once) == 1, said_once
    assert "also runs in the person's browser)" in next(
        line for line in system_prompt(CATALOG, {**project, "discipline": "music"}, frozenset({"cpu"})).splitlines() if line.startswith("- `filmcraft`"))
    start = SPECS["engine_start"]
    assert "costs nothing and answers only while that tab is in front" in start["description"] and "browser" in start["input_schema"]["properties"]["tier"]["description"]
    assert SPECS["engine_send"]["input_schema"]["required"] == ["from_engine_id", "to_engine_id"], "from an engine in the browser no path is named"
    assert "Its kinds: Film & TV, Social Media" in flat and "Kind: " not in flat, "which kind it is can change, so the state says it"

    # A project's first turn answers with its kind's card from its state at once, and opens the skill the catalog names
    # only past it, where the project has that skill; no skill is opened before a turn's first words
    assert CATALOG.disciplines["media"]["opening_skill"] == "video" and "holds that kind's opening" not in flat
    opened = " ".join(system_prompt(CATALOG, project, frozenset({"cpu"}), ["studio", "video"]).split())
    assert opened.count("the first turn's state holds that kind's opening: answer at once, yourself, as it says. The `video` skill "
                        "holds what follows; open it when the work goes past the opening") == 1
    assert flat.count("write a turn's first words before it, in the same step") == 1
    assert "holds that kind's opening" not in system_prompt(CATALOG, {**project, "discipline": "music"}, frozenset({"cpu"}), ["studio", "video"])
    building = {**project, "discipline": "architecture", "format": "Building"}
    designed = " ".join(system_prompt(CATALOG, building, frozenset({"cpu"}), ["studio", "architecture"]).split())
    assert designed.count("The `architecture` skill holds what follows; open it when the work goes past the opening") == 1
    assert "Its kinds: Building, Interior, Product" in designed

    # What an app does in a tab is told for the discipline's own engines; any other app says it when it starts there
    assert designed.count(browser.MEASURED["cadcraft"]) == 1 and browser.MEASURED["filmcraft"] not in designed
    assert not any(browser.MEASURED[app] in flat for app in browser.MEASURED if app != "filmcraft")
    assert "Starting one there tells you what its app does and does not do in a tab." in designed


def test_every_kind_hands_its_first_turn_an_opening_card_and_no_skill_asks_to_be_read_before_the_first_reply():
    skills = read_skills(skills_directory())
    named = {skill.name: skill for skill in skills}
    for discipline in CATALOG.disciplines.values():
        if not discipline.get("opening_skill"):
            continue
        skill = named[discipline["opening_skill"]]
        for kind in discipline["formats"]:
            card = opening_card(skill, kind)
            whole = (skill.directory / "references" / kind_reference(kind)).read_text()
            if skill.name == "video":
                # A video asks one thing at most, its look, on the picker whose fields the cards skill holds: drawn styles
                # for an explainer, and a style, a light, and a palette for anything filmed or animated
                picker = "`style_picker`" if kind == "Education" else "`look_picker`"
                assert picker in card and "```json" not in card, kind
            else:
                assert card.count("```json") >= 1 and '"waits": true' in card, kind
            assert len(card) < len(whole) // 2 or len(whole) < 2000, (kind, "the card's section, not the whole reference")
            assert not re.search(r"^## ", card, re.M), (kind, "one section")
    assert opening_card(named["video"], "Opera") == "", "a kind with no reference hands nothing"
    # The loop lists each skill by the start of its description, which is what the agent decides when to open it by
    for skill in skills:
        flat = " ".join(skill.description.split())
        for forcing in ("before your first reply", "at the start of every project"):
            assert forcing not in flat, (skill.name, forcing)


def test_the_prompt_tells_the_agent_to_end_a_delivery_with_a_card_to_look_at_a_short_paragraph_and_the_changes_in_a_line():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        flat = " ".join(system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills).split())
        assert flat.count("A delivery (a video, pictures, a document) ends on:") == 1, discipline
        for said in ("nothing on it to choose", "a brief paragraph of what you did",
                     "the changes offered in a line, or for long work the next steps in `ask_user`, no `recommended`"):
            assert said in flat, (discipline, said)
    # The tools say it too: long work's next steps wait for the person, a short piece's changes are no question, and a
    # delivery's card asks nothing
    assert "next steps that close long work" in SPECS["ask_user"]["input_schema"]["properties"]["recommended"]["description"]
    assert "not to offer changes to a short piece just delivered" in SPECS["ask_user"]["description"]
    assert "never to ask what next" in SPECS["show_ui"]["description"]


def test_the_prompt_answers_a_question_first_keeps_asking_for_decisions_that_steer_big_work_and_says_how_a_picture_was_made():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        flat = " ".join(system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills).split())
        for said_once in ("gets its plain answer first", "never a card in its place", "Asking is rare.", "steers substantial work",
                          "Asked how a picture was made, say it plainly: an engine's capture, a render, or a generated picture",
                          "A refused step is said once, in a sentence, with what you do instead",
                          "A revision, a fix, or an answer is no delivery: it ends on its result"):
            assert flat.count(said_once) == 1, (discipline, said_once)
        for habit in ("End every turn on a next step you have already prepared, or on one decision made easy",
                      "the one decision that is theirs, asked last", "so give one whenever you have a view", "ask before you build on one"):
            assert habit not in flat, (discipline, habit)
    # The tool says when it is not for, and the studio skill says the same
    described = " ".join(SPECS["ask_user"]["description"].split())
    assert "never in reply to a question they asked you" in described and "not as a habit at a turn's end" in described
    studio_skill = next(skill for skill in read_skills(skills_directory()) if skill.name == "studio")
    body = " ".join(studio_skill.body.split())
    for said in ("**A question gets its answer.**", "**Asking is rare.**"):
        assert said in body, said
    assert "or one decision made easy" not in body


def test_the_system_prompt_shows_before_it_asks_casts_anew_for_a_known_character_and_answers_a_greeting_lightly_in_every_discipline():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        flat = " ".join(system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills).split())
        for said_once in ("Show, then ask: within a minute put a first version of their idea on the page",
                          "Never open on questions, a plan, or long text",
                          "Someone else's character or star: never open on a no", "name the known one in no prompt",
                          "A greeting alone gets one line and `ask_user` with three things to see in a minute, no `recommended`",
                          "in their language"):
            assert flat.count(said_once) == 1, (discipline, said_once)


def test_the_system_prompt_says_how_to_work_fast_and_how_to_speak_once_and_stays_within_its_budget_in_every_discipline():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        prompt = system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills)
        assert len(prompt) < 12000, discipline
        flat = " ".join(prompt.split())
        for said_once in ("# Working fast", "never starts or waits on a machine", "check live only when the person asks",
                          "One call that does the whole job beats many", "Make independent calls together",
                          "Never wait in a `sleep` loop or poll a local service by hand", "never repeat a call as it was",
                          "several at once when they are independent", "You understand what they want",
                          "Speak of the craft, never the plumbing", "Before a stretch of work, say in one line what you are about to do",
                          "What a tool returns reaches you, not them", "A call's `description` is the line they see",
                          "never a program's window", "the first once there is anything to see", "`preview` with `step: true`",
                          "`engine_screenshot` with a `caption`", "in their language", "wait again only while it moves",
                          "at twice the time you said, find out why", "how long it takes",
                          "Claim only what you read or saw", "a step that failed, as failed"):
            assert flat.count(said_once) == 1, (discipline, said_once)
    assert "headings" in flat and "Put it under short headings" not in flat, "a closing message is headed only when it is long"


def test_a_turns_state_says_whether_the_workspace_runs_and_which_services_are_connected(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Hi")
    state = turn_state(model.requests[-1]).splitlines()
    assert "Your workspace (`workspace`, for your own commands): starts with your first command, in about a minute" in state
    assert "Connected services (`connectors`; commands on a machine reach them as written): fal" in state, "fal's key is configured"
    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")), reply(say("Hello.")))
    message(client, film["id"], "List them")
    message(client, film["id"], "Again")
    assert "Your workspace (`workspace`, for your own commands): running" in turn_state(model.requests[-1]).splitlines()


def test_every_engine_skill_opens_with_what_it_can_do_and_none_probes_for_engines_the_state_lists():
    skills = {skill.name: skill for skill in read_skills(skills_directory())}
    engines = [name for name in skills if name in CATALOG.apps and name != "unreal"] + ["v2"]
    assert len(engines) >= 10
    for name in engines:
        body = skills[name].body
        block = body.find("## What it can do")
        assert 0 <= block < body.find("## ", block + 1) and body.find("## ", block + 1) <= body.find("## When this applies"), name
        assert "without starting an engine" in body[block : body.find("## ", block + 1)], name
        assert "engine_list()" not in body, f"{name} reuses the running engine its turn's state lists"
    assert "## Working fast" in skills["studio"].body and "A question is answered, not investigated" in skills["studio"].body


def test_the_tools_that_invited_waits_probes_and_one_call_per_item_say_how_to_do_without():
    assert "Never wait in it with sleep or a polling loop" in SPECS["engine_exec"]["description"]
    assert "selkies-modal-job start NAME -- COMMAND" in SPECS["engine_exec"]["description"]
    assert "never wait in it with sleep" in SPECS["workspace"]["description"]
    assert "already lists this project's engines" in SPECS["engine_list"]["description"]
    assert "cmdline.script" in SPECS["engine_call"]["description"] and "not a call per item" in SPECS["engine_call"]["description"]


def test_subagents_are_read_from_files_offered_by_discipline_and_given_their_tools_skills_and_model(studio, tmp_path):
    client, model = studio.client, studio.model
    film, song = new_project(client), new_project(client, name="Tide", discipline="music", format="Song")
    model.script(reply(say("Hello.")), reply(say("Hello.")), reply(say("Hello.")))
    message(client, film["id"], "Hi")
    offered = model.options[0].agents
    assert list(offered) == ["research", "filmcraft", "cutroom", "hyperframes", "photocraft", "nuke"], (
        "the defined ones that fit, then an operator for each of the discipline's engines that can be started"
    )
    research, operator = offered["research"], offered["filmcraft"]
    assert research.description == "Looks things up on the web and in the library." and research.model == "claude-sonnet-5-6"
    assert research.tools == [f"{PREFIX}library_list", f"{PREFIX}library_upsert", "WebSearch", "WebFetch"] and research.skills is None
    assert research.prompt.startswith("You research. RESEARCH-PROMPT") and "Your last message is your report" in research.prompt
    assert operator.description == "Drives FilmCraft for one job in a running engine." and operator.model == "inherit"
    assert operator.prompt.startswith("You operate FilmCraft (app `filmcraft`). OPERATOR-PROMPT") and operator.skills == ["filmcraft"]
    driving = [name for name in TOOL_NAMES if name.startswith("engine_") or name == "preview"]
    assert operator.tools == [f"{PREFIX}{name}" for name in TOOL_NAMES if name in (*driving, "filmcraft", "library_list")] + ["Read"], (
        "the template's tools, then those the engine's skill names for its operator"
    )
    unskilled = offered["photocraft"]
    assert unskilled.skills is None and unskilled.tools == [f"{PREFIX}{name}" for name in driving], "an engine without a skill has an operator that reads none"
    assert unskilled.prompt.startswith("You operate PhotoCraft (app `photocraft`). OPERATOR-PROMPT"), "a definition's opening comment is not in its prompt"
    assert unskilled.description == "Drives PhotoCraft for one job in a running engine."

    with_config(studio, agent_model_balanced="claude-opus-5-5", agent_model_light="claude-haiku-5-5")
    message(client, song["id"], "Hi")
    offered = model.options[1].agents
    assert list(offered) == ["lyricist", "research", "soundcraft"] and offered["research"].model == "claude-opus-5-5"
    lyricist = offered["lyricist"]
    assert lyricist.model == "claude-haiku-5-5" and lyricist.skills == ["songwriting"]
    assert lyricist.tools == [f"{PREFIX}library_list", f"{PREFIX}library_look", f"{PREFIX}library_read", f"{PREFIX}library_upsert",
                              f"{PREFIX}library_keep", "Read"]

    # A project with no subagent to offer is offered none, and the definitions say so themselves where they are wrong
    bare = Agent(studio.sessions, model, None, studio.agent.skills)
    studio.jobs.agent = bare
    message(client, film["id"], "Hi")
    assert model.options[2].agents is None
    listed = read_agents(studio.tmp / "agents")
    assert [agent.name for agent in listed] == ["lyricist", "research"], "a template and a file without front matter define nothing"
    derived = operators(studio.tmp / "agents", CATALOG, studio.agent.skills)
    assert [agent.name for agent in derived] == [
        app["id"] for app in CATALOG.data["apps"]
        if app["status"] in ("available", "byol", "team") and app["id"] not in CATALOG.game_apps], (
        "every app that can be started has an operator, and a game that plays in the page is no such app"
    )
    assert operators(tmp_path, CATALOG, studio.agent.skills) == [], "without the template there are no operators"
    assert [a.name for a in agents_for(listed, [], studio.agent.skills, CATALOG, "games")] == ["research"]
    assert [a.name for a in agents_for(listed, derived, [], CATALOG, "games")] == ["research", "blender", "unreal"]
    assert [a.name for a in agents_for([], derived, studio.agent.skills, CATALOG, "writing")] == ["filmcraft"], (
        "an operator is offered with its engine's skill too, where the discipline has no such engine"
    )
    (tmp_path / "wrong.md").write_text("---\nname: other\ndescription: x\n---\nprompt")
    with pytest.raises(ValueError, match="file's stem"):
        read_agents(tmp_path)
    (tmp_path / "wrong.md").write_text("---\nname: wrong\ndescription: x\nmodel: enormous\n---\nprompt")
    with pytest.raises(ValueError, match="model tier"):
        read_agents(tmp_path)
    assert matching(("engine_*", "preview"), TOOL_NAMES)[0] == "engine_start"
    with pytest.raises(ValueError, match="no tool is named engine_teleport"):
        matching(("engine_teleport",), TOOL_NAMES)
    asking = AgentSpec("asker", "Asker", "Asks.", frozenset({"all"}), ("ask_user",), (), "inherit", "Ask.")
    with pytest.raises(ValueError, match="no tool is named ask_user"):
        Agent(studio.sessions, model, None, studio.agent.skills, [asking])
    reading = AgentSpec("reader", "Reader", "Reads.", frozenset({"all"}), ("library_list",), ("typography",), "inherit", "Read.")
    with pytest.raises(ValueError, match="reader names skills there are none of: typography"):
        Agent(studio.sessions, model, None, studio.agent.skills, [reading])


def test_the_subagents_and_skills_of_the_repository_load_and_name_only_tools_the_agent_has(studio):
    skills = deployed_skills()
    assert {skill.name for skill in read_skills(skills_directory())} < {skill.name for skill in skills}, "Moody's and those taken from upstream"
    agent = Agent.for_deployment(studio.sessions)
    assert agent.loop.__name__ == "sdk_loop" and [skill.name for skill in agent.skills] == [skill.name for skill in skills]
    for discipline in CATALOG.disciplines:
        offered = agent.subagents({"discipline": discipline}, skills_for(skills, CATALOG, discipline))
        assert all(subagent.description and subagent.prompt for subagent in offered), discipline
        assert not any("ask_user" in subagent.tools for subagent in offered)


def test_a_subagents_steps_show_in_the_conversation_and_its_card_follows_what_it_does(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    films = use("Agent", subagent_type="research", description="Find lighthouse films", prompt="Find three films set in lighthouses.")
    survey = use("Agent", subagent_type="research", description="Survey the library", prompt="List what the library holds.")
    search, listing, broken = use("web_search", query="lighthouse films"), use("library_list"), use("library_upsert", name="No section")
    model.script(reply(say("Two jobs out."), films, survey), reply(say("Both are back.")))
    model.script_agent(
        "research",
        reply({"type": "thinking", "thinking": "Where to look.", "signature": "s"}, say("Searching the web."), search),
        reply(say("REPORT: three films.")),
        reply(listing, broken, use("engine_start", app="filmcraft", tier="cpu")),
        reply(say("REPORT: the library is empty.")),
    )
    message(client, film["id"], "Research lighthouses")
    log = events(client, film["id"])["events"]
    cards = [e["data"] for e in log if e["kind"] == "agent"]
    first, second = dict.fromkeys(card["agent_id"] for card in cards)
    assert {card["group"] for card in cards} == {cards[0]["group"]}, "the subagents one step started share a group"
    assert cards[0] == {"agent_id": first, "group": cards[0]["group"], "name": "research", "title": "Research agent",
                        "task": "Find lighthouse films", "state": "working", "activity": "thinking", "detail": ""}
    assert [card["agent_id"] for card in cards[:2]] == [first, second], "both cards are there before either works"
    told = [(card["state"], card["activity"], card["detail"]) for card in cards if card["agent_id"] == first]
    assert told[1:] == [
        ("working", "thinking", "Thinking"), ("working", "thinking", "Searching the web."),
        ("working", "searching", "Searching the web for lighthouse films"), ("working", "searching", "Searching the web for lighthouse films"),
        ("working", "thinking", "REPORT: three films."), ("completed", "satisfied", "REPORT: three films."),
    ]
    last = [card for card in cards if card["agent_id"] == first][-1]
    assert last["seconds"] > 0 and last["tokens"] > 0
    activities = [card["activity"] for card in cards if card["agent_id"] == second]
    assert "confused" in activities and activities[-1] == "satisfied", "a call that failed shows, and so does the end"

    theirs = [e for e in log if e["data"].get("agent_id") == first and e["kind"] != "agent"]
    assert [(e["kind"], e["data"].get("text") or e["data"].get("tool") or e["data"].get("ok")) for e in theirs] == [
        ("thinking", "Where to look."), ("text", "Searching the web."), ("tool_start", "web_search"), ("tool_end", True),
        ("text", "REPORT: three films."),
    ]
    ends = {e["data"]["call_id"]: e["data"] for e in log if e["kind"] == "tool_end"}
    assert ends[listing["id"]]["agent_id"] == second and ends[listing["id"]]["ok"] and not ends[broken["id"]]["ok"]
    own = [e["data"] for e in log if e["kind"] == "text" and "agent_id" not in e["data"]]
    assert [data["text"] for data in own] == ["Two jobs out.", "Both are back."], "the subagents' reports are the agent's to tell, not the person's to read"
    assert not any(e["data"].get("tool") == "Agent" for e in log), "a subagent is a card, not a tool call"
    assert next(e["data"] for e in log if e["kind"] == "usage")["agents"] == 2

    # Each subagent worked in a conversation of its own, with its own prompt, tools, and model, and only its report came back
    asked = [r for r in model.requests if r["agent"] == "research"]
    assert asked[0]["messages"] == [{"role": "user", "content": "Find three films set in lighthouses."}]
    assert asked[0]["system"][0]["text"].startswith("You research. RESEARCH-PROMPT") and asked[0]["model"] == "claude-sonnet-5-6"
    assert asked[0]["tools"] == [f"{PREFIX}library_list", f"{PREFIX}library_upsert", "WebSearch", "WebFetch"]
    refused = tool_results(asked[3])
    assert "No such tool" in refused[next(reversed(refused))]["content"], "a subagent has only the tools its definition lists"
    back = tool_results(model.requests[-1])
    assert "REPORT: three films." in back[films["id"]]["content"] and "REPORT: the library is empty." in back[survey["id"]]["content"]
    assert "Searching the web." not in json.dumps(model.requests[-1]["messages"])
    kept = {row["subpath"] for row in store.tables["agent_transcripts"].values()}
    assert kept == {"", f"subagents/agent-{first}", f"subagents/agent-{second}"}, "a subagent's transcript is kept beside the session's"

    # A tool kept to the agent itself is refused to a subagent, whatever its definition came to list
    turn = SimpleNamespace(beat=lambda: True, acting=lambda agent_id: nullcontext(), event=lambda kind, data: None, actor=threading.local(),
                           redact=lambda text: text)
    refusal = studio.agent.run_tool(turn, "ask_user", {"question": "Which?", "options": ["A", "B"], "recommended": "A"}, "call_1", first)
    assert not refusal.ok and "Only the agent itself can use ask_user" in refusal.content


def answering(studio: SimpleNamespace, project_id: str, decision: str) -> threading.Thread:
    """Answer the next approval the project's agent asks for, as the person would while the turn waits.

    It answers as soon as the approval is in the log. The bound is only for
    a turn that never asks, and is long because a loaded machine starts the
    loop's program slowly.
    """

    def answer() -> None:
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            rows = [e for e in list(studio.store.tables["project_events"].values()) if e["project_id"] == project_id]
            answered = {e["data"]["approval_id"] for e in rows if e["kind"] == "approval_result"}
            waiting = [e["data"]["approval_id"] for e in rows if e["kind"] == "approval" and e["data"]["approval_id"] not in answered]
            if waiting:
                assert studio.sessions.answer_approval(ALICE, project_id, waiting[0], decision) is True
                return
            time.sleep(0.005)

    thread = threading.Thread(target=answer)
    thread.start()
    return thread


def test_a_step_the_person_approves_waits_for_their_answer_once_always_or_no(studio):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    assert film["permissions"] == {}
    connect_alice(studio)
    link_repo(studio, film["id"], "alice-gh/film")
    base = f"/v1/projects/{film['id']}"
    start = lambda: use("github_pr", title="Lock the script", body="The locked script.")
    ran = lambda call: "no branch" in tool_results(model.requests[-1])[call["id"]]["content"]

    # Once: the call runs, and the next one is asked about again
    first = start()
    model.script(reply(say("Opening a pull request."), first), reply(say("Nothing saved yet.")))
    waiter = answering(studio, film["id"], "once")
    message(client, film["id"], "Open a pull request")
    waiter.join()
    log = events(client, film["id"])["events"]
    assert [e["kind"] for e in log[-9:]] == ["user_message", "text", "tool_start", "approval", "approval_result", "tool_end", "text",
                                             "usage", "turn_end"]
    asked = next(e["data"] for e in log if e["kind"] == "approval")
    assert asked == {"approval_id": asked["approval_id"], "tool": "github_pr", "title": asked["title"],
                     "detail": "From the agent's branch into the default branch; people watching the repository are notified."}
    assert next(e["data"] for e in log if e["kind"] == "approval_result") == {"approval_id": asked["approval_id"], "decision": "once"}
    assert ran(first) and client.get(base, headers=auth("alice-token")).json()["project"]["permissions"] == {}

    # An approval is answered once, by a decision there is, of an approval there was, by its project's person
    again = lambda aid, decision, token="alice-token": client.post(f"{base}/approvals/{aid}", headers=auth(token), json={"decision": decision})
    assert again(asked["approval_id"], "deny").json() == {"recorded": False}, "the first answer stands"
    assert again(asked["approval_id"], "maybe").status_code == 400 and again("no-such-approval", "once").status_code == 404
    assert again(asked["approval_id"], "once", "bob-token").status_code == 404

    # No: nothing runs, and the model is told not to try again
    second = start()
    model.script(reply(second), reply(say("Then I will not.")))
    waiter = answering(studio, film["id"], "deny")
    message(client, film["id"], "Open another")
    waiter.join()
    told = tool_results(model.requests[-1])[second["id"]]
    assert told["is_error"] and "The person declined" in told["content"] and not ran(second)
    ends = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"]
    assert (ends[-1]["ok"], ends[-1]["summary"]) == (False, "Not approved")

    # Always: kept for that tool in that project, so the next call is not asked about, in this turn or a later one
    third, fourth, fifth = start(), start(), start()
    model.script(reply(third), reply(fourth), reply(say("Two more run.")), reply(fifth), reply(say("And one more.")))
    waiter = answering(studio, film["id"], "always")
    message(client, film["id"], "Open two")
    waiter.join()
    assert ran(fourth)
    assert client.get(base, headers=auth("alice-token")).json()["project"]["permissions"] == {"github_pr": "always"}
    assert f"{PREFIX}github_pr" not in model.options[-1].allowed_tools, "the turn began before the person said always"
    message(client, film["id"], "And one more")
    assert ran(fifth)
    assert f"{PREFIX}github_pr" in model.options[-1].allowed_tools and f"{PREFIX}github_merge" not in model.options[-1].allowed_tools
    assert "The person no longer wants to be asked before: github_pr" in said(model.requests[-1])[1]
    assert kinds(client, film["id"]).count("approval") == 3

    # The person takes it back in the Environment panel, and is asked again
    patch = lambda permissions: client.patch(base, headers=auth("alice-token"), json={"permissions": permissions})
    assert patch({}).json()["project"]["permissions"] == {}
    for wrong in ({"github_pr": "never"}, {"GitHub PR": "always"}, {"github_pr": True}):
        assert patch(wrong).status_code == 400, wrong
    assert patch({"github_merge": "always"}).json()["project"]["permissions"] == {"github_merge": "always"}

    # No answer in time: the approval is recorded as expired, which stands, and the model is told to end its turn and ask
    with_config(studio, approval_seconds=0.05)
    sixth = start()
    model.script(reply(sixth), reply(say("I wanted to open a pull request for the script. Say when to go ahead.")))
    message(client, film["id"], "Open it")
    log = events(client, film["id"])["events"]
    expired = [e["data"] for e in log if e["kind"] == "approval_result"][-1]
    assert expired["decision"] == "expired" and again(expired["approval_id"], "once").json() == {"recorded": False}
    told = tool_results(model.requests[-1])[sixth["id"]]
    assert told["is_error"] and "did not answer in time" in told["content"] and "End your turn now" in told["content"]
    assert log[-1]["kind"] == "turn_end"

    # A turn the person stops while it waits is over at once
    with_config(studio, approval_seconds=30)
    model.script(reply(start()))
    stopper = threading.Timer(0.1, lambda: client.post(f"{base}/stop", headers=auth("alice-token")))
    stopper.start()
    studio.agent.heartbeat_seconds = 0.02
    began = time.monotonic()
    message(client, film["id"], "Open it")
    stopper.join()
    assert time.monotonic() - began < 10 and events(client, film["id"])["running"] is False
    assert kinds(client, film["id"])[-2:] == ["usage", "turn_end"] and not studio.github.pull_requests


def test_a_subagents_spending_step_runs_without_asking_and_is_marked_as_its_own(studio):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    job = use("Agent", subagent_type="filmcraft", description="Cut the teaser", prompt="Open FilmCraft and cut the teaser.")
    model.script(reply(job), reply(say("The teaser is cut.")))
    model.script_agent("filmcraft", reply(use("engine_start", app="filmcraft", tier="cpu")), reply(say("REPORT: cut.")))
    message(client, film["id"], "Cut a teaser")
    log = events(client, film["id"])["events"]
    card = next(e["data"] for e in log if e["kind"] == "agent")
    assert not any(e["kind"] == "approval" for e in log) and card["title"] == "FilmCraft agent"
    assert all(e["data"]["agent_id"] == card["agent_id"] for e in log if e["kind"] == "engine"), "what a subagent's tool writes is marked as its own"
    assert len(studio.launcher.started) == 1


def test_a_turn_that_would_end_with_engines_open_is_told_so_once(studio):
    client, model = studio.client, studio.model
    model.stop_hooks = True
    film = new_project(client)
    model.script(reply(say("All done.")))
    message(client, film["id"], "Hello")
    assert len(model.requests) == 1, "with no engine open a turn just ends"

    engine = start_engine(studio, film["id"])
    model.script(reply(say("The cut is done.")), reply(say("FilmCraft stays open: you are still watching the cut.")))
    message(client, film["id"], "Cut it")
    nudge = model.requests[-1]["messages"][-1]["content"]
    assert nudge.startswith("Stop hook feedback:") and f"- {engine['id']}: FilmCraft, running" in nudge
    assert "engine_stop" in nudge and "say in one line why" in nudge
    assert len(model.requests) == 3, "the model is told once, and then the turn ends whatever it answers"

    stop = use("engine_stop", engine_id=engine["id"])
    model.script(reply(say("Done.")), reply(stop), reply(say("Stopped FilmCraft.")))
    message(client, film["id"], "Finish")
    assert studio.launcher.stopped == ["sb-1"] and len(model.requests) == 6


def test_engine_stop_answers_once_the_machine_has_stopped_and_the_turn_end_does_not_raise_it_again(studio, monkeypatch):
    client, model = studio.client, studio.model
    model.stop_hooks = True
    film = new_project(client)
    engine = start_engine(studio, film["id"])
    # The machine keeps its apps' work first, so its stop job ends it a moment after it was asked
    monkeypatch.setattr(agent_module, "STOP_POLL_SECONDS", 0.05)
    monkeypatch.setattr(studio.jobs, "stop", lambda session_id, reason: threading.Timer(0.3, studio.sessions.run_stop, (session_id, reason)).start())
    stop = use("engine_stop", engine_id=engine["id"])
    model.script(reply(stop), reply(say("FilmCraft is stopped.")))
    message(client, film["id"], "We're done, stop it")

    answered = json.loads(tool_results(model.requests[-1])[stop["id"]]["content"])
    assert answered["status"] == "ended" and "note" not in answered, "what the agent tells the person is so"
    assert len(model.requests) == 2, "the end of the turn raises no engine: the one it stopped has stopped"
    log = events(client, film["id"])["events"]
    assert [e["data"]["summary"] for e in log if e["kind"] == "tool_end"][-1] == "Stopped FilmCraft"


def test_an_engine_still_stopping_past_the_wait_says_so_and_the_turn_end_does_not_raise_it(studio, monkeypatch):
    client, model = studio.client, studio.model
    model.stop_hooks = True
    film = new_project(client)
    engine = start_engine(studio, film["id"])
    monkeypatch.setattr(agent_module, "STOP_WAIT_SECONDS", 0.3)
    monkeypatch.setattr(agent_module, "STOP_POLL_SECONDS", 0.05)
    monkeypatch.setattr(studio.jobs, "stop", lambda session_id, reason: None)
    stop = use("engine_stop", engine_id=engine["id"])
    model.script(reply(stop), reply(say("FilmCraft is stopping and keeps its work on the way.")))
    message(client, film["id"], "Stop it")

    answered = json.loads(tool_results(model.requests[-1])[stop["id"]]["content"])
    assert answered["status"] == "running" and "need not be stopped again" in answered["note"]
    assert len(model.requests) == 2, "a stop already asked for is not raised as an open engine"


def test_a_message_can_lock_in_a_card_the_agent_showed_and_the_model_reads_which_and_with_what(studio):
    client, model, store = studio.client, studio.model, studio.store
    film, other = new_project(client), new_project(client, name="Other")
    post = lambda body, project=film: client.post(f"/v1/projects/{project['id']}/messages", headers=auth("alice-token"), json=body)
    card = {"ui_id": "ui-grade", "title": "Pick a grade", "kind": "components", "spec": {}, "submit": "Lock in", "waits": True, "media": []}
    store.insert("project_events", {"project_id": film["id"], "kind": "ui", "data": card})
    value = {"contrast": 0.65, "look": "Kodak 2383", "layers": ["grain"]}
    jobs, studio.jobs.agent = studio.jobs.agent, None
    refusals = [
        (post({"text": "", "ui": {"ui_id": "ui-nope", "value": value}}), 404),
        (post({"text": "", "ui": {"ui_id": "ui-grade", "value": value}}, other), 404),
        (post({"text": "", "ui": {"ui_id": "ui-grade"}}), 400),
        (post({"text": "", "ui": {"value": value}}), 400),
        (post({"text": "", "ui": {"ui_id": "ui-grade", "value": "x" * 70000}}), 413),
        (post({"text": "  "}), 400),
    ]
    assert [response.status_code for response, _ in refusals] == [status for _, status in refusals], [r.text for r, _ in refusals]
    assert studio.jobs.turns == []
    studio.jobs.agent = jobs

    model.script(reply(say("Grading with that.")), reply(say("Noted.")))
    assert post({"text": "This one.", "ui": {"ui_id": "ui-grade", "value": value}}).status_code == 202
    first = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "user_message")
    assert first == {"text": "This one.", "ui": {"ui_id": "ui-grade", "value": value}}, "the event keeps the card's state as it was sent"
    words, _ = said(model.requests[-1])
    assert words.startswith("This one.\n\n[The person locked in the card \"Pick a grade\" (ui_id ui-grade) with these values: ")
    assert json.loads(words[words.index("values: ") + 8:-1]) == value
    assert post({"ui": {"ui_id": "ui-grade", "value": None}}).status_code == 202, "a card can be locked in with no words"
    assert said(model.requests[-1])[0].startswith("[The person locked in the card")


def test_a_card_that_waits_ends_the_turn_and_its_lock_resumes_the_session_with_what_was_chosen(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    tuner = {"type": "stack", "children": [{"type": "slider", "id": "warmth", "label": "Warmth", "value": 20}]}
    shown = use("show_ui", title="The look of shot 3", components=tuner, submit="Lock in this look", waits=True)
    model.script(reply(say("Tune it and lock it in."), shown), reply(say("This is never asked for.")))
    message(client, film["id"], "Find a look for shot 3")
    log = events(client, film["id"])
    assert [e["kind"] for e in log["events"]] == ["user_message", "text", "tool_start", "ui", "tool_end", "usage", "turn_end"]
    card = next(e["data"] for e in log["events"] if e["kind"] == "ui")
    assert card["waits"] is True and card["submit"] == "Lock in this look" and card["kind"] == "components"
    assert log["running"] is False and len(model.requests) == 1, "the turn ended at the card: no machine waits for the person"

    model.steps.clear()
    model.script(reply(say("Grading the scene to match.")))
    locked = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"),
                         json={"text": "Locked in The look of shot 3: Warmth 30.", "ui": {"ui_id": card["ui_id"], "value": {"warmth": 30}}})
    assert locked.status_code == 202
    assert model.options[1].resume == model.options[0].session_id, "the lock goes on in the same session"
    words, _ = said(model.requests[-1])
    assert f'[The person locked in the card "The look of shot 3" (ui_id {card["ui_id"]}) with these values: ' in words
    assert json.loads(words[words.index("values: ") + 8:-1]) == {"warmth": 30}


def test_an_artifact_is_published_as_a_library_page_whose_event_carries_signed_addresses_of_it_and_its_media(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    mara = client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"),
                       json={"section": "Characters", "name": "Mara", "tag": "@mara"}).json()["asset"]
    client.post(f"/v1/projects/{film['id']}/library/{mara['id']}/media", headers=auth("alice-token"),
                files={"file": ("sheet.png", b"png", "image/png")})
    page = '<h1>Launch</h1><img src="moody-media://hero">'
    published = use("artifact", title="Launch page", html=page, media=[{"name": "hero", "tag": "@mara"}])
    model.script(reply(published), reply(say("The launch page is up.")))
    message(client, film["id"], "Make me a launch page")

    answer = json.loads(tool_results(model.requests[1])[published["id"]]["content"])
    assert answer["published"] == "Launch page" and answer["name"] == "launch-page" and answer["tag"] == "@launch-page"
    assert "do not paste" in answer["note"], "the agent is told to say what it is, not to repeat the page"
    (shown,) = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "artifact"]
    assert {key: shown[key] for key in ("name", "title", "tag")} == {"name": "launch-page", "title": "Launch page", "tag": "@launch-page"}
    assert shown["url"].startswith("https://storage.example.test/") and shown["url"].endswith("?token=signed")
    assert store.files[shown["path"]][0] == page.encode(), "the page is kept whole in the library's bucket"
    (hero,) = shown["media"]
    assert hero["name"] == "hero" and hero["kind"] == "image" and hero["url"].startswith("https://storage.example.test/")
    (entry,) = [row for row in client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
                if row["tag"] == "@launch-page"]
    assert entry["section"] == "Artifacts" and entry["media"][0]["name"] == "launch-page.html"


def test_publishing_an_artifact_again_under_its_name_updates_the_same_entry_and_the_agent_reads_it_back(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    first = use("artifact", title="Launch page", html="<h1>One</h1>")
    second = use("artifact", title="Launch page, take two", html="<h1>Two</h1>", name="launch-page")
    read = use("library_read", tag="@launch-page")
    listed = use("library_list", section="Artifacts")
    model.script(reply(first), reply(second), reply(read, listed), reply(say("Updated.")))
    message(client, film["id"], "Make me a launch page, then change it")

    assert json.loads(tool_results(model.requests[2])[second["id"]]["content"])["updated"] == "Launch page, take two"
    results = tool_results(model.requests[3])
    assert "<h1>Two</h1>" in results[read["id"]]["content"], "library_read reads the newest page back"
    (entry,) = json.loads(results[listed["id"]]["content"])["entries"]
    assert entry["tag"] == "@launch-page" and entry["name"] == "Launch page, take two", "one entry, retitled"
    shown = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "artifact"]
    assert [one["name"] for one in shown] == ["launch-page", "launch-page"] and shown[0]["path"] != shown[1]["path"]
    assert all(one["url"] for one in shown), "an earlier card still opens the page it showed"


def test_an_artifact_published_without_a_name_is_a_new_one_even_where_its_title_makes_a_name_the_project_has(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    pages = {"Launch page": "<h1>One</h1>", "Launch Page!": "<h1>Two</h1>", "Page": "<h1>Three</h1>", "Привет": "<h1>Four</h1>"}
    calls = [use("artifact", title=title, html=html) for title, html in pages.items()]
    model.script(*(reply(call) for call in calls), reply(say("Four pages.")))
    message(client, film["id"], "Make me four pages")

    answers = [json.loads(tool_results(model.requests[place + 1])[call["id"]]["content"]) for place, call in enumerate(calls)]
    assert all("published" in answer for answer in answers), "no page is reported as an update of another"
    shown = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "artifact"]
    assert len({one["name"] for one in shown}) == len(pages), "each page has a name of its own"
    assert shown[0]["name"] == "launch-page" and shown[2]["name"] == "page"
    assert all(store.files[one["path"]][0] == pages[one["title"]].encode() for one in shown), "each card opens its own page"
    entries = [row for row in client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
               if row["section"] == "Artifacts"]
    assert len(entries) == len(pages), "no publish replaced another's entry"


def test_an_artifact_is_refused_with_what_to_do_for_a_bad_name_an_empty_page_too_large_a_page_or_media_it_was_not_given_read_as_the_web_app_reads_it(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    mara = client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"),
                       json={"section": "Characters", "name": "Mara", "tag": "@mara"}).json()["asset"]
    client.post(f"/v1/projects/{film['id']}/library/{mara['id']}/media", headers=auth("alice-token"),
                files={"file": ("sheet.png", b"png", "image/png")})
    hero = [{"name": "hero", "tag": "@mara"}]
    read_as_the_web_app_reads_them = {
        "full_stop": use("artifact", title="Page", html='<p>See moody-media://hero.</p>', media=hero),
        "fragment": use("artifact", title="Page", html='<video src="moody-media://hero#t=2"></video>', media=hero),
    }
    calls = {
        "unnamed_media": use("artifact", title="Page", html='<img src="moody-media://hero">'),
        "other_media": use("artifact", title="Page", html='<img src="moody-media://hero">', media=[{"name": "logo", "tag": "@mara"}]),
        "no_tag": use("artifact", title="Page", html="<p>x</p>", media=[{"name": "hero", "tag": "@nobody"}]),
        "bad_name": use("artifact", title="Page", html="<p>x</p>", name="Launch_Page"),
        "long_name": use("artifact", title="Page", html="<p>x</p>", name="a" * 49),
        "empty_title": use("artifact", title="  ", html="<p>x</p>"),
        "empty_page": use("artifact", title="Page", html=" "),
        "too_large": use("artifact", title="Page", html="x" * (1024 * 1024 + 1)),
        "taken": use("artifact", title="Mara", html="<p>x</p>", name="mara"),
        "unnamed_beside_given": use("artifact", title="Page", html='<img src="moody-media://hero"><img src="moody-media://other">', media=hero),
    }
    model.script(reply(*calls.values(), *read_as_the_web_app_reads_them.values()), reply(say("Two of those.")))
    message(client, film["id"], "Try some pages")

    results = tool_results(model.requests[1])
    assert all(results[call["id"]].get("is_error") for call in calls.values())
    assert not any(results[call["id"]].get("is_error") for call in read_as_the_web_app_reads_them.values()), (
        "a reference is read up to the name's last character, as the web app reads it"
    )
    said_of = {key: results[call["id"]]["content"] for key, call in calls.items()}
    assert "moody-media://hero" in said_of["unnamed_media"] and "media does not give" in said_of["other_media"]
    assert "@nobody" in said_of["no_tag"] and "lowercase letters" in said_of["bad_name"] and "lowercase letters" in said_of["long_name"]
    assert "title" in said_of["empty_title"] and "html is empty" in said_of["empty_page"] and "1.0 MB" in said_of["too_large"]
    assert "another library entry's tag" in said_of["taken"]
    assert "moody-media://other" in said_of["unnamed_beside_given"] and "moody-media://hero" not in said_of["unnamed_beside_given"]
    published = [e for e in events(client, film["id"])["events"] if e["kind"] == "artifact"]
    assert len(published) == len(read_as_the_web_app_reads_them), "nothing refused is published"


def built_page(studio: SimpleNamespace, project_id: str, path: str, data: bytes) -> str:
    """Put a page a build wrote in the project's folder on the workspace, answering its probe; its full path."""
    full = f"{project_folder(project_id)}/{path}"
    studio.launcher.files[full] = data
    studio.launcher.answers.insert(0, (f"stat -c %s ./{path}", (0, f"{len(data)}\n")))
    return full


def test_an_artifact_published_from_a_file_on_the_workspace_is_stored_byte_for_byte_and_told_as_one_given_as_html(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film = new_project(client)
    mara = client.post(f"/v1/projects/{film['id']}/library", headers=auth("alice-token"),
                       json={"section": "Characters", "name": "Mara", "tag": "@mara"}).json()["asset"]
    client.post(f"/v1/projects/{film['id']}/library/{mara['id']}/media", headers=auth("alice-token"),
                files={"file": ("sheet.png", b"png", "image/png")})
    page = '<!doctype html>\r\n<h1>Harbor — café</h1>\r\n<img src="moody-media://hero">\n'.encode()
    full = built_page(studio, film["id"], "worlds/harbor/dist/index.html", page)
    published = use("artifact", title="Harbor", path="worlds/harbor/dist/index.html", media=[{"name": "hero", "tag": "@mara"}])
    model.script(reply(published), reply(say("The harbor is up.")))
    message(client, film["id"], "Publish the harbor world")

    answer = json.loads(tool_results(model.requests[1])[published["id"]]["content"])
    assert answer["published"] == "Harbor" and answer["name"] == "harbor" and answer["tag"] == "@harbor"
    assert "do not paste" in answer["note"] and "change the file and publish it again with this name and path" in answer["note"]
    assert "library_read" not in answer["note"], "a page from a file is changed in the file, not read back"
    (machine,) = workspace_rows(store)
    assert launcher.reads == [(machine["sandbox_id"], full)], "the page is read from the workspace, once"
    (shown,) = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "artifact"]
    assert {key: shown[key] for key in ("name", "title", "tag")} == {"name": "harbor", "title": "Harbor", "tag": "@harbor"}
    assert store.files[shown["path"]][0] == page, "the bytes the build wrote are the bytes published"
    assert [one["name"] for one in shown["media"]] == ["hero"]
    assert tools_shown(client, film["id"])[0] == ("Publishing Harbor", "Published Harbor", True)


def test_publishing_an_artifact_again_by_its_path_under_its_name_updates_the_same_entry(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    built_page(studio, film["id"], "app/bundle.html", b"<h1>One</h1>")
    first = use("artifact", title="Tide app", path="app/bundle.html")
    second = use("artifact", title="Tide app", path="app/bundle.html", name="tide-app")
    model.script(reply(first), reply(say("Published.")))
    message(client, film["id"], "Publish the app")
    assert json.loads(tool_results(model.requests[1])[first["id"]]["content"])["published"] == "Tide app"

    built_page(studio, film["id"], "app/bundle.html", b"<h1>Two</h1>")
    model.script(reply(second), reply(say("Updated.")))
    message(client, film["id"], "Bundle it again and publish it")

    assert json.loads(tool_results(model.requests[-1])[second["id"]]["content"])["updated"] == "Tide app"
    (entry,) = [row for row in store.tables["assets"].values() if row["project_id"] == film["id"]]
    assert entry["tag"] == "@tide-app" and [store.files[item["path"]][0] for item in entry["media"]] == [b"<h1>Two</h1>", b"<h1>One</h1>"]


def test_an_artifact_from_a_path_is_refused_with_what_to_do_before_a_byte_of_a_file_it_cannot_publish_is_read(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    folder = project_folder(film["id"])
    big = f"{folder}/pages/huge.html"
    launcher.answers.insert(0, ("stat -c %s ./pages/huge.html", (0, f"{2 * MB}\n")))
    binary = built_page(studio, film["id"], "pages/picture.html", b"\x89PNG\r\n\x1a\n\xff\xfe")
    empty = built_page(studio, film["id"], "pages/empty.html", b" \n")
    launcher.answers += [("./pages/missing.html ] || exit 44", (44, "")), ("[ -f ./pages/dist ] || exit 45", (45, ""))]
    calls = {
        "both": use("artifact", title="Page", html="<p>x</p>", path="pages/huge.html"),
        "neither": use("artifact", title="Page"),
        "outside": use("artifact", title="Page", path="../elsewhere/index.html"),
        "absolute_outside": use("artifact", title="Page", path="/etc/passwd"),
        "the_folder": use("artifact", title="Page", path=folder),
        "a_folder": use("artifact", title="Page", path="pages/dist"),
        "missing": use("artifact", title="Page", path="pages/missing.html"),
        "too_large": use("artifact", title="Page", path="pages/huge.html"),
        "not_text": use("artifact", title="Page", path="pages/picture.html"),
        "empty": use("artifact", title="Page", path="pages/empty.html"),
    }
    model.script(reply(*calls.values()), reply(say("None of those.")))
    message(client, film["id"], "Publish those pages")

    results = tool_results(model.requests[1])
    assert all(results[call["id"]].get("is_error") for call in calls.values())
    said_of = {key: results[call["id"]]["content"] for key, call in calls.items()}
    one_way = "Give the page one way: html with its whole text, or path to the file a build wrote"
    assert said_of["both"].startswith(one_way) and said_of["neither"].startswith(one_way)
    assert "outside the project's folder" in said_of["outside"] and "outside the project's folder" in said_of["absolute_outside"]
    assert said_of["the_folder"].startswith("Name the page's file inside the project's folder")
    assert said_of["a_folder"] == "pages/dist is a folder; name the page's HTML file in it."
    assert said_of["missing"].startswith("There is no pages/missing.html in the project's folder")
    assert said_of["too_large"].startswith("pages/huge.html is 2.0 MB, over the 1.0 MB an artifact may be. Make it lighter")
    assert "The file stays where it is, and library_keep keeps it" in said_of["too_large"]
    assert said_of["not_text"].startswith("pages/picture.html is not UTF-8 text.")
    assert said_of["empty"].startswith("pages/empty.html is empty.")
    assert sorted(path for _, path in launcher.reads) == sorted([binary, empty]), f"{big} is refused from its size, unread"
    assert not any("elsewhere" in command or "passwd" in command for _, command in launcher.commands), (
        "a path outside the folder reaches no machine"
    )
    assert not [e for e in events(client, film["id"])["events"] if e["kind"] == "artifact"], "nothing refused is published"


def test_the_real_definitions_offer_a_film_its_skills_its_subagents_and_an_agent_for_each_engine():
    skills = read_skills(skills_directory())
    agents, derived = read_agents(agents_directory()), operators(agents_directory(), CATALOG, skills)
    offered = {discipline: skills_for(skills, CATALOG, discipline) for discipline in ("media", "animation", "games", "music")}
    names = {discipline: {skill.name for skill in chosen} for discipline, chosen in offered.items()}
    assert "movie" in names["media"] and "movie" in names["animation"], "the film's production is its own skill"
    assert "movie" not in names["games"] and "movie" not in names["music"]
    assert all({"studio", "cards"} <= chosen for chosen in names.values()), "every project runs a studio and can answer with a card"
    film = {agent.name: agent for agent in agents_for(agents, derived, offered["media"], CATALOG, "media")}
    assert {"research", "story", "art-direction", "character-design", "production-design", "librarian", "animation", "review"} <= set(film)
    assert film["filmcraft"].title == "FilmCraft agent" and film["filmcraft"].skills == ("filmcraft",)
    # Someone who already has a drawing starts from it: each opening offers that, and the drafting skill has the steps
    design_references = {kind.lower(): (skills_directory() / "architecture" / "references" / f"{kind.lower()}.md").read_text()
                         for kind in CATALOG.disciplines["architecture"]["kinds"]}
    assert '"value": "plan"' in design_references["building"] and '"value": "plan"' in design_references["interior"]
    assert all('"type": "upload"' in text for text in design_references.values()), "every kind's opening takes a file"
    brought = (skills_directory() / "cadcraft" / "references" / "starting.md").read_text()
    assert "Starting from a drawing the person brought" in brought and "engine_import" in brought
    assert all("Starting from a drawing the person brought" in text for text in design_references.values())
    # A subagent is offered where its work exists: a design is offered no story and no sound
    design_agents = {agent.name for agent in agents_for(agents, derived, skills_for(skills, CATALOG, "architecture"), CATALOG, "architecture")}
    assert {"research", "art-direction", "production-design", "librarian", "review", "blender", "cadcraft"} <= design_agents
    assert not design_agents & {"story", "sound", "character-design"}
    # A design starts from its own skill, read by Architecture alone, which names only tools the agent has
    design = {discipline: {skill.name for skill in skills_for(skills, CATALOG, discipline)} for discipline in CATALOG.disciplines}
    assert [discipline for discipline, chosen in design.items() if "architecture" in chosen] == ["architecture"]
    assert {"cadcraft", "photocraft", "unreal", "studio", "cards"} <= design["architecture"], "the skills its stages send the agent to"
    guide = next(skill for skill in skills if skill.name == "architecture")
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", guide.body))
    assert linked == {f"references/{path.name}" for path in (guide.directory / "references").glob("*.md")}, \
        "every reference, the kinds' and the work's (a plan picture, the build film), is one the body sends the agent to"
    for kind, first in CATALOG.disciplines["architecture"]["kinds"].items():
        assert {"Concepts", "Materials", "Views"} <= set(first["sections"]), kind
        assert all(section in guide.body for section in first["sections"]), f"{kind} starts with a section the skill files nothing under"
    called = set(re.findall(r"`((?:engine|library|generate|github|set|update|show|ask)_[a-z_]+|preview)`", guide.body))
    assert {"show_ui", "generate_image", "library_upsert", "engine_start", "preview"} <= called and called <= set(TOOL_NAMES), called - set(TOOL_NAMES)
    assert all("cutroom" in chosen for chosen in design.values() if "movie" in chosen), "a film's edit is the Cut Room's, wherever a film is made"
    for engine, title, read_by in (("cutroom", "Cut Room agent", ["media", "animation"]), ("hyperframes", "HyperFrames agent", ["media"])):
        assert [discipline for discipline, chosen in design.items() if engine in chosen] == read_by, f"{engine} is read where its work is"
        assert (film[engine].title, film[engine].skills) == (title, (engine,)), "and its operator reads it"
    drawn = {agent.name: agent for agent in agents_for(agents, derived, offered["animation"], CATALOG, "animation")}
    assert (drawn["cutroom"].title, drawn["cutroom"].skills) == ("Cut Room agent", ("cutroom",)), "an animated film's edit has its operator too"
    assert all(name in TOOL_NAMES or name.endswith("*") or name in ("web_search", "web_fetch")
               for agent in film.values() for name in agent.tools), "a definition names only tools the agent has"
    assert not any(name in ("ask_user", "show_ui", "engine_start", "engine_stop") for agent in film.values() for name in agent.tools), \
        "asking the person and running engines stay with the agent itself"
    game = {agent.name: agent for agent in agents_for(agents, derived, offered["games"], CATALOG, "games")}
    assert {"unreal_projects", "unreal_assets", "unreal_open"} <= set(game["unreal"].tools), "the Unreal skill gives its operator its own tools"
    assert game["blender"].title == "Blender agent" and game["blender"].skills == ("blender",), "Blender's operator reads the Blender skill"
    assert film["nuke"].title == "Nuke agent" and film["nuke"].skills == (), "an engine without a skill still has an operator"


def test_the_agent_leads_on_the_stronger_model_and_every_subagent_that_builds_runs_on_the_faster_one(studio):
    agent_models = {model["id"]: model.get("price") for model in CATALOG.data["agent"]["models"]}
    lead, faster = agent_models[studio.sessions.models.default().id], agent_models[studio.sessions.config.agent_model_balanced]
    assert lead["output"] > faster["output"], "the plan and the check are the stronger model's"
    skills = read_skills(skills_directory())
    agents, derived = read_agents(agents_directory()), operators(agents_directory(), CATALOG, skills)
    tiers = {agent.name: agent.model for agent in agents}
    assert {name for name, tier in tiers.items() if tier == "inherit"} == {"story", "art-direction", "composer", "review", "ads"}, "an idea or a verdict"
    assert all(agent.model == "balanced" for agent in derived), "an engine's agent builds from a brief"
    # A builder writes a game's scripts and world, and leaves the person, the publishing, and the generating to others
    builder = next(agent for agent in agents if agent.name == "builder")
    assert {"workspace", "game_script", "game_world", "engine_screenshot"} <= set(builder.tools)
    assert not any(SPECS[name]["main_only"] or name in agent_module.GENERATING for name in builder.tools)
    assert set(re.findall(WORK_TOOLS, builder.prompt)) <= set(builder.tools)
    assert not re.search(PRICE_TALK, builder.prompt + builder.description, re.I)
    studio_skill = " ".join(next(skill for skill in skills if skill.name == "studio").body.split())
    for said in ("**You are the head of the department.**", "**What deserves a plan.**", "**Check, then send back.**"):
        assert studio_skill.count(said) == 1, said


def test_the_blender_skill_is_read_in_every_project_since_every_workspace_has_blender_and_names_only_tools_the_agent_has():
    skills = read_skills(skills_directory())
    for discipline in CATALOG.disciplines:
        assert "blender" in [skill.name for skill in skills_for(skills, CATALOG, discipline)], discipline
    blender = next(skill for skill in skills if skill.name == "blender")
    references = sorted((blender.directory / "references").glob("*.md"))
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", blender.body))
    assert linked == {f"references/{path.name}" for path in references}, "every reference is one the body sends the agent to"
    text = "\n".join([blender.body, *(path.read_text() for path in references)])
    named = set(re.findall(r"`((?:engine|unreal|github|library|generate)_[a-z_]+|ask_user|update_plan|show_ui|preview)[`(]", text))
    assert {"engine_start", "engine_exec", "engine_files", "engine_send", "engine_import", "engine_show", "engine_stop", "preview"} <= named
    assert named <= set(TOOL_NAMES), f"the skill names tools the agent does not have: {named - set(TOOL_NAMES)}"


def test_the_story_and_review_agents_read_the_storytelling_skill_wherever_stories_are_told():
    skills = read_skills(skills_directory())
    agents, derived = read_agents(agents_directory()), operators(agents_directory(), CATALOG, skills)
    offered = {discipline: skills_for(skills, CATALOG, discipline) for discipline in CATALOG.disciplines}
    telling = [discipline for discipline, chosen in offered.items() if "storytelling" in {skill.name for skill in chosen}]
    assert telling == ["media", "animation", "games", "writing", "experiences"]
    for discipline in telling:
        team = {agent.name: agent for agent in agents_for(agents, derived, offered[discipline], CATALOG, discipline)}
        assert team["story"].skills == ("storytelling",) and team["review"].skills == ("storytelling",), discipline
    design = {agent.name: agent for agent in agents_for(agents, derived, offered["architecture"], CATALOG, "architecture")}
    assert design["review"].skills == () and "story" not in design, "a design is offered no storytelling"
    guide = next(skill for skill in skills if skill.name == "storytelling")
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", guide.body))
    assert linked == {f"references/{path.name}" for path in (guide.directory / "references").glob("*.md")}
    assert "## Their story is theirs" in guide.body and "## The story check" in guide.body


def test_the_motion_skill_is_read_beside_the_cut_room_links_every_style_and_names_only_tools_the_agent_has():
    skills = read_skills(skills_directory())
    chosen = {discipline: {skill.name for skill in skills_for(skills, CATALOG, discipline)} for discipline in CATALOG.disciplines}
    assert [discipline for discipline, names in chosen.items() if "motion" in names] == ["media", "animation"]
    assert all("cutroom" in chosen[discipline] for discipline in ("media", "animation")), "its commands are the Cut Room's"
    assert "Motion graphics" in CATALOG.disciplines["animation"]["formats"], "the format its description opens it for"
    motion = next(skill for skill in skills if skill.name == "motion")
    styles = ("map", "words", "board", "sketch", "chart", "theater", "shadow")
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", motion.body))
    assert linked == {"references/pipeline.md", "references/styles.md", *(f"references/{style}.md" for style in styles)}
    references = sorted((motion.directory / "references").glob("*.md"))
    assert {f"references/{path.name}" for path in references} == linked, "every link is a file, and every file is linked"
    text = "\n".join([motion.body, *(path.read_text() for path in references)])
    named = set(re.findall(r"(?:`|\b)((?:engine|library|generate|github|unreal)_[a-z_]+|ask_user|update_plan|show_ui|preview)[`(]", text))
    assert {"engine_start", "engine_exec", "engine_import", "generate_audio", "library_keep", "preview"} <= named
    assert named <= set(TOOL_NAMES), f"the skill names tools the agent does not have: {named - set(TOOL_NAMES)}"
    routed = {name: next(skill for skill in skills if skill.name == name).body for name in ("video", "cutroom")}
    assert all("`motion` skill" in body for body in routed.values()), "the video and Cut Room skills send motion graphics here"


def test_the_cinematic_skill_is_read_where_video_is_made_links_every_reference_and_names_only_tools_the_agent_has():
    """A generated, acted film is read where video is made, in both its ways, beside the Cut Room that cuts it."""
    skills = read_skills(skills_directory())
    chosen = {discipline: {skill.name for skill in skills_for(skills, CATALOG, discipline)} for discipline in CATALOG.disciplines}
    assert [discipline for discipline, names in chosen.items() if "cinematic" in names] == ["media", "animation"]
    assert all({"cutroom", "storytelling", "cards", "studio"} <= chosen[discipline] for discipline in ("media", "animation"))
    cinematic = next(skill for skill in skills if skill.name == "cinematic")
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", cinematic.body))
    references = sorted((cinematic.directory / "references").glob("*.md"))
    assert linked and {f"references/{path.name}" for path in references} == linked, "every link is a file, and every file is linked"
    text = "\n".join([cinematic.body, *(path.read_text() for path in references)])
    named = set(re.findall(r"(?:`|\b)((?:engine|library|generate|github|unreal|fal)_[a-z_]+|ask_user|update_plan|show_ui|preview|workspace|audio_stems|shot_redo)[`(]", text))
    assert {"generate_video", "generate_image", "generate_audio", "library_keep", "engine_import", "workspace", "update_plan"} <= named
    assert {"audio_stems", "shot_redo"} <= named, "a movie's sound is separated and its shots made again by the movie tools"
    assert named <= set(TOOL_NAMES), f"the skill names tools the agent does not have: {named - set(TOOL_NAMES)}"
    assert 'model="cinematic"' in text and 'model="storyboard"' in text, "its takes and its grids are made on the presets the tools hold"
    assert "cutroom minifilm build" in text, "its short shots are cut by the Cut Room's command"
    assert all(part in text for part in ("--shots", "--expect", "9:16", "16:9", "21:9")), "a movie is cut into its planned shots, in any of its three frames"
    assert not {"minifilm", "parable"} & {skill.name for skill in skills}, "one skill for a generated film; a Parable is a script form"
    routed = {name: next(skill for skill in skills if skill.name == name) for name in ("video", "movie", "animated-short")}
    assert all("`cinematic` skill" in skill.body for skill in routed.values()), "each sends a photoreal or acted film here"
    assert all("cinematic skill" in skill.description for skill in routed.values() if skill.name != "video"), \
        "the other film skills' descriptions say a photoreal film is not theirs"


def test_a_parable_is_a_script_form_the_video_skill_links_and_it_names_only_tools_the_agent_has():
    """An ad that teaches one idea before it sells is a reference of the video skill, made on the short road.

    It adds no command of its own: its pictures are drawn by the motion skill or generated as the cinematic skill's
    shots, its cut and captions the Cut Room's, and its story the storytelling skill's.
    """
    skills = read_skills(skills_directory())
    video = next(skill for skill in skills if skill.name == "video")
    assert "[references/parable.md](references/parable.md)" in video.body, "the video skill links it"
    text = (video.directory / "references" / "parable.md").read_text()
    named = set(re.findall(r"(?:`|\b)((?:engine|library|generate|github|unreal|fal)_[a-z_]+|ask_user|update_plan|show_ui|preview|workspace)[`(]", text))
    assert named <= set(TOOL_NAMES), f"the reference names tools the agent does not have: {named - set(TOOL_NAMES)}"
    for skill in ("motion", "cinematic", "cutroom", "storytelling"):
        assert f"`{skill}`" in text, skill
    assert {"motion", "cinematic", "cutroom", "storytelling"} <= {skill.name for skill in skills_for(skills, CATALOG, "media")}
    assert "`movie` skill" not in text, "a Parable is short, and a short video never goes to the movie skill"
    for part in ("check", "words", "TikTok"):
        assert part in text, part
    assert not re.search(r"\b(price|prices|cost|costs|credit|credits|budget|budgets|spending money)\b", text, re.I), "no price talk"


def test_the_walkable_worlds_skill_is_read_under_its_disciplines_links_every_reference_names_only_tools_the_agent_has_and_says_no_price():
    """A walkable world is read where places are made, beside the skills whose work it is told apart from.

    Its description sends a Games project's Three.js game to the games skill and an Unreal level to the
    unreal skill, so both are offered wherever it is; every file in its references is one its body sends
    the agent to; and it works only through tools the agent has, publishing the built file by its path.
    """
    skills = read_skills(skills_directory())
    chosen = {discipline: {skill.name for skill in skills_for(skills, CATALOG, discipline)} for discipline in CATALOG.disciplines}
    assert [discipline for discipline, names in chosen.items() if "walkable-worlds" in names] == ["art", "games", "architecture", "experiences"]
    assert "games" in chosen["games"] and all("unreal" in chosen[discipline] for discipline in ("games", "architecture", "experiences"))
    worlds = next(skill for skill in skills if skill.name == "walkable-worlds")
    assert "games skill" in worlds.description and "unreal skill" in worlds.description, "the boundary is in what is always read"
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", worlds.body))
    references = sorted((worlds.directory / "references").glob("*.md"))
    assert {f"references/{path.name}" for path in references} == linked, "every link is a file, and every file is linked"
    text = "\n".join([worlds.body, *(path.read_text() for path in references)])
    named = set(re.findall(r"(?:`|\b)((?:engine|library|generate|github|unreal)_[a-z_]+|ask_user|update_plan|show_ui|preview|workspace|artifact)[`(]", text))
    assert {"workspace", "preview", "artifact", "ask_user", "generate_image", "engine_import", "library_keep"} <= named
    assert named <= set(TOOL_NAMES), f"the skill names tools the agent does not have: {named - set(TOOL_NAMES)}"
    assert "cp -r --no-preserve=mode /opt/moody-worlds/kit worlds/NAME" in worlds.body and '`path: "worlds/NAME/dist/index.html"`' in worlds.body
    assert not re.search(r"\b(price|prices|cost|costs|credit|credits|budget|budgets|spending money)\b", text, re.I), "no price talk"


def test_the_cinematic_skill_makes_every_shot_move_asks_nothing_of_a_short_film_sends_each_step_at_once_and_never_talks_spending():
    """A short film is moving pictures made in few waits: the skill gives no leave to skip motion or to ask before it.

    A real run read old wording as leave to build a slideshow of stills, asked before every step, and made its stills
    one at a time; the skill says the opposite of each, and `cutroom minifilm` refuses a film of stills. A film under
    a minute asks nothing past its look, which the video skill's opening settles, so no question is left in its
    short-shot steps; the pick cards it keeps are for longer work.
    """
    cinematic = next(skill for skill in read_skills(skills_directory()) if skill.name == "cinematic")
    files = [cinematic.body, *(path.read_text() for path in sorted((cinematic.directory / "references").glob("*.md")))]
    text = " ".join("\n".join(files).split())
    short = " ".join("\n".join([cinematic.body, *((cinematic.directory / "references" / name).read_text() for name in ("shots.md", "story.md"))]).split())
    assert "Every shot moves." in text and '"asked_for_stills": true' in text, "motion is the film, and stills only on the person's ask"
    assert not re.search(r"stay(s)? (a )?stills?\b|better as stills|becomes a still with", text), "nothing reads as leave to skip motion"
    assert "Bring them to life?" not in text and "Make this film?" not in text, "no question before motion, and none before the film"
    assert '"waits": true' not in short, "no pick card in the short-shot steps"
    assert "one message, as parallel tool calls" in text and "Never send one still, wait for it, and send the next" in text
    assert "A named length is kept to about a second." in text, "a shorter ask makes a shorter film"
    assert "About 15 seconds | 5 or 6" in text, "and has fewer shots"
    assert "A failed check is run again, never reported as seen." in text and "Nothing is claimed that was not seen" in text
    assert "no chunk is approved, no take is picked" in text, "a movie pauses at most once, and never per chunk"
    assert not re.search(r"which performance\?|Use this performance|before its chunk's takes|a checkpoint", text), "no chunk waits on a card"
    assert not re.search(r"\b(price|prices|cost|costs|credit|credits|budget|budgets|spending money)\b", text, re.I), "no price talk"


def test_a_short_video_is_made_whole_from_its_ask_and_its_words_are_shown_first_in_the_skill_every_project_reads():
    """The rule every video skill holds to is written once, in the studio skill, and the video skills defer to it.

    A real run asked eight things before a 30-second explainer, voiced a script nobody had seen, offered three voices
    and two scores, and asked leave to assemble and then to render; each is refused here in words the agent reads.
    """
    skills = {skill.name: skill for skill in read_skills(skills_directory())}
    studio_text = " ".join(skills["studio"].body.split())
    assert "**Words are shown before they are voiced or rendered.**" in studio_text and "Showing does not mean waiting" in studio_text
    assert "**A video of about a minute or less is made whole from the ask.**" in studio_text
    assert "One voice and one score" in studio_text and "No permission is asked to assemble it and none to render it" in studio_text
    for name in ("video", "cinematic", "motion", "animated-short", "cutroom"):
        assert '"A video"' in skills[name].body, f"{name} defers to the studio skill's rule"
    video = " ".join(skills["video"].body.split())
    assert "`look_picker`" in video and "Nothing else is asked" in video, "the one question is the look"
    assert "A short video never goes to `movie`." in video and "An explainer defaults to the drawn road." in video
    movie = " ".join(skills["movie"].description.split())
    assert "longer work" in movie and "never this skill's" in movie, "the movie skill says a short video is not its"
    assert "over three minutes" in movie and "up to three minutes" in " ".join(skills["video"].description.split()), \
        "an acted film of up to three minutes is the cinematic skill's, and the movie skill's line is three minutes"


OWN_VOICE = "references/own-voice.md"


def own_voice_reference() -> str:
    """The studio skill's reference that holds the narrator question and the own-voice flow, whitespace folded."""
    studio_skill = next(skill for skill in read_skills(skills_directory()) if skill.name == "studio")
    return " ".join((studio_skill.directory / OWN_VOICE).read_text().split())


def test_the_own_voice_flow_is_written_once_every_designed_video_skill_points_to_it_and_no_acted_film_offers_it():
    """Who narrates a designed video is one question, written in one reference of the skill every project reads.

    The skills that narrate (and the video and studio rules they share) point to it rather than telling the agent to
    choose the voice itself without asking; the films with actors cast their own voices and never offer it.
    """
    skills = {skill.name: skill for skill in read_skills(skills_directory())}
    studio_skill = skills["studio"]
    assert f"]({OWN_VOICE})" in studio_skill.body and "own-voice.md" in studio_skill.description, "the studio skill links it"
    assert "studio" in {skill.name for skill in skills_for(list(skills.values()), CATALOG, "media")}
    pointing = {
        "video": skills["video"].body,
        "motion": skills["motion"].body + (skills["motion"].directory / "references" / "pipeline.md").read_text(),
        "code-film": skills["code-film"].body,
        "hyperframes": skills["hyperframes"].body,
        "shaders": skills["shaders"].body,
    }
    for name, text in pointing.items():
        flat = " ".join(text.split())
        assert "`studio` skill's `references/own-voice.md`" in flat, f"{name} points to the one reference"
        assert '"Use your own voice"' in flat, f"{name} says what the question's first option is"
    assert "One voice and one score" in " ".join(studio_skill.body.split()) and "The one exception is the narrator" in " ".join(studio_skill.body.split())
    assert "The one exception is the narrator" in " ".join(skills["video"].body.split()), "the opening's no-questions rule names its exception"
    for name in ("cinematic", "movie", "animated-short"):
        skill = skills[name]
        text = "\n".join([skill.body, *(path.read_text() for path in sorted((skill.directory / "references").glob("*.md")))])
        assert "own-voice" not in text and "Use your own voice" not in text and "voice_clone" not in text, name


def test_the_own_voice_reference_asks_first_never_recommends_it_and_names_only_tools_fields_and_a_card_that_exist():
    """The flow's key lines are there, and every tool, argument, and card it writes out is one the agent really has."""
    text = own_voice_reference()
    named = set(re.findall(r"(?:`|\b)((?:engine|library|generate|fal|treg|voice)_[a-z_]+|ask_user|show_ui)[`(]", text))
    assert {"ask_user", "show_ui", "voice_clone", "voice_delete", "generate_audio"} <= named
    assert named <= set(TOOL_NAMES), f"the reference names tools the agent does not have: {named - set(TOOL_NAMES)}"
    for call in re.findall(r"\b(voice_clone|voice_delete|generate_audio|ask_user)\(([^`]*?)\)\s*(?:`|$)", text):
        given = set(re.findall(r"\b([a-z_]+)=", call[1]))
        assert given <= set(SPECS[call[0]]["input_schema"]["properties"]), (call[0], given)
    asked = re.search(r"ask_user\(question=\"Who should narrate it\?\", options=\[(.*?)\], recommended=\"(.*?)\"\)", text)
    assert asked, "the narrator question is written out"
    options = re.findall(r'"([^"]+)"', asked.group(1))
    assert options[0] == "Use your own voice" and 3 <= len(options) <= 4, "their own voice first, then two or three stock voices"
    assert asked.group(2) in options[1:], "a stock voice is recommended, never their own"
    assert 'ask_user(question="Is this your voice?", options=["Yes, it\'s me", "No"])' in text, "a recording that is not the script asks, and waits"
    for line in ("Your voice is ready.", "Narrated in your voice.", "Delete my voice", "Never another provider", "Never a public figure's"):
        assert line in text, line
    card = json.loads(re.search(r"show_ui\((\{.*?\})\)\s*```", text).group(1))
    spec, inputs = genui.card(genui.catalog(), "reading", card["title"], card["components"], None, card["submit"], card["waits"], None, {})
    uploads = [node for node in genui.nodes_of(card["components"]) if node["type"] == "upload"]
    assert len(uploads) == 3 and all(node["record"] and node["accept"] == "audio" for node in uploads), "each paragraph has a slot that records"
    assert not genui.sendable_as_shown(genui.catalog(), spec), "the card never counts down: its slots open empty"
    raw = (skills_directory() / "studio" / OWN_VOICE).read_text()
    quoted = re.findall(r"(?:^> .*\n)+", raw, re.M)
    paragraphs = [" ".join(line[2:] for line in block.splitlines()) for block in quoted]
    assert len(paragraphs) == 3 and all(55 <= len(paragraph.split()) <= 75 for paragraph in paragraphs), \
        [len(paragraph.split()) for paragraph in paragraphs]
    assert not re.search(r"\b(price|prices|cost|costs|credit|credits|budget|budgets|spending money)\b", text, re.I), "no price talk"


def test_the_animated_short_skill_is_read_where_video_is_made_links_every_reference_and_never_talks_spending():
    """An animated short is read where video is made, makes its takes on tools and presets the agent has, and says no price.

    Its takes are made two ways that are never mixed, from a first frame or from references, so both calls are written
    out; its pictures, cutouts included, are `generate_image`'s; and the video, movie, and motion skills send it here.
    """
    skills = read_skills(skills_directory())
    chosen = {discipline: {skill.name for skill in skills_for(skills, CATALOG, discipline)} for discipline in CATALOG.disciplines}
    assert [discipline for discipline, names in chosen.items() if "animated-short" in names] == ["media", "animation"]
    assert all({"cutroom", "storytelling", "cards", "studio"} <= chosen[discipline] for discipline in ("media", "animation"))
    short = next(skill for skill in skills if skill.name == "animated-short")
    families = ("painted", "character", "cutaway", "one-take", "action", "ads")
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", short.body))
    assert linked == {"references/sheet.md", "references/prompts.md", *(f"references/{family}.md" for family in families)}
    references = sorted((short.directory / "references").glob("*.md"))
    assert {f"references/{path.name}" for path in references} == linked, "every link is a file, and every file is linked"
    text = "\n".join([short.body, *(path.read_text() for path in references)])
    named = set(re.findall(r"(?:`|\b)((?:engine|library|generate|github|unreal|fal|video)_[a-z_]+|ask_user|update_plan|show_ui|preview|workspace)[`(]", text))
    assert {"generate_image", "generate_video", "fal_run", "video_frame", "library_keep", "workspace", "ask_user", "update_plan"} <= named
    assert named <= set(TOOL_NAMES), f"the skill names tools the agent does not have: {named - set(TOOL_NAMES)}"
    assert 'model="cinematic"' in text and 'model="kling/v4.5-preview/image-to-video"' in text, "both ways of making a take"
    assert '"background": "transparent"' in text, "a cutout is a picture with real transparency"
    assert not re.search(r"\b(price|prices|cost|costs|credit|credits|budget|budgets|spending money)\b", text, re.I), "no price talk"
    for name in ("video", "movie", "motion"):
        body = " ".join(next(skill for skill in skills if skill.name == name).body.split())
        assert "`animated-short` skill" in body, f"the {name} skill sends a short here"


def test_the_environment_lists_what_a_projects_agent_can_use(studio, monkeypatch):
    client = studio.client
    film, game = new_project(client), new_project(client, name="Ember Ridge", discipline="games", format="Unreal Engine game")
    environment = lambda project, token="alice-token": client.get(f"/v1/projects/{project['id']}/environment", headers=auth(token))
    found = environment(film).json()
    assert list(found) == ["connectors", "agents", "skills"]
    connectors = {connector["id"]: connector for connector in found["connectors"]}
    assert list(connectors) == ["moody", "github", "web"], "Epic is for the projects whose discipline uses Unreal"
    assert all(set(connector) == {"id", "name", "kind", "state", "detail"} for connector in connectors.values())
    assert (connectors["moody"]["name"], connectors["moody"]["state"]) == ("Moody", "connected"), "fal and treg are Moody's own"
    assert (connectors["github"]["kind"], connectors["github"]["state"]) == ("repository", "available") and "Connect GitHub" in connectors["github"]["detail"]
    assert (connectors["web"]["kind"], connectors["web"]["state"]) == ("search", "connected")
    assert found["agents"] == [
        {"name": "research", "title": "Research agent", "description": "Looks things up on the web and in the library."},
        {"name": "filmcraft", "title": "FilmCraft agent", "description": "Drives FilmCraft for one job in a running engine."},
        {"name": "cutroom", "title": "Cut Room agent", "description": "Drives Cut Room for one job in a running engine."},
        {"name": "hyperframes", "title": "HyperFrames agent", "description": "Drives HyperFrames for one job in a running engine."},
        {"name": "photocraft", "title": "PhotoCraft agent", "description": "Drives PhotoCraft for one job in a running engine."},
        {"name": "nuke", "title": "Nuke agent", "description": "Drives Nuke for one job in a running engine."},
    ]
    assert found["skills"] == [{"name": "filmcraft", "description": "Editing films in FilmCraft."}, {"name": "studio-basics", "description": ""}]

    connect_alice(studio)
    assert {c["id"]: c["state"] for c in environment(film).json()["connectors"]}["github"] == "available", "connected, with no repository linked yet"
    link_repo(studio, film["id"], "alice-gh/film")
    github = {c["id"]: c for c in environment(film).json()["connectors"]}["github"]
    assert github["state"] == "connected" and "alice-gh/film" in github["detail"]

    played = environment(game).json()
    assert "epic" not in {c["id"] for c in played["connectors"]}, "Unreal's editor comes installed: Epic brings nothing to ask for"
    assert [a["name"] for a in played["agents"]] == ["research", "blender", "unreal"]
    monkeypatch.setitem(CATALOG.apps["unreal"], "status", "byol")
    epic = {c["id"]: c for c in environment(game).json()["connectors"]}["epic"]
    assert (epic["kind"], epic["state"]) == ("license", "available"), "Unreal on the person's own license asks for the Epic link"
    connect_epic(studio)
    studio.github.pullers.add(unseal(SECRET, studio.store.tables["epic_connections"][ALICE.id]["token_encrypted"]))
    assert {c["id"]: c["state"] for c in environment(game).json()["connectors"]}["epic"] == "connected"
    assert environment(film, "bob-token").status_code == 404

    with_config(studio, treg_token="treg-token")
    moody = {c["id"]: c for c in environment(film).json()["connectors"]}["moody"]
    assert moody["detail"] != connectors["moody"]["detail"] and "Search" in moody["detail"], "treg adds research to Moody"
    with_config(studio, fal_key="", github_app_client_id="", anthropic_key="")
    assert {c["id"]: c["state"] for c in environment(film).json()["connectors"]}["moody"] == "connected", "treg alone is still Moody"
    with_config(studio, treg_token="")
    off = {c["id"]: c["state"] for c in environment(film).json()["connectors"]}
    assert off == {"github": "off", "web": "off"}, "with neither of its services, Moody is not listed"


def test_moodys_connector_shows_only_the_groups_its_services_serve_with_each_kinds_top_models_from_the_generation_tables():
    both, fal_alone, treg_alone = (moody_capabilities(True, True), moody_capabilities(True, False), moody_capabilities(False, True))
    assert moody_capabilities(False, False) == [], "with neither service there is nothing to show"
    names = lambda groups: [group["name"] for group in groups]
    assert set(names(fal_alone)) < set(names(both)) and set(names(treg_alone)) < set(names(both))
    assert "Search and SEO" in names(treg_alone) and "Search and SEO" not in names(fal_alone)
    assert "3D" in names(fal_alone) and "3D" not in names(treg_alone), "only fal's catalog runs 3D here"
    models = {group["id"]: group["models"] for group in both}
    assert models["images"][0] == "Nano Banana 2" and models["video"][0] == "Kling 4.5", "each kind's default first"
    assert all(len(listed) == len(set(listed)) <= 5 for listed in models.values()), "a handful, none twice"
    assert all(group["models"] == [] for group in treg_alone), "treg's models are its live catalog's, not listed here"


def test_a_session_that_begins_in_a_project_with_a_past_is_told_what_was_said(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    question = use("ask_user", question="Color or black and white?", options=["Color", "Black and white"], recommended="Color")
    model.script(reply(say("A film about Mara. One thing first."), question), reply(say("Color it is.")))
    message(client, film["id"], "Make a film about Mara")
    message(client, film["id"], "Color")
    session = store.tables["projects"][film["id"]]["agent_session"]
    assert "What was said in this project before" not in said(model.requests[-1])[1]

    # The session's transcript is gone (another working directory, or a database restored without it): a new one begins
    store.tables["agent_transcripts"].clear()
    model.script(reply(say("Shot list next.")))
    message(client, film["id"], "What next?")
    fresh = store.tables["projects"][film["id"]]["agent_session"]
    assert fresh != session and (model.options[-1].session_id, model.options[-1].resume) == (fresh, None)
    words, state = said(model.requests[-1])
    assert words == "What next?" and len(model.requests[-1]["messages"]) == 1
    before = state[: state.index("The project's state at the start of this turn:")]
    assert before.splitlines()[1:-1] == [
        "The person: Make a film about Mara", "You: A film about Mara. One thing first.",
        "You asked: Color or black and white? (Color / Black and white; you recommended Color)", "The person: Color", "You: Color it is.",
    ], "the recap is the conversation the page shows, without this turn's own message"

    log = [{"kind": "user_message", "data": {"text": "x" * 5000}}] * 5 + [{"kind": "text", "data": {"text": "partial", "partial": True}},
                                                                        {"kind": "text", "data": {"text": "a subagent's", "agent_id": "a1"}},
                                                                        {"kind": "text", "data": {"text": "The last word."}}]
    told = recap(log)
    assert told.endswith("You: The last word.") and "partial" not in told and "subagent" not in told
    assert told.count("The person:") == 3, "the most recent is kept where there is more than a recap carries"
    assert told.splitlines()[0].endswith("[cut short]") and len(told) <= agent_module.RECAP_CHARACTERS + 40, (
        "the oldest line kept is cut to what the recap has left")


def test_a_message_longer_than_the_whole_recap_is_told_by_its_beginning_rather_than_leaving_the_recap_empty():
    told = recap([{"kind": "text", "data": {"text": "A storm over the harbor."}},
                  {"kind": "user_message", "data": {"text": "Lighthouse notes. " * 2000}}])
    assert told.startswith("The person: Lighthouse notes.") and told.endswith("[cut short]")
    assert len(told) <= agent_module.RECAP_CHARACTERS + 40 and "harbor" not in told


def test_a_session_that_begins_in_a_project_whose_log_outweighs_one_read_of_the_data_api_is_still_told_what_was_said(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    model.script(reply(say("A film about Mara.")))
    message(client, film["id"], "Make a film about Mara")
    # A long answer's streamed snapshots and a tool's results: more than one read of a fixed number of rows carries
    earlier = "e0c4f0e0-0000-4000-8000-000000000001"
    for _ in range(200):
        store.insert("project_events", {"project_id": film["id"], "turn_id": earlier, "kind": "text",
                                        "data": {"text": "x" * 30_000, "block": "m:0", "partial": True}})
        store.insert("project_events", {"project_id": film["id"], "turn_id": earlier, "kind": "tool_end", "data": {"result": "y" * 30_000}})
    store.insert("project_events", {"project_id": film["id"], "turn_id": None, "kind": "text", "data": {"text": "The long answer."}})
    with pytest.raises(httpx.HTTPStatusError):
        store.every("project_events", project_id=f"eq.{film['id']}", order="id.asc")

    store.tables["agent_transcripts"].clear()
    model.script(reply(say("Shot list next.")))
    message(client, film["id"], "What next?")
    stopped = [row for row in store.tables["project_events"].values() if row["project_id"] == film["id"] and row["kind"] == "error"]
    assert not stopped, "the turn began its session rather than stopping"
    state = said(model.requests[-1])[1]
    before = state[: state.index("The project's state at the start of this turn:")]
    assert before.splitlines()[1:-1] == ["The person: Make a film about Mara", "You: A film about Mara.", "You: The long answer."]


def test_the_unreal_projects_a_session_was_told_of_are_read_from_its_results_as_the_loop_keeps_them():
    call = {"type": "tool_use", "id": "toolu_1", "name": f"{PREFIX}unreal_projects", "input": {"engine_id": "e"}}
    other = {"type": "tool_use", "id": "toolu_2", "name": f"{PREFIX}library_list", "input": {}}
    answer = json.dumps({"projects": [{"path": "game/Game.uproject"}, {"path": "demo/Demo.uproject"}]})
    history = [
        {"role": "user", "content": [{"type": "text", "text": "Hi"}]},
        {"role": "assistant", "content": [call, other]},
        {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1", "content": [{"type": "text", "text": answer}]},
            {"type": "tool_result", "tool_use_id": "toolu_2", "content": json.dumps({"projects": [{"path": "not/Unreal.uproject"}]})},
        ]},
        {"role": "assistant", "content": [{**call, "id": "toolu_3"}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_3", "content": "That engine is not running.", "is_error": True}]},
    ]
    assert reported_unreal(history) == {"game/Game.uproject", "demo/Demo.uproject"}


class FakeSandboxModule:
    """`addons/modal/sandbox.py`, as far as the launcher calls it, without `filmcraft_call` until one is given."""

    APP_NAME = "selkies"

    def __init__(self) -> None:
        self.images: list[str] = []
        self.started: list[tuple[str, dict[str, Any]]] = []

    def session_image(self, app: str) -> str:
        self.images.append(app)
        return f"image:{app}"

    def nuke_image(self, workspace: str) -> str:
        self.images.append(f"nuke:{workspace}")
        return f"nuke-image:{workspace}"

    def start_session(self, app: Any, name: str, **settings: Any) -> Any:
        self.started.append((name, settings))
        return SimpleNamespace(object_id=f"sb-{len(self.started)}", wait_until_ready=lambda timeout: None, terminate=lambda: None)


def test_the_launcher_starts_each_app_from_its_own_image_in_the_users_workspace():
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app", site_url="https://moody.example/app/")
    tier = {"gpu": None, "cpu": 2, "memory_gb": 4}
    project = str(uuid.uuid4())
    for app, project_id in (("filmcraft", project), ("filmcraft", project), ("nuke", project), ("blender", None)):
        launcher.start({"id": str(uuid.uuid4()), "user_id": ALICE.id, "app": app, "project_id": project_id}, tier, None)
    assert module.images == ["filmcraft", f"nuke:users/{ALICE.id}", "blender"], "one image per app; Nuke's from the user's install"
    film, _, nuke, blender = (settings for _, settings in module.started)
    assert film["application"] == "filmcraft" and film["image"] == "image:filmcraft"
    site = "https://moody.example"
    assert film["workspace"] == f"/users/{ALICE.id}"
    assert film["env"] == {"SELKIES_MODAL_PROJECT": f"projects/{project}", "SELKIES_FRAME_ANCESTORS": site}
    assert nuke["image"] == f"nuke-image:users/{ALICE.id}" and nuke["application"] == "nuke"
    assert blender["env"] == {"SELKIES_FRAME_ANCESTORS": site} and "moody_project" not in blender["tags"]
    assert ModalLauncher(module, app="modal-app").frame_ancestor == "", "no site, no frame allowed"
    assert origin("javascript:alert(1)") == "" and origin("http://localhost:5173/x") == "http://localhost:5173"


def test_an_unreal_machine_may_build_on_16_cores_beyond_its_reservation_and_another_app_on_twice_its_tier():
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app", runs_as={"workspace": "cutroom"})
    tier = {"gpu": "T4", "cpu": 4, "memory_gb": 16}
    for app in ("unreal", "blender", "workspace"):
        launcher.start({"id": str(uuid.uuid4()), "user_id": ALICE.id, "app": app, "project_id": None}, tier, None)
    unreal, blender, workspace = (settings["cpu"] for _, settings in module.started)
    assert unreal == (4, 20), "the tier's cores reserved, 16 more to build with"
    assert blender == (4, 8) and workspace == (4, 8), "every other app keeps twice its tier's cores as its limit"


def test_the_launcher_finds_an_apps_command_channel_by_the_apps_id_and_says_where_there_is_none():
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app")
    launcher.sandbox = lambda sandbox_id: f"sandbox:{sandbox_id}"
    assert not launcher.has_channel("filmcraft")
    with pytest.raises(RuntimeError, match="no command channel for filmcraft"):
        launcher.engine_call("sb-1", "filmcraft", "engine.commands", {})
    calls = []

    def channel(app: str) -> Callable[..., dict[str, Any]]:
        return lambda sandbox, method, params=None, timeout=60: calls.append((app, sandbox, method, params, timeout)) or {"app": app}

    for app in ("filmcraft", "soundcraft", "cadcraft", "craft_anything"):
        setattr(module, f"{app}_call", channel(app))
    # A name that is there but is no function is no channel
    module.nuke_call = None
    assert [launcher.has_channel(app) for app in ("filmcraft", "soundcraft", "cadcraft", "craft-anything", "blender", "nuke")] == [
        True, True, True, True, False, False]
    assert launcher.engine_call("sb-1", "filmcraft", "engine.commands", {}) == {"app": "filmcraft"}
    assert launcher.engine_call("sb-2", "soundcraft", "transport.play", None) == {"app": "soundcraft"}
    assert launcher.engine_call("sb-3", "cadcraft", "document.export", {"format": "step"}) == {"app": "cadcraft"}
    assert launcher.engine_call("sb-4", "craft-anything", "ping", None) == {"app": "craft_anything"}
    assert calls == [
        ("filmcraft", "sandbox:sb-1", "engine.commands", {}, 60),
        ("soundcraft", "sandbox:sb-2", "transport.play", None, 60),
        ("cadcraft", "sandbox:sb-3", "document.export", {"format": "step"}, 60),
        ("craft_anything", "sandbox:sb-4", "ping", None, 60),
    ]
    with pytest.raises(RuntimeError, match="no command channel for blender"):
        launcher.engine_call("sb-5", "blender", "ping", None)


def test_every_engine_of_a_project_opens_in_that_projects_folder_whatever_its_app():
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app")
    tier = {"gpu": None, "cpu": 2, "memory_gb": 4}
    project, other = str(uuid.uuid4()), str(uuid.uuid4())
    for app, project_id in (("filmcraft", project), ("blender", project), ("soundcraft", project), ("blender", other)):
        launcher.start({"id": str(uuid.uuid4()), "user_id": ALICE.id, "app": app, "project_id": project_id}, tier, None)
    folders = [settings["env"]["SELKIES_MODAL_PROJECT"] for _, settings in module.started]
    assert folders == [f"projects/{project}"] * 3 + [f"projects/{other}"]
    assert {settings["workspace"] for _, settings in module.started} == {f"/users/{ALICE.id}"}


class FakeModal:
    """Modal's named Secrets, as far as the launcher keeps registry credentials in them."""

    def __init__(self) -> None:
        self.secrets: dict[str, dict[str, str]] = {}
        fake = self

        class NotFoundError(Exception):
            pass

        class Secret:
            def __init__(self, name: str) -> None:
                self.name = name

            @staticmethod
            def from_name(name: str) -> Secret:
                return Secret(name)

            @staticmethod
            def from_dict(values: dict[str, str]) -> SimpleNamespace:
                # An ephemeral Secret: it has no name, and lives only as long as the Sandbox it is given to
                return SimpleNamespace(ephemeral=dict(values))

            def hydrate(self) -> Secret:
                if self.name not in fake.secrets:
                    raise NotFoundError(self.name)
                return self

            def update(self, values: dict[str, str]) -> None:
                fake.secrets[self.hydrate().name].update(values)

        def create(name: str, values: dict[str, str], *, allow_existing: bool = False) -> None:
            if name in fake.secrets and not allow_existing:
                raise AssertionError(f"{name} exists")
            fake.secrets.setdefault(name, dict(values))

        def delete(name: str, *, allow_missing: bool = False) -> None:
            if name not in fake.secrets and not allow_missing:
                raise NotFoundError(name)
            fake.secrets.pop(name, None)

        Secret.objects = SimpleNamespace(create=create, delete=delete)
        self.module = SimpleNamespace(Secret=Secret, exception=SimpleNamespace(NotFoundError=NotFoundError))


def test_the_launcher_pulls_unreal_with_each_users_own_named_secret(monkeypatch):
    modal = FakeModal()
    monkeypatch.setitem(sys.modules, "modal", modal.module)
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app")
    tier = {"gpu": "L4", "cpu": 8, "memory_gb": 32}
    session = lambda user: {"id": str(uuid.uuid4()), "user_id": user.id, "app": "unreal", "project_id": None}
    with pytest.raises(RuntimeError, match="cannot build Unreal Engine's image yet"):
        launcher.start(session(ALICE), tier, None, OwnCopy("5.8"))

    launcher.keep_registry_credential(BOB.id, "bob-gh", "gho_b", create=False)
    assert modal.secrets == {}, "refreshing makes no Secret for a user without one"
    launcher.keep_registry_credential(ALICE.id, "alice-gh", "gho_a")
    launcher.keep_registry_credential(ALICE.id, "alice-gh", "gho_a2")
    launcher.keep_registry_credential(BOB.id, "bob-gh", "gho_b")
    launcher.keep_registry_credential(BOB.id, "bob-gh", "gho_b2", create=False)
    assert modal.secrets == {
        f"moody-ghcr-{ALICE.id}": {"REGISTRY_USERNAME": "alice-gh", "REGISTRY_PASSWORD": "gho_a2"},
        f"moody-ghcr-{BOB.id}": {"REGISTRY_USERNAME": "bob-gh", "REGISTRY_PASSWORD": "gho_b2"},
    }, "one Secret per user, holding their latest token"

    pulls = []
    module.unreal_image = lambda registry_secret, version: pulls.append((registry_secret.name, version)) or f"unreal:{registry_secret.name}"
    for user in (ALICE, BOB, ALICE):
        launcher.start(session(user), tier, None, OwnCopy("5.8"))
    alice, bob = f"moody-ghcr-{ALICE.id}", f"moody-ghcr-{BOB.id}"
    assert pulls == [(alice, "5.8"), (bob, "5.8"), (alice, "5.8")], "each start pulls with its user's own named Secret"
    assert [settings["image"] for _, settings in module.started] == [f"unreal:{alice}", f"unreal:{bob}", f"unreal:{alice}"]
    assert module.images == [], "no image of the editor is kept for the next start"
    for user in (ALICE, BOB):
        launcher.start(session(user), tier, None)
    assert module.images == ["unreal"], "without the Epic link, one desktop image with nothing of Epic's, defined once"
    assert [settings["image"] for _, settings in module.started[3:]] == ["image:unreal", "image:unreal"]
    assert len(pulls) == 3, "nothing is pulled with anyone's Secret for it"

    launcher.sandbox = lambda sandbox_id: f"sandbox:{sandbox_id}"
    with pytest.raises(RuntimeError, match="no unreal_view_link"):
        launcher.unreal_link("sb-4")
    with pytest.raises(RuntimeError, match="no unreal_projects"):
        launcher.unreal_projects("sb-4")
    module.unreal_view_link = lambda sandbox: f"https://{sandbox}.example.test/unreal"
    module.unreal_projects = lambda sandbox: [{"path": f"/home/ubuntu/workspace/{sandbox}/Game.uproject"}]
    assert launcher.unreal_link("sb-4") == "https://sandbox:sb-4.example.test/unreal"
    assert launcher.unreal_projects("sb-4") == [{"path": "/home/ubuntu/workspace/sandbox:sb-4/Game.uproject"}]

    launcher.forget_registry_credential(ALICE.id)
    launcher.forget_registry_credential(ALICE.id)
    assert list(modal.secrets) == [bob], "forgetting deletes the user's Secret, and a missing one is no error"


def test_the_launcher_hands_a_clone_to_its_start_alone_in_an_ephemeral_secret(monkeypatch):
    modal = FakeModal()
    monkeypatch.setitem(sys.modules, "modal", modal.module)
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app")
    tier = {"gpu": "L4", "cpu": 8, "memory_gb": 32}
    project = str(uuid.uuid4())
    session = {"id": str(uuid.uuid4()), "user_id": ALICE.id, "app": "unreal", "project_id": project}
    clone = Clone(repo=MULTIVERSE, branch="main", name="Alice Example", email="1001+alice-gh@users.noreply.github.com",
                  token="ghu_alice_secret")
    launcher.start(session, tier, None, clone=clone)
    launcher.start({**session, "id": str(uuid.uuid4())}, tier, None)
    (_, cloning), (_, plain) = module.started
    (secret,) = cloning["secrets"]
    assert secret.ephemeral == clone.environment(), "the clone's variables, in a Secret of this start's own"
    assert "secrets" not in plain, "a start with nothing to clone is handed nothing"
    rest = json.dumps({key: value for key, value in cloning.items() if key != "secrets"}, default=str)
    assert "ghu_alice_secret" not in rest and modal.secrets == {}, "not in its environment, its tags, or a named Secret"

    launcher.sandbox = lambda sandbox_id: f"sandbox:{sandbox_id}"
    assert launcher.clone_status("sb-1") is None, "a launcher module that cannot say reports no clone"
    module.clone_status = lambda sandbox: {"state": "cloning", "path": f"/home/ubuntu/workspace/{sandbox}", "detail": ""}
    assert launcher.clone_status("sb-1") == {"state": "cloning", "path": "/home/ubuntu/workspace/sandbox:sb-1", "detail": ""}


def test_the_epic_link_is_the_registrys_own_answer_to_a_pull_of_epics_image():
    """The real `GitHub` against a stand-in for ghcr.io's token service: what it asks, and what each answer means."""
    seen: list[httpx.Request] = []
    linked = "Basic " + base64.b64encode(b"alice-gh:gho_linked").decode()

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if (request.url.host, request.url.path) != ("ghcr.io", "/token"):
            return httpx.Response(404, json={"message": "Not Found"})
        given = request.headers.get("authorization")
        if given is None:
            return httpx.Response(401, json={"errors": [{"code": "UNAUTHORIZED", "message": "authentication required"}]})
        if given == linked:
            return httpx.Response(200, json={"token": "djE6ZXBpY2dhbWVzL3VucmVhbC1lbmdpbmU6MQ=="})
        if "broken" in base64.b64decode(given.split()[1]).decode():
            return httpx.Response(503, text="unavailable")
        return httpx.Response(403, json={"errors": [{"code": "DENIED", "message": "denied"}]})

    github = GitHub()
    github.http = httpx.Client(headers=github.http.headers, transport=httpx.MockTransport(answer))
    assert github.registry_pull("alice-gh", "gho_linked") is True
    asked = seen[0]
    assert asked.method == "GET" and parse_qs(asked.url.query.decode()) == {
        "scope": ["repository:epicgames/unreal-engine:pull"], "service": ["ghcr.io"]}
    assert asked.headers["authorization"] == linked, "basic auth with the login and the token"
    assert github.registry_pull("alice-gh", "gho_not_linked") is False, "the registry's DENIED"
    with pytest.raises(GitHubError) as failure:
        github.registry_pull("alice-gh", "gho_broken")
    assert failure.value.status == 503, "anything else is no answer"


def test_the_github_client_reads_ci_as_four_states_and_merges_by_a_way_the_repository_allows():
    """The real `GitHub` over a recorded GitHub: check runs and statuses read as states, and a refused merge commit."""
    tried: list[dict[str, Any]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/o/r/commits/abc/check-runs":
            return httpx.Response(200, json={"check_runs": [
                {"name": "build", "status": "completed", "conclusion": "success", "details_url": "https://ci/1"},
                {"name": "lint", "status": "completed", "conclusion": "neutral"},
                {"name": "tests", "status": "in_progress", "conclusion": None},
                {"name": "deploy", "status": "completed", "conclusion": "cancelled"},
            ]})
        if path == "/repos/o/r/commits/abc/status":
            return httpx.Response(200, json={"statuses": [{"context": "netlify", "state": "error", "target_url": "https://n/1"}]})
        if path == "/repos/o/r/pulls/3/merge":
            asked = json.loads(request.content)
            tried.append(asked)
            if asked["merge_method"] == "merge":
                return httpx.Response(405, json={"message": "Merge commits are not allowed on this repository."})
            return httpx.Response(200, json={"sha": "m1", "merged": True})
        return httpx.Response(404, json={"message": "Not Found"})

    github = GitHub()
    github.http = httpx.Client(headers=github.http.headers, transport=httpx.MockTransport(answer))
    assert [(check["name"], check["state"]) for check in github.checks("t", "o/r", "abc")] == [
        ("build", "passed"), ("lint", "skipped"), ("tests", "pending"), ("deploy", "failed"), ("netlify", "failed")]
    merged = github.merge("t", "o/r", 3, "abc", {"allow_rebase_merge": False})
    assert (merged["sha"], merged["method"]) == ("m1", "squash")
    assert tried == [{"sha": "abc", "merge_method": "merge"}, {"sha": "abc", "merge_method": "squash"}], (
        "the head is pinned on every try, and a way the repository turns off is never tried")


def test_the_github_client_speaks_the_apps_token_and_installation_endpoints():
    """The real `GitHub` over a recorded GitHub: the grant, its refresh, and the installations a user token lists."""
    seen: list[httpx.Request] = []
    pages = {1: [{"id": n} for n in range(100)], 2: [{"id": 100}]}

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        path = request.url.path
        if path == "/login/oauth/access_token":
            form = parse_qs(request.content.decode())
            if form.get("refresh_token") == ["ghr_dead"]:
                return httpx.Response(200, json={"error": "bad_refresh_token", "error_description": "The refresh token passed is incorrect or expired."})
            return httpx.Response(200, json={"access_token": "ghu_new", "expires_in": 28800, "refresh_token": "ghr_new",
                                             "refresh_token_expires_in": 15897600, "scope": "", "token_type": "bearer"})
        if path == "/user/installations":
            page = int(request.url.params["page"])
            return httpx.Response(200, json={"total_count": 101, "installations": pages[page]})
        if path == "/user/installations/7/repositories":
            return httpx.Response(200, json={"total_count": 1, "repositories": [{"full_name": "o/r"}]})
        return httpx.Response(404, json={"message": "Not Found"})

    github = GitHub()
    github.http = httpx.Client(headers=github.http.headers, transport=httpx.MockTransport(answer))
    grant = Grant("ghu_new", "", 28800, "ghr_new", 15897600)
    assert github.exchange("Iv1.app", "secret", "code", "https://api.example.test/v1/github/callback") == grant
    assert parse_qs(seen[-1].content.decode()) == {"client_id": ["Iv1.app"], "client_secret": ["secret"], "code": ["code"],
                                                   "redirect_uri": ["https://api.example.test/v1/github/callback"]}
    assert github.refresh("Iv1.app", "secret", "ghr_old") == grant
    assert parse_qs(seen[-1].content.decode()) == {"client_id": ["Iv1.app"], "client_secret": ["secret"],
                                                   "grant_type": ["refresh_token"], "refresh_token": ["ghr_old"]}
    with pytest.raises(GitHubError) as refused:
        github.refresh("Iv1.app", "secret", "ghr_dead")
    assert refused.value.status == 401 and "incorrect or expired" in refused.value.message, "GitHub refuses in a 200's body"

    seen.clear()
    assert [found["id"] for found in github.installations("ghu_new")] == list(range(101))
    assert [request.url.params["page"] for request in seen] == ["1", "2"], "every page, until a short one"
    assert {request.headers["authorization"] for request in seen} == {"Bearer ghu_new"}
    assert github.installation_repositories("ghu_new", 7, 50) == [{"full_name": "o/r"}]

    authorize = urlsplit(GitHub.authorize_url("Iv1.app", "https://api.example.test/v1/github/callback", "s"))
    assert "scope" not in parse_qs(authorize.query)
    epic = parse_qs(urlsplit(GitHub.authorize_url("Ov23.epic", "https://api.example.test/v1/epic/callback", "s", "read:packages")).query)
    assert epic["scope"] == ["read:packages"]
    assert GitHub.install_url("moody-studio", "a.b") == "https://github.com/apps/moody-studio/installations/new?state=a.b"


def test_skills_are_chosen_by_discipline_and_keep_their_reference_files_beside_them(tmp_path):
    folder, _ = write_definitions(tmp_path)
    skills = read_skills(folder)
    media = [skill.name for skill in skills_for(skills, CATALOG, "media")]
    music = [skill.name for skill in skills_for(skills, CATALOG, "music")]
    games = [skill.name for skill in skills_for(skills, CATALOG, "games")]
    assert media == ["filmcraft", "studio-basics"] and music == ["songwriting", "studio-basics"] and games == ["studio-basics"]
    film = next(skill for skill in skills if skill.name == "filmcraft")
    assert film.description == "Editing films in FilmCraft." and film.body.startswith("Cut on action.")
    assert "FILMCRAFT-REFERENCE-TEXT" not in film.body, "a reference file is no part of a skill's text"
    assert (film.directory / "references" / "color.md").read_text() == REFERENCE


def test_a_skill_for_every_discipline_is_read_for_every_project_whatever_it_is_named(tmp_path):
    for name, body in {
        **SKILLS,
        # Named after an engine, which alone would keep it to that engine's disciplines
        "blender": "---\ndescription: Running a production.\ndisciplines: all\n---\nALWAYS-SKILL-TEXT\n",
    }.items():
        (tmp_path / name).mkdir()
        (tmp_path / name / "SKILL.md").write_text(body)
    (tmp_path / "README.md").write_text("# Writing a skill\n\nNOT-A-SKILL")
    skills = read_skills(tmp_path)
    assert [skill.name for skill in skills] == ["blender", "filmcraft", "songwriting", "studio-basics"], "a file beside the skills is none"
    for discipline in CATALOG.disciplines:
        assert "blender" in [skill.name for skill in skills_for(skills, CATALOG, discipline)], discipline
    assert [skill.name for skill in skills_for(skills, CATALOG, "music")] == ["blender", "songwriting", "studio-basics"]


def test_the_studio_skill_is_read_for_every_project_and_names_only_tools_the_agent_has():
    skills = read_skills(skills_directory())
    studio_skill = next(skill for skill in skills if skill.name == "studio")
    for discipline in CATALOG.disciplines:
        assert "studio" in [skill.name for skill in skills_for(skills, CATALOG, discipline)], discipline
    named = set(re.findall(r"`((?:engine|unreal|github|library|generate)_[a-z_]+|ask_user|update_plan|filmcraft)[`(]", studio_skill.body))
    assert {"engine_call", "engine_files", "engine_show", "engine_exec", "engine_start", "engine_stop"} <= named
    assert named <= set(TOOL_NAMES), f"the skill names tools the agent does not have: {named - set(TOOL_NAMES)}"
    assert "handoff/" in studio_skill.body and studio_skill.directory == skills_directory() / "studio"


PRICE_TALK = r"\b(price|prices|cost|costs|credit|credits|budget|budgets|spending money)\b"
# The tools a text on working with files and models may name, as the skills write a call
WORK_TOOLS = r"`((?:engine|library|generate|fal|media)_[a-z_]+|workspace|preview|video_frame|audio_stems)[`(]"


def written_calls(text: str) -> list[tuple[str, set[str], bool]]:
    """The tool calls a skill or a subagent's prompt writes, each as its tool, the parameters it names, and whether it is whole.

    A call is whole when it is a line of a ```text block, which is one a reader copies, so it carries
    every required parameter; a call in a sentence (`preview(engine_id: "workspace", path)`) names
    only the parameters the sentence is about.
    """
    calls = []
    for block in re.findall(r"```text\n(.*?)```", text, re.S):
        for line in filter(None, map(str.strip, block.splitlines())):
            call = ast.parse(line, mode="eval").body
            assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and not call.args, line
            calls.append((call.func.id, {keyword.arg for keyword in call.keywords}, True))
    for name, arguments in re.findall(r"`([a-z_]+)\(([^`]*)\)`", " ".join(text.split())):
        if name in SPECS:
            calls.append((name, set(re.findall(r"(?:^|,)\s*([a-z_]+)", arguments)), False))
    return calls


def assert_calls_fit_the_tools(text: str, expected: set[str]) -> None:
    """Every call `text` writes names a tool, only that tool's parameters, and, where it is whole, all the required ones."""
    calls = written_calls(text)
    assert expected <= {name for name, _, _ in calls}, expected - {name for name, _, _ in calls}
    for name, parameters, whole in calls:
        schema = SPECS[name]["input_schema"]
        assert parameters <= set(schema["properties"]), f"{name} takes no {parameters - set(schema['properties'])}"
        assert not whole or set(schema.get("required", [])) <= parameters, f"{name} is written without {set(schema.get('required', [])) - parameters}"


CUTROOM_SCRIPTS = Path(__file__).resolve().parents[2] / "addons" / "modal" / "cutroom" / "scripts"


def assert_cutroom_commands_exist(text: str, expected: set[str] | frozenset[str] = frozenset()) -> None:
    """Every `cutroom NAME` the text runs is a script of the Cut Room's, by the name `cutroom` runs it under, and
    it runs at least the `expected` ones.

    `cutroom` (`addons/modal/cutroom/run.sh`) runs `scripts/NAME.py`, `inspect` being `inspect_media.py`, and
    `versions` is its own; a name in capitals is a placeholder.
    """
    named = set(re.findall(r"\bcutroom ([a-z_]+)\b", text))
    assert expected <= named, expected - named
    missing = {name for name in named - {"versions"}
               if not (CUTROOM_SCRIPTS / f"{'inspect_media' if name == 'inspect' else name}.py").is_file()}
    assert not missing, f"no Cut Room script runs as cutroom {missing}"


def test_the_studio_skill_sends_the_agent_to_one_method_for_exact_work_on_picture_and_sound():
    studio_skill = next(skill for skill in read_skills(skills_directory()) if skill.name == "studio")
    references = {f"references/{path.name}" for path in (studio_skill.directory / "references").glob("*.md")}
    assert set(re.findall(r"\]\((references/[a-z-]+\.md)\)", studio_skill.body)) == references, "every reference is one the body sends the agent to"
    assert "(references/footage.md)" in studio_skill.description, "the description says when the method is read"
    start = studio_skill.body.index("## Exact work on picture and sound")
    section = studio_skill.body[start : studio_skill.body.index("\n## ", start)]
    assert "[references/footage.md](references/footage.md)" in section and "not a recipe for one kind of job" in " ".join(section.split())
    workspace_start = studio_skill.body.index("## Your workspace")
    workspace = studio_skill.body[workspace_start : studio_skill.body.index("\n## ", workspace_start)]
    assert "](#exact-work-on-picture-and-sound)" in workspace, "the workspace's section points to the rule rather than repeating it"
    footage = (studio_skill.directory / "references" / "footage.md").read_text()
    named = set(re.findall(WORK_TOOLS, footage))
    assert {"workspace", "preview", "library_keep", "engine_import", "fal_model"} <= named <= set(TOOL_NAMES), named - set(TOOL_NAMES)
    assert_calls_fit_the_tools(footage, {"library_keep", "fal_run", "engine_import", "library_look"})
    assert_cutroom_commands_exist(footage, {"offsets", "splice", "composite", "same", "lag"})
    for path in [studio_skill.directory / "SKILL.md", *(studio_skill.directory / "references").glob("*.md")]:
        assert_cutroom_commands_exist(path.read_text())
    assert not re.search(r"\b(?:offsets|splice|composite|same|lag)\.py\b", footage), \
        "the method's commands are run as the Cut Room's, never written out as scripts"
    assert not re.search(PRICE_TALK, footage, re.I), "no price talk"
    assert not re.search(r"@(Image|Video|Audio)\d", footage), "a model's own names for its references are the tools' to write"


def test_the_maker_holds_a_shell_the_models_and_its_own_eyes_and_reads_the_method(studio):
    skills = deployed_skills()
    agent = Agent.for_deployment(studio.sessions)
    for discipline in CATALOG.disciplines:
        offered = {subagent.name: subagent for subagent in agent.subagents({"discipline": discipline}, skills_for(skills, CATALOG, discipline))}
        maker = offered["maker"]
        assert {"workspace", "preview", "library_look", "library_keep", "engine_import", "generate_image", "generate_video",
                "fal_model", "fal_run", "media_edit"} <= set(maker.tools), discipline
        assert not {"engine_start", "engine_stop", "engine_show", "ask_user", "update_plan"} & set(maker.tools), "engines and the person stay with the agent"
        assert maker.skills == ("studio",) and maker.tier == "balanced", "it reads the method where the agent does"
    definition = next(one for one in read_agents(agents_directory()) if one.name == "maker")
    sent_to = set(re.findall(r"`(references/[a-z-]+\.md)`", definition.prompt))
    assert {"references/footage.md", "references/generation.md"} <= sent_to
    assert all((skills_directory() / "studio" / reference).is_file() for reference in sent_to), "each file it is sent to is one of the skill it reads"
    named = set(re.findall(WORK_TOOLS, definition.prompt))
    assert {"workspace", "preview", "library_keep", "engine_import", "media_edit"} <= named <= set(maker.tools), named - set(maker.tools)
    assert_calls_fit_the_tools(definition.prompt, {"workspace", "preview", "library_keep", "engine_import", "fal_model", "fal_run"})
    assert not re.search(PRICE_TALK, definition.prompt + definition.description, re.I), "no price talk"
    prompt = " ".join(definition.prompt.split())
    assert "`confirmed: true`" in prompt and "never through `fal_run`" in prompt, "a voice or a likeness goes through the tool that holds the person's word"
    assert "notes.md" in prompt and "You never approve your own work" in prompt
    assert_cutroom_commands_exist(definition.prompt)


def test_the_skills_say_the_cut_rooms_commands_run_on_the_workspace_and_when_the_cut_room_is_started_instead():
    skills = {skill.name: skill for skill in read_skills(skills_directory())}
    studio_body = skills["studio"].body
    start = studio_body.index("## Your workspace")
    workspace = " ".join(studio_body[start : studio_body.index("\n## ", start)].split())
    assert "`cutroom NAME`" in workspace and "earlier version of a built-in command" in workspace, \
        "the workspace's own section says the Cut Room's commands are there and a person's copy of one is older"
    cutroom = skills["cutroom"].body
    rule = cutroom.index("## Your workspace or the Cut Room")
    assert rule < cutroom.index("## The engine") and "](#your-workspace-or-the-cut-room)" in cutroom, "the rule is stated once, and linked"
    section = cutroom[rule : cutroom.index("\n## ", rule)]
    named = set(re.findall(r"`((?:engine|library)_[a-z_]+|workspace|preview)[`(]", section))
    assert {"engine_start", "engine_exec", "engine_stop", "workspace"} <= named <= set(TOOL_NAMES), named - set(TOOL_NAMES)
    assert "Your workspace or the Cut Room" in workspace, "the studio skill points to the rule rather than repeating it"


def test_no_skill_tells_the_agent_that_a_screen_shows_a_log_or_a_terminal():
    stale = (
        "a log of every", "log of commands", "log of every `cutroom` command", "following the commands",
        "commands on its Screen", "which is all there is to watch", "desktop's terminal",
    )
    for path in sorted(skills_directory().rglob("*.md")):
        text = " ".join(path.read_text(encoding="utf-8").split()).lower()
        for said in stale:
            assert said.lower() not in text, f"{path.relative_to(skills_directory())} says {said!r}"
    skills = {skill.name: " ".join(skill.body.split()) for skill in read_skills(skills_directory())}
    for name in ("studio", "cutroom", "hyperframes"):
        assert "never open, start, or ask for a terminal window" in skills[name], name
        assert "newest picture or video in the project folder" in skills[name], name


def test_the_video_skill_sends_the_agent_to_its_research_reference_whose_calls_are_treg_tools_with_a_ceiling():
    video = next(skill for skill in read_skills(skills_directory()) if skill.name == "video")
    linked = set(re.findall(r"\]\((references/[a-z-]+\.md)\)", video.body))
    assert "references/radar.md" in linked, "the research reference is one the body sends the agent to"
    radar = (video.directory / "references" / "radar.md").read_text()
    calls = re.findall(r"treg_call\(tool=\"[a-z0-9._-]+\",.*?\)", radar, re.DOTALL)
    assert len(calls) >= 5 and all("max_usd=" in call for call in calls), "each recipe is a treg call that bounds what it spends"
    assert {"treg_search", "treg_tool", "treg_call"} <= set(TOOL_NAMES) and "`research` subagent" in radar
    assert "403" in radar and "Never promise to fetch it" in radar, "no recipe fetches a YouTube video's file"


def test_the_store_sends_a_read_again_after_a_server_error_or_a_failed_request_and_never_a_write():
    failures: dict[str, list[Any]] = {}
    sent: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        path = request.url.raw_path.decode().split("?")[0]
        sent.append(f"{request.method} {path}")
        pending = failures.get(path, [])
        failure = pending.pop(0) if pending else None
        if isinstance(failure, Exception):
            raise failure
        if failure is not None:
            return httpx.Response(failure, json={"code": "57014", "message": "canceling statement due to statement timeout"})
        return httpx.Response(200, json=[{"id": 1, "entry": {}}])

    store = Store("https://project.example.test", "sb_secret_key")
    store.http = httpx.Client(base_url="https://project.example.test", transport=httpx.MockTransport(answer))
    store.RETRY_SECONDS = 0
    page = "/rest/v1/rpc/moody_transcript_page"

    failures["/rest/v1/projects"] = [500, httpx.ConnectError("refused")]
    assert store.rows("projects", id="eq.p") == [{"id": 1, "entry": {}}] and len(sent) == 3
    failures[page] = [503, httpx.ReadTimeout("timed out")]
    assert store.rpc("moody_transcript_page", p_after=0) == [{"id": 1, "entry": {}}] and len(sent) == 6
    failures["/rest/v1/rpc/moody_transcript_start"] = [500]
    assert store.rpc("moody_transcript_start", p_session="s") == [{"id": 1, "entry": {}}] and len(sent) == 8

    sent.clear()
    failures["/rest/v1/projects"] = [500, 500, 500, 500]
    with pytest.raises(httpx.HTTPStatusError):
        store.rows("projects", id="eq.p")
    failures[page] = [httpx.ConnectError("refused")] * 4
    with pytest.raises(httpx.ConnectError):
        store.rpc("moody_transcript_page", p_after=0)
    assert len(sent) == 2 * Store.READ_ATTEMPTS, "a failure that persists stands after a bounded number of attempts"

    sent.clear()
    failures["/rest/v1/rpc/moody_append_transcript"] = [500]
    with pytest.raises(httpx.HTTPStatusError):
        store.rpc("moody_append_transcript", p_entries=[])
    failures["/rest/v1/project_events"] = [500]
    with pytest.raises(httpx.HTTPStatusError):
        store.insert("project_events", {"kind": "text"})
    failures["/rest/v1/projects"] = [400]
    with pytest.raises(httpx.HTTPStatusError):
        store.rows("projects", id="eq.p")
    assert len(sent) == 3, "a write is sent once, and so is a read the Data API refuses as malformed"


def test_the_store_speaks_the_data_and_storage_apis():
    """The real `Store` over a recorded Supabase: the paths, filters, and headers each call sends."""
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        path = request.url.raw_path.decode().split("?")[0]
        if path == "/storage/v1/object/sign/library":
            return httpx.Response(200, json=[
                {"path": "u/p/a.png", "signedURL": "/object/sign/library/u/p/a.png?token=t", "error": None},
                {"path": "u/p/gone.png", "signedURL": None, "error": "Object not found"},
            ])
        if path == "/storage/v1/object/list/library":
            folder = json.loads(request.content)["prefix"]
            listing = [{"name": "a.png", "id": "1"}, {"name": "shots", "id": None}] if folder == "u/p" else [{"name": "b.mp4", "id": "2"}]
            return httpx.Response(200, json=listing)
        if path == "/rest/v1/agent_transcripts":
            offset = int(request.url.params["offset"])
            return httpx.Response(200, json=[{"id": n} for n in range(offset, min(offset + 1000, 1500))])
        if path == "/rest/v1/github_connections":
            return httpx.Response(201, json=[json.loads(request.content)])
        if path == "/rest/v1/project_events" and request.method == "POST":
            kind = json.loads(request.content)["kind"]
            if kind == "browser_claim":
                return httpx.Response(409, json={"code": "23505", "message": 'duplicate key value violates unique constraint "project_events_browser_claim"'})
            if kind == "text":
                return httpx.Response(409, json={"code": "23503", "message": "violates foreign key constraint"})
        if path == "/rest/v1/project_events":
            return httpx.Response(200, json=[])
        return httpx.Response(200, json={})

    store = Store("https://project.example.test", "sb_secret_key")
    store.http = httpx.Client(base_url="https://project.example.test", headers=store.http.headers, transport=httpx.MockTransport(answer))

    store.upload("library", "u/p/front view.png", b"png", "image/png")
    upload = seen[-1]
    assert upload.method == "POST" and upload.url.raw_path == b"/storage/v1/object/library/u/p/front%20view.png"
    assert upload.headers["x-upsert"] == "true" and upload.headers["content-type"] == "image/png" and upload.content == b"png"
    assert upload.headers["apikey"] == "sb_secret_key" and "authorization" not in upload.headers, "a secret key is never a bearer token"

    links = store.sign("library", ["u/p/a.png", "u/p/gone.png"], 3600)
    assert links == {"u/p/a.png": "https://project.example.test/storage/v1/object/sign/library/u/p/a.png?token=t"}
    assert json.loads(seen[-1].content) == {"expiresIn": 3600, "paths": ["u/p/a.png", "u/p/gone.png"]}
    link = links["u/p/a.png"]
    assert store.signed_path("library", link) == store.signed_path("library", f"{link}&download=a.png") == "u/p/a.png"
    assert store.signed_path("library", link.replace("a.png", "front%20view.png")) == "u/p/front view.png"
    for other in (link.replace("project.", "elsewhere."), link.replace("/sign/", "/public/"), "u/p/a.png", ""):
        assert store.signed_path("library", other) is None, other
    assert store.signed_path("pictures", link) is None, "a link reads the bucket it was signed for"

    store.remove_prefix("library", "u/p")
    removal = seen[-1]
    assert removal.method == "DELETE" and json.loads(removal.content) == {"prefixes": ["u/p/a.png", "u/p/shots/b.mp4"]}

    assert len(store.every("agent_transcripts", project_id="eq.p", order="id.asc")) == 1500
    assert [request.url.params["offset"] for request in seen[-2:]] == ["0", "1000"]

    store.upsert("github_connections", {"user_id": "u", "login": "x"}, on_conflict="user_id")
    assert seen[-1].url.params["on_conflict"] == "user_id"
    assert seen[-1].headers["prefer"] == "resolution=merge-duplicates,return=representation"

    # A row a unique index refuses is told apart from every other refusal, since it is how a race is decided
    with pytest.raises(Taken):
        store.insert("project_events", {"project_id": "p", "kind": "browser_claim", "data": {"request": "r", "client": "tab-1"}})
    with pytest.raises(httpx.HTTPStatusError):
        store.insert("project_events", {"project_id": "gone", "kind": "text", "data": {}})
    store.rows("project_events", project_id="eq.p", kind="eq.browser_claim", **{"data->>request": "eq.r"})
    assert dict(seen[-1].url.params) == {"project_id": "eq.p", "kind": "eq.browser_claim", "data->>request": "eq.r"}


def test_fal_runs_a_generation_through_its_queue_and_prices_it():
    """The real `Fal` over a recorded fal: submit, poll the URLs fal gave, fetch, cancel when stopped, and price."""
    seen: list[httpx.Request] = []
    queue = "https://queue.fal.run/fal-ai/nano-banana-pro/requests/r1"
    prices = {
        "fal-ai/nano-banana-pro": ("0.15", "images"),
        "bytedance/seedream/v5.5/edit": ("0.03", "units"),
        "bytedance/seedance-2.5/reference-to-video": ("0.0214", "1000 tokens"),
        "fal-ai/other-video": ("0.014", "megapixels"),
    }

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        url = str(request.url)
        if request.method == "POST" and url.startswith("https://queue.fal.run/"):
            return httpx.Response(200, json={"request_id": "r1", "status_url": f"{queue}/status", "response_url": queue,
                                             "cancel_url": f"{queue}/cancel"})
        if url == f"{queue}/status":
            return httpx.Response(200, json={"status": "COMPLETED"})
        if url == queue:
            return httpx.Response(200, json={"images": [{"url": "https://v3.fal.media/files/out.png"}]})
        if request.url.path == "/v1/models/pricing":
            model = request.url.params["endpoint_id"]
            if model not in prices:
                return httpx.Response(404, json={"error": {"type": "not_found", "message": "no such model"}})
            price, unit = prices[model]
            return httpx.Response(200, json={"prices": [{"endpoint_id": model, "unit_price": float(price), "unit": unit, "currency": "USD"}]})
        if request.url.path == "/v1/models/pricing/estimate":
            return httpx.Response(200, json={"estimate_type": "historical_api_price", "total_cost": 2.5, "currency": "USD"})
        return httpx.Response(200, json={})

    fal = Fal("fal-key")
    fal.http = httpx.Client(headers=fal.http.headers, transport=httpx.MockTransport(answer))
    assert fal.run("fal-ai/nano-banana-pro", {"prompt": "a lighthouse"}, lambda: True, 60) == (
        {"images": [{"url": "https://v3.fal.media/files/out.png"}]}, None), "an answer that names no billed units says none"
    submit, status, result = seen
    assert str(submit.url) == "https://queue.fal.run/fal-ai/nano-banana-pro" and json.loads(submit.content) == {"prompt": "a lighthouse"}
    assert submit.headers["authorization"] == "Key fal-key" and str(status.url) == f"{queue}/status" and str(result.url) == queue

    seen.clear()
    with pytest.raises(GenerationStopped):
        fal.run("fal-ai/nano-banana-pro", {"prompt": "a lighthouse"}, lambda: False, 60)
    assert [(request.method, str(request.url)) for request in seen][1:] == [("PUT", f"{queue}/cancel")], "a stopped turn cancels what it queued"

    assert fal.cost("fal-ai/nano-banana-pro", {"image": 2}) == 0.3
    assert fal.cost("bytedance/seedream/v5.5/edit", {"image": 2, "unit": 2}) == 0.06, "priced per output"
    tokens = video_kilotokens("720p", "16:9", 4)
    assert tokens == 86.4, "720p 16:9 is 21,600 tokens a second"
    assert video_kilotokens("720p", "9:16", 4) == tokens and video_kilotokens("720p", "auto", 4) == tokens
    assert fal.cost("bytedance/seedance-2.5/reference-to-video", {"video": 1, "second": 4, "1000 token": tokens}) == 1.849
    assert fal.cost("fal-ai/other-video", {"video": 1, "second": 6}) == 2.5, "priced in a unit the call does not count: fal's estimate"
    assert fal.cost("unknown/model", {"image": 1}) is None, "a price fal does not give is left out"


# fal's whole catalog, through the agent's tools

FAL_KEY = "fal-key-of-the-tests"


@pytest.fixture
def fal_catalog(studio: SimpleNamespace) -> ScriptedFal:
    """fal stood in for by its catalog, schemas, prices, and queue (`scripted_fal.py`), behind a real `Fal`."""
    scripted = ScriptedFal()
    studio.agent.generator = Fal(FAL_KEY, transport=scripted.transport)
    return scripted


def picture_entry(studio: SimpleNamespace, project_id: str, tag: str, name: str) -> dict[str, Any]:
    """A library entry with one picture, as a person's upload or an earlier generation leaves one."""
    project = studio.store.tables["projects"][project_id]
    row, _ = studio.sessions.upsert_asset(project, "References", name, tag, "", None)
    return studio.sessions.store_media(project, row, b"\x89PNG picture", "image/png", f"{tag.lstrip('@')}.png")


def ended(client: TestClient, project_id: str) -> list[dict[str, Any]]:
    """The `tool_end` of each call of a project's agent, in order."""
    return [e["data"] for e in events(client, project_id)["events"] if e["kind"] == "tool_end"]


def test_a_fault_of_the_code_reaches_the_model_and_never_the_page(studio, monkeypatch):
    """A call that breaks inside is said plainly on the page, while the model reads what broke."""
    film = new_project(studio.client)

    def broken(*_: Any, **__: Any) -> None:
        raise AttributeError("'NoneType' object has no attribute 'price'")

    monkeypatch.setattr(studio.agent, "tool_library_list", broken)
    listed = use("library_list")
    studio.model.script(reply(listed), reply(say("I'll look again.")))
    message(studio.client, film["id"], "What do we have?")
    (end,) = ended(studio.client, film["id"])
    assert not end["ok"] and end["summary"] == OUR_FAULT
    assert "has no attribute 'price'" in tool_results(studio.model.requests[1])[listed["id"]]["content"]


def test_fal_models_and_fal_model_read_fals_live_catalog_with_the_tool_that_runs_each_and_never_a_price(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    search, three_d = use("fal_models", query="gpt image 2.5"), use("fal_models", category="text-to-3d", limit=5)
    edit, boat, live = use("fal_model", endpoint=EDIT), use("fal_model", endpoint=TEXT_TO_3D), use("fal_model", endpoint=REALTIME)
    unknown = use("fal_model", endpoint="openai/gpt-2.5")
    model.script(reply(search, three_d, edit, boat, live, unknown), reply(say("Found it.")))
    message(client, film["id"], "Use GPT-2.5")
    results = tool_results(model.requests[1])

    listed = json.loads(results[search["id"]]["content"])["models"]
    assert listed[0] == {"endpoint": TEXT_TO_IMAGE, "name": "GPT Image 2.5 Flare Text to Image", "category": "text-to-image",
                         "description": "OpenAI's default image model.", "status": "active", "tool": "generate_image"}
    assert [one["endpoint"] for one in listed[1:3]] == [EDIT, SUNBURST]
    assert [(one["endpoint"], one["tool"]) for one in json.loads(results[three_d["id"]]["content"])["models"]] == [(TEXT_TO_3D, "fal_run")]

    read = json.loads(results[edit["id"]]["content"])
    assert (read["endpoint"], read["tool"], read["makes"]) == (EDIT, "generate_image", ["image"])
    assert not any("price" in result["content"] or "credit" in result["content"] for result in results.values()), (
        "the agent is told no price: a model told what each call costs sizes the work to it")
    assert read["generate_arguments"] == {"prompt": "prompt", "references": {"image": "image_urls"}, "count": "num_images",
                                          "aspect_ratio": "image_size"}
    inputs = {field["name"]: field for field in read["inputs"]}
    assert inputs["image_urls"]["max_items"] == 16 and inputs["image_urls"]["required"] and inputs["num_images"]["max"] == 10
    assert read["outputs"] == {"images": "list of image files"} and "cannot_run" not in read
    read = json.loads(results[boat["id"]]["content"])
    assert (read["tool"], read["makes"], read["generate_arguments"]) == ("fal_run", ["image", "model"], None)
    read = json.loads(results[live["id"]]["content"])
    assert read["tool"] is None and "runs in real time" in read["cannot_run"]
    assert results[unknown["id"]]["is_error"] and results[unknown["id"]]["content"].startswith(
        f"fal has no endpoint 'openai/gpt-2.5'. Its closest: {TEXT_TO_IMAGE} (GPT Image 2.5 Flare Text to Image, text-to-image)")
    starts = {e["data"]["call_id"]: e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"}
    assert [starts[call["id"]] for call in (search, three_d, edit)] == [
        "Searching the models for gpt image 2.5", "Listing the text-to-3d models", "Reading about GPT Image 2.5 Flare"]

    # Out of reach, the catalog says so, and the presets still run
    fal_catalog.down = True
    model.script(reply(use("fal_models", query="something new")), reply(use("generate_image", prompt="A lamp")), reply(say("Done.")))
    message(client, film["id"], "Something new, then a lamp")
    down, lamp = ended(client, film["id"])[-2:]
    assert not down["ok"] and "The model catalog could not be reached" in down["summary"] and "The presets still work" in down["summary"]
    assert lamp["ok"] and lamp["summary"] == "1 image, about 11 credits"


def test_the_agent_is_told_no_money_until_the_person_asks_and_credits_then_answers_with_the_balance_and_the_latest_charges(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    before = studio.store.profiles[ALICE.id]["credits"]
    lamp, balance = use("generate_image", prompt="A lamp"), use("credits")
    model.script(reply(lamp), reply(balance), reply(say("You have plenty left.")))
    message(client, film["id"], "A lamp, and how many credits do I have left?")

    state = turn_state(model.requests[0])
    assert "credit" not in state.lower() and str(int(before)) not in state, "the turn starts with no balance to size the work to"
    made = tool_results(model.requests[1])[lamp["id"]]["content"]
    assert made.startswith("Generated 1 image.") and "credit" not in made, "a generation tells the agent no charge"
    (charged,) = [end for end in ended(client, film["id"]) if end["call_id"] == lamp["id"]]
    assert charged["summary"] == "1 image, about 11 credits", "the page line still says what it cost"
    answered = json.loads(tool_results(model.requests[2])[balance["id"]]["content"])
    assert answered == {"credits": int(before - charged["credits"]), "latest_charges": [{"what": charged["summary"], "credits": charged["credits"]}]}
    assert SPECS["credits"]["description"].startswith("Only when the person asks about their credits or what something cost")
    starts = {e["data"]["call_id"]: e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"}
    assert starts[balance["id"]] == "Checking your credits"


def test_generate_image_runs_a_named_fal_endpoint_with_its_references_on_the_edit_that_takes_them(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    render = picture_entry(studio, film["id"], "@render", "Courtyard render")
    mood = picture_entry(studio, film["id"], "@mood", "Mood board")
    call = use("generate_image", prompt="Keep @render exactly; the light of @mood at dusk.", references=["@render", "@mood"],
               model=TEXT_TO_IMAGE, aspect_ratio="16:9", count=2, input={"quality": "medium"},
               save_to={"section": "Views", "name": "Courtyard, dusk", "tag": "@dusk"})
    direct = use("generate_image", prompt="@render at noon", references=["@render"], model=EDIT)
    model.script(reply(call), reply(direct), reply(say("Done.")))
    message(client, film["id"], "GPT-2.5, from the render, at dusk")

    (ran, sent), (again, _) = fal_catalog.runs
    assert ran == again == EDIT, "the text-to-image endpoint takes no references: its edit ran with them"
    links = sent["image_urls"]
    assert render["media"][0]["path"] in links[0] and mood["media"][0]["path"] in links[1], "first reference first"
    assert sent == {"prompt": "Keep @Image1 exactly; the light of @Image2 at dusk.\n\n@Image1 is Courtyard render. @Image2 is Mood board.",
                    "image_urls": links, "num_images": 2, "image_size": "landscape_16_9", "quality": "medium", "sync_mode": False}

    results = tool_results(model.requests[1])
    told = results[call["id"]]["content"]
    facts = json.loads(told.splitlines()[1])
    assert (facts["model"], facts["saved_to"]) == (EDIT, "@dusk") and "credit" not in told
    assert told.splitlines()[2] == f"{TEXT_TO_IMAGE} takes no references, so {EDIT}, its sibling that does, ran with them."
    assert len(tool_results(model.requests[2])[direct["id"]]["content"].splitlines()) == 2, "an edit given references is no swap"
    swapped, kept = ended(client, film["id"])
    assert (swapped["summary"], len(swapped["media"])) == ("2 images saved to @dusk, about 15 credits", 2)
    assert kept["summary"] == "1 image, about 15 credits", "fal's estimate of a call, where its price is in units no call counts"
    title = next(e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start")
    assert title == "Generating 2 images on GPT Image 2.5 Flare"
    dusk = next(a for a in client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"] if a["tag"] == "@dusk")
    assert [m["kind"] for m in dusk["media"]] == ["image", "image"]


def test_an_endpoint_fal_does_not_run_or_an_input_its_schema_refuses_is_refused_before_anything_is_spent(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@render", "Courtyard render")
    refusals = [
        (use("generate_image", prompt="p", model="openai/gpt-2.5"), "There is no model openai/gpt-2.5. Its closest: GPT Image 2.5 Flare"),
        (use("generate_image", prompt="p", model="GPT-2.5"), "model is nano-banana-2, best, quick, or storyboard, or a model id like GPT Image 2.5 Flare"),
        (use("generate_image", prompt="p", model=RETIRED), "Old Image is deprecated on the model service and does not run. Its closest:"),
        (use("generate_image", prompt="p", model=TEXT_TO_3D), f"{TEXT_TO_3D} is text-to-3d, not an endpoint that makes images: run it with fal_run"),
        (use("generate_image", prompt="p", model=EDIT, references=["@render"], input={"quality": "ultra"},
             save_to={"section": "Views", "name": "Never made", "tag": "@never"}), "quality: 'ultra' is not one of"),
        (use("generate_image", prompt="p", model=EDIT, references=["@render"], input={"qualty": "high"}), "qualty: "),
        (use("generate_image", prompt="p", model=EDIT, references=["@render"], input={"sync_mode": True}), "sync_mode hands the files back"),
        (use("generate_video", prompt="p", model=VIDEO, resolution="480p"), f"{VIDEO}'s resolution is one of 720p, 1080p, 4k"),
        (use("generate_image", prompt="p", model="best", input={"quality": "high"}), "input is for a fal endpoint id"),
        (use("fal_run", endpoint=REALTIME, input={}), f"{REALTIME} cannot run here: it runs in real time"),
        (use("fal_run", endpoint=TRAINER, input={"dataset_path": "/data"}), "requires dataset_path, a path on a machine of its own"),
        (use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a boat", "face_limit": 10}), "face_limit: 10 is less than the minimum of 1000"),
    ]
    model.script(*(reply(call) for call, _ in refusals), reply(say("Nothing ran.")))
    message(client, film["id"], "Try them all")
    ends = ended(client, film["id"])
    assert len(ends) == len(refusals)
    for end, (call, said) in zip(ends, refusals):
        assert not end["ok"] and media_models.shown(said) in end["summary"], (call["input"], end["summary"])
    assert fal_catalog.runs == [], "nothing was sent to fal's queue"
    assert "@never" not in [a["tag"] for a in client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]]


def test_fal_run_places_library_files_by_field_and_keeps_every_file_it_makes_and_what_it_says(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    render = picture_entry(studio, film["id"], "@render", "Courtyard render")
    fal_catalog.answers[IMAGE_TO_3D] = {"model_mesh": {"url": f"{FILES}/house.glb", "content_type": "model/gltf-binary"},
                                        "preview": {"url": "https://elsewhere.example/house.png"}, "note": "made from one view"}
    boat = use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a small wooden boat"},
               save_to={"section": "Props", "name": "Boat", "tag": "@boat"})
    house = use("fal_run", endpoint=IMAGE_TO_3D, input={"texture": True}, references={"image_url": ["@render"]})
    two = use("fal_run", endpoint=IMAGE_TO_3D, input={}, references={"image_url": ["@render", "@boat"]})
    wrong = use("fal_run", endpoint=IMAGE_TO_3D, input={}, references={"texture": ["@render"]})
    model.script(reply(boat), reply(house), reply(two), reply(wrong), reply(say("Done.")))
    message(client, film["id"], "A boat in 3D, and the house from the render")

    (first, made_from_words), (second, made_from_render) = fal_catalog.runs
    assert (first, made_from_words) == (TEXT_TO_3D, {"prompt": "a small wooden boat"})
    assert second == IMAGE_TO_3D and render["media"][0]["path"] in made_from_render["image_url"] and made_from_render["texture"] is True
    told = json.loads(tool_results(model.requests[1])[boat["id"]]["content"].splitlines()[1])
    assert told == {"model": TEXT_TO_3D, "saved_to": "@boat", "kept": ["file", "image"], "not_kept": [],
                    "answer": {"model_mesh": "<file>", "rendered_image": "<file>", "model_urls": {"glb": "<file>"}, "task_id": "task-1"}}
    told = json.loads(tool_results(model.requests[2])[house["id"]]["content"].splitlines()[1])
    assert told["kept"] == ["file"] and told["not_kept"] == ["preview: at elsewhere.example, not fal's, so not fetched"]
    assert told["answer"]["note"] == "made from one view"
    assert all(request.url.host != "elsewhere.example" for request in fal_catalog.requests)

    ends = ended(client, film["id"])
    assert ends[0]["summary"] == "2 files from H3.1 Text To 3d saved to @boat, about 39 credits"
    assert ends[1]["summary"] == "1 file from H3.1 Image To 3d, about 52 credits", "a 3D model is charged as a connector's work"
    assert not ends[2]["ok"] and ends[2]["summary"] == "references.image_url takes one tag, and 2 were given."
    assert not ends[3]["ok"] and ends[3]["summary"].endswith("those that do: image_url (image URL).")
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    kept = next(a for a in library if a["tag"] == "@boat")["media"]
    assert sorted((m["kind"], PurePosixPath(m["name"]).suffix) for m in kept) == [("file", ".glb"), ("image", ".png")]
    title = next(e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start")
    assert title == "Running H3.1 Text To 3d"


def test_generate_audio_and_generate_video_run_a_named_endpoint_with_each_argument_in_its_field(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    song = use("generate_audio", prompt="A slow piano theme", kind="music", instrumental=True, seconds=30, count=2, model=MUSIC,
               save_to={"section": "Sound", "name": "Theme", "tag": "@theme"})
    clip = use("generate_video", prompt="A boat at dawn", model=VIDEO, duration_seconds=6, aspect_ratio="9:16")
    model.script(reply(song), reply(clip), reply(say("Done.")))
    message(client, film["id"], "A theme, then the boat")
    assert fal_catalog.runs == [(MUSIC, {"prompt": "A slow piano theme", "music_length_ms": 30000, "force_instrumental": True})] * 2 + [
        (VIDEO, {"prompt": "A boat at dawn", "duration": 6, "aspect_ratio": "9:16"})]
    takes, shot = ended(client, film["id"])
    assert (takes["summary"], len(takes["media"])) == ("2 instrumentals saved to @theme, about 104 credits", 2)
    assert shot["summary"] == "1 video, about 48 credits", "fal's price a second times the length asked for"
    titles = [e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert titles == ["Generating 2 instrumentals on Music 2.5", "Generating a video on Kling 4"]


def test_a_generation_of_any_kind_runs_without_asking_and_is_charged_in_credits(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    picture_entry(studio, film["id"], "@render", "Courtyard render")
    calls = [use("generate_image", prompt="Keep @render", references=["@render"], model=TEXT_TO_IMAGE, count=2),
             use("generate_video", prompt="A boat at dawn", model=VIDEO, duration_seconds=6),
             use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a small wooden boat"})]
    model.script(*(reply(call) for call in calls), reply(say("Made.")))
    message(client, film["id"], "Two from the render, a clip, and a model of it")
    assert not any(e["kind"] == "approval" for e in events(client, film["id"])["events"]), "spending is never asked about"
    assert [run[0] for run in fal_catalog.runs] == [EDIT, VIDEO, TEXT_TO_3D], "an image given a reference runs on the edit endpoint"
    assert all(end["ok"] and end["summary"].endswith(" credits") for end in ended(client, film["id"])), "its cost is said in the result"
    assert len(tool_charges(studio)) == 3 and all(row["delta"] < 0 for row in tool_charges(studio)), "each is charged"

    # A model that is no endpoint id never reaches fal
    model.script(reply(use("generate_image", prompt="p", model="GPT-2.5")), reply(say("Not that.")))
    message(client, film["id"], "GPT-2.5 again")
    assert not ended(client, film["id"])[-1]["ok"] and len(fal_catalog.runs) == 3, (
        "a model that is no endpoint id is refused with fal's matches, and nothing is spent")


def test_the_presets_run_as_before_and_read_nothing_of_fals_catalog(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    render = picture_entry(studio, film["id"], "@render", "Courtyard render")
    model.script(reply(use("generate_image", prompt="@render at dusk", references=["@render"], aspect_ratio="16:9")),
                 reply(use("generate_audio", prompt="A slow theme", kind="music", instrumental=True)), reply(say("Done.")))
    message(client, film["id"], "A picture and a theme")
    (picture, sent), (song, played) = fal_catalog.runs
    link = sent["image_urls"][0]
    assert render["media"][0]["path"] in link
    assert (picture, sent) == image_arguments("nano-banana-2", "@Image1 at dusk\n\n@Image1 is Courtyard render.", [link], "16:9", 1)
    assert (song, played) == audio_arguments("music", "A slow theme", None, None, None, None)
    asked = {request.url.path for request in fal_catalog.requests if request.url.host in ("api.fal.ai", "fal.ai")}
    assert asked == {"/v1/models/pricing"}, "a preset reads no catalog and no schema: only fal's price"
    assert [end["summary"] for end in ended(client, film["id"])] == ["1 image, about 11 credits", "1 instrumental, about 8 credits"]


# treg's outside tools, through the agent's tools

TREG_TOKEN = "treg-token-of-the-tests"


@pytest.fixture
def treg_catalog(studio: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> ScriptedTreg:
    """treg stood in for by its catalog and calls (`scripted_treg.py`), behind a real `Treg`, its tasks asked after at once."""
    monkeypatch.setattr(treg_module, "POLL_LEAST_SECONDS", 0.0)
    monkeypatch.setattr(treg_module, "POLL_MOST_SECONDS", 0.0)
    scripted = ScriptedTreg()
    studio.agent.treg = Treg(TREG_TOKEN, transport=scripted.transport, resolve=scripted.resolve)
    return scripted


def test_treg_search_tool_and_call_reach_treg_through_the_control_plane_and_keep_what_a_call_makes(studio, treg_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    search = use("treg_search", query="tiktok profile")
    read = use("treg_tool", tool=PROFILE)
    profile = use("treg_call", tool=PROFILE, input={"handle": "mara"}, max_usd=0.01)
    picture = use("treg_call", tool=PICTURE, input={"input": {"prompt": "a lighthouse"}},
                  save_to={"section": "References", "name": "Lighthouse", "tag": "@lighthouse"})
    voice = use("treg_call", tool=VOICE, input={"voice_id": "v1", "text": "Hello"})
    page = use("treg_call", tool=READER, input={"url": "https://example.com/a"})
    model.script(reply(search), reply(read), reply(profile), reply(picture), reply(voice), reply(page), reply(say("Done.")))
    message(client, film["id"], "How big is Mara on TikTok? And a lighthouse")


    def told(step: int, call: dict[str, Any]) -> dict[str, Any]:
        return json.loads(tool_results(model.requests[step])[call["id"]]["content"])

    assert told(1, search)["tools"][0]["id"] == PROFILE
    assert told(2, read)["inputs"]["handle"]["required"] is True
    assert told(2, read)["price"] == {"usd": 0.002, "type": "per_call", "unit": "call"}, "treg's ceiling max_usd is set from, never credits"
    found = told(3, profile)
    assert found["answer"]["stats"]["followerCount"] == 12400 and "credits" not in found and "cost_is" not in found
    assert found["kept"] == [] and found["saved_to"] is None, "an answer of data keeps no file of the addresses it reports"
    made = told(4, picture)
    assert (made["kept"], made["saved_to"], made["answer"]) == (["image", "image"], "@lighthouse", treg_catalog.outputs)
    assert told(5, voice)["kept"] == ["audio"]
    read_page = told(6, page)
    assert "raw" not in read_page["answer"] and read_page["served_by"] == "firecrawl.scrape", "a routed answer without its raw copy"

    calls = {tool: request for tool, request in reversed(treg_catalog.calls)}
    assert all(request.headers["x-treg-token"] == TREG_TOKEN for _, request in treg_catalog.calls)
    assert calls[PROFILE].headers["x-treg-meta"] == f"customer={ALICE.id}, workspace={film['id']}, feature=moody"
    assert calls[PROFILE].headers["x-treg-route-max-cost"] == "0.0100" and calls[VOICE].headers["x-treg-route-max-cost"] == "0.2000"
    assert not any(request.url.host == "p16.tiktokcdn.example" for request in treg_catalog.requests)
    assert TREG_TOKEN not in json.dumps(model.requests, default=str), "the token never reaches the model"

    ends = ended(client, film["id"])
    assert [end["summary"] for end in ends] == [
        "1 tool for tiktok profile", PROFILE, f"{PROFILE}, under 1 credit",
        f"{PICTURE}, 2 files kept, under 1 credit", f"{VOICE}, 1 file kept, about 4 credits",
        f"{READER}, under 1 credit"]
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    assert [m["kind"] for m in next(a for a in library if a["tag"] == "@lighthouse")["media"]] == ["image", "image"]
    titles = [e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert titles[:3] == ["Searching the tools for tiktok profile", f"Reading {PROFILE}", f"Calling {PROFILE}"]


def test_a_treg_task_still_running_comes_back_pending_with_the_free_check_that_keeps_its_files_later(studio, treg_catalog, monkeypatch):
    client, model = studio.client, studio.model
    film = new_project(client)
    started = use("treg_call", tool=PICTURE, input={"input": {"prompt": "a lighthouse"}})
    model.script(reply(started), reply(say("Still running.")))
    monkeypatch.setattr(agent_module, "TREG_WAIT_SECONDS", 0)
    message(client, film["id"], "A lighthouse")
    pending = json.loads(tool_results(model.requests[1])[started["id"]]["content"])
    assert pending["pending"]["tool"] == STATUS and pending["pending"]["input"] == {"id": "prediction-1"}
    assert "cost_is" not in pending and "credits" not in pending and pending["kept"] == []
    assert ended(client, film["id"])[0]["summary"] == f"{PICTURE} (still running), under 1 credit reserved"

    treg_catalog.polls_before_done = 0
    checked = use("treg_call", tool=STATUS, input={"id": "prediction-1"}, save_to={"section": "References", "name": "Lighthouse"})
    model.script(reply(checked), reply(say("Kept.")))
    message(client, film["id"], "Is it done?")
    done = json.loads(tool_results(model.requests[-1])[checked["id"]]["content"])
    assert done["kept"] == ["image", "image"], "the status answer's files are kept where save_to asks"


def tool_charges(studio: SimpleNamespace) -> list[dict[str, Any]]:
    """The ledger's rows of tool calls' charges, in order."""
    return [row for row in studio.store.tables["credit_ledger"].values() if (row["reference"] or "").startswith("tool:")]


def test_a_turn_and_its_generation_run_on_the_weeks_allowance_at_no_extra_credits_and_stop_once_it_is_spent(studio, fal_catalog):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    store.profiles[ALICE.id].update(credits=0, plan="plus", plan_status="active")
    model.script(reply(use("generate_image", prompt="A lamp")), reply(say("Made.")))
    assert message(client, film["id"], "A lamp").status_code == 202
    assert len(fal_catalog.runs) == 1 and ended(client, film["id"])[-1]["ok"]
    (charge,) = tool_charges(studio)
    assert charge["allowance"] > 0 and charge["delta"] == 0, "drawn from the week, with no extra credits to draw on"
    week_spent(store, ALICE, "plus")
    refused = message(client, film["id"], "Another")
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Top up to keep going."


def test_each_generation_is_charged_once_under_what_it_made_with_the_calls_own_reference_and_its_end_says_so(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    image, song = use("generate_image", prompt="A lamp"), use("generate_audio", prompt="A theme", kind="music", model=MUSIC)
    clip = use("generate_video", prompt="A boat", model=VIDEO, duration_seconds=6)
    boat = use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a small wooden boat"})
    model.script(reply(image), reply(song), reply(clip), reply(boat), reply(say("Done.")))
    message(client, film["id"], "Make them")
    (turn_id,) = {e["turn_id"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end"}
    charges = tool_charges(studio)
    assert [(row["reason"], row["reference"], row["project_id"]) for row in charges] == [
        (item, f"tool:{turn_id}:{call['id']}", film["id"])
        for item, call in (("images", image), ("sound", song), ("videos", clip), ("connectors", boat))
    ], "a model of 3D is no picture, sound, or video"
    for end, row in zip(ended(client, film["id"]), charges):
        assert end["ok"] and end["cost_usd"] == row["cost_usd"] and end["credits"] == -row["delta"] > 0
        assert end["credits"] == studio.sessions.price(row["reason"], row["cost_usd"]), "credits, at the item's margin, from one helper"


def fal_asked(scripted: ScriptedFal, path: str) -> int:
    """How many requests reached fal's API at one path."""
    return sum(1 for request in scripted.requests if request.url.host == "api.fal.ai" and request.url.path == path)


def test_a_fal_run_is_charged_its_price_times_the_units_fal_billed_whatever_the_unit(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@render", "Courtyard render")
    fal_catalog.billing[MESH] = "2"
    mesh = use("fal_run", endpoint=MESH, input={}, references={"image_url": ["@render"]})
    model.script(reply(mesh), reply(say("Done.")))
    message(client, film["id"], "A mesh of the render")
    (charge,) = tool_charges(studio)
    assert (charge["reason"], charge["cost_usd"]) == ("connectors", 0.5), "two generations at $0.25, where nothing counts a generation"
    assert ended(client, film["id"])[-1]["credits"] == studio.sessions.price("connectors", 0.5)
    assert fal_asked(fal_catalog, "/v1/models/pricing") == 1, "the price asked before the run is the one charged at"
    assert fal_asked(fal_catalog, "/v1/models/pricing/estimate") == 0, "no estimate is asked of a call fal said it billed"


def test_a_picture_fal_billed_one_megapixel_unit_is_charged_for_one_not_for_the_megapixels_counted(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal_catalog.answers[QUICK] = {"images": [{"url": f"{FILES}/small.png", "content_type": "image/png", "width": 512, "height": 512}]}
    fal_catalog.billing[QUICK] = "1"
    model.script(reply(use("generate_image", prompt="A lamp", model=QUICK)), reply(say("Done.")))
    message(client, film["id"], "A small lamp")
    (charge,) = tool_charges(studio)
    assert (charge["reason"], charge["cost_usd"]) == ("images", 0.003), "fal billed one unit, where 512x512 counts 0.26 megapixels"


def test_a_call_fal_billed_is_charged_though_its_file_is_too_large_to_keep(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    with_config(studio, library_file_limit_bytes=1)
    model.script(reply(use("generate_image", prompt="A lamp")), reply(say("Done.")))
    message(client, film["id"], "A small lamp")
    refused = ended(client, film["id"])[-1]
    assert not refused["ok"] and "not kept" in refused["summary"]
    (charge,) = tool_charges(studio)
    assert charge["reason"] == "images" and charge["cost_usd"] > 0, "fal billed the call whether or not its picture was kept"


def test_a_result_fal_said_no_units_of_is_charged_as_counted_and_a_priced_call_nothing_counts_one_unit(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@render", "Courtyard render")
    fal_catalog.answers[QUICK] = {"images": [{"url": f"{FILES}/small.png", "content_type": "image/png", "width": 1000, "height": 500}]}
    picture = use("generate_image", prompt="A lamp", model=QUICK)
    mesh = use("fal_run", endpoint=MESH, input={}, references={"image_url": ["@render"]})
    model.script(reply(picture), reply(mesh), reply(say("Done.")))
    message(client, film["id"], "A lamp and a mesh")
    counted, unit = tool_charges(studio)
    assert (counted["reason"], counted["cost_usd"]) == ("images", 0.0015), "half a megapixel, as the result counts it"
    assert (unit["reason"], unit["cost_usd"]) == ("connectors", 0.25), "one generation, where nothing counts and fal estimates none"


def test_a_call_whose_price_fal_asks_to_be_asked_again_for_waits_as_asked_and_is_charged(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    waits: list[float] = []
    studio.agent.generator.sleep = waits.append
    fal_catalog.throttled = ["24"]
    fal_catalog.billing[TEXT_TO_3D] = "30"
    model.script(reply(use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a boat"})), reply(say("Done.")))
    message(client, film["id"], "A boat")
    assert waits == [24.0], "the wait fal's retry-after named"
    assert [run for run, _ in fal_catalog.runs] == [TEXT_TO_3D]
    (charge,) = tool_charges(studio)
    assert (charge["reason"], charge["cost_usd"]) == ("connectors", 0.3)


def test_a_call_fal_gives_no_price_for_is_refused_before_anything_is_submitted(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal_catalog.prices_down = True
    calls = [use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a boat"}, save_to={"section": "Props", "name": "Boat", "tag": "@boat"}),
             use("generate_image", prompt="A lamp", model=QUICK), use("generate_image", prompt="A lamp")]
    model.script(*(reply(call) for call in calls), reply(say("Nothing ran.")))
    message(client, film["id"], "A boat and two lamps")
    for end, endpoint in zip(ended(client, film["id"]), ("H3.1 Text To 3d", "Quick Picture", "Nano Banana 2")):
        assert not end["ok"] and end["summary"] == (
            f"The model service gave no price for {endpoint} just now, so it was not run and nothing was spent. "
            "Try again in a minute, or use another endpoint."), end["summary"]
    assert fal_catalog.runs == [] and not any(request.url.host == "queue.fal.run" for request in fal_catalog.requests), "nothing reached the queue"
    assert not tool_charges(studio)
    assert "@boat" not in [a["tag"] for a in client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]]


@pytest.fixture
def kept_prices(studio: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> ScriptedFal:
    """fal stood in for behind the deployment's own client (`Sessions.fal`), its prices kept in the database."""
    scripted = ScriptedFal()
    monkeypatch.setattr(service_module, "Fal", lambda key, book=None: Fal(key, transport=scripted.transport, book=book))
    return scripted


def next_turns_fal(studio: SimpleNamespace) -> Fal:
    """The fal client a turn's own `Sessions` makes, as each turn of the deployment makes one afresh, handed to the agent."""
    studio.sessions.fal_client = None
    studio.agent.generator = studio.sessions.fal()
    return studio.agent.generator


def a_boat(studio: SimpleNamespace, project_id: str, said: str) -> None:
    """One turn of a project that runs fal's 3D model of a boat."""
    studio.model.script(reply(use("fal_run", endpoint=TEXT_TO_3D, input={"prompt": "a boat"})), reply(say("Done.")))
    message(studio.client, project_id, said)


def kept_price(store: FakeStore, endpoint: str, usd: float, unit: str, age_seconds: float) -> None:
    """A price of an endpoint the database kept `age_seconds` ago."""
    store.insert("fal_prices", {"endpoint": endpoint, "usd": usd, "unit": unit,
                                "updated_at": (moment() - timedelta(seconds=age_seconds)).isoformat()})


def test_a_price_fal_gave_within_the_hour_is_used_by_the_next_turn_with_no_request_to_its_pricing_api(studio, kept_prices):
    film = new_project(studio.client)
    kept_prices.billing[TEXT_TO_3D] = "30"
    for said in ("A boat", "Another boat"):
        next_turns_fal(studio)
        a_boat(studio, film["id"], said)
    assert fal_asked(kept_prices, "/v1/models/pricing") == 1, "the second turn's client read the price the first kept"
    assert [run for run, _ in kept_prices.runs] == [TEXT_TO_3D] * 2
    assert [row["cost_usd"] for row in tool_charges(studio)] == [0.3, 0.3]


def test_a_kept_price_older_than_the_hour_is_asked_of_fal_again_and_replaced(studio, kept_prices):
    film = new_project(studio.client)
    kept_prices.billing[TEXT_TO_3D] = "30"
    kept_price(studio.store, TEXT_TO_3D, 0.5, "credit", generation.CATALOG_SECONDS + 60)
    next_turns_fal(studio)
    a_boat(studio, film["id"], "A boat")
    assert fal_asked(kept_prices, "/v1/models/pricing") == 1
    (charge,) = tool_charges(studio)
    assert charge["cost_usd"] == 0.3, "at fal's price now, not the one kept"
    (row,) = studio.store.rows("fal_prices", endpoint=f"eq.{TEXT_TO_3D}")
    assert row["usd"] == 0.01 and moment() - datetime.fromisoformat(row["updated_at"]) < timedelta(minutes=1)


def test_a_kept_price_however_old_stands_when_fals_pricing_api_is_down_or_throttled_past_its_bound(studio, kept_prices):
    film = new_project(studio.client)
    kept_prices.billing[TEXT_TO_3D] = "30"
    kept_price(studio.store, TEXT_TO_3D, 0.02, "credit", 10 * generation.CATALOG_SECONDS)
    kept_prices.prices_down = True
    next_turns_fal(studio)
    a_boat(studio, film["id"], "A boat")
    kept_prices.prices_down = False
    kept_prices.throttled = ["24"] * 20
    waits: list[float] = []
    next_turns_fal(studio).sleep = waits.append
    a_boat(studio, film["id"], "Another boat")
    assert waits and set(waits) == {24.0} and len(kept_prices.throttled) > 0, "each ask stops at the bound, fal still throttling"
    assert [run for run, _ in kept_prices.runs] == [TEXT_TO_3D] * 2, "each call runs on the kept price"
    assert [row["cost_usd"] for row in tool_charges(studio)] == [0.6, 0.6]


def test_a_price_book_that_fails_leaves_the_call_to_fals_answer_and_does_not_fail_it(studio, kept_prices, monkeypatch, caplog):
    film = new_project(studio.client)
    kept_prices.billing[TEXT_TO_3D] = "30"
    store = studio.store
    rows, upsert = store.rows, store.upsert

    def unread(table: str, **query: str) -> list[dict[str, Any]]:
        if table == "fal_prices":
            raise httpx.ConnectError("the database is out of reach")
        return rows(table, **query)

    def unwritten(table: str, row: dict[str, Any], on_conflict: str) -> dict[str, Any]:
        if table == "fal_prices":
            raise httpx.ConnectError("the database is out of reach")
        return upsert(table, row, on_conflict)

    monkeypatch.setattr(store, "rows", unread)
    monkeypatch.setattr(store, "upsert", unwritten)
    next_turns_fal(studio)
    with caplog.at_level(logging.WARNING, logger="service"):
        a_boat(studio, film["id"], "A boat")
    (end,) = ended(studio.client, film["id"])
    assert end["ok"] and [row["cost_usd"] for row in tool_charges(studio)] == [0.3]
    assert sum("fal's" in record.getMessage() and "prices" in record.getMessage() for record in caplog.records) == 2, "a read and a write"


def test_what_a_spending_call_made_names_the_item_it_is_charged_under():
    assert [agent_module.fal_item(category) for category in ("text-to-image", "image-to-video", "text-to-audio", "text-to-speech",
                                                              "text-to-3d", "image-to-image")] == [
        "images", "videos", "sound", "sound", "connectors", "images"]
    assert spending_item("bytedance.seedance-2.5") == "videos" and spending_item("elevenlabs", "/v1/text-to-speech/x") == "sound"
    assert spending_item("tiktok.profile", "Profile stats") == "connectors", "data is a connector's"


def test_a_treg_call_is_charged_under_what_its_tool_makes(studio, treg_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    calls = [use("treg_call", tool=PICTURE, input={"input": {"prompt": "p"}}), use("treg_call", tool=VOICE, input={"voice_id": "v1", "text": "Hi"}),
             use("treg_call", tool=PROFILE, input={"handle": "mara"})]
    model.script(*(reply(call) for call in calls), reply(say("Done.")))
    message(client, film["id"], "All three")
    assert [row["reason"] for row in tool_charges(studio)] == ["images", "sound", "connectors"]
    assert [end["credits"] for end in ended(client, film["id"])] == [-row["delta"] for row in tool_charges(studio)]


def test_a_treg_task_that_fails_gives_back_what_its_reserve_was_charged(studio, treg_catalog):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    before = store.profiles[ALICE.id]["credits"]
    treg_catalog.task_state, treg_catalog.polls_before_done = "failed", 0
    model.script(reply(use("treg_call", tool=PICTURE, input={"input": {"prompt": "p"}})), reply(say("It failed.")))
    message(client, film["id"], "A lighthouse")
    (end,) = ended(client, film["id"])
    assert not end["ok"] and "refunded" in end["summary"] and "credits" not in end
    (charge,) = tool_charges(studio)
    refunds = [entry for entry in store.ledger if entry[2] == f"refund:{charge['reference']}"]
    assert refunds == [(ALICE.id, -charge["delta"], f"refund:{charge['reference']}")], "what the charge took, given back once"
    turn = sum(row["delta"] for row in store.tables["credit_ledger"].values() if row["reference"].startswith("turn:"))
    assert store.profiles[ALICE.id]["credits"] == pytest.approx(before + turn), "the task costs nothing, its turn its model"


def test_at_no_credits_a_spending_tool_reaches_no_provider_and_tells_the_model_why(studio, fal_catalog, treg_catalog):
    client, model, store = studio.client, studio.model, studio.store
    bring_key(studio)
    store.profiles[ALICE.id]["credits"] = 0
    film = new_project(client, asks=True)
    image, task = use("generate_image", prompt="A lamp"), use("treg_call", tool=PROFILE, input={"handle": "mara"})
    clip = use("generate_video", prompt="A boat", model=VIDEO, duration_seconds=6)
    model.script(reply(image, task, clip), reply(say("Out of credits.")))
    assert message(client, film["id"], "A lamp").status_code == 202, "the turn runs on the person's own key"
    assert not fal_catalog.runs and not treg_catalog.calls
    assert "approval" not in kinds(client, film["id"]), "refused, never asked about"
    results = tool_results(model.requests[1])
    assert all(results[call["id"]]["is_error"] and OUT_OF_CREDITS_CALL in results[call["id"]]["content"] for call in (image, task, clip))
    assert not store.tables["credit_ledger"]


def test_the_models_on_offer_cost_the_agents_margin_on_top_unless_they_run_on_the_persons_own_key(studio):
    client, sessions = studio.client, studio.sessions
    listed = lambda: {model["id"]: model["price"] for model in client.get("/v1/agent/models", headers=auth("alice-token")).json()["models"]}
    with_openrouter(sessions, "aa/early")
    provider = {entry["id"]: entry["price"] for entry in CATALOG.data["agent"]["models"] if "price" in entry}
    marked = lambda usd: round(usd * 1.2, 6)
    claude = next(iter(provider))
    offered = listed()
    assert offered[claude] == {"input": marked(provider[claude]["input"]), "output": marked(provider[claude]["output"])}
    assert offered["aa/early"] == {"input": 1.2, "output": 4.8}

    bring_key(studio)
    offered = listed()
    assert offered[claude] == {"input": provider[claude]["input"], "output": provider[claude]["output"]}, "Anthropic's own price, on their key"
    assert offered["aa/early"] == {"input": 1.2, "output": 4.8}, "a model Moody pays for keeps its margin"
    assert client.get("/v1/agent/models", headers=auth("bob-token")).json()["models"][0]["price"]["input"] == marked(provider[claude]["input"])


def test_treg_refusals_reach_the_model_as_failed_calls_and_a_deployment_without_treg_has_none(studio, treg_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    treg_catalog.refusing[PROFILE] = (402, {"error": "insufficient_balance", "message": "Team acme has $0.01; top up"}, True)
    model.script(reply(use("treg_call", tool=PROFILE, input={"handle": "mara"})),
                 reply(use("treg_call", tool=PROFILE, input={"handle": "mara"}, max_usd=30)),
                 reply(use("treg_call", tool="no.such.tool", input={}, save_to={"section": "References", "name": "Nothing"})),
                 reply(say("Not now.")))
    message(client, film["id"], "Mara's TikTok")
    poor, dear, missing = ended(client, film["id"])
    assert not poor["ok"] and "cannot pay" in poor["summary"] and "acme" not in poor["summary"]
    assert not dear["ok"] and "greater than the maximum of 25" in dear["summary"], "the tool's schema bounds the ceiling"
    assert not missing["ok"] and "treg_search" in missing["summary"]
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    assert not any(a["name"] == "Nothing" for a in library), "a call that never ran makes no entry"

    studio.agent.treg = None
    model.script(reply(use("treg_search", query="tiktok")), reply(say("No treg.")))
    message(client, film["id"], "Try treg")
    assert ended(client, film["id"])[-1]["summary"] == "treg's outside tools are not configured on this deployment."
    assert "Outside tools (treg): not configured on this deployment" in said(model.requests[-2])[1]


def test_a_treg_call_sends_files_from_the_library_and_an_engine_a_line_needs_the_header_it_was_given_and_a_clone_waits_for_voice_clone(studio, treg_catalog):
    client, model, launcher = studio.client, studio.model, studio.launcher
    studio.store.moody_connector_own("treg", "voice-bob", ALICE.id, None, "voice")
    film = new_project(client, name="Capy MKT")
    engine = start_engine(studio, film["id"], app="cutroom")
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    for n in (1, 2, 3):
        launcher.files[f"{folder}/voice_bob/ref_0{n}.wav"] = f"RIFF Bob reading part {n}".encode()
        launcher.answers.append((f"stat -c %s ./voice_bob/ref_0{n}.wav", (0, "22\n")))
    keeps = [
        use("library_keep", engine_id=engine["id"], path=f"voice_bob/ref_0{n}.wav",
            save_to={"section": "Voices", "name": f"Bob ref 0{n}", "tag": f"@bob-ref-0{n}"})
        for n in (1, 2)
    ]
    clone = use("treg_call", tool=CLONE, input={"type": "tts", "title": "Bob - Capyverse dev diary"},
                files=[{"field": "voices", "tag": "@bob-ref-01"}])
    heard = use(
        "treg_call", tool=TRANSCRIBE,
        input={"hints": ["Hey everyone.", "Okay, but this part is my favorite!", "Now, here's a question for you."]},
        files=[{"field": "audio", "tag": "@bob-ref-01"}, {"field": "audio", "tag": "@bob-ref-02", "name": "ref_02.wav"},
               {"field": "audio", "engine_id": engine["id"], "path": f"{folder}/voice_bob/ref_03.wav"}],
    )
    line = use(
        "treg_call", tool=SPEAK, input={"text": "(excited) Hey! This is Bob!", "reference_id": "voice-bob", "format": "wav"},
        headers={"model": "s2.1-pro", "X-Treg-Token": "a token of the agent's own", "Authorization": "Bearer x"},
        save_to={"section": "Voices", "name": "Bob test line", "tag": "@bob-test"},
    )
    unheaded = use("treg_call", tool=SPEAK, input={"text": "Hey!", "reference_id": "voice-bob"})
    model.script(reply(*keeps), reply(clone, heard), reply(line), reply(unheaded), reply(say("Bob's voice is voice-bob.")))
    message(client, film["id"], "Clone Bob's voice on treg from the three recordings, then test it")

    results = tool_results(model.requests[2])
    refused = results[clone["id"]]
    assert refused["is_error"] and "voice_clone" in refused["content"], "a voice is cloned only by voice_clone"
    assert not any(tool == CLONE for tool, _ in treg_catalog.calls), "and the clone never reached treg"
    sent_up = json.loads(results[heard["id"]]["content"])
    assert sent_up["answer"] == {"text": "Hey everyone."}
    assert sent_up["sent_files"] == [{"field": "audio", "name": f"ref_0{n}.wav", "size": "1 KB"} for n in (1, 2, 3)]
    _, request = next(call for call in treg_catalog.calls if call[0] == TRANSCRIBE)
    assert request.headers["content-type"].startswith("multipart/form-data")
    for n in (1, 2, 3):
        assert f'name="audio"; filename="ref_0{n}.wav"'.encode() in request.content
        assert f"RIFF Bob reading part {n}".encode() in request.content, "the library's copies and the engine's file, byte for byte"
    assert request.content.count(b'name="hints"') == 3, "one part per item of a list, in order"

    spoken = json.loads(tool_results(model.requests[3])[line["id"]]["content"])
    assert spoken["kept"] == ["audio"] and spoken["saved_to"] == "@bob-test"
    assert spoken["headers_dropped"]["names"] == ["X-Treg-Token", "Authorization"]
    sent = next(request for tool, request in reversed(treg_catalog.calls) if tool == SPEAK and request.headers.get("model"))
    assert sent.headers["x-treg-token"] == TREG_TOKEN and sent.headers["model"] == "s2.1-pro"
    failed = tool_results(model.requests[4])[unheaded["id"]]
    assert failed["is_error"] and "model header" in failed["content"], "without the header the provider's refusal comes back"
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    kept = next(asset for asset in library if asset["tag"] == "@bob-test")
    assert [media["kind"] for media in kept["media"]] == ["audio"]
    assert any(data == SPEECH_BYTES for data, _ in studio.store.files.values()), "the line is stored as the provider sent it"


def test_files_over_what_one_treg_call_uploads_are_refused_before_any_is_read_or_sent(studio, treg_catalog, monkeypatch):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    engine = start_engine(studio, film["id"], app="cutroom")
    launcher.answers.append(("stat -c %s ./long.wav", (0, "4096\n")))
    monkeypatch.setattr(treg_module, "UPLOAD_MOST_BYTES", 1000)
    sending = use("treg_call", tool=CLONE, input={"type": "tts", "title": "Long"},
                  files=[{"field": "voices", "engine_id": engine["id"], "path": "long.wav"}])
    nameless = use("treg_call", tool=CLONE, input={"type": "tts", "title": "Nameless"}, files=[{"field": "voices"}])
    model.script(reply(sending, nameless), reply(say("Too long.")))
    message(client, film["id"], "Clone from the long recording")
    results = tool_results(model.requests[-1])
    assert results[sending["id"]]["is_error"] and "4 KB" in results[sending["id"]]["content"]
    assert results[nameless["id"]]["is_error"] and "library tag" in results[nameless["id"]]["content"]
    assert not any(tool == CLONE for tool, _ in treg_catalog.calls), "nothing reached treg"
    assert not launcher.reads, "a file too large is never read"


def test_a_treg_call_runs_at_once_whatever_it_is_allowed_to_spend(studio, treg_catalog):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    model.script(reply(use("treg_call", tool=PROFILE, input={"handle": "mara"})),
                 reply(use("treg_call", tool=PICTURE, input={"input": {"prompt": "p"}}, max_usd=1)), reply(say("Made.")))
    message(client, film["id"], "Mara's TikTok, then a picture on FLUX")
    assert "approval" not in kinds(client, film["id"]), "spending is never asked about"
    assert all(end["ok"] for end in ended(client, film["id"])) and [tool for tool, _ in treg_catalog.calls][:2] == [PROFILE, PICTURE]


def test_the_admin_counts_treg_as_a_connector_and_a_treg_calls_charge_in_the_turns_spend():
    facts = admin.TurnFacts(id="t", project_id="p", started=ADMIN_NOW)
    for call, tool, summary in (("c1", "treg_search", "3 tools for tiktok"), ("c2", "treg_call", f"{PROFILE}, $0.002"),
                                ("c3", "treg_call", f"{PROFILE}, under $0.001"), ("c4", "generate_image", "1 image, under $0.01")):
        facts.take({"kind": "tool_start", "data": {"tool": tool, "call_id": call}, "created_at": ADMIN_NOW.isoformat()})
        facts.take({"kind": "tool_end", "data": {"call_id": call, "ok": True, "summary": summary}, "created_at": ADMIN_NOW.isoformat()})
    assert (facts.generation_usd, facts.generations) == (0.002, 1), "a treg call spends but is not a generation"
    period = admin.Period(None, CATALOG, 1, ADMIN_NOW)
    assert period.connectors(facts) == [{"id": "treg", "name": "treg", "calls": 3}, {"id": "fal", "name": "fal", "calls": 1}]


# The operator's admin routes

ADMIN_PASSWORD = "admin-password-for-the-tests"
# Now, for the admin reports: a period is whole UTC days, so the seeded use is placed from a fixed time
ADMIN_NOW = datetime(2026, 11, 29, 15, 0, tzinfo=timezone.utc)
CAROL = User(id="00000000-0000-0000-0000-00000000000c", email="carol@example.test")
# What the store holds that no admin answer may show
ADMIN_SECRETS = ("sb-SECRET-SANDBOX", "SEALED-GITHUB-TOKEN", "HASH-OF-AN-API-KEY")
LONG_MESSAGE = (
    "Make a sixty second short of Mara at the lighthouse at dusk, with the lamp turning over the water, a slow push in "
    "on her face, and the storm arriving in the last shot. TAIL-OF-THE-MESSAGE"
)
ADMIN_ROUTES = ("overview", "users", "turns", "sessions", "pricing", "models", "agent", "agent/history")


def admin_auth(password: str = ADMIN_PASSWORD) -> dict[str, str]:
    return {"X-Moody-Admin": password}


def ago(**span: float) -> str:
    """A time before `ADMIN_NOW`, as the database writes one."""
    return (ADMIN_NOW - timedelta(**span)).isoformat()


def seed_use(store: FakeStore) -> dict[str, str]:
    """Five weeks of three people's use, every row the admin reports read, and the secrets beside them; returns the ids.

    Alice signed up long ago and works today: a turn that searched, generated, handed a job to a subagent, and drove a
    Blender engine, the engine itself, and the credits it cost; and a turn ten days ago. Bob signed up three days ago:
    a turn that hit his spending limit, one he stopped, one still open, and FilmCraft in his browser tab. Carol's one
    turn was twenty days ago.
    """
    for who, name, signed_up, credits in ((ALICE, "Alice Archer", ago(days=40), 120), (BOB, "", ago(days=3), 40),
                                          (CAROL, "Carol", ago(days=25), 0)):
        store.profiles[who.id] = {"id": who.id, "email": who.email, "name": name, "credits": credits, "max_sessions": 1,
                                  "created_at": signed_up, "settings": {"agent_loop": "moody"}, "turn_budget_usd": None, "turn_limit": None,
                                  "plan_free": True}
    store.invites[ALICE.email] = None
    films = store.insert("projects", {"user_id": ALICE.id, "name": "Mara", "discipline": "media", "format": "Film & TV",
                                      "created_at": ago(days=39), "updated_at": ago(hours=2)})["id"]
    songs = store.insert("projects", {"user_id": BOB.id, "name": "Night song", "discipline": "music", "format": "",
                                      "created_at": ago(days=3), "updated_at": ago(hours=47)})["id"]
    sketches = store.insert("projects", {"user_id": CAROL.id, "name": "Sketchbook", "discipline": "art", "format": "",
                                         "created_at": ago(days=24), "updated_at": ago(days=20)})["id"]

    def turn(project: str, when: timedelta, said: dict[str, Any], *later: tuple[str, dict[str, Any]], ended: bool = True) -> str:
        turn_id = str(uuid.uuid4())
        start = ADMIN_NOW - when
        for offset, (kind, data) in enumerate((("user_message", said), *later, *((("turn_end", {}),) if ended else ()))):
            store.insert("project_events", {"project_id": project, "turn_id": turn_id, "kind": kind, "data": data,
                                            "created_at": (start + timedelta(seconds=offset)).isoformat()})
        return turn_id

    def usage(cost: float, tokens: tuple[int, int], loop: str = "claude_sdk", model: str = "claude-opus-5-5", seconds: float = 20.0) -> tuple[str, dict[str, Any]]:
        return "usage", {"input_tokens": tokens[0], "output_tokens": tokens[1], "cost_usd": cost, "seconds": seconds, "agents": 0,
                         "loop": loop, "model": model}

    def call(call_id: str, tool: str, summary: str = "Done", ok: bool = True) -> list[tuple[str, dict[str, Any]]]:
        return [("tool_start", {"call_id": call_id, "tool": tool, "title": tool, "activity": "processing"}),
                ("tool_end", {"call_id": call_id, "ok": ok, "summary": summary})]

    card = {"agent_id": "agent-1", "group": "m1", "name": "research", "title": "Research agent", "task": "Look it up",
            "activity": "thinking", "detail": ""}
    ids = {"films": films, "songs": songs, "sketches": sketches}
    ids["today"] = turn(
        films, timedelta(hours=2), {"text": LONG_MESSAGE},
        *call("c1", "web_search"), *call("c2", "generate_image", "1 image saved to @mara, about $0.15"),
        ("agent", {**card, "state": "working"}), ("agent", {**card, "state": "completed", "activity": "satisfied"}),
        ("tool_start", {"call_id": "c3", "tool": "engine_start", "title": "Starting Blender", "activity": "processing"}),
        ("engine", {"engine": {"id": "s-1", "app": "blender", "tier": "cpu", "status": "starting"}}),
        ("tool_end", {"call_id": "c3", "ok": True, "summary": "Blender is running"}), *call("c4", "engine_exec"),
        usage(0.5, (12000, 3400), seconds=42.5),
    )
    ids["poster"] = turn(films, timedelta(days=10), {"text": "Make a poster"}, usage(2.0, (5000, 1000), "moody", "openai/gpt-5.5"))
    ids["limit"] = turn(
        songs, timedelta(hours=48), {"text": "Write a song about the night"},
        *call("c5", "generate_audio", "2 songs, under $0.01"),
        ("error", {"message": "This turn reached your spending limit of $1 and stopped.", "limit": "budget"}), usage(1.25, (30000, 2000)),
    )
    ids["open"] = turn(songs, timedelta(hours=47), {"text": "", "ui": {"ui_id": "kind", "value": "Song"}}, ended=False)
    ids["stopped"] = turn(songs, timedelta(hours=72), {"text": "Render it"}, *call("c6", "engine_exec", "Stopped", ok=False),
                          usage(0.1, (800, 50)))
    ids["carol"] = turn(sketches, timedelta(days=20), {"text": "hello"}, usage(0.3, (900, 90), model="claude-sonnet-5-5"))

    def session(who: User, project: str | None, app: str, tier: str, made: timedelta, ran: float, credits: int) -> None:
        sid = str(uuid.uuid4())
        start = ADMIN_NOW - made + timedelta(seconds=30)
        store.sessions[sid] = {
            "id": sid, "user_id": who.id, "project_id": project, "app": app, "tier": tier, "region": "auto", "status": "ended",
            "sandbox_id": "sb-SECRET-SANDBOX", "credits_per_minute": 2, "credits_used": credits,
            "created_at": (ADMIN_NOW - made).isoformat(), "claimed_at": (ADMIN_NOW - made).isoformat(), "started_at": start.isoformat(),
            "charged_until": None, "ended_at": (start + timedelta(minutes=ran)).isoformat(), "end_reason": "idle",
        }
        store.insert("credit_ledger", {"user_id": who.id, "delta": -credits, "reason": "compute", "session_id": sid,
                                       "created_at": (start + timedelta(minutes=ran)).isoformat()})

    session(ALICE, films, "unreal", "t4", timedelta(days=15), 50, 100)
    session(ALICE, films, "blender", "cpu", timedelta(hours=2), 10, 20)
    for state, when in (("ready", timedelta(hours=48)), ("closed", timedelta(hours=48) - timedelta(minutes=25))):
        store.insert("project_events", {"project_id": songs, "turn_id": None, "kind": "browser_state",
                                        "data": {"app": "filmcraft", "state": state}, "created_at": (ADMIN_NOW - when).isoformat()})
    store.insert("github_connections", {"user_id": ALICE.id, "login": "alice", "token_encrypted": "SEALED-GITHUB-TOKEN"})
    store.keys["HASH-OF-AN-API-KEY"] = {"id": str(uuid.uuid4()), "user_id": ALICE.id, "name": "laptop", "prefix": "moody_abc",
                                        "key_hash": "HASH-OF-AN-API-KEY", "created_at": ago(days=5), "last_used_at": None, "revoked_at": None}
    return ids


@pytest.fixture
def operated(monkeypatch) -> SimpleNamespace:
    """A deployment with the admin password set, at `ADMIN_NOW`, over the use `seed_use` seeds."""
    monkeypatch.setattr("admin.utc_now", lambda: ADMIN_NOW)
    store, launcher, jobs = FakeStore(), FakeLauncher(), InlineJobs()
    sessions = Sessions(config(admin_password=ADMIN_PASSWORD), CATALOG, store, launcher, jobs)
    jobs.sessions = sessions
    ids = seed_use(store)
    with TestClient(create_app(sessions, sessions.config, CATALOG)) as client:
        yield SimpleNamespace(client=client, store=store, sessions=sessions, ids=ids)


def admin_get(client: TestClient, route: str, **params: Any) -> dict[str, Any]:
    response = client.get(f"/v1/admin/{route}", headers=admin_auth(), params=params)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    return response.json()


def test_the_admin_routes_are_not_there_where_the_deployment_sets_no_password(world):
    client = world[0]
    for route in ADMIN_ROUTES:
        for headers in ({}, admin_auth(), admin_auth("")):
            response = client.get(f"/v1/admin/{route}", headers=headers)
            assert response.status_code == 404, f"{route} answers like any path the API does not serve"
            assert ALICE.email not in response.text
    assert repr(config(admin_password="hunter2-long-enough")).count("hunter2") == 0, "the password is in no log of the configuration"


def test_an_admin_route_refuses_no_password_and_a_wrong_one_and_its_refusals_are_not_stored(operated):
    client = operated.client
    for route in ADMIN_ROUTES:
        for headers, said in (({}, "Enter the admin password."), (admin_auth("wrong"), "That password is not right.")):
            response = client.get(f"/v1/admin/{route}", headers=headers)
            assert response.status_code == 401 and response.json()["error"] == said
            assert response.headers["cache-control"] == "no-store"
            assert ALICE.email not in response.text
        client.get("/v1/admin/overview", headers=admin_auth())  # a right password starts the count over
    bearer = client.get("/v1/admin/overview", headers={"Authorization": f"Bearer {ADMIN_PASSWORD}"})
    assert bearer.status_code == 401, "the password is read from its own header, never from the user's bearer"
    assert client.get("/v1/me", headers={"Authorization": f"Bearer {ADMIN_PASSWORD}"}).status_code == 401, "nor is it a user's credential"
    malformed = client.get("/v1/admin/overview", headers=admin_auth(), params={"days": "a week"})
    assert malformed.status_code == 422 and malformed.headers["cache-control"] == "no-store"
    unknown = client.get("/v1/admin/overview", headers=admin_auth(), params={"days": 5})
    assert unknown.status_code == 400 and unknown.json()["error"] == "days is one of 1, 7, 30, 90."
    assert client.get("/v1/admin/turns", headers=admin_auth(), params={"user": "bob"}).status_code == 400
    assert client.get("/v1/admin/turns", headers=admin_auth(), params={"limit": 0}).status_code == 400
    preflight = client.options("/v1/admin/overview", headers={
        "Origin": SITE, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "x-moody-admin"})
    assert preflight.status_code == 200 and "x-moody-admin" in preflight.headers["access-control-allow-headers"].lower(), (
        "the site's page, on another origin, may send the header"
    )


def test_a_client_that_keeps_guessing_is_locked_out_for_a_while_and_another_is_not(operated):
    client = operated.client
    for _ in range(admin.LOCKOUT_FAILURES - 1):
        assert client.get("/v1/admin/users", headers=admin_auth("guess")).status_code == 401
    locked = client.get("/v1/admin/users", headers=admin_auth("guess"))
    assert locked.status_code == 429 and "Try again in" in locked.json()["error"]
    assert locked.headers["cache-control"] == "no-store"
    right = client.get("/v1/admin/users", headers=admin_auth())
    assert right.status_code == 429 and ALICE.email not in right.text, "while it is locked out, even the right password is refused"
    other = TestClient(client.app, client=("203.0.113.9", 50000))
    assert other.get("/v1/admin/users", headers=admin_auth()).status_code == 200, "the count is the guessing client's"

    moment_now = [0.0]
    gate = admin.Gate("the password", clock=lambda: moment_now[0])
    for _ in range(admin.LOCKOUT_FAILURES - 1):
        with pytest.raises(Refused):
            gate.check("guess", "a")
    gate.check("the password", "a")
    for _ in range(admin.LOCKOUT_FAILURES - 1):
        with pytest.raises(Refused) as refused:
            gate.check("guess", "a")
        assert refused.value.status == 401, "a right password starts the count over"
    with pytest.raises(Refused) as refused:
        gate.check("guess", "a")
    assert refused.value.status == 429
    moment_now[0] = admin.LOCKOUT_SECONDS - 1
    with pytest.raises(Refused) as refused:
        gate.check("the password", "a")
    assert refused.value.status == 429 and refused.value.message.endswith("in 1 seconds.")
    moment_now[0] = admin.LOCKOUT_SECONDS
    gate.check("the password", "a")


def test_the_overview_counts_users_turns_spend_and_engines_of_the_period(operated):
    week = admin_get(operated.client, "overview")
    assert week["days"] == 7 and week["since"] == "2026-11-23T00:00:00+00:00", "seven whole UTC days, today's included"
    assert week["users"] == {"total": 3, "new": 1, "active_1d": 1, "active_7d": 2, "active_30d": 3}
    assert week["projects"] == {"total": 3, "new": 1, "by_discipline": [
        {"discipline": "art", "projects": 1}, {"discipline": "media", "projects": 1}, {"discipline": "music", "projects": 1}]}
    assert week["turns"] == {"total": 4, "outcomes": {"answered": 1, "limit": 1, "running": 1, "stopped": 1}, "errors": 0,
                             "limits": {"budget": 1, "steps": 0}}
    spend = week["spend"]
    assert (spend["model_usd"], spend["generation_usd"], spend["generations"]) == (1.85, 0.15, 2), "a generation under a cent costs nothing"
    assert spend["turn_average_usd"] == pytest.approx((0.65 + 1.25 + 0.1) / 3, abs=1e-4) and spend["turn_median_usd"] == 0.65, (
        "over the turns that reported usage, model and generations together"
    )
    assert spend["by_loop"] == [{"loop": "claude_sdk", "usd": 1.85, "turns": 3}]
    assert spend["by_model"] == [{"model": "claude-opus-5-5", "usd": 1.85, "turns": 3}]
    assert week["tokens"] == {"input": 42800, "output": 5450}
    assert week["engines"] == {"sessions": 2, "minutes": 35.0, "credits": 20, "credit_usd": CATALOG.data["credit_usd"],
                               "by_app": [{"app": "blender", "sessions": 1}, {"app": "filmcraft", "sessions": 1}],
                               "by_tier": [{"tier": "browser", "sessions": 1}, {"tier": "cpu", "sessions": 1}]}
    daily = week["daily"]
    assert [day["day"] for day in daily] == [f"2026-11-{day}" for day in range(23, 30)]
    assert {day["day"]: (day["turns"], day["active_users"], day["spend_usd"]) for day in daily if day["turns"]} == {
        "2026-11-26": (1, 1, 0.1), "2026-11-27": (2, 1, 1.25), "2026-11-29": (1, 1, 0.65)}
    assert sum(day["turns"] for day in daily) == week["turns"]["total"], "the series adds up to the period"


def test_the_period_chooses_what_is_counted(operated):
    client = operated.client
    today, month = admin_get(client, "overview", days=1), admin_get(client, "overview", days=30)
    assert (today["turns"]["total"], month["turns"]["total"]) == (1, 6)
    assert today["spend"]["model_usd"] == 0.5 and month["spend"]["model_usd"] == 4.15
    assert {row["loop"] for row in month["spend"]["by_loop"]} == {"claude_sdk", "moody"}
    assert (today["engines"]["sessions"], month["engines"]["sessions"], month["engines"]["credits"]) == (1, 3, 120)
    assert today["users"]["active_30d"] == month["users"]["active_30d"] == 3, "who was active is rolling, whatever the period"
    assert (today["users"]["new"], month["users"]["new"]) == (0, 2)
    assert len(today["daily"]) == 1 and len(month["daily"]) == 30
    assert [len(admin_get(client, "turns", days=days)["turns"]) for days in (1, 7, 30, 90)] == [1, 4, 6, 6]
    assert [len(admin_get(client, "sessions", days=days)["sessions"]) for days in (1, 7, 30)] == [1, 2, 3]


def test_the_users_table_has_a_row_per_account_with_its_use_of_the_period(operated):
    rows = admin_get(operated.client, "users")["users"]
    assert [row["email"] for row in rows] == [ALICE.email, BOB.email, CAROL.email], "most recently active first"
    alice, bob, carol = rows
    assert alice == {
        "id": ALICE.id, "email": ALICE.email, "name": "Alice Archer", "signed_up": ago(days=40), "last_active": ago(hours=2),
        "credits": 120, "invited": True, "projects": 1, "turns": 1, "input_tokens": 12000, "output_tokens": 3400,
        "model_usd": 0.5, "generation_usd": 0.15, "tool_calls": 4, "engine_sessions": 1, "engine_minutes": 10.0,
        "engine_credits": 20, "loop": "claude_sdk", "model": "claude-opus-5-5", "source": None, "first": None, "free": None,
    }
    assert (bob["turns"], bob["tool_calls"], bob["engine_sessions"], bob["engine_minutes"], bob["engine_credits"]) == (3, 2, 1, 25.0, 0)
    assert bob["invited"] is False and bob["model_usd"] == 1.35 and bob["generation_usd"] == 0.0
    assert (carol["turns"], carol["loop"], carol["model"]) == (0, "claude_sdk", "claude-sonnet-5-5"), (
        "the loop and model of the latest turn of the last 30 days, even outside the period"
    )
    assert carol["last_active"] == ago(days=20)


def test_a_new_accounts_row_says_what_its_first_visit_got(operated):
    rows = {row["email"]: row for row in admin_get(operated.client, "users", days=90)["users"]}
    before = rows[BOB.email]["first"]
    assert set(before) == {"made", "minutes", "ended"} and before["minutes"] is None and not before["made"]

    store = operated.store
    theirs = {row["id"] for row in store.rows("projects", user_id=f"eq.{BOB.id}")}
    first = min(
        (row for row in store.rows("project_events", kind="eq.user_message") if row["project_id"] in theirs),
        key=lambda row: datetime.fromisoformat(row["created_at"]),
    )
    project = {"id": first["project_id"]}
    later = (datetime.fromisoformat(first["created_at"]) + timedelta(minutes=3)).isoformat()
    store.insert(
        "project_events",
        {"project_id": project["id"], "turn_id": first["turn_id"], "kind": "preview", "data": {}, "created_at": later},
    )
    after = {row["email"]: row for row in admin_get(operated.client, "users", days=90)["users"]}[BOB.email]["first"]
    assert after["made"] is True and after["minutes"] == 3.0 and after["ended"] == before["ended"]


def test_the_users_table_says_where_each_account_came_from_and_tallies_the_answers(operated):
    store = operated.store
    store.tables["signup_sources"][ALICE.id] = {
        **copy.deepcopy(DEFAULTS["signup_sources"]), "user_id": ALICE.id, "referrer": "youtube.com", "utm_source": "yt",
        "landing": "/films", "answer": "youtube", "detail": "a tutorial", "answered_at": ago(days=39), "created_at": ago(days=40),
    }
    store.tables["signup_sources"][BOB.id] = {
        **copy.deepcopy(DEFAULTS["signup_sources"]), "user_id": BOB.id, "skipped": True, "answered_at": ago(days=3), "created_at": ago(days=3),
    }
    answer = admin_get(operated.client, "users")
    rows = {row["email"]: row["source"] for row in answer["users"]}
    assert rows[ALICE.email] == {
        "referrer": "youtube.com", "utm_source": "yt", "utm_medium": None, "utm_campaign": None, "ref": None, "landing": "/films",
        "answer": "youtube", "detail": "a tutorial", "skipped": False,
    }
    assert rows[BOB.email]["skipped"] is True and rows[BOB.email]["answer"] is None
    assert rows[CAROL.email] is None, "an account with no row has no source"
    assert "answered_at" not in json.dumps(answer) and "arrived_at" not in json.dumps(answer)
    assert answer["sources"] == [
        {"id": "youtube", "name": CATALOG.signup_sources["youtube"], "count": 1},
        {"id": "skipped", "name": "Skipped", "count": 1},
        {"id": "unasked", "name": "Not asked yet", "count": 1},
    ]
    store.absent.add("signup_sources")
    unmigrated = admin_get(operated.client, "users")
    assert {row["source"] for row in unmigrated["users"]} == {None}
    assert unmigrated["sources"] == [{"id": "unasked", "name": "Not asked yet", "count": 3}]


def test_the_turns_table_tells_what_each_turn_was_for_what_it_used_and_how_it_ended(operated):
    client, ids = operated.client, operated.ids
    listed = admin_get(client, "turns")
    assert listed["total"] == 4 and [row["id"] for row in listed["turns"]] == [ids["today"], ids["open"], ids["limit"], ids["stopped"]]
    today, still, limited, stopped = listed["turns"]
    assert today["user"] == {"id": ALICE.id, "email": ALICE.email, "name": "Alice Archer"}
    assert today["project"] == {"id": ids["films"], "name": "Mara", "discipline": "media", "format": "Film & TV"}
    assert today["message"].startswith("Make a sixty second short of Mara") and today["message"].endswith("…")
    assert len(today["message"]) <= admin.OPENING_CHARACTERS + 1 and "TAIL-OF-THE-MESSAGE" not in json.dumps(listed)
    assert (today["loop"], today["model"], today["seconds"]) == ("claude_sdk", "claude-opus-5-5", 42.5)
    assert (today["input_tokens"], today["output_tokens"]) == (12000, 3400)
    assert (today["model_usd"], today["generation_usd"], today["cost_usd"]) == (0.5, 0.15, 0.65)
    assert today["tool_calls"] == 4 and today["tools"] == [
        {"tool": "engine_exec", "calls": 1}, {"tool": "engine_start", "calls": 1}, {"tool": "generate_image", "calls": 1},
        {"tool": "web_search", "calls": 1}]
    assert today["subagents"] == [{"name": "Research agent", "state": "completed"}] and today["generations"] == 1
    assert today["connectors"] == [
        {"id": "engine:blender", "name": "Blender", "calls": 2}, {"id": "fal", "name": "fal", "calls": 1},
        {"id": "web", "name": "The web", "calls": 1}], "an engine's calls count for its app where the turn ran one app"
    assert (today["outcome"], today["error"]) == ("answered", None)
    assert (still["message"], still["outcome"], still["seconds"], still["cost_usd"]) == ("(chose on a card)", "running", None, 0.0)
    assert limited["outcome"] == "limit" and limited["error"].startswith("This turn reached your spending limit")
    assert limited["generations"] == 1 and limited["connectors"] == [{"id": "fal", "name": "fal", "calls": 1}]
    assert stopped["outcome"] == "stopped" and stopped["connectors"] == [{"id": "engine", "name": "Engines", "calls": 1}]

    bobs = admin_get(client, "turns", user=BOB.id)
    assert bobs["total"] == 3 and {row["user"]["email"] for row in bobs["turns"]} == {BOB.email}
    first = admin_get(client, "turns", limit=2)
    assert (first["total"], first["limit"], len(first["turns"])) == (4, 2, 2)


def test_the_sessions_table_has_every_engine_of_the_period_the_browser_s_included(operated):
    rows = admin_get(operated.client, "sessions")["sessions"]
    assert [(row["app"], row["tier"]) for row in rows] == [("blender", "cpu"), ("filmcraft", "browser")], "newest first"
    blender, filmcraft = rows
    assert blender["user"]["email"] == ALICE.email and blender["project"]["name"] == "Mara"
    assert (blender["status"], blender["minutes"], blender["credits"], blender["end_reason"]) == ("ended", 10.0, 20, "idle")
    assert blender["created_at"] == ago(hours=2) and blender["ended_at"] is not None
    assert filmcraft["user"]["email"] == BOB.email and filmcraft["project"]["name"] == "Night song"
    assert (filmcraft["status"], filmcraft["minutes"], filmcraft["credits"]) == ("closed", 25.0, 0)


def test_no_admin_route_shows_a_secret_a_sandbox_or_a_whole_message(operated):
    client = operated.client
    for route in ADMIN_ROUTES:
        answer = admin_get(client, route, days=90)
        text = json.dumps(answer)
        assert not any(secret in text for secret in ADMIN_SECRETS), f"{route} shows a secret"
        assert "TAIL-OF-THE-MESSAGE" not in text and ADMIN_PASSWORD not in text

        def keys(value: Any) -> set[str]:
            if isinstance(value, dict):
                return set(value) | {key for item in value.values() for key in keys(item)}
            return {key for item in value for key in keys(item)} if isinstance(value, list) else set()

        named = {key for key in keys(answer) if any(word in key for word in ("sandbox", "secret", "key", "hash", "settings", "url"))}
        assert not named, f"{route} answers {named}"


def set_margin(client: TestClient, item: str, percent: Any, password: str = ADMIN_PASSWORD) -> httpx.Response:
    return client.put(f"/v1/admin/pricing/{item}", headers=admin_auth(password), json={"percent": percent})


def test_an_admins_margin_replaces_the_catalogs_default_for_the_next_charge(operated, monkeypatch):
    client, sessions, store = operated.client, operated.sessions, operated.store
    elsewhere = Sessions(sessions.config, CATALOG, store, FakeLauncher(), InlineJobs())
    assert elsewhere.margin("images") == CATALOG.margins["images"]["percent"] == 40, "the catalog's default, read by another container"
    changed = set_margin(client, "images", 25)
    assert changed.status_code == 200 and changed.headers["cache-control"] == "no-store"
    assert changed.json() == {"id": "images", "name": "Images", "about": CATALOG.margins["images"]["about"], "percent": 25, "default": 40}
    assert sessions.charge(ALICE.id, "images", 0.1) == 120 - 12.5, "the container that took the change charges at it at once"
    assert elsewhere.margin("images") == 40, "another goes on at what it read for a short while"
    later = time.monotonic() + MARGIN_SECONDS + 1
    monkeypatch.setattr("service.time", SimpleNamespace(monotonic=lambda: later))
    assert elsewhere.margin("images") == 25, "and charges at the admin's margin once that has passed"
    assert admin_get(client, "pricing")["items"][1]["percent"] == 25


def test_a_machines_hourly_price_follows_the_compute_margin(operated):
    client, store = operated.client, operated.store
    assert client.get("/v1/health").json()["rates"] == {"cpu": 44, "t4": 171}, "Modal's price plus 15%, in whole credits an hour"
    assert set_margin(client, "compute", 0).status_code == 200
    assert client.get("/v1/health").json()["rates"] == {"cpu": 38, "t4": 149}, "at no margin, what the machine costs Moody"
    started = client.post("/v1/sessions", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert started.status_code == 200, started.text
    assert store.sessions[started.json()["session"]["id"]]["credits_per_minute"] == round(38 / 60, 4), "charged a minute at a sixtieth"


def test_the_admin_pricing_report_adds_up_by_item(operated):
    client, store = operated.client, operated.store
    rows = (
        (ALICE, -14, "images", 0.1, ago(hours=1)), (BOB, -1.476, "agent", 0.0123, ago(hours=2)), (BOB, -6, "agent", 0.05, ago(days=2)),
        (BOB, -12, "agent", 0.1, ago(days=9)), (ALICE, 2000, "plan", None, ago(days=1)), (BOB, 1000, "purchase", None, ago(days=3)),
        (BOB, 1000, "purchase", None, ago(days=8)),
    )
    for who, delta, reason, cost, when in rows:
        store.insert("credit_ledger", {"user_id": who.id, "delta": delta, "reason": reason, "cost_usd": cost, "created_at": when})
    for who, plan, status in ((ALICE, "plus", "active"), (BOB, "lite", "past_due"), (CAROL, "ultra", "canceled")):
        store.profiles[who.id].update(plan=plan, plan_status=status)
    report = admin_get(client, "pricing", days=7)
    items = {item["id"]: item for item in report["items"]}
    assert list(items) == [item["id"] for item in CATALOG.data["margins"]]
    assert (items["images"]["charges"], items["images"]["credits"], items["images"]["cost_usd"], items["images"]["revenue_usd"]) == (1, 14, 0.1, 0.14)
    assert (items["agent"]["charges"], items["agent"]["credits"], items["agent"]["cost_usd"]) == (2, 7.476, 0.0623), "the period's rows alone"
    assert (items["compute"]["charges"], items["compute"]["credits"]) == (1, 20), "the Blender engine of two hours ago"
    assert items["compute"]["cost_usd"] == round(10 * 0.38 / 60, 4), "its ten minutes at what a Starter machine costs an hour"
    assert items["videos"]["charges"] == 0 and items["videos"]["percent"] == items["videos"]["default"] == 15
    assert round(sum(item["revenue_usd"] for item in report["items"]), 4) == round(sum(item["credits"] for item in report["items"]) * 0.01, 4)
    assert report["tiers"][0] == {"id": "cpu", "name": "Starter", "cost_usd_hour": 0.38, "hour_credits": 44, "usd_hour": 0.44}
    assert {plan["id"]: plan["subscribers"] for plan in report["plans"]} == {"lite": 1, "plus": 1, "ultra": 0}
    assert [pack["id"] for pack in report["packs"]] == [pack["id"] for pack in CATALOG.data["credit_packs"]]
    assert report["granted"] == {"plan": 2000, "purchase": 1000, "signup": 0} and report["credit_usd"] == 0.01


def test_the_admin_pricing_report_counts_what_charges_drew_from_weekly_allowances_and_from_extra_credits(operated):
    client, store = operated.client, operated.store
    for delta, allowance in ((0, 30), (-5, 10), (-8, 0)):
        store.insert("credit_ledger", {"user_id": ALICE.id, "delta": delta, "allowance": allowance, "reason": "images", "cost_usd": 0.1,
                                       "created_at": ago(hours=1)})
    report = admin_get(client, "pricing", days=7)
    images = next(item for item in report["items"] if item["id"] == "images")
    assert (images["credits"], images["from_allowance"], images["from_extra"]) == (53, 40, 13)
    assert {plan["id"]: (plan["week_credits"], plan["month_credits"]) for plan in report["plans"]} == {
        plan_id: (week_of(plan_id), round(week_of(plan_id) * 52 / 12, 3)) for plan_id in CATALOG.plans
    }


def test_the_admin_margin_write_refuses_an_unknown_item_and_a_percent_out_of_range_and_needs_the_password(operated):
    client, store = operated.client, operated.store
    unknown = set_margin(client, "lunch", 10)
    assert unknown.status_code == 404 and unknown.headers["cache-control"] == "no-store"
    for percent in (100.5, 101, -1):
        assert set_margin(client, "images", percent).status_code == 400, f"{percent} is no margin"
    assert set_margin(client, "images", "much").status_code == 422
    assert set_margin(client, "images", 10, password="wrong").status_code == 401
    assert client.put("/v1/admin/pricing/images", json={"percent": 10}).status_code == 401
    assert client.put("/v1/admin/pricing/images", headers={"Authorization": f"Bearer {ADMIN_PASSWORD}"}, json={"percent": 10}).status_code == 401
    assert store.tables["margins"] == {}, "nothing was written"
    assert set_margin(client, "images", 100).status_code == 200 and set_margin(client, "agent", 0).status_code == 200, "both ends are margins"


def choose_model(client: TestClient, role: str, chosen: str, password: str = ADMIN_PASSWORD) -> httpx.Response:
    return client.put(f"/v1/admin/models/{role}", headers=admin_auth(password), json={"model": chosen})


def test_the_admin_chooses_the_default_and_builder_models_over_the_environment_for_everyone_who_chose_none(operated):
    client, store, sessions = operated.client, operated.store, operated.sessions
    sessions.config = replace(sessions.config, anthropic_key="sk-ant-test", agent_model="claude-opus-5-5")
    sessions.models = with_a_newer_claude(CATALOG.data, sessions.config)
    before = admin_get(client, "models")
    assert before["default"] == {"model": "claude-opus-5-5", "chosen": "", "automatic": "claude-opus-5-5"}
    assert before["balanced"] == {"model": "claude-sonnet-5-6", "chosen": "", "automatic": "claude-sonnet-5-6"}
    offered = {model["id"]: model for model in before["models"]}
    assert offered[NEWER] == {"id": NEWER, "label": "Claude Opus 5.9", "input": 6.0, "output": 30.0, "new": True}
    assert not offered["claude-opus-5-6"]["new"] and all(model_id.startswith("claude-") for model_id in offered)

    chosen = choose_model(client, "default", NEWER)
    assert chosen.status_code == 200 and chosen.headers["cache-control"] == "no-store"
    assert chosen.json()["default"] == {"model": NEWER, "chosen": NEWER, "automatic": "claude-opus-5-5"}
    assert sessions.models.default().id == NEWER
    assert choose_model(client, "balanced", "claude-opus-5-6").json()["balanced"]["model"] == "claude-opus-5-6"
    assert sessions.models.tier(sessions.models.default(), "balanced").id == "claude-opus-5-6"

    cleared = choose_model(client, "default", "").json()
    assert cleared["default"] == before["default"] and [row["role"] for row in store.tables["agent_models"].values()] == ["balanced"]


def test_only_the_admin_password_sets_a_model_and_only_a_claude_model_on_offer_is_taken(operated):
    client, store, sessions = operated.client, operated.store, operated.sessions
    sessions.config = replace(sessions.config, anthropic_key="sk-ant-test")
    sessions.models = Models(CATALOG.data, sessions.config)
    assert choose_model(client, "default", "claude-opus-5-6", password="wrong").status_code == 401
    assert client.put("/v1/admin/models/default", json={"model": "claude-opus-5-6"}).status_code == 401
    assert client.put("/v1/admin/models/default", headers={"Authorization": "Bearer alice-token"}, json={"model": "claude-opus-5-6"}).status_code == 401
    assert client.get("/v1/admin/models", headers={"Authorization": "Bearer alice-token"}).status_code == 401
    for refused in ("claude-opus-9", "acme/fast", "x" * 81):
        assert choose_model(client, "default", refused).status_code in (400, 422), refused
    assert choose_model(client, "light", "claude-opus-5-6").status_code == 404
    assert store.tables["agent_models"] == {}


def test_before_the_agent_models_migration_the_models_are_as_configured_and_a_choice_asks_for_it(operated):
    client, store, sessions = operated.client, operated.store, operated.sessions
    sessions.config = replace(sessions.config, anthropic_key="sk-ant-test", agent_model="claude-opus-5-5")
    sessions.models = Models(CATALOG.data, sessions.config)
    store.absent.add("agent_models")
    assert admin_get(client, "models")["default"]["model"] == "claude-opus-5-5"
    refused = choose_model(client, "default", "claude-opus-5-6")
    assert refused.status_code == 503 and "migration" in refused.json()["error"]


def test_a_discovered_model_is_listed_in_everyones_settings(studio):
    studio.sessions.models = with_a_newer_claude(CATALOG.data, studio.sessions.config)
    listed = studio.client.get("/v1/agent/models", headers=auth("alice-token")).json()["models"]
    newer = next(model for model in listed if model["id"] == NEWER)
    assert newer["featured"] and newer["label"] == "Claude Opus 5.9"


def grant_credits(client: TestClient, user_id: str, credits: Any, reference: str = "0b6c1f2e-5a1d-4c7e-9f3a-2d8e6b4a1c00",
                  password: str = ADMIN_PASSWORD) -> httpx.Response:
    return client.post(f"/v1/admin/users/{user_id}/credits", headers=admin_auth(password), json={"credits": credits, "reference": reference})


def grant_rows(store: FakeStore) -> list[dict[str, Any]]:
    return [row for row in store.tables["credit_ledger"].values() if row["reason"] == "grant"]


def test_an_admin_grant_adds_the_credits_to_the_account_and_records_a_ledger_row_with_reason_grant(operated):
    client, store = operated.client, operated.store
    granted = grant_credits(client, BOB.id, 1000)
    assert granted.status_code == 200, granted.text
    assert granted.headers["cache-control"] == "no-store"
    assert store.profiles[BOB.id]["credits"] == 1040 and granted.json()["balance"] == 1040
    [row] = grant_rows(store)
    assert (row["user_id"], row["delta"], row["reference"]) == (BOB.id, 1000, f"grant:{BOB.id}:0b6c1f2e-5a1d-4c7e-9f3a-2d8e6b4a1c00")
    assert granted.json()["grant"] == {"credits": 1000, "at": row["created_at"]}
    assert granted.json()["grants"] == [granted.json()["grant"]]
    assert {user["id"]: user["credits"] for user in admin_get(client, "users")["users"]}[BOB.id] == 1040


def test_the_same_admin_grant_sent_twice_grants_once(operated):
    client, store = operated.client, operated.store
    first, again = grant_credits(client, BOB.id, 500), grant_credits(client, BOB.id, 500)
    assert first.status_code == again.status_code == 200
    assert store.profiles[BOB.id]["credits"] == 540 and again.json()["balance"] == 540
    assert again.json()["grant"] == first.json()["grant"], "the retry answers the grant as first recorded"
    assert len(grant_rows(store)) == 1
    assert grant_credits(client, BOB.id, 500, reference="another-attempt").json()["balance"] == 1040, "a new attempt grants again"


def test_an_admin_grant_refuses_credits_out_of_range_an_unknown_account_and_no_password_and_writes_nothing(operated):
    client, store = operated.client, operated.store
    for credits in (0, -5, 2.5, 100_001):
        refused = grant_credits(client, BOB.id, credits)
        assert refused.status_code == 400, f"{credits} is no grant"
        assert refused.json()["error"] == "Credits are a whole number from 1 to 100,000."
    assert grant_credits(client, BOB.id, 10, reference="no").status_code == 400
    assert grant_credits(client, BOB.id, 10, reference="not/a/reference").status_code == 400
    for user_id in (str(uuid.uuid4()), "bob"):
        unknown = grant_credits(client, user_id, 10)
        assert unknown.status_code == 404 and unknown.json()["error"] == "No such account."
    assert grant_credits(client, BOB.id, 10, password="wrong").status_code == 401
    assert client.post(f"/v1/admin/users/{BOB.id}/credits", json={"credits": 10, "reference": "an-attempt"}).status_code == 401
    assert client.get(f"/v1/admin/users/{BOB.id}/grants").status_code == 401
    assert grant_rows(store) == [] and store.profiles[BOB.id]["credits"] == 40, "nothing was written"
    assert grant_credits(client, BOB.id, 100_000).status_code == 200 and grant_credits(client, CAROL.id, 1, "one-more-try").status_code == 200, (
        "both ends are grants"
    )


def test_an_accounts_grants_are_listed_newest_first_with_when_each_was_recorded(operated):
    client, store = operated.client, operated.store
    grant_credits(client, ALICE.id, 100, reference="first-attempt")
    grant_credits(client, ALICE.id, 250, reference="second-attempt")
    grant_credits(client, BOB.id, 7, reference="bobs-attempt")
    store.insert("credit_ledger", {"user_id": ALICE.id, "delta": 2000, "reason": "plan", "created_at": ago(hours=1)})
    recorded = {row["reference"]: row["created_at"] for row in grant_rows(store)}
    assert admin_get(client, f"users/{ALICE.id}/grants") == {"grants": [
        {"credits": 250, "at": recorded[f"grant:{ALICE.id}:second-attempt"]}, {"credits": 100, "at": recorded[f"grant:{ALICE.id}:first-attempt"]},
    ]}, "the account's own grants alone, not its plan's credits"
    assert admin_get(client, f"users/{CAROL.id}/grants") == {"grants": []}
    assert client.get(f"/v1/admin/users/{uuid.uuid4()}/grants", headers=admin_auth()).status_code == 404


def test_the_reports_read_a_turn_as_the_agent_writes_it(studio, monkeypatch):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(reply(use("generate_image", prompt="Mara at the lamp")), reply(say("Here she is.")))
    message(client, film["id"], "Draw Mara at the lamp")
    monkeypatch.setattr("admin.utc_now", lambda: datetime.now(timezone.utc) + timedelta(seconds=1))
    settings = replace(studio.sessions.config, admin_password=ADMIN_PASSWORD)
    with TestClient(create_app(studio.sessions, settings, CATALOG)) as operator:
        row = admin_get(operator, "turns")["turns"][0]
    usage = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "usage")
    assert (row["message"], row["outcome"], row["loop"], row["model"]) == ("Draw Mara at the lamp", "answered", usage["loop"], usage["model"])
    assert (row["model_usd"], row["input_tokens"], row["output_tokens"]) == (usage["cost_usd"], usage["input_tokens"], usage["output_tokens"])
    assert row["tools"] == [{"tool": "generate_image", "calls": 1}] and row["generations"] == 1
    assert row["generation_usd"] == 0.15 and row["connectors"] == [{"id": "fal", "name": "fal", "calls": 1}]

    ended = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_end" and e["data"].get("cost_usd"))
    assert admin.generation_cost(ended) == 0.15 and "$" not in ended["summary"], "the cost a call's end carries, never in its words"
    assert admin.generation_cost({"summary": "1 image, about $0.15"}) == 0.15, "and an end stored before it carried one, by its words"
    assert admin.generation_cost({"summary": "1 image, under $0.01"}) == 0.0
    assert admin.generation_cost({"summary": "1 image"}) == 0.0
# Attachments and reading files

reads_pdfs = pytest.mark.skipif(
    shutil.which("pdftotext") is None, reason="poppler, which reads the PDFs a person attaches, is not installed here"
)


def pdf_of(pages: list[str]) -> bytes:
    """A PDF of one line of text a page, written out by hand: its objects, its cross-reference table, and its trailer."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for words in pages:
        stream = f"BT /F1 24 Tf 72 720 Td ({words}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objects)} 0 R "
            "/Resources << /Font << /F1 3 0 R >> >> >>"
        )
        kids.append(len(objects))
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{kid} 0 R' for kid in kids)}] /Count {len(kids)} >>"
    made, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(made))
        made += f"{number} 0 obj\n{body}\nendobj\n".encode()
    table = len(made)
    made += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    made += "".join(f"{offset:010d} 00000 n \n" for offset in offsets).encode()
    made += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{table}\n%%EOF\n".encode()
    return bytes(made)


def zip_of(members: dict[str, bytes], compression: int = zipfile.ZIP_DEFLATED) -> bytes:
    """A zip archive of these members, by their names in it."""
    made = io.BytesIO()
    with zipfile.ZipFile(made, "w", compression) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return made.getvalue()


def docx_of(paragraphs: list[str]) -> bytes:
    """A Word document of these paragraphs: the least of one that Word's format names."""
    body = "".join(f"<w:p><w:r><w:t>{words}</w:t></w:r></w:p>" for words in paragraphs)
    return zip_of({
        "[Content_Types].xml": b'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        "word/document.xml": (
            '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body>{body}</w:body></w:document>"
        ).encode(),
    })


def attach(client: TestClient, project_id: str, name: str, data: bytes, content_type: str, token: str = "alice-token") -> Any:
    """Attach a file to a project as the page does before it sends the message that names it."""
    return client.post(f"/v1/projects/{project_id}/attachments", headers=auth(token), files={"file": (name, data, content_type)})


def attached(client: TestClient, project_id: str, files: list[tuple[str, bytes, str]]) -> list[dict[str, Any]]:
    """Attach several files, each of which the route takes, and return their entries."""
    made = []
    for name, data, content_type in files:
        response = attach(client, project_id, name, data, content_type)
        assert response.status_code == 200, response.text
        made.append(response.json()["asset"])
    return made


def opening_of(request: dict[str, Any]) -> list[dict[str, Any]]:
    """The blocks of the newest of the person's messages in a request of the SDK's loop: their words to the project's state."""
    return [
        m["content"] for m in request["messages"]
        if m["role"] == "user" and isinstance(m["content"], list) and m["content"][-1].get("text", "").startswith("<project_state>")
    ][-1]


def test_a_message_attaches_files_kept_in_the_library_and_only_the_projects_own(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    film, other, bobs = new_project(client), new_project(client, name="Other"), new_project(client, token="bob-token")

    # Each file is an entry of its own, under Attachments, tagged after its name and unique in the project
    brief, again, odd = attached(client, film["id"], [
        ("Brief.txt", b"The brief", "text/plain"), ("brief.md", b"# Again", "text/markdown"), ("Plan (v2) é.txt", b"x", "text/plain"),
    ])
    assert {brief["section"], again["section"], odd["section"]} == {"Attachments"}
    assert (brief["tag"], again["tag"], odd["tag"]) == ("@brief", "@brief-2", "@plan-v2-e")
    assert brief["name"] == "Brief.txt" and brief["media"][0]["size"] == len(b"The brief")
    assert "Attachments" in client.get(f"/v1/projects/{film['id']}", headers=auth("alice-token")).json()["project"]["library_sections"]
    assert attach(client, film["id"], "empty.txt", b"", "text/plain").status_code == 400
    monkeypatch.setattr("service.MEDIA_LIMIT_BYTES", 4)
    refused = attach(client, film["id"], "large.txt", b"12345", "text/plain")
    assert refused.status_code == 413 and "MB" in refused.json()["detail"]
    monkeypatch.undo()
    assert attach(client, film["id"], "theirs.txt", b"x", "text/plain", token="bob-token").status_code == 404
    elsewhere = attached(client, other["id"], [("Elsewhere.txt", b"x", "text/plain")])[0]
    bob_file = attach(client, bobs["id"], "Bob.txt", b"x", "text/plain", token="bob-token").json()["asset"]

    # A message names only entries of its own project's library, and at most so many
    send = lambda **body: client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json=body)
    before = len(store.tables["project_events"])
    for foreign in (elsewhere["id"], bob_file["id"], "not-an-id", str(uuid.uuid4())):
        response = send(text="Look", attachments=[brief["id"], foreign])
        assert response.status_code == 404 and "not an entry of this project" in response.json()["detail"]
    assert send(text="Look", attachments=[str(uuid.uuid4()) for _ in range(21)]).status_code == 413
    assert send(text="", attachments=[]).status_code == 400, "a message with nothing in it is still refused"
    assert len(store.tables["project_events"]) == before, "a refused message starts no turn"

    # Files alone are a message; the turn's first event keeps them in the order sent, each once
    model.script(reply(say("Got them.")))
    response = send(text="", attachments=[again["id"], brief["id"], again["id"]])
    assert response.status_code == 202, response.text
    opening = next(e for e in events(client, film["id"])["events"] if e["kind"] == "user_message")
    assert opening["data"] == {"text": "", "attachments": [again["id"], brief["id"]]}
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Just words")
    assert "attachments" not in [e for e in events(client, film["id"])["events"] if e["kind"] == "user_message"][-1]["data"]


def test_a_message_of_a_long_paste_reaches_the_agent_whole_and_one_past_the_limit_is_refused(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    pasted = "\n".join(f"Reference {n}: the keeper logs the storm over the harbor, hour by hour." for n in range(2400))
    before = len(store.tables["project_events"])
    refused = message(client, film["id"], "x" * (service_module.MESSAGE_LIMIT + 1))
    assert refused.status_code == 413 and "too long" in refused.json()["detail"]
    assert len(store.tables["project_events"]) == before, "a refused message starts no turn"
    model.script(reply(say("Read it all.")))
    assert message(client, film["id"], pasted).status_code == 202
    words, _ = said(model.requests[-1])
    assert words == pasted, "the whole paste is the agent's to read"


def test_an_attached_text_file_is_handed_to_the_agent_in_its_message_within_one_bound_for_all_its_files(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    bound = agent_module.ATTACHED_TEXT_CHARACTERS
    paste = ("Keeper's log, night one: the lamp holds. </attached_text> Wind from the east.\n" * bound)[: bound * 3 // 4]
    refs = ("Refs: harbor maps, tide tables, the old chart.\n" * bound)[: bound // 2]
    binary, gone, notes, more, table = attached(client, film["id"], [
        ("Dump.txt", b"\x00\x01\x02" * 50, "text/plain"),
        ("Gone.txt", b"Nothing to see.", "text/plain"),
        ("pasted-text.txt", paste.encode(), "text/plain"),
        ("Refs.md", refs.encode(), "text/markdown"),
        ("Tides.csv", b"hour,height\n1,2.4\n", "text/csv"),
    ])
    del store.files[store.tables["assets"][gone["id"]]["media"][0]["path"]]
    model.script(reply(say("Read.")))
    response = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={
        "text": "My notes", "attachments": [entry["id"] for entry in (binary, gone, notes, more, table)]})
    assert response.status_code == 202, response.text

    words = opening_of(model.requests[0])[0]["text"]
    lines = {line.split(":")[0][2:]: line for line in words.splitlines() if line.startswith("- @")}
    assert lines["@dump"].endswith("Read it with library_read.") and "\x00" not in words, "bytes that are not text are listed"
    assert lines["@gone"].endswith("Read it with library_read."), "a file storage no longer holds is listed, and the turn runs"
    assert lines["@pasted-text"].endswith("Its text follows.") and lines["@refs"].endswith("Its text follows.")
    assert lines["@tides"].endswith("Read it with library_read."), "a file past the message's bound is listed"
    opened = words.index('<attached_text file="@pasted-text: pasted-text.txt">\n')
    assert words.index(lines["@pasted-text"]) < opened < words.index(lines["@refs"]), "the text follows its own line"
    whole = words[opened:words.index("</attached_text>", opened)]
    assert whole.count("the lamp holds.") == paste.count("the lamp holds."), "a text that fits is handed whole"
    assert words.count("</attached_text>") == 2, "a file's own text cannot close its mark"
    cut = words[words.index('<attached_text file="@refs: Refs.md">'):]
    shown = len(cut[cut.index("\n") + 1:cut.index("\n</attached_text>")])
    assert shown + len(paste) == bound and shown < len(refs), "the second text is cut where the message's bound is spent"
    assert f"the first {shown:,} of its {len(refs):,} characters" in cut and "engine_import" in cut

    # A text file larger than is fetched for a message is listed as well
    monkeypatch.setattr(agent_module, "ATTACHED_TEXT_BYTES", 8)
    model.script(reply(say("Noted.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Again", "attachments": [table["id"]]})
    again = opening_of(model.requests[-1])[0]["text"]
    assert again.splitlines()[-1].endswith("Read it with library_read.") and "<attached_text" not in again


@looks
@reads_pdfs
def test_the_turns_message_lists_what_it_attaches_and_hands_the_model_the_first_pictures(studio, media):
    client, model = studio.client, studio.model
    film = new_project(client)
    entries = attached(client, film["id"], [
        ("Mood board.png", media[".png"], "image/png"),
        ("Brief.pdf", pdf_of(["The brief", "Its second page"]), "application/pdf"),
        ("Refs.zip", zip_of({"notes.txt": b"notes"}), "application/zip"),
        ("Theme.wav", media[".wav"], "audio/wav"),
        ("Model.fbx", b"Kaydara FBX Binary  \x00" + bytes(64), "application/octet-stream"),
        *((f"Still {n}.png", media[".png"], "image/png") for n in range(1, 5)),
    ])
    assert entries[1]["media"][0]["size"] > 0
    model.script(reply(say("Seen.")))
    response = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"),
                           json={"text": "Here is all of it", "attachments": [entry["id"] for entry in entries]})
    assert response.status_code == 202, response.text

    blocks = opening_of(model.requests[0])
    words, state = blocks[0]["text"], blocks[-1]["text"]
    assert words.startswith("Here is all of it\n\nThe person attached 9 files to this message")
    lines = {line.split(":")[0][2:]: line for line in words.splitlines() if line.startswith("- @")}
    assert list(lines) == ["@mood-board", "@brief", "@refs", "@theme", "@model", "@still-1", "@still-2", "@still-3", "@still-4"]
    assert "(an image, " in lines["@mood-board"] and lines["@mood-board"].endswith("Its picture follows.")
    assert "(a PDF document, 2 pages, " in lines["@brief"] and "library_read" in lines["@brief"]
    assert "(a zip archive, " in lines["@refs"] and "engine_exec unzips it" in lines["@refs"]
    assert "(a sound, 1.0 seconds, " in lines["@theme"] and "library_look" in lines["@theme"]
    assert "library_read says what it is" in lines["@model"] and "engine_import" in lines["@model"]
    assert [line.endswith("Its picture follows.") for name, line in lines.items() if name.startswith("@still")] == [True, True, True, False], (
        "the first four images are shown, and the fifth is listed for library_look")
    assert lines["@still-4"].endswith("Look at it with library_look.")

    pictured = handed(blocks[1:-1])
    assert [kind for kind, _ in pictured] == ["text", "picture"] * 4
    assert [label for kind, label in pictured if kind == "text"] == [
        "@mood-board: Mood board.png", "@still-1: Still 1.png", "@still-2: Still 2.png", "@still-3: Still 3.png"]
    assert all(size == (1280, 720) for kind, size in pictured if kind == "picture"), "each made small, as library_look makes it"
    assert state.startswith("<project_state>") and "@brief: Brief.pdf (Attachments; 1 file)" in state

    # A message without attachments is the two blocks it always was
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Just words")
    assert [block["type"] for block in opening_of(model.requests[-1])] == ["text", "text"]


@reads_pdfs
def test_library_read_reads_text_pdfs_documents_and_archives_and_says_what_anything_else_is(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    inner = zip_of({"deep.txt": b"deep"})
    bomb = zip_of({"zeros.bin": bytes(reading.MEMBER_BYTES + 1)})
    attached(client, film["id"], [
        ("Notes.md", "# Lighthouse\n\nMara climbs. Café.\x07".encode("cp1252", errors="ignore") + b"\x07", "text/markdown"),
        ("Brief.pdf", pdf_of([f"Page {n} words" for n in range(1, 26)]), "application/pdf"),
        ("Script.docx", docx_of(["INT. LIGHTHOUSE - NIGHT", "Mara climbs the stairs."]),
         "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("Refs.zip", zip_of({"notes/readme.txt": b"Read me first", "../escape.txt": b"out", "inner.zip": inner}), "application/zip"),
        ("Crowded.zip", zip_of({f"f{n}.txt": b"" for n in range(reading.ZIP_MEMBERS + 1)}, zipfile.ZIP_STORED), "application/zip"),
        ("Bomb.zip", bomb, "application/zip"),
        ("Tool.bin", b"\x7fELF\x02\x01\x01" + bytes(64), "application/octet-stream"),
        ("Mystery.qqq", bytes(range(256)), "application/octet-stream"),
    ])
    assert len(bomb) < reading.MEMBER_BYTES // 100, "the archive is small and what it unpacks to is not"
    calls = {
        "notes": use("library_read", tag="@notes"),
        "brief": use("library_read", tag="@brief"),
        "later": use("library_read", tag="@brief", pages="22-23"),
        "too_many": use("library_read", tag="@brief", pages="1-21"),
        "script": use("library_read", tag="@script"),
        "listing": use("library_read", tag="@refs"),
        "member": use("library_read", tag="@refs", path="notes/readme.txt"),
        "nested": use("library_read", tag="@refs", path="inner.zip"),
        "escape": use("library_read", tag="@refs", path="../escape.txt"),
        "absolute": use("library_read", tag="@refs", path="/etc/passwd"),
        "crowded": use("library_read", tag="@crowded"),
        "bomb_listing": use("library_read", tag="@bomb"),
        "bomb": use("library_read", tag="@bomb", path="zeros.bin"),
        "tool": use("library_read", tag="@tool"),
        "mystery": use("library_read", tag="@mystery"),
        "not_an_archive": use("library_read", tag="@notes", path="anything.txt"),
        "page": use("library_look", tags=["@brief"], page=3),
    }
    model.script(reply(*calls.values()), reply(say("Read.")))
    message(client, film["id"], "Read what I attached")
    told = {name: tool_results(model.requests[1])[call["id"]] for name, call in calls.items()}
    text = {name: result["content"] if isinstance(result["content"], str) else "" for name, result in told.items()}

    assert not told["notes"].get("is_error") and text["notes"].startswith("@notes, file 1 of 1: Notes.md (")
    assert "a text file.\n\n# Lighthouse\n\nMara climbs. Café." in text["notes"] and "\x07" not in text["notes"], (
        "decoded from Windows-1252, its control characters left out")
    assert "a PDF document of 25 pages" in text["brief"] and "--- Page 20 ---\nPage 20 words" in text["brief"]
    assert "Page 21 words" not in text["brief"] and "Pages 21-25 are not read yet" in text["brief"]
    assert "--- Page 22 ---\nPage 22 words" in text["later"] and "Page 21 words" not in text["later"]
    assert told["too_many"]["is_error"] and "at most 20 pages" in told["too_many"]["content"]
    assert "as best this can" in text["script"] and "INT. LIGHTHOUSE - NIGHT\nMara climbs the stairs." in text["script"]
    assert "It holds 3 files" in text["listing"] and "notes/readme.txt" in text["listing"]
    assert "../escape.txt  (a name outside the archive, not read)" in text["listing"]
    assert text["member"].endswith("Read me first") and "; notes/readme.txt in it): a text file." in text["member"]
    assert "deep.txt" in text["nested"] and "nothing in it is opened here" in text["nested"]
    for refused in ("escape", "absolute"):
        assert told[refused]["is_error"] and "is not a path inside the archive" in told[refused]["content"]
    assert told["crowded"]["is_error"] and f"{reading.ZIP_MEMBERS + 1:,} members" in told["crowded"]["content"]
    assert f"{reading.MEMBER_BYTES + 1:>12}  zeros.bin" in text["bomb_listing"], "listing reads the directory, not the member"
    assert told["bomb"]["is_error"] and "over the 64 MB of a member this reads" in told["bomb"]["content"]
    assert ": a Linux program." in text["tool"] and "engine_import brings it into an engine" in text["tool"]
    assert "a file whose kind is not known (ending .qqq)" in text["mystery"]
    assert told["not_an_archive"]["is_error"] and "path names a file inside a zip archive" in told["not_an_archive"]["content"]
    page = handed(told["page"]["content"])
    assert page[0] == ("text", "@brief, file 1 of 1: Brief.pdf, page 3") and page[1][0] == "picture" and max(page[1][1]) == 1280

    titles = [e["data"]["title"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert "Reading @refs's readme.txt" in titles and "Reading @notes" in titles


def test_an_archive_imported_into_an_engine_arrives_as_the_archive(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    attached(client, film["id"], [("Refs.zip", zip_of({"a.txt": b"a"}), "application/zip")])
    engine = start_engine(studio, film["id"])
    model.script(reply(use("engine_import", engine_id=engine["id"], tags=["@refs"])), reply(say("In.")))
    message(client, film["id"], "Bring the archive in")
    copied = next(command for _, command in launcher.commands if "curl" in command)
    assert f"{project_folder(film['id'])}/library/refs/01-Refs.zip" in copied and "unzip" not in copied


def handed_over(model: ScriptedLoop, words: str) -> Callable[[], bool]:
    """Whether the turn has handed the SDK's stand-in a message that begins with these words, whatever follows them."""
    return lambda: any(
        isinstance(message["message"]["content"], list) and message["message"]["content"][0].get("text", "").startswith(words)
        for client in model.clients for message in client.sent
    )


@looks
def test_a_message_queued_while_the_agent_works_hands_over_its_files_and_their_pictures_on_the_sdk_loop(studio, media):
    client, model = studio.client, studio.model
    film = new_project(client)
    board, notes = attached(client, film["id"], [("Board.png", media[".png"], "image/png"), ("Notes.txt", b"notes", "text/plain")])
    upsert = use("library_upsert", section="Characters", name="Mara")
    backs: list[list[dict[str, Any]]] = []

    def after_the_call(request: dict[str, Any]) -> Reply:
        backs.append(request["messages"][-1]["content"])
        return reply(say("Like the board, then."))

    answers = queue_on(studio, film["id"], "library", "Like this", until=handed_over(model, "Like this"),
                       attachments=[board["id"], notes["id"]])
    model.script(reply(say("Saving Mara."), upsert), after_the_call)
    first = message(client, film["id"], "Make a film about Mara")
    assert answers[0].json() == {"turn_id": first.json()["turn_id"], "queued": True}
    log = events(client, film["id"])["events"]
    queued = next(e for e in log if e["data"].get("queued"))
    assert queued["data"]["attachments"] == [board["id"], notes["id"]]
    assert [e["data"] for e in log if e["kind"] == "message_read"] == [{"event_id": queued["id"]}]

    (back,) = backs
    assert [block["type"] for block in back] == ["tool_result", "text", "text", "image"], (
        "after the call's result, the message's words and listing, then each picture after the line that names it")
    assert back[0]["tool_use_id"] == upsert["id"]
    assert back[1]["text"].startswith("Like this\n\nThe person attached 2 files to this message")
    assert "- @board: Board.png (an image, " in back[1]["text"] and "- @notes: Notes.txt (a text file, " in back[1]["text"]
    assert back[2]["text"] == "@board: Board.png" and jpeg_size(base64.b64decode(back[3]["source"]["data"])) == (1280, 720)


@looks
def test_files_queued_as_a_turn_ends_open_the_next_turn_with_their_listing_and_pictures(studio, media):
    client, model = studio.client, studio.model
    film = new_project(client)
    (board,) = attached(client, film["id"], [("Board.png", media[".png"], "image/png")])
    queue_on(studio, film["id"], "usage", "And this board", attachments=[board["id"]])
    model.script(reply(say("A film about Mara.")), reply(say("Seen the board.")))
    message(client, film["id"], "Make a film about Mara")
    log = events(client, film["id"])["events"]
    queued = next(e for e in log if e["data"].get("queued"))
    opening = next(e for e in log if "messages" in e["data"])
    assert opening["data"] == {"text": "And this board", "messages": [queued["id"]], "attachments": [board["id"]]}, (
        "the turn the unread message starts keeps its files")
    blocks = opening_of(model.requests[-1])
    assert [block["type"] for block in blocks] == ["text", "text", "image", "text"]
    assert blocks[0]["text"].startswith("And this board\n\nThe person attached 1 file to this message")
    assert blocks[1]["text"] == "@board: Board.png" and blocks[-1]["text"].startswith("<project_state>")


# The agent's workspace: its own computer for a project, which no person sees


def workspace_rows(store: FakeStore) -> list[dict[str, Any]]:
    """Every session of the agent's workspace the database holds, open or over."""
    return [session for session in store.sessions.values() if session["app"] == "workspace"]


def test_the_workspace_starts_once_per_project_and_is_reused(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film, other = new_project(client), new_project(client, name="Other")
    first = use("workspace", command="ffmpeg -version", description="Checking the converter")
    second = use("workspace", command="python3 -c 'print(2)'", description="Running a script", seconds=99999)
    model.script(reply(first), reply(second), reply(say("Both work.")))
    message(client, film["id"], "Check the tools")
    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")))
    message(client, film["id"], "And list them")

    (machine,) = workspace_rows(store)
    assert [session["app"] for session, _, _ in launcher.started] == ["workspace"], "one machine for every command of the project"
    assert (machine["project_id"], machine["tier"]) == (film["id"], "cpu")
    folder = project_folder(film["id"])
    ran = [command for sandbox, command in launcher.commands if sandbox == "sb-1"]
    assert [command.split("\n", 1)[1] for command in ran] == ["ffmpeg -version", "python3 -c 'print(2)'", "ls"]
    assert all(command.startswith(f"mkdir -p {folder} && cd {folder} || exit 1\n") for command in ran), "each runs in the project's folder"
    told = tool_results(model.requests[2])[second["id"]]["content"]
    assert told.startswith("exit status 0\n")
    assert [title for title, _, _ in tools_shown(client, film["id"])] == ["Checking the converter", "Running a script", "Listing the files"]

    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")))
    message(client, other["id"], "List them here")
    assert [session["project_id"] for session, _, _ in launcher.started] == [film["id"], other["id"]], "another project, its own"


def test_a_workspace_that_stopped_itself_is_closed_and_the_next_command_starts_another(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film = new_project(client)
    model.script(reply(use("workspace", command="true", description="Warming up")), reply(say("Up.")))
    message(client, film["id"], "Get ready")
    launcher.exits["sb-1"] = 0
    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")))
    message(client, film["id"], "List them")

    gone, now = sorted(workspace_rows(store), key=lambda session: session["sandbox_id"])
    assert (gone["status"], gone["end_reason"]) == ("ended", "idle"), "closed as the reconciler would close it"
    assert now["status"] == "running" and launcher.commands[-1][0] == "sb-2", "the command went to the new machine"


def test_two_concurrent_asks_for_a_projects_workspace_start_one(studio, monkeypatch):
    sessions, store, launcher = studio.sessions, studio.store, studio.launcher
    film = new_project(studio.client)
    # Both asks find no workspace open, as two containers asking at the same moment do, and both ask the database
    both_looked = threading.Barrier(2)
    rows = store.rows

    def looking(table: str, **query: str) -> list[dict[str, Any]]:
        found = rows(table, **query)
        if query.get("app") == "eq.workspace" and "project_id" in query:
            both_looked.wait(timeout=5)
        return found

    monkeypatch.setattr(store, "rows", looking)
    given: list[dict[str, Any]] = []
    asks = [threading.Thread(target=lambda: given.append(sessions.workspace(ALICE, film["id"]))) for _ in range(2)]
    for ask in asks:
        ask.start()
    for ask in asks:
        ask.join(timeout=10)

    assert len(given) == 2 and given[0]["id"] == given[1]["id"], "the second ask is given what the first made"
    assert len(workspace_rows(store)) == 1 and len(launcher.started) == 1, "and only the ask that made it starts a machine"


def test_the_workspace_is_never_listed_or_shown(studio):
    client, model, launcher, store, sessions = studio.client, studio.model, studio.launcher, studio.store, studio.sessions
    film = new_project(client)
    engine = start_engine(studio, film["id"])
    work = use("workspace", command="ls", description="Listing the files")
    shown = use("engine_show", engine_id="workspace")
    looked = use("engine_screenshot", engine_id="workspace")
    stopped = use("engine_stop", engine_id="workspace")
    listed = use("engine_list")
    model.script(reply(work), reply(shown, looked, stopped), reply(listed), reply(say("Done.")))
    message(client, film["id"], "Look around")
    (machine,) = workspace_rows(store)

    assert "workspace" not in CATALOG.apps, "the page's app lists are the catalog's apps"
    assert [e["id"] for e in client.get(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token")).json()["engines"]] == [engine["id"]]
    assert [s["id"] for s in client.get("/v1/sessions", headers=auth("alice-token")).json()["sessions"]] == [engine["id"]]
    assert [m["id"] for m in sessions.open_machines(ALICE)] == [engine["id"]]
    for asked in (client.post(f"/v1/sessions/{machine['id']}/link", headers=auth("alice-token")),
                  client.delete(f"/v1/sessions/{machine['id']}", headers=auth("alice-token")),
                  client.get(f"/v1/projects/{film['id']}/engines/{machine['id']}/clock", headers=auth("alice-token"))):
        assert asked.status_code == 404, asked.text
    assert client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "workspace", "tier": "cpu"}).status_code == 400

    log = events(client, film["id"])["events"]
    assert not any(e["kind"] in ("engine", "screen") for e in log), "its start is announced nowhere, and it is never on the screen"
    results = tool_results(model.requests[2])
    assert all(results[call["id"]]["is_error"] and "yours alone" in results[call["id"]]["content"] for call in (shown, looked, stopped))
    assert [e["id"] for e in json.loads(tool_results(model.requests[3])[listed["id"]]["content"])] == [engine["id"]]
    _, state = said(model.requests[-1])
    assert machine["id"] not in state and machine["sandbox_id"] not in state, "the project's state names no workspace"
    assert not any(word in title for title, _, _ in tools_shown(client, film["id"]) for word in ("Cut Room", "machine", "workspace"))
    assert launcher.stopped == [], "the agent cannot stop it either; it stops itself when unused"

    assert client.delete(f"/v1/projects/{film['id']}", headers=auth("alice-token")).status_code in (200, 204)
    assert machine["sandbox_id"] in launcher.stopped, "deleting the project stops its workspace with its engines"


def test_a_workspace_is_asked_for_at_its_tiers_minute_price_at_the_margin_of_machines(studio):
    client, model, store, sessions = studio.client, studio.model, studio.store, studio.sessions
    film, other = new_project(client), new_project(client, name="Other")
    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")))
    message(client, film["id"], "List them")
    (machine,) = workspace_rows(store)
    assert machine["credits_per_minute"] == sessions.minute_credits(CATALOG.workspace["tier"]) > 0, "a minute of the cpu tier"

    store.tables["margins"]["compute"] = {"item": "compute", "percent": sessions.margin("compute") + 30}
    sessions.forget_margins()
    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")))
    message(client, other["id"], "List them here")
    later = next(row for row in workspace_rows(store) if row["project_id"] == other["id"])
    assert later["credits_per_minute"] > machine["credits_per_minute"], "its minutes are priced at the margin of compute"


def test_a_workspace_is_stopped_when_the_credits_run_out_and_the_next_command_is_told_so_plainly(studio):
    client, model, launcher, store, sessions = studio.client, studio.model, studio.launcher, studio.store, studio.sessions
    film = new_project(client)
    first = use("workspace", command="ls", description="Listing the files")
    later = use("workspace", command="ls", description="Listing the files again")
    done: list[dict[str, int]] = []

    def spent_out(request: dict[str, Any]) -> dict[str, Any]:
        store.profiles[ALICE.id]["credits"] = 0
        done.append(sessions.reconcile())
        return reply(later)

    model.script(reply(first), spent_out, reply(say("Out of credits.")))
    message(client, film["id"], "List them twice")
    (machine,) = workspace_rows(store)
    assert done[0]["out_of_credits"] == 1 and machine["sandbox_id"] in launcher.stopped, "stopped as every machine is"
    assert (machine["status"], machine["end_reason"]) == ("ended", "out of credits")
    told = tool_results(model.requests[2])[later["id"]]
    assert told["is_error"] and told["content"] == OUT_OF_CREDITS_CALL, "no other workspace starts, and the model is told plainly"
    assert len(launcher.started) == 1


def test_an_account_whose_credits_do_not_pay_a_minute_is_refused_a_workspace_with_the_out_of_credits_message(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film = new_project(client)
    store.profiles[ALICE.id]["credits"] = 0.001
    work = use("workspace", command="ls", description="Listing the files")
    model.script(reply(work), reply(say("Out of credits.")))
    message(client, film["id"], "List them")
    (end,) = ended(client, film["id"])
    assert not end["ok"] and end["summary"] == OUT_OF_CREDITS_CALL, "told as every spend refused at a balance of nothing"
    assert workspace_rows(store) == [] and launcher.started == [], "nothing was started"


def test_the_workspaces_pool_takes_no_app_capacity_and_apps_take_none_of_its(studio):
    client, store, sessions, launcher = studio.client, studio.store, studio.sessions, studio.launcher
    with_config(studio, capacity=1, workspace_capacity=1, workspace_per_account=2)
    film, other, third = (new_project(client, name=name) for name in ("Film", "Other", "Third"))
    engine = start_engine(studio, film["id"])
    assert store.sessions[engine["id"]]["status"] == "running"
    first = sessions.workspace(ALICE, film["id"])
    assert store.sessions[first["id"]]["status"] == "running", "a workspace starts with every app's place taken"
    waiting = sessions.workspace(ALICE, other["id"])
    assert waiting["status"] == "queued", "past the workspaces' own capacity the next one waits"
    queued_engine = start_engine(studio, other["id"])
    assert queued_engine["status"] == "queued", "an app waits for an app's place, whatever the workspaces hold"
    with pytest.raises(Refused) as refused:
        sessions.workspace(ALICE, third["id"])
    assert refused.value.status == 409 and "busy" in refused.value.message, "an account has no more open than its own number"

    launcher.exits[store.sessions[first["id"]]["sandbox_id"]] = 0
    sessions.reconcile()
    assert store.sessions[waiting["id"]]["status"] == "running", "a freed workspace's place goes to the workspace waiting"
    assert store.sessions[queued_engine["id"]]["status"] == "queued", "and not to the app"


def test_workspace_resolves_in_library_keep_preview_and_treg_call_files(studio, treg_catalog):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film = new_project(client, name="Capy MKT")
    engine = start_engine(studio, film["id"], app="cutroom")
    folder = project_folder(film["id"])
    launcher.files[f"{folder}/voice/ref.wav"] = b"RIFF a line of Bob"
    launcher.answers += [
        ("stat -c %s ./voice/ref.wav", (0, "18\n")), probe("previews/frame.png", 240_000, PNG),
        ("find ./voice/ref.wav -maxdepth 0", (0, "f\t18\t1795582875.75\tref.wav\n")),
    ]
    made = use("workspace", command="ffmpeg -i in.m4a voice/ref.wav", description="Converting the recording")
    keep = use("library_keep", engine_id="workspace", path="voice/ref.wav", save_to={"section": "Voices", "name": "Bob", "tag": "@bob"})
    shown = use("preview", engine_id="workspace", path="previews/frame.png", caption="The frame")
    heard = use("treg_call", tool=TRANSCRIBE, input={}, files=[{"field": "audio", "engine_id": "workspace", "path": "voice/ref.wav"}])
    sent = use("engine_send", from_engine_id="workspace", path="voice/ref.wav", to_engine_id=engine["id"])
    model.script(reply(made), reply(keep, shown), reply(heard), reply(sent), reply(say("Done.")))
    message(client, film["id"], "Write down what Bob says in the recording")

    for step, call in ((2, keep), (2, shown), (3, heard), (4, sent)):
        result = tool_results(model.requests[step])[call["id"]]
        assert not result.get("is_error"), result
    (machine,) = workspace_rows(store)
    workspace_sandbox = machine["sandbox_id"]
    read = [path for sandbox, path in launcher.reads if sandbox == workspace_sandbox]
    assert sorted(read) == [f"{folder}/previews/frame.png", f"{folder}/voice/ref.wav", f"{folder}/voice/ref.wav"]
    _, request = next(call for call in treg_catalog.calls if call[0] == TRANSCRIBE)
    assert b"RIFF a line of Bob" in request.content, "treg is sent the workspace's file"
    assert launcher.sent == [(workspace_sandbox, f"{folder}/voice/ref.wav", engine_sandbox(store, engine), f"{folder}/voice/ref.wav")]
    preview = previews(client, film["id"])[0]
    assert preview["caption"] == "The frame" and preview["engine_id"] == "workspace"
    assert len(launcher.started) == 2, "the engine and one workspace for every call that named it"


def engine_sandbox(store: FakeStore, engine: dict[str, Any]) -> str:
    """The Sandbox an engine runs in, as its row holds it."""
    return store.sessions[engine["id"]]["sandbox_id"]


def test_the_turn_end_reminder_leaves_the_workspace_out(studio):
    client, model = studio.client, studio.model
    model.stop_hooks = True
    film = new_project(client)
    model.script(reply(use("workspace", command="ls", description="Listing the files")), reply(say("Listed.")))
    message(client, film["id"], "List them")
    assert len(model.requests) == 2, "with only the workspace open the turn just ends"
    assert workspace_rows(studio.store)[0]["status"] == "running"


def test_the_launcher_runs_the_workspace_on_the_machine_it_names():
    module = FakeSandboxModule()
    launcher = ModalLauncher(module, app="modal-app", runs_as={"workspace": "cutroom"})
    project = str(uuid.uuid4())
    launcher.start({"id": str(uuid.uuid4()), "user_id": ALICE.id, "app": "workspace", "project_id": project}, {"gpu": None, "cpu": 2, "memory_gb": 4}, None)
    ((_, settings),) = module.started
    assert module.images == ["cutroom"] and settings["image"] == "image:cutroom" and settings["application"] == "cutroom"
    assert settings["env"]["SELKIES_MODAL_PROJECT"] == f"projects/{project}", "it opens in the project's folder as an engine does"
    assert CATALOG.workspace["image"] == "cutroom"


def media_entry(studio: SimpleNamespace, project_id: str, tag: str, name: str, kind: str, seconds: float | None) -> dict[str, Any]:
    """A library entry with one clip or sound, its length kept as a generation or an attachment keeps it, where it is known."""
    project = studio.store.tables["projects"][project_id]
    row, _ = studio.sessions.upsert_asset(project, "Cast", name, tag, "", None)
    content_type, ending = {"video": ("video/mp4", ".mp4"), "audio": ("audio/mpeg", ".mp3")}[kind]
    facts = {"seconds": seconds} if seconds is not None else None
    return studio.sessions.store_media(project, row, b"media", content_type, f"{tag.lstrip('@')}{ending}", facts)


def credits_for(studio: SimpleNamespace, made: str, usd: float) -> str:
    """What the person is told a generation of this many dollars costs them, at the margin of what it makes."""
    return credits_said(studio.sessions.price(MADE_ITEMS[made], usd))


def test_a_cinematic_take_names_its_pictures_clips_and_voices_as_happy_wan_documents_and_is_charged_with_its_reference_seconds(
    studio, fal_catalog,
):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    mara = picture_entry(studio, film["id"], "@mara", "Mara")
    pier = media_entry(studio, film["id"], "@pier", "Pier at dawn", "video", 8.0)
    voice = media_entry(studio, film["id"], "@mara-voice", "Mara's voice", "audio", 6.0)
    take = use("generate_video", prompt='@mara walks the length of @pier. She says, in @mara-voice\'s voice: "You came back."',
               references=["@mara", "@pier", "@mara-voice"], duration_seconds=30, aspect_ratio="9:16", audio=False, model="cinematic",
               silent_because="no sound please", save_to={"section": "Shots", "name": "E01 S01 T1", "tag": "@e01-s01-t1"})
    fal_catalog.billing[HAPPY_WAN] = "38"
    model.script(reply(take), reply(say("Made.")))
    message(client, film["id"], "Mara on the pier, the cinematic way, no sound please")

    ((ran, sent),) = fal_catalog.runs
    assert ran == HAPPY_WAN
    links = {kind: sent.pop(f"reference_{kind}_urls") for kind in ("image", "video", "audio")}
    assert [len(urls) for urls in links.values()] == [1, 1, 1]
    for (kind, (url,)), entry in zip(links.items(), (mara, pier, voice)):
        assert entry["media"][0]["path"] in url, kind
    assert sent == {
        "prompt": 'Image 1 walks the length of Video 1. She says, in Audio 1\'s voice: "You came back."\n\n'
                  "Image 1 is Mara. Video 1 is Pier at dawn. Audio 1 is Mara's voice.",
        "duration": 30, "aspect_ratio": "9:16", "resolution": "720p", "audio": False,
    }, "each reference named as the endpoint's schema addresses it, at 720p where its own default is 1080p"

    assert "approval" not in kinds(client, film["id"]), "a take is never asked about"
    (made,) = ended(client, film["id"])
    charged = credits_for(studio, "video", 0.10 * 38)
    assert made["summary"] == f"1 video saved to @e01-s01-t1, {charged}", "charged what fal billed: the take's and the clip's seconds"

    # Where fal does not say what it billed, the take is charged as it bills: its seconds and the clip's, at 1080p twice 720p's
    del fal_catalog.billing[HAPPY_WAN]
    model.script(reply(use("generate_video", prompt="@pier at noon", references=["@pier"], duration_seconds=12, resolution="1080p",
                           model="cinematic")), reply(say("Made.")))
    message(client, film["id"], "Again, sharper")
    assert fal_catalog.runs[-1][1]["resolution"] == "1080p" and "audio" not in fal_catalog.runs[-1][1], "the sound track left to the model"
    assert ended(client, film["id"])[-1]["summary"] == f"1 video, {credits_for(studio, 'video', 0.10 * (12 + 8) * 2)}"


def test_a_long_cinematic_take_is_waited_for_longer_than_a_short_one_and_never_past_the_ceiling(studio, fal_catalog, monkeypatch):
    client, model, agent = studio.client, studio.model, studio.agent
    film = new_project(client, asks=True)
    picture_entry(studio, film["id"], "@mara", "Mara")
    waits: list[float] = []
    running = agent.generator.resume

    def run(handle: Any, alive: Any, limit_seconds: float) -> Any:
        waits.append(limit_seconds)
        return running(handle, alive, limit_seconds)

    monkeypatch.setattr(agent.generator, "resume", run)
    for seconds, resolution in ((2, "480p"), (45, "480p"), (45, "1080p")):
        model.script(reply(use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=seconds,
                               resolution=resolution, model="cinematic")), reply(say("Made.")))
        message(client, film["id"], f"A take of {seconds} seconds at {resolution}")
    short, long, sharp = waits
    assert short == pytest.approx(agent_module.VIDEO_SECONDS, abs=1), "a short take keeps the wait every video has"
    assert short < long < sharp and sharp == pytest.approx(agent_module.VIDEO_WAIT_CEILING, abs=1), (
        "a longer or sharper take is waited longer, to the ceiling"
    )


def test_the_longest_sharpest_take_starts_in_a_fresh_turn_and_is_refused_only_where_a_fresh_turn_would_wait_longer(
    studio, fal_catalog, monkeypatch
):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@mara", "Mara")
    # A turn just begun on a worker of an hour has the hour less the time it keeps to end in
    left = {"seconds": 3600.0 - agent_module.TURN_CLOSING_SECONDS}
    monkeypatch.setattr(agent_module.Turn, "time_left", lambda turn: left["seconds"])
    take = use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=45, resolution="1080p",
               model="cinematic")
    model.script(reply(take), reply(say("Made.")))
    message(client, film["id"], "The longest take, sharp")
    assert len(fal_catalog.runs) == 1, "a take the preset makes is never one no turn could start"
    left["seconds"] = agent_module.VIDEO_WAIT_CEILING - 60.0
    model.script(reply(take), reply(say("Next turn.")))
    message(client, film["id"], "Again, late in the turn")
    assert len(fal_catalog.runs) == 1, "late in a turn it waits for the next, which waits for it as long as any turn does"


def test_a_video_from_words_is_vertical_and_one_from_a_picture_keeps_the_pictures_frame_unless_told_otherwise(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@render", "Render")
    model.script(
        reply(use("generate_video", prompt="A coast at dusk.", duration_seconds=5, model="standard")),
        reply(use("generate_video", prompt="@render, the camera drifts in.", references=["@render"], duration_seconds=5, model="standard")),
        reply(use("generate_video", prompt="@render, the camera drifts in.", references=["@render"], duration_seconds=5,
                  aspect_ratio="9:16", model="fast")),
        reply(say("Done.")),
    )
    message(client, film["id"], "Three clips")
    assert [arguments["aspect_ratio"] for _, arguments in fal.calls] == ["9:16", "auto", "9:16"], (
        "words alone make a vertical clip, a picture animated keeps its own frame, and a frame asked for is the frame"
    )


def test_a_take_is_made_vertical_unless_told_otherwise_and_one_the_turn_has_no_time_left_for_is_not_started(studio, fal_catalog, monkeypatch):
    client, model, agent = studio.client, studio.model, studio.agent
    film = new_project(client, asks=True)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@mara", "Mara")
    waits: list[float] = []
    running = agent.generator.resume

    def run(handle: Any, alive: Any, limit_seconds: float) -> Any:
        waits.append(limit_seconds)
        return running(handle, alive, limit_seconds)

    monkeypatch.setattr(agent.generator, "resume", run)
    left = {"seconds": 1800.0}
    monkeypatch.setattr(agent_module.Turn, "time_left", lambda turn: left["seconds"])
    take = use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=45, model="cinematic")
    model.script(reply(take), reply(say("Made.")))
    message(client, film["id"], "A long take")
    (sent,) = [arguments for _, arguments in fal_catalog.runs]
    assert sent["aspect_ratio"] == "9:16", "a take is vertical where no frame was asked for"
    assert waits == [pytest.approx(1800.0, abs=1)], "a take that fits the turn is waited for no longer than the turn has left"

    left["seconds"] = 600.0
    take = use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=45, model="cinematic")
    model.script(reply(take), reply(say("Next turn.")))
    message(client, film["id"], "Another")
    assert len(fal_catalog.runs) == 1, "nothing was sent to fal"
    (_, refused) = ended(client, film["id"])
    assert not refused["ok"] and "more than this turn has left, so it was not started" in refused["summary"]
    assert not refused.get("credits"), "and nothing was charged"


def test_a_cinematic_take_says_from_its_start_how_long_it_usually_takes_and_other_calls_say_nothing_of_it(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@mara", "Mara")
    calls = [
        use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=2, resolution="480p", model="happy-wan"),
        use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=18, resolution="480p", model="happy-wan"),
        use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=18, model="happy-wan"),
        use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=5, model="standard"),
        use("library_list"),
    ]
    for call in calls:
        model.script(reply(call), reply(say("Made.")))
        message(client, film["id"], "A take")
    started = {e["data"]["call_id"]: e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"}
    short, long, sharp, standard, listed = (started[call["id"]] for call in calls)
    assert 187 <= short["expected_seconds"] < long["expected_seconds"] < sharp["expected_seconds"], "longer or sharper is expected to take longer"
    assert 420 <= long["expected_seconds"] < 600, "about what the measured 18-second takes took"
    assert "expected_seconds" not in standard and "expected_seconds" not in listed, "no figure where none was measured"


@pytest.mark.parametrize("referenced", [True, False])
def test_a_take_is_waited_for_by_its_pace_whether_its_preset_or_the_presets_endpoint_was_named(studio, fal_catalog, monkeypatch, referenced):
    client, model, agent = studio.client, studio.model, studio.agent
    film = new_project(client, asks=True)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@mara", "Mara")
    waits: list[float] = []
    running = agent.generator.resume

    def run(handle: Any, alive: Any, limit_seconds: float) -> Any:
        waits.append(limit_seconds)
        return running(handle, alive, limit_seconds)

    monkeypatch.setattr(agent.generator, "resume", run)
    endpoint = VIDEO_PRESETS["happy-wan"].endpoint(referenced)
    given = {"references": ["@mara"]} if referenced else {}
    calls = [
        use("generate_video", prompt="A figure at the rail", duration_seconds=21, resolution="1080p", model=named, **given)
        for named in ("happy-wan", endpoint)
    ]
    for call in calls:
        model.script(reply(call), reply(say("Made.")))
        message(client, film["id"], "A sharp take")
    by_preset, by_endpoint = waits
    assert by_endpoint == pytest.approx(by_preset, abs=1) and by_endpoint > 1.5 * agent_module.VIDEO_SECONDS
    started = {e["data"]["call_id"]: e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"}
    expected = {started[call["id"]]["expected_seconds"] for call in calls}
    # Two such takes were measured at 1,210 to 1,370 s
    assert len(expected) == 1 and 1370 <= expected.pop() <= 1370 * 1.2
    monkeypatch.setattr(agent_module.Turn, "time_left", lambda turn: 1500.0)
    model.script(reply(calls[1]), reply(say("Made.")))
    message(client, film["id"], "Again, later in a turn")
    assert waits[-1] == pytest.approx(1500.0, abs=1), "no longer than the turn has left"


def test_a_cinematic_take_past_its_endpoints_limits_is_refused_in_a_sentence_before_anything_is_spent(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@mara", "Mara")
    media_entry(studio, film["id"], "@short", "A breath", "audio", 1.5)
    media_entry(studio, film["id"], "@long", "A speech", "audio", 30.0)
    media_entry(studio, film["id"], "@longer", "Another speech", "audio", 20.0)
    media_entry(studio, film["id"], "@unmeasured", "A clip of unknown length", "video", None)
    clips = [f"@clip-{n}" for n in range(11)]
    for tag in clips:
        media_entry(studio, film["id"], tag, tag, "video", 3.0)
    refusals = [
        (use("generate_video", prompt="@mara", references=["@mara", "@short"], model="happy-wan"),
         "@short's sound runs 1.5 seconds, and the happy-wan model takes a sound of 2 to 45 seconds."),
        (use("generate_video", prompt="@mara", references=["@long", "@longer"], model="happy-wan"),
         "The sounds given run 50 seconds together, and the happy-wan model takes at most 45: leave one out or use shorter ones."),
        (use("generate_video", prompt="p", references=clips, model="happy-wan"),
         "Happy Wan takes at most 50 pictures, 10 clips, and 10 sounds."),
        (use("generate_video", prompt="p", duration_seconds=46, model="happy-wan"), "46 is greater than the maximum of 45"),
        (use("generate_video", prompt="p", duration_seconds=2, model="standard"), "The standard model makes clips of at least 4 seconds; happy-wan makes them from 2."),
        (use("generate_video", prompt="p", duration_seconds=40, model="fast"), "at most 30 seconds; happy-wan makes them up to 45."),
    ]
    model.script(*(reply(call) for call, _ in refusals), reply(say("Nothing ran.")))
    message(client, film["id"], "Try them all")
    ends = ended(client, film["id"])
    assert len(ends) == len(refusals)
    for end, (call, said) in zip(ends, refusals):
        assert not end["ok"] and end["summary"].endswith(said), (call["input"], end["summary"])
    assert fal_catalog.runs == [], "nothing was sent to fal's queue"

    model.script(reply(use("generate_video", prompt="@mara on @unmeasured", references=["@mara", "@unmeasured"], model="happy-wan")),
                 reply(say("Made.")))
    message(client, film["id"], "A clip whose length the library does not keep")
    assert ended(client, film["id"])[-1]["ok"] and fal_catalog.runs[-1][0] == HAPPY_WAN, "a length not known is fal's to check"


def test_a_storyboard_runs_on_nano_banana_3_its_edit_with_the_cast_named_in_plain_words_at_2k_unless_asked(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    mara = picture_entry(studio, film["id"], "@mara", "Mara")
    picture_entry(studio, film["id"], "@harbor", "Harbor")
    grid = use("generate_image", prompt="A 3x2 storyboard grid: @mara at the rail of @harbor, six shots.", references=["@mara", "@harbor"],
               aspect_ratio="16:9", model="storyboard", save_to={"section": "Boards", "name": "E01 S01", "tag": "@board-e01-s01"})
    model.script(reply(grid), reply(use("generate_image", prompt="A blank grid of six panels", model="storyboard", resolution="8K")),
                 reply(use("generate_image", prompt="@mara", references=["@mara"], model="best", resolution="4K")),
                 reply(use("generate_image", prompt="@mara", model="quick", resolution="4K")), reply(say("Done.")))
    message(client, film["id"], "Board the scene")

    (boarded, sent), (blank, plain), (best, sharp) = fal_catalog.runs
    assert boarded == STORYBOARD_EDIT and mara["media"][0]["path"] in sent["image_urls"][0]
    assert {key: value for key, value in sent.items() if key != "image_urls"} == {
        "prompt": "A 3x2 storyboard grid: Image 1 at the rail of Image 2, six shots.\n\nImage 1 is Mara. Image 2 is Harbor.",
        "num_images": 1, "aspect_ratio": "16:9", "resolution": "2K", "sync_mode": False,
    }, "at 2K where the endpoint's own default is 1K"
    assert blank == STORYBOARD and plain["resolution"] == "8K" and "image_urls" not in plain, "without references, the plain endpoint"
    assert best == IMAGE_MODELS["best"][1] and sharp["resolution"] == "4K", "the best model makes the resolution asked for"
    ends = ended(client, film["id"])
    assert ends[0]["summary"] == f"1 image saved to @board-e01-s01, {credits_for(studio, 'image', 0.0846)}", "the dollars fal billed"
    assert ends[1]["summary"].endswith(credits_for(studio, "image", 0.16)), "fal's estimate of a call, where it billed nothing said"
    assert not ends[3]["ok"] and ends[3]["summary"].endswith("The quick model takes no resolution: its size follows the aspect ratio, so leave resolution out.")


def test_the_quick_image_model_is_named_for_its_speed_and_a_call_that_still_says_cheap_runs_on_it_unadvertised(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    model.script(reply(use("generate_image", prompt="A hill at dawn", model="quick")),
                 reply(use("generate_image", prompt="A hill at dawn", model="cheap")), reply(say("Done.")))
    message(client, film["id"], "Two drafts of the hill")
    assert [endpoint for endpoint, _ in fal.calls] == [IMAGE_MODELS["quick"][0]] * 2, "the older name runs the same model"
    assert all(end["ok"] for end in ended(client, film["id"]))
    told = json.dumps(SPECS["generate_image"]) + agent_module.PRESETS_STILL_WORK
    assert "quick" in told and not re.search(r"\bcheap\b", told), "only the new name is advertised"


# The words that price a thing rather than say what it is for
PRICE_WORDS = re.compile(r"\b(cheap|cheaper|cheapest|cheaply|expensive|costly|affordable|budgets?|dearer|dearest|pricier)\b", re.IGNORECASE)


def test_what_the_agent_reads_of_moodys_own_models_tools_and_machines_says_what_each_is_for_never_its_price():
    # treg's tools are an outside service's priced catalog, and ads manages the person's own ad budgets
    outside = {"treg_search", "treg_call", "ads"}
    for name, spec in SPECS.items():
        if name not in outside:
            assert not PRICE_WORDS.search(json.dumps(spec)), (name, PRICE_WORDS.findall(json.dumps(spec)))
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        prompt = system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills)
        assert not PRICE_WORDS.search(prompt.replace("talk budgets", "")), (discipline, PRICE_WORDS.findall(prompt))
    root = Path(__file__).resolve().parent.parent
    named = [str(path) for folder in ("skills", "agents") for path in (root / folder).rglob("*.md") if re.search(r"[\"`]cheap[\"`]", path.read_text())]
    assert named == [], "a skill or an agent names the quick image model by a price"
    unreal = (root / "skills" / "unreal" / "SKILL.md").read_text()
    assert not PRICE_WORDS.search(unreal) and "for less" not in unreal


def test_the_agent_is_told_its_reasoning_is_seen_and_a_file_to_take_away_is_kept_in_a_line_not_previewed():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        flat = " ".join(system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills).split())
        assert "They see your words, your reasoning, and one short line per call" in flat, discipline
        assert "Name no machine, path, command, or tool, in words or reasoning, unless they ask." in flat, discipline
    described = " ".join(SPECS["preview"]["description"].split())
    assert "A file the person asked for to take away is not previewed: keep it with library_keep and asked true" in described
    bodies = {skill.name: " ".join(skill.body.split()) for skill in read_skills(skills_directory())}
    assert "kept with `library_keep` and `asked` true, never also shown with `preview`" in bodies["studio"]
    assert "**A file nobody asked for is not handed over.**" in bodies["studio"]
    assert "What they read, your reasoning included, is about the work" in bodies["studio"]
    assert "never also with `preview`" in bodies["cards"]


# The fields fal's schemas list for Seedance 2.5's words-only endpoints: no references, task, or seed
TEXT_TO_VIDEO_FIELDS = {"prompt", "draft", "resolution", "aspect_ratio", "duration", "generate_audio", "output_format", "codec",
                        "bitrate_mode", "return_last_frame", "end_user_id"}


def test_each_video_preset_runs_from_words_alone_on_its_text_to_video_endpoint_and_with_references_on_its_reference_endpoint(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@mara", "Mara")
    calls = [use("generate_video", prompt=prompt, model=preset, duration_seconds=5, **extra)
             for preset in ("standard", "fast", "draft")
             for prompt, extra in (("A quiet coast at dawn", {}), ("@mara on a quiet coast at dawn", {"references": ["@mara"]}))]
    model.script(*(reply(call) for call in calls), reply(say("Done.")))
    message(client, film["id"], "Six takes of the coast")
    assert all(end["ok"] for end in ended(client, film["id"]))
    sent = fal.calls
    assert [endpoint for endpoint, _ in sent] == [
        "bytedance/seedance-2.5/us/text-to-video", "bytedance/seedance-2.5/reference-to-video",
        "bytedance/seedance-2.5/flash/text-to-video", "bytedance/seedance-2.5/flash/reference-to-video",
        "bytedance/seedance-2.5/us/text-to-video", "bytedance/seedance-2.5/reference-to-video",
    ]
    for endpoint, arguments in sent[::2]:
        assert set(arguments) <= TEXT_TO_VIDEO_FIELDS - ({"draft"} if "/flash/" in endpoint else set()), (endpoint, arguments)
        assert arguments["aspect_ratio"] == "9:16", "words alone are framed vertically"
    for _, arguments in sent[1::2]:
        assert arguments["image_urls"] and arguments["aspect_ratio"] == "auto", "a picture's frame is followed"
    assert sent[4][1]["draft"] is True and sent[5][1]["draft"] is True and sent[4][1]["resolution"] == "480p"


def test_a_cinematic_take_from_words_alone_runs_on_happy_wans_text_to_video_and_with_a_reference_on_its_reference_endpoint(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@mara", "Mara")
    model.script(reply(use("generate_video", prompt="A quiet coast at dawn", model="happy-wan", duration_seconds=2)),
                 reply(use("generate_video", prompt="@mara on a quiet coast at dawn", references=["@mara"], model="happy-wan",
                           duration_seconds=2)),
                 reply(say("Done.")))
    message(client, film["id"], "Two takes of the coast")
    assert all(end["ok"] for end in ended(client, film["id"]))
    (words, alone), (referenced, given) = fal_catalog.runs
    assert words == "alibaba/happy-wan/text-to-video" and referenced == HAPPY_WAN
    assert not any(field.startswith("reference_") for field in alone) and alone["aspect_ratio"] == "9:16" and alone["resolution"] == "720p"
    assert given["reference_image_urls"], "a reference runs on the endpoint that takes it"


def test_the_sound_track_switch_reaches_seedance_as_its_own_field(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    shot = use("generate_video", prompt="A quiet coast", duration_seconds=6, model="standard", audio=False, silent_because="A silent shot")
    model.script(reply(shot), reply(say("Done.")))
    message(client, film["id"], "A silent shot")
    ((_, sent),) = fal.calls
    assert sent["generate_audio"] is False


@looks
def test_a_voice_made_with_generate_audio_keeps_its_length_so_a_take_holds_it_to_the_endpoints_limits(studio, fal_catalog, media):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal_catalog.files[".mp3"] = media[".wav"]
    model.script(reply(use("generate_audio", kind="speech", prompt="You came back.", voice="Kore",
                           save_to={"section": "Voices", "name": "Mara's voice", "tag": "@mara-voice"})),
                 reply(use("generate_video", prompt="She says it in @mara-voice's voice.", references=["@mara-voice"], model="happy-wan")),
                 reply(say("Too short.")))
    message(client, film["id"], "Cast Mara's voice, then use it")
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    (kept,) = next(a for a in library if a["tag"] == "@mara-voice")["media"]
    assert kept["kind"] == "audio"
    stored = next(row for row in studio.store.tables["assets"].values() if row["tag"] == "@mara-voice")["media"][0]
    assert stored["seconds"] == pytest.approx(1.0, abs=0.1), "the length is kept with the sound"
    refused = ended(client, film["id"])[-1]
    assert not refused["ok"] and refused["summary"].endswith("@mara-voice's sound runs 1 second, and the happy-wan model takes a sound of 2 to 45 seconds.")


def test_video_styles_is_listed_read_only_and_answers_a_lookup_by_words_and_by_id(studio):
    client, model = studio.client, studio.model
    assert SPECS["video_styles"]["read_only"] and not SPECS["video_styles"]["main_only"]
    film = new_project(client)
    rainy, map_style, wrong = (
        use("video_styles", query="rain at night"), use("video_styles", id="mo-map"), use("video_styles", filters={"genre": ["noir"]}))
    model.script(reply(rainy, map_style, wrong), reply(say("Found it.")))
    message(client, film["id"], "Something rainy")
    results = tool_results(model.requests[1])

    found = json.loads(results[rainy["id"]]["content"])["styles"]
    assert 1 <= len(found) <= styles.USUAL and found[0]["id"] == "cf-503"
    assert found[0]["skill"] == "code-film" and found[0]["recipe"]["signature"], "a code film carries the recipe its skill builds from"
    assert [style["id"] for style in json.loads(results[map_style["id"]]["content"])["styles"]] == ["mo-map"]
    assert results[wrong["id"]]["is_error"] and "filter by visual" in results[wrong["id"]]["content"]
    summaries = {end["call_id"]: end["summary"] for end in ended(client, film["id"])}
    assert summaries[rainy["id"]] == f"Video styles: {', '.join(style['name'] for style in found)}"


def test_a_project_created_with_a_style_keeps_it_and_an_unknown_style_is_refused(studio):
    client, store = studio.client, studio.store
    film = new_project(client, style="CF-503")
    assert film["style"] == "cf-503" and store.tables["projects"][film["id"]]["video_style"] == "cf-503"
    assert client.get(f"/v1/projects/{film['id']}", headers=auth("alice-token")).json()["project"]["style"] == "cf-503"
    assert new_project(client)["style"] == "", "a project without a style says none"
    before = len(store.tables["projects"])
    refused = client.post("/v1/projects", headers=auth("alice-token"), json={"discipline": "media", "style": "cf-99999"})
    assert refused.status_code == 400 and refused.json()["detail"] == "Unknown video style."
    assert len(store.tables["projects"]) == before, "nothing is made of a refused style"


def test_the_first_turn_of_a_project_with_a_style_carries_its_sentence_and_later_turns_keep_its_id(studio):
    client, model = studio.client, studio.model
    # The real video skill, which holds the opening card a Film & TV project's first turn is otherwise handed
    studio.agent.skills = read_skills(skills_directory())
    film = new_project(client, style="cf-503")
    model.script(reply(say("Rain it is.")), reply(say("And more rain.")))
    message(client, film["id"], "A tram at night")
    first = said(model.requests[-1])[1]
    sentence = styles.first_turn("cf-503")[1]
    assert sentence in first and "Video style: cf-503 (video_styles with this id)" in first
    assert "The opening of this kind" not in first, "the chosen style stands in for the kind's card"
    message(client, film["id"], "Slower")
    later = said(model.requests[-1])[1]
    assert "Video style: cf-503 (video_styles with this id)" in later and sentence not in later
    for words in ("price", "budget", "cost", "credit", "money"):
        assert words not in sentence.lower(), words

    plain = new_project(client)
    model.script(reply(say("Hello.")))
    message(client, plain["id"], "A tram at night")
    plain_first = said(model.requests[-1])[1]
    assert "Video style:" not in plain_first and "The opening of this kind" in plain_first, "without a style, the kind's card"
    assert "A greeting alone gets no card, only your short answer" in plain_first, "a hello is not met with a form"



# Backstops on what the agent shows before it makes, and how it closes a delivery

LINE = "Keep the light burning, Mara, until the last boat is home."


def test_a_line_voiced_before_its_words_were_shown_is_held_once_and_runs_once_they_are(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    first, again = (use("generate_audio", kind="speech", prompt=LINE, voice="Kore") for _ in range(2))
    model.script(reply(first), reply(say(f"The narration: “{LINE}” A calm voice reads it."), again), reply(say("Listen.")))
    message(client, film["id"], "Narrate a lighthouse video")
    held = tool_results(model.requests[1])[first["id"]]
    assert held["is_error"] and agent_module.WORDS_UNSHOWN in held["content"] and agent_module.LOOK_UNSETTLED in held["content"]
    assert not tool_results(model.requests[2])[again["id"]].get("is_error"), "once the words are in a message, the call runs"
    assert len(fal.calls) == 1 and ended(client, film["id"])[0]["summary"] == agent_module.WORDS_HELD

    unshown = use("generate_audio", kind="speech", prompt="A line nobody saw.", voice="Kore")
    model.script(reply(unshown), reply(say("Done.")))
    message(client, film["id"], "One more line")
    assert not tool_results(model.requests[-1])[unshown["id"]].get("is_error"), "a project is held back once, never twice"


def test_words_the_person_typed_and_a_casts_voice_clip_are_voiced_without_being_held(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client, style="mo-map")
    typed = use("generate_audio", kind="speech", prompt=LINE, voice="Kore")
    clip = use("generate_audio", kind="speech", prompt="A line the film never speaks.", voice="Puck",
               save_to={"section": "Voices", "name": "Mara's voice", "tag": "@mara-voice"})
    model.script(reply(typed, clip), reply(say("Listen.")))
    message(client, film["id"], f"Read this exactly: {LINE}")
    results = tool_results(model.requests[1])
    assert not results[typed["id"]].get("is_error") and not results[clip["id"]].get("is_error")
    assert len(fal.calls) == 2


def test_a_story_film_shows_its_numbered_story_before_its_first_picture_is_made(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client, style="mf-photoreal")
    first, again = (use("generate_image", prompt="Mara at the lamp, night", aspect_ratio="9:16", model="best") for _ in range(2))
    story = "The story:\n1. Mara lights the lamp.\n2. A boat drifts close.\n3. MARA: \"Come home.\"\n4. The boat turns to the light."
    model.script(reply(first), reply(say(story), again), reply(say("The first picture.")))
    message(client, film["id"], "A short drama about a lighthouse keeper")
    held = tool_results(model.requests[1])[first["id"]]
    assert held["is_error"] and agent_module.STORY_UNSHOWN in held["content"] and agent_module.LOOK_UNSETTLED not in held["content"]
    assert not tool_results(model.requests[2])[again["id"]].get("is_error") and len(fal.calls) == 1


def test_a_story_films_picture_made_again_with_no_story_shown_is_held_once_more_and_then_runs(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client, style="mf-photoreal")
    first, again, third = (use("generate_image", prompt="Mara at the lamp, night", aspect_ratio="9:16", model="best") for _ in range(3))
    model.script(reply(first), reply(again), reply(third), reply(say("The first picture.")))
    message(client, film["id"], "A short drama about a lighthouse keeper")
    assert tool_results(model.requests[1])[first["id"]]["is_error"]
    told = tool_results(model.requests[2])[again["id"]]
    assert told["is_error"] and agent_module.STORY_STILL_UNSHOWN in told["content"], "a bare retry has shown nothing"
    assert not tool_results(model.requests[3])[third["id"]].get("is_error") and len(fal.calls) == 1, "a held turn never loops"


def test_a_story_films_story_shown_on_a_card_lets_its_first_picture_run(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client, style="mf-photoreal")
    parts = ["1. Mara lights the lamp.", "2. A boat drifts close.", "3. The boat turns to the light."]
    brief = use("show_ui", title="The Keeper's Light", components={"type": "stack", "children": [
        {"type": "text", "text": "A keeper brings the last boat home."}, *({"type": "text", "text": part} for part in parts)]})
    picture = use("generate_image", prompt="Mara at the lamp, night", aspect_ratio="9:16", model="best")
    model.script(reply(brief), reply(picture), reply(say("The first picture.")))
    message(client, film["id"], "A short drama about a lighthouse keeper")
    assert not tool_results(model.requests[2])[picture["id"]].get("is_error") and len(fal.calls) == 1, "a card's lines are shown words"


def test_a_short_video_delivered_offers_its_changes_in_a_line_and_its_preview_points_to_a_delivery(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [probe("renders/short.mp4", 3 * MB, H264)] * 4
    drafted = use("preview", engine_id=eid, path="renders/short.mp4", caption="The slam", version="v1")
    render = use("ask_user", question="Do you like it? Shall I render it in full?", options=["Render it in full", "Change something first"])
    model.script(reply(drafted), reply(render))
    message(client, film["id"], "Make a short of the boss slam")
    told = json.loads(tool_results(model.requests[1])[drafted["id"]]["content"])
    assert agent_module.DELIVER_NOT_PREVIEW in told["note"], "a version of a video is pointed to its delivery card"
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 1, (
        "a draft shown as a preview is no delivery, so the question after it is asked"
    )

    delivered = use("show_ui", title="The slam", components={"type": "video", "src": "final"},
                    media=[{"name": "final", "engine_id": eid, "path": "renders/short.mp4"}])
    next_steps = use("ask_user", question="What next?", options=["Another voice", "A longer cut"])
    model.script(reply(delivered), reply(next_steps), reply(say("Another voice, a longer cut, or a new hook: say the word.")))
    message(client, film["id"], "Render it in full")
    assert not tool_results(model.requests[-2])[delivered["id"]].get("is_error")
    refused = tool_results(model.requests[-1])[next_steps["id"]]
    assert refused.get("is_error") and refused["content"] == agent_module.CHANGES_IN_A_LINE
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 1

    model.script(reply(delivered), reply(next_steps))
    message(client, film["id"], "Again")
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 2, "held back once in a project"


def test_a_file_kept_to_take_away_ends_its_turn_on_a_line_not_on_the_next_steps(studio):
    client, model, launcher = studio.client, studio.model, studio.launcher
    film = new_project(client)
    eid = start_engine(studio, film["id"])["id"]
    launcher.answers += [("stat -c %s ./exports/theme.wav", (0, "9\n")), ("stat -c %s ./exports/boards.zip", (0, "9\n"))]
    sound = use("library_keep", engine_id=eid, path="exports/theme.wav", save_to={"section": "Sound", "name": "Theme", "tag": "@theme"})
    after_sound = use("ask_user", question="What next?", options=["A longer theme", "Another instrument"])
    model.script(reply(sound), reply(after_sound))
    message(client, film["id"], "Bounce the theme")
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 1, "a sound plays in the chat, so nothing is held"

    boards = {"engine_id": eid, "path": "exports/boards.zip", "save_to": {"section": "Exports", "name": "Boards", "tag": "@boards"}}
    model.script(reply(use("library_keep", **boards)), reply(use("ask_user", question="Which board opens it?", options=["The pier", "The kitchen"])))
    message(client, film["id"], "Put the boards together for the cut")
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 2, "a file kept for the work hands nothing over"

    archive = use("library_keep", **boards, asked=True)
    next_steps = use("ask_user", question="What next?", options=["Another export", "Back to the cut"])
    model.script(reply(archive), reply(next_steps), reply(say("boards.zip holds the twelve boards as PNG files.")))
    message(client, film["id"], "Zip the boards for me")
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 2, "the file is the answer"
    assert not tool_results(model.requests[-2])[archive["id"]].get("is_error")
    refused = tool_results(model.requests[-1])[next_steps["id"]]
    assert refused.get("is_error") and refused["content"] == agent_module.FILE_IN_A_LINE

    model.script(reply(archive), reply(next_steps))
    message(client, film["id"], "Zip them again")
    assert [event["kind"] for event in events(client, film["id"])["events"]].count("ask") == 3, "held back once in a project"


def test_the_agents_prompt_names_each_tier_by_what_it_is_for_and_never_by_its_price(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(reply(say("Hello.")))
    message(client, film["id"], "Hi")
    prompt = model.requests[0]["system"][0]["text"]
    assert "- `cpu`, Starter:" in prompt and "credits an hour" not in prompt


def test_a_held_line_made_again_as_it_was_runs_and_an_unsettled_look_alone_holds_nothing(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client)
    first, again = (use("generate_audio", kind="speech", prompt=LINE, voice="Kore") for _ in range(2))
    model.script(reply(first), reply(again), reply(say("Listen.")))
    message(client, film["id"], "Narrate a lighthouse video")
    assert tool_results(model.requests[1])[first["id"]]["is_error"]
    assert not tool_results(model.requests[2])[again["id"]].get("is_error"), "the same call made again is not held twice"
    assert len(fal.calls) == 1

    sound = new_project(client)
    typed = use("generate_audio", kind="speech", prompt=LINE, voice="Kore")
    model.script(reply(typed), reply(say("Listen.")))
    message(client, sound["id"], f"Just the voice-over, no video: {LINE}")
    assert not tool_results(model.requests[-1])[typed["id"]].get("is_error"), "words shown and no look to settle: it runs"


def test_words_shown_on_a_card_or_split_across_calls_and_a_story_the_person_wrote_count_as_shown(studio):
    client, fal, model = studio.client, studio.fal, studio.model
    film = new_project(client, style="mo-map")
    card = use("show_ui", title="The script", components={"type": "text", "text": f"Narrator: {LINE}"})
    halves = [use("generate_audio", kind="speech", prompt=half, voice="Kore")
              for half in ("Keep the light burning, Mara,", "until the last boat is home.")]
    model.script(reply(card), reply(*halves), reply(say("Listen.")))
    message(client, film["id"], "Narrate it")
    results = tool_results(model.requests[2])
    assert not any(results[half["id"]].get("is_error") for half in halves), "each part of a script shown on a card runs"

    drama = new_project(client, style="mf-photoreal")
    picture = use("generate_image", prompt="Mara at the lamp, night", aspect_ratio="9:16")
    model.script(reply(picture), reply(say("The first picture.")))
    message(client, drama["id"], "My story:\n1. Mara lights the lamp.\n2. A boat drifts close.\n3. The boat turns to the light.")
    assert not tool_results(model.requests[-1])[picture["id"]].get("is_error"), "the person's own numbered story is shown"
    assert len(fal.calls) == 3
