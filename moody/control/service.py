# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What Moody does for a user, whoever asks: the web API and the MCP endpoint both call this.

A session is a row in Supabase and a Sandbox on Modal, and this module keeps the
two in step. The row moves only through the database's own functions
(`moody/supabase/migrations`), each one transaction, so the rules about
credits, limits, and the queue hold whatever happens here; the Sandbox is
started, linked, and stopped through the launcher the `selkies-modal` command
uses (`addons/modal/sandbox.py`), so a session a user starts from the site is
the session that command starts.

Starting and stopping a Sandbox takes seconds, so neither happens inside a
request. A request records what was asked and hands the rest to a job
(`Jobs`), and the page polls; a job that dies leaves a row the reconciler
(`Sessions.reconcile`) finds. That reconciler is also the whole of monitoring
and metering: once a minute it charges what ran, ends what ran out of credits,
closes the row of every Sandbox that ended itself (idle, stopped, at its time
limit, or crashed), starts again in its place a machine that reached its time
limit, fails what never started, and starts what was queued.

Everything a person spends is credits, which the database keeps to three
decimals. What Moody pays for on their behalf is charged at its cost plus the
margin of its item (`charge`), and a machine at its tier's price in whole
credits an hour (`hour_credits`), its cost plus the margin of `compute`,
charged by the minute at a sixtieth of that. A charge takes what is left of
the week's allowance of the account's plan first and its extra credits (the
balance) after (`usage`), and every gate on what an account may spend reads
the two together (`balance`). An item's margin is the
catalog's default unless the operator set another in the admin page, which
reaches every container within `MARGIN_SECONDS` (`margin`).

A machine keeps its work wherever it ends but a crash: each app saves into the
project folder as the machine stops, and the next machine of that app in the
project reopens it. What a page shows before an end is the engine's clock
(`Sessions.engine_clock`): when it would stop for being unused, and when it
reaches its time limit.

Each user's sessions mount their own directory of the workspace Volume, and
nothing else of it, which is what keeps one user's files out of another's
session.

A project's agent also has a machine of its own, its workspace
(`Sessions.workspace`): a session of the internal app `WORKSPACE`, which no
person starts, lists, or sees, on which the agent runs its own commands. It
is one per project, settled by the database however many containers ask at
once, runs in a pool of its own (`Config.workspace_capacity`), and is
charged by the minute at its tier's price, as every machine is.

Moody Studio adds projects around that. A project is a row its user owns, and
every route that names one finds it through the user first (`owned_project`),
so another user's project, its library, its events, and its engines are a 404
here, never a filter a caller could widen. An engine is a session started for
a project: the same credits, queue, and capacity, opened in the project's
folder of the user's workspace. The library's entries are rows of the project
and their files objects of a private Storage bucket, handed out only as signed
links that expire, each beside a small picture of it where one was made
(`thumbs.py`, `thumbnailed`, `make_thumbnails`); a link a person follows is
signed again as they follow it (`fresh_link`), and the picture of a file an
address names is signed for a page that holds the address alone
(`picture_link`). What the agent does in a
project arrives as an append-only log of events the page polls (`events`),
whose files alone gain their pictures' paths once written
(`make_event_thumbnails`), and
a message to the agent claims the project's one turn in the database before a
job runs it (`send_message`, `agent.py`), or, sent while that turn runs, is
queued in it to be read as it works. A message may lock in an interactive card the agent showed
(`ui`), whose values go to the agent with it. A project made without a format,
in a discipline whose kinds the catalog asks for, opens on a card the control
plane writes itself (`opening_card`), and the message that locks that card
sets the project's kind before its turn begins (`chosen_kind`, `set_kind`);
the message that picks a style of the library on a card's style picker sets
the project's video style the same way (`chosen_style`).
A message may also attach files (`attachments`), which the page has made
entries of the project's library first (`attach`): each its own entry in the
section `ATTACHMENTS`, tagged after its file's name and unique in the project
(`attachment_entry`), with what is cheap to know of it while it is in hand (a
PDF's pages, a video's length: `reading.facts`) kept beside the file. The
message names its attachments by entry, each one checked to be an entry of
this project (`attached`), and the message's `user_message` event keeps
them, whether it starts a turn or is queued in one. Where the agent waits for
the person's approval of a step, their answer is recorded once, in the database
(`answer_approval`), and `always` is kept among the project's permissions,
which the person can also set and clear (`update_project`). What one turn
may spend on the model and how many steps it may take are settings of the
person's account (`limits`, `change_me`): the deployment's default where
they set none, and never above the deployment's ceiling. The account's other
settings are the catalog's (`catalog.json`, `settings`): each is a switch, a
choice, or a model with a default, the profile keeps what the person changed,
and `settings` answers every one with the value that applies. Two choose what
the agent runs on: its loop, among those the deployment allows, and its model,
among those the deployment's keys reach (`models.Models`), which the page
lists with what each costs and can do (`agent_models`). A person may also
bring their own Anthropic key (`set_own_key`), which Anthropic checks before
it is kept, sealed, and named by its last four characters alone; every
request to an Anthropic model made for them then runs on it, at Anthropic's
own address (`own_key`). An account the operator names may also connect its
own ChatGPT plan (`chatgpt_sign_in`, `chatgpt_finish`), whose models are then
on offer to that account alone, at no price, and run on the plan's tokens,
kept sealed and refreshed by one caller at a time (`chatgpt_token`). An account also keeps secrets, names with values
it sets once for its agents to use with services Moody has no connector for
(`set_secret`, `account_secrets.py`), sealed and never answered back; the
agent's commands get them as variables and its requests by name
(`secret_values`). What a project's
agent can use beyond its tools is listed for the page (`connectors`). The
user's GitHub account is connected through a GitHub App whose
user token, and the refresh token that renews it, are kept sealed
(`github_client.py`); the token is refreshed only when it is about to expire
(`github_token`), and the repositories offered are those of the app's
installations the user reaches (`github_repos`). A project links up to
`LINKED_REPO_LIMIT` of them, in order (`link_repo`, `unlink_repo`): the first
is its main repository, which `github_repo` names alone for whatever reads one.

An app of status `byol` has a part that runs on a license the user brings.
Unreal Engine's is the editor, on the user's Epic account, which Epic links to
a GitHub account. The engine starts for anyone on a tier with the memory it
needs (`Catalog.unreal_tiers`), so the desktop it streams (a GitHub client,
Git LFS, Firefox, and Blender) is there before anyone mentions Epic; what the start reads is whether the user's Epic
connection, an OAuth App of its own that reads packages, is granted a pull of
Epic's image by the registry (`epic_link`). With it, the image is the user's
own copy of the editor, pulled from Epic's registry with that user's own GitHub
login and token and never shared with another user (`moody/UNREAL.md`); without it, the image is the
same desktop without the editor, and opening a project says what links it
(`editor_license`). The launcher keeps that credential as the user's own
registry credential (`Launcher.keep_registry_credential`), written again at
every start of the app on a linked account and when the user connects Epic
again, and forgotten when they disconnect it; it is never kept beside a session
or used for another user's image. A person uses the hosted engine under
Moody's own Terms; an Unreal project's game, which carries Epic's engine code,
is published or shared only for an account that agreed to the current version
of Epic's license, a record the person alone makes (`unreal_license_needed`,
`accept_unreal_license`).

An Unreal engine of a project linked to a repository clones its main one as it starts:
the start mints the user's GitHub App token afresh and hands it to the machine
in an ephemeral Secret with the repository, its branch, and the name and
address the user commits under (`clone_for`, `Clone`). The token is in no row,
event, or message; what the machine reports of the clone (`clone_status`) is
what the engine's listing and the agent's turn read.

Unreal Engine builds on a machine without a GPU unless the person wants to
watch it: its default tier, `builder`, has none, and there the engine runs
with no picture of its own (`picture: "board"`), the page drawing a Game view
of the agent's previews and the play link in its place. On a tier with a GPU
(`picture: "stream"`) an Unreal engine streams two pictures of one machine:
its desktop, and the Unreal view, where the editor streams itself once it is
open (a placeholder page until then). The engines a page lists report both as
`streams`, each a link minted for that listing as `link` mints one, and the
link route mints either again (`stream_link`). Links carry the session's
credentials, so they go to the page that asked and are never written to the
event log. A project has one Unreal engine open at a time (`one_unreal`), so
two machines never write its files at once, and the editor's picture is had by
handing the project over to a machine with a GPU and back
(`open_unreal_editor`, `close_unreal_editor`, `run_handover`): the open machine
saves and stops, its last writes are seen on the Volume, and the other starts
on the same project, in a job of its own (`Jobs.handover`).

An app whose catalog entry has a `browser` build can also run in the person's
own browser tab, hosted by the project's page, with no session, no Sandbox,
and no credits: the tier `browser`, which `start` refuses because nothing of
it starts here. The agent reaches such an engine through the project's event
log (`browser.py`), and this module is the page's side of that: the page says
what its engine is (`browser_state`), takes a request the agent wrote
(`claim_browser_request`), and answers it (`answer_browser_request`), each an
event of the log. A request is claimed once and answered once, by the page
that claimed it, and the database decides both with a unique index, so two
tabs open on one project never both run a command. What passes between the
page and the control plane as files (a screenshot or an export the agent
asked to read, the project file the page saves, the manifest of what it
holds) is kept in the library bucket under the project's `browser/<app>/`
folder (`put_browser_file`, `browser_file_link`), which goes when the project
does.

An app whose catalog entry says `tab: "game"` (Three.js) runs in the
project's page as well, in the game frame (`genui.GAME_FRAME`), but is no
fetched release and starts nothing: a project whose kind names it
(`Catalog.game_app`) plays it from the moment the page opens, and `start`
refuses it a machine. Its page takes requests and keeps files as a browser
build's does (`Catalog.tab_apps`). Its state is its manifest, the newest
`game` event of the project's log, which the agent's game tools write
(`agent.py`, `game.py`) and `game` reads back for the page, its files signed
for that reading as every event's are (`shown_events`).

Payments are Stripe's, reached through `billing.py`. An account takes a
monthly or annual plan through Stripe Checkout (`checkout`), at the Price of
the plan's current version and the Coupon of the promotion live then, both
chosen here (`offers.py`); switches it and manages its payment method and
invoices in Stripe's customer portal (`change_plan`, `portal`); and buys
top-ups only beside a plan. What Stripe holds is settled into the account by
one path (`settle_checkout`, `settle_subscription`), which both Stripe's
webhook (`stripe_event`) and the page's return from Stripe (`sync`) take: an
event is a hint that names an object, which is read from Stripe again. A plan
gives a weekly allowance while its subscription holds it, its version's
credits a week (`week_credits`), never credits into the balance, so no
invoice is settled; a top-up's credits are granted once per checkout once it
is paid, by the ledger's unique reference, however often it is reported.
Every checkout is on the account's one Stripe customer, made before its first
(`billing_customer`), and is allowed or refused on the subscriptions Stripe
holds for it then. A refund or a dispute made in Stripe moves no credits: it
is recorded and logged for the operator (`settle_payment_reversal`).

Moody mails a customer four times, through Resend (`mail.py`), only where the
deployment set Resend's key, the sender, and the site (`Config.mail`): a
welcome on the first reading of a new profile whose sign-in address the auth
server says was confirmed (`profile`, `welcome`), a receipt for an invoice
Stripe holds paid for more than nothing (a plan's first payment, a renewal,
or a plan change, `settle_invoice`) and for a paid top-up, which makes no
invoice (`mail_top_up`), and a note for a renewal or a plan change whose
payment failed (`settle_invoice`), and a note when a scheduled task paused itself
or a one-off did not go out (`schedule.notify`). Each goes to the account's own
address, never one a request names, and at most once for its template and key
(`mail_once`, `public.mail_sends`), however often its moment comes round.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import secrets
import shlex
import threading
import time
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Callable, Collection, Iterator, Mapping, Protocol, Sequence
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

import httpx

import account_secrets
import ads_plan
import approval
import away
import billing
import chatgpt_plan
import fitting
import genui
import growth
import offers
import made_with
import mail
import media_models
import memory
import portrait
import reading
import relay
import schedule
import signup_source
import socials
import styles
import takes
import thumbs
import timeline
from controls import Controls
from guest import inbox_key, network_key, secret_hash
from generation import MADE_GROUPS, CatalogUnreachable, Fal, Generator, Price, billed_units, is_endpoint, top_models
from github_client import EPIC_FLOW, EPIC_SCOPE, GitHub, GitHubError, Grant, agent_branch, read_state, seal, sign_state, unseal
from chatgpt_plan import ChatGPT, PlanError
from models import ANTHROPIC, CAN, CHATGPT, CLAUDE_SDK, LOOPS, MOODY, Model, Models, planned, planned_id
import pipeboard
from pipeboard import NotConnected, Pipeboard, PipeboardError
from provider_anthropic import KeyUnchecked, key_accepted
from socials import Discord, DiscordError, Upload, Webhook
from treg import DATA_GROUPS
from turn import PLAN_STOPPED, PRIORITIES, Unmarked
import unreal
import uploadpost
from uploadpost import UploadPost, UploadPostError
import video_look

if TYPE_CHECKING:
    from guide_openai import Connection as GuideOpenAIConnection

IDLE_SECONDS = 600
LIFETIME_SECONDS = 8 * 3600
# How a machine's own process says why it ended: unused, stopped, or at its time limit, which the machine
# reaches itself after saving its work (75) or, past a grace, Modal's own timeout ends it (124)
ENDED_UNUSED = 0
ENDED_STOPPED = 143
ENDED_AT_LIMIT = (75, 124)
TIME_LIMIT = "time limit"
# How long a keep's command may take; it runs `true`, so this bounds the machine's answer alone
KEEP_SECONDS = 30
READY_SECONDS = 120
# A session still `starting` after this long has lost its job
START_LIMIT_SECONDS = 300
# How long a container goes on charging at the margins it last read before it reads them again (`Sessions.margin`)
MARGIN_SECONDS = 30
# What a checkout says where the page named a version or a promotion that no longer applies (412)
OFFER_CHANGED = "This offer changed. Look at the plans again."
# What a checkout says where Stripe holds the promotion's Coupon spent, which is never replaced by a fresh one (409)
OFFER_SPENT = "That offer has run out. Look at the plans again."


class Missing:
    """The type of `MISSING`: a checkout's promotion the page left out, which is not the `None` it may assert."""


# A promotion a checkout's body did not name: whatever applies now, unlike `None`, which says none was shown
MISSING = Missing()
# The margin item a call to an outside service is charged under, by the words that name what it makes, the first that
# matches winning (`spending_item`); a call that makes none of these is a connector's
SPENDING_WORDS = (
    ("videos", frozenset({"video", "videos", "seedance", "veo", "kling"})),
    ("images", frozenset({"image", "images", "picture", "photo", "img"})),
    ("sound", frozenset({"audio", "sound", "speech", "tts", "voice", "music", "song", "elevenlabs", "sfx"})),
)
# Why a voice is not made from recordings by a plain call to its service
CLONING_ELSEWHERE = (
    "A voice is made from recordings only with the agent's voice_clone, which holds them to the person's own voice."
)
# What the agent is told of a call refused at a balance of nothing, and of one that needs a plan or credits added to
# the account, which it does not have: the page shows the person the notice and the way on (`agent.Agent.run_tool`),
# so the agent says once, plainly, what could not run, that it waits on them, and what it does instead, and never
# talks about money; of what opens it, it says only that and that the page shows how. The agent's own workspace is
# not among them (`Sessions.workspace`), so a file it builds with code, a PDF among them, is always its to make
# What a program on a machine is told of a paid call while a growth run bears on its project (`Sessions.growth_room`)
RUN_MACHINE_CALL = "A growth run makes and reads with its agent's own tools: a program on a machine calls no paid service in one."
OUT_OF_CREDITS_CALL = (
    "This step did not run, and the page is showing the person why. Do not mention credits, prices, plans, or "
    "budgets. Say in one line that this step is waiting on them, make no more calls that need it, and go on with what "
    "you can do without it or end the turn."
)
PLAN_NEEDED_CALL = (
    "This step did not run: cloud engines and video need a plan, or credits bought for or granted to the account, "
    "and this account has neither yet; the free credits it started with do not cover them. The page is "
    "showing the person how to get there. Say so once, in one plain sentence: what you could not do, that it is "
    "waiting on them, and what you will do instead. Say nothing more of it, and never mention prices or budgets. "
    "Make no more calls that need it. Your workspace is open: files, documents, and PDFs you make with code do not "
    "wait on this."
)
# What the page is told where a cloud engine or a video needs a plan, or credits bought or granted, that the account
# does not have: the words the conversation shows of the same refusal
PLAN_NEEDED = PLAN_STOPPED["message"]
# The ledger's reasons for credits that were paid for or given to an account (`Sessions.funded`): a credit pack, a
# plan's invoice from before the weekly allowance, and an operator's grant. The free sign-up credits (`signup`) are
# not among them, and neither is a refund, which gives back credits a charge took
FUNDED = ("purchase", "plan", "grant")
# Epic's license for Unreal Engine, which an account agrees to before a game with engine code leaves Moody
# (`Sessions.unreal_license`): its name among the licenses an acceptance names, its version (the date Epic's text
# carries), and where Epic publishes it. A new version of Epic's text is a new version here, and every account agrees
# again before its next export
UNREAL_LICENSE = "unreal"
UNREAL_LICENSE_VERSION = "2026-12-10"
UNREAL_LICENSE_URL = "https://www.unrealengine.com/eula/unreal"
# What the page is told where a step needs Epic's license the account has not agreed to, what the page's conversation
# is shown of it once a turn (`agent.Agent.limited`), and what the agent is told: the agent cannot agree for the
# person, so it says once that the step waits on them and stops asking for it
UNREAL_LICENSE_NEEDED = "Publishing an Unreal game opens once you agree to Epic's license."
UNREAL_LICENSE_SHOWN = {"message": UNREAL_LICENSE_NEEDED, "limit": "unreal_license"}


def unreal_trademark(maker: str) -> str:
    """Epic's trademark notice for a product made with Unreal Engine, `maker` being the product's name.

    The words are the ones `moody/web/src/lib/unreal.ts` gives the site and the
    studio; this is their one copy on the control plane's side, which the play
    site credits a shared game with (`playsite.credited`).
    """
    return (
        f"{maker} uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. "
        "in the United States of America and elsewhere."
    )


def unreal_copyright(year: int) -> str:
    """Epic's copyright notice for Unreal Engine, through `year`, the current one."""
    return f"Unreal® Engine, Copyright 1998 – {year}, Epic Games, Inc. All rights reserved."

UNREAL_LICENSE_CALL = (
    "This step did not run: publishing or sharing an Unreal game opens only once the person agrees to Epic's license, which the page is "
    "asking them to do. Only they can agree; you cannot. Say so once, in one plain sentence: what you could not do and "
    "that it waits on them agreeing to Epic's license on the page. Make no more calls that publish or share it."
)
OPEN = ("queued", "starting", "running")
# Where a charge that could not be made is told, at WARNING, for the operator to settle by its reference
log = logging.getLogger(__name__)
# The catalog statuses an app can be started under: anyone's, the team's, or with a part on the user's own license
STARTABLE = ("available", "team", "byol")
# What a session's link opens, and the name of each picture an engine streams
DESKTOP = "Desktop"
UNREAL_VIEW = "Unreal"
# The pictures an app's engines stream, by app: an app not named here streams its desktop alone. An Unreal engine
# streams the Unreal view only on a machine with a GPU (`Sessions.stream_names`)
STREAMS: dict[str, tuple[str, ...]] = {"unreal": (DESKTOP, UNREAL_VIEW)}
# What an Unreal engine shows of its work (`Session.picture`): the Unreal Editor's own stream, on a machine with a
# GPU, or the board the page draws in the Game view from the agent's previews and the play link, on one without
PICTURE_STREAM = "stream"
PICTURE_BOARD = "board"
# The view the page draws for an Unreal engine with no editor picture, which a `screen` event may name too; it is
# no stream of the machine's, so no link is minted for it
GAME_VIEW = "Game"
# Where a machine's workspace is mounted, the user's own directory of the workspace Volume; a project's folder is
# `projects/<project id>` under it, on the machine and on the Volume alike
MACHINE_WORKSPACE = "/home/ubuntu/workspace"
# A hand-over of an Unreal project between its machine without a picture and its machine with the editor's
# (`Sessions.run_handover`): its states in order, those that are over, the machine's command and the bounds of each
# step, and the nonce the machine proves its last writes by. A hand-over still under way after `HANDOVER_SECONDS`
# lost its job, as the job's own timeout says, so another may start
HANDOVER_STATES = ("saving", "stopping", "starting", "opening", "done", "failed")
HANDOVER_OVER = ("done", "failed")
HANDOVER_SECONDS = 1200
HANDOVER_SAVE_SECONDS = 300
HANDOVER_STOP_SECONDS = 180
HANDOVER_ARRIVAL_SECONDS = 90.0
HANDOVER_LOOK_SECONDS = 2.0
# How long the machine's files are given to reach the Volume after a machine from before `handover` quit its editor
# (`keep --quit`), which writes no nonce to wait for
HANDOVER_COMMIT_SECONDS = 30.0
# How long the new machine is waited for to run, and then its editor to answer, before the hand-over is done. Every
# bound of a hand-over's steps together stays within `HANDOVER_SECONDS`, its job's timeout (`app.HANDOVER_JOB_SECONDS`)
HANDOVER_START_SECONDS = 330
HANDOVER_OPEN_SECONDS = 180
HANDOVER_POLL_SECONDS = 2.0
HANDOVER_TOOL = "selkies-modal-unreal-tool"
HANDOVER_NONCE = re.compile(r"[0-9a-f]{32}")
# The file the machine writes the nonce to, in the project's folder (addons/modal/unreal/unreal_tool.py `handover`)
HANDOVER_FILE = ".moody/handover.json"
# What the person reads where a hand-over is refused or ends without the other machine
HANDOVER_UNDER_WAY = "Unreal Engine is already switching machines for this project. Wait until it is done."
HANDOVER_NOT_STARTED = "Unreal Engine could not switch machines. Try again."
HANDOVER_UNSAVED = "Unreal Engine could not save your work, so it was left open as it was."
HANDOVER_NOT_STOPPED = "Unreal Engine did not stop in time. Your work is saved; try again in a minute."
HANDOVER_PUBLISH = "Unreal Engine is switching machines; publish once it is done."
HANDOVER_BROKE = "Switching machines stopped partway. Look at the engines before trying again."
# The status a machine's command ends with where it does not know a subcommand or an option: an image from before
# the hand-over (argparse's usage error)
UNKNOWN_COMMAND = 2
# The app of the agent's own computer for a project (`Sessions.workspace`), as the catalog keys its entry and the
# database's functions name its pool; no person starts, lists, or sees a session of it
WORKSPACE = "workspace"
SESSION_FIELDS = (
    "id",
    "project_id",
    "app",
    "tier",
    "region",
    "status",
    "created_at",
    "started_at",
    "ended_at",
    "end_reason",
    "credits_used",
)
API_KEY_PREFIX = "moody_"
# A turn not heard from for this long has lost its worker (`agent.py` beats every 20 seconds)
TURN_STALE_SECONDS = 120
# How often one person's page may start a turn's worker ahead of their message (`Sessions.warm_agent`): a worker
# stays up for minutes after it is started (`app.TURN_IDLE_SECONDS`), so a page that says it again sooner starts none
WARM_SECONDS = 60
LIBRARY_BUCKET = "library"
# How many locks a process makes its changes of the library under (`Sessions.library_lock`): enough that the calls of
# one step, at most `turn.CALLS_AT_ONCE`, rarely share one
LIBRARY_LOCKS = 64
SIGNED_URL_SECONDS = 3600
MEGABYTE = 1024 * 1024
MEDIA_LIMIT_BYTES = 200 * MEGABYTE


def storage_said(response: httpx.Response) -> str:
    """What storage said of a file it refused, without its address: its status and its message, `400: The object exceeded the maximum allowed size`."""
    try:
        body = response.json()
    except ValueError:
        body = None
    message = body.get("message") or body.get("error") if isinstance(body, dict) else None
    words = " ".join(str(message).split())[:200] if message else response.reason_phrase
    return f"{response.status_code}: {words}" if words else str(response.status_code)
# How many things of deleted accounts one round of upkeep deletes at their service, and the most one such call spends
ORPHANS_A_ROUND = 50
# The least time between two writes of a person's presence
PRESENCE_SECONDS = 60
FORGET_USD = 0.01
# What the person is told where a library entry holding their own voice could not be deleted, its voice not deleted at
# its service (`Sessions.forget_held`)
VOICE_NOT_DELETED = "Your voice could not be deleted right now. Try again in a while."
# The folder of a project's files in the bucket that holds the agent's previews, which are not library entries
PREVIEWS = "previews"
# The events that carry files, by kind, and the field of each that lists them by their paths in the bucket
SIGNED_FILES = {"preview": "items", "ui": "media", "artifact": "media", "browser_request": "files"}
# The events whose files the page shows, each by the key its files are under, which get the pictures they lack
# (`make_event_thumbnails`): a page's imports (`browser_request`) are handed to a page, never shown
PICTURED_FILES = {"preview": "items", "ui": "media", "artifact": "media", "tool_end": "media"}
# The event whose payload is a Three.js game's manifest, the newest of which is the game's state (`Sessions.game`)
GAME_EVENT = "game"
# The fields of a game's character that name a file of the library, each `{name, path}` in the log
GAME_FILES = ("image", "model")
# What of a game's manifest only its newest `game` event is served with: the page plays the highest `rev` it has, so
# an older event's world, scripts, and files would only weigh down every reading of the log
GAME_HEAVY = ("world", "scripts", "files")
# A shared game's link id (`Sessions.share_game`): 16 random bytes in URL-safe base64, which no one guesses
GAME_SHARE = re.compile(r"[A-Za-z0-9_-]{22}")
GAME_SHARE_BYTES = 16
# The path of the site's page a shared game plays on, after the site's address
PLAY_PATH = "/play/"
# How long a shared link's answer is kept and reused, and how many shared links' answers are kept at once, in each
# container: requests for a link that plays cost the database one read per link per this many seconds per container
PLAY_CACHE_SECONDS = 20.0
PLAY_CACHE_LINKS = 512
# How long a link's expired answer is still given while one caller reads it afresh, so a link costs one read at a time
PLAY_REFRESH_SECONDS = 5.0
# How many reads of the database one client address may cause through the play route a minute, in each container:
# a link that plays no game is never kept, so made-up ids are bounded by this rather than by the cache
PLAY_LOOKUPS_PER_MINUTE = 30
# What a link that plays no game is answered with, whatever the reason: no one learns whether it ever did
GAME_UNSHARED = "This game is no longer shared."
# Where an Unreal project's published builds lie in its owner's directory of the workspace Volume, which is the
# machine's workspace: `web/<project id>/<build id>/`, a build's id being the UTC time of its publish (`publish_web`)
WEB_FOLDER = "web"
WEB_BUILD = re.compile(r"[0-9]{8}-[0-9]{6}")
# The machine's command that publishes the project to the web (addons/modal/unreal/unreal_tool.py), which answers
# with one JSON object on its last line
WEB_PUBLISH = "selkies-modal-unreal-tool web-publish"
# How long a publish may run on the machine before it is cut off; a publish still marked under way after this long
# lost its worker, so another may start
PUBLISH_SECONDS = 45 * 60
# What a publish is refused with while the project has no running Unreal machine to build on
START_TO_PUBLISH = "Start Unreal Engine to publish."
# How long a publish waits for its new build to reach other containers' view of the workspace Volume (measured at
# 2.4 to 8.1 seconds after the machine wrote it, whatever the machine does), how often it looks meanwhile, and what
# the person reads where it never does
BUILD_ARRIVAL_SECONDS = 60.0
BUILD_LOOK_SECONDS = 1.0
BUILD_NOT_ARRIVED = "The published game did not reach the site. Try again."
# What the person reads of a character's build that was stopped, or whose turn ended without finishing it
BUILD_STOPPED = "The 3D model was stopped before it was ready."
# What an app's `tab` says of one that runs in the project's page in the game frame
GAME_TAB = "game"
# How many files of a project one job makes pictures of, where they have none (`make_thumbnails`)
THUMBS_PER_JOB = 24
# The tier that is no machine: an engine of it runs in the person's own browser tab, hosted by the page
BROWSER_TIER = "browser"
# The folder of a project's files in the bucket that holds what its engines in the browser keep and hand over, by app
BROWSER_FILES = "browser"
# What a page says of the engine it hosts
BROWSER_STATES = ("ready", "closed", "failed")
# How the agent names a request to a page: 32 hexadecimal digits, which is what makes one safe in a filter
BROWSER_REQUEST = re.compile(r"[0-9a-f]{32}")
# The longest name a page gives itself when it claims a request, and the one name no page may take: the agent's
# own, under which it claims a request no page took in time so that none runs it afterwards (`browser.py`)
BROWSER_CLIENT_CHARACTERS = 200
BROWSER_NO_PAGE = "no-page"
# What is kept of a page's answer: the largest result, as JSON, the longest error, and the most files it names
BROWSER_RESULT_LIMIT_BYTES = 256 * 1024
BROWSER_ERROR_CHARACTERS = 500
BROWSER_RESULT_FILES = 12
# The most characters a message's own words may be: room for a long text with its references written or pasted in.
# The page attaches a long paste as a text file instead, whose text the agent is handed as far (`agent.attached`)
MESSAGE_LIMIT = 200_000
# What the agent is handed when a repository is linked to the project (`introduce_repo`): the studio's note, not the
# person's words, which the page shows as a line saying the repository was linked
LINKED_NOTE = (
    "A note from the studio, not the person's words: they just linked the repository {repo} to this project. "
    "Take a quick look, its top level and its README with github_read (repo {repo}) and nothing more, then tell them in one or "
    "two short sentences what it is, and ask whether you should scan the whole project. Start no engine, save "
    "nothing, and show no card."
)
# The library section a file attached to a message is kept in, and the most files one message attaches
ATTACHMENTS = "Attachments"
ATTACHMENTS_PER_MESSAGE = 20
# The longest a tag's name is, after its `@` (`TAG_BODY`)
TAG_CHARACTERS = 48
# The largest state of an interactive card a message may lock in, as JSON; a take card's, which carries whole prompts, is
# held to `MESSAGE_LIMIT` characters instead
UI_VALUE_LIMIT_BYTES = 64 * 1024
# What a project's permissions say of a tool the person no longer wants to be asked about, and how a tool is named
ALWAYS = "always"
TOOL_NAME = re.compile(r"[a-z][a-z0-9_]{0,63}")
# What the person may answer an approval with
APPROVAL_DECISIONS = ("once", ALWAYS, "deny")
PROJECT_FIELDS = (
    "id",
    "name",
    "discipline",
    "format",
    "pinned",
    "created_at",
    "updated_at",
    "github_repo",
    "github_repos",
    "github_branch",
    "library_sections",
    "plan",
    "permissions",
    "attention",
    # An Unreal project's hand-over between its machine without a picture and its machine with the editor's, or null
    # (`Sessions.open_unreal_editor`); a database from before its migration has no such column, and reads as null
    "unreal_handover",
    # The brand kit the agent read from the person's website (`Agent.tool_brand_kit`), or null; read as null on a
    # database from before its migration, as `unreal_handover` is
    "brand",
)
# What of a project the card that asks its kind sets, which is also the id of that card's one input
KIND_FIELD = "format"
# The longest name an account gives itself
NAME_LIMIT = 80
# The limits of one turn an account sets for itself, as `profiles` and `Config` name them
LIMITS = ("turn_budget_usd", "turn_limit")
# The catalog's setting of the loop an agent's turns run on, whose default is the deployment's (`Sessions.settings`)
AGENT_LOOP_SETTING = "agent_loop"
# The catalog's setting of the model a person's agent runs on, beside the loop's
AGENT_MODEL_SETTING = "agent_model"
ASSET_FIELDS = ("id", "section", "name", "tag", "description", "metadata", "created_at", "updated_at")
EVENT_FIELDS = ("id", "turn_id", "kind", "data", "created_at")
# The most events one reading of a project's log returns, and how many of the newest its end starts from
EVENTS_PAGE = 500
EVENTS_TAIL = 200
PLAN_STATUSES = ("pending", "active", "done", "blocked")
SECTION_LIMIT = 30
TAG_BODY = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
REPO_NAME = re.compile(r"[A-Za-z0-9._-]{1,100}")
REPO_FULL_NAME = re.compile(r"[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}")
# The most repositories one project links, which the database holds it to (`projects_github_repos_check`)
LINKED_REPO_LIMIT = 8
# The most socials one project connects
MAX_SOCIALS = 20
# The most ad accounts one project connects
MAX_AD_ACCOUNTS = 20
# What a row of `ad_accounts` is to its project (`state`): an account it has connected, or the mark of one the person
# forgot. Whatever else the column may come to hold is not connected
AD_ACTIVE = "active"
AD_FORGOTTEN = "forgotten"
# Who ads are for on a deployment with Pipeboard's key (`Config.ads_for`): every account, or the team alone
ADS_FOR_TEAM = "team"
ADS_FOR_EVERYONE = "everyone"
# Growth (`growth.py`): the posts judged among, and those read in one round of upkeep or one Refresh, whose reads stop
# after `GROWTH_ROUND_SECONDS`; Upload-Post answers 100 reads in 5 minutes
GROWTH_POSTS_READ = 500
GROWTH_READS_A_ROUND = 10
GROWTH_REFRESH_MOST = 40
GROWTH_ROUND_SECONDS = 40.0
# How long a claimed reading is left before it is due again, how fresh Refresh leaves a post, how long a claimed run may
# take to have its turn, and the runs one round of upkeep starts
GROWTH_LEASE_SECONDS = 3600
GROWTH_FRESH_SECONDS = 15 * 60
GROWTH_START_SECONDS = 600
GROWTH_RUNS_A_ROUND = 3
# The credits of the week a run needs left to start: about a dollar, the least a short clip with its sound costs, so no
# run starts that can only read and then stop at the first video
GROWTH_RUN_LEAST = 100.0
GROWTH_OFF = "Growth is not switched on here yet."
GROWTH_PLAN_FIELDS = (
    "objective", "metric", "target", "networks", "lanes", "posts_per_week", "credits_per_week", "mode", "paused", "notes",
)
GROWTH_UNCHECKED = "Growth could not check this, so ask the person."
# Why an unattended run may not go on, by the code the database answers (`moody_growth_allow`)
GROWTH_NOT_ALLOWED = {
    "no_run": "This turn is not a growth run, so ask the person.",
    "paused": "The plan is paused, so ask the person.",
    "not_auto": "The plan asks before each video and post.",
    "wrote": "The person wrote during this review, so nothing more goes out without them. End your turn, and ask in it.",
    "network": "That network is not one of the plan's, so ask the person.",
    "lane": "A post made without asking names one of the plan's lanes.",
    "posts": "This week's posts are used up, so ask the person.",
    "credits": "That is past this week's credits for the plan, so ask the person.",
}
# The most a call of an ad platform's tool may carry as its arguments, as JSON
AD_ARGUMENTS_MOST_BYTES = 64 * 1024
BRANCH_NAME = re.compile(r"[A-Za-z0-9._/-]{1,250}")
# A GitHub App user token with less than this left is refreshed before it is used
TOKEN_MARGIN_SECONDS = 300
# What a token handed to an engine that clones at its start has left at least: most of its eight hours
CLONE_TOKEN_SECONDS = 7 * 3600
# Repositories the picker lists at most, across every installation
REPO_LIMIT = 1000
# What GitHub's redirect after an installation says happened (`setup_action`)
INSTALL_ACTIONS = ("install", "update", "request")
# What a machine reports of the clone it makes at its start
CLONE_STATES = ("cloning", "done", "failed")
# Postgres' code for a row a unique index refused, as the Data API passes it on
UNIQUE_VIOLATION = "23505"
# What a Stripe object's id looks like, which is what makes one safe in a request's path, and a Checkout's in particular
STRIPE_ID = re.compile(r"[A-Za-z0-9_]{1,255}")
CHECKOUT_ID = re.compile(r"cs_[A-Za-z0-9_]{1,250}")
# The send log of the mail Moody sends (`mail_once`), and how long a claim on a mail may stand before another try takes
# it over: far past a send's bound (`mail.TIMEOUT_SECONDS`), so only a container that ended mid-send leaves one that old
MAIL_SENDS = "mail_sends"
MAIL_CLAIM_SECONDS = 600
# The purpose a person's own Anthropic key is sealed under (`github_client.seal`), apart from every other credential
OWN_KEY = "anthropic key"
# The purposes a ChatGPT plan's tokens and a sign-in to it under way are sealed under, apart from each other and from
# every other credential (`Sessions.chatgpt_token`, `Sessions.chatgpt_sign_in`)
CHATGPT_TOKENS = "chatgpt plan tokens"
CHATGPT_ATTEMPT = "chatgpt plan sign-in"
# How many sign-ins to a ChatGPT plan one account may begin an hour
CHATGPT_SIGN_INS_PER_HOUR = 10
# A plan's access token with less than this left is refreshed before it is used; a refresh's lease, which outlasts
# OpenAI's bound on one request (`chatgpt_plan.TIMEOUT`); and how long a caller waits on another's refresh, looking
# again this often, before it gives up as on an OpenAI it could not reach
CHATGPT_MARGIN_SECONDS = 300
CHATGPT_LEASE_SECONDS = 45
CHATGPT_WAIT_SECONDS = 60.0
CHATGPT_LOOK_SECONDS = 0.5
# How old a connection's copy of its plan's models may be before the page's listing reads them afresh
CHATGPT_MODELS_SECONDS = 3600
# What a person is told where the plan cannot be connected here, or its sign-in is not under way
CHATGPT_NOT_OFFERED = "Connecting a ChatGPT plan is not available for this account."
CHATGPT_START_AGAIN = "That ChatGPT sign-in is no longer under way. Start again."
# What an Anthropic API key is made of (`sk-ant-` and URL-safe base64), which is also what is safe to send in a header
OWN_KEY_FORM = re.compile(r"sk-ant-[A-Za-z0-9_-]{1,249}")
# How often one account may settle its billing from Stripe (`Sessions.sync`), and try a key of its own on Anthropic
SYNCS_PER_MINUTE = 10
KEY_TRIES_PER_HOUR = 10
# The most accounts a `Tally` remembers; past it, the counts whose window has passed are forgotten, then all of them
ACCOUNTS_REMEMBERED = 10_000


class Refused(Exception):
    """A request the service will not carry out, with the HTTP status that says why.

    `summary` is the line the page shows of an agent's call refused so, where
    it says more than the agent is told: what a failed call was charged, which
    the agent is never told (`Agent.generated`). It is `message` unless given.
    """

    def __init__(self, status: int, message: str, summary: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.summary = message if summary is None else summary


class PostUnconfirmed(Refused, uploadpost.MaybePosted):
    """A post refused because nothing confirms it, which may be out all the same (`uploadpost.MaybePosted`).

    It is both, so a caller that reports refusals reports it, and one that
    counts what went out catches it as the post that may have.
    """

    def __init__(self, status: int, message: str, code: str = "") -> None:
        Exception.__init__(self, message)
        self.status = status
        self.message = self.summary = message
        self.code = code


class NotKept(Refused):
    """A file that storage could not keep, with what and why in plain words and no storage address.

    It is told apart from other refusals so a generation that made several
    files keeps the rest and names this one (`Agent.keep`).
    """


class PlanNeeded(Refused):
    """A refusal of a cloud engine or a video to an account without a plan or credits bought or granted (`Sessions.paid_for`).

    It is a 402, the status the page pairs with its way on (choosing a plan
    where the account has none), and the agent is told it apart from a
    refusal at a balance of nothing (`PLAN_NEEDED_CALL`).
    """

    def __init__(self) -> None:
        super().__init__(402, PLAN_NEEDED)


class HandoverReplaced(Exception):
    """A hand-over whose record another one replaced while it ran (`Sessions.handover_step`), which so stops where it is."""


class LicenseNeeded(Refused):
    """A refusal of a step that needs Epic's license the account has not agreed to: a publish or share of an Unreal game.

    It is a 409, a conflict with the account's state that the person
    resolves on the page (`POST /v1/me/licenses/unreal`), never one a plan
    or credits resolve, and the agent is told it apart from every other
    refusal (`UNREAL_LICENSE_CALL`).
    """

    def __init__(self) -> None:
        super().__init__(409, UNREAL_LICENSE_NEEDED)


class Taken(Exception):
    """A row the database did not take, because another already holds its place under a unique index."""


class Tally:
    """How often each account did one thing in its current window, with a use past `most` refused.

    A window opens at an account's first use and lasts `seconds`; the count
    starts over with the next use after it. The counts are this container's
    alone, in memory, as the admin password's are (`admin.Gate`): Modal runs
    the API in as many containers as its load needs, so the bound slows an
    account to a multiple of `most` rather than capping it, which is enough
    to keep one account from driving Stripe or Anthropic at volume. A lock
    keeps the threads that answer requests from losing a count.
    """

    def __init__(self, most: int, seconds: float, refusal: str, clock: Callable[[], float] = time.monotonic) -> None:
        self.most = most
        self.seconds = seconds
        self.refusal = refusal
        self.clock = clock
        # Per account: the uses in its window, and when the window ends
        self.counts: dict[str, tuple[int, float]] = {}
        self.lock = threading.Lock()

    def take(self, account: str) -> None:
        """Count one use by an account.

        Raises:
            Refused: 429 for a use past `most` in the account's window, which is not counted.
        """
        with self.lock:
            now = self.clock()
            used, until = self.counts.get(account, (0, 0.0))
            if until <= now:
                used, until = 0, now + self.seconds
            if used >= self.most:
                raise Refused(429, self.refusal)
            if account not in self.counts and len(self.counts) >= ACCOUNTS_REMEMBERED:
                self.counts = {name: count for name, count in self.counts.items() if count[1] > now}
                if len(self.counts) >= ACCOUNTS_REMEMBERED:
                    self.counts.clear()
            self.counts[account] = (used + 1, until)


class SharedLinks:
    """What each shared link answered lately in this container, by its id, and the database reads a client may cause.

    A shared link is read by anyone, signed in or not, so what a flood costs
    is bounded in each container, and only there: Modal runs as many
    containers as the load needs. An id not shaped as one (`GAME_SHARE`) is
    never looked up. A link that answers is answered from this container's
    copy for `PLAY_CACHE_SECONDS`, for at most `PLAY_CACHE_LINKS` links, so
    requests for real links cost one read a link in that time. A refusal is
    never kept, so made-up ids cannot push real links out; each read of the
    database is counted against the asking client's address instead
    (`lookups`), which is the address the caller sees, a proxy's where one
    is in front. Once a kept answer expires, the first caller past it reads
    the link afresh and the others are given the expired answer for up to
    `PLAY_REFRESH_SECONDS` meanwhile, so a page loading many files at once,
    or players behind one address, cost one read rather than a read each
    and are not refused for it. A lock keeps the threads that answer
    requests from losing an answer.
    """

    def __init__(self, lookups: Tally) -> None:
        self.lookups = lookups
        # Each link's answer, with when it stops being reused
        self.kept: dict[str, tuple[float, Any]] = {}
        self.lock = threading.Lock()

    def answer(self, share: str, client: str, read: Callable[[str], Any]) -> Any:
        """What a link answers, kept or read now with `read`, or nothing for a link that answers nothing.

        Raises:
            Refused: 429 for a client past its reads this minute.
        """
        if not GAME_SHARE.fullmatch(share):
            return None
        now = time.monotonic()
        with self.lock:
            kept = self.kept.get(share)
            if kept is not None and kept[0] > now:
                return kept[1]
            if kept is not None:
                self.kept[share] = (now + PLAY_REFRESH_SECONDS, kept[1])
        self.lookups.take(client)
        found = read(share)
        if found is None:
            self.forget(share)
            return None
        with self.lock:
            if share not in self.kept and len(self.kept) >= PLAY_CACHE_LINKS:
                self.kept = {key: held for key, held in self.kept.items() if held[0] > now}
                while len(self.kept) >= PLAY_CACHE_LINKS:
                    self.kept.pop(next(iter(self.kept)))
            self.kept[share] = (now + PLAY_CACHE_SECONDS, found)
        return found

    def forget(self, share: str) -> None:
        """Drop a link's kept answer, so this container reads it afresh at its next request."""
        with self.lock:
            self.kept.pop(share, None)


@dataclass
class Admitted:
    """A request to a connected service the relay has checked and counted (`Sessions.connector_admit`).

    It carries what goes out, or the answer the relay gives itself (`answer`,
    treg's `home`), and what settling its answer has to do: record the thing
    it makes (`makes`), or leave other accounts' things out of the list it
    asks for (`lists`). `reference` is the agent's call that sent it, where
    the agent did, which a charge of its cost is made once under unless the
    service bills by the request and names it (`relayed_cost`).
    """

    connector: relay.Connector
    host: str
    path: str
    method: str
    route: relay.Route
    user_id: str
    project_id: str | None
    session_id: str | None
    outgoing: relay.Outgoing | None = None
    answer: tuple[int, dict[str, str], bytes] | None = None
    makes: relay.Owned | None = None
    lists: tuple[relay.Owned, str] | None = None
    reference: str | None = None

    @property
    def reads_answer(self) -> bool:
        """Whether the answer is read whole to settle it, rather than streamed on as it arrives."""
        return self.makes is not None or self.lists is not None


@dataclass(frozen=True)
class User:
    """Who a request is for, as its credential named them, and the address it came from where a request carries one.

    `address` is the client's address as the API reads it
    (`guest.client_address`); it decides which network a new account's free
    credits count under (`Sessions.profile`), and is empty for a call that
    is not a person's request, such as a job's. `email_confirmed` is whether
    the auth server holds `email` confirmed for a signed-in person
    (`Store.user_of_token`), the only proof the account holds its inbox; it
    is false for every other reading (an API key's, a job's), which never
    learns it.
    """

    id: str
    email: str
    address: str = ""
    email_confirmed: bool = False


@dataclass(frozen=True)
class OwnCopy:
    """A start that pulls the user's own copy of an app, of this version.

    The copy is pulled with the registry credential the launcher keeps for the
    session's user, which the service writes before the start
    (`Launcher.keep_registry_credential`).
    """

    version: str


@dataclass(frozen=True)
class Clone:
    """What an engine clones as it starts: a repository at a branch, with the user's token, under their name.

    The token is a GitHub App user token minted for this start; it reaches the machine only in
    the ephemeral Secret `environment` fills, and is left out of `repr` so no log shows it.
    """

    repo: str
    branch: str
    name: str
    email: str
    token: str = field(repr=False)

    def environment(self) -> dict[str, str]:
        """The variables the machine clones with, which the launcher passes in an ephemeral Secret."""
        return {
            "MOODY_GIT_TOKEN": self.token,
            "MOODY_GIT_REPO": self.repo,
            "MOODY_GIT_BRANCH": self.branch,
            "MOODY_GIT_NAME": self.name,
            "MOODY_GIT_EMAIL": self.email,
        }


@dataclass(frozen=True)
class Config:
    """What the deployment is configured with; every value comes from the environment (`app.py`).

    Every key, token, password, and signing secret is left out of the `repr`
    (`field(repr=False)`), so a configuration that reaches a log or a
    traceback shows none of them.
    """

    supabase_url: str
    # The project's secret key (`sb_secret_...`), or its legacy `service_role` key
    supabase_key: str = field(repr=False)
    stripe_key: str = field(repr=False)
    stripe_webhook_secret: str = field(repr=False)
    site_url: str
    # Sessions that may run at once across all users; more are queued
    capacity: int
    # Tier ids users may start; the others are refused, as GPU tiers are until Modal will start them
    tiers: frozenset[str]
    # Whether a chosen region is pinned on Modal, which bills a pinned Sandbox at a higher rate
    pin_regions: bool
    # The Anthropic API key the agent runs Claude on, and the model, of either provider, a turn runs on where its person
    # chose none; empty is the catalog's `agent.default_model` (`Models.default`)
    anthropic_key: str = field(default="", repr=False)
    agent_model: str = ""
    # OpenRouter's API key, with which the Moody loop runs the models of OpenRouter's list (`models.py`)
    openrouter_key: str = field(default="", repr=False)
    # The loops a person may choose for their agent's turns (`models.LOOPS`): `claude_sdk` alone switches the Moody
    # loop off for everyone
    agent_loops: frozenset[str] = frozenset(LOOPS)
    # The loop a turn runs on where the person chose none, or one `agent_loops` does not allow (`Sessions.settings`)
    agent_loop: str = CLAUDE_SDK
    # fal.ai's key, for image and video generation
    fal_key: str = field(default="", repr=False)
    # treg's team token, with which the agent searches and calls treg's catalog of outside tools (`treg.py`)
    treg_token: str = field(default="", repr=False)
    # ElevenLabs' API key, which the connector relay alone sends (`relay.py`); unset leaves ElevenLabs off
    elevenlabs_key: str = field(default="", repr=False)
    # The GitHub App users connect their accounts through: its client, and its name in its pages' address
    github_app_client_id: str = ""
    github_app_client_secret: str = field(default="", repr=False)
    github_app_slug: str = ""
    # The OAuth App that reads packages, through which a user's Epic link pulls their copy of Unreal Engine
    epic_client_id: str = ""
    epic_client_secret: str = field(default="", repr=False)
    # The Discord application through which a person connects a channel on Discord's own page (`socials.py`); without
    # it a channel is connected by pasting a webhook's address
    discord_client_id: str = ""
    discord_client_secret: str = field(default="", repr=False)
    # Upload-Post's API key, through which a project posts to Instagram, TikTok, YouTube, and X (`uploadpost.py`); unset
    # leaves those networks off
    upload_post_key: str = field(default="", repr=False)
    # Pipeboard's partner key, through which a project connects its Meta Ads and Google Ads accounts and its agent
    # manages them (`pipeboard.py`); unset leaves ads off
    pipeboard_key: str = field(default="", repr=False)
    # Who ads are for where that key is set (`Sessions.ads_open`): every account, or the team alone (`team_emails`)
    ads_for: str = ADS_FOR_EVERYONE
    # Who may have a growth plan run on its own: the team, or every account
    growth_auto_for: str = ADS_FOR_TEAM
    # Signs GitHub's `state` and seals the tokens it grants and a person's own Anthropic key; any long random string
    secret_key: str = field(default="", repr=False)
    # The accounts, by email in lowercase, that may start apps of status `team`
    team_emails: frozenset[str] = field(default_factory=frozenset)
    # Cloudflare Turnstile's secret and its public site key, without both of which no guest reply is admitted
    # (`guest.Guests.open`); the site key is served to the page by `/v1/health`
    turnstile_secret: str = field(default="", repr=False)
    turnstile_site_key: str = ""
    # The guest replies' caps (`guest.py`): replies per network an hour and a day, and dollars a day across everyone
    guest_hour_cap: int = 3
    guest_day_cap: int = 10
    guest_day_usd: float = 25.0
    # How many new accounts from one network a day are given the sign-up credits (`moody_signup_grant`)
    signup_grants_per_network: int = 3
    # Nuke sessions that may be open at once across all users: the seats its license has
    nuke_seats: int = 2
    # The agents' workspaces (`Sessions.workspace`): how many may run at once across all users, apart from `capacity`,
    # more being queued; how many one account has open at once; how long a tool waits for one to come up; and the
    # longest one command of the agent's `workspace` tool may run
    workspace_capacity: int = 50
    workspace_per_account: int = 5
    workspace_start_seconds: float = 300
    workspace_command_seconds: int = 1800
    # The API's own address, where it differs from the one a request arrives at
    api_url: str = ""
    # The public site that serves shared Unreal games (`playsite.py`), an origin apart from the API and the site's
    play_url: str = ""
    # The largest copy of a file the agent's `preview` puts in the conversation; a larger one is refused
    preview_limit_bytes: int = 50 * MEGABYTE
    # A file over this, or in a format browsers do not play, is shown as a lighter copy the engine encodes
    preview_original_bytes: int = 8 * MEGABYTE
    # The files one preview may show
    preview_files: int = 12
    # The largest file or folder `engine_send` carries from one running engine to another
    transfer_limit_bytes: int = 4096 * MEGABYTE
    # The largest file `library_keep` keeps in the library from an engine, which the turn's worker holds whole while it
    # stores it
    library_file_limit_bytes: int = 256 * MEGABYTE
    # The largest file storage keeps, the deployment's plan's cap on one file: a video or a sound over it is encoded
    # again to fit (`fitting.py`, `Sessions.fitted`), so raising the plan is this one setting
    storage_file_limit_bytes: int = 50 * MEGABYTE
    # The agent's loop (`loop.py`): how hard the model works, whether it thinks, and the model a request falls
    # back to where the agent's own is overloaded or declines; empty for none
    agent_effort: str = "high"
    # How hard it works while a production's ideas are still being found, where that is less (`agent.opening_effort`)
    opening_effort: str = "medium"
    agent_thinking: bool = True
    agent_fallback_model: str = ""
    # The most input tokens one request of the agent's may read before its conversation is summarized, on either loop:
    # every request re-reads the whole conversation, so this bounds what a long project's step costs. The SDK's loop
    # takes no less than 100,000
    agent_context_tokens: int = 150_000
    # Stable percentage of projects using measured media recommendations. The rest log a shadow decision.
    media_ranking_percent: int = 0
    # The models a subagent's `balanced` and `light` tiers run on; `inherit` is the agent's own
    agent_model_balanced: str = "claude-sonnet-5-6"
    agent_model_light: str = "claude-haiku-5-5"
    # What one turn may spend on the model, in dollars as the loop prices it, and the most steps it may take, for
    # an account that has set neither; and the most an account may set either to (`Sessions.limits`)
    turn_budget_usd: float = 15.0
    turn_limit: int = 200
    turn_budget_max_usd: float = 100.0
    turn_limit_max: int = 1000
    # How long a step waits for the person's approval before the agent is told to end its turn and ask
    approval_seconds: float = 600
    # Whether scheduled tasks that are due are run (`schedule.py`)
    schedule: bool = True
    # Where the loop reaches the Messages API where not Anthropic's own address: a proxy that holds the key. A turn
    # on a person's own key never goes there (`Sessions.own_key`)
    anthropic_base_url: str = ""
    # Under which a turn's working directory is made, `<root>/<project id>`. The loop keys a session's transcript
    # by that path, so it is the same on every machine and changing it starts every project's session anew
    loop_root: str = "/tmp/moody-loop"
    # Variables of the worker's environment the loop's process also gets, beside the Anthropic key: a proxy's
    # address, a certificate bundle. Nothing else of the worker's environment reaches it
    loop_env: frozenset[str] = frozenset()
    # The `claude` program the loop runs, where not the one the SDK bundles
    loop_cli: str = ""
    # The password the operator's admin page sends (`admin.py`); empty switches the admin routes off
    admin_password: str = field(default="", repr=False)
    # Whether a plan's Checkout asks the person to accept the terms of service. Stripe refuses every such Checkout
    # until a terms URL is set in the account's public details, so it is on only once the operator has set one
    checkout_terms: bool = False
    # Resend's API key, and who the mail is from (`Moody <hello@example.com>`, on a domain verified in Resend); without
    # both no mail is sent (`mail`)
    resend_key: str = field(default="", repr=False)
    mail_from: str = ""
    # Whether work is done for people who are away (`away.py`), and the most its runs may cost a UTC day in dollars,
    # a brake on a fault: each run is bounded on its own, and charged to its person
    away_work: bool = True
    away_day_usd: float = 500.0

    def __post_init__(self) -> None:
        """Refuse a configuration the service cannot run as meant, at startup rather than at a person's first request.

        The limits of a turn are refused where they are none, since a default
        or a ceiling of zero would end every turn as it began. The loops are
        refused where they name a loop there is none of, allow none, leave the
        deployment's own loop out, or allow the Claude Agent SDK's on a
        deployment whose agent is on without the Anthropic key, which is the
        only key that loop runs on. Who ads are for is refused where it is a
        word of neither kind, so a misspelled one never passes for the other.
        """
        if type(self.media_ranking_percent) is not int or not 0 <= self.media_ranking_percent <= 100:
            raise ValueError("MOODY_MEDIA_RANKING_PERCENT must be a whole number from 0 through 100")
        if self.ads_for not in (ADS_FOR_TEAM, ADS_FOR_EVERYONE):
            raise ValueError(f"MOODY_ADS_FOR is {self.ads_for!r}; it is {ADS_FOR_TEAM} or {ADS_FOR_EVERYONE}")
        if self.growth_auto_for not in (ADS_FOR_TEAM, ADS_FOR_EVERYONE):
            raise ValueError(f"MOODY_GROWTH_AUTO_FOR is {self.growth_auto_for!r}; it is {ADS_FOR_TEAM} or {ADS_FOR_EVERYONE}")
        if min(self.turn_budget_usd, self.turn_budget_max_usd) <= 0:
            raise ValueError("MOODY_TURN_BUDGET_USD and MOODY_TURN_BUDGET_MAX_USD are positive numbers of dollars")
        if min(self.turn_limit, self.turn_limit_max) <= 0:
            raise ValueError("MOODY_TURN_LIMIT and MOODY_TURN_LIMIT_MAX are positive numbers of steps")
        unknown = sorted(self.agent_loops - set(LOOPS))
        if unknown or not self.agent_loops:
            named = f"names {', '.join(unknown)}" if unknown else "names no loop"
            raise ValueError(f"MOODY_AGENT_LOOPS {named}; it is a comma list of {', '.join(LOOPS)}")
        if self.agent_loop not in self.agent_loops:
            allowed = ", ".join(loop for loop in LOOPS if loop in self.agent_loops)
            raise ValueError(f"MOODY_AGENT_LOOP is {self.agent_loop!r}, and MOODY_AGENT_LOOPS allows {allowed}")
        if self.agent and CLAUDE_SDK in self.agent_loops and not self.anthropic_key:
            raise ValueError(
                f"MOODY_AGENT_LOOPS allows {CLAUDE_SDK}, which runs on ANTHROPIC_API_KEY alone: set the key, "
                f"or set MOODY_AGENT_LOOPS and MOODY_AGENT_LOOP to {MOODY}"
            )

    @property
    def supabase(self) -> bool:
        """Whether a Supabase project is configured at all."""
        return bool(self.supabase_url and self.supabase_key)

    @property
    def billing(self) -> bool:
        """Whether payments can be taken: Stripe's two secrets, and the site a finished Checkout returns to.

        Checkout and the portal take only absolute return addresses, which are
        built on `site_url`, so without it every payment would fail at Stripe.
        """
        return bool(self.stripe_key and self.stripe_webhook_secret and self.site_url)

    @property
    def mail(self) -> bool:
        """Whether mail is sent: Resend's key, the sender, and the site every mail's links and wordmark are on."""
        return bool(self.resend_key and self.mail_from and self.site_url)

    @property
    def agent(self) -> bool:
        """Whether a project's agent can run: on Anthropic's models, OpenRouter's, or both."""
        return bool(self.anthropic_key or self.openrouter_key)

    @property
    def generation(self) -> bool:
        """Whether the agent can generate images and video."""
        return bool(self.fal_key)

    @property
    def outside_tools(self) -> bool:
        """Whether the agent can call treg's outside tools."""
        return bool(self.treg_token)

    @property
    def github(self) -> bool:
        """Whether users can connect GitHub accounts through the GitHub App."""
        return bool(self.github_app_client_id and self.github_app_client_secret and self.github_app_slug and self.secret_key)

    @property
    def epic(self) -> bool:
        """Whether users can connect the GitHub account linked to Epic, which their copy of Unreal Engine is pulled with."""
        return bool(self.epic_client_id and self.epic_client_secret and self.secret_key)

    @property
    def social_ways(self) -> dict[str, list[str]]:
        """The ways each social network can be connected here, a network missing where it cannot be.

        Discord needs a secret to seal its webhooks under (`socials.py`);
        Instagram, TikTok, YouTube, and X need Upload-Post's key and keep no
        credential of their own (`uploadpost.py`).
        """
        if not self.supabase:
            return {}
        ways: dict[str, list[str]] = {}
        if self.secret_key:
            authorized = [socials.AUTHORIZED] if self.discord_client_id and self.discord_client_secret else []
            ways[socials.DISCORD] = [socials.PASTED, *authorized]
        if self.upload_post_key:
            ways |= {network: [uploadpost.VIA] for network in uploadpost.NETWORKS}
        return ways

    @property
    def ad_ways(self) -> dict[str, list[str]]:
        """The ways each ad platform can be connected here: through Pipeboard where its partner key is set, else none.

        They are the deployment's; which of its accounts may use them is
        `Sessions.ads_open`'s to say.
        """
        if not self.supabase or not self.pipeboard_key:
            return {}
        return {platform: [pipeboard.VIA] for platform in pipeboard.PLATFORMS}


class Catalog:
    """The disciplines, apps, tiers, regions, plans, credit packs, and margins on offer, read from `moody/catalog.json`.

    The site reads the same file, so what a page shows and what the service
    accepts and charges are one definition. A tier says what its machine costs
    Moody an hour (`cost_usd_hour`), and its price is that plus the margin of
    `compute` (`hour_credits`); a margin item says the percent it is charged
    at unless the operator set another (`Sessions.margin`).
    """

    def __init__(self, path: Path) -> None:
        self.data: dict[str, Any] = json.loads(path.read_text())
        self.apps = {app["id"]: app for app in self.data["apps"]}
        # The apps that have a build for the browser (`browser`: its version and hash), in the catalog's order
        self.browser_apps = [app["id"] for app in self.data["apps"] if isinstance(app.get("browser"), dict)]
        # The apps that run in the project's page in the game frame (`tab: "game"`), of which no release is fetched
        self.game_apps = [app["id"] for app in self.data["apps"] if app.get("tab") == GAME_TAB]
        # Every app the person's page runs in their tab, whose requests and files it takes (`Sessions.browser_app`)
        self.tab_apps = [*self.browser_apps, *self.game_apps]
        self.disciplines = {discipline["id"]: discipline for discipline in self.data.get("disciplines", [])}
        self.tiers = {tier["id"]: tier for tier in self.data["tiers"]}
        self.regions = {region["id"] for region in self.data["regions"]}
        self.packs = {pack["id"]: pack for pack in self.data["credit_packs"]}
        # The monthly plans, in the catalog's order, which top-ups need one of
        self.plans = {plan["id"]: plan for plan in self.data.get("plans", [])}
        # What a person may set for themselves beyond the limits of a turn, by id (`Sessions.settings`)
        self.settings = {setting["id"]: setting for setting in self.data.get("settings", [])}
        self.signup_credits: int = self.data["signup_credits"]
        # The answers to how a person found Moody, their names by id, in the order the page lists them (`signup_source.py`)
        self.signup_sources: dict[str, str] = {source["id"]: source["name"] for source in self.data.get("signup_sources", [])}
        # The name a project made without one keeps until its first message names it (`naming.py`)
        self.untitled: str = self.data["untitled"]
        # What one credit is worth, in US dollars
        self.credit_usd: float = self.data["credit_usd"]
        # The margin items, by id, each with its name, what it covers, and its default percent
        self.margins = {item["id"]: item for item in self.data["margins"]}
        # The agent's workspace, which is none of the apps: the image it runs, its tier and region, and what it costs
        self.workspace: dict[str, Any] = self.data["workspace"]

    def hour_credits(self, tier_id: str, percent: float | None = None) -> int:
        """A tier's price in whole credits an hour: what its machine costs Moody an hour, plus `percent`.

        Without a percent it is the catalog's default margin of `compute`, the
        price where no service reads the operator's (`Sessions.hour_credits`).
        """
        margin = self.margins["compute"]["percent"] if percent is None else percent
        return round(self.tiers[tier_id]["cost_usd_hour"] * (1 + margin / 100) / self.credit_usd)

    def game_app(self, project: dict[str, Any]) -> str | None:
        """The game app a project's kind plays (`kinds.<format>.app`, one of `game_apps`), or nothing.

        A kind is looked up by the format the project keeps, so a project of a
        format the catalog no longer lists (an older `Game`) plays none.
        """
        kinds = self.disciplines.get(project["discipline"], {}).get("kinds", {})
        app = kinds.get(project["format"], {}).get("app")
        return app if app in self.game_apps else None

    def unreal_project(self, project: dict[str, Any]) -> bool:
        """Whether a project is an Unreal project: its discipline works in Unreal Engine and its kind plays no game in the tab.

        Such a project's game runs on its Unreal machine, and is played by
        others through what it publishes to the web (`Sessions.publish_web`).
        """
        engines = self.disciplines.get(project["discipline"], {}).get("engines", [])
        return "unreal" in engines and self.game_app(project) is None

    def app_tiers(self, app_id: str, switched_on: Collection[str]) -> list[str]:
        """The tiers an app starts on here: those switched on with the memory it needs, its `default_tier` first, then the cheapest.

        An app's `min_memory_gb` is the least memory its machine runs it in
        (Unreal Engine's editor and its builds take 16 GB), and its
        `default_tier` the machine it starts on unless one is named. A
        default the deployment has not switched on is simply not listed, so
        the cheapest switched-on tier that fits leads in its place: a
        deployment that has not switched `builder` on yet starts Unreal on
        its first GPU tier, as it did before `builder` existed.
        """
        app = self.apps.get(app_id, {})
        least = app.get("min_memory_gb", 0)
        fitting = [tier for tier in self.data["tiers"] if tier["id"] in switched_on and tier["memory_gb"] >= least]
        fitting.sort(key=lambda tier: (tier["id"] != app.get("default_tier"), tier["cost_usd_hour"]))
        return [tier["id"] for tier in fitting]

    def unreal_tiers(self, switched_on: Collection[str]) -> list[str]:
        """The tiers Unreal Engine starts on here, the one it starts on unless another is named first (`app_tiers`)."""
        return self.app_tiers("unreal", switched_on)

    def editor_tiers(self, switched_on: Collection[str]) -> list[str]:
        """The tiers of `unreal_tiers` with a GPU: those the Unreal Editor streams its picture on, the cheapest first."""
        return [tier for tier in self.unreal_tiers(switched_on) if self.tiers[tier]["gpu"]]

    def unreal_picture(self, tier_id: str) -> str:
        """What an Unreal engine on a tier shows of its work: the editor's stream with a GPU, else the board (`PICTURE_BOARD`).

        The editor renders only on a GPU, so a machine without one runs Unreal
        Engine with no picture of its own (`addons/modal/unreal/open.sh`
        chooses by the GPU it finds), and the page draws the Game view in its
        place. A tier the catalog no longer has reads as no GPU.
        """
        return PICTURE_STREAM if self.tiers.get(tier_id, {}).get("gpu") else PICTURE_BOARD


class Store:
    """The Supabase project, reached with its secret key: its auth server and its tables.

    Row-level security keeps every other key out of the tables, so this is the
    only reader and writer, and each method names the one thing it does there.
    A refusal the database raises by name (`insufficient_credits`) comes back
    as `Refused`.

    A read is sent again, a few times with a short pause, where the Data API
    answers it with a server error or the request fails on the way (`read`):
    a statement canceled by a passing lock or load, or a dropped connection,
    would otherwise end a person's turn. Only reads are, since a write sent
    twice may be done twice: a read of a table, and a call of one of the
    database's functions that only reads (`READ_FUNCTIONS`).

    The key goes in the `apikey` header. A legacy `service_role` key is a JWT
    and is sent as the bearer token too, which is how the Data API takes its
    role from one; a secret key (`sb_secret_...`) is not a JWT and must not be,
    since whatever reads a bearer token tries to verify it as one.
    """

    REFUSALS = {
        "insufficient_credits": (402, "You are out of credits. Add credits to start a session."),
        "credits_committed": (
            402,
            "Your credits cover only about a minute of the machines already open. Add credits to start another, "
            "or stop one.",
        ),
        "session_limit": (409, "You already have a session open. Stop it before starting another."),
        "no_profile": (409, "This account has no profile yet. Reload and try again."),
        "no_project": (404, "No such project."),
        "no_seats": (409, "Every seat of this app is in use. Try again when one is free."),
        "account_seats": (
            409,
            "Your workspace is busy with this account's other projects, as many at once as it may be. Try again when "
            "the work in one of them is done.",
        ),
        "turn_running": (409, "The agent is still working on this project. Wait for it, or stop it."),
        "no_approval": (404, "The agent is not waiting for that approval."),
        # A guest reply's admission at a cap, and its claim (`guest.py`): every cap is answered alike, and the page
        # asks the visitor to sign in without saying why
        "guest_network_hour": (429, "Sign in to keep going."),
        "guest_network_day": (429, "Sign in to keep going."),
        "guest_day_spend": (429, "Sign in to keep going."),
        "guest_reply_gone": (404, "That first reply is no longer here."),
        "guest_reply_writing": (409, "That first reply is still being written."),
        # An account's memory at its caps, and a note that is not the account's (`memory.py`)
        "memory_cap": (
            409,
            f"An account keeps up to {memory.MEMORIES_MOST} memories. Update or forget one first.",
        ),
        "skill_cap": (409, f"An account keeps up to {memory.SKILLS_MOST} skills. Delete one first."),
        "no_memory": (404, "No such memory."),
        # A learning pass that is no longer the account's (`portrait.py`): memory was turned off or forgotten since
        "not_learning": (409, "This learning pass is no longer the account's."),
    }
    # The database's functions that change nothing, so are sent again as a read is
    READ_FUNCTIONS = frozenset({
        "moody_transcript_start", "moody_transcript_page", "moody_transcript_compacted", "moody_unlearned", "moody_search_sessions",
    })
    # How many times a read is sent before its failure stands, and the pause before the second, doubled for each after
    READ_ATTEMPTS = 3
    RETRY_SECONDS = 0.5

    def __init__(self, url: str, key: str) -> None:
        headers = {"apikey": key}
        if not key.startswith("sb_"):
            headers["Authorization"] = f"Bearer {key}"
        self.http = httpx.Client(base_url=url.rstrip("/"), headers=headers, timeout=20)

    def read(self, method: str, path: str, **request: Any) -> httpx.Response:
        """Send a request that changes nothing, again after a server error or a failed request, up to `READ_ATTEMPTS` times.

        The last attempt's answer is returned whatever it is, and its
        `httpx.TransportError` (a timeout, a refused or dropped connection) is
        raised.
        """
        attempt = 1
        while True:
            try:
                response = self.http.request(method, path, **request)
                if response.status_code < 500 or attempt >= self.READ_ATTEMPTS:
                    return response
                failure = f"answered {response.status_code}"
            except httpx.TransportError as error:
                if attempt >= self.READ_ATTEMPTS:
                    raise
                failure = f"failed: {error!r}"
            log.warning("Supabase read %s %s %s; sending it again", method, path, failure)
            time.sleep(self.RETRY_SECONDS * 2 ** (attempt - 1))
            attempt += 1

    def user_of_token(self, token: str) -> User | None:
        """The user a Supabase access token belongs to, as its auth server says, or nobody.

        Its address counts as confirmed where the auth server stamped it so
        (`email_confirmed_at`: a confirmation link, a magic link, or a sign-in
        provider that vouched for it) and the user is not an anonymous one.
        """
        response = self.read("GET", "/auth/v1/user", headers={"Authorization": f"Bearer {token}"})
        if response.status_code != 200:
            return None
        body = response.json()
        confirmed = bool(body.get("email_confirmed_at")) and body.get("is_anonymous") is not True
        return User(id=body["id"], email=body.get("email") or "", email_confirmed=confirmed)

    def rpc(self, function: str, **arguments: Any) -> Any:
        """Call one of the database's functions and return what it returned; one that only reads, as a read (`read`)."""
        path = f"/rest/v1/rpc/{function}"
        if function in self.READ_FUNCTIONS:
            response = self.read("POST", path, json=arguments)
        else:
            response = self.http.post(path, json=arguments)
        if response.status_code >= 400:
            message = response.json().get("message", "") if response.content else ""
            if message in self.REFUSALS:
                raise Refused(*self.REFUSALS[message])
            response.raise_for_status()
        return response.json() if response.content else None

    def rows(self, table: str, **query: str) -> list[dict[str, Any]]:
        """Rows of a table, filtered and ordered as PostgREST's query parameters say."""
        response = self.read("GET", f"/rest/v1/{table}", params=query)
        response.raise_for_status()
        return response.json()

    def count(self, table: str, **query: str) -> int:
        """How many rows a filter selects, counted by the database (`Prefer: count=exact`), with no row read."""
        response = self.read("HEAD", f"/rest/v1/{table}", params=query, headers={"Prefer": "count=exact"})
        response.raise_for_status()
        return int(response.headers.get("content-range", "*/0").rsplit("/", 1)[-1])

    def insert(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        """Insert a row and return it as stored.

        Raises:
            Taken: A unique index of the table already holds the row's place (Postgres' `unique_violation`,
                which the Data API answers with 409), so whoever wrote first stands.
        """
        response = self.http.post(f"/rest/v1/{table}", json=row, headers={"Prefer": "return=representation"})
        if response.status_code == 409 and response.content and response.json().get("code") == UNIQUE_VIOLATION:
            raise Taken(table)
        response.raise_for_status()
        return response.json()[0]

    def update(self, table: str, changes: dict[str, Any], **query: str) -> list[dict[str, Any]]:
        """Change the rows a filter selects and return them."""
        response = self.http.patch(
            f"/rest/v1/{table}", json=changes, params=query, headers={"Prefer": "return=representation"}
        )
        response.raise_for_status()
        return response.json()

    def every(self, table: str, **query: str) -> list[dict[str, Any]]:
        """All the rows a filter selects, a page at a time, since the Data API answers at most a page per call."""
        found: list[dict[str, Any]] = []
        while True:
            page = self.rows(table, **query, limit="1000", offset=str(len(found)))
            found.extend(page)
            if len(page) < 1000:
                return found

    def delete(self, table: str, **query: str) -> None:
        """Delete the rows a filter selects."""
        self.http.delete(f"/rest/v1/{table}", params=query).raise_for_status()

    def upsert(self, table: str, row: dict[str, Any], on_conflict: str) -> dict[str, Any]:
        """Insert a row, or change the one it collides with on `on_conflict`, and return it as stored."""
        response = self.http.post(
            f"/rest/v1/{table}",
            json=row,
            params={"on_conflict": on_conflict},
            headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        )
        response.raise_for_status()
        return response.json()[0]

    def upsert_many(self, table: str, rows: list[dict[str, Any]], on_conflict: str) -> None:
        """Insert rows, or change those they collide with on `on_conflict`, in one request; every row names the same columns."""
        response = self.http.post(
            f"/rest/v1/{table}",
            json=rows,
            params={"on_conflict": on_conflict},
            headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            timeout=120,
        )
        response.raise_for_status()

    # Storage, whose buckets the same key reaches

    def upload(self, bucket: str, path: str, data: bytes, content_type: str) -> None:
        """Store a file at a path of a bucket, replacing what is there."""
        response = self.http.post(
            f"/storage/v1/object/{bucket}/{quote(path)}",
            content=data,
            headers={"Content-Type": content_type, "x-upsert": "true"},
            timeout=300,
        )
        response.raise_for_status()

    def download(self, bucket: str, path: str, limit: int) -> bytes:
        """A file of a bucket, whole.

        Raises:
            ValueError: The file is larger than `limit` bytes; no more than that is read of it.
        """
        with self.http.stream("GET", f"/storage/v1/object/{bucket}/{quote(path)}", timeout=300) as response:
            response.raise_for_status()
            data = bytearray()
            for chunk in response.iter_bytes():
                data += chunk
                if len(data) > limit:
                    raise ValueError(f"{path} is larger than {limit} bytes")
        return bytes(data)

    def copy(self, bucket: str, path: str, to_bucket: str, to_path: str) -> None:
        """Copy a file of one bucket to a path of another inside Storage, so its bytes never pass through this process.

        Raises:
            httpx.HTTPStatusError: Storage refused the copy, a 4xx where the source is gone or the target is taken.
        """
        response = self.http.post(
            "/storage/v1/object/copy",
            json={"bucketId": bucket, "sourceKey": path, "destinationBucket": to_bucket, "destinationKey": to_path},
            timeout=120,
        )
        response.raise_for_status()

    def public_url(self, bucket: str, path: str) -> str:
        """The address anyone reads a file of a public bucket at, with no signature and no expiry."""
        return f"{self.http.base_url}".rstrip("/") + f"/storage/v1/object/public/{bucket}/{quote(path)}"

    def sign(self, bucket: str, paths: list[str], seconds: int) -> dict[str, str]:
        """Links that read each path for `seconds`, by path; a path with no file has none."""
        response = self.http.post(f"/storage/v1/object/sign/{bucket}", json={"expiresIn": seconds, "paths": paths})
        response.raise_for_status()
        base = f"{self.http.base_url}".rstrip("/")
        return {item["path"]: f"{base}/storage/v1{item['signedURL']}" for item in response.json() if item.get("signedURL")}

    def signed_path(self, bucket: str, link: str) -> str | None:
        """The path in the bucket that a link `sign` made reads, whatever the link's age; `None` for any other address."""
        made = f"{self.http.base_url}".rstrip("/") + f"/storage/v1/object/sign/{bucket}/"
        return unquote(link[len(made) :].partition("?")[0]) if link.startswith(made) else None

    def remove(self, bucket: str, paths: list[str]) -> None:
        """Delete files of a bucket."""
        for start in range(0, len(paths), 1000):
            self.http.request(
                "DELETE", f"/storage/v1/object/{bucket}", json={"prefixes": paths[start : start + 1000]}
            ).raise_for_status()

    def remove_prefix(self, bucket: str, prefix: str) -> None:
        """Delete every file under a folder of a bucket, its folders' too."""
        files: list[str] = []
        folders = [prefix.rstrip("/")]
        while folders:
            folder, offset = folders.pop(), 0
            while True:
                response = self.http.post(
                    f"/storage/v1/object/list/{bucket}", json={"prefix": folder, "limit": 1000, "offset": offset}
                )
                if response.status_code == 404:
                    return
                response.raise_for_status()
                items = response.json()
                for item in items:
                    # A folder is listed as an entry without an ID
                    (files if item.get("id") else folders).append(f"{folder}/{item['name']}")
                if len(items) < 1000:
                    break
                offset += 1000
        if files:
            self.remove(bucket, files)


class Launcher(Protocol):
    """The part of `addons/modal/sandbox.py` this service drives, which a test stands in for."""

    def start(
        self,
        session: dict[str, Any],
        tier: dict[str, Any],
        region: str | None,
        own_copy: OwnCopy | None = None,
        clone: Clone | None = None,
        env: dict[str, str] | None = None,
    ) -> str:
        """Start the session's Sandbox, wait until it streams, and return the Sandbox's ID.

        `env` is what the machine's environment carries beside its own: the
        connector relay's address and the machine's token for it (`relay`).

        `own_copy` is given for an app whose licensed part the user has linked, whose image is then
        pulled with the registry credential kept for the session's user; without it, such an app
        starts without that part. `clone` is the repository the machine clones as it starts, with
        the token that reaches it, which only the Sandbox's own ephemeral Secret carries.
        """

    def keep_registry_credential(self, user_id: str, username: str, token: str, create: bool = True) -> None:
        """Keep the user's own registry login and token, which their copies of an app are pulled with.

        With `create` false, only a credential already kept for the user is written again.
        """

    def forget_registry_credential(self, user_id: str) -> None:
        """Delete the registry credential kept for the user, if there is one."""

    def state(self, sandbox_id: str) -> int | None:
        """The Sandbox's exit status, or nothing while it runs."""

    def clock(self, sandbox_id: str) -> dict[str, Any] | None:
        """The session's idle clock as its machine measures it, or nothing where it cannot say.

        `{idle_seconds, idle_timeout, lifetime_left}`: how long it has gone unused, after how long
        unused it stops (0: never), and the seconds until it ends for its time limit (`None` where it
        has none). Reading it is not use of the session.
        """

    def link(self, sandbox_id: str) -> str:
        """A fresh link that opens the session."""

    def unreal_link(self, sandbox_id: str) -> str:
        """A fresh link that opens an Unreal engine's Unreal view, where the editor streams once it is open."""

    def unreal_projects(self, sandbox_id: str, quick: bool = False) -> list[dict[str, Any]]:
        """The `.uproject` files in an Unreal engine's workspace, as the machine reports them (`unreal.found_project`)."""

    def projects(self, sandbox_id: str, app: str) -> list[dict[str, Any]]:
        """An app's project files in an engine's workspace: `{app, path, name, folder, modified, size_bytes}` each."""

    def clone_status(self, sandbox_id: str) -> dict[str, Any] | None:
        """What the machine reports of the clone it made as it started: `{state, path, detail}`, or nothing."""

    def stop(self, sandbox_id: str) -> None:
        """End the session, keeping the scene Blender has open."""

    def blender_python(self, sandbox_id: str, code: str) -> tuple[int, str]:
        """Run Python in the session's Blender and return its status and output."""

    def screenshot(self, sandbox_id: str) -> bytes:
        """The session's screen as a JPEG."""

    def exec(
        self, sandbox_id: str, command: str, timeout: int, env: dict[str, str] | None = None, *, stdin: bytes | None = None,
    ) -> tuple[int, str]:
        """Run a shell command in the session's environment, as its user, and return its status and output.

        `env` is variables the command alone is given, beside the session's
        own: an account's secrets, which reach the machine for this command
        and are kept nowhere on it (`account_secrets.py`).
        """

    def read_file(self, sandbox_id: str, path: str, limit: int) -> bytes:
        """A file of the session, whole.

        Raises:
            ValueError: The file is larger than `limit` bytes.
            RuntimeError: It could not be read, with why.
        """

    def send(self, sandbox_id: str, path: str, to_sandbox_id: str, to_path: str, keep_going: Callable[[], bool]) -> int:
        """Copy a file or a folder of one running session to a path of another, and return the bytes carried.

        Raises:
            FileNotFoundError: The session has nothing at `path`.
            InterruptedError: `keep_going` said to stop; nothing is left at `to_path`.
            RuntimeError: Either session refused, with why.
        """

    def has_channel(self, app: str) -> bool:
        """Whether engines of this app have a command channel, which `engine_call` reaches."""

    def engine_call(self, sandbox_id: str, app: str, method: str, params: dict[str, Any] | None) -> dict[str, Any]:
        """Call a method of the app's command channel in the session and return its answer.

        Raises:
            RuntimeError: The app refused the call or did not answer, or it has no command channel, with why.
        """


class Jobs(Protocol):
    """Work that outlasts a request: starting and stopping a Sandbox, and an agent's turn."""

    def start(self, session_id: str) -> None:
        """Have `Sessions.run_start` run for this session."""

    def stop(self, session_id: str, reason: str) -> None:
        """Have `Sessions.run_stop` run for this session."""

    def turn(self, project_id: str, turn_id: str) -> None:
        """Have the project's agent run this turn (`agent.Agent.run`)."""

    def warm(self) -> None:
        """Have a worker that runs turns start, so the next turn handed to a job finds it up."""

    def thumbnails(self, project_id: str) -> None:
        """Have `Sessions.make_thumbnails` run for this project."""

    def name(self, project_id: str, text: str) -> None:
        """Have `naming.name_project` name this project from the person's first words."""

    def publish(self, project_id: str, if_changed: bool, claimed: str | None) -> None:
        """Have `Sessions.publish_web` run for this project, on the publish `claimed` names where one is claimed already."""

    def handover(self, project_id: str, started: str) -> None:
        """Have `Sessions.run_handover` run the project's hand-over that `started` names."""

    def away(self, run_id: str) -> None:
        """Have `away.run_away` do this claimed run."""

    def learn(self, user_id: str, claim: str) -> None:
        """Have `portrait.learn` do this account's learning pass, which `claim` names."""


def spending_item(*names: str) -> str:
    """The margin item a call to an outside service is charged under, by the words that name what it makes.

    The words are a model's or a tool's own (an id, a name, what fal calls its
    category's output, the connector's name), so a video model is `videos`, a
    picture model `images`, and speech, music, and sound effects `sound`
    (`SPENDING_WORDS`); anything else, from a page read to a 3D model, is
    `connectors`. Video is looked for first, since a picture-to-video model
    names both.
    """
    words = set(re.findall(r"[a-z0-9]+", " ".join(names).lower()))
    return next((item for item, said in SPENDING_WORDS if words & said), "connectors")


def fal_item(category: str) -> str:
    """The margin item a fal endpoint's work is charged under, by what its category makes (`text-to-video` makes video)."""
    return spending_item(category.rsplit("-to-", 1)[-1])


def fal_endpoint_item(fal: Generator | None, endpoint: str) -> str:
    """The margin item a fal endpoint's work is charged under, by its category in fal's catalog (`fal_item`).

    Where fal's catalog cannot say (it has no such endpoint, or does not
    answer), it is a connector's.
    """
    try:
        found = fal.endpoint(endpoint) if fal is not None and is_endpoint(endpoint) else None
    except CatalogUnreachable:
        found = None
    return fal_item(found.category) if found is not None else "connectors"


def moody_capabilities(generation: bool, outside_tools: bool) -> list[dict[str, Any]]:
    """What Moody's own connector can do on a deployment, in the groups a person reads it by.

    Moody's own tools are two services behind one name (`relay.OWN_TOOLS`):
    the generation models on fal (`generation`) and treg's outside tools
    (`outside_tools`). Each group is `{id, name, detail, models}`: the data
    groups treg's catalog serves (`treg.DATA_GROUPS`), then the kinds of thing
    a generation model makes (`generation.MADE_GROUPS`), which treg's catalog
    also makes but for 3D, which only fal's runs here. `models` is a kind's top
    models by their makers' names (`generation.top_models`), from fal's tables,
    which are what the generation tools reach for; treg's models are its
    catalog's, read live by the agent, so a deployment with treg alone lists a
    kind with no models. A group neither service serves is left out, and with
    neither configured there are none, and no Moody connector.
    """
    groups = [
        {"id": group, "name": name, "detail": detail, "models": []} for group, name, detail in DATA_GROUPS
    ] if outside_tools else []
    groups += [
        {"id": group, "name": name, "detail": detail, "models": top_models(made) if generation and made else []}
        for group, name, made, detail in MADE_GROUPS
        if generation or (outside_tools and made is not None)
    ]
    return groups


class StorePrices:
    """The prices fal gave, kept in the database's `fal_prices` for every turn and machine (`generation.PriceBook`).

    Each agent turn runs on a `Sessions` of its own, and so a `Fal` of its
    own, so a price kept in one client's memory would be asked of fal again by
    the next, and fal's pricing API refuses a key a few requests in quick
    succession. Only ids `is_endpoint` accepts reach a filter, each in double
    quotes, since PostgREST reserves the dot in an `in.()` list. A price's
    age is from its row's `updated_at`, which each write sets, since an
    upsert that merges keeps the stored columns it is not sent. The book
    never fails a call: a read or write that raises is logged at WARNING and
    is nothing kept, so fal is asked as if the book were empty.
    """

    def __init__(self, store: Any) -> None:
        self.store = store

    def kept(self, endpoints: Collection[str]) -> dict[str, tuple[Price, float]]:
        """The kept price of each of these endpoints that has one, with its age in seconds."""
        named = sorted({endpoint for endpoint in endpoints if is_endpoint(endpoint)})
        if not named:
            return {}
        moment = datetime.now(timezone.utc)
        try:
            quoted = ",".join(f'"{one}"' for one in named)
            rows = self.store.rows("fal_prices", endpoint=f"in.({quoted})")
            return {
                str(row["endpoint"]): (
                    Price(float(row["usd"]), str(row["unit"])),
                    (moment - datetime.fromisoformat(row["updated_at"])).total_seconds(),
                )
                for row in rows
            }
        except Exception:
            log.warning("fal's kept prices could not be read; fal is asked for them", exc_info=True)
            return {}

    def keep(self, prices: dict[str, Price]) -> None:
        """Keep these prices as fal gave them now, each replacing its endpoint's row."""
        try:
            for endpoint, price in prices.items():
                self.store.upsert(
                    "fal_prices", {"endpoint": endpoint, "usd": price.usd, "unit": price.unit, "updated_at": now()}, on_conflict="endpoint"
                )
        except Exception:
            log.warning("fal's prices could not be kept; the next turn asks fal for them again", exc_info=True)


def ended_reason(status: int) -> tuple[str, bool]:
    """Why a machine's process ended, by its exit status, and whether that was a crash (`Sessions.reconcile`)."""
    reason = {ENDED_UNUSED: "idle", ENDED_STOPPED: "stopped", **dict.fromkeys(ENDED_AT_LIMIT, TIME_LIMIT)}.get(
        status, f"crashed (exit {status})"
    )
    return reason, reason not in ("idle", "stopped", TIME_LIMIT)


def hash_key(secret: str) -> str:
    """The form an API key is stored and looked up in."""
    return hashlib.sha256(secret.encode()).hexdigest()


def style_of(style: str) -> str | None:
    """The catalog's id of the video style a request names (`styles.by_id`), or nothing where it names none.

    Raises:
        Refused: 400 for a style the catalog does not have.
    """
    if not style.strip():
        return None
    found = styles.by_id(style)
    if found is None:
        raise Refused(400, "Unknown video style.")
    return found["id"]


def missing_in_database(error: httpx.HTTPStatusError) -> bool:
    """Whether the Data API refused a call for a table or function a migration has yet to make."""
    try:
        code = error.response.json().get("code")
    except (ValueError, AttributeError):
        return False
    return code in ("PGRST205", "PGRST202")


def is_id(value: str) -> bool:
    """Whether a string a caller sent is shaped like a row's ID, before it is put in a filter."""
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def now() -> str:
    """The time, as the database writes it."""
    return datetime.now(timezone.utc).isoformat()


def utc_stamp() -> str:
    """The time to the second in UTC, as a web build's record states it (`2026-12-06T18:18:32Z`)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def last_json(output: str) -> dict[str, Any] | None:
    """The JSON object a machine command prints as its last line, or nothing where that line is not one."""
    lines = output.strip().splitlines()
    try:
        found = json.loads(lines[-1]) if lines else None
    except json.JSONDecodeError:
        return None
    return found if isinstance(found, dict) else None


def publish_answer(status: int, output: str) -> dict[str, Any]:
    """What the machine's publish (`WEB_PUBLISH`) answered, checked: `{ok, changed, build, seconds, bytes}` or `{ok, error}`.

    The command prints one JSON object on its last line of standard output,
    and what Modal hands back is that output followed by the command's
    standard error, so the last line that reads as such an object is its
    answer. No answer at all (a command that could not run, or one cut off
    at `PUBLISH_SECONDS`, which `status` then explains) and an answer that
    names no build of `WEB_BUILD`'s shape are failures, each in a sentence
    the person can act on; the machine's own sentence is kept, cut to a
    length a page shows.
    """
    found: dict[str, Any] | None = None
    for line in reversed(output.splitlines()):
        try:
            read = json.loads(line)
        except ValueError:
            continue
        if isinstance(read, dict) and isinstance(read.get("ok"), bool):
            found = read
            break
    if found is None:
        log.info("the publish command ended with status %s and no answer", status)
        return {"ok": False, "error": "Publishing did not finish on the machine. Try again."}
    if not found["ok"]:
        return {"ok": False, "error": str(found.get("error") or "").strip()[:300] or "Publishing failed on the machine. Try again."}
    build = found.get("build")
    if not isinstance(build, str) or not WEB_BUILD.fullmatch(build):
        return {"ok": False, "error": "The machine's publish named no build. Try again."}
    seconds, size = found.get("seconds"), found.get("bytes")
    return {
        "ok": True, "changed": found.get("changed") is not False, "build": build,
        "seconds": float(seconds) if isinstance(seconds, (int, float)) and not isinstance(seconds, bool) else None,
        "bytes": size if isinstance(size, int) and not isinstance(size, bool) else None,
    }


def normal_tag(value: str | None) -> str | None:
    """A library tag as stored, `@` and a lowercase name (`@mara`), from however it was typed; none for none.

    Raises:
        Refused: 400 for a tag that is not letters, digits, dashes, and underscores.
    """
    body = re.sub(r"\s+", "-", (value or "").strip().lower().lstrip("@"))
    if not body:
        return None
    if not TAG_BODY.fullmatch(body):
        raise Refused(400, f"A tag is letters, digits, dashes, and underscores, like @mara; {value!r} is not one.")
    return f"@{body}"


def media_kind(content_type: str) -> str:
    """What a file is to the library, by its content type: a picture, a video, or a sound, and a file otherwise.

    A vendor's own format is a file whatever family its type is registered
    under. A DXF drawing is `image/vnd.dxf`, a DWG `image/vnd.dwg`, and a
    Photoshop document `image/vnd.adobe.photoshop`, and none of them is a
    picture a page can show, the agent can look at, or an image model can take
    as a reference: each is opened by the engine that reads it. A MIDI file is
    one too, though its type is `audio/midi`, `audio/sp-midi`, or a spelling of
    either: it holds notes and no sound, so no browser plays it, and it is
    handed over as a download.
    """
    kind, _, subtype = content_type.partition("/")
    held = subtype.startswith("vnd.") or subtype.endswith(("midi", "mid"))
    return kind if kind in ("image", "video", "audio") and not held else "file"


def attachment_tag(filename: str) -> str:
    """The name of the tag an attached file's entry is given, without its `@`: the file's name without its ending.

    It is written as a tag is (`TAG_BODY`): its letters with their accents
    taken off, lowercase, and anything else a dash. A name with nothing of
    that is `attachment`.
    """
    stem = PurePosixPath(filename.replace("\\", "/")).stem
    plain = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode().lower()
    body = re.sub(r"[^a-z0-9_-]+", "-", plain).strip("-_")[:TAG_CHARACTERS].rstrip("-_")
    return body or "attachment"


def own_path(project_id: str, path: Any) -> bool:
    """Whether a path of the bucket lies in a project's own folder (`<user>/<project>/...`) and climbs out of none.

    A game's manifest names its files by path, and this is what keeps any
    reading of it, the public one above all (`Sessions.played`), from signing
    a file of another project.
    """
    if not isinstance(path, str):
        return False
    parts = PurePosixPath(path).parts
    return len(parts) > 2 and parts[1] == project_id and ".." not in parts and "." not in parts and not path.startswith("/")


def picture_path(item: dict[str, Any]) -> str | None:
    """Where a media item's picture is, or may be by now: its `thumb` where one is kept, else where `thumbs.path_of` puts one.

    An item keeps `thumb` once its picture was made (its path) or could not
    be (null). One without it may have gained a picture since it was
    written: a card's or a page's file named by its library entry's tag,
    whose picture the entry's job made later, or a preview's or a
    generation's file the job of its event made (`make_event_thumbnails`).
    Its picture is always stored at the one path beside its file, so a
    reading signs that path too, and Storage signs it only where it exists.
    """
    if "thumb" in item:
        return item["thumb"]
    return thumbs.path_of(item["path"]) if thumbs.source_of(item) else None


def media_paths(items: list[dict[str, Any]]) -> list[str]:
    """The paths in the bucket to sign for these media items: each file's, and its picture's where it has or may have one."""
    return [path for item in items for path in (item["path"], picture_path(item)) if path]


def thumb_link(item: dict[str, Any], links: dict[str, str]) -> dict[str, str]:
    """The `thumb_url` a media item is shown with, from the links signed for a reading, or nothing where it has no picture."""
    thumb = picture_path(item)
    return {"thumb_url": links[thumb]} if thumb and thumb in links else {}


def made_with_of(item: dict[str, Any]) -> dict[str, str]:
    """The `made_with` a media item is shown with: the id of the record of what was sent to fal for it, or nothing where it has none."""
    return {"made_with": item["made_with"]} if isinstance(item.get("made_with"), str) else {}


def stored_name(path: str) -> str:
    """A stored file's name as the library would call it: the last part of its path, without the `<12 hex>-` its upload put before it."""
    return re.sub(r"^[0-9a-f]{12}-", "", PurePosixPath(path).name)


def wants_picture(item: dict[str, Any]) -> bool:
    """Whether a media item is of a file that has a picture to make and has none made or refused yet."""
    return bool(thumbs.source_of(item)) and "thumb" not in item


def later(stamp: str) -> str:
    """A row's `updated_at` a microsecond on, which a conditional write sets to tell later writers the row moved on."""
    return (datetime.fromisoformat(stamp) + timedelta(microseconds=1)).isoformat()


def safe_name(name: str) -> str:
    """A file name that is safe as the last part of a Storage path."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip(".-")[:80]
    return cleaned or "file"


def with_query(url: str, **params: str) -> str:
    """A URL with parameters added to its query, before any fragment."""
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True) + list(params.items())
    return urlunsplit(parts._replace(query=urlencode(query)))


def setting_key(setting: dict[str, Any], value: Any) -> Any:
    """What a value of a catalog setting is listed under where the setting says what its values stand for.

    A toggle's values are listed under `on` and `off`, a choice's under its
    options' own values.
    """
    return ("on" if value else "off") if setting["kind"] == "toggle" else value


def setting_app(setting: dict[str, Any], value: Any) -> str | None:
    """The app a value of a catalog setting stands for, or nothing where the setting chooses between no apps.

    A setting that chooses between engines names them in `apps`
    (`setting_key`). The agent is told of the one that applies, and the page
    offers a person only that one to start, so the choice is made in Settings
    and nowhere else.
    """
    return setting.get("apps", {}).get(setting_key(setting, value))


def setting_skill(setting: dict[str, Any], value: Any) -> str | None:
    """The skill a value of a catalog setting asks the agent to follow, or nothing where it asks for none.

    A setting that changes how the agent works names the skill that says how
    in `skills` (`setting_key`), so that a way of working is an entry of the
    catalog and a skill, and the agent's own text names neither.
    """
    return setting.get("skills", {}).get(setting_key(setting, value))


def default_sections(discipline: dict[str, Any], project_format: str) -> list[str]:
    """The library sections a project of a discipline and a kind starts with, as the catalog gives them.

    A kind's own (`kinds.<format>.sections`: a commercial's products and
    shots) where it has any, else the discipline's (`sections`: a film's cast
    and world), else none.
    """
    kind = discipline.get("kinds", {}).get(project_format, {})
    return list(kind.get("sections") or discipline.get("sections") or [])


def clean_sections(sections: list[str]) -> list[str]:
    """Section names trimmed, deduplicated regardless of case, and bounded in length and number."""
    seen: set[str] = set()
    cleaned: list[str] = []
    for section in sections:
        name = " ".join(str(section).split())[:40]
        if name and name.lower() not in seen:
            seen.add(name.lower())
            cleaned.append(name)
    return cleaned[:SECTION_LIMIT]


class Sessions:
    """Everything a user can do, and the upkeep that runs without them."""

    # How many times a project's mark of outside content is written before the content is withheld, and the pause
    # before the second, doubled for each after (`mark_outside`)
    MARK_ATTEMPTS = 3
    MARK_RETRY_SECONDS = 0.5

    def __init__(
        self,
        config: Config,
        catalog: Catalog,
        store: Store,
        launcher: Launcher,
        jobs: Jobs,
        github: GitHub | None = None,
        models: Models | None = None,
        stripe: billing.Stripe | None = None,
        key_check: Callable[[str], bool] = key_accepted,
        sees_build: Callable[[str], bool] | None = None,
        reads_volume: Callable[[str], bytes | None] | None = None,
        discord: Discord | None = None,
        upload_post: UploadPost | None = None,
        pipeboard_client: Pipeboard | None = None,
        guide_openai_connection: GuideOpenAIConnection | None = None,
        chatgpt: ChatGPT | None = None,
        resend: mail.Resend | None = None,
    ) -> None:
        self.config = config
        self.catalog = catalog
        self.store = store
        self.launcher = launcher
        self.jobs = jobs
        self.guide_openai_connection = guide_openai_connection
        self.github = github or GitHub()
        self.discord = discord or Discord()
        # Upload-Post, reached only for the networks `Config.social_ways` offers through it
        self.upload_post = upload_post or UploadPost(config.upload_post_key)
        # Pipeboard, reached only where `Config.ad_ways` offers ads
        self.pipeboard = pipeboard_client or Pipeboard(config.pipeboard_key)
        # Stripe, reached only once `Config.billing` says it is configured
        self.stripe = stripe or billing.Stripe(config.stripe_key)
        # Resend, reached only once `Config.mail` says it is configured; and how work that need not hold the request it
        # rides on is run, a thread of its own in this container (`welcome`), which a test runs in place
        self.resend = resend or mail.Resend(config.resend_key)
        self.in_background: Callable[[Callable[[], None]], None] = lambda work: threading.Thread(
            target=work, daemon=True
        ).start()
        # The connector relay's way out, made at its first use (`relay`)
        self.relayer: relay.Relay | None = None
        # fal's client, made at its first use (`fal`)
        self.fal_client: Fal | None = None
        # The operator's choice of models as last read from the store (`model_choices`)
        self._model_choices: tuple[float, dict[str, str]] = (0.0, {})
        self._controls: tuple[float, Controls] = (0.0, Controls())
        # The models the deployment's keys reach, which a person's `agent_model` is one of and a turn runs on
        self.models = models or Models(catalog.data, config)
        # OpenAI's side of a person's own ChatGPT plan, reached only for an account offered it (`chatgpt_offered`); and
        # the clock and the sleep its token's refresh reads and waits by (`chatgpt_token`), which a test moves
        self.chatgpt = chatgpt or ChatGPT(self.models.provider(CHATGPT))
        self.chatgpt_clock: Callable[[], float] = time.time
        self.chatgpt_sleep: Callable[[float], None] = time.sleep
        # Whether Anthropic accepts a key a person brings (`provider_anthropic.key_accepted`, or a test's stand-in)
        self.key_check = key_check
        # Whether a build's folder (from the Volume's top) shows its page in this container's view of the workspace
        # Volume, reloading that view first: the publish job's, which mounts the Volume (`app.py`), or a test's
        # stand-in; without it, a publish goes live as the machine answers (`publish_web`)
        self.sees_build = sees_build
        # A file of the workspace Volume, from its top, as this container's view shows it once reloaded, or nothing
        # where it is not there: the hand-over job's, which mounts the Volume (`app.py`), or a test's stand-in; without
        # it, a hand-over takes the machine's last writes as arrived (`handover_arrived`)
        self.reads_volume = reads_volume
        # Access tokens seen in the last minute, so a polling page costs the auth server one call a minute
        self._seen: dict[str, tuple[float, User]] = {}
        # Until when the margins last read hold, and each item's percent (`margins`)
        self._margins: tuple[float, dict[str, float]] = (0.0, {})
        # Until when the offer tables last read hold, and what they held (`offers`); and the cost study's models
        self._offers: tuple[float, offers.OfferBook | None] = (0.0, None)
        self._cost_models: tuple[float, list[offers.CostModel]] = (0.0, [])
        # The time the offers are read at: a promotion's end, a version's start, a grant's due date
        self.clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
        # Each account's settles from Stripe in the last minute (`sync`), and keys tried in the last hour (`set_own_key`)
        self.syncs = Tally(SYNCS_PER_MINUTE, 60, "Too many requests. Try again in a minute.")
        self.key_tries = Tally(KEY_TRIES_PER_HOUR, 3600, "Too many tries. Try again in an hour.")
        # Each account's sign-ins to a ChatGPT plan begun in the last hour (`chatgpt_sign_in`)
        self.chatgpt_tries = Tally(CHATGPT_SIGN_INS_PER_HOUR, 3600, "Too many sign-ins. Try again in an hour.")
        # Each client address's reads of the database through a shared link this minute, and each link's answer
        # lately given: what the play route answers (`played`), and the build folder the play site serves (`shared_web`)
        self.play_lookups = Tally(PLAY_LOOKUPS_PER_MINUTE, 60, "Too many requests. Try again in a minute.")
        self._played = SharedLinks(self.play_lookups)
        self._served = SharedLinks(self.play_lookups)
        # When each person's page last had a turn's worker started ahead of their message (`warm_agent`)
        self._warmed: dict[str, float] = {}
        # When each person's presence was last written here
        self._present: dict[str, float] = {}
        # The locks a change of the library is made under in this process (`library_lock`)
        self._library_locks = tuple(threading.Lock() for _ in range(LIBRARY_LOCKS))

    # Who is asking

    def authenticate(self, credential: str, address: str = "") -> User:
        """The user a bearer credential names, an API key of ours or a Supabase access token, asking from `address`.

        Every request comes through here, the site's and an agent's alike.
        Sign-up is open: any account the auth server vouches for is served, and
        what a new one is given is decided once per person (`profile`).
        A token's user is remembered for a minute, so most requests cost no
        call to the auth server.

        Raises:
            Refused: 401 where the credential names nobody.
        """
        if credential.startswith(API_KEY_PREFIX):
            user_id = self.store.rpc("moody_use_api_key", p_key_hash=hash_key(credential))
            if not user_id:
                raise Refused(401, "This API key is not valid. Create a new one in your dashboard.")
            return User(id=user_id, email="", address=address)
        seen = self._seen.get(credential)
        if seen and seen[0] > time.monotonic():
            return replace(seen[1], address=address)
        user = self.store.user_of_token(credential)
        if user is None:
            raise Refused(401, "Your sign-in has expired. Sign in again.")
        if len(self._seen) > 1000:
            self._seen.clear()
        self._seen[credential] = (time.monotonic() + 60, user)
        return replace(user, address=address)

    def me(self, user: User) -> dict[str, Any]:
        """The user's profile, made the first time it is asked for with its invite's credits, or the sign-up credits.

        `has_plan` is whether the account has a plan or is exempt from one
        (`has_plan`), and `engines_open` whether cloud engines and video are
        open to it (`paid_for`: that, or credits bought or granted), which the
        page reads to offer a plan in their place; `plan` is the subscription
        alone. `ads_open` is whether ads are for the account (`ads_open`),
        without which the page offers none. `own_key` names the person's own Anthropic key by its last four
        characters where one is kept that this deployment can open
        (`opened_key`), and is `None` otherwise; the key itself is never in it.
        `chatgpt` is the person's own ChatGPT plan as the page shows it
        (`chatgpt_status`), never a token of it.
        `unreal_license` is Epic's license and whether the account agreed to
        its current version (`unreal_license`). `credits` is the balance, the
        extra credits; `usage` is the plan's week and those extra credits as
        the page shows them (`usage`). `source.asked` is whether the person
        answered or skipped how they found Moody (`source_asked`), which the
        page asks until they have. `ideas` are what the person might make next,
        as the last learning pass left them (`ideas`).
        """
        profile = self.profile(user)
        key = self.opened_key(profile)
        return {
            "id": profile["id"],
            "email": profile["email"],
            "name": profile.get("name") or "",
            "credits": float(profile["credits"]),
            "usage": self.usage(profile),
            "max_sessions": profile["max_sessions"],
            "limits": self.limits(profile),
            "settings": self.settings(profile),
            "plan": self.public_plan(profile),
            "has_plan": self.has_plan(profile),
            "engines_open": self.paid_for(profile),
            "ads_open": self.ads_open(profile),
            "perks": self.account_perks(profile),
            "own_key": {"hint": profile.get("anthropic_key_hint") or key[-4:]} if key else None,
            "chatgpt": self.chatgpt_status(profile),
            "unreal_license": self.unreal_license(profile["id"]),
            "source": {"asked": self.source_asked(profile["id"])},
            "ideas": self.ideas(profile),
        }

    @staticmethod
    def held_plan(profile: dict[str, Any]) -> str | None:
        """The plan an account's subscription gives it now, or `None`: what every gate on a plan reads."""
        if not profile.get("plan") or profile.get("plan_status") not in billing.PLAN_STATUSES:
            return None
        return str(profile["plan"])

    def public_plan(self, profile: dict[str, Any]) -> dict[str, Any] | None:
        """The account's plan as the API shows it, or `None` where its subscription gives it none.

        Beside the subscription's state it says which version and interval of
        the plan the subscription is on (version 1 monthly for a profile
        settled before versions existed), that version's credits a week
        (`plan_version`), and the change Stripe has scheduled for the
        period's end, if any.
        """
        plan_id = self.held_plan(profile)
        if plan_id is None:
            return None
        version = self.plan_version(profile)
        change = profile.get("plan_change") if isinstance(profile.get("plan_change"), dict) else None
        return {
            "id": plan_id,
            "status": profile["plan_status"],
            "renews_at": profile.get("plan_renews_at"),
            "ends": bool(profile.get("plan_ends")),
            "interval": profile.get("plan_interval") or "month",
            "version": int(profile.get("plan_version") or 1),
            "credits_per_week": version.week_credits if version else 0,
            "change": None if change is None else {key: change.get(key) for key in ("plan", "interval", "at")},
        }

    def plan_version(self, profile: dict[str, Any]) -> offers.Version | None:
        """The version of its plan an account's subscription is on now, or `None` where its subscription gives it no plan.

        It is the version the subscription's Price belongs to (`plan_version`,
        version 1 for a profile settled before versions existed), read
        through the offers book, which is the catalog's plans at version 1
        where the plans table is empty or not migrated; a version the book
        no longer holds reads as the plan's current one.
        """
        plan_id = self.held_plan(profile)
        if plan_id is None:
            return None
        book = self.offers()
        return book.version(plan_id, int(profile.get("plan_version") or 1)) or book.current(plan_id, self.clock())

    def week_credits(self, profile: dict[str, Any]) -> int:
        """The credits an account's plan gives each week: its version's `week_credits`, or none without a plan.

        An account has its plan's allowance while its subscription is under
        one of `billing.PLAN_STATUSES` (active, trialing, or past due),
        monthly or annual alike, and none otherwise; an account exempt from
        the plan (`plan_free`, a team address) has no allowance, only its
        extra credits. The version is the subscription's (`plan_version`), so
        a switch of plans changes the allowance at once, and the database
        keeps what the week already used (`moody_week`).
        """
        version = self.plan_version(profile)
        return version.week_credits if version is not None else 0

    def usage(self, profile: dict[str, Any]) -> dict[str, Any]:
        """The account's credits as a plan's usage: its plan, its week of the plan's allowance, and its extra credits.

        `plan` names the plan as the offers book does, and `week` says
        what of its allowance this week used (`used`, never more than
        `limit`), as a whole percent that reaches 100 only once it is spent,
        and when the week began and resets, in UTC; both are `None` without
        an allowance. The database works the week out (`moody_week`): seven
        days counted from when the subscription began, else from when the
        account was made, and what of it is used is the ledger's sum. `extra`
        holds the extra credits, the balance, spent once the week's
        allowance is.
        """
        extra = float(profile["credits"])
        plan = self.public_plan(profile)
        if plan is None or not float(profile.get("week_credits") or 0) > 0:
            return {"plan": None, "week": None, "extra": {"credits": extra}}
        week = self.store.rpc("moody_week", p_user=profile["id"])
        limit = float(week["limit"])
        if not week.get("starts_at") or not limit > 0:
            return {"plan": None, "week": None, "extra": {"credits": float(week["extra"])}}
        used = round(min(max(float(week["used"]), 0.0), limit), 3)
        starts = datetime.fromisoformat(week["starts_at"]).astimezone(timezone.utc)
        named = self.offers().plans.get(plan["id"]) or {}
        return {
            "plan": {"id": plan["id"], "name": named.get("name", plan["id"])},
            "week": {
                "used": used,
                "limit": int(limit) if limit.is_integer() else limit,
                "percent": 100 if used >= limit else math.floor(used * 100 / limit),
                "starts_at": starts.isoformat(),
                "resets_at": (starts + timedelta(days=billing.WEEK_DAYS)).isoformat(),
            },
            "extra": {"credits": float(week["extra"])},
        }

    @staticmethod
    def spendable(usage: dict[str, Any]) -> float:
        """What an account may spend now, from its `usage`: what is left of the week's allowance and its extra credits."""
        week = usage["week"]
        return usage["extra"]["credits"] + (week["limit"] - week["used"] if week else 0.0)
    def new_subscriber(self, profile: dict[str, Any]) -> bool:
        """Whether an account counts as new for a new-subscribers promotion: no subscription ever, and no plan's credits.

        Every subscription is kept on the profile once settled, ended or not,
        so `stripe_subscription` is the sign; a `plan` row of the ledger is
        that of an account from before it was kept, whose invoices granted
        credits.
        """
        if profile.get("stripe_subscription"):
            return False
        return not self.store.rows("credit_ledger", user_id=f"eq.{profile['id']}", reason="eq.plan", select="id", limit="1")

    def perk_use(self, user_id: str, book: offers.OfferBook, now: datetime) -> list[dict[str, Any]]:
        """An account's live perk claims, each with its end and the units it used today (UTC) and in its claim."""
        if not book.migrated:
            return []
        claims = [row for row in self.store.rows("perk_claims", user_id=f"eq.{user_id}") if offers.utc(row["ends_at"]) > now]
        if not claims:
            return []
        since = min(offers.utc(row["started_at"]) for row in claims)
        used = self.store.every(
            "perk_usage", user_id=f"eq.{user_id}", created_at=f"gte.{since.isoformat()}", select="perk_id,units,created_at", order="id.asc",
        )
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        found = []
        for claim in claims:
            started = offers.utc(claim["started_at"])
            mine = [row for row in used if str(row["perk_id"]) == str(claim["perk_id"]) and offers.utc(row["created_at"]) >= started]
            found.append({
                "id": str(claim["perk_id"]),
                "ends_at": offers.iso(offers.utc(claim["ends_at"])),
                "used_today": offers.number(round(sum(float(row["units"]) for row in mine if offers.utc(row["created_at"]) >= today), 3)),
                "used_period": offers.number(round(sum(float(row["units"]) for row in mine), 3)),
            })
        return found

    def account_perks(self, profile: dict[str, Any]) -> list[dict[str, Any]]:
        """The perks `me` lists: the account's live claims, and the open perks its plan qualifies it to claim."""
        book, now = self.offers(), self.clock()
        if not book.migrated:
            return []
        claimed = {one["id"]: one for one in self.perk_use(profile["id"], book, now)}
        plan_id = self.held_plan(profile) if profile.get("plan_status") in billing.TOP_UP_STATUSES else None
        listed = []
        for perk in book.perks:
            use = claimed.get(perk.id)
            if use is None and not (plan_id and perk.open(now) and plan_id in perk.plan_ids):
                continue
            listed.append({
                "id": perk.id, "headline": perk.headline, "model_label": perk.model_label, "unit": perk.unit,
                "claimed": use is not None, "ends_at": use["ends_at"] if use else offers.iso(perk.end),
                "used_today": use["used_today"] if use else 0, "day_cap": offers.number(perk.day_cap),
                "used_period": use["used_period"] if use else 0, "period_cap": offers.number(perk.period_cap),
            })
        return listed

    def on_team(self, profile: dict[str, Any]) -> bool:
        """Whether an account is one of the deployment's own team: its address is one of `Config.team_emails`."""
        return str(profile.get("email") or "").lower() in self.config.team_emails

    def has_plan(self, profile: dict[str, Any]) -> bool:
        """Whether an account has a plan, or is exempt from needing one, for what a plan opens (`paid_for`).

        It has with a plan (`held_plan`), and is exempt with a team address
        (`on_team`), or one an operator marked `plan_free`. A
        deployment that cannot sell a plan (`Config.billing` is off: no Stripe
        keys, or no site to return to) asks for none, since nobody could get
        one; an account's credits still pay for what it runs.
        """
        return (
            not self.config.billing
            or self.held_plan(profile) is not None
            or bool(profile.get("plan_free"))
            or self.on_team(profile)
        )

    def funded(self, user_id: str) -> bool:
        """Whether credits were bought for or granted to an account: its ledger's rows of `FUNDED` add up to more than nothing.

        The ledger keeps every grant under its reason, so the free sign-up
        credits (`signup`) are told apart from a credit pack (`purchase`), an
        operator's grant (`grant`, a negative one taking a grant back), and an
        old plan's invoice (`plan`). The balance is one pool, so which credits
        a charge spent is not kept: an account funded once stays funded, and
        what it may still run is the balance's to decide, as for any account.
        """
        rows = self.store.every(
            "credit_ledger", user_id=f"eq.{user_id}", reason=f"in.({','.join(FUNDED)})", select="delta", order="id.asc"
        )
        return sum(float(row["delta"]) for row in rows) > 0

    def paid_for(self, profile: dict[str, Any]) -> bool:
        """Whether cloud engines and video are open to an account: a plan or an exemption (`has_plan`), or credits bought or granted (`funded`).

        Credits are what open them, and the one thing kept from an account is
        spending only the free sign-up credits on them, since a throwaway
        account would otherwise run GPU machines and video on credits nobody
        paid for. The agent's own workspace, a machine without a GPU, needs
        none of this: any balance that pays a minute of it opens it
        (`workspace`). Engines in the person's own browser tab and the
        in-browser game need nothing, since they cost nothing; neither do
        pictures, writing, or the conversation, which the sign-up credits pay
        for.
        """
        return self.has_plan(profile) or self.funded(profile["id"])

    def paid_needed(self, user: User) -> None:
        """Refuse a cloud engine or a video to an account they are not open to (`paid_for`).

        Raises:
            PlanNeeded: The account has no plan, is not exempt, and was never bought or granted credits.
        """
        if not self.paid_for(self.profile(user)):
            raise PlanNeeded()

    # Epic's license for Unreal Engine

    def unreal_license(self, user_id: str) -> dict[str, Any]:
        """Epic's license as an account stands with it: `{version, url, accepted}`, of the current version.

        Moody hosts Unreal Engine's editor for others, which Epic's license
        allows on conditions (`moody/UNREAL.md`): a person uses the hosted
        engine under Moody's own Terms, and agrees to Epic's license
        themselves before anything they made with it leaves Moody. `accepted` is whether this account
        did for the current version (`UNREAL_LICENSE_VERSION`); one it agreed
        to before a new version is not enough.
        """
        return {"version": UNREAL_LICENSE_VERSION, "url": UNREAL_LICENSE_URL, "accepted": self.agreed_unreal(user_id)}

    def agreed_unreal(self, user_id: str) -> bool:
        """Whether an account's acceptance of the current version of Epic's license is recorded (`license_acceptances`)."""
        return bool(
            self.store.rows(
                "license_acceptances",
                user_id=f"eq.{user_id}",
                license=f"eq.{UNREAL_LICENSE}",
                version=f"eq.{UNREAL_LICENSE_VERSION}",
                select="id",
                limit="1",
            )
        )

    def unreal_license_needed(self, user_id: str) -> None:
        """Refuse a step that needs Epic's license to an account that has not agreed to its current version.

        This is the one check of the license: a publish of an Unreal
        project's game (`request_publish`, `sync_web`) and its shared link
        (`share_game`), each an export of Epic's engine code, ask it before
        anything is built or charged. Starting Unreal does not: the hosted
        engine is used under Moody's own Terms. It holds for every account,
        the team's and those exempt from the plan included, since the license
        is between the person and Epic.

        Raises:
            LicenseNeeded: The account has not agreed to the current version.
        """
        if not self.agreed_unreal(user_id):
            raise LicenseNeeded()

    def accept_unreal_license(self, user: User, version: str) -> dict[str, Any]:
        """Record that the person agreed to Epic's license, of the version their page showed; answers as `unreal_license`.

        Only the person's own request reaches this: no tool of the agent's
        does, so the agent never agrees on their behalf. The version is the
        one the page showed them, and one that is not current is refused, so
        an agreement is never recorded to a text the person did not see. Each
        acceptance is a row the database keeps and the app never changes or
        removes (`license_acceptances`), with when it was made; agreeing again
        to a version already agreed to keeps the first row and records nothing
        more.

        Raises:
            Refused: 409 for a version that is not the current one, which records nothing.
        """
        if version != UNREAL_LICENSE_VERSION:
            raise Refused(409, "Epic's license has changed since this page was loaded. Reload it and read the current one.")
        profile = self.profile(user)
        try:
            self.store.insert(
                "license_acceptances", {"user_id": profile["id"], "license": UNREAL_LICENSE, "version": UNREAL_LICENSE_VERSION}
            )
        except Taken:
            pass
        return self.unreal_license(profile["id"])

    # Where the account came from (`signup_source.py`)

    def source_row(self, user_id: str) -> dict[str, Any] | None:
        """An account's row of `signup_sources`, or `None` where it has none."""
        rows = self.store.rows(signup_source.TABLE, user_id=f"eq.{user_id}", limit="1")
        return rows[0] if rows else None

    def source_asked(self, user_id: str) -> bool:
        """Whether an account answered or skipped how it found Moody (`signup_source.asked`).

        A database without the table says it was, so the page never asks a
        question whose answer it cannot keep.
        """
        try:
            return signup_source.asked(self.source_row(user_id))
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            log.debug("the sign-up source of %s is not read: its migration has not run", user_id)
            return True

    def source_choice(self, answer: Any, detail: Any, skipped: Any) -> dict[str, Any]:
        """The columns an answer or a skip writes, or none where the request carries neither.

        An answer is one of the catalog's ids (`Catalog.signup_sources`), with
        its detail cleaned (`signup_source.plain`); a skip is `skipped: true`,
        and an answer given beside it is the one kept. A detail without an
        answer is left out.

        Raises:
            Refused: 400 for an answer that is not one of the catalog's ids, a detail that is not text, or a skip
                that is not a boolean.
        """
        if answer is not None and (not isinstance(answer, str) or answer not in self.catalog.signup_sources):
            raise Refused(400, f"answer is one of: {', '.join(self.catalog.signup_sources)}.")
        if detail is not None and not isinstance(detail, str):
            raise Refused(400, "detail is text.")
        if skipped is not None and not isinstance(skipped, bool):
            raise Refused(400, "skipped is true or false.")
        answered_at = self.clock().isoformat()
        if answer is not None:
            kept = signup_source.plain(detail, signup_source.DETAIL_MOST)
            return {"answer": answer, "detail": kept, "skipped": False, "answered_at": answered_at}
        if skipped:
            return {"skipped": True, "answered_at": answered_at}
        return {}

    def record_source(self, user: User, arrival: Any = None, answer: Any = None, detail: Any = None, skipped: Any = None) -> dict[str, Any]:
        """`POST /v1/me/source`: keep where the person came from and what they answered, each once; answers `{asked}`.

        The arrival is cleaned (`signup_source.arrival`) and written only
        where the account's row holds none yet, and the answer or skip
        (`source_choice`) only where it holds neither; what the row already
        holds is left as it is without a word. An arrival is kept only where
        its time shows the browser recorded it before the account was made
        (`signup_source.arrival`, against the profile's `created_at`), so an
        account made before the page kept arrivals never records a later
        visit as its first. Each write is filtered on the
        row still lacking what it writes, and a row made at the same moment by
        another request is updated instead (`Taken`), so two requests at once
        keep the first. A database without the table keeps nothing and
        answers asked, as `source_asked` does.

        Raises:
            Refused: 400 for an arrival that is not an object, or an answer, detail, or skip `source_choice` refuses.
        """
        if arrival is not None and not isinstance(arrival, dict):
            raise Refused(400, "arrival is an object.")
        choice = self.source_choice(answer, detail, skipped)
        came: dict[str, str] = {}
        if arrival:
            made = datetime.fromisoformat(str(self.profile(user)["created_at"]))
            came = signup_source.arrival(arrival, signup_source.site_host(self.config.site_url), self.clock(), made)
        try:
            row = self.source_row(user.id)
            if not came and not choice:
                return {"asked": signup_source.asked(row)}
            if row is None:
                try:
                    return {"asked": signup_source.asked(self.store.insert(signup_source.TABLE, {"user_id": user.id, **came, **choice}))}
                except Taken:
                    row = self.source_row(user.id) or {}
            if came and not signup_source.has_arrival(row):
                empty = {column: "is.null" for column in signup_source.ARRIVAL_COLUMNS}
                self.store.update(signup_source.TABLE, came, user_id=f"eq.{user.id}", **empty)
            if choice and not signup_source.asked(row):
                self.store.update(signup_source.TABLE, choice, user_id=f"eq.{user.id}", answer="is.null", skipped="eq.false")
            return {"asked": signup_source.asked(row) or bool(choice)}
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            log.debug("the sign-up source of %s is not kept: its migration has not run", user.id)
            return {"asked": True}

    # The person's own Anthropic key

    def opened_key(self, profile: dict[str, Any]) -> str | None:
        """The Anthropic key a profile's row keeps, unsealed, or nothing where it keeps none or this deployment cannot open it.

        A key sealed under a secret the deployment no longer has opens to
        nothing, so the account is treated as having none: its turns run on
        Moody's key and its page offers to add one, rather than failing on a
        key nobody can read.
        """
        sealed = profile.get("anthropic_key_encrypted")
        if not sealed or not self.config.secret_key:
            return None
        return unseal(self.config.secret_key, sealed, OWN_KEY)

    def own_key(self, user_id: str) -> str | None:
        """The Anthropic key an account brought, unsealed, or nothing: what its Claude requests run on in place of Moody's.

        Every request to an Anthropic model made for the account runs on this
        key, and is billed to it by Anthropic, at Anthropic's own address
        (`agent.loop_settings`, `agent.deployed_providers`); a model of
        another provider still runs on Moody's key for that provider, but a
        ChatGPT plan's on the person's own plan (`chatgpt_token`). A turn
        knows whether its requests ran on the person's own key or plan
        (`agent.Turn.on_own_key`), which its `usage` event says as `own_key`.
        """
        rows = self.store.rows("profiles", id=f"eq.{user_id}", select="anthropic_key_encrypted")
        return self.opened_key(rows[0]) if rows else None

    def set_own_key(self, user: User, key: Any) -> dict[str, Any]:
        """Keep the person's own Anthropic key, once Anthropic accepts it, sealed; and name it by its last four characters.

        The key is checked before anything is written (`key_check`), so a key
        Anthropic refuses never replaces a good one. Each check is a request to
        Anthropic, so an account may try `KEY_TRIES_PER_HOUR` keys an hour,
        accepted or not (`key_tries`), and only text shaped as an Anthropic key
        (`OWN_KEY_FORM`) is sent. It is kept only sealed, under a key of its own
        purpose (`OWN_KEY`), and is in no answer, event, or log line.

        Raises:
            Refused: 503 where the deployment has no secret to seal it with, 429 past the account's tries this hour,
                400 for text that is no key or a key Anthropic refuses, and 502 where Anthropic cannot be asked.
        """
        secret = self.config.secret_key
        if not secret:
            raise Refused(503, "Your own Anthropic key cannot be kept here yet.")
        self.key_tries.take(user.id)
        key = key.strip() if isinstance(key, str) else ""
        if not OWN_KEY_FORM.fullmatch(key):
            raise Refused(400, "That is not an Anthropic API key. It starts with sk-ant-.")
        try:
            accepted = self.key_check(key)
        except KeyUnchecked as error:
            raise Refused(502, "Anthropic could not be reached to check that key. Try again in a minute.") from error
        if not accepted:
            raise Refused(400, "Anthropic did not accept that key.")
        self.me(user)
        hint = key[-4:]
        self.store.update(
            "profiles", {"anthropic_key_encrypted": seal(secret, key, OWN_KEY), "anthropic_key_hint": hint}, id=f"eq.{user.id}"
        )
        return {"own_key": {"hint": hint}}

    def remove_own_key(self, user: User) -> None:
        """Forget the person's own Anthropic key, so their Claude requests run on Moody's key again."""
        self.store.update("profiles", {"anthropic_key_encrypted": None, "anthropic_key_hint": None}, id=f"eq.{user.id}")

    # The person's own ChatGPT plan (`chatgpt_plan.py`)

    def chatgpt_offered(self, profile: dict[str, Any]) -> bool:
        """Whether an account may connect its own ChatGPT plan, and have a plan it connected used.

        One person's plan serves only that person, and for now only accounts
        the operator names may connect one: a team address
        (`on_team`), or an account an operator marked
        (`chatgpt_plan` on its profile); and only on a deployment with a
        secret to seal the tokens with. It is asked as a plan is connected and
        every time it would be used, so an account that leaves the team or
        loses its mark stops using a plan it kept.
        """
        return bool(self.config.secret_key) and (self.on_team(profile) or bool(profile.get("chatgpt_plan")))

    def chatgpt_connection(self, user_id: str) -> dict[str, Any] | None:
        """An account's row of `chatgpt_connections`, which holds a sign-in under way or a plan it connected, if any."""
        rows = self.store.rows("chatgpt_connections", user_id=f"eq.{user_id}")
        return rows[0] if rows else None

    def chatgpt_tokens(self, row: dict[str, Any] | None) -> dict[str, str] | None:
        """A connection's tokens, unsealed (`access`, `refresh`, `id`), or nothing where it keeps none this deployment opens."""
        sealed = (row or {}).get("credentials_encrypted")
        opened = unseal(self.config.secret_key, sealed, CHATGPT_TOKENS) if sealed and self.config.secret_key else None
        return json.loads(opened) if opened else None

    def chatgpt_status(self, profile: dict[str, Any]) -> dict[str, Any]:
        """The plan's connection as the page shows it: `{offered, connected, email}`, the email being the ChatGPT account's.

        Only an offered account's row is read, so every other account's `me`
        costs nothing more.
        """
        offered = self.chatgpt_offered(profile)
        row = self.chatgpt_connection(profile["id"]) if offered else None
        connected = self.chatgpt_tokens(row) is not None
        return {"offered": offered, "connected": connected, "email": row.get("email") if row and connected else None}

    def chatgpt_profile(self, user_id: str) -> dict[str, Any]:
        """What of an account `chatgpt_offered` reads, for a caller that holds only its id; `{}` for none."""
        rows = self.store.rows("profiles", id=f"eq.{user_id}", select="id,email,chatgpt_plan")
        return rows[0] if rows else {}

    def chatgpt_sign_in(self, user: User) -> dict[str, Any]:
        """Begin a sign-in with ChatGPT for the person's plan, and answer OpenAI's address for it as `{url}`.

        The row's host id is made once and kept across sign-ins. A sign-in
        under way is an `chatgpt_plan.Attempt` kept sealed on the row, in
        place of any earlier one, until it is finished (`chatgpt_finish`). A
        first sign-in registers a client under the catalog's brand; a row that
        already has the client OpenAI issued signs in as it, with the ID token
        and email it kept as hints where its credentials still open, and asks
        OpenAI to show its consent screen again where the last grant lacked
        plan usage, which a returning sign-in otherwise never shows. Each
        begun sign-in counts against the account's `CHATGPT_SIGN_INS_PER_HOUR`.

        Raises:
            Refused: 404 where the account is not offered a plan (`chatgpt_offered`), 429 past its sign-ins this hour.
        """
        profile = self.profile(user)
        if not self.chatgpt_offered(profile):
            raise Refused(404, CHATGPT_NOT_OFFERED)
        self.chatgpt_tries.take(user.id)
        row = self.chatgpt_connection(user.id)
        attempt = chatgpt_plan.begin(row["host_id"] if row else chatgpt_plan.new_host_id(), self.chatgpt_clock())
        sealed = seal(self.config.secret_key, attempt.to_json(), CHATGPT_ATTEMPT)
        if row is None:
            try:
                self.store.insert("chatgpt_connections", {"user_id": user.id, "host_id": attempt.host_id, "attempt_encrypted": sealed})
            except Taken:
                # Begun at the same moment by another request: sign in for the row it made, under its host id
                row = self.chatgpt_connection(user.id)
                if row is None:
                    raise
        if row is not None:
            attempt = replace(attempt, host_id=row["host_id"])
            sealed = seal(self.config.secret_key, attempt.to_json(), CHATGPT_ATTEMPT)
            self.store.update("chatgpt_connections", {"attempt_encrypted": sealed, "updated_at": now()}, user_id=f"eq.{user.id}")
        client_id = row.get("client_id") if row else None
        tokens = self.chatgpt_tokens(row) or {}
        url = chatgpt_plan.authorize_url(
            self.chatgpt.authorize_url,
            attempt,
            self.brand(),
            client_id,
            tokens.get("id") or None,
            (row or {}).get("email") if tokens else None,
            consent=bool(client_id) and row.get("scope") is not None and not chatgpt_plan.granted(row.get("scope") or ""),
        )
        return {"url": url}

    def chatgpt_finish(self, user: User, pasted: str) -> dict[str, Any]:
        """Finish the sign-in under way with the address the person pasted from their browser; answer `{chatgpt: status}`.

        The address is taken only as the answer to the attempt kept sealed on
        the row, within `chatgpt_plan.SIGN_IN_SECONDS` of its start
        (`chatgpt_plan.returned`). Its code is exchanged with the attempt's
        verifier, and the grant must hold plan usage (`chatgpt_plan.granted`):
        one that does not stores no credentials, keeping only the issued
        client and the scope, so the next sign-in asks OpenAI for consent
        again. The ID token is checked against OpenAI's keys, read afresh once
        where it names one they lack. While the row holds a live connection
        (credentials that open), a sign-in of another ChatGPT account than its
        own is refused, so a connection never changes hands unseen; a row
        whose grant was cleared, or that never connected, takes whichever
        account signs in. Then the tokens are kept sealed, at the next version and with
        no lease or attempt left, and the plan's models are listed into the
        row; a list that cannot be read leaves the connection made and its
        models empty until the next listing reads them. A grant refused after
        the exchange is revoked at OpenAI where it can be.

        Raises:
            Refused: 404 where the account is not offered a plan; 400 where no sign-in is under way or it is too old,
                or for what `chatgpt_plan.Rejected` refuses at its status; 409 for a grant without plan usage, another
                ChatGPT account, or a grant OpenAI no longer takes; 502 where OpenAI could not be asked.
        """
        profile = self.profile(user)
        if not self.chatgpt_offered(profile):
            raise Refused(404, CHATGPT_NOT_OFFERED)
        row = self.chatgpt_connection(user.id)
        sealed = (row or {}).get("attempt_encrypted")
        opened = unseal(self.config.secret_key, sealed, CHATGPT_ATTEMPT) if sealed else None
        attempt = chatgpt_plan.Attempt.from_json(opened) if opened else None
        moment = self.chatgpt_clock()
        if row is None or attempt is None or moment - attempt.started > chatgpt_plan.SIGN_IN_SECONDS:
            raise Refused(400, CHATGPT_START_AGAIN)
        try:
            code, client_id = chatgpt_plan.returned(attempt, pasted, row.get("client_id"), moment)
            tokens = self.chatgpt.exchange(client_id, code, attempt.verifier)
        except PlanError as error:
            raise self.plan_refusal(error) from None
        if not chatgpt_plan.granted(tokens.scope):
            self.forget_grant(client_id, tokens.refresh_token)
            self.store.update(
                "chatgpt_connections",
                {"client_id": client_id, "scope": tokens.scope, "attempt_encrypted": None, "updated_at": now()},
                user_id=f"eq.{user.id}",
            )
            raise Refused(
                409, "Your ChatGPT account did not allow its plan to be used here. Sign in again and allow it."
            )
        try:
            try:
                who = chatgpt_plan.identity(tokens.id_token, self.chatgpt.keys(), client_id, attempt.nonce, moment)
            except chatgpt_plan.UnknownKey:
                who = chatgpt_plan.identity(tokens.id_token, self.chatgpt.keys(fresh=True), client_id, attempt.nonce, moment)
        except PlanError as error:
            self.forget_grant(client_id, tokens.refresh_token)
            raise self.plan_refusal(error) from None
        if self.chatgpt_tokens(row) is not None and who.subject != row.get("subject"):
            self.forget_grant(client_id, tokens.refresh_token)
            raise Refused(
                409, "That is a different ChatGPT account from the one connected here. Disconnect it first to connect another."
            )
        self.store.update(
            "chatgpt_connections",
            {
                **self.sealed_plan_tokens(tokens.access_token, tokens.refresh_token, tokens.id_token, tokens.expires_in),
                "scope": tokens.scope,
                "subject": who.subject,
                "email": who.email,
                "client_id": client_id,
                "version": int(row["version"]) + 1,
                "refreshing_until": None,
                "attempt_encrypted": None,
            },
            user_id=f"eq.{user.id}",
        )
        self.list_plan_models(user.id, tokens.access_token)
        return {"chatgpt": self.chatgpt_status(profile)}

    @staticmethod
    def plan_refusal(error: PlanError) -> Refused:
        """What the person is told of a failure on OpenAI's side, in its own words, at the status its kind gives."""
        if isinstance(error, chatgpt_plan.Rejected):
            return Refused(error.status, error.message)
        return Refused(409 if isinstance(error, chatgpt_plan.Unusable) else 502, error.message)

    def forget_grant(self, client_id: str, refresh_token: str) -> None:
        """Revoke at OpenAI a grant Moody will not keep, where OpenAI can be asked; one it cannot be is left to expire."""
        if not refresh_token:
            return
        try:
            self.chatgpt.revoke(client_id, refresh_token)
        except PlanError:
            log.warning("a ChatGPT grant that was not kept could not be revoked at OpenAI")

    def sealed_plan_tokens(self, access: str, refresh: str, id_token: str, expires_in: int) -> dict[str, Any]:
        """A token set as a connection's row keeps it: sealed together, with when the access token expires."""
        expires = datetime.fromtimestamp(self.chatgpt_clock() + expires_in, timezone.utc)
        return {
            "credentials_encrypted": seal(
                self.config.secret_key, json.dumps({"access": access, "refresh": refresh, "id": id_token}), CHATGPT_TOKENS
            ),
            "access_expires_at": expires.isoformat(),
            "updated_at": now(),
        }

    def list_plan_models(self, user_id: str, access_token: str) -> None:
        """Read the plan's models into its connection's row; a list that cannot be read leaves the copy it had."""
        try:
            listed = self.chatgpt.models(access_token)
        except PlanError as error:
            log.info("the ChatGPT plan's models of account %s could not be listed: %s", user_id, error.message)
            return
        self.store.update(
            "chatgpt_connections",
            {
                "models": [
                    {"slug": one.slug, "label": one.label, "context": one.context, "images": one.images, "efforts": list(one.efforts)}
                    for one in listed
                ],
                "models_at": now(),
            },
            user_id=f"eq.{user_id}",
        )

    def chatgpt_disconnect(self, user: User) -> None:
        """Forget the person's ChatGPT plan: revoke its refresh token at OpenAI, then delete the connection.

        Where OpenAI cannot be reached the row is kept and the disconnect is
        refused, so the person tries again and a grant is never left live
        without their knowing. A row with no credentials, a sign-in begun or
        a grant already cleared, is simply deleted. An account no longer
        offered the plan may still disconnect it.

        Raises:
            Refused: 502 where OpenAI could not be asked to revoke the grant.
        """
        row = self.chatgpt_connection(user.id)
        tokens = self.chatgpt_tokens(row)
        if row is not None and tokens is not None and tokens.get("refresh") and row.get("client_id"):
            try:
                self.chatgpt.revoke(row["client_id"], tokens["refresh"])
            except PlanError as error:
                raise Refused(502, error.message) from None
        self.store.delete("chatgpt_connections", user_id=f"eq.{user.id}")

    def chatgpt_token(self, user_id: str) -> str:
        """An access token of the account's ChatGPT plan good for the next request, refreshed first where it is near expiry.

        A turn's worker calls this before every request to a plan's model,
        and several processes may call it at once for one account. OpenAI's
        refresh tokens rotate: each refresh answers a replacement and retires
        the token it used, so two refreshes racing on one token lose the
        grant. So one caller refreshes a token set and the rest wait for it:

        - The row is read. An account not offered the plan (`chatgpt_offered`),
          or with no credentials that open, has none to use.
        - An access token with more than `CHATGPT_MARGIN_SECONDS` left is
          answered as it is.
        - Otherwise the caller claims the lease of a refresh of the row's
          token set, by its `version`, on the database's clock
          (`moody_chatgpt_claim`), for `CHATGPT_LEASE_SECONDS`. The claimer
          refreshes, stores the new set at the next version under a filter on
          the version it read, so it never overwrites a newer set, clears the
          lease, and answers the new token. A refresh that names no new
          refresh token, ID token, or scope keeps the ones stored.
        - A caller that does not get the lease waits `CHATGPT_LOOK_SECONDS`
          and reads the row again, since another is refreshing, until the
          token it reads is fresh, the lease runs out and it claims it
          itself, or `CHATGPT_WAIT_SECONDS` have passed.
        - A refresh OpenAI refuses as unusable is read against the row once
          more: where its version moved, another caller won a race this one
          lost (its lease ran out mid-refresh), so it goes round again; else
          the grant is dead, and its credentials are cleared while the issued
          client and the host id are kept, so the next sign-in is a
          returning one, unless OpenAI no longer knows the client
          (`Unusable.client_gone`), whose id is then cleared too so the next
          sign-in registers anew. A refresh OpenAI could not be asked for releases the
          lease, so the next caller tries at once.

        No token is in an exception's message or a log line. `chatgpt_clock`
        and `chatgpt_sleep` are the clock and the wait, which a test moves.

        Raises:
            chatgpt_plan.Unusable: The account is not offered the plan, has none connected, or OpenAI no longer takes
                its grant: the person signs in again.
            chatgpt_plan.Unreachable: OpenAI could not be asked, or another caller's refresh did not end in time.
        """
        deadline = self.chatgpt_clock() + CHATGPT_WAIT_SECONDS
        while True:
            row = self.chatgpt_connection(user_id) if self.chatgpt_offered(self.chatgpt_profile(user_id)) else None
            tokens = self.chatgpt_tokens(row)
            if row is None or tokens is None:
                raise chatgpt_plan.Unusable("Your ChatGPT plan is not connected. Connect it again in Settings.")
            expires = row.get("access_expires_at")
            if expires and datetime.fromisoformat(expires).timestamp() - self.chatgpt_clock() > CHATGPT_MARGIN_SECONDS:
                return tokens["access"]
            version = int(row["version"])
            if self.store.rpc("moody_chatgpt_claim", p_user=user_id, p_version=version, p_seconds=CHATGPT_LEASE_SECONDS):
                renewed = self.refresh_plan(user_id, row, tokens)
                if renewed is not None:
                    return renewed
                continue
            if self.chatgpt_clock() >= deadline:
                raise chatgpt_plan.Unreachable("Your ChatGPT plan's sign-in could not be renewed in time. Try again in a moment.")
            self.chatgpt_sleep(CHATGPT_LOOK_SECONDS)

    def refresh_plan(self, user_id: str, row: dict[str, Any], tokens: dict[str, str]) -> str | None:
        """Refresh a token set whose lease this caller holds (`chatgpt_token`); the new access token, or nothing to go round.

        Nothing is answered where another caller's set took this one's place
        meanwhile: the version moved under a refusal, or the store found no
        row at the version read.

        A grant OpenAI no longer takes has its credentials cleared, and its
        client id as well where OpenAI no longer knows the client
        (`Unusable.client_gone`), the host id kept either way.

        Raises:
            chatgpt_plan.Unusable: OpenAI no longer takes the grant, whose credentials are cleared.
            chatgpt_plan.Unreachable: OpenAI could not be asked; the lease is released.
        """
        version = int(row["version"])
        at_version = {"user_id": f"eq.{user_id}", "version": f"eq.{version}"}
        try:
            fresh = self.chatgpt.refresh(row["client_id"], tokens["refresh"])
        except chatgpt_plan.Unusable as error:
            again = self.chatgpt_connection(user_id)
            if again is not None and int(again["version"]) != version:
                return None
            cleared = {"credentials_encrypted": None, "access_expires_at": None, "refreshing_until": None, "updated_at": now()}
            self.store.update(
                "chatgpt_connections", {**cleared, **({"client_id": None} if error.client_gone else {})}, **at_version
            )
            raise
        except chatgpt_plan.Unreachable:
            self.store.update("chatgpt_connections", {"refreshing_until": None}, **at_version)
            raise
        stored = self.store.update(
            "chatgpt_connections",
            {
                **self.sealed_plan_tokens(
                    fresh.access_token, fresh.refresh_token or tokens["refresh"], fresh.id_token or tokens.get("id", ""), fresh.expires_in
                ),
                "scope": fresh.scope or row.get("scope"),
                "version": version + 1,
                "refreshing_until": None,
            },
            **at_version,
        )
        return fresh.access_token if stored else None

    def plan_connection(self, user_id: str) -> dict[str, Any] | None:
        """An account's connection where it is offered the plan and its credentials open, else nothing."""
        if not self.chatgpt_offered(self.chatgpt_profile(user_id)):
            return None
        row = self.chatgpt_connection(user_id)
        return row if self.chatgpt_tokens(row) is not None else None

    @staticmethod
    def listed_models(row: dict[str, Any]) -> dict[str, Model]:
        """The models a connection's last listing kept, by Moody id (`models.planned`); an entry not shaped as one is passed over."""
        found: dict[str, Model] = {}
        for entry in row.get("models") or []:
            try:
                model = planned(
                    chatgpt_plan.Listed(
                        str(entry["slug"]), str(entry.get("label") or ""), int(entry.get("context") or 0),
                        entry.get("images"), tuple(entry.get("efforts") or ()),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue
            found[model.id] = model
        return found

    def plan_models(self, user_id: str) -> dict[str, Model]:
        """The account's ChatGPT plan's models by Moody id, from its connection's last listing; none where it is not offered or connected.

        A caller looks up only an id of the plan's form here
        (`models.planned_id`), so an account that never chose one pays no
        read for it.
        """
        row = self.plan_connection(user_id)
        return self.listed_models(row) if row is not None else {}

    def fresh_plan_models(self, user_id: str) -> dict[str, Model]:
        """The account's plan's models as `plan_models` gives them, listed afresh first where the copy is over an hour old.

        The listing is best effort: a token or a list that cannot be had
        keeps the copy, and the page is never failed for it.
        """
        row = self.plan_connection(user_id)
        if row is None:
            return {}
        listed_at = row.get("models_at")
        if listed_at and datetime.now(timezone.utc) - datetime.fromisoformat(listed_at) < timedelta(seconds=CHATGPT_MODELS_SECONDS):
            return self.listed_models(row)
        try:
            token = self.chatgpt_token(user_id)
        except PlanError:
            return self.listed_models(row)
        self.list_plan_models(user_id, token)
        return self.plan_models(user_id)

    # The account's secrets (`account_secrets.py`)

    @staticmethod
    def secret_view(row: dict[str, Any]) -> dict[str, Any]:
        """A secret as the page sees it: its name and when it was last set, never its value."""
        return {"name": row["name"], "updated_at": row["updated_at"]}

    def secret_rows(self, user_id: str) -> list[dict[str, Any]]:
        """The rows of an account's secrets, by name."""
        return self.store.rows("account_secrets", user_id=f"eq.{user_id}", order="name.asc")

    def secrets(self, user: User) -> list[dict[str, Any]]:
        """The account's secrets by name (`secret_view`)."""
        return [self.secret_view(row) for row in self.secret_rows(user.id)]

    def set_secret(self, user: User, name: str, value: str) -> dict[str, Any]:
        """Keep a secret of the account under a name, sealed, in place of any it kept under that name.

        The value is sealed for its own purpose (`account_secrets.PURPOSE`)
        and is in no answer, event, or log line; the next command or request
        of any of the account's agents uses what is kept now.

        Raises:
            Refused: 422 for a name or a value a secret cannot have (`account_secrets.name_problem`,
                `value_problem`); 409 for a name the platform keeps for itself (`account_secrets.reserved`), or a
                new name past `account_secrets.SECRETS_MOST`; 503 where the deployment has no secret to seal with.
        """
        secret = self.config.secret_key
        if not secret:
            raise Refused(503, "Secrets cannot be kept here yet.")
        problem = account_secrets.name_problem(name) or account_secrets.value_problem(value)
        if problem is not None:
            raise Refused(422, problem)
        if account_secrets.reserved(name):
            raise Refused(409, f"{name} is a name Moody sets on machines itself. Choose another name.")
        self.me(user)
        sealed = seal(secret, value, account_secrets.PURPOSE)
        if not self.store.rows("account_secrets", user_id=f"eq.{user.id}", name=f"eq.{name}", select="id"):
            if len(self.secret_rows(user.id)) >= account_secrets.SECRETS_MOST:
                raise Refused(409, f"An account keeps up to {account_secrets.SECRETS_MOST} secrets. Delete one first.")
            try:
                return self.secret_view(
                    self.store.insert("account_secrets", {"user_id": user.id, "name": name, "value_encrypted": sealed})
                )
            except Taken:
                # Set at the same moment by another request: this one replaces it, as it would have a moment later
                pass
        changed = self.store.update(
            "account_secrets",
            {"value_encrypted": sealed, "updated_at": now()},
            user_id=f"eq.{user.id}",
            name=f"eq.{name}",
        )
        return self.secret_view(changed[0])

    def remove_secret(self, user: User, name: str) -> None:
        """Delete one of the account's secrets, so no later command or request of its agents has it; none such is no error.

        Raises:
            Refused: 422 for a name no secret can have.
        """
        problem = account_secrets.name_problem(name)
        if problem is not None:
            raise Refused(422, problem)
        self.store.delete("account_secrets", user_id=f"eq.{user.id}", name=f"eq.{name}")

    def secret_values(self, user_id: str) -> dict[str, str]:
        """The account's secrets unsealed, by name, as its agent's commands and requests use them, read afresh.

        A value sealed under a secret the deployment no longer has opens to
        nothing and is left out, as a kept key that cannot be opened is
        (`opened_key`).
        """
        secret = self.config.secret_key
        if not secret:
            return {}
        opened = {}
        for row in self.store.rows("account_secrets", user_id=f"eq.{user_id}", select="name,value_encrypted"):
            value = unseal(secret, row["value_encrypted"], account_secrets.PURPOSE)
            if value is not None:
                opened[row["name"]] = value
        return opened

    # The account's memory (`memory.py`)

    @staticmethod
    def unmigrated(error: httpx.HTTPStatusError) -> bool:
        """Whether the Data API refused a request for naming a table, a column, or a function the database lacks yet."""
        try:
            code = error.response.json().get("code")
        except ValueError:
            return False
        return code in ("PGRST200", "PGRST202", "PGRST204", "PGRST205", "42703", "42P01", "42883")

    @contextmanager
    def memory_write(self) -> Iterator[None]:
        """Turn a write the database cannot take for lack of the memory migration into the 503 that asks for it."""
        try:
            yield
        except httpx.HTTPStatusError as error:
            if self.unmigrated(error):
                raise Refused(503, memory.NOT_MIGRATED) from error
            raise

    def memory_view(self, row: dict[str, Any], names: dict[str, str] | None = None) -> dict[str, Any]:
        """A memory as the page sees it, with its topic and the sessions it came from, by id and name.

        `project` is the session it was written in, while that lasts.
        `sessions` are those a learned note was learned from
        (`memory.learned_from`), and none for any other note. `names` holds the account's
        projects' names by id, read once for a list; without it the one
        project is read.
        """
        project_id = row.get("project_id")
        project = None
        if project_id:
            if names is None:
                found = self.store.rows("projects", id=f"eq.{project_id}", select="id,name")
                names = {one["id"]: one["name"] for one in found}
            if project_id in names:
                project = {"id": project_id, "name": names[project_id]}
        sources = memory.learned_from(row) if row["origin"] == "learned" else []
        learned_in = [{"id": one, "name": (names or {})[one]} for one in sources if one in (names or {})]
        return {
            "id": row["id"], "kind": row["kind"], "text": row["text"], "origin": row["origin"],
            "topic": row.get("topic") or "", "sessions": learned_in, "project": project,
            "created_at": row["created_at"], "updated_at": row["updated_at"],
        }

    @staticmethod
    def skill_summary(row: dict[str, Any]) -> dict[str, Any]:
        """An account skill as a list shows it: everything but its body."""
        return {
            "name": row["name"], "description": row["description"], "enabled": row["enabled"], "origin": row["origin"],
            "updated_at": row["updated_at"],
        }

    def memory_rows(self, user_id: str) -> list[dict[str, Any]]:
        """An account's memories, newest first, each with the sessions it was learned from (`memory_sources`).

        A database from before learning has no such table, and answers the
        memories alone.
        """
        query = {"user_id": f"eq.{user_id}", "order": "updated_at.desc"}
        try:
            return self.store.rows("account_memories", **query, select="*,memory_sources(project_id,seen_at)")
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            return self.store.rows("account_memories", **query)

    def session_names(self, user_id: str) -> dict[str, str]:
        """The names of an account's projects by id."""
        return {one["id"]: one["name"] for one in self.store.every("projects", user_id=f"eq.{user_id}", select="id,name")}

    def memory_list(self, user_id: str) -> list[dict[str, Any]]:
        """An account's memories as the page sees them (`memory_view`), newest first, its projects' names read once."""
        rows = self.memory_rows(user_id)
        named = any(row.get("project_id") or row.get("memory_sources") for row in rows)
        names = self.session_names(user_id) if named else {}
        return [self.memory_view(row, names) for row in rows]

    def skill_rows(self, user_id: str) -> list[dict[str, Any]]:
        """An account's skills, by name."""
        return self.store.rows("account_skills", user_id=f"eq.{user_id}", order="name.asc")

    def memory_profile(self, user: User) -> dict[str, Any]:
        """The account's switch and preferences, from its profile; on, with none, where the migration has not run."""
        self.me(user)
        row = self.store.rows("profiles", id=f"eq.{user.id}")[0]
        return {"on": row.get("memory_on", True) is not False, "preferences": row.get("preferences") or ""}

    def account_memory(self, user: User) -> dict[str, Any]:
        """`GET /v1/memory`: the switch, the preferences, the memories, the skills, the bounds, and whether it is migrated.

        A database without the memory's tables answers nothing kept and
        `migrated: false`, which the page shows as memory not available yet.
        """
        kept = self.memory_profile(user)
        try:
            memories, skills = self.memory_list(user.id), [self.skill_summary(row) for row in self.skill_rows(user.id)]
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            log.warning("the memory of %s could not be read: its migration has not run", user.id)
            return {**kept, "memories": [], "skills": [], "limits": dict(memory.LIMITS), "migrated": False}
        return {**kept, "memories": memories, "skills": skills, "limits": dict(memory.LIMITS), "migrated": True}

    def skip_learning(self, user_id: str, project_id: str | None = None) -> None:
        """Leave unread what was written in a session so far, or in every one of the account's (`moody_skip_learning`).

        Turning memory on again calls it first, so nothing written while it
        was off is learned. A database from before learning has nothing to skip.
        """
        try:
            self.store.rpc("moody_skip_learning", p_user=user_id, p_project=project_id)
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise

    def set_memory_settings(self, user: User, on: Any = None, preferences: Any = None) -> dict[str, Any]:
        """`PUT /v1/memory/settings`: turn the account's memory on or off, or replace its preferences; either left out stays.

        Turning it on first leaves what was written while it was off unread
        (`skip_learning`).

        Raises:
            Refused: 400 for a switch that is not a boolean, or preferences that are not text, too long, or hold a
                secret; 503 where the migration has not run.
        """
        changes: dict[str, Any] = {}
        if on is not None:
            if not isinstance(on, bool):
                raise Refused(400, "Memory is on or off: true or false.")
            changes["memory_on"] = on
        if preferences is not None:
            if not isinstance(preferences, str):
                raise Refused(400, "Preferences are text.")
            text = preferences.strip()
            problem = memory.preferences_problem(text)
            if problem is not None:
                raise Refused(400, problem)
            changes["preferences"] = text
        profile = self.profile(user)
        if changes:
            with self.memory_write():
                if changes.get("memory_on") and profile.get("memory_on") is False:
                    self.skip_learning(user.id)
                self.store.update("profiles", changes, id=f"eq.{user.id}")
        return self.memory_profile(user)

    def save_memory(
        self, user: User, kind: Any, text: Any, origin: str, project_id: str | None = None, memory_id: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None, bool]:
        """Keep a memory of the account, or change its own of `memory_id`: the note as kept, what a change replaced, and
        whether a new note's text was one the account already kept.

        The text is kept on one line (`memory.clean_text`). The database holds
        the cap and the account's ownership of the note and of the project
        (`moody_save_memory`), and a project that is not the account's is
        not recorded. An account saving its first note has its profile made
        first (`profile`), as every route of the account does. A new note
        whose text the account already keeps, compared as `memory.same_text`
        compares it and whatever its kind, adds no row: the database answers
        the note it keeps, under the same lock that holds the cap, so a
        proposal accepted from two pages at once, or a save the agent
        repeats, keeps one note. One that was only learned takes `origin`
        with it, so what is said outright no longer goes with the sessions
        it was learned from.

        Raises:
            Refused: 400 for a kind or a text a memory cannot have, a secret among them (`memory.memory_problem`);
                404 for a note that is not the account's; 409 at the cap; 503 where the migration has not run.
        """
        if not isinstance(kind, str) or not isinstance(text, str):
            raise Refused(400, "A memory has a kind and a text.")
        cleaned = memory.clean_text(text)
        problem = memory.memory_problem(kind, cleaned)
        if problem is not None:
            raise Refused(400, problem)
        if memory_id is not None and not is_id(memory_id):
            raise Refused(404, "No such memory.")
        self.profile(user)
        with self.memory_write():
            saved = self.store.rpc(
                "moody_save_memory", p_user=user.id, p_id=memory_id, p_kind=kind, p_text=cleaned, p_origin=origin,
                p_project=project_id,
            )
        return self.memory_view(saved["memory"]), saved.get("previous"), saved.get("existing") is True

    def memory_row(self, user: User, memory_id: str) -> dict[str, Any]:
        """The account's own memory of that id.

        Raises:
            Refused: 404 where it has none, which another account's note is to it; 503 where the migration has not run.
        """
        with self.memory_write():
            rows = self.store.rows("account_memories", id=f"eq.{memory_id}", user_id=f"eq.{user.id}") if is_id(memory_id) else []
        if not rows:
            raise Refused(404, "No such memory.")
        return rows[0]

    def change_memory(
        self, user: User, memory_id: str, kind: Any = None, text: Any = None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None, bool]:
        """`PATCH /v1/memory/items/{id}`: a memory's kind or text changed, either left out kept; as `save_memory` answers.

        A note keeps its origin, except a learned one, which becomes the
        person's: the learner no longer changes it, and it outlives the
        sessions it was learned from.
        """
        row = self.memory_row(user, memory_id)
        origin = "person" if row["origin"] == "learned" else row["origin"]
        return self.save_memory(
            user, row["kind"] if kind is None else kind, row["text"] if text is None else text, origin, memory_id=row["id"]
        )

    def forget_memory(self, user: User, memory_id: str) -> dict[str, Any]:
        """Delete one of the account's memories and answer it as it was, which an undo puts back.

        Raises:
            Refused: 404 for a note that is not the account's; 503 where the migration has not run.
        """
        row = self.memory_row(user, memory_id)
        with self.memory_write():
            self.store.delete("account_memories", id=f"eq.{row['id']}", user_id=f"eq.{user.id}")
        return row

    def forget_memories(self, user: User) -> None:
        """`DELETE /v1/memory/items`: delete every memory of the account; its preferences and skills stay.

        The ideas and the sessions' lines go with them, and what was already
        written is not learned again (`moody_forget_memories`).
        """
        with self.memory_write():
            try:
                self.store.rpc("moody_forget_memories", p_user=user.id)
            except httpx.HTTPStatusError as error:
                if not self.unmigrated(error):
                    raise
                self.store.delete("account_memories", user_id=f"eq.{user.id}")

    @staticmethod
    def skill_view(row: dict[str, Any]) -> dict[str, Any]:
        """An account skill whole, its body with it."""
        return {**Sessions.skill_summary(row), "body": row["body"]}

    def account_skill(self, user: User, name: str) -> dict[str, Any]:
        """`GET /v1/memory/skills/{name}`: the account's skill of that name, whole.

        Raises:
            Refused: 404 where it has none; 503 where the migration has not run.
        """
        with self.memory_write():
            rows = self.store.rows("account_skills", user_id=f"eq.{user.id}", name=f"eq.{name}") if memory.SKILL_NAME.match(name) else []
        if not rows:
            raise Refused(404, "No such skill.")
        return self.skill_view(rows[0])

    def save_account_skill(
        self, user: User, name: str, description: Any, body: Any, enabled: Any, origin: str, deployed: Collection[str],
    ) -> dict[str, Any]:
        """Keep a skill of the account by its name, in place of any it kept under that name, and answer it whole.

        `deployed` are the names of the skills the deployment offers, which
        no skill of an account may take: a loop keys the skills it offers by
        name. `enabled` left out keeps a skill's switch, and turns a new one on.

        Raises:
            Refused: 400 for a name, a description, or a body a skill cannot have, a secret among them
                (`memory.skill_problem`), or a switch that is not a boolean; 409 for a deployed skill's name or a new
                one past the cap; 503 where the migration has not run.
        """
        if enabled is not None and not isinstance(enabled, bool):
            raise Refused(400, "A skill is enabled or not: true or false.")
        description, body = self.skill_parts(name, description, body, deployed)
        self.me(user)
        with self.memory_write():
            saved = self.store.rpc(
                "moody_save_skill", p_user=user.id, p_name=name, p_description=description, p_body=body, p_enabled=enabled,
                p_origin=origin,
            )
        return self.skill_view(saved)

    @staticmethod
    def given_origin(origin: Any) -> str:
        """Who wrote a note or a skill a route keeps: `agent` where the person accepts the agent's proposal, else `person`.

        Raises:
            Refused: 400 for any origin but `agent` or none.
        """
        if origin is None:
            return "person"
        if origin == "agent":
            return "agent"
        raise Refused(400, "A note or a skill the person keeps is theirs, or the agent's they accepted: origin is agent or left out.")

    @staticmethod
    def skill_parts(name: str, description: Any, body: Any, deployed: Collection[str]) -> tuple[str, str]:
        """A skill's description and body as kept: the description on one line, the body trimmed.

        Raises:
            Refused: 400 for a name, a description, or a body a skill cannot have, a secret among them
                (`memory.skill_problem`); 409 for a deployed skill's name.
        """
        if not isinstance(description, str) or not isinstance(body, str):
            raise Refused(400, "A skill has a description and a body.")
        description, body = " ".join(description.split()), body.strip()
        problem = memory.skill_problem(name, description, body)
        if problem is not None:
            raise Refused(400, problem)
        if name in deployed:
            raise Refused(409, f"{name} is the name of one of Moody's own skills. Choose another name.")
        return description, body

    def person_said(self, project_id: str, text: str) -> bool:
        """Whether a note is the person's own words, typed in this project (`memory.their_words`).

        Only what they typed counts. Left out are a message that locked in a
        card, whose words the card gave, the turn a linked repository opens,
        the turn a scheduled task opens,
        and the messages a turn joins together, each of which has an event of
        its own. So is a note found in an answer the agent offered for a tap,
        in a question or a message from its away work: the page sends a
        tapped answer as an ordinary message, or picks it by itself, and its
        words are the agent's.
        """
        rows = self.store.every(
            "project_events", project_id=f"eq.{project_id}", kind=f"in.(user_message,ask,{away.EVENT})", order="id.desc"
        )
        offered = [
            words
            for row in rows if row["kind"] != "user_message"
            for option in row["data"].get("options") or []
            for words in (option.values() if isinstance(option, dict) else [option])
        ]
        if any(isinstance(words, str) and memory.their_words(text, words) for words in offered):
            return False
        typed = (row["data"] for row in rows if row["kind"] == "user_message")
        return any(
            memory.their_words(text, data["text"])
            for data in typed if isinstance(data.get("text"), str) and not data.keys() & {"ui", "linked", "messages", "scheduled", "from"}
        )

    def skill_proposal(self, user: User, name: str, description: Any, body: Any, deployed: Collection[str]) -> dict[str, Any]:
        """What `skill_save` offers the person to accept: the skill whole, and whether it replaces one of theirs.

        It is held to everything `save_account_skill` would hold the save to
        (`skill_parts`, and the account's cap for a new name), so nothing is
        offered that accepting could not keep. The answer is the
        `skill_proposed` event's data past its action.

        Raises:
            Refused: as `skill_parts` does; 409 for a new skill past the cap; 503 where the migration has not run.
        """
        description, body = self.skill_parts(name, description, body, deployed)
        with self.memory_write():
            kept = self.skill_rows(user.id)
        replaces = any(row["name"] == name for row in kept)
        if not replaces and len(kept) >= memory.SKILLS_MOST:
            raise Refused(*Store.REFUSALS["skill_cap"])
        return {"name": name, "description": description, "body": body, "replaces": replaces}

    def kept_note(self, user: User, text: str) -> dict[str, Any] | None:
        """The account's note whose text is this one, compared as the save compares it, or none.

        Raises:
            Refused: 503 where the migration has not run.
        """
        wanted = memory.same_text(text)
        with self.memory_write():
            return next((row for row in self.memory_rows(user.id) if memory.same_text(row["text"]) == wanted), None)

    def mark_outside(self, project_id: str) -> None:
        """Mark a project as having taken in outside content, for good (`projects.outside_content`), or refuse the content.

        Every later note of the project has then to be the person's own words
        (`memory.py`). The write is tried `MARK_ATTEMPTS` times, the pause
        between doubling from `MARK_RETRY_SECONDS`, since a mark that is not
        written would let a later turn save what the content planted. A
        database without the column has no memory to protect, so it is
        logged and passes.

        Raises:
            Unmarked: The write failed every time; the content is to be withheld (`memory.UNMARKED`).
        """
        failure: Exception | None = None
        for attempt in range(self.MARK_ATTEMPTS):
            if attempt:
                time.sleep(self.MARK_RETRY_SECONDS * 2 ** (attempt - 1))
            try:
                self.store.update("projects", {"outside_content": True}, id=f"eq.{project_id}")
                return
            except httpx.HTTPStatusError as error:
                if self.unmigrated(error):
                    log.debug("project %s took in outside content, which an unmigrated database cannot record", project_id)
                    return
                failure = error
            except Exception as error:  # whatever kept the write from going through, the content is withheld
                failure = error
        log.warning("project %s could not be marked as having taken in outside content, so it was withheld: %r", project_id, failure)
        raise Unmarked(memory.UNMARKED) from failure

    def keep_memory_block(self, project_id: str, sent: str | None, compacted: int | None) -> None:
        """Keep what the project's session was last sent of the memory: the block's hash, or none, and where it stood.

        `compacted` is the id of the session transcript's last compaction
        when the block was sent (`projects.memory_block_at`,
        `Transcript.compacted`). A failure is logged: the next turn then
        sends its block again, which costs a repeated block and never a
        missing one.
        """
        try:
            self.store.update("projects", {"memory_block": sent, "memory_block_at": compacted}, id=f"eq.{project_id}")
        except (httpx.HTTPStatusError, httpx.TransportError) as error:
            log.warning("the memory block of project %s could not be recorded: %r", project_id, error)

    def remove_account_skill(self, user: User, name: str) -> None:
        """`DELETE /v1/memory/skills/{name}`: delete the account's skill of that name.

        Raises:
            Refused: 404 where it has none; 503 where the migration has not run.
        """
        self.account_skill(user, name)
        with self.memory_write():
            self.store.delete("account_skills", user_id=f"eq.{user.id}", name=f"eq.{name}")

    def memory_export(self, user: User) -> dict[str, Any]:
        """`GET /v1/memory/export`: everything the account's memory keeps, as one document the person downloads.

        Learned notes name the sessions they came from, as do the ideas. The
        ideas are here whether memory is on or off, being kept either way.

        Raises:
            Refused: 503 where the migration has not run.
        """
        profile = self.profile(user)
        with self.memory_write():
            memories = self.memory_list(user.id)
            skills = [self.skill_view(row) for row in self.skill_rows(user.id)]
        names = self.session_names(user.id) if profile.get("ideas") else {}
        ideas = [
            {**idea, "from": [{"id": one, "name": names[one]} for one in idea["from"] if one in names]}
            for idea in profile.get("ideas") or []
        ]
        return {
            "exported_at": now(), "preferences": profile.get("preferences") or "", "memories": memories,
            "skills": skills, "ideas": ideas,
        }

    @staticmethod
    def ideas(profile: dict[str, Any]) -> list[dict[str, Any]]:
        """What the person might make next, as `me` answers it: `{label, ask, from}`, `from` the ids of sessions.

        None where their memory is off, or the database has no memory yet.
        """
        if profile.get("memory_on") is not True:
            return []
        return [{key: idea[key] for key in ("label", "ask", "from")} for idea in profile.get("ideas") or []]

    def turn_memory(self, user_id: str, project: dict[str, Any]) -> memory.TurnMemory | None:
        """The account's memory as a turn of a project begins, or none: off for the account or the project, or unmigrated.

        It is read once, as the turn begins, and holds the account's
        preferences, its memories newest first, its enabled skills, and the
        newest of its other sessions that share their memory. The reads run
        side by side, since the turn waits on them. A database without the
        memory's tables is no memory, and one from before learning names no
        other sessions.

        Raises:
            Exception: Whatever a read met otherwise, which is not the memory being off: the turn says nothing of
                memory then (`agent.Turn`).
        """
        if project.get("memory") is False:
            return None
        mine = f"eq.{user_id}"
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                profile = pool.submit(self.store.rows, "profiles", id=mine)
                memories = pool.submit(self.memory_rows, user_id)
                skills = pool.submit(self.store.rows, "account_skills", user_id=mine, enabled="eq.true", order="name.asc")
                others = pool.submit(self.other_sessions, user_id, project["id"])
                found = profile.result()
                if not found or found[0].get("memory_on") is False or "memory_on" not in found[0]:
                    return None
                sessions, more = others.result()
                return memory.TurnMemory(
                    preferences=found[0].get("preferences") or "",
                    memories=memories.result(),
                    skills=skills.result(),
                    sessions=sessions,
                    more_sessions=more,
                    forgot=found[0].get("forgot_at") or "",
                )
        except httpx.HTTPStatusError as error:
            if self.unmigrated(error):
                return None
            raise

    def other_sessions(self, user_id: str, project_id: str) -> tuple[list[dict[str, Any]], int]:
        """The newest of an account's sessions that share their memory, this one left out, and how many more there are.

        A database from before learning names none.
        """
        shared = {"user_id": f"eq.{user_id}", "memory": "eq.true", "id": f"neq.{project_id}"}
        most = memory.SESSIONS_SHOWN + 1
        try:
            rows = self.store.rows(
                "projects", **shared, select="id,name,discipline,format,digest,updated_at", order="updated_at.desc",
                limit=str(most),
            )
            count = self.store.count("projects", **shared) if len(rows) == most else len(rows)
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            return [], 0
        named = [{**row, "kind": portrait.kind_name(self.catalog, row)} for row in rows]
        return named, count - len(rows)

    def memory_switched_off(self, user_id: str, project: dict[str, Any]) -> bool:
        """Whether a switch, the project's or the account's, is why a turn has no memory, rather than a missing migration.

        A profile that cannot be read says nothing, and is not taken for a switch.
        """
        if project.get("memory") is False:
            return True
        try:
            rows = self.store.rows("profiles", id=f"eq.{user_id}")
        except (httpx.HTTPStatusError, httpx.TransportError):
            return False
        return bool(rows) and rows[0].get("memory_on") is False

    def offered(self, setting: dict[str, Any], value: Any, user_id: str | None = None) -> bool:
        """Whether a value is one a setting of the catalog may have here, for the account `user_id` names.

        A toggle is on or off, and a choice one of its options; the choice of
        the agent's loop (`AGENT_LOOP_SETTING`) is also one the deployment
        allows (`Config.agent_loops`). A model (kind `model`) is `""`, the
        deployment's default, or a model on offer to the account
        (`offered_model`). A video or image model (kind `media_model`) is held
        to the form of one and no more (`media_models.well_formed`), since
        this runs on every request and asks no network: whether it can run is
        asked when it is saved (`change_me`) and when it is used.
        """
        if setting["kind"] == "toggle":
            return isinstance(value, bool)
        if setting["kind"] == "model":
            return value == "" or (isinstance(value, str) and self.offered_model(value, user_id) is not None)
        if setting["kind"] == "media_model":
            return media_models.well_formed(value, setting["makes"])
        if not any(value == option["value"] for option in setting.get("options", [])):
            return False
        return setting["id"] != AGENT_LOOP_SETTING or value in self.config.agent_loops

    def offered_model(self, model_id: str, user_id: str | None = None) -> Model | None:
        """A model a person may choose for their agent: one on offer to their account, on a loop the deployment allows.

        Every model runs on some loop, so with both loops allowed this is the
        registry's word (`Models.get`); with the Moody loop switched off, it
        leaves out the models only that loop runs, which no turn here could.
        An id of a ChatGPT plan's form is looked for only among the models of
        the plan the account `user_id` names connected (`plan_models`), so it
        is on offer to that account alone, and to none where none is named.
        """
        model = self.planned_model(model_id, user_id) if planned_id(model_id) else self.models.get(model_id)
        return model if model is not None and model.loops & self.config.agent_loops else None

    def planned_model(self, model_id: str, user_id: str | None) -> Model | None:
        """A model of the plan an account connected, by its Moody id, or nothing for no account or no such model."""
        return self.plan_models(user_id).get(model_id) if user_id else None

    def default_setting(self, setting: dict[str, Any]) -> Any:
        """The value of a setting for a person who has none of their own: the catalog's, but for the agent's loop.

        Which loop a turn runs on unchosen is the deployment's to say
        (`Config.agent_loop`), so an operator who makes the Moody loop the
        default makes it everyone's who has not chosen.
        """
        return self.config.agent_loop if setting["id"] == AGENT_LOOP_SETTING else setting["default"]

    def settings(self, profile: dict[str, Any]) -> dict[str, Any]:
        """Every setting of the catalog with the value that applies to this person: their own, or its default.

        A value kept from before it stopped being offered does not apply, so
        a choice whose option was removed, a model no longer on offer, or a
        loop the deployment switched off is back on its default without
        anyone's row being rewritten, and comes back if it is offered again;
        so is a model of a ChatGPT plan the account disconnected, or may no
        longer use.
        What this answers is what applies, so the page shows the loop and the
        model a turn will run on and a turn reads its person's from here: the
        loop of one who chose none, or one switched off, is the deployment's
        (`default_setting`), and a model of `""` is the deployment's default
        (`Models.default`).
        """
        own = profile.get("settings") or {}
        return {
            name: own[name] if name in own and self.offered(setting, own[name], profile.get("id")) else self.default_setting(setting)
            for name, setting in self.catalog.settings.items()
        }

    def wanted(self, setting: dict[str, Any]) -> str:
        """What a setting may be set to here, as a refusal names it: the values `offered` takes."""
        if setting["kind"] == "toggle":
            return "true or false"
        if setting["kind"] == "model":
            return "the id of a model GET /v1/agent/models lists"
        if setting["kind"] == "media_model":
            return "a model GET /v1/media/models lists"
        return ", ".join(str(option["value"]) for option in setting["options"] if self.offered(setting, option["value"]))

    def agent_models(self, user: User) -> dict[str, Any]:
        """What a person may run their agent on here: the loops the deployment allows, its defaults, and the models on offer.

        The loops are the catalog's (`agent.loops`), each with its help, that
        `Config.agent_loops` allows. The models are the registry's in the order
        the page shows them (`Models.available`), each with what it costs the
        person per million tokens of input and output, in US dollars, what it
        can do (`CAN`), and the allowed loops that run it; a model no allowed
        loop runs is left out, as `offered_model` refuses it. What it costs the
        person is the provider's price plus the margin of `agent` (`price`), as
        their turns are charged, except an Anthropic model for a person who
        keeps their own key, which runs on it at Anthropic's own price. The
        models of a ChatGPT plan the person connected follow the deployment's,
        at a price of nothing, since the plan bills them nothing per request;
        their copy is listed afresh where it is over an hour old
        (`fresh_plan_models`).
        `default_model` is the model of a person whose `agent_model` is `""`,
        or `""` where no provider has a key.
        """
        allowed = self.config.agent_loops
        default = self.models.default()
        own = self.own_key(user.id) is not None
        credit_usd = self.catalog.credit_usd

        def paid(model: Model, usd: float) -> float:
            if (own and model.provider == ANTHROPIC) or model.provider == CHATGPT:
                return usd
            return round(self.price("agent", usd) * credit_usd, 6)

        def described(model: Model) -> dict[str, Any]:
            return {
                "id": model.id,
                "provider": model.provider,
                "label": model.label,
                "context": model.context,
                "price": {"input": paid(model, model.price.input), "output": paid(model, model.price.output)},
                "can": [name for name in CAN if name in model.can],
                "loops": [loop for loop in LOOPS if loop in model.loops and loop in allowed],
                "featured": model.featured,
            }

        return {
            "loops": [
                {key: loop[key] for key in ("value", "label", "help")}
                for loop in self.catalog.data["agent"]["loops"]
                if loop["value"] in allowed
            ],
            "default_loop": self.config.agent_loop,
            "default_model": default.id if default is not None else "",
            "models": [
                described(model)
                for model in [*self.models.available(), *self.fresh_plan_models(user.id).values()]
                if model.loops & allowed
            ],
        }

    def media_list(self, user: User) -> dict[str, Any]:
        """The video and image models a person may choose from, and Moody's choice of each (`media_models.listing`)."""
        return media_models.listing(self.fal())

    def limits(self, profile: dict[str, Any]) -> dict[str, Any]:
        """What one turn of this person's may spend on the model and how many steps it may take, and where that comes from.

        Each limit is the person's own setting where they made one, else the
        deployment's default, which the operator may set (`controls`), and in
        either case no more than the deployment's
        ceiling, which also holds a setting made before the ceiling was
        lowered. `own`, `default`, and `max` are the three it is made from,
        for the page that lets the person change it.
        """
        config = self.controls().applied(self.config)
        ceiling = {"turn_budget_usd": config.turn_budget_max_usd, "turn_limit": config.turn_limit_max}
        default = {"turn_budget_usd": min(config.turn_budget_usd, ceiling["turn_budget_usd"]), "turn_limit": min(config.turn_limit, ceiling["turn_limit"])}
        own = {name: profile.get(name) for name in LIMITS}
        applies = {name: min(default[name] if own[name] is None else own[name], ceiling[name]) for name in LIMITS}
        return {**applies, "own": own, "default": default, "max": ceiling}

    def change_me(self, user: User, changes: dict[str, Any]) -> dict[str, Any]:
        """Change what is the user's to set of their account, and return their profile.

        `changes` holds what to change: a limit of a turn by its name, `name`,
        and `settings`, the catalog's settings to change by id. `None` puts a
        limit or a setting back on its default, and clears the name. Nothing
        is written where anything is refused.

        Raises:
            Refused: 400 for a limit that is not a positive number, a number of steps that is not whole, or
                one over the deployment's ceiling; for a name that is not text; for settings that are
                not an object, an id the catalog does not have, or a value not offered here (`offered`):
                one the catalog does not have, a loop the deployment switched off, or a model not on offer;
                for a video or image model that cannot run here (`media_models.check`).
        """
        config = self.config
        kept: dict[str, Any] = {}
        if "name" in changes:
            name = changes["name"]
            if name is not None and not isinstance(name, str):
                raise Refused(400, "A name is text.")
            kept["name"] = " ".join((name or "").split())[:NAME_LIMIT]
        chosen: dict[str, Any] | None = None
        if "settings" in changes:
            chosen = changes["settings"]
            if not isinstance(chosen, dict):
                raise Refused(400, "settings is the settings to change, each by its id.")
            for name, value in chosen.items():
                setting = self.catalog.settings.get(name)
                if setting is None:
                    raise Refused(400, f"There is no setting {name}.")
                if value is not None and not self.offered(setting, value, user.id):
                    raise Refused(400, f"{name} is {self.wanted(setting)}, or null for its default.")
                if value is not None and setting["kind"] == "media_model":
                    refusal = media_models.check(self.fal(), setting["makes"], value)
                    if refusal:
                        raise Refused(400, refusal)
        for name, value in changes.items():
            if name not in LIMITS:
                continue
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not value > 0):
                raise Refused(400, "A limit is a positive number, or null for the default.")
            if name == "turn_budget_usd" and value is not None and value > config.turn_budget_max_usd:
                raise Refused(400, f"A turn may spend at most ${config.turn_budget_max_usd:g} here.")
            if name == "turn_limit" and value is not None:
                if value != int(value):
                    raise Refused(400, "A turn's steps are a whole number.")
                if value > config.turn_limit_max:
                    raise Refused(400, f"A turn may take at most {config.turn_limit_max} steps here.")
                value = int(value)
            kept[name] = value
        profile = self.me(user)
        if chosen:
            own = self.store.rows("profiles", id=f"eq.{user.id}")[0].get("settings") or {}
            kept["settings"] = {name: value for name, value in {**own, **chosen}.items() if value is not None}
        if kept:
            self.store.update("profiles", kept, id=f"eq.{user.id}")
            profile = self.me(user)
        return profile

    # Sessions

    def public(self, row: dict[str, Any]) -> dict[str, Any]:
        """A session as the API shows it: no Sandbox ID, its place in the queue while it waits, and its time limit.

        `limit_at` is when a running machine reaches its time limit, from when it came up; it
        saves its work there and starts again in its place (`reconcile`). The engine's clock says it
        to the second, measured on the machine (`engine_clock`). An Unreal engine's, running or
        not, also says what it shows of its work (`picture`, `Catalog.unreal_picture`).
        """
        session = {name: row[name] for name in SESSION_FIELDS}
        session["queue_position"] = (
            self.store.rpc("moody_queue_position", p_session=row["id"]) if row["status"] == "queued" else None
        )
        session["limit_at"] = self.limit_at(row)
        if row["app"] == "unreal":
            session["picture"] = self.catalog.unreal_picture(row["tier"])
        return session

    @staticmethod
    def limit_at(row: dict[str, Any]) -> str | None:
        """When a running session reaches its time limit, by when it came up; nothing for one that is not running."""
        if row["status"] != "running" or not row.get("started_at"):
            return None
        started = datetime.fromisoformat(row["started_at"])
        return (started + timedelta(seconds=LIFETIME_SECONDS)).astimezone(timezone.utc).isoformat()

    def list(self, user: User) -> list[dict[str, Any]]:
        """The user's open sessions, then their ten most recent that are over; never their agent's workspace."""
        mine = {"user_id": f"eq.{user.id}", "app": f"neq.{WORKSPACE}", "order": "created_at.desc"}
        active = self.store.rows("sessions", **mine, status=f"in.({','.join(OPEN)})")
        over = self.store.rows("sessions", **mine, status="in.(ended,failed)", limit="10")
        return [self.public(row) for row in active + over]

    def owned(self, user: User, session_id: str) -> dict[str, Any]:
        """The user's session of that ID, which is never their agent's workspace (`workspace`).

        Raises:
            Refused: 404 where there is none, which is also what another user's session is to this one, and
                what the workspace is to its person and to every route that names a session.
        """
        rows = (
            self.store.rows("sessions", id=f"eq.{session_id}", user_id=f"eq.{user.id}", app=f"neq.{WORKSPACE}")
            if is_id(session_id)
            else []
        )
        if not rows:
            raise Refused(404, "No such session.")
        return rows[0]

    def start(self, user: User, app: str, tier: str, region: str, project_id: str | None = None) -> dict[str, Any]:
        """Record a new session for the user, in a project where one is named, and hand its start to a job or queue it.

        What may start is `startable`'s to say. A project has one Unreal
        engine open at a time: two machines writing one project's files on
        Volume views that do not see each other's writes would lose one's
        work, so a second is refused, and the editor's picture is had by
        handing the project over to a machine that has one
        (`open_unreal_editor`), which stops the first before it starts the
        second.

        Raises:
            Refused: as `startable` does, and 409 for a second open Unreal engine of a project.
        """
        self.startable(user, app, tier, region)
        if app == "unreal" and project_id is not None:
            self.one_unreal(project_id)
        try:
            row = self.store.rpc(
                "moody_request_session",
                p_user=user.id,
                p_app=app,
                p_tier=tier,
                p_region=region,
                p_credits_per_minute=self.minute_credits(tier),
                p_capacity=self.config.capacity,
                p_project=project_id,
                p_app_seats=self.config.nuke_seats if app == "nuke" else None,
            )
        except Refused as refused:
            if refused.message == Store.REFUSALS["session_limit"][1]:
                raise self.session_limit(user) from None
            if refused.message == Store.REFUSALS["insufficient_credits"][1]:
                raise self.out_of_credits(self.profile(user), "start a session") from None
            raise
        if row["status"] == "starting":
            self.jobs.start(row["id"])
        return self.public(row)

    def startable(self, user: User, app: str, tier: str, region: str) -> dict[str, Any]:
        """Check that the user may start an app on a tier and in a region, and return the app's catalog entry.

        An app of status `team` is for the accounts `MOODY_TEAM_EMAILS` names,
        since its license is the user's own (Nuke's is per person), and Nuke
        has as many seats open at once as `MOODY_NUKE_SEATS` says, counted by
        the database with the capacity (`moody_request_session`). An app of
        status `byol` starts for anyone, its licensed part coming with it where
        the user has linked that license (`run_start`); the one such app is
        Unreal Engine, since its license is the only one this service checks.
        An app runs on a tier with the memory its catalog entry asks for
        (`min_memory_gb`: Unreal Engine's 16 GB), with a GPU or without one.

        The tier `browser` is no machine and is refused: an engine of it is hosted by the
        project's page in the person's own tab, so no session is ever recorded for one. So is
        a game app (`Catalog.game_apps`) on any tier: it plays only in the page. A machine
        opens only for an account with a plan or credits bought or granted (`paid_for`); the
        tab's engines and the game need neither. What the database checks as it records the start (the credits, the caps,
        the seats) is not checked here.

        Raises:
            Refused: 400 for an app, tier, or region that is not on offer, the tier that runs in the
                browser or a game app, or a tier with less memory than the app needs, 402 without a plan
                or credits bought or granted (`PlanNeeded`), 403 for a team app outside the team, 409 for a tier that is switched off.
        """
        if tier == BROWSER_TIER:
            raise Refused(
                400,
                "An engine in the browser starts in the page, not on a machine: open the project in the studio "
                "and start it there, or pick a machine tier.",
            )
        offered = self.catalog.apps.get(app, {})
        if app in self.catalog.game_apps:
            raise Refused(400, f"{offered['name']} plays in the project's page, not on a machine.")
        if offered.get("status") not in STARTABLE or (offered["status"] == "byol" and app != "unreal"):
            raise Refused(400, "That app is not available yet.")
        if tier not in self.catalog.tiers or region not in self.catalog.regions:
            raise Refused(400, "Unknown tier or region.")
        if tier not in self.config.tiers:
            raise Refused(409, "That tier is not switched on yet. Pick another one.")
        least = offered.get("min_memory_gb", 0)
        if self.catalog.tiers[tier]["memory_gb"] < least:
            raise Refused(400, f"{offered['name']} needs a machine with {least} GB of memory or more.")
        profile = self.profile(user)
        if offered["status"] == "team" and (profile["email"] or user.email).lower() not in self.config.team_emails:
            raise Refused(403, f"{offered['name']} is open to the team's accounts only.")
        if not self.paid_for(profile):
            raise PlanNeeded()
        return offered

    def one_unreal(self, project_id: str) -> None:
        """Refuse a second open Unreal engine of a project (`start`), saying what to do with the one that is open.

        Raises:
            Refused: 409 where the project has an Unreal engine queued, starting, or running.
        """
        held = self.store.rows(
            "sessions", project_id=f"eq.{project_id}", app="eq.unreal", status=f"in.({','.join(OPEN)})", limit="1"
        )
        if not held:
            return
        watch = (
            " To watch it work, choose Open Unreal Editor."
            if self.catalog.unreal_picture(held[0]["tier"]) == PICTURE_BOARD
            else ""
        )
        raise Refused(409, f"This project's Unreal Engine is open already: use that one, or stop it first.{watch}")

    # The models a turn runs on

    @property
    def models(self) -> Models:
        """The registry of models, which reads the operator's choices from here (`model_choices`)."""
        return self._models

    @models.setter
    def models(self, models: Models) -> None:
        models.choices = self.model_choices
        self._models = models

    def model_choices(self) -> dict[str, str]:
        """The models the operator chose in the admin page, by role (`models.ROLES`): the `agent_models` table.

        What is read is kept for `MARGIN_SECONDS`, as the margins are. A
        database from before the table's migration has no choice, and a read
        that fails otherwise keeps what was last read, so a turn is never
        refused for it.
        """
        until, known = self._model_choices
        if until > time.monotonic():
            return known
        try:
            known = {row["role"]: row["model"] for row in self.store.rows("agent_models", select="role,model")}
        except httpx.HTTPError as error:
            if isinstance(error, httpx.HTTPStatusError) and self.unmigrated(error):
                known = {}
            else:
                log.warning("models: the operator's choice could not be read: %r", error)
        self._model_choices = (time.monotonic() + MARGIN_SECONDS, known)
        return known

    def controls(self) -> Controls:
        """What the operator sets of the agent (`controls.py`): the newest row of the `agent_controls` table.

        What is read is kept for `MARGIN_SECONDS`, as the margins are, so an
        operator's change reaches every container within that time, and a turn
        under way keeps what it began with. A database from before the
        table's migration has nothing set, and a read that fails otherwise
        keeps what was last read, so a turn is never refused for it.
        """
        until, known = self._controls
        if until > time.monotonic():
            return known
        try:
            rows = self.store.rows("agent_controls", select="controls", order="id.desc", limit="1")
            known = Controls.read(rows[0]["controls"]) if rows else Controls()
        except httpx.HTTPError as error:
            if isinstance(error, httpx.HTTPStatusError) and self.unmigrated(error):
                known = Controls()
            else:
                log.warning("controls: the operator's settings of the agent could not be read: %r", error)
        self._controls = (time.monotonic() + MARGIN_SECONDS, known)
        return known

    def forget_controls(self) -> None:
        """Read the operator's settings afresh at their next use: this container's operator just changed them."""
        self._controls = (0.0, self._controls[1])

    def forget_model_choices(self) -> None:
        """Read the operator's choices afresh at their next use: this container's operator just changed one."""
        self._model_choices = (0.0, self._model_choices[1])

    # What things cost

    def margins(self) -> dict[str, float]:
        """Every margin item's percent: the operator's, where the `margins` table has a row for it, else the catalog's.

        What is read is kept for `MARGIN_SECONDS`, so a charge costs no read of
        the database, and an operator's change reaches every container of the
        control plane within that time.
        """
        until, known = self._margins
        if until > time.monotonic():
            return known
        percents = {item: float(entry["percent"]) for item, entry in self.catalog.margins.items()}
        for row in self.store.rows("margins", select="item,percent"):
            if row["item"] in percents:
                percents[row["item"]] = float(row["percent"])
        self._margins = (time.monotonic() + MARGIN_SECONDS, percents)
        return percents

    def margin(self, item: str) -> float:
        """The percent a margin item is charged at now (`margins`).

        Raises:
            KeyError: For an item the catalog does not have.
        """
        return self.margins()[item]

    def forget_margins(self) -> None:
        """Read the margins afresh at their next use: this container's operator just changed one."""
        self._margins = (0.0, {})

    def offers(self) -> offers.OfferBook:
        """What is on offer: the offer tables as read in the last `offers.OFFERS_SECONDS`, as margins are kept.

        The book is kept, not an answer: every answer is computed from it at
        the time it is asked (`public_offers`), so a promotion ends on the
        second it ends in every container whatever was read when. Where the
        tables cannot be read again, the book read before stands, with a
        WARNING; with none read yet, the failure is raised to the caller, which
        on the path of a generation fails it before it runs (`perk_hold`) or
        charges it in full (`charge_generation`).
        """
        until, book = self._offers
        if book is not None and until > time.monotonic():
            return book
        try:
            fresh = offers.read_book(self.store, self.catalog)
        except Exception:
            if book is None:
                raise
            # The book last read stands until the tables answer again; it is at most a few refreshes old
            log.warning("the offer tables could not be read again; the offers read before stand", exc_info=True)
            self._offers = (time.monotonic() + offers.OFFERS_SECONDS, book)
            return book
        self._offers = (time.monotonic() + offers.OFFERS_SECONDS, fresh)
        return fresh

    def forget_offers(self) -> None:
        """Read the offer tables afresh at their next use: this container's operator just changed one.

        The book is dropped, not kept as a fallback: a read that follows a
        change must show the change or fail.
        """
        self._offers = (0.0, None)

    def cost_models(self) -> list[offers.CostModel]:
        """The fal cost study's models (`offers.cost_models`), read again after `offers.OFFERS_SECONDS`."""
        until, models = self._cost_models
        if until > time.monotonic():
            return models
        models = offers.cost_models()
        self._cost_models = (time.monotonic() + offers.OFFERS_SECONDS, models)
        return models

    def cost_floor(self) -> float:
        """What a credit costs Moody at the least, in dollars: `credit_usd` over one plus the lowest margin now."""
        return offers.cost_floor(self.catalog, self.margins())

    def public_offers(self, user: User | None) -> dict[str, Any]:
        """What is on offer now (`GET /v1/offers`), for anyone, or for one account with its plan, eligibility, and perks."""
        book, now = self.offers(), self.clock()
        account: dict[str, Any] | None = None
        if user is not None:
            profile = self.profile(user)
            plan_id = self.held_plan(profile)
            account = {
                "plan": plan_id,
                "interval": (profile.get("plan_interval") or "month") if plan_id else None,
                "version": int(profile.get("plan_version") or 1) if plan_id else None,
                "new_subscriber": self.new_subscriber(profile),
                "perks": self.perk_use(profile["id"], book, now),
            }
        return offers.public_offers(book, now, self.price, self.cost_models(), account, billing=self.config.billing)

    def perk_room(self, user_id: str, endpoint: str) -> tuple[str, str, float] | None:
        """The perk covering an endpoint that an account may generate under free now: its id, its unit, and its room.

        The room is the database's word, read in one call for every perk of
        the endpoint (`moody_perk_room`): the first with room, else the first
        that applies with none, less what the account's calls in flight hold
        of it (`perk_hold`). None where no perk covers the endpoint for the
        account, and no call at all where the offers name none for it.
        """
        book = self.offers()
        if not book.migrated or not book.perk_covering(endpoint, self.clock()):
            return None
        found = self.store.rpc("moody_perk_room", p_user=user_id, p_endpoint=endpoint)
        if not found:
            return None
        return str(found["perk"]), str(found["unit"]), float(found["room"])

    def perks_in_reach(self) -> bool:
        """Whether any perk may make a call free now, read from the offers alone: what lets a perk's tools past a balance of nothing.

        The call is then held to its own endpoint's room for its account
        where it reserves (`perk_hold`), which refuses it at a balance of
        nothing where the room does not cover it.
        """
        book = self.offers()
        now = self.clock()
        return book.migrated and any(perk.starts_at <= now < perk.end + timedelta(days=perk.days) for perk in book.perks)

    def perk_hold(
        self, user_id: str, endpoint: str, units: dict[str, float], cost_usd: float | None, reference: str,
    ) -> dict[str, Any] | None:
        """Hold perk room for a call before it runs, under the reference it will be charged under; what was held, or `None`.

        The database takes the room in one transaction under the account's
        profile lock (`moody_perk_hold`), so the calls of every turn and every
        container of an account hold room one after another and together never
        pass a cap. A call takes room by `units` in the perk's unit, or by
        `cost_usd` over the perk's standard unit cost where that is more. The
        hold lasts until the call is charged (`moody_perk_charge` takes it) or
        released (`perk_release`), or three hours at most. The answer's
        `wanted` is the room the call takes and `held` what it got. No call is
        made where the offers name no perk for the endpoint.

        Raises:
            Exception: The offers or the database could not be read; the call fails before it runs.
        """
        book = self.offers()
        if not book.migrated or not book.perk_covering(endpoint, self.clock()):
            return None
        held = self.store.rpc(
            "moody_perk_hold", p_user=user_id, p_endpoint=endpoint, p_units=units, p_cost_usd=cost_usd, p_reference=reference,
        )
        return held or None

    def perk_release(self, reference: str) -> None:
        """Give back the perk room a call held and was not charged for (`moody_perk_release`); a failure is logged, as the hold lapses."""
        try:
            self.store.rpc("moody_perk_release", p_reference=reference)
        except Exception:
            log.warning("the perk room held under %s could not be released; it lapses in three hours", reference, exc_info=True)

    def charge_generation(
        self, user_id: str, item: str, cost_usd: float, *, endpoint: str | None, units: dict[str, float],
        project_id: str | None = None, reference: str | None = None, durable: bool = False,
    ) -> tuple[float | None, float | None, str | None]:
        """Charge a generation, free under a perk that covers its endpoint as far as the perk's room allows.

        Where the offers name a perk covering the endpoint, the database
        charges the call in one transaction (`moody_perk_charge`): the room
        the call held under its reference (`perk_hold`), else the room of the
        first perk covering it with any, is spent by the room the call takes
        (its `units` in the perk's unit, or its cost over the perk's standard
        unit cost where that is more), within the room free and recorded with
        what it cost Moody, a first covered call in the perk's window starting
        the account's claim; the rest is charged at its share of the price
        under the same reference, from the week's allowance first and then
        the extra credits, as `charge` takes them, so what a perk covered
        never counts against the week. Otherwise, and wherever the offers
        cannot be read, it is charged in full as anything else is (`charge`),
        so a call is never left uncharged for a failed read.
        A durable fal job checks both settlement paths under the account's
        lock, so an earlier perk settlement also protects a replay after
        the perk ends.

        Returns:
            The credits charged (the database's count where a perk took part, never past what the allowance left
            and the extra credits hold), what is left to spend where read, and the perk whose room the call used.
            A durable replay already settled returns no new charge.
        """
        if not cost_usd > 0:
            return 0.0, None, None
        credits = self.price(item, cost_usd)
        try:
            book: offers.OfferBook | None = self.offers() if endpoint is not None else None
        except Exception:
            log.warning("the offers could not be read to charge %s for %s; it is charged in full", user_id, reference, exc_info=True)
            book = None
        perk_applies = bool(endpoint is not None and book is not None and book.migrated and book.perk_covering(endpoint, self.clock()))
        if durable:
            answer = self.store.rpc(
                "moody_settle_fal_job", p_user=user_id, p_credits=credits, p_reason=item, p_cost_usd=cost_usd, p_project=project_id,
                p_reference=reference, p_endpoint=endpoint, p_units=units, p_use_perk=perk_applies,
            )
            return (None if answer.get("duplicate") else round(float(answer["charged"]), 3),
                    float(answer["left"]) if "left" in answer else None, answer.get("perk"))
        if perk_applies:
            answer = self.store.rpc(
                "moody_perk_charge", p_user=user_id, p_endpoint=endpoint, p_units=units, p_credits=credits, p_reason=item,
                p_cost_usd=cost_usd, p_project=project_id, p_reference=reference,
            )
            used = answer.get("perk")
            return round(float(answer["charged"]), 3), float(answer["left"]), None if used is None else str(used)
        left = self.charge(user_id, item, cost_usd, project_id=project_id, reference=reference)
        return credits, left, None

    def hour_credits(self, tier_id: str) -> int:
        """A tier's price in whole credits an hour, at the margin of `compute` now."""
        return self.catalog.hour_credits(tier_id, self.margin("compute"))

    def minute_credits(self, tier_id: str) -> float:
        """What a minute of a tier's machine is charged: a sixtieth of its hourly price, to the database's four decimals."""
        return round(self.hour_credits(tier_id) / 60, 4)

    def charge(
        self, user_id: str, item: str, cost_usd: float, *, project_id: str | None = None, reference: str | None = None
    ) -> float | None:
        """Charge an account what something cost Moody plus its item's margin; what it has left to spend.

        The credits are `cost_usd * (1 + percent / 100) / credit_usd`, to three
        decimals, at the item's margin now (`margin`). The database takes them
        (`moody_charge`) in one transaction with the ledger's row, which keeps
        the item as its reason, the cost, the project where one is named, and
        which part came from the week's allowance and which from the extra
        credits (`usage`): the allowance first, and never more than the two
        hold, since what could not be paid is not owed and the next spend is
        refused instead, and nothing where `reference` is already in the
        ledger, so a charge retried after a lost answer is taken once.

        Returns:
            What the account has left to spend (`balance`), or nothing where the cost is not positive and so
            nothing was charged or read.

        Raises:
            KeyError: For an item the catalog does not have.
        """
        if not cost_usd > 0:
            return None
        credits = self.price(item, cost_usd)
        left = self.store.rpc(
            "moody_charge",
            p_user=user_id,
            p_credits=credits,
            p_reason=item,
            p_cost_usd=cost_usd,
            p_project=project_id,
            p_reference=reference,
        )
        return float(left)

    def price(self, item: str, cost_usd: float) -> float:
        """What something that cost Moody `cost_usd` costs the person, in credits to three decimals: the cost plus its item's margin.

        This is the one conversion from Moody's cost to the person's price:
        every charge (`charge`) and every price a person or the agent is told
        in credits is made by it.

        Raises:
            KeyError: For an item the catalog does not have.
        """
        return round(cost_usd * (1 + self.margin(item) / 100) / self.catalog.credit_usd, 3)

    def balance(self, user_id: str) -> float:
        """What an account may spend now, read afresh, as a spend about to be made is checked against it.

        It is what is left of the week's allowance and the extra credits
        together (`moody_week`), as a charge takes them; nothing for an
        account there is no profile of.
        """
        week = self.store.rpc("moody_week", p_user=user_id)
        return float(week["left"]) + float(week["extra"]) if week else 0.0

    def refund(self, user_id: str, reference: str) -> float:
        """Give back what the charge of a reference took, once, with the reason `refund`; the credits given back.

        What is given back is what the ledger's row of that charge says was
        taken (`moody_refund`), which is less than its price where the account
        could not pay all of it, so a refund never grants what was not paid:
        the part taken from the extra credits to the balance, and the part
        taken from the week's allowance to the allowance, where the week it
        was charged in is still running; a week gone is not given back, as
        an allowance unused is not carried over. The refund's own reference
        is the charge's under `refund:`, so a refund made again gives nothing
        twice.
        """
        return float(self.store.rpc("moody_refund", p_user=user_id, p_reference=reference) or 0)

    def out_of_credits(self, profile: dict[str, Any], then: str) -> Refused:
        """The refusal of an account at a balance of nothing, with its way on: a plan where it has none, else a top-up.

        Whether it has a plan is `held_plan`'s word, as the billing routes
        read it, so the way named is the one the page then offers. `then` is
        what the credits were for, the end of the sentence.
        """
        way = "Top up" if self.held_plan(profile) is not None else "Choose a plan"
        return Refused(402, f"You are out of credits. {way} to {then}.")

    def agent_choice(self, settings: dict[str, Any], user_id: str | None = None) -> tuple[str, Model | None]:
        """The loop and the model a turn of the account `user_id` runs on: its choice where it is allowed, else the default.

        The loop is the person's where `Config.agent_loops` holds it, else
        `Config.agent_loop`. The model is the person's where it is on offer and
        that loop runs it, else the deployment's default model; `None` where
        no model on offer runs on the loop. A model of a ChatGPT plan is on
        offer only to the account that connected it (`planned_model`).
        """
        wanted = settings.get(AGENT_LOOP_SETTING)
        loop = wanted if wanted in self.config.agent_loops else self.config.agent_loop
        chosen = settings.get(AGENT_MODEL_SETTING) or ""
        model = self.planned_model(chosen, user_id) if planned_id(chosen) else self.models.get(chosen)
        if model is None or loop not in model.loops:
            model = self.models.default()
        return loop, model if model is not None and loop in model.loops else None

    def turn_cap(self, limit_usd: float, credits: float, own_key: bool) -> tuple[float, bool]:
        """What a turn's model may cost before the turn stops, in dollars of that cost, and whether the balance sets it.

        The person's limit (`turn_budget_usd`) is what the turn may cost them.
        On Moody's key a turn costs them its model's cost plus the margin of
        `agent`, so the model may cost the limit over that margin, and no more
        than the balance pays for at the same margin: the lesser of the two is
        the cap, and the balance sets it where it is the lesser. On the
        person's own key, or their own ChatGPT plan (`own_key` either way), the
        model costs them no credits, so the cap is their limit as it is and
        the balance plays no part.
        """
        if own_key:
            return limit_usd, False
        markup = 1 + self.margin("agent") / 100
        mine, paid = limit_usd / markup, max(credits, 0.0) * self.catalog.credit_usd / markup
        return min(mine, paid), paid < mine

    def open_machines(self, user: User, outside: str | None = None) -> list[dict[str, Any]]:
        """The user's open machines, oldest first, each with its app, tier, state, since when, and project's name.

        These are what a start's first minute of credits covers with the new machine
        (`moody_request_session`), and what a cap an operator put on the account counts, across every
        project of the account; `outside` leaves out one project's, for a listing beside them. The agent's
        workspace is none of them: neither a start's first minute nor the cap counts it (`workspace`).
        """
        rows = self.store.rows(
            "sessions", user_id=f"eq.{user.id}", app=f"neq.{WORKSPACE}", status=f"in.({','.join(OPEN)})", order="created_at.asc"
        )
        rows = [row for row in rows if outside is None or row.get("project_id") != outside]
        names = {p["id"]: p["name"] for p in self.store.rows("projects", user_id=f"eq.{user.id}")} if rows else {}
        return [
            {
                "id": row["id"],
                "app": self.catalog.apps.get(row["app"], {}).get("name", row["app"]),
                "tier": self.catalog.tiers.get(row["tier"], {}).get("name", row["tier"]),
                "status": row["status"],
                "since": row.get("started_at") or row["created_at"],
                "project": names.get(row.get("project_id")),
            }
            for row in rows
        ]

    def session_limit(self, user: User) -> Refused:
        """The refusal of a start past a cap an operator put on the account, naming the machines that hold it.

        An account runs as many machines as its credits cover unless an operator capped it
        (`profiles.max_sessions`). The database says only that the cap is reached; a person or an
        agent told which machines, in which projects, and since when can stop one or wait for one,
        where "a session is open" sent them looking in a project that has none.
        """
        held = [
            f"{machine['app']} on {machine['tier']}, {machine['status']} since "
            f"{datetime.fromisoformat(machine['since']).astimezone(timezone.utc):%H:%M} UTC"
            + (f", in the project {machine['project']}" if machine["project"] else "")
            + f" (engine {machine['id']})"
            for machine in self.open_machines(user)
        ]
        if not held:
            return Refused(409, "Your account's machines are just closing. Try again in a moment.")
        cap = self.me(user)["max_sessions"]
        return Refused(
            409,
            f"This account is limited to {cap} machine{'' if cap == 1 else 's'} open at once, and has: "
            f"{'; '.join(held)}. Stop one, or wait for one to end, before starting another.",
        )

    def link(self, user: User, session_id: str, stream: str | None = None) -> str:
        """A fresh link to the user's running session: its desktop, or the picture `stream` names.

        Raises:
            Refused: 409 while the session is not running, 404 for a stream the session does not have.
        """
        row = self.owned(user, session_id)
        if row["status"] != "running":
            raise Refused(409, "This session is not running.")
        if stream not in (None, *self.stream_names(row)):
            raise Refused(404, f"This engine streams no picture named {stream!r}.")
        return self.stream_link(row, stream or DESKTOP)

    def stream_names(self, row: dict[str, Any]) -> tuple[str, ...]:
        """The pictures an engine streams, by name: its desktop, and the Unreal view for an Unreal engine on a GPU.

        An Unreal engine without a GPU has no editor picture, so it streams its
        desktop alone; the page draws its Game view itself (`GAME_VIEW`).
        """
        if row["app"] == "unreal" and self.catalog.unreal_picture(row["tier"]) == PICTURE_BOARD:
            return (DESKTOP,)
        return STREAMS.get(row["app"], (DESKTOP,))

    def stream_link(self, row: dict[str, Any], stream: str) -> str:
        """A fresh link to one picture of a running session, by its name in `STREAMS`."""
        if stream == UNREAL_VIEW:
            return self.launcher.unreal_link(row["sandbox_id"])
        return self.launcher.link(row["sandbox_id"])

    def streams(self, row: dict[str, Any]) -> list[dict[str, str]] | None:
        """Fresh links to each picture a running engine streams, for an app that streams more than its desktop.

        Nothing for any other engine, an Unreal engine with no editor picture, whose desktop is
        its only stream (`stream_names`), and one whose links cannot be minted right now (a
        Sandbox that just ended, a launcher without the Unreal view), which the next listing
        tries again; the page then opens the desktop through `link`, which says what failed.
        """
        names = self.stream_names(row)
        if len(names) < 2 or row["status"] != "running":
            return None
        try:
            return [{"name": name, "url": self.stream_link(row, name)} for name in names]
        except (Exception, SystemExit):
            # The launcher module reports a session it cannot read with SystemExit, as its command line does
            return None

    def stop(self, user: User, session_id: str) -> dict[str, Any]:
        """Stop the user's session: at once where it has no Sandbox yet, through a job where it has."""
        return self.public(self.stop_row(self.owned(user, session_id)))

    def stop_row(self, row: dict[str, Any]) -> dict[str, Any]:
        """Stop a session by its row (`stop`), and return the row as it stands after."""
        if row["status"] == "running":
            self.jobs.stop(row["id"], "stopped")
        elif row["status"] in OPEN:
            row = self.store.rpc("moody_end_session", p_session=row["id"], p_reason="stopped", p_failed=False)
        return row

    def running(self, user: User, session_id: str) -> str:
        """The Sandbox of the user's running session, for the tools that act inside it."""
        row = self.owned(user, session_id)
        if row["status"] != "running":
            raise Refused(409, "This session is not running.")
        return row["sandbox_id"]

    # API keys

    def create_key(self, user: User, name: str) -> tuple[dict[str, Any], str]:
        """Make an API key for the user and return its row and its secret, which is shown this once."""
        self.me(user)
        secret = API_KEY_PREFIX + secrets.token_urlsafe(32)
        row = self.store.insert(
            "api_keys",
            {
                "user_id": user.id,
                "name": name.strip()[:60] or "API key",
                "prefix": secret[:12],
                "key_hash": hash_key(secret),
            },
        )
        return self.public_key(row), secret

    @staticmethod
    def public_key(row: dict[str, Any]) -> dict[str, Any]:
        """An API key as the API shows it, without its hash."""
        return {name: row[name] for name in ("id", "name", "prefix", "created_at", "last_used_at")}

    def keys(self, user: User) -> list[dict[str, Any]]:
        """The user's keys that have not been revoked, newest first."""
        rows = self.store.rows("api_keys", user_id=f"eq.{user.id}", revoked_at="is.null", order="created_at.desc")
        return [self.public_key(row) for row in rows]

    def revoke_key(self, user: User, key_id: str) -> None:
        """Revoke one of the user's keys; a key that is not theirs is left alone."""
        if not is_id(key_id):
            return
        self.store.update(
            "api_keys",
            {"revoked_at": datetime.now(timezone.utc).isoformat()},
            id=f"eq.{key_id}",
            user_id=f"eq.{user.id}",
        )

    # Payments

    def billing_on(self) -> None:
        """Refuse a payment route on a deployment that takes no payments.

        Raises:
            Refused: 503 while `Config.billing` is off: either Stripe key, or the site's address, is unset.
        """
        if not self.config.billing:
            raise Refused(503, "Payments are not switched on yet.")

    @contextmanager
    def stripe_refusal(self) -> Iterator[None]:
        """Turn a Stripe call that fails into a refusal a person can read, which never repeats Stripe's own words.

        The failure is logged once, as a WARNING with what `billing.StripeError`
        keeps (the call, the status, Stripe's reasons, and its request id), so
        a missing permission of a restricted key or a refused parameter is
        found in the log rather than in Stripe's. A webhook refused this way is
        delivered again by Stripe later, which is what settles it once Stripe
        answers.
        """
        try:
            yield
        except billing.StripeError as failed:
            log.warning("Stripe failed: %s", failed)
            raise Refused(502, "Stripe did not answer as expected. Try again in a moment.") from failed

    def profile(self, user: User) -> dict[str, Any]:
        """The user's profile row, made first where it is not there yet, with its invite's credits or none, then its sign-up credits.

        Sign-up is open to everyone, so the free credits are decided once per
        person rather than once per account (`moody_signup_grant`): a new
        profile is made with nothing (or its invite's credits), and the first
        reading of it decides its sign-up credits, `Catalog.signup_credits`
        where its inbox was never granted (`guest.inbox_key`, which folds an
        address's aliases into one) and the network it signed up from has not
        had `Config.signup_grants_per_network` grants in the last day
        (`guest.network_key`), else none, and no word of it: the account works
        all the same. The decision is made once, so every later reading costs
        nothing more. A reading with no address (a job's, an API key's) leaves
        the network out of it. That one reading also sends the account's
        welcome (`welcome`), on a thread of its own so that Resend's answer
        holds neither this request nor any other.

        The weekly allowance the database spends (`profiles.week_credits`) is
        brought in line with the plan here as well (`week_credits`), where it
        differs: an account that was on a plan before the allowance was kept
        has it from its next reading on. A database without the allowance's
        migration has no such column, and nothing is written.
        """
        profile = self.store.rpc("moody_ensure_profile", p_user=user.id, p_email=user.email, p_signup_credits=0)
        if not profile.get("signup_decided", True):
            profile = self.signup_grant(user, profile)
            if self.config.mail and user.email and user.email_confirmed:
                name = str(profile.get("name") or "")
                self.in_background(lambda: self.welcome(user, name))
        week = self.week_credits(profile)
        if "week_credits" in profile and float(profile["week_credits"] or 0) != week:
            self.store.update("profiles", {"week_credits": week}, id=f"eq.{user.id}")
            profile = {**profile, "week_credits": week}
        return profile

    def signup_grant(self, user: User, profile: dict[str, Any]) -> dict[str, Any]:
        """Decide a new profile's sign-up credits once (`moody_signup_grant`, `profile`); the profile as it then stands."""
        secret = self.config.secret_key
        return self.store.rpc(
            "moody_signup_grant",
            p_user=user.id,
            p_inbox=inbox_key(secret, profile.get("email") or user.email),
            p_network=network_key(secret, user.address),
            p_credits=self.catalog.signup_credits,
            p_network_day_cap=self.config.signup_grants_per_network,
        )

    def pack_name(self, credits: int) -> str:
        """What a top-up is called, on its Checkout line and on its receipt: "1,000 Moody credits"."""
        return f"{credits:,} {self.brand()} credits"

    def brand(self) -> str:
        """The name the plans' Products carry before each plan's name."""
        return str(self.catalog.data.get("brand", "Moody"))

    def version_price(self, version: offers.Version, interval: str) -> dict[str, Any]:
        """A version's Stripe Price for an interval (`billing.Stripe.version_price`), its id kept on the version once known.

        The id is written only where the version's row has none, which the
        migration's trigger allows once, so a stored id never changes and
        resolves the Prices of that version's subscriptions without asking
        Stripe. Before the migration, or for the catalog's seed, nothing is
        written.

        Raises:
            billing.StripeError: Stripe did not find or make it.
        """
        book = self.offers()
        name = book.plans.get(version.plan_id, {}).get("name", version.plan_id)
        price = self.stripe.version_price(version, interval, name, self.brand())
        if book.migrated and not book.seeded and version.stripe_price(interval) is None:
            column = "stripe_price_month" if interval == "month" else "stripe_price_year"
            try:
                self.store.update(
                    "plan_versions", {column: price["id"]}, plan_id=f"eq.{version.plan_id}", version=f"eq.{version.version}",
                    **{column: "is.null"},
                )
            except httpx.HTTPStatusError:
                log.warning("the Stripe Price %s of %s v%s could not be kept on the version", price["id"], version.plan_id, version.version,
                            exc_info=True)
        return price

    def plan_prices(self) -> dict[str, dict[str, Any]]:
        """Every plan on sale's current monthly Stripe Price, by plan id, each made on its first use (`version_price`)."""
        book, now = self.offers(), self.clock()
        found = {}
        for plan in book.on_sale():
            version = book.current(plan["id"], now)
            if version is not None:
                found[plan["id"]] = self.version_price(version, "month")
        return found

    def portal_products(self) -> list[tuple[str, list[str]]]:
        """What the portal lets a person switch between: each plan on sale's monthly Product with its current monthly Price, and its annual Product with its annual Price where it is sold so.

        The admin keeps the plans within the ten Products the portal lists
        (`offers.check_portal`); past them, the plans sorted last are left
        out rather than the configuration refused.
        """
        book, now = self.offers(), self.clock()
        products = []
        for plan in book.on_sale():
            version = book.current(plan["id"], now)
            if version is None:
                continue
            for interval in billing.INTERVALS:
                if version.period_cents(interval) is not None:
                    products.append((billing.plan_product(plan["id"], interval), [self.version_price(version, interval)["id"]]))
        return products[: offers.MOST_PORTAL_PRODUCTS]

    def promotion_coupon(self, promotion: offers.Promotion, interval: str, plan_id: str | None = None) -> str:
        """The Stripe Coupon a checkout of a promotion on a plan and interval carries: the one last recorded, else one made now.

        The Coupons Moody made are recorded in `promotion_coupons`, which is
        how settlement tells a promotion from a coupon an operator applied by
        hand. A percent promotion's Coupon applies to the interval's Products
        of the plans the promotion covers that are on sale now
        (`billing.plan_product`); a fixed-price promotion's, one per plan,
        to that plan's monthly Product alone, with its current list price less
        its promotional price off, recorded with its plan and that amount. One
        that applies to fewer (an every-plan promotion, and a plan put on sale
        since), that takes another amount off (the plan's list price changed),
        or that Stripe no longer has, is replaced under the next id with the
        redemptions the promotion's limit leaves, recorded, and logged at
        WARNING. One Stripe holds no longer valid is never replaced: its limit
        is spent, and the checkout is refused. A percent promotion's rows are
        read and written without the fixed-price migration's columns, so they
        are the same on a database without it.

        Raises:
            Refused: 409 for a promotion whose Coupon Stripe holds spent.
            billing.StripeError: Stripe did not read or make one.
            ValueError: A fixed-price promotion without a plan, or one it does not discount now (`offers.Promotion.discounts`).
        """
        book = self.offers()
        # A percent promotion's Coupon names no plan, so its rows are read and written as before fixed prices
        mine: dict[str, Any] = {}
        if promotion.prices is None:
            covered, amount_off = [plan["id"] for plan in book.on_sale() if promotion.covers(plan["id"], interval)], None
        else:
            version = None if plan_id is None else book.current(plan_id, self.clock())
            if plan_id is None or version is None or not promotion.discounts(plan_id, version):
                raise ValueError(f"promotion {promotion.id} does not discount {plan_id} now")
            covered, amount_off = [plan_id], version.monthly_cents - promotion.prices[plan_id]
            mine = {"plan_id": plan_id, "amount_off": amount_off}
        known = self.store.rows(
            "promotion_coupons", promotion_id=f"eq.{promotion.id}", interval=f"eq.{interval}", order="created_at.desc", limit="1",
            **({"plan_id": f"eq.{plan_id}"} if mine else {}),
        )
        recorded = known[0]["stripe_coupon"] if known else None
        products = [
            self.stripe.plan_product(one, book.plans.get(one, {}).get("name", one), self.brand(), interval) for one in covered
        ]
        remaining = book.left_to_redeem(promotion)
        try:
            coupon = self.stripe.promotion_coupon(
                promotion, interval, products, recorded, remaining, plan_id if mine else None, amount_off,
            )
        except billing.CouponSpent:
            log.warning("Stripe Coupon %s of promotion %s is no longer valid; its checkouts are refused", recorded, promotion.id)
            raise Refused(409, OFFER_SPENT) from None
        if coupon != recorded:
            if recorded is not None:
                log.warning("Stripe Coupon %s of promotion %s is gone, covers fewer plans, or takes another amount off; "
                            "checkouts now carry %s", recorded, promotion.id, coupon)
            self.store.upsert("promotion_coupons", {"stripe_coupon": coupon, "promotion_id": promotion.id, "interval": interval, **mine},
                              on_conflict="stripe_coupon")
            self.forget_offers()
        return coupon

    def offer_sentence(self, quoted: dict[str, Any], promotion: offers.Promotion) -> str:
        """The sentence a promoted Checkout shows above its button: the offer, the price after it, and where its terms are."""
        def dollars(cents: int) -> str:
            return f"${cents / 100:,.2f}"

        then = quoted["then"]
        if quoted["interval"] == "month":
            months = promotion.months or 1
            span = "month" if months == 1 else f"{months} months"
            if promotion.percent_off is None:
                said = f"{dollars(quoted['pay_now_cents'])} a month for your first {span}, then {dollars(then['cents'])} a month."
            else:
                said = (f"{promotion.percent_off:g}% off your first {span}: {dollars(quoted['pay_now_cents'])} a month, "
                        f"then {dollars(then['cents'])} a month.")
        else:
            said = f"{promotion.percent_off:g}% off your first year: {dollars(quoted['pay_now_cents'])}, then {dollars(then['cents'])} a year."
        return f"{said} Offer terms: {self.config.site_url}{offers.TERMS_URL}."[:1200]

    def checkout(
        self, user: User, plan_id: str | None = None, pack_id: str | None = None, interval: str = "month",
        version: int | None = None, promotion: str | None | Missing = MISSING,
    ) -> str:
        """The address of a Stripe Checkout page that subscribes the user to a plan, or sells them a top-up.

        Every checkout is on the account's one Stripe customer, which a plan's
        first checkout makes (`billing_customer`), so two checkouts opened at
        once, in two tabs or for two plans, are both the one customer's and
        both show in its portal. Before either kind opens, the customer's
        subscriptions are read from Stripe and the current one is settled into
        the profile (`current_subscriptions`), so what is allowed follows
        Stripe's state rather than a copy a missed webhook left stale: a plan
        is refused while any subscription is in `billing.HELD_STATUSES`, and a
        top-up, a one-time payment, is sold only to an account whose plan is
        active or trialing. A plan's checkout first expires the customer's other
        open plan checkouts (`expire_plan_checkouts`) and lasts
        `billing.CHECKOUT_LIFETIME_SECONDS`, so two opened together, in two
        tabs or by a double click, cannot both be paid into two subscriptions;
        a top-up's is left open. The user's id rides as the checkout's
        `client_reference_id` and in the subscription's metadata, so whatever
        Stripe reports first finds the account. Both come back to the app with
        the checkout's id, which the page hands to `sync`.

        A plan is sold at its current version's Price for the interval, and
        with the promotion the server finds applies now to this account
        (`offers.applied_promotion`; a new-subscribers promotion only to an
        account that never had a plan's credits or a subscription), carried as
        its Coupon (`promotion_coupon`), never one the page names. The page
        sends the `version` and `promotion` it showed; where either is not what
        applies now, read once more, nothing is opened and the page is told the
        offer changed. Eligibility is `new_subscriber`, the test `/v1/offers`
        shows, so the two never disagree. A promotion named with a redemption
        limit is held to the database's exact count of its redemptions before
        Stripe is asked for anything. A `promotion` left out means whatever
        applies.

        Raises:
            Refused: 503 without Stripe keys; 400 for neither or both of a plan and a pack, one not on offer, or an
                interval the plan is not sold on; 412 for a version or a promotion that is not the one that applies
                now or one whose redemption limit is reached; 409 for a second plan, a top-up without an active plan,
                or a promotion whose Coupon Stripe holds spent (`promotion_coupon`); 502 where Stripe fails.
        """
        self.billing_on()
        if (plan_id is None) == (pack_id is None):
            raise Refused(400, "Choose a plan or a top-up.")
        profile = self.profile(user)
        site = self.config.site_url
        data: dict[str, Any] = {
            "cancel_url": f"{site}/app/?settings=billing",
            "client_reference_id": user.id,
            "line_items[0][quantity]": "1",
            "metadata[user_id]": user.id,
        }
        if plan_id is not None:
            book, now = self.offers(), self.clock()
            plan = book.plans.get(plan_id)
            current = book.current(plan_id, now) if plan is not None and plan.get("on_sale", True) else None
            if current is None or interval not in billing.INTERVALS:
                raise Refused(400, "Unknown plan.")
            if current.period_cents(interval) is None:
                raise Refused(400, "That plan is not sold annually.")
            if version is not None and version != current.version:
                raise Refused(412, OFFER_CHANGED)
            named = next((one for one in book.promotions if promotion is not MISSING and one.id == promotion), None)
            if named is not None and named.max_redemptions is not None:
                # A limit is held to the database's exact count before Stripe is asked for anything
                book.redemptions[named.id] = offers.redemptions(self.store, named.id)
                if not book.left_to_redeem(named):
                    raise Refused(412, OFFER_CHANGED)
            with self.stripe_refusal():
                customer = self.billing_customer(user, profile)
                subscriptions = self.current_subscriptions(user.id, customer)
                if any(one.get("status") in billing.HELD_STATUSES for one in subscriptions):
                    raise Refused(409, "You already have a plan. Change it from Billing.")
                # The one test of eligibility `/v1/offers` shows, so a page never offers what Checkout then refuses
                eligible = self.new_subscriber(self.profile(user))
                applied = offers.applied_promotion(book, plan_id, interval, now, eligible)
                if promotion is not MISSING and promotion != (applied.id if applied else None):
                    # The book may be a refresh behind the page: read the offers once more before telling it they changed
                    self.forget_offers()
                    book = self.offers()
                    applied = offers.applied_promotion(book, plan_id, interval, now, eligible)
                    if promotion != (applied.id if applied else None):
                        raise Refused(412, OFFER_CHANGED)
                if applied is not None and applied.max_redemptions is not None and promotion is MISSING:
                    book.redemptions[applied.id] = offers.redemptions(self.store, applied.id)
                    applied = offers.applied_promotion(book, plan_id, interval, now, eligible)
                price = self.version_price(current, interval)
                coupon = self.promotion_coupon(applied, interval, plan_id) if applied else None
                self.expire_plan_checkouts(customer)
                data |= {
                    "mode": "subscription",
                    "customer": customer,
                    "expires_at": str(int(time.time()) + billing.CHECKOUT_LIFETIME_SECONDS),
                    "success_url": f"{site}/app/?billing=plan&session_id={{CHECKOUT_SESSION_ID}}",
                    "line_items[0][price]": price["id"],
                    "metadata[plan]": plan_id,
                    "metadata[plan_version]": str(current.version),
                    "metadata[interval]": interval,
                    "subscription_data[metadata][user_id]": user.id,
                    "subscription_data[metadata][plan]": plan_id,
                    "subscription_data[metadata][plan_version]": str(current.version),
                }
                if applied is not None and coupon is not None:
                    quoted = offers.quote(book, plan_id, interval, now, eligible)
                    data |= {
                        "discounts[0][coupon]": coupon,
                        "metadata[promotion]": applied.id,
                        "subscription_data[metadata][promotion]": applied.id,
                        "custom_text[submit][message]": self.offer_sentence(quoted or {}, applied),
                    }
                if self.config.checkout_terms:
                    data["consent_collection[terms_of_service]"] = "required"
                return self.stripe.post("/v1/checkout/sessions", data)["url"]
        pack = self.catalog.packs.get(pack_id or "")
        if pack is None:
            raise Refused(400, "Unknown credit pack.")
        customer = profile.get("stripe_customer")
        if not customer:
            raise Refused(409, "Choose a plan first. Top-ups come with a plan.")
        with self.stripe_refusal():
            self.current_subscriptions(user.id, customer)
            profile = self.profile(user)
            if profile.get("plan_status") not in billing.TOP_UP_STATUSES or self.held_plan(profile) is None:
                raise Refused(409, "Choose a plan first. Top-ups come with a plan.")
            data |= {
                "mode": "payment",
                "customer": customer,
                "success_url": f"{site}/app/?billing=topup&session_id={{CHECKOUT_SESSION_ID}}",
                "line_items[0][price_data][currency]": "usd",
                "line_items[0][price_data][unit_amount]": str(round(pack["usd"] * 100)),
                "line_items[0][price_data][product_data][name]": self.pack_name(int(pack["credits"])),
                "metadata[pack]": pack["id"],
                "metadata[credits]": str(pack["credits"]),
            }
            return self.stripe.post("/v1/checkout/sessions", data)["url"]

    def expire_plan_checkouts(self, customer: str) -> None:
        """Expire every open plan checkout of a customer, so that only the one about to be made can be paid.

        Stripe lists a customer's Checkout Sessions by status but not by mode,
        so the open ones are paged through and those in subscription mode
        expired; a top-up's is left as it is. One that completes between the
        list and its expiry is refused by Stripe and fails the checkout, whose
        retry then finds the plan held. Two checkouts made at the same moment
        in two containers can still both stay open, which `settle_checkout`
        reports and Stripe's "Limit customers to one subscription" setting
        guards against.

        Raises:
            billing.StripeError: Stripe did not list or expire them.
        """
        starting_after: str | None = None
        while True:
            query: dict[str, Any] = {"customer": customer, "status": "open", "limit": 100}
            if starting_after:
                query["starting_after"] = starting_after
            page = self.stripe.get("/v1/checkout/sessions", **query)
            for checkout in page["data"]:
                if checkout.get("mode") == "subscription" and CHECKOUT_ID.fullmatch(checkout.get("id") or ""):
                    self.stripe.post(f"/v1/checkout/sessions/{checkout['id']}/expire", {})
            if not page.get("has_more") or not page["data"]:
                return
            starting_after = page["data"][-1]["id"]

    def billing_customer(self, user: User, profile: dict[str, Any]) -> str:
        """The account's Stripe customer: the one its profile holds, else one made now and kept where none is yet.

        The customer is made with an `Idempotency-Key` named for the account,
        so two first checkouts at once, in two containers, are answered with
        the same customer for as long as Stripe keeps the key (a day). It is
        kept only on a profile that holds none (`stripe_customer=is.null`), and
        the profile is read again, so whichever customer the profile then
        holds is the one every checkout uses.

        Raises:
            billing.StripeError: Stripe did not make the customer.
        """
        if profile.get("stripe_customer"):
            return profile["stripe_customer"]
        data = {"metadata[user_id]": user.id}
        email = profile.get("email") or user.email
        if email:
            data["email"] = email
        made = self.stripe.post("/v1/customers", data, idempotency_key=f"moody-customer-{user.id}")["id"]
        self.store.update("profiles", {"stripe_customer": made}, id=f"eq.{user.id}", stripe_customer="is.null")
        rows = self.store.rows("profiles", id=f"eq.{user.id}", select="stripe_customer")
        return (rows[0].get("stripe_customer") if rows else None) or made

    def change_plan(self, user: User, plan_id: str, interval: str = "month") -> dict[str, Any]:
        """Stripe's customer portal, opened on confirming the switch of the user's plan to another plan or interval.

        The switch is the portal's own (`subscription_update_confirm`), on
        Moody's portal configuration (`billing.Stripe.portal_configuration`),
        to the current version's Price of the plan and interval: a switch up
        is made at once with its proration invoiced, and the new version's
        weekly allowance holds from the switch, what the week used kept
        (`settle_subscription`); a switch down or to a shorter interval waits
        for the end of the period, whose renewal is then the new plan's
        (`offers.switch_timing` says which to the page). The portal sends the
        person back to the app once they confirm. A subscription that already
        has a change scheduled cannot take a second in that flow, so the plain
        portal opens instead, where the person sees and can cancel the one
        scheduled, and `scheduled` says so.

        Raises:
            Refused: 503 without Stripe keys; 400 for a plan not on offer, an interval it is not sold on, or the plan
                and interval the account has; 409 without a plan; 502 where Stripe fails.
        """
        self.billing_on()
        book, now = self.offers(), self.clock()
        plan = book.plans.get(plan_id)
        target = book.current(plan_id, now) if plan is not None and plan.get("on_sale", True) else None
        if target is None or interval not in billing.INTERVALS:
            raise Refused(400, "Unknown plan.")
        if target.period_cents(interval) is None:
            raise Refused(400, "That plan is not sold annually.")
        profile = self.profile(user)
        current = self.held_plan(profile)
        if current is None or not profile.get("stripe_subscription") or not profile.get("stripe_customer"):
            raise Refused(409, "You have no plan to change yet. Choose one first.")
        if current == plan_id and (profile.get("plan_interval") or "month") == interval:
            raise Refused(400, "You already have this plan.")
        site = self.config.site_url
        with self.stripe_refusal():
            subscription = self.stripe.get(f"/v1/subscriptions/{profile['stripe_subscription']}")
            configuration = self.stripe.portal_configuration(self.portal_products(), f"{site}/app/?settings=billing")
            session = {
                "customer": profile["stripe_customer"],
                "configuration": configuration,
                "return_url": f"{site}/app/?settings=billing",
            }
            if subscription.get("schedule"):
                return {"url": self.stripe.post("/v1/billing_portal/sessions", session)["url"], "scheduled": True}
            price = self.version_price(target, interval)
            return {"url": self.stripe.post("/v1/billing_portal/sessions", session | {
                "flow_data[type]": "subscription_update_confirm",
                "flow_data[subscription_update_confirm][subscription]": subscription["id"],
                "flow_data[subscription_update_confirm][items][0][id]": subscription["items"]["data"][0]["id"],
                "flow_data[subscription_update_confirm][items][0][price]": price["id"],
                "flow_data[after_completion][type]": "redirect",
                "flow_data[after_completion][redirect][return_url]": f"{site}/app/?billing=changed",
            })["url"], "scheduled": False}

    def portal(self, user: User) -> str:
        """The address of Stripe's customer portal for the user: the payment method, invoices, and canceling.

        Raises:
            Refused: 503 without Stripe keys; 409 for an account with no Stripe customer; 502 where Stripe fails.
        """
        self.billing_on()
        profile = self.profile(user)
        if not profile.get("stripe_customer"):
            raise Refused(409, "There is no billing to show yet. Choose a plan first.")
        site = self.config.site_url
        with self.stripe_refusal():
            configuration = self.stripe.portal_configuration(self.portal_products(), f"{site}/app/?settings=billing")
            return self.stripe.post("/v1/billing_portal/sessions", {
                "customer": profile["stripe_customer"],
                "configuration": configuration,
                "return_url": f"{site}/app/?settings=billing",
            })["url"]

    def sync(self, user: User, session_id: str | None = None) -> dict[str, Any]:
        """Settle the user's billing from Stripe as it stands now, and answer as `me` does.

        This is the page's way back from Stripe, so it does not wait on a
        webhook: a checkout it names is settled where it is this user's own,
        and then the account's subscription is, which is how a plan changed in
        the portal shows without one. Everything it settles is settled the way
        a webhook settles it, once however often. Each call asks Stripe for a
        list or two, so an account may call it
        `SYNCS_PER_MINUTE` times a minute (`syncs`), well above the few retries
        the page makes after a payment.

        Raises:
            Refused: 503 without Stripe keys; 429 past the account's calls this minute; 404 for a checkout that is
                not this user's; 502 where Stripe fails.
        """
        self.billing_on()
        self.syncs.take(user.id)
        self.profile(user)
        with self.stripe_refusal():
            if session_id is not None:
                if not CHECKOUT_ID.fullmatch(session_id):
                    raise Refused(404, "No such checkout.")
                try:
                    checkout = self.stripe.get(f"/v1/checkout/sessions/{session_id}")
                except billing.StripeError as missing:
                    if missing.status == 404:
                        raise Refused(404, "No such checkout.") from missing
                    raise
                if checkout.get("client_reference_id") != user.id:
                    raise Refused(404, "No such checkout.")
                self.settle_checkout(checkout)
            self.settle_account(user.id)
        return self.me(user)

    def stripe_event(self, payload: bytes, signature: str) -> None:
        """Settle what a Stripe webhook reports, once however often it reports it.

        The event is taken only with Stripe's signature over the exact bytes
        received, made in the last five minutes (`billing.signed`), which is
        what keeps anyone else from reaching this. Even then it is only a hint:
        what it names is retrieved from Stripe and settled as it stands there,
        through what `sync` uses, by the kind of object it is; a checkout
        paid by a delayed method is settled again when its payment succeeds,
        and a refund or a dispute is recorded and logged for the operator,
        moving no credits (`settle_payment_reversal`). An invoice is settled
        only for the mail it may send (`settle_invoice`), so its events are
        taken and left unread while mail is off. An event not among
        `billing.EVENT_OBJECTS` is taken and left, and so is one naming an
        object Stripe does not find, with a WARNING.

        An event whose `livemode` is not the secret key's mode
        (`billing.key_livemode`) comes from an endpoint whose signing secret
        belongs to the other mode, whose objects this key can never read; it
        is logged as an ERROR and answered 500, so that Stripe keeps
        delivering it and its dashboard shows the endpoint failing, rather
        than every event being acknowledged and lost.

        Raises:
            Refused: 503 while billing is off; 413 for a body over `billing.WEBHOOK_LIMIT_BYTES`; 400 for a
                signature that does not verify; 500 for an event of the other mode than the key; 502 where Stripe
                fails, or an invoice's mail failed in a way a later delivery may not (`settle_invoice`). Stripe answers
                a 5xx by delivering the event again.
        """
        self.billing_on()
        if len(payload) > billing.WEBHOOK_LIMIT_BYTES:
            raise Refused(413, "A Stripe event can be up to 1 MB.")
        if not billing.signed(payload, signature, self.config.stripe_webhook_secret):
            raise Refused(400, "Bad signature.")
        try:
            event = json.loads(payload)
            kind, object_id = event["type"], event["data"]["object"]["id"]
        except (ValueError, KeyError, TypeError):
            raise Refused(400, "This is not a Stripe event.") from None
        key_live = billing.key_livemode(self.config.stripe_key)
        if isinstance(event.get("livemode"), bool) and key_live is not None and event["livemode"] != key_live:
            log.error(
                "Stripe event %s (%s) is from %s mode, but STRIPE_SECRET_KEY is a %s mode key: the webhook destination "
                "and the key are in different modes, so no event is settled until STRIPE_WEBHOOK_SECRET is the "
                "signing secret of the destination in the key's mode",
                event.get("id"), kind, "live" if event["livemode"] else "test", "live" if key_live else "test",
            )
            raise Refused(500, "This event is not from the mode of the account's key.")
        if kind not in billing.EVENT_OBJECTS or not isinstance(object_id, str) or not STRIPE_ID.fullmatch(object_id):
            return
        if billing.EVENT_OBJECTS[kind] == billing.INVOICES and not self.config.mail:
            return
        with self.stripe_refusal():
            try:
                found = self.stripe.get(f"{billing.EVENT_OBJECTS[kind]}/{object_id}")
            except billing.StripeError as missing:
                if missing.status == 404:
                    log.warning("Stripe event %s (%s) names %s, which Stripe does not find; nothing is settled: %s",
                                event.get("id"), kind, object_id, missing)
                    return
                raise
            settle = {
                "checkout.session": self.settle_checkout,
                "subscription": self.settle_subscription,
                "charge": self.settle_payment_reversal,
                "dispute": self.settle_payment_reversal,
                "invoice": self.settle_invoice,
            }.get(found.get("object", ""))
            if settle is not None:
                settle(found)

    def billing_profile(self, found: dict[str, Any], customer: str | None, user_id: str | None) -> dict[str, Any] | None:
        """The profile a Stripe object belongs to: the one that holds its customer, else the one its metadata names.

        A profile found by the metadata takes the customer only where it holds
        none (`stripe_customer=is.null`), so of two settles at once the first
        links it and the other reads that link. A profile that already holds
        another customer is not the object's: it settles nothing, and a
        WARNING names the object, its customer, the account, and the
        customer the account holds, for the operator to settle in Stripe.
        """
        if customer:
            rows = self.store.rows("profiles", stripe_customer=f"eq.{customer}")
            if rows:
                return rows[0]
        if not user_id or not is_id(user_id):
            return None
        rows = self.store.rows("profiles", id=f"eq.{user_id}")
        if not rows:
            return None
        if customer and rows[0].get("stripe_customer") is None:
            linked = self.store.update("profiles", {"stripe_customer": customer}, id=f"eq.{user_id}", stripe_customer="is.null")
            rows = linked or self.store.rows("profiles", id=f"eq.{user_id}")
        held = rows[0].get("stripe_customer") if rows else None
        if held not in (None, customer):
            log.warning(
                "Stripe %s %s is on customer %s, but account %s holds customer %s; nothing of it is settled",
                found.get("object"), found.get("id"), customer, user_id, held,
            )
            return None
        return rows[0] if rows else None

    def current_subscriptions(self, user_id: str, customer: str) -> list[dict[str, Any]]:
        """A customer's subscriptions as Stripe holds them now, newest first, with the account's current one settled.

        The current one is the newest under which the account has a plan,
        else the one its profile names, else there is none to settle. One list
        call answers both this and what the caller decides from it.
        """
        subscriptions = self.stripe.get("/v1/subscriptions", customer=customer, status="all", limit=10)["data"]
        followed = self.store.rows("profiles", id=f"eq.{user_id}", select="stripe_subscription")
        current = next((one for one in subscriptions if one.get("status") in billing.PLAN_STATUSES), None) or next(
            (one for one in subscriptions if followed and one["id"] == followed[0].get("stripe_subscription")), None
        )
        if current is not None:
            self.settle_subscription(current)
        return subscriptions

    def settle_account(self, user_id: str) -> None:
        """Settle an account's subscription from Stripe (`current_subscriptions`), where it has a Stripe customer."""
        rows = self.store.rows("profiles", id=f"eq.{user_id}", select="stripe_customer")
        customer = rows[0].get("stripe_customer") if rows else None
        if customer:
            self.current_subscriptions(user_id, customer)

    def settle_checkout(self, checkout: dict[str, Any]) -> None:
        """Settle a completed Checkout: a plan's subscription, or a top-up's credits.

        A top-up grants its pack's credits once per checkout, by the checkout's
        id, once it is paid: a delayed method (a bank debit) completes the
        checkout unpaid, and it is settled again when Stripe reports the
        payment succeeded. A checkout that is not complete, or names no
        account, settles nothing.

        A plan's checkout paid while its customer already has another
        subscription under which it has a plan (two checkouts that raced past
        `expire_plan_checkouts`) is settled all the same, since both were paid,
        and a WARNING names the account and both subscriptions for the
        operator, who decides in Stripe which to cancel and refund. A plan's
        checkout that carried a promotion is recorded once as its redemption,
        with what its first invoice was discounted (`promotion_redemptions`).

        A paid top-up for more than nothing then gets its receipt
        (`mail_top_up`), once by the checkout's id, after its credits are
        granted; a plan's checkout gets none, since its first invoice carries
        the plan's receipt (`settle_invoice`). The receipt never raises here:
        both the webhook and the page's return settle a checkout, so a failure
        worth trying again leaves no claim and the other of the two, or
        Stripe's next delivery, is the later try, and no failure of mail can
        stop or undo the credits.
        """
        if checkout.get("status") != "complete":
            return
        profile = self.billing_profile(checkout, checkout.get("customer"), checkout.get("client_reference_id"))
        if profile is None:
            return
        if checkout.get("mode") == "subscription" and checkout.get("subscription"):
            others = [
                one["id"]
                for one in self.stripe.get("/v1/subscriptions", customer=checkout["customer"], status="all", limit=10)["data"]
                if one.get("id") != checkout["subscription"] and one.get("status") in billing.PLAN_STATUSES
            ]
            if others:
                log.warning(
                    "Account %s already has Stripe subscription %s, and checkout %s started subscription %s beside it; "
                    "both bill until one is canceled in Stripe",
                    profile["id"], ", ".join(others), checkout["id"], checkout["subscription"],
                )
            self.record_redemption(checkout, profile["id"])
            self.settle_subscription(self.stripe.get(f"/v1/subscriptions/{checkout['subscription']}"))
        elif checkout.get("mode") == "payment" and checkout.get("payment_status") == "paid":
            credits = (checkout.get("metadata") or {}).get("credits", "")
            if credits.isdigit():
                self.store.rpc(
                    "moody_add_credits", p_user=profile["id"], p_delta=int(credits), p_reason="purchase", p_reference=checkout["id"]
                )
                self.mail_top_up(checkout, profile, int(credits))

    def mail_top_up(self, checkout: dict[str, Any], profile: dict[str, Any], credits: int) -> None:
        """Mail a paid top-up's receipt once, by its checkout's id; a failure is logged, never raised.

        The receipt names the pack as its Checkout line does (`pack_name`), the
        checkout's `amount_total` in its `currency`, and the day the checkout
        was opened (`created`), since a Checkout Session keeps no time of
        payment and a later try of the same mail has to say the same as the
        first, which Resend's idempotency key holds it to; it has no invoice
        number, and its button is the Billing page, as a top-up makes no
        invoice. One for nothing is not sent.
        """
        amount = int(checkout.get("amount_total") or 0)
        if not self.config.mail or amount <= 0:
            return
        message = mail.payment_received(self.config.site_url, str(profile.get("name") or ""), mail.Receipt(
            self.pack_name(credits), datetime.fromtimestamp(int(checkout.get("created") or time.time()), timezone.utc), amount,
            str(checkout.get("currency") or "usd"),
        ))
        try:
            self.mail_once("payment_received", str(checkout["id"]), profile["id"], str(profile.get("email") or ""), message)
        except Exception:
            log.exception("The receipt of top-up %s for account %s was not sent; a later settle tries again",
                          checkout.get("id"), profile.get("id"))

    def record_redemption(self, checkout: dict[str, Any], user_id: str) -> None:
        """Record a plan checkout's promotion once, by the checkout, with its first invoice's discount."""
        metadata = checkout.get("metadata") or {}
        promotion = metadata.get("promotion")
        if not promotion or not is_id(promotion) or not self.offers().migrated:
            return
        number = str(metadata.get("plan_version") or "1")
        self.store.upsert("promotion_redemptions", {
            "checkout": checkout["id"],
            "promotion_id": promotion,
            "user_id": user_id,
            "plan_id": metadata.get("plan") or "",
            "plan_version": int(number) if number.isdigit() else 1,
            "interval": metadata.get("interval") if metadata.get("interval") in billing.INTERVALS else "month",
            "subscription": checkout.get("subscription"),
            "discount_cents": max(int((checkout.get("total_details") or {}).get("amount_discount") or 0), 0),
        }, on_conflict="checkout")
        self.forget_offers()

    def offer_of_price(self, price: dict[str, Any]) -> billing.PriceOffer | None:
        """What a Stripe Price is among the offers: its plan's version and interval, or `None` for one of no plan.

        A Price is resolved by its id kept on a version, else its lookup key,
        else the plan and version its metadata names, else the plan alone,
        which is version 1: a Price made before versions existed.
        """
        book = self.offers()
        interval = (price.get("recurring") or {}).get("interval")
        amount = price.get("unit_amount")
        if interval not in billing.INTERVALS or not isinstance(amount, int):
            return None
        every = [one for versions in book.versions.values() for one in versions]
        found = next((one for one in every if price.get("id") and one.stripe_price(interval) == price.get("id")), None)
        if found is None and price.get("lookup_key"):
            found = next((one for one in every if one.lookup_key(interval) == price["lookup_key"]), None)
        metadata = price.get("metadata") or {}
        if found is None and metadata.get("plan"):
            number = str(metadata.get("plan_version") or "1")
            found = book.version(metadata["plan"], int(number) if number.isdigit() else 1)
        if found is None:
            return None
        return billing.PriceOffer(found.plan_id, found.version, interval, amount)

    def price_offer(self, price_id: str) -> billing.PriceOffer | None:
        """What a Price, by id, is among the offers (`offer_of_price`), read from Stripe once per process where its id is not kept."""
        if not STRIPE_ID.fullmatch(price_id):
            return None
        for versions in self.offers().versions.values():
            for one in versions:
                for interval in billing.INTERVALS:
                    if one.stripe_price(interval) == price_id and one.period_cents(interval) is not None:
                        return billing.PriceOffer(one.plan_id, one.version, interval, one.period_cents(interval) or 0)
        return self.offer_of_price(self.stripe.price_offer(price_id))

    def scheduled_change(self, subscription: dict[str, Any]) -> dict[str, Any] | None:
        """The change Stripe has scheduled on a subscription for its period's end: the plan, version, and interval, and when.

        It is read from the subscription's schedule: the first phase that
        starts later than now, by its first item's Price.
        """
        schedule = subscription.get("schedule")
        schedule_id = schedule.get("id") if isinstance(schedule, dict) else schedule
        if not schedule_id or not STRIPE_ID.fullmatch(schedule_id):
            return None
        phases = self.stripe.get(f"/v1/subscription_schedules/{schedule_id}").get("phases") or []
        now = time.time()
        for phase in phases:
            if int(phase.get("start_date") or 0) <= now or not phase.get("items"):
                continue
            price = phase["items"][0].get("price")
            offer = self.offer_of_price(price) if isinstance(price, dict) else self.price_offer(price or "")
            if offer is None:
                return None
            return {"plan": offer.plan, "version": offer.version, "interval": offer.interval, "at": billing.stamp(int(phase["start_date"]))}
        return None

    def settle_subscription(self, subscription: dict[str, Any]) -> None:
        """Bring an account's plan and its weekly allowance in line with its subscription (`billing.plan_state`).

        The plan is the version and interval of the subscription's Price
        (`offer_of_price`), and the change Stripe has scheduled for its
        period's end is kept beside it (`scheduled_change`). The allowance is
        that version's (`week_credits`), and none once the plan is cleared;
        the extra credits stay, and a switch of plans keeps what the week
        used, since the database counts the week from when the subscription
        began (`plan_started_at`), which a switch keeps. A subscription that
        ends clears the plan only where it is the one the profile follows, so
        an old subscription's last event does not clear a newer one's plan. A
        price that names a plan the offers do not have gives no plan. Before
        the pricing migration the profile has none of the version's or the
        week's columns, and only what it had before is written.
        """
        profile = self.billing_profile(
            subscription, subscription.get("customer"), (subscription.get("metadata") or {}).get("user_id")
        )
        if profile is None:
            return
        state = billing.plan_state(subscription)
        if state["plan"] is None and profile.get("stripe_subscription") not in (None, subscription["id"]):
            return
        book = self.offers()
        items = subscription.get("items", {}).get("data", [])
        price = (items[0].get("price") or {}) if items else {}
        offer = self.offer_of_price(price) if state["plan"] is not None and isinstance(price, dict) else None
        if state["plan"] is not None and offer is None:
            state = billing.plan_state({})
        if not book.migrated:
            self.store.update("profiles", {
                **{key: state[key] for key in ("plan", "plan_status", "plan_renews_at", "plan_ends")},
                "stripe_subscription": subscription["id"],
            }, id=f"eq.{profile['id']}")
            return
        change = self.scheduled_change(subscription) if state["plan"] is not None else None
        settled = {
            **state, "plan_version": offer.version if offer and state["plan"] else None, "plan_change": change,
            "stripe_subscription": subscription["id"],
        }
        settled["week_credits"] = self.week_credits(settled)
        self.store.update("profiles", settled, id=f"eq.{profile['id']}")


    def settle_payment_reversal(self, found: dict[str, Any]) -> None:
        """Log a refund or a dispute for the operator, and record a plan invoice's payment once it is lost; no credits move.

        No credits are taken back or given: a plan's invoice granted none (its
        allowance is weekly, `week_credits`), and a top-up's credits stay
        until the operator adjusts the balance by hand. A Charge counts as
        lost only where it is refunded in full (`refunded`, which Stripe
        leaves false for a partial refund,
        https://docs.stripe.com/api/charges/object.md); a partial refund is
        logged at WARNING with what was returned. A Dispute counts once it is
        closed `lost` (`charge.dispute.closed`); one still open is logged at
        WARNING, and one won is not logged. A lost payment's invoice is found
        through the invoice's payments
        (`billing.Stripe.invoice_of_payment_intent`), from the object's
        PaymentIntent, else its Charge's, and is recorded once in
        `payment_reversals`, where the pricing migration has made it; a
        WARNING names the payment and its invoice, or says no invoice made it
        (a top-up).
        """
        kind = found.get("object")
        if kind == "charge" and found.get("refunded") is not True:
            log.warning("Stripe charge %s was refunded in part (%s of %s cents); no credits move, so adjust the account by hand",
                        found.get("id"), found.get("amount_refunded"), found.get("amount"))
            return
        if kind == "dispute" and found.get("status") != "lost":
            if found.get("status") not in ("won", "warning_closed", "prevented"):
                log.warning("Stripe dispute %s of charge %s is %s; no credits move, so adjust the account by hand if it is lost",
                            found.get("id"), found.get("charge"), found.get("status"))
            return
        intent = found.get("payment_intent")
        intent = intent.get("id") if isinstance(intent, dict) else intent
        charge = found.get("charge")
        charge = charge.get("id") if isinstance(charge, dict) else charge
        if not intent and kind == "dispute" and isinstance(charge, str) and STRIPE_ID.fullmatch(charge):
            intent = self.stripe.get(f"/v1/charges/{charge}").get("payment_intent")
            intent = intent.get("id") if isinstance(intent, dict) else intent
        invoice_id = self.stripe.invoice_of_payment_intent(intent) if intent and STRIPE_ID.fullmatch(intent) else None
        if invoice_id and self.offers().migrated:
            try:
                self.store.insert(
                    "payment_reversals", {"invoice": invoice_id, "source": str(found.get("id")), "kind": "refund" if kind == "charge" else "dispute"},
                )
            except Taken:
                pass
        log.warning("Stripe %s %s reverses %s; no credits move, so adjust the account by hand", kind, found.get("id"),
                    f"invoice {invoice_id}" if invoice_id else "a payment no invoice made")

    # Mail (`mail.py`)

    def mail_once(self, template: str, key: str, user_id: str, to: str, message: mail.Message) -> bool:
        """Send a mail once for its template and key, to the account's address; whether this call sent it.

        The pair is claimed first, by inserting its row of `MAIL_SENDS`
        (`claim_mail`): a pair already claimed, sent, or failed sends nothing,
        so of two tries at once only one reaches Resend. The send carries
        `Idempotency-Key: <template>/<key>`, so a try that takes over a claim
        a dead container left (`claim_mail`) does not send a second copy of
        one Resend already took. Once sent, the row keeps Resend's id. A
        failure worth trying again (`mail.MailError.retry`) gives the claim
        back, so a later try takes it, and is raised for the caller to decide
        when that is; any other is kept on the row as `failed`, with its short
        reason, and logged as an ERROR, since the same mail would be refused
        again until the operator fixes what Resend said. Nothing is sent while
        mail is off, nor on a database without the send log's migration,
        which is logged as a WARNING for the operator. The row keeps no
        address and no part of the mail.

        Raises:
            mail.MailError: A failure worth trying again; nothing was sent and nothing is claimed.
        """
        if not self.config.mail or not to:
            return False
        try:
            claim = self.claim_mail(template, key, user_id)
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            log.warning("Mail %s for account %s is not sent: the mail_sends migration has not run", template, user_id)
            return False
        if claim is None:
            return False
        try:
            sent = self.resend.send(self.config.mail_from, to, message, f"{template}/{key}")
        except mail.MailError as failed:
            if failed.retry:
                self.store.delete(MAIL_SENDS, id=f"eq.{claim['id']}", status="eq.claimed")
                log.warning("Mail %s for account %s (%s) failed and will be tried again: %s", template, user_id, key, failed)
                raise
            self.store.update(MAIL_SENDS, {"status": "failed", "error": failed.detail}, id=f"eq.{claim['id']}")
            log.error("Mail %s for account %s (%s) was refused and will not be sent: %s; fix the Resend setup it names",
                      template, user_id, key, failed)
            return False
        self.store.update(MAIL_SENDS, {"status": "sent", "provider_id": sent[:100], "sent_at": now()}, id=f"eq.{claim['id']}")
        log.info("Mail %s sent to account %s (%s)", template, user_id, key)
        return True

    def claim_mail(self, template: str, key: str, user_id: str) -> dict[str, Any] | None:
        """Claim a mail's template and key by inserting its row of `MAIL_SENDS`, or `None` where another holds them.

        A claim still `claimed` after `MAIL_CLAIM_SECONDS` was left by a try
        that never finished (its container ended mid-send): it is deleted, by
        its id and while still claimed, and the pair claimed afresh, so of two
        tries taking it over only one gets it.
        """
        row = {"user_id": user_id, "template": template, "key": key, "status": "claimed"}
        try:
            return self.store.insert(MAIL_SENDS, row)
        except Taken:
            pass
        held = self.store.rows(MAIL_SENDS, template=f"eq.{template}", key=f"eq.{key}", limit="1")
        if not held or held[0].get("status") != "claimed":
            return None
        since = datetime.now(timezone.utc) - datetime.fromisoformat(str(held[0]["created_at"]))
        if since < timedelta(seconds=MAIL_CLAIM_SECONDS):
            return None
        self.store.delete(MAIL_SENDS, id=f"eq.{held[0]['id']}", status="eq.claimed")
        try:
            return self.store.insert(MAIL_SENDS, row)
        except Taken:
            return None

    def welcome(self, user: User, name: str) -> None:
        """Send a new account its welcome (`mail.welcome`), once; a failure of any kind is logged and goes no further.

        It runs off the request that read the profile first (`profile`), so it
        never raises into one. A failure worth trying again leaves no claim,
        but nothing tries it again: the welcome belongs to the first reading,
        which is past.
        """
        try:
            self.mail_once("welcome", user.id, user.id, user.email, mail.welcome(self.config.site_url, name))
        except Exception:
            log.exception("The welcome of account %s was not sent", user.id)

    def invoice_item(self, invoice: dict[str, Any]) -> str:
        """What an invoice is for, as a mail names it: its plan's Product name (`billing.product_name`), else Moody's plan.

        The plan is the one the Price of its first line that charges something
        belongs to (`price_offer`); a plan change's invoice says so.
        """
        lines = (invoice.get("lines") or {}).get("data") or []
        charged = next((line for line in lines if int(line.get("amount") or 0) > 0), lines[0] if lines else {})
        price = ((charged.get("pricing") or {}).get("price_details") or {}).get("price")
        price_id = price.get("id") if isinstance(price, dict) else price
        offer = self.price_offer(price_id) if isinstance(price_id, str) else None
        plan = self.offers().plans.get(offer.plan) if offer is not None else None
        item = (
            billing.product_name(str(plan.get("name") or offer.plan), self.brand(), offer.interval)
            if plan is not None and offer is not None else f"your {self.brand()} plan"
        )
        return f"{item} (plan change)" if invoice.get("billing_reason") == "subscription_update" else item

    def settle_invoice(self, invoice: dict[str, Any]) -> None:
        """Mail an account what Stripe holds of an invoice: a receipt once it is paid, or a note once its payment failed.

        The invoice is as Stripe holds it now, never as the event said. A
        receipt (`payment_received`) goes for one `paid` for more than nothing
        (`amount_paid`); a note (`payment_failed`) for one still `open` after
        at least one failed attempt, except the first invoice of a
        subscription (`subscription_create`), whose payer is at the Checkout
        and sees its refusal there. Each is sent once per invoice
        (`mail_once`), however often Stripe reports it or retries the
        payment. The account is the one that holds the invoice's customer
        (`billing_profile`), and the mail goes to the address its profile
        keeps, which is its sign-in address; Stripe's `customer_email` is
        never used. Nothing else is settled from an invoice.

        Raises:
            Refused: 502 where the mail failed in a way a later delivery may not, so Stripe delivers the event again.
        """
        status, attempts = invoice.get("status"), int(invoice.get("attempt_count") or 0)
        if status == "paid" and int(invoice.get("amount_paid") or 0) > 0:
            template = "payment_received"
        elif status == "open" and attempts > 0 and invoice.get("billing_reason") != "subscription_create":
            template = "payment_failed"
        else:
            return
        parent = (invoice.get("parent") or {}).get("subscription_details") or {}
        profile = self.billing_profile(invoice, invoice.get("customer"), (parent.get("metadata") or {}).get("user_id"))
        if profile is None:
            return
        site, name, currency = self.config.site_url, str(profile.get("name") or ""), str(invoice.get("currency") or "usd")
        item = self.invoice_item(invoice)
        if template == "payment_received":
            paid_at = (invoice.get("status_transitions") or {}).get("paid_at") or invoice.get("created") or time.time()
            message = mail.payment_received(site, name, mail.Receipt(
                item, datetime.fromtimestamp(int(paid_at), timezone.utc), int(invoice["amount_paid"]), currency,
                invoice.get("number"), invoice.get("hosted_invoice_url"),
            ))
        else:
            message = mail.payment_failed(site, name, item, int(invoice.get("amount_due") or 0), currency)
        try:
            self.mail_once(template, str(invoice["id"]), profile["id"], str(profile.get("email") or ""), message)
        except mail.MailError as failed:
            raise Refused(502, "The mail of this invoice was not sent yet. Deliver the event again.") from failed

    def sync_stripe_offers(self) -> dict[str, Any]:
        """Make in Stripe everything the offers sell now, and report each: Products, Prices, Coupons, and the portal.

        Each plan's Product is made or renamed to its name; each plan on
        sale's current version gets its month and year Prices; each running
        promotion its Coupon per interval, keyed `<promotion>:<interval>`, or
        for a fixed price its Coupon per plan it discounts now, keyed
        `<promotion>:<plan>:month`; and the portal its configuration.
        Every object is reported with whether it was made or found, and
        Stripe's reason where it was not, so the operator sees a missing
        permission of a restricted key before a person's checkout does. Last,
        the account's webhook endpoints are read (`billing.Stripe.webhook_endpoints`)
        and reported as kind `webhook`, key `events`: ok where an enabled
        endpoint to Moody's route sends every event the webhook settles
        (`billing.EVENT_OBJECTS`), else the events missing, or why they could
        not be read.
        """
        self.billing_on()
        book, now = self.offers(), self.clock()
        report: list[dict[str, Any]] = []

        def attempt(kind: str, key: str, action: Callable[[], str]) -> None:
            try:
                report.append({"kind": kind, "key": key, "id": action(), "ok": True, "error": None})
            except (billing.StripeError, ValueError, httpx.HTTPStatusError) as failed:
                log.warning("Stripe sync of %s %s failed: %s", kind, key, failed)
                detail = (
                    str(failed) if type(failed) is ValueError
                    else getattr(failed, "detail", None) or getattr(failed, "code", None) or type(failed).__name__
                )
                report.append({"kind": kind, "key": key, "id": None, "ok": False, "error": str(detail)})

        def product(plan: dict[str, Any], interval: str) -> str:
            made = self.stripe.plan_product(plan["id"], plan["name"], self.brand(), interval)
            self.stripe.rename_product(plan["id"], plan["name"], self.brand(), interval)
            return made

        def webhook() -> str:
            endpoints = self.stripe.webhook_endpoints()
            if not endpoints:
                raise ValueError(f"no enabled webhook endpoint sends to {billing.WEBHOOK_PATH}")
            sent = {event for one in endpoints for event in one.get("enabled_events") or []}
            missing = [] if "*" in sent else [event for event in billing.EVENT_OBJECTS if event not in sent]
            if missing:
                raise ValueError(f"missing: {', '.join(missing)}")
            return ",".join(str(one.get("id")) for one in endpoints)

        for plan in book.on_sale():
            version = book.current(plan["id"], now)
            for interval in billing.INTERVALS:
                if interval == "month" or (version is not None and version.period_cents(interval) is not None):
                    attempt("product", billing.plan_product(plan["id"], interval), lambda plan=plan, interval=interval: product(plan, interval))
                if version is not None and version.period_cents(interval) is not None:
                    attempt("price", version.lookup_key(interval),
                            lambda version=version, interval=interval: self.version_price(version, interval)["id"])
        for promotion in book.promotions:
            if not promotion.running(now):
                continue
            if promotion.prices is not None:
                for plan_id in book.fixed_prices(promotion, now) or {}:
                    attempt("coupon", f"{promotion.id}:{plan_id}:month",
                            lambda promotion=promotion, plan_id=plan_id: self.promotion_coupon(promotion, "month", plan_id))
                continue
            for interval in promotion.intervals:
                attempt("coupon", f"{promotion.id}:{interval}",
                        lambda promotion=promotion, interval=interval: self.promotion_coupon(promotion, interval))
        site = self.config.site_url
        attempt("portal", "configuration",
                lambda: self.stripe.portal_configuration(self.portal_products(), f"{site}/app/?settings=billing"))
        attempt("webhook", "events", webhook)
        self.forget_offers()
        return {"objects": report}

    # Projects

    @staticmethod
    def public_project(row: dict[str, Any]) -> dict[str, Any]:
        """A project as the API shows it, without its turn's bookkeeping, and with the branch its agent works on.

        The branch is named from the project's id (`agent_branch`), so the page shows it before the agent
        has made it. `style` is the video style it was started in (`projects.video_style`), under the name
        the page creates it with, or the empty string for none: the studio asks what a project with a style
        and no messages is about before anything is sent (`StyleQuestion.tsx`). `memory` is the project's
        switch of the account's memory, and is not there at all where the database has no memory yet, so the
        page offers no switch that could not be kept.
        """
        return {
            **{name: row.get(name) for name in PROJECT_FIELDS},
            # Whether its turns use the account's memory (`memory.py`); left out where the database has no memory yet
            **({"memory": row["memory"] is not False} if "memory" in row else {}),
            "style": row.get("video_style") or "",
            "agent_branch": agent_branch(row["id"]),
        }

    def projects(self, user: User) -> list[dict[str, Any]]:
        """The user's projects, most recently updated first."""
        rows = self.store.every("projects", user_id=f"eq.{user.id}", order="updated_at.desc")
        return [self.public_project(row) for row in rows]

    def owned_project(self, user: User, project_id: str) -> dict[str, Any]:
        """The user's project of that ID.

        Raises:
            Refused: 404 where there is none, which is also what another user's project is to this one.
        """
        rows = self.store.rows("projects", id=f"eq.{project_id}", user_id=f"eq.{user.id}") if is_id(project_id) else []
        if not rows:
            raise Refused(404, "No such project.")
        return rows[0]

    def create_project(
        self,
        user: User,
        name: str,
        discipline: str,
        project_format: str,
        github_repo: str | None = None,
        github_branch: str | None = None,
        guest: tuple[str, str] | None = None,
        style: str = "",
    ) -> dict[str, Any]:
        """Make a project of one of the catalog's disciplines, in one of its formats, with that format's first sections.

        A project made without a format, in a discipline that asks its kind, opens on the card that
        asks it (`opening_card`): the project's first event, written here with no turn and no model.

        A project may also be made with neither a name nor a discipline, as the studio makes one
        from the person's first message: it is named the catalog's `untitled` and has no discipline
        (the empty string) until its first message names it and finds its discipline and kind
        (`name_soon`, `naming.py`). A format without a discipline is refused, since a kind is one
        of a discipline's.

        With `github_repo`, the project starts linked to that repository (and `github_branch`, where
        given), which is checked as `link_repo` checks it before anything is made: what the studio's
        "Import from GitHub" makes.

        With `style`, the id of a video style the person chose on the landing page, the project keeps
        that style (`projects.video_style`, `style_of`), which its first turn's state names
        (`agent.Agent.chosen_style`).

        With `guest`, a guest reply's id and secret (`guest.py`), the project
        starts from the first reply the person was given before they signed
        in: it is checked before anything is made, the project takes the
        discipline and kind the reply was asked under where none is given here,
        and the database writes the person's words and the reply as its first
        two events and deletes the reply, once (`moody_claim_guest_reply`). The
        project is then named from the words as a first message names one
        (`name_soon`), and its first real turn continues from the two events
        (`agent.recap`). A claim that loses a race to another leaves no
        project behind. The project keeps the style the reply was asked with
        where none is given here.

        Raises:
            Refused: 400 for a discipline the catalog does not have, a format its discipline does not, or a
                video style the catalog does not have; for a repository, what `link_repo` refuses; for a guest reply, 404 where it is unknown, its
                secret wrong, or it expired, failed, or was claimed, and 409 while it is still being written.
        """
        video_style = style_of(style)
        claimed = self.guest_reply(guest) if guest is not None else None
        if claimed is not None and not discipline:
            discipline, project_format = claimed["discipline"], claimed["format"]
        if claimed is not None and video_style is None:
            video_style = claimed.get("video_style") or None
        offered = self.catalog.disciplines.get(discipline) if discipline else {"name": "A project", "formats": []}
        if offered is None:
            raise Refused(400, "Unknown discipline.")
        if project_format and project_format not in offered["formats"]:
            raise Refused(400, f"{offered['name']} has no format {project_format!r}.")
        self.me(user)
        linked = self.readable_repo(user, github_repo, github_branch) if github_repo else (None, None)
        row = self.store.insert(
            "projects",
            {
                "user_id": user.id,
                "name": " ".join(name.split())[:120] or self.catalog.untitled,
                "discipline": discipline,
                "format": project_format,
                "library_sections": default_sections(offered, project_format),
                "github_repo": linked[0],
                "github_repos": [linked[0]] if linked[0] else [],
                "github_branch": linked[1],
                "video_style": video_style,
            },
        )
        if guest is not None and claimed is not None:
            try:
                self.store.rpc(
                    "moody_claim_guest_reply",
                    p_id=guest[0],
                    p_secret_hash=secret_hash(guest[1]),
                    p_user=user.id,
                    p_project=row["id"],
                )
            except Refused:
                self.store.delete("projects", id=f"eq.{row['id']}")
                raise
            self.name_soon(row, claimed["prompt"])
            return self.public_project(row)
        card = None if project_format else self.opening_card(offered)
        if card is not None:
            self.add_event(row["id"], None, "ui", card)
        return self.public_project(row)

    def guest_reply(self, guest: tuple[str, str]) -> dict[str, Any]:
        """A finished guest reply a project may start from, by its id and secret, before anything is made of it.

        Raises:
            Refused: 404 for an unknown id, a wrong secret, or a reply expired, failed, or claimed; 409 while
                it is still being written.
        """
        reply_id, secret = guest
        rows = (
            self.store.rows(
                "guest_replies",
                id=f"eq.{reply_id}",
                secret_hash=f"eq.{secret_hash(secret)}",
                expires_at=f"gte.{now()}",
                select="prompt,discipline,format,video_style,status",
            )
            if is_id(reply_id) and secret
            else []
        )
        if not rows or rows[0]["status"] == "failed":
            raise Refused(*Store.REFUSALS["guest_reply_gone"])
        if rows[0]["status"] != "done":
            raise Refused(*Store.REFUSALS["guest_reply_writing"])
        return rows[0]

    def opening_card(self, discipline: dict[str, Any]) -> dict[str, Any] | None:
        """The card that asks a new project's kind, as its `ui` event, or nothing for a discipline that does not ask.

        A discipline asks where the catalog gives it an `opening`, the card's
        title, and formats to choose from. The card is one `pick` of the
        formats, in the catalog's order, each with the line and the icon its
        `kinds` entry names: the icon is looked up in the catalog's `icons`
        and left out where there is none. Choosing locks the card (`instant`), and `sets`
        names what of the project the choice sets, which is also the pick's
        id, so the message that locks it carries `{format: <the kind>}`
        (`chosen_kind`). The card is built and checked as any other is
        (`genui.card`), so it is one the page renders.

        Raises:
            genui.Invalid: The catalog describes a card the catalog of cards does not allow.
        """
        formats = discipline.get("formats") or []
        if not discipline.get("opening") or not formats:
            return None
        icons = self.catalog.data.get("icons", {})
        options = []
        for name in formats:
            kind = discipline.get("kinds", {}).get(name, {})
            option = {"value": name, "label": name}
            if kind.get("note"):
                option["note"] = kind["note"]
            if icons.get(kind.get("icon")):
                option["icon"] = icons[kind["icon"]]
            options.append(option)
        spec = {"type": "pick", "id": KIND_FIELD, "options": options}
        data, _ = genui.card(
            genui.catalog(), uuid.uuid4().hex[:12], discipline["opening"], spec, None, None, True, None, {}, instant=True
        )
        return {**data, "sets": KIND_FIELD, "media": []}

    def chosen_kind(self, project: dict[str, Any], card: dict[str, Any], value: Any) -> str | None:
        """The kind a message that locks a card chooses for the project, or nothing where the card sets none.

        Raises:
            Refused: 400 for a kind the project's discipline does not offer.
        """
        if card.get("sets") != KIND_FIELD:
            return None
        discipline = self.catalog.disciplines.get(project["discipline"], {})
        chosen = value.get(KIND_FIELD) if isinstance(value, dict) else None
        if not isinstance(chosen, str) or chosen not in discipline.get("formats", []):
            raise Refused(400, f"{discipline.get('name', project['discipline'])} has no format {chosen!r}.")
        return chosen

    @staticmethod
    def chosen_style(card: dict[str, Any], value: Any) -> str | None:
        """The library's video style a message that locks a card picks on its style picker, or nothing where it picks none.

        The style is the card's answer (`genui.style_answer`) looked up in the
        catalog (`style_of`), so only the catalog's own id is kept, as for a
        style a project is made with; a style of the person's own sets nothing.

        Raises:
            Refused: 400 for a style the catalog does not have.
        """
        answer = genui.style_answer(card, value)
        picked = answer.get("id") if answer is not None else None
        return style_of(picked) if isinstance(picked, str) else None

    def set_kind(self, project: dict[str, Any], chosen: str) -> None:
        """Make a project one of its discipline's kinds, with that kind's first sections where the library is untouched."""
        discipline = self.catalog.disciplines.get(project["discipline"], {})
        changes: dict[str, Any] = {"format": chosen, "updated_at": now()}
        untouched = project["library_sections"] == default_sections(discipline, project["format"])
        if untouched and not self.project_assets(project):
            changes["library_sections"] = default_sections(discipline, chosen)
        self.store.update("projects", changes, id=f"eq.{project['id']}")

    def update_project(
        self,
        user: User,
        project_id: str,
        name: str | None = None,
        pinned: bool | None = None,
        library_sections: list[str] | None = None,
        permissions: dict[str, Any] | None = None,
        uses_memory: bool | None = None,
    ) -> dict[str, Any]:
        """Rename the user's project, pin or unpin it, set its library's sections, set what its agent may do unasked, or switch its memory.

        Pinning leaves `updated_at` as it was, so a project keeps its place
        among the recent ones when it is pinned, and so does a change of
        permissions or of its memory switch. `permissions` is the whole of
        them, `{tool: "always"}`: a tool left out is one the agent asks about
        again. `uses_memory` is whether its turns use the account's memory
        (`projects.memory`), read as each turn begins, and whether other
        sessions and the learner may read it. Turning it off forgets what was
        learned there (the database's trigger); turning it on again first
        leaves what was written meanwhile unread (`skip_learning`).

        Raises:
            Refused: 400 for a name that is blank, or permissions that are not a tool's name to `always`; 503 for
                the memory switch where its migration has not run.
        """
        row = self.owned_project(user, project_id)
        changes: dict[str, Any] = {}
        if permissions is not None:
            if len(permissions) > 64 or any(
                not isinstance(tool, str) or not TOOL_NAME.fullmatch(tool) or value != ALWAYS
                for tool, value in permissions.items()
            ):
                raise Refused(400, f'Permissions name a tool and say "{ALWAYS}" for it.')
            changes["permissions"] = permissions
        if name is not None:
            cleaned = " ".join(name.split())[:120]
            if not cleaned:
                raise Refused(400, "A project needs a name.")
            changes["name"] = cleaned
        if library_sections is not None:
            changes["library_sections"] = clean_sections(library_sections)
        if changes.keys() - {"permissions"}:
            changes["updated_at"] = now()
        if pinned is not None:
            changes["pinned"] = pinned
        if uses_memory is not None:
            changes["memory"] = uses_memory
        if not changes:
            return self.public_project(row)
        with self.memory_write() if "memory" in changes else nullcontext():
            if changes.get("memory") and row.get("memory") is False:
                self.skip_learning(user.id, row["id"])
            return self.public_project(self.store.update("projects", changes, id=f"eq.{row['id']}")[0])

    def delete_project(self, user: User, project_id: str) -> None:
        """Delete the user's project, with its turn ended, its engines and workspace stopped, and its library's files removed.

        Its socials go with its row, and the webhooks Moody made for them on
        Discord's page are deleted there first (`forget_social_webhook`), as
        disconnecting each would, as is its Upload-Post profile where the
        deployment has Upload-Post (`forget_profile`); what Discord or
        Upload-Post does not delete is logged and the project is deleted all
        the same. Its ad accounts and its Pipeboard user's id go with its row
        too; Pipeboard has no call that deletes the user (`pipeboard.py`).
        """
        row = self.owned_project(user, project_id)
        self.store.rpc("moody_stop_turn", p_project=row["id"], p_user=user.id, p_stale_seconds=0)
        for social in self.social_rows(user.id, row["id"]):
            self.forget_social_webhook(social)
        self.forget_profile(row["id"])
        engines = self.store.rows(
            "sessions", project_id=f"eq.{row['id']}", user_id=f"eq.{user.id}", status=f"in.({','.join(OPEN)})"
        )
        for engine in engines:
            self.stop_row(engine)
        self.store.remove_prefix(LIBRARY_BUCKET, f"{user.id}/{row['id']}")
        self.store.delete("projects", id=f"eq.{row['id']}", user_id=f"eq.{user.id}")

    def mark_seen(self, user: User, project_id: str, timezone: str | None = None) -> dict[str, Any]:
        """Clear what the user's project asks of their attention, as the page does once they look at it.

        A project's `attention` is kept by the database as its log is written
        (`input` while the agent waits for the person, `done` once a turn ends
        without waiting), so the sidebar knows on every device which sessions
        need the person. Looking at the session is what answers either, so
        this clears it, and leaves `updated_at`, which orders the sidebar, as
        it was. The call is also the page saying the person is there
        (`note_presence`), with the time zone of their browser where it sends
        one.
        """
        row = self.owned_project(user, project_id)
        self.note_presence(user.id, timezone)
        if row["attention"] is None:
            return self.public_project(row)
        return self.public_project(self.store.update("projects", {"attention": None}, id=f"eq.{row['id']}")[0])

    def note_presence(self, user_id: str, zone: str | None = None) -> None:
        """Record that the person is here now (`profiles.last_seen_at`), at most once a minute.

        What `away.py` calls an absence is counted from it, so being here also
        clears the time drawn for its next visit. `zone` is the browser's IANA
        time zone, kept where the host knows it (`away.zone_name`). The minute
        is held here and in the write's own filter, since each container keeps
        its own note. A write that fails, a database without the columns among
        them, is logged and costs the request nothing.
        """
        moment = time.monotonic()
        if moment - self._present.get(user_id, -PRESENCE_SECONDS) < PRESENCE_SECONDS:
            return
        self._present[user_id] = moment
        current = datetime.now(timezone.utc)
        earlier = (current - timedelta(seconds=PRESENCE_SECONDS)).strftime("%Y-%m-%dT%H:%M:%SZ")
        written = {"last_seen_at": current.isoformat(), "away_next_at": None, "away_rests": False}
        if known := away.zone_name(zone):
            written["timezone"] = known
        try:
            self.store.update(
                "profiles", written, id=f"eq.{user_id}", **{"or": f"(last_seen_at.is.null,last_seen_at.lt.{earlier})"}
            )
        except Exception:
            log.debug("presence could not be recorded", exc_info=True)

    def touch(self, project_id: str) -> None:
        """Mark a project changed now, which moves it to the top of its user's recent projects."""
        self.store.update("projects", {"updated_at": now()}, id=f"eq.{project_id}")

    # Engines: a project's sessions

    def engines(self, user: User, project_id: str, links: bool = False) -> list[dict[str, Any]]:
        """The project's open engines, then its ten most recent that are over, never the agent's workspace.

        With `links`, a running engine that streams more than its desktop reports each picture
        with a fresh link (`streams`): what the page that lists the engines opens them with. Minting
        one counts as use of the session, so nothing else asks for them. The page's listing also
        reports the clone a running Unreal engine made as it started (`clone`), which it reads on
        the same occasion.
        """
        row = self.owned_project(user, project_id)
        scope = {"user_id": f"eq.{user.id}", "project_id": f"eq.{row['id']}", "app": f"neq.{WORKSPACE}", "order": "created_at.desc"}
        active = self.store.rows("sessions", **scope, status=f"in.({','.join(OPEN)})")
        over = self.store.rows("sessions", **scope, status="in.(ended,failed)", limit="10")
        listed = []
        for session in active + over:
            shown = self.public(session)
            streams = self.streams(session) if links else None
            if streams:
                shown["streams"] = streams
            clone = self.clone_state(session) if links else None
            if clone:
                shown["clone"] = clone
            listed.append(shown)
        return listed

    def clone_state(self, row: dict[str, Any]) -> dict[str, Any] | None:
        """What a running Unreal engine reports of the clone it made as it started, or nothing.

        Nothing for any other engine, for one whose machine made no clone or cannot say (a launcher
        without `clone_status`), and for an answer that is not the machine's contract, `{state:
        "cloning" | "done" | "failed", path, detail}`.
        """
        if row["app"] != "unreal" or row["status"] != "running":
            return None
        try:
            found = self.launcher.clone_status(row["sandbox_id"])
        except (Exception, SystemExit):
            # The launcher module reports a session it cannot read with SystemExit, as its command line does
            return None
        if not isinstance(found, dict) or found.get("state") not in CLONE_STATES:
            return None
        return {"state": found["state"], "path": str(found.get("path") or ""), "detail": str(found.get("detail") or "")}

    def engine_clone(self, user: User, project_id: str, session_id: str) -> dict[str, Any] | None:
        """What one of the project's engines reports of its clone (`clone_state`)."""
        return self.clone_state(self.project_engine(user, project_id, session_id))

    def start_engine(
        self, user: User, project_id: str, app: str, tier: str, region: str, by_person: bool = False
    ) -> dict[str, Any]:
        """Start an engine for the user's project: a session that opens in the project's folder (`start`).

        `by_person` is the page's start, which no growth run stops.
        """
        row = self.owned_project(user, project_id)
        engine = self.start(user, app, tier, region, project_id=row["id"])
        if not by_person:
            self.growth_keep_machine(row["id"], engine["id"])
        return engine

    def project_engine(self, user: User, project_id: str, session_id: str) -> dict[str, Any]:
        """One of the project's engines.

        Raises:
            Refused: 404 for a session that is not this project's.
        """
        row = self.owned(user, session_id)
        if row.get("project_id") != project_id:
            raise Refused(404, "No such engine in this project.")
        return row

    def running_engine(self, user: User, project_id: str, session_id: str) -> dict[str, Any]:
        """One of the project's engines that is running on a machine.

        Raises:
            Refused: 404 for a session that is not this project's, 409 for one that is not running.
        """
        row = self.project_engine(user, project_id, session_id)
        if row["status"] != "running":
            raise Refused(409, f"That engine is {row['status']}, not running.")
        return row

    def engine_clock(self, user: User, project_id: str, session_id: str) -> dict[str, str | None]:
        """When one of the project's running engines stops for being unused, and when it reaches its time limit.

        Read from its machine (`Launcher.clock`), which reading does not count as use of: a page
        that asked on a timer would otherwise keep the machine it shows from ever stopping.
        `idle_stop_at` is that moment as the machine's idle clock stands now, and nothing where the
        machine cannot say or never stops for being unused; `limit_at` is the machine's own count
        to its time limit where it gives one, and else the one from when it came up (`limit_at`).

        Raises:
            Refused: 404 for a session that is not this project's, 409 for one that is not running.
        """
        row = self.running_engine(user, project_id, session_id)
        return self.clock_of(row)

    def clock_of(self, row: dict[str, Any]) -> dict[str, str | None]:
        """A running engine's clock (`engine_clock`), read from its machine."""
        read = self.launcher.clock(row["sandbox_id"])
        moment = datetime.now(timezone.utc)
        idle_stop_at = None
        limit_at = self.limit_at(row)
        if isinstance(read, dict):
            idle, timeout = read.get("idle_seconds"), read.get("idle_timeout")
            if isinstance(idle, int) and isinstance(timeout, int) and timeout > 0:
                idle_stop_at = (moment + timedelta(seconds=max(0, timeout - idle))).isoformat()
            left = read.get("lifetime_left")
            if isinstance(left, int):
                limit_at = (moment + timedelta(seconds=max(0, left))).isoformat()
        return {"idle_stop_at": idle_stop_at, "limit_at": limit_at}

    def keep_engine(self, user: User, project_id: str, session_id: str) -> dict[str, str | None]:
        """Count this moment as use of one of the project's running engines, and return its clock after.

        What the person's "I'm here" sends when the page says the machine is about to stop for
        being unused. A command run in the session is use of it (`Launcher.exec` runs through
        `selkies-modal-run`, which marks it), so the machine's idle clock starts over.

        Raises:
            Refused: 404 for a session that is not this project's, 409 for one that is not running.
        """
        row = self.running_engine(user, project_id, session_id)
        self.launcher.exec(row["sandbox_id"], "true", KEEP_SECONDS)
        return self.clock_of(row)

    # The agent's workspace

    def workspace(self, user: User, project_id: str) -> dict[str, Any]:
        """The project's workspace as it stands, asked for where none is open.

        The workspace is the computer a project's agent runs its own commands
        on (ffmpeg, Python, `treg`, the connected services through the relay),
        so that nothing it does for itself starts one of the apps: a session of
        the app `WORKSPACE`, on the image, tier, and region the catalog's
        `workspace` entry names, charged by the minute at its tier's price as
        every machine is (`minute_credits`, the margin of `compute`), and
        stopped as one is when the account's credits run out (`reconcile`). It
        opens in the project's folder as an engine does. No person starts,
        lists, or sees it: the apps the API starts are the catalog's apps, no
        route that names a session finds it (`owned`), no listing shows it
        (`list`, `engines`, `open_machines`), no event announces it, and the end
        of a turn does not raise it as open (`agent.Agent.open_engines`). It
        stops itself when unused, as every machine does, and the next ask
        starts another, which is not started again at its time limit either
        (`successor`).

        It is one per project however many of the control plane's containers
        ask at once. The open one is read first; where there is none the
        database is asked (`moody_request_session`), which answers every ask of
        the project after the first with the session the first made, and gives
        a new session the id its ask named. Only the ask whose own id comes back
        hands the start to a job, so two asks never start two machines. The
        workspaces run in a pool of their own (`Config.workspace_capacity`),
        queued past it, and an account has at most
        `Config.workspace_per_account` open at once.

        A running row whose machine has already ended (it stopped for being
        unused a moment before the reconciler looked) is closed as the
        reconciler closes one (`ended_reason`), and another is asked for, so a
        command never goes to a machine that is gone.

        A new one opens for any account whose credits pay a minute of it, the
        free sign-up credits included: it is a machine without a GPU, charged by
        the minute at its tier's price as every machine is, and the agent makes
        every file it builds with code there (a PDF, a document, an archive),
        so no plan is asked for it (`paid_for` gates the cloud engines and video
        alone). An account whose credits do not pay a minute of it is
        refused a new one by the database (`insufficient_credits`), which the
        agent is told as it is told every spend refused at a balance of nothing
        (`OUT_OF_CREDITS_CALL`); one already open is handed back as it stands.

        Raises:
            Refused: 404 for a project that is not the user's, 409 where the account has open all the
                workspaces it may, or 402 (`OUT_OF_CREDITS_CALL`) where its credits do not pay a minute of a
                new one.
        """
        project = self.owned_project(user, project_id)
        rows = self.store.rows(
            "sessions", project_id=f"eq.{project['id']}", app=f"eq.{WORKSPACE}", status=f"in.({','.join(OPEN)})"
        )
        if rows and rows[0]["status"] == "running":
            status = self.launcher.state(rows[0]["sandbox_id"])
            if status is None:
                return rows[0]
            reason, crashed = ended_reason(status)
            self.store.rpc("moody_end_session", p_session=rows[0]["id"], p_reason=reason, p_failed=crashed)
        elif rows:
            return rows[0]
        entry = self.catalog.workspace
        asked = str(uuid.uuid4())
        try:
            row = self.store.rpc(
                "moody_request_session",
                p_user=user.id,
                p_app=WORKSPACE,
                p_tier=entry["tier"],
                p_region=entry["region"],
                p_credits_per_minute=self.minute_credits(entry["tier"]),
                p_capacity=self.config.workspace_capacity,
                p_project=project["id"],
                p_account_seats=self.config.workspace_per_account,
                p_id=asked,
            )
        except Refused as refused:
            if refused.message == Store.REFUSALS["insufficient_credits"][1]:
                raise Refused(402, OUT_OF_CREDITS_CALL) from None
            raise
        if row["id"] == asked:
            self.growth_keep_machine(project["id"], row["id"])
            if row["status"] == "starting":
                self.jobs.start(row["id"])
        return row

    def workspace_row(self, user: User, session_id: str) -> dict[str, Any]:
        """One of the user's workspace sessions by its id, as it stands now, for a wait on its start.

        Raises:
            Refused: 404 where the user has no workspace of that id.
        """
        rows = self.store.rows("sessions", id=f"eq.{session_id}", user_id=f"eq.{user.id}", app=f"eq.{WORKSPACE}")
        if not rows:
            raise Refused(404, "No such workspace.")
        return rows[0]

    def running_unreal(self, user: User, project_id: str, session_id: str) -> dict[str, Any]:
        """One of the project's engines that runs Unreal Engine.

        Raises:
            Refused: 404 for a session that is not this project's, 409 for one that is not a running
                Unreal engine, saying how to start one.
        """
        try:
            row = self.project_engine(user, project_id, session_id)
        except Refused as refused:
            raise Refused(404, f"No such engine in this project. {self.start_unreal_hint()}") from refused
        if row["app"] != "unreal" or row["status"] != "running":
            what = "is not Unreal Engine" if row["app"] != "unreal" else f"is {row['status']}, not running"
            raise Refused(409, f"That engine {what}. {self.start_unreal_hint()}")
        return row

    def unreal_tiers(self) -> list[str]:
        """The tiers Unreal Engine starts on here, the one it starts on unless another is named first (`Catalog.unreal_tiers`)."""
        return self.catalog.unreal_tiers(self.config.tiers)

    def editor_tiers(self) -> list[str]:
        """The tiers Unreal Engine starts on here with the Unreal Editor's picture, the cheapest first (`Catalog.editor_tiers`)."""
        return self.catalog.editor_tiers(self.config.tiers)

    def start_unreal_hint(self) -> str:
        """How an Unreal engine is started, for a refusal that needs one: on which tiers, the default first."""
        tiers = self.unreal_tiers()
        if not tiers:
            return "Start Unreal Engine first; no machine that runs it is switched on here yet."
        return f"Start Unreal Engine first (on {', '.join(tiers)})."

    def unreal_projects(self, user: User, project_id: str, session_id: str, quick: bool = False) -> list[dict[str, Any]]:
        """The Unreal projects in a running Unreal engine's workspace, each with how the engine opens it.

        `quick` asks only what the projects' descriptors say, leaving out their
        sizes and Git LFS state, which walk every file on the Volume: opening a
        project and the listing at the start of a turn need no more, and on a
        project of thousands of assets the full description takes minutes.

        Raises:
            Refused: as `running_unreal` does, and 502 where the machine could not be read.
        """
        row = self.running_unreal(user, project_id, session_id)
        version = self.catalog.apps["unreal"]["version"]
        try:
            found = self.launcher.unreal_projects(row["sandbox_id"], quick=quick) if quick else self.launcher.unreal_projects(row["sandbox_id"])
        except (Exception, SystemExit) as error:
            raise Refused(502, f"The engine could not list its projects: {error}") from error
        return [unreal.found_project(raw, version) for raw in found if isinstance(raw, dict)]

    def engine_project_files(self, user: User, project_id: str, session_id: str) -> list[dict[str, Any]]:
        """The project files of a running engine's own app in its workspace, as its machine lists them (`projects`).

        Raises:
            Refused: as `running_engine` does, and 502 where the machine could not be read.
        """
        row = self.running_engine(user, project_id, session_id)
        try:
            found = self.launcher.projects(row["sandbox_id"], row["app"])
        except (Exception, SystemExit) as error:
            raise Refused(502, f"The engine could not list its project files: {error}") from error
        return [entry for entry in found if isinstance(entry, dict)]

    # Engines in the person's browser: the page's side of what `browser.py` asks of it

    def browser_app(self, app: str) -> dict[str, Any]:
        """The catalog's entry of an app the person's page runs in their tab: a build for the browser, or a game.

        Raises:
            Refused: 400 for any other app.
        """
        if app not in self.catalog.tab_apps:
            raise Refused(400, f"{self.catalog.apps.get(app, {}).get('name', app)} has no build that runs in a browser.")
        return self.catalog.apps[app]

    @staticmethod
    def browser_path(project: dict[str, Any], app: str, name: str) -> str:
        """Where a file of a project's engine in the browser is kept in the bucket, by the app and the file's name."""
        return f"{project['user_id']}/{project['id']}/{BROWSER_FILES}/{app}/{safe_name(name)}"

    def browser_state(self, user: User, project_id: str, app: str, state: str, error: str | None = None) -> None:
        """Record what the page says its engine of an app is: `ready`, `closed`, or `failed`, with why.

        The newest of an app's `browser_state` events is what the agent knows
        of that engine (`browser.Page.known`).

        Raises:
            Refused: 400 for an app with no build for the browser or a state that is none of
                `BROWSER_STATES`, 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        self.browser_app(app)
        if state not in BROWSER_STATES:
            raise Refused(400, f"An engine in the browser is one of {', '.join(BROWSER_STATES)}.")
        said: dict[str, Any] = {"app": app, "state": state}
        if error:
            said["error"] = error[:BROWSER_ERROR_CHARACTERS]
        self.add_event(project["id"], None, "browser_state", said)

    def browser_request(self, project: dict[str, Any], request: str) -> dict[str, Any]:
        """The event by which the agent asked a page of the project for something, by the request's id.

        Raises:
            Refused: 404 for an id the project's log does not hold.
        """
        found = (
            self.browser_events(project["id"], "eq.browser_request", request) if BROWSER_REQUEST.fullmatch(request) else []
        )
        if not found:
            raise Refused(404, "This project's agent made no such request.")
        return found[0]

    def browser_events(self, project_id: str, kinds: str, request: str) -> list[dict[str, Any]]:
        """The events of a project that carry a request's id, of the kinds a filter names, oldest first."""
        return self.store.rows(
            "project_events", project_id=f"eq.{project_id}", kind=kinds, order="id.asc", **{"data->>request": f"eq.{request}"}
        )

    def claim_browser_request(self, user: User, project_id: str, request: str, client: str) -> bool:
        """Take a request for the page that names itself `client`; returns whether that page holds it.

        A project may be open in several tabs, each polling the same log, and
        a command must run in one of them. So a page claims a request before
        it acts on it, and the claim is a `browser_claim` event of which the
        database keeps one per request (a unique index): whichever insert
        lands first stands, and this reads back who that was. The same page
        asking again is told it holds the request, so a claim whose answer
        was lost on the way is safe to repeat.

        A request is there to be claimed only while the turn that asked is
        the project's running turn. Once that turn is over its tool is no
        longer waiting, so an answer would reach nobody, and a page that
        reads an old log must not run what a turn asked for yesterday. A turn
        the person has told to stop still runs until its worker hears of it,
        and its request is claimed like any other: were it refused, the tool
        that still waits would take the page for gone.

        Raises:
            Refused: 400 for a client that is not a name a page may take, 404 for a project that is not
                the user's or a request its log does not hold.
        """
        project = self.owned_project(user, project_id)
        asked = self.browser_request(project, request)
        if not 0 < len(client) <= BROWSER_CLIENT_CHARACTERS or client == BROWSER_NO_PAGE:
            raise Refused(400, f"client names the page that claims, in 1 to {BROWSER_CLIENT_CHARACTERS} characters of its own.")
        held = self.browser_events(project["id"], "eq.browser_claim", request)
        if not held:
            if asked["turn_id"] is None or asked["turn_id"] != project.get("turn_id") or not self.turn_running(project):
                return False
            try:
                self.add_event(project["id"], asked["turn_id"], "browser_claim", {"request": request, "client": client})
                return True
            except Taken:
                held = self.browser_events(project["id"], "eq.browser_claim", request)
        return bool(held) and held[0]["data"].get("client") == client

    def answer_browser_request(
        self,
        user: User,
        project_id: str,
        request: str,
        client: str,
        ok: bool,
        result: Any = None,
        error: str | None = None,
        files: list[str] | None = None,
    ) -> None:
        """Record the answer of the page that holds a request, once: a `browser_result` event the agent's tool reads.

        What is kept is bounded, since it goes into the log and from there to
        the model: the result as JSON, the error's length, and how many files
        the answer names (the first `BROWSER_RESULT_FILES`), each a name the
        page uploaded under (`put_browser_file`) and made safe the same way.

        Raises:
            Refused: 404 for a project that is not the user's or a request its log does not hold, 409
                for a page that does not hold the request or a request already answered, 400 for a
                result that is not JSON, 413 for one over `BROWSER_RESULT_LIMIT_BYTES`.
        """
        project = self.owned_project(user, project_id)
        asked = self.browser_request(project, request)
        held = self.browser_events(project["id"], "eq.browser_claim", request)
        if not held or client == BROWSER_NO_PAGE or held[0]["data"].get("client") != client:
            raise Refused(409, "This page does not hold that request: another page claimed it, or none did.")
        answer: dict[str, Any] = {"request": request, "ok": bool(ok)}
        if result is not None:
            try:
                size = len(json.dumps(result, allow_nan=False).encode())
            except (TypeError, ValueError):
                raise Refused(400, "A result is JSON.") from None
            if size > BROWSER_RESULT_LIMIT_BYTES:
                raise Refused(413, f"A result can be up to {BROWSER_RESULT_LIMIT_BYTES // 1024} KB; send a file for more.")
            answer["result"] = result
        if error is not None:
            answer["error"] = error[:BROWSER_ERROR_CHARACTERS]
        if files is not None:
            answer["files"] = [safe_name(name) for name in files[:BROWSER_RESULT_FILES]]
        if self.browser_events(project["id"], "eq.browser_result", request):
            raise Refused(409, "That request is already answered.")
        try:
            self.add_event(project["id"], asked["turn_id"], "browser_result", answer)
        except Taken:
            raise Refused(409, "That request is already answered.") from None

    def put_browser_file(
        self, user: User, project_id: str, app: str, name: str, content_type: str, data: bytes
    ) -> dict[str, Any]:
        """Keep a file the page sends for its engine of an app, under the name given, replacing what was there.

        The page sends what the agent asked to see (a screenshot, an export),
        which an answer then names, and what it keeps for itself between
        visits: the project file it saved and the manifest of what it holds.

        Raises:
            Refused: 400 for an empty file or an app with no build for the browser, 404 for a project
                that is not the user's, 413 for a file over `MEDIA_LIMIT_BYTES`.
        """
        project = self.owned_project(user, project_id)
        self.browser_app(app)
        if not data:
            raise Refused(400, "That file is empty.")
        if len(data) > MEDIA_LIMIT_BYTES:
            raise Refused(413, f"A file of an engine in the browser can be up to {MEDIA_LIMIT_BYTES // MEGABYTE} MB.")
        self.store.upload(LIBRARY_BUCKET, self.browser_path(project, app, name), data, content_type)
        return {"name": safe_name(name), "size": len(data)}

    def browser_file_link(self, user: User, project_id: str, app: str, name: str) -> str:
        """A signed link to a file the page keeps for its engine of an app.

        Raises:
            Refused: 404 for a project that is not the user's, and where there is no such file, which
                is also what any file of an app that does not run in the tab is.
        """
        project = self.owned_project(user, project_id)
        path = self.browser_path(project, app, name)
        links = self.store.sign(LIBRARY_BUCKET, [path], SIGNED_URL_SECONDS) if app in self.catalog.tab_apps else {}
        if path not in links:
            raise Refused(404, "No such file.")
        return links[path]

    def game(self, user: User, project_id: str) -> dict[str, Any]:
        """A project's game as its page plays it: its manifest, or nothing, the server's clock in epoch seconds, and its link's id.

        The manifest is the payload of the project's newest `game` event,
        signed for this reading as the log's are (`shown_events`). A project
        whose kind plays no game (`Catalog.game_app`) has none, whatever its
        log holds. `now` lets the page set its counter of a build that is
        running against the server's clock, which stamped `started`. A
        build is running only while the turn that started it is the
        project's running turn (`settled_game`). `share` is the id of the
        link anyone plays the game by (`share_game`), or nothing while it is
        not shared.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        share = project.get("game_share") if self.catalog.game_app(project) else None
        return {"game": self.game_read(project), "now": time.time(), "share": share}

    def game_read(self, project: dict[str, Any]) -> dict[str, Any] | None:
        """A project's game as a page plays it: its newest manifest, settled (`settled_game`) and signed for this reading, or nothing."""
        newest = self.newest_game(project)
        if not newest:
            return None
        alive = self.turn_running(project) and project.get("turn_id") == newest[0]["turn_id"]
        # The row in hand is the newest: asking the log again could find a newer one and slim this one
        return self.settled_game(self.shown_events(newest, slim=False)[0]["data"], alive)

    def share_game(self, user: User, project_id: str) -> dict[str, str]:
        """The link anyone plays the project's game by, made if it has none: `{share, url}`.

        A Three.js game plays from its manifest (`played`), an Unreal project
        from the build it last published to the web (`shared_web`); one link
        id serves both (`share_id`). An Unreal project's link hands out a game
        with Epic's engine code in it, so it is made only for an account that
        agreed to Epic's license (`unreal_license_needed`).

        Raises:
            Refused: 404 for a project that is not the user's, 409 for one whose kind plays no game and that is
                no Unreal project, or for an Unreal project before the account agreed to Epic's license
                (`LicenseNeeded`).
        """
        project = self.owned_project(user, project_id)
        if not self.catalog.game_app(project) and not self.catalog.unreal_project(project):
            raise Refused(409, "Only a game can be shared to play: a Three.js game, or an Unreal project.")
        if self.catalog.unreal_project(project):
            self.unreal_license_needed(user.id)
        share = self.share_id(project)
        return {"share": share, "url": self.play_link(share)}

    def share_id(self, project: dict[str, Any]) -> str:
        """The id of the project's shared link, made and kept on the project (`projects.game_share`) if it has none.

        The id is `GAME_SHARE_BYTES` random bytes (`secrets`), so a link is
        found only by being given. It is written only where none is, so two
        callers at once agree on one.
        """
        share = project.get("game_share")
        if not share:
            made = secrets.token_urlsafe(GAME_SHARE_BYTES)
            written = self.store.update("projects", {"game_share": made}, id=f"eq.{project['id']}", game_share="is.null")
            share = made if written else (self.store.rows("projects", id=f"eq.{project['id']}") or [{}])[0].get("game_share") or made
        return share

    def play_link(self, share: str) -> str:
        """The site's page a shared link plays on, which the person hands out: `<site>/play/<id>`."""
        return f"{self.config.site_url.rstrip('/')}{PLAY_PATH}{share}"

    def stop_sharing_game(self, user: User, project_id: str) -> None:
        """Stop the project's link: it answers as unknown from now on, and sharing again makes a new one.

        This container forgets the play route's answer at once; another
        container of the API, and the play site, which runs in containers of
        its own, keep theirs for `PLAY_CACHE_SECONDS` at most, so the play site
        stops serving the link within that many seconds.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        share = project.get("game_share")
        if share:
            self.store.update("projects", {"game_share": None}, id=f"eq.{project['id']}")
            self._played.forget(share)

    def played(self, share: str, client: str = "") -> dict[str, Any]:
        """A shared game for anyone with its link, signed in or not: `{name, game, web, unreal, now}`, and nothing else of the project.

        This is the one read of a project's content through the API that
        takes no credential, so it gives exactly the project's name and how
        its game plays: a Three.js game as its page plays it (`game_read`),
        the manifest, its files under links signed for this reading, and only
        the files the manifest names within the project's own folder of the
        bucket (`shown_events`), with `web` null; an Unreal project's `web`,
        the play site's address of its published build, null until a build is
        live, with `game` null. `unreal` says the game is made with Unreal
        Engine, which the play page credits as Epic's license asks of a game
        made with it; it is false for a Three.js game. A game never changed yet is the new game's
        manifest (`game.EMPTY`), which plays the stand-in in the base world.
        It writes nothing, and its answers and reads are bounded as every
        shared link's are (`SharedLinks`).

        Raises:
            Refused: 404, `GAME_UNSHARED`, for an id no project shares, one whose sharing stopped, and a project
                whose kind plays no game and that is no Unreal project; 429 for a client past its reads this minute.
        """
        answer = self._played.answer(share, client, self.shared_game)
        if answer is None:
            raise Refused(404, GAME_UNSHARED)
        return {**answer, "now": time.time()}

    def shared_game(self, share: str) -> dict[str, Any] | None:
        """What a link plays, read now: the project's name and its game or its web build, or nothing where none is shared under it."""
        import game  # game imports this module, so it is read once both are loaded

        found = self.store.rows("projects", game_share=f"eq.{share}", limit="1")
        if not found:
            return None
        if self.catalog.game_app(found[0]):
            return {"name": found[0]["name"], "game": self.game_read(found[0]) or dict(game.EMPTY), "web": None, "unreal": False}
        if self.catalog.unreal_project(found[0]):
            live = self.web_folder(found[0]) is not None and self.config.play_url
            web = f"{self.config.play_url.rstrip('/')}/{share}/" if live else None
            return {"name": found[0]["name"], "game": None, "web": web, "unreal": True}
        return None

    # An Unreal project's game on the web: published from its machine, served by the play site

    def web(self, user: User, project_id: str) -> dict[str, Any]:
        """An Unreal project's web build as its Share control reads it: `{share, url, build, now}`.

        Raises:
            Refused: 404 for a project that is not the user's, 409 for one that is no Unreal project.
        """
        project = self.owned_project(user, project_id)
        self.unreal_only(project)
        return self.web_answer(project)

    def web_answer(self, project: dict[str, Any]) -> dict[str, Any]:
        """A project's link and web build as they stand: its link's id and page, or nothing, its `web_build`, and the server's clock.

        `now`, in epoch seconds, lets the page count the minutes since a
        publish started or went live against the clock that stamped them.
        """
        share = project.get("game_share")
        return {"share": share, "url": self.play_link(share) if share else None, "build": project.get("web_build"), "now": time.time()}

    def unreal_only(self, project: dict[str, Any]) -> None:
        """Refuse a project that is no Unreal project (`Catalog.unreal_project`).

        Raises:
            Refused: 409 for any other project.
        """
        if not self.catalog.unreal_project(project):
            raise Refused(409, "Only an Unreal project is published to the web.")

    def publish_machine(self, project: dict[str, Any]) -> dict[str, Any]:
        """The project's running Unreal machine a publish builds on, the newest where it has several.

        Raises:
            Refused: 409, `START_TO_PUBLISH`, where none runs.
        """
        running = self.store.rows(
            "sessions", project_id=f"eq.{project['id']}", app="eq.unreal", status="eq.running", order="created_at.desc", limit="1"
        )
        if not running:
            raise Refused(409, START_TO_PUBLISH)
        return running[0]

    def claim_publish(self, project: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Mark a publish of the project under way, unless one is: its `web_build` after, and whether this call marked it.

        A publish under way and younger than `PUBLISH_SECONDS` keeps the mark,
        and the caller gets the record as it is. The mark keeps what the link
        plays (`id`, `at`, `seconds`, `bytes`) and stamps `started`, which
        names this publish from here on: the write is made only where the
        record still holds the `started` read before it, so of two callers at
        once one marks it and the other finds the mark.
        """
        held = project.get("web_build")
        if held and held.get("state") == "building" and not self.publish_stale(held):
            return held, False
        record = {
            "id": None, "previous": None, "at": None, "seconds": None, "bytes": None, **(held or {}), "state": "building",
            "started": utc_stamp(),
        }
        record.pop("error", None)
        unchanged = {"web_build->>started": f"eq.{held['started']}"} if held and held.get("started") else {"web_build": "is.null"}
        if self.store.update("projects", {"web_build": record}, id=f"eq.{project['id']}", **unchanged):
            return record, True
        rows = self.store.rows("projects", id=f"eq.{project['id']}")
        return (rows[0].get("web_build") or record) if rows else record, False

    @staticmethod
    def publish_stale(record: dict[str, Any]) -> bool:
        """Whether a publish marked under way started more than `PUBLISH_SECONDS` ago, so its worker is gone."""
        try:
            started = datetime.fromisoformat(record["started"])
        except (KeyError, TypeError, ValueError):
            return True
        return (datetime.now(timezone.utc) - started).total_seconds() > PUBLISH_SECONDS

    def request_publish(self, user: User, project_id: str) -> dict[str, Any]:
        """Start publishing the user's Unreal project to the web, and answer as `web` does with the publish under way.

        The publish runs in a job of its own (`Jobs.publish`, `publish_web`),
        never in the request. One already under way is answered as it stands
        and starts nothing. A job that could not be handed off leaves the
        publish failed, so the link's state never claims a publish nobody runs.
        A build carries Epic's engine code, so it is made only for an account
        that agreed to Epic's license (`unreal_license_needed`). Nor is one made
        while the project switches machines (`run_handover`), whose machine is
        about to stop.

        Raises:
            Refused: 404 for a project that is not the user's, 409 for one that is no Unreal project, before the
                account agreed to Epic's license (`LicenseNeeded`), while it switches machines
                (`HANDOVER_PUBLISH`), or with no running Unreal machine (`START_TO_PUBLISH`), 502 where the job
                could not start.
        """
        project = self.owned_project(user, project_id)
        self.unreal_only(project)
        self.unreal_license_needed(user.id)
        if self.handover_under_way(project.get("unreal_handover")):
            raise Refused(409, HANDOVER_PUBLISH)
        self.publish_machine(project)
        record, claimed = self.claim_publish(project)
        if claimed:
            try:
                self.jobs.publish(project["id"], False, record["started"])
            except Exception as error:
                log.warning("the publish of project %s could not start: %s", project["id"], error)
                self.end_publish(project["id"], record["started"], {**record, "state": "failed", "error": "Publishing could not start. Try again."})
                raise Refused(502, "Publishing could not start. Try again.") from error
        return self.web_answer({**project, "web_build": record})

    def sync_web(self, project_id: str) -> bool:
        """Publish an Unreal project again where it changed, once it was published and its machine runs; whether a job was started.

        The end of each agent turn calls this, which is what keeps a shared
        link playing the project as it is: the job asks the machine to build
        only where the project changed since its last build (`publish_web`
        with `if_changed`). A project whose owner stopped sharing it is left
        alone: a sync never shares it again. Nor does one whose owner has not
        agreed to the current version of Epic's license (`unreal_license_needed`):
        the build already live stays as it was. Nor one switching machines
        (`run_handover`), whose next turn's end publishes it.
        """
        rows = self.store.rows("projects", id=f"eq.{project_id}")
        if not rows or not self.catalog.unreal_project(rows[0]) or not rows[0].get("web_build") or not rows[0].get("game_share"):
            return False
        if self.handover_under_way(rows[0].get("unreal_handover")):
            return False
        try:
            self.unreal_license_needed(rows[0]["user_id"])
            self.publish_machine(rows[0])
        except Refused:
            return False
        self.jobs.publish(project_id, True, None)
        return True

    def publish_web(self, project_id: str, if_changed: bool = False, claimed: str | None = None) -> dict[str, Any]:
        """Publish an Unreal project to the web from its running machine, and answer as `web` does once it is done.

        The machine builds the project for the browser and keeps the build in
        the owner's directory of the workspace Volume, under
        `web/<project id>/<build id>/` (`WEB_PUBLISH`, bounded by
        `PUBLISH_SECONDS`), from where the play site serves it. A publish is
        marked under way first (`claim_publish`), unless a caller marked it
        already and names it by its `started` (`claimed`), in which case only
        that publish runs, and only while it is still the project's. While it
        runs, the link keeps playing the last good build, and the machine is
        told not to delete it or the one before (`--keep`): this record, not
        the machine, says which builds the link serves. The machine's answer
        is written as the project's `web_build`: `live` with the new build
        once its page shows in this container's view of the Volume
        (`build_arrived`), else failed with `BUILD_NOT_ARRIVED`,
        the one it replaces kept as `previous`, and the project's link made
        where it has none (`share_id`), unless this is a sync (`if_changed`),
        which never shares a project its owner stopped sharing; or `failed`
        with the sentence the person reads, the last good build kept; and with
        `if_changed`, a project unchanged since its last build is left live
        on it, nothing built and nothing waited on, under the `started` of this publish, so a
        caller that joined it sees it end. Only the publish that still holds the
        mark writes its end, so one that ran past its bound and was replaced
        changes nothing; a publish marked by a caller whose machine stopped
        before the job ran ends failed with the refusal's sentence.

        Raises:
            Refused: 404 for no such project, 409 for one that is no Unreal project or has no running Unreal
                machine (`START_TO_PUBLISH`).
        """
        rows = self.store.rows("projects", id=f"eq.{project_id}")
        if not rows:
            raise Refused(404, "No such project.")
        project = rows[0]
        self.unreal_only(project)
        before = project.get("web_build")
        if claimed is None:
            machine = self.publish_machine(project)
            record, mine = self.claim_publish(project)
            if not mine:
                return self.web_answer({**project, "web_build": record})
        elif before and before.get("state") == "building" and before.get("started") == claimed:
            record = before
            try:
                machine = self.publish_machine(project)
            except Refused as refused:
                self.end_publish(project_id, claimed, {**record, "state": "failed", "error": refused.message})
                raise
        else:
            return self.web_answer(project)
        (log.debug if if_changed else log.info)("publish of project %s to the web started on %s", project_id, machine["id"])
        served = [build for build in ((before or {}).get("id"), (before or {}).get("previous")) if isinstance(build, str) and WEB_BUILD.fullmatch(build)]
        command = f"{WEB_PUBLISH} --project-id {project_id}" + "".join(f" --keep {shlex.quote(build)}" for build in served) + (
            " --if-changed" if if_changed else ""
        )
        try:
            status, output = self.launcher.exec(machine["sandbox_id"], command, PUBLISH_SECONDS)
        except Exception as error:
            log.warning("the publish of project %s could not reach its machine: %s", project_id, error)
            status, output = -1, ""
        answer = publish_answer(status, output)
        if answer["ok"] and answer["changed"] and not self.build_arrived({**project, "web_build": {"id": answer["build"]}}):
            log.info("project %s's build %s did not reach the play site's view of the Volume", project_id, answer["build"])
            answer = {"ok": False, "error": BUILD_NOT_ARRIVED}
        if answer["ok"] and not answer["changed"]:
            log.debug("project %s is unchanged since its web build %s", project_id, answer["build"])
            kept = before if claimed is None and before else record
            ended = {**record, **kept, "state": "live", "id": answer["build"], "started": record["started"]}
            ended.pop("error", None)
        elif answer["ok"]:
            ended = {
                "state": "live", "id": answer["build"], "at": utc_stamp(), "started": record["started"],
                "seconds": answer["seconds"], "bytes": answer["bytes"],
                "previous": record.get("previous") if record.get("id") == answer["build"] else record.get("id"),
            }
            log.info(
                "project %s is live on the web as build %s: built in %.0f s, %s bytes",
                project_id, answer["build"], answer["seconds"] or 0, answer["bytes"],
            )
        else:
            ended = {**record, "state": "failed", "error": answer["error"]}
            log.info("the publish of project %s to the web failed: %s", project_id, answer["error"])
            if output:
                log.debug("the publish of project %s ended with: %s", project_id, output[-2000:])
        if self.end_publish(project_id, record["started"], ended) and ended["state"] == "live" and not if_changed:
            self.share_id(project)
        rows = self.store.rows("projects", id=f"eq.{project_id}")
        return self.web_answer(rows[0] if rows else project)

    def build_arrived(self, project: dict[str, Any]) -> bool:
        """Whether the build a project's record names reached other containers' view of the Volume within `BUILD_ARRIVAL_SECONDS`.

        A file a running machine writes shows in other containers' view of
        the workspace Volume seconds later, and the machine cannot hasten it,
        so a new build is called live only once its page shows here
        (`sees_build`), looked for every `BUILD_LOOK_SECONDS` until the bound.
        """
        folder = self.web_folder(project)
        if self.sees_build is None or folder is None:
            return folder is not None
        deadline = time.monotonic() + BUILD_ARRIVAL_SECONDS
        while not self.sees_build(folder):
            if time.monotonic() >= deadline:
                return False
            time.sleep(BUILD_LOOK_SECONDS)
        return True

    def end_publish(self, project_id: str, started: str, ended: dict[str, Any]) -> bool:
        """Write how the publish that started at `started` ended, only while it still holds the project's mark; whether it did."""
        written = self.store.update("projects", {"web_build": ended}, id=f"eq.{project_id}", **{"web_build->>started": f"eq.{started}"})
        if not written:
            log.debug("the publish of project %s that started %s was replaced, so its end is not written", project_id, started)
        return bool(written)

    def web_folder(self, project: dict[str, Any], field: str = "id") -> str | None:
        """The folder of the workspace Volume that holds one of the project's builds, from the Volume's top, or nothing.

        The build is the one the link plays (`id`), or the one live before it
        (`previous`). Every part of the path is checked for its shape before
        it is joined, so it names the owner's own directory and nothing else.
        """
        build = (project.get("web_build") or {}).get(field)
        if not isinstance(build, str) or not WEB_BUILD.fullmatch(build) or not is_id(str(project["user_id"])) or not is_id(str(project["id"])):
            return None
        return f"users/{project['user_id']}/{WEB_FOLDER}/{project['id']}/{build}"

    # An Unreal project's hand-over between its machine without a picture and its machine with the editor's

    def open_unreal_editor(
        self, user: User, project_id: str, tier: str | None = None, by_person: bool = False
    ) -> dict[str, Any]:
        """Open the Unreal Editor for an Unreal project: hand it over to a machine with a GPU, or start one there.

        Unreal Engine runs on a machine without a GPU unless the person wants
        to watch it (`Catalog.unreal_tiers`, `PICTURE_BOARD`); its editor
        streams a picture only on one with a GPU. A project has one open
        Unreal engine (`one_unreal`), so its picture is had by replacing that
        machine, never by a second one beside it: the hand-over (`run_handover`)
        saves the project on the first, stops it, waits until its last writes
        reach the Volume, and starts the second, which opens the editor on the
        same project and level. With no Unreal engine open, the editor's
        machine is simply started, and there is no hand-over. `tier` is one
        of `editor_tiers`, the cheapest by default.

        Returns:
            `{handover, engine}`: the hand-over as it stands, or nothing where the editor's machine was
            started directly, and the engine that was open, or the one started.

        Raises:
            Refused: 404 for a project that is not the user's; 409 for one that is no Unreal project,
                whose editor is open already, whose hand-over or publish is under way, whose engine is
                still starting, or where no machine with a GPU is switched on; 400 for a tier without a
                GPU; as `startable` and `start` do; 502 where the hand-over's job could not start.
        """
        opened = self.request_handover(user, project_id, PICTURE_STREAM, tier)
        if opened["handover"] is None and not by_person:
            self.growth_keep_machine(project_id, opened["engine"]["id"])
        return opened

    def close_unreal_editor(self, user: User, project_id: str) -> dict[str, Any]:
        """Close the Unreal Editor: hand the project back to Unreal Engine's machine without a picture, as `open_unreal_editor` hands it over.

        Raises:
            Refused: as `open_unreal_editor` does, and 409 where the editor is closed already, no Unreal
                engine is open, or no tier without a GPU runs Unreal Engine here.
        """
        return self.request_handover(user, project_id, PICTURE_BOARD, None)

    def request_handover(self, user: User, project_id: str, to: str, tier: str | None) -> dict[str, Any]:
        """Start handing an Unreal project over to a machine that shows `to`, in a job of its own (`Jobs.handover`).

        Everything a person could be refused for is checked here, before the
        open machine is touched: the target tier and the start's own gates
        (`startable`), a publish under way, which would lose its machine, and
        a hand-over under way. The hand-over is marked on the project
        (`projects.unreal_handover`) where the record still holds the
        `started` read before, as a publish is marked (`claim_publish`), so of
        two requests at once one hands over and the other is refused.
        """
        project = self.owned_project(user, project_id)
        if not self.catalog.unreal_project(project):
            raise Refused(409, "Only an Unreal project opens in the Unreal Editor.")
        target = self.handover_tier(to, tier)
        held = project.get("unreal_handover")
        if self.handover_under_way(held):
            raise Refused(409, HANDOVER_UNDER_WAY)
        engines = self.store.rows(
            "sessions", project_id=f"eq.{project['id']}", app="eq.unreal", status=f"in.({','.join(OPEN)})", order="created_at.desc"
        )
        if not engines:
            if to == PICTURE_BOARD:
                raise Refused(409, "Unreal Engine is not open in this project, so there is no editor to close.")
            return {"handover": None, "engine": self.start(user, "unreal", target, "auto", project["id"])}
        engine = engines[0]
        if self.catalog.unreal_picture(engine["tier"]) == to:
            raise Refused(409, "The Unreal Editor is open already." if to == PICTURE_STREAM else "The Unreal Editor is closed already.")
        if engine["status"] != "running":
            raise Refused(409, "This project's Unreal Engine is still starting. Try again once it runs.")
        build = project.get("web_build")
        if build and build.get("state") == "building" and not self.publish_stale(build):
            raise Refused(409, f"A publish is under way; {'open' if to == PICTURE_STREAM else 'close'} the editor once it is live.")
        self.startable(user, "unreal", target, "auto")
        record = {
            "state": HANDOVER_STATES[0], "to": to, "from_engine_id": engine["id"], "engine_id": None, "tier": target,
            "started": now(), "ended": None, "error": None,
        }
        unchanged = (
            {"unreal_handover->>started": f"eq.{held['started']}"} if held and held.get("started") else {"unreal_handover": "is.null"}
        )
        if not self.store.update("projects", {"unreal_handover": record}, id=f"eq.{project['id']}", **unchanged):
            raise Refused(409, HANDOVER_UNDER_WAY)
        self.add_event(project["id"], None, "unreal_handover", record)
        log.info("project %s is handed over from engine %s to %s (%s)", project["id"], engine["id"], target, to)
        try:
            self.jobs.handover(project["id"], record["started"])
        except Exception as error:
            log.warning("the hand-over of project %s could not start: %s", project["id"], error)
            self.handover_step(project["id"], record, "failed", error=HANDOVER_NOT_STARTED)
            raise Refused(502, HANDOVER_NOT_STARTED) from error
        rows = self.store.rows("projects", id=f"eq.{project['id']}")
        return {"handover": (rows[0].get("unreal_handover") if rows else None) or record, "engine": self.public(engine)}

    def handover_tier(self, to: str, tier: str | None) -> str:
        """The tier a hand-over to `to` starts its machine on: the one named, or the cheapest that shows `to`.

        Raises:
            Refused: 400 for a named tier the catalog lacks or that shows the other picture, 409 where no
                switched-on tier shows `to`.
        """
        if to == PICTURE_STREAM:
            offered = self.editor_tiers()
        else:
            offered = [one for one in self.unreal_tiers() if self.catalog.unreal_picture(one) == PICTURE_BOARD]
        if tier is not None:
            if tier not in self.catalog.tiers:
                raise Refused(400, "Unknown tier or region.")
            if self.catalog.unreal_picture(tier) != to:
                raise Refused(
                    400,
                    "The Unreal Editor's picture needs a machine with a GPU"
                    + (f": pick {', '.join(offered)}." if offered else "."),
                )
            return tier
        if not offered:
            raise Refused(
                409,
                "No machine with a GPU is switched on here, so the Unreal Editor cannot open."
                if to == PICTURE_STREAM
                else "No machine without a GPU runs Unreal Engine here, so the editor stays open.",
            )
        return offered[0]

    @staticmethod
    def handover_under_way(record: dict[str, Any] | None) -> bool:
        """Whether a hand-over record is one still running: not over, and younger than `HANDOVER_SECONDS`, past which its job is gone."""
        if not record or record.get("state") in HANDOVER_OVER:
            return False
        try:
            started = datetime.fromisoformat(record["started"])
        except (KeyError, TypeError, ValueError):
            return False
        return (datetime.now(timezone.utc) - started).total_seconds() <= HANDOVER_SECONDS

    def handover_step(self, project_id: str, record: dict[str, Any], state: str, **changes: Any) -> dict[str, Any]:
        """Write a hand-over's next state, while the project's record is still this hand-over's, and tell the page by an event.

        Every state change is an `unreal_handover` event with the whole
        record, so the page follows a hand-over from its log as it follows a
        turn. A state that is over stamps `ended`.

        Raises:
            HandoverReplaced: The project's record names another hand-over now.
        """
        changed = {**record, **changes, "state": state}
        if state in HANDOVER_OVER:
            changed["ended"] = now()
        written = self.store.update(
            "projects", {"unreal_handover": changed}, id=f"eq.{project_id}", **{"unreal_handover->>started": f"eq.{record['started']}"}
        )
        if not written:
            log.debug("the hand-over of project %s that started %s was replaced", project_id, record["started"])
            raise HandoverReplaced()
        self.add_event(project_id, None, "unreal_handover", changed)
        if state == "failed":
            log.info("the hand-over of project %s failed while %s: %s", project_id, record["state"], changed.get("error"))
        elif state == "done":
            log.info("project %s is open on engine %s (%s)", project_id, changed.get("engine_id"), changed["to"])
        else:
            log.debug("the hand-over of project %s is %s", project_id, state)
        return changed

    def run_handover(self, project_id: str, started: str) -> dict[str, Any] | None:
        """Hand an Unreal project over from its open machine to one that shows the other picture; the record as it ended.

        The steps, each written to the project's record and told to the page
        as it begins (`handover_step`):

        1. `saving`: the open machine saves every package and quits its
           editor (`selkies-modal-unreal-tool handover --nonce N`, bounded by
           `HANDOVER_SAVE_SECONDS`), and writes the nonce into the project's
           folder last. A save that fails ends the hand-over `failed` in the
           machine's sentence, with the machine left as it was, so nothing is
           lost. A machine whose image is from before the hand-over knows no
           such command (`UNKNOWN_COMMAND`), and quits its editor with `keep
           --quit` instead, or, older still, saves with `keep` and quits as it
           stops; it writes no nonce, so its files are given a fixed
           `HANDOVER_COMMIT_SECONDS` to reach the Volume.
        2. `stopping`: the machine is stopped and waited for until it has
           ended (`HANDOVER_STOP_SECONDS`), then the nonce is waited for in
           this container's view of the Volume (`handover_arrived`), which
           proves the machine's last writes reached it, as a publish's build
           is (`build_arrived`): the next machine mounts the Volume as it then
           is.
        3. `starting`: the machine of the record's tier is started through
           the start's own gates (`start`), in the same project folder.
        4. `opening`: once it runs, its editor is waited for
           (`selkies-modal-unreal-mcp status --wait`, `HANDOVER_OPEN_SECONDS`),
           which its machine opens by itself on what the first one left
           open, and the page is switched to its picture: the Unreal view, or
           the Game view (`screen`).
        5. `done`.

        A machine that ended by itself before its save (unused, or at its
        time limit) saved as it ended, and is not waited on. A record that
        is no longer this hand-over's (`started`) is left alone, so a job
        handed the same hand-over twice runs it once.
        """
        rows = self.store.rows("projects", id=f"eq.{project_id}")
        record = rows[0].get("unreal_handover") if rows else None
        if not record or record.get("started") != started or record.get("state") != HANDOVER_STATES[0]:
            return record
        project = rows[0]
        try:
            return self.handed_over(project, record)
        except HandoverReplaced:
            return None
        except Exception:
            log.warning("the hand-over of project %s ended unexpectedly", project_id, exc_info=True)
            current = (self.store.rows("projects", id=f"eq.{project_id}") or [{}])[0].get("unreal_handover") or record
            try:
                return self.handover_step(project_id, current, "failed", error=HANDOVER_BROKE)
            except HandoverReplaced:
                return None

    def handed_over(self, project: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
        """The steps of `run_handover`, from `saving` to `done` or `failed`; the record as it ended.

        Raises:
            HandoverReplaced: Another hand-over replaced this one's record.
        """
        project_id = project["id"]
        found = self.store.rows("sessions", id=f"eq.{record['from_engine_id']}")
        engine = found[0] if found else None
        nonce: str | None = None
        quit_only = False
        if engine is not None and engine["status"] == "running":
            nonce, quit_only, error = self.handover_save(engine, project_id)
            if error:
                return self.handover_step(project_id, record, "failed", error=error)
        record = self.handover_step(project_id, record, "stopping")
        if engine is not None and engine["status"] in OPEN:
            ended = self.handover_stop(engine)
            if ended is None:
                return self.handover_step(project_id, record, "failed", error=HANDOVER_NOT_STOPPED)
            self.add_event(project_id, None, "engine", {"engine": self.public(ended)})
        if nonce is not None and not self.handover_arrived(project, nonce):
            again = "open" if record["to"] == PICTURE_STREAM else "close"
            return self.handover_step(project_id, record, "failed", error=f"Your work is saved; {again} the editor again in a minute.")
        if quit_only:
            time.sleep(HANDOVER_COMMIT_SECONDS)
        user = User(id=project["user_id"], email=str(self.profile_row(project["user_id"]).get("email") or ""))
        try:
            started = self.start(user, "unreal", record["tier"], "auto", project_id)
        except Refused as refused:
            return self.handover_step(project_id, record, "failed", error=refused.message)
        self.growth_keep_machine(project_id, started["id"], replaces=record["from_engine_id"])
        record = self.handover_step(project_id, record, "starting", engine_id=started["id"])
        self.add_event(project_id, None, "engine", {"engine": started})
        running = self.handover_running(user, started)
        if running["status"] != "running":
            self.add_event(project_id, None, "engine", {"engine": running})
            reason = running.get("end_reason") or ""
            error = (
                f"Unreal Engine did not start: {reason}" if running["status"] in ("ended", "failed")
                else "Unreal Engine is waiting for a free machine, and opens by itself once one is."
            )
            return self.handover_step(project_id, record, "failed", error=error)
        self.add_event(project_id, None, "engine", {"engine": running})
        record = self.handover_step(project_id, record, "opening")
        self.handover_opened(running)
        view = UNREAL_VIEW if record["to"] == PICTURE_STREAM else GAME_VIEW
        self.add_event(project_id, None, "screen", {"engine_id": running["id"], "stream": view})
        return self.handover_step(project_id, record, "done")

    def profile_row(self, user_id: str) -> dict[str, Any]:
        """An account's profile row as it is stored, or nothing of it where there is none."""
        rows = self.store.rows("profiles", id=f"eq.{user_id}")
        return rows[0] if rows else {}

    def handover_save(self, engine: dict[str, Any], project_id: str) -> tuple[str | None, bool, str | None]:
        """Have a running Unreal machine save the project and quit its editor: the nonce it wrote, whether it only quit, and why it could not.

        The nonce is the control plane's own (`secrets`, 32 hexadecimal
        digits), and the folder the command runs in is the project's, both of
        a fixed shape and quoted, so nothing of a person's or the model's
        reaches the machine's shell. A machine from before the command
        answers `UNKNOWN_COMMAND`, and falls back as `run_handover` says.

        Returns:
            The nonce where the machine wrote one, else nothing; whether the editor was quit with no
            nonce written; and the sentence of a failure, or nothing.
        """
        launcher = self.launcher
        sandbox = engine["sandbox_id"]
        folder = shlex.quote(f"{MACHINE_WORKSPACE}/projects/{project_id}")
        nonce = secrets.token_hex(16)
        commands = (
            f"cd {folder} && {HANDOVER_TOOL} handover --nonce {nonce}",
            f"cd {folder} && {HANDOVER_TOOL} keep --quit",
            f"cd {folder} && {HANDOVER_TOOL} keep",
        )
        for rung, command in enumerate(commands):
            try:
                status, output = launcher.exec(sandbox, command, HANDOVER_SAVE_SECONDS)
            except Exception as error:
                log.warning("engine %s could not be asked to save for its hand-over: %s", engine["id"], error)
                return None, False, HANDOVER_UNSAVED
            answer = last_json(output) or {}
            if status == 0 and answer.get("ok") is not False:
                if rung == 0 and answer.get("nonce") not in (None, nonce):
                    return None, False, HANDOVER_UNSAVED
                return (nonce, False, None) if rung == 0 else (None, True, None)
            if status != UNKNOWN_COMMAND or answer.get("ok") is False:
                said = str(answer.get("error") or "").strip()[:300]
                log.info("engine %s did not save for its hand-over (status %s): %s", engine["id"], status, said or output[-300:])
                return None, False, f"{HANDOVER_UNSAVED} {said}".strip() if said else HANDOVER_UNSAVED
            log.debug("engine %s's machine knows no `%s`; it falls back", engine["id"], command.rsplit("&& ", 1)[-1])
        return None, False, HANDOVER_UNSAVED

    def handover_stop(self, engine: dict[str, Any]) -> dict[str, Any] | None:
        """Stop an open engine and wait until it has ended, `HANDOVER_STOP_SECONDS` at most; its row then, or nothing past the bound."""
        row = self.stop_row(engine)
        deadline = time.monotonic() + HANDOVER_STOP_SECONDS
        while True:
            found = self.store.rows("sessions", id=f"eq.{engine['id']}")
            row = found[0] if found else {**row, "status": "ended"}
            if row["status"] not in OPEN:
                return row
            if time.monotonic() >= deadline:
                return None
            time.sleep(HANDOVER_POLL_SECONDS)

    def handover_arrived(self, project: dict[str, Any], nonce: str) -> bool:
        """Whether the nonce a machine wrote last shows in this container's view of the Volume, within `HANDOVER_ARRIVAL_SECONDS`.

        The file is `users/<user id>/projects/<project id>/.moody/handover.json`
        from the Volume's top, each id checked for its shape before it is
        joined. Without a way to read the Volume (`reads_volume`), as in a
        container that does not mount it, it is taken as arrived, as a build is
        (`build_arrived`).
        """
        if self.reads_volume is None:
            return True
        if not is_id(str(project["user_id"])) or not is_id(str(project["id"])):
            return False
        path = f"users/{project['user_id']}/projects/{project['id']}/{HANDOVER_FILE}"
        deadline = time.monotonic() + HANDOVER_ARRIVAL_SECONDS
        while True:
            try:
                written = json.loads(self.reads_volume(path) or b"null")
            except ValueError:
                written = None
            if isinstance(written, dict) and written.get("nonce") == nonce:
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(HANDOVER_LOOK_SECONDS)

    def handover_running(self, user: User, engine: dict[str, Any]) -> dict[str, Any]:
        """An engine a hand-over started, once it runs, has ended, or `HANDOVER_START_SECONDS` have passed; as it then stands."""
        deadline = time.monotonic() + HANDOVER_START_SECONDS
        while engine["status"] in ("queued", "starting") and time.monotonic() < deadline:
            time.sleep(HANDOVER_POLL_SECONDS)
            engine = self.public(self.owned(user, engine["id"]))
        return engine

    def handover_opened(self, engine: dict[str, Any]) -> None:
        """Wait, `HANDOVER_OPEN_SECONDS` at most, for the editor a new machine opens by itself to answer.

        Its answer is not judged: the machine opens what the last one left
        open, and the page shows its picture either way.
        """
        row = self.store.rows("sessions", id=f"eq.{engine['id']}")
        if not row or not row[0].get("sandbox_id"):
            return
        try:
            self.launcher.exec(
                row[0]["sandbox_id"], f"selkies-modal-unreal-mcp status --wait {HANDOVER_OPEN_SECONDS}", HANDOVER_OPEN_SECONDS + 30
            )
        except Exception as error:
            log.debug("engine %s's editor could not be asked about: %s", engine["id"], error)

    def shared_web(self, share: str, client: str = "") -> tuple[str, str | None] | None:
        """The folders the play site serves a shared link from: its live build's, and the one live before it or nothing.

        The site serves the live build where its container sees it, and the
        one before it while a new build has not reached its view of the
        Volume yet (`playsite.Reloading`), so a new build never takes the link
        down; the machine keeps exactly those two. Nothing for an id no
        project shares, one whose sharing stopped, a project that is no
        Unreal project, and one with no live build yet. It is bounded as every
        shared link is (`SharedLinks`).

        Raises:
            Refused: 429 for a client past its reads this minute.
        """
        found = self._served.answer(share, client, self.web_folders_of)
        return found[:2] if found else None

    def shared_name(self, share: str, client: str = "") -> str | None:
        """The name of the game a shared link's live build is of, which the play site credits Epic's engine under.

        It is the same kept answer `shared_web` reads, so naming the game costs
        no read of its own; nothing where `shared_web` gives nothing.

        Raises:
            Refused: 429 for a client past its reads this minute.
        """
        found = self._served.answer(share, client, self.web_folders_of)
        return found[2] if found else None

    def web_folders_of(self, share: str) -> tuple[str, str | None, str] | None:
        """The folders of a shared link's live build and the one before it, and the project's name, read now (`web_folder`)."""
        found = self.store.rows("projects", game_share=f"eq.{share}", limit="1")
        if not found or not self.catalog.unreal_project(found[0]):
            return None
        current = self.web_folder(found[0])
        return (current, self.web_folder(found[0], "previous"), found[0]["name"]) if current else None

    @staticmethod
    def settled_game(manifest: dict[str, Any], alive: bool) -> dict[str, Any]:
        """A game's manifest as it is read: a build still unfinished whose turn is no longer `alive` shown as stopped.

        Only the turn that runs a build writes its end, so a build whose
        worker went away mid-way (a deployment, a crash, the turn's time
        limit) would otherwise stay under way for good: the page's counter
        would run on and every later turn would be told the model is still
        being built. Read here, such a build, of the character or of a thing
        of the world (`game_prop`), is stopped (`BUILD_STOPPED`) and keeps its
        picture, as one the person stopped does; its `finished` is
        its `started`, since when it ended is not known. The log is left as it
        is: the next change of the game is written on top of this reading, so
        it keeps the stop. `alive` is the caller's to know, which `game` and
        the agent's turn read each in their own way.
        """
        import game  # game imports this module, so it is read once both are loaded

        if alive:
            return manifest
        settled = dict(manifest)
        character = manifest.get("character")
        if character and character.get("finished") is None:
            settled["character"] = {**character, "failed": BUILD_STOPPED, "finished": character["started"]}
        world = manifest.get("world")
        build = game.build_fields() if world else {}
        if world and any(game.unfinished(thing) for thing in world.get("things", [])):
            things = [
                {**thing, build["failed"]: BUILD_STOPPED, build["finished"]: thing[build["started"]]} if game.unfinished(thing) else thing
                for thing in world["things"]
            ]
            settled["world"] = {**world, "things": things}
        return settled

    def newest_game(self, project: dict[str, Any]) -> list[dict[str, Any]]:
        """The project's newest `game` event, whose payload is its game's manifest, alone in a list, or an empty one.

        A project whose kind plays no game (`Catalog.game_app`) has none.
        """
        if not self.catalog.game_app(project):
            return []
        return self.store.rows("project_events", project_id=f"eq.{project['id']}", kind=f"eq.{GAME_EVENT}", order="id.desc", limit="1")

    def fresh_link(self, user: User, project_id: str, link: str) -> str:
        """A link signed now to the file of the project that a link signed earlier reads.

        A page holds the links of the reading that gave them, which expire
        within the hour, and a person follows one (to download the file, or
        to open it in a tab) whenever they come back to it. Following a dead
        link takes the browser to Storage's refusal, so the page asks here
        as the link is followed and follows the answer. The file is named by
        the link itself, which is all a page holds of it, and is signed again
        only where it lies under the project's own folder of the bucket:
        Storage signs any path for this service, so that check is what keeps
        one account's files from another's.

        Raises:
            Refused: 404 for a project that is not the user's, for an address that is no link of
                Storage's to a file under that project's folder, and where the file is gone.
        """
        path = self.held_path(user, project_id, link)
        links = self.store.sign(LIBRARY_BUCKET, [path], SIGNED_URL_SECONDS)
        if path not in links:
            raise Refused(404, "No such file.")
        return links[path]

    def picture_link(self, user: User, project_id: str, link: str) -> str | None:
        """A link signed now to the small picture of the project's file that a link signed earlier reads; `None` where it has none.

        A reading signs each file it shows with its picture, but an address
        the agent wrote in a reply (`rich/Embeds.tsx`) reaches the page as
        text, with no picture beside it, and a video shown by it would show
        no picture before it plays. A file's picture is always stored beside
        it (`thumbs.path_of`), so the page asks here for the picture of a
        file named by its link, checked as `fresh_link` checks one.

        Raises:
            Refused: 404 for a project that is not the user's, or for an address that is no link of
                Storage's to a file under that project's folder.
        """
        picture = thumbs.path_of(self.held_path(user, project_id, link))
        return self.store.sign(LIBRARY_BUCKET, [picture], SIGNED_URL_SECONDS).get(picture)

    def held_path(self, user: User, project_id: str, link: str) -> str:
        """The path in the bucket of the user's project's file that a link Storage signed reads.

        Raises:
            Refused: 404 for a project that is not the user's, or for an address that is no link of
                Storage's to a file under that project's own folder, so no link reaches another's files.
        """
        project = self.owned_project(user, project_id)
        path = self.store.signed_path(LIBRARY_BUCKET, link)
        parts = path.split("/") if path else []
        if parts[:2] != [project["user_id"], project["id"]] or not parts[2:] or any(part in ("", ".", "..") for part in parts):
            raise Refused(404, "No such file.")
        return path

    # What was sent to fal for each generated file (`made_with`)

    def keep_made_with(
        self, project_id: str, turn_id: str | None, call_id: str, record: dict[str, Any], *, media_job_id: str | None = None,
    ) -> str:
        """Keep a result's provenance, reusing its ID if a durable media job is rejoined."""
        values = {"project_id": project_id, "turn_id": turn_id, "call_id": call_id, "record": record}
        if media_job_id is None:
            return str(self.store.insert("generation_inputs", values)["id"])
        try:
            row = self.store.insert("generation_inputs", {**values, "media_job_id": media_job_id})
        except Taken:
            (row,) = self.store.rows("generation_inputs", project_id=f"eq.{project_id}", media_job_id=f"eq.{media_job_id}", select="id")
        return str(row["id"])

    def made_with(self, user: User, project_id: str, record_id: str) -> dict[str, Any]:
        """What was sent to fal for a file of the user's project: its record as the page reads it (`made_with.shown`).

        The record is read by its id and its project together, so an id of
        another project's record, or of none, is the same refusal as a
        project that is not the user's. Its references are signed for this
        reading in one call, each path only where it lies under the
        project's own folder of the bucket, as `held_path` holds a link to:
        Storage signs any path for this service, so the check is what keeps a
        record from reaching another account's files.

        Raises:
            Refused: 404 for a project that is not the user's, and for a record that is not that project's.
        """
        project = self.owned_project(user, project_id)
        rows = (
            self.store.rows("generation_inputs", id=f"eq.{record_id}", project_id=f"eq.{project['id']}")
            if is_id(record_id)
            else []
        )
        if not rows or not isinstance(rows[0].get("record"), dict):
            raise Refused(404, "No such record.")
        record = rows[0]["record"]
        folder = [project["user_id"], project["id"]]
        paths = [
            path
            for path in made_with.paths_of(record)
            if path.split("/")[:2] == folder and path.split("/")[2:] and not any(part in ("", ".", "..") for part in path.split("/"))
        ]
        links = self.store.sign(LIBRARY_BUCKET, paths, SIGNED_URL_SECONDS) if paths else {}
        return made_with.shown(record, links)

    # The library

    def public_asset(self, row: dict[str, Any], links: dict[str, str]) -> dict[str, Any]:
        """A library entry as the API shows it, its files and their pictures as the signed links given.

        The picture that stands for the entry (`thumbnail_url`) is its first
        file's that has one, else its first image itself, which an entry
        stored before its pictures were made shows until they are.
        """
        asset = {name: row[name] for name in ASSET_FIELDS}
        asset["media"] = [
            {"kind": item["kind"], "url": links.get(item["path"]), "name": item["name"]}
            | ({"size": item["size"]} if "size" in item else {})
            | made_with_of(item)
            | thumb_link(item, links)
            for item in row["media"]
        ]
        asset["thumbnail_url"] = next((item["thumb_url"] for item in asset["media"] if "thumb_url" in item), None) or next(
            (item["url"] for item in asset["media"] if item["kind"] == "image"), None
        )
        return asset

    @staticmethod
    def kept_asset(row: dict[str, Any]) -> dict[str, Any]:
        """A library entry as an event of the log keeps it: its fields, and its files by their paths in the bucket.

        `shown_events` turns it into the entry the API shows, with links
        signed for that reading.
        """
        return {**{name: row[name] for name in ASSET_FIELDS}, "media": row["media"]}

    def links(self, rows: list[dict[str, Any]]) -> dict[str, str]:
        """Signed links to every file of these entries and its picture, by path, in one call to Storage."""
        paths = media_paths([item for row in rows for item in row["media"]])
        return self.store.sign(LIBRARY_BUCKET, paths, SIGNED_URL_SECONDS) if paths else {}

    def sign_library(self, paths: list[str]) -> dict[str, str]:
        """Signed links to files of the library, by path."""
        return self.store.sign(LIBRARY_BUCKET, paths, SIGNED_URL_SECONDS) if paths else {}

    def shown_assets(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Library entries as the API shows them."""
        links = self.links(rows)
        return [self.public_asset(row, links) for row in rows]

    def project_assets(self, project: dict[str, Any]) -> list[dict[str, Any]]:
        """Every entry of a project's library, oldest first."""
        return self.store.every("assets", project_id=f"eq.{project['id']}", order="created_at.asc")

    def library(self, user: User, project_id: str) -> dict[str, Any]:
        """The project's library: its sections, and every entry with its files.

        Where a file that has a picture to make has none and none is being
        made (no `thumb` on its item), a job is asked to make them
        (`make_thumbnails`), which a later reading shows: the files stored
        before pictures were made get theirs this way, the first time their
        library is read, with nothing to run by hand. The reading neither
        waits for the job nor fails for it.
        """
        project = self.owned_project(user, project_id)
        rows = self.project_assets(project)
        if any(thumbs.source_of(item) and "thumb" not in item for row in rows for item in row["media"]):
            try:
                self.jobs.thumbnails(project["id"])
            except Exception:
                # The pictures are asked for again by the next reading
                pass
        return {"sections": project["library_sections"], "assets": self.shown_assets(rows)}

    def make_thumbnails(self, project_id: str) -> int:
        """Make the pictures a project's files have none of, up to `THUMBS_PER_JOB`, and return how many were made.

        A job's work (`Jobs.thumbnails`), off any request: the library's files
        first, then those of the log's events (`make_event_thumbnails`) with
        what is left of the batch. Each entry's files
        are claimed before they are read: their items are marked `thumb:
        null` in one write that holds only while the entry is as it was read
        (`mark_thumbnails`), so two jobs asked at once never make the same
        picture. A file whose picture cannot be made (`thumbs.NoThumb`, or
        Storage saying it is gone) keeps the mark and is never read again; one
        this machine could not read now (`thumbs.Unavailable`) is released
        from its claim, for a later job to try. A job that claimed a full
        batch and settled any of it asks for the next before it returns, so
        one reading of the library has the whole of it done, a batch at a
        time, and a machine that fails every file does not go round forever.
        """
        made, settled, left = 0, 0, THUMBS_PER_JOB
        for row in self.store.every("assets", project_id=f"eq.{project_id}", order="created_at.asc"):
            if left <= 0:
                break
            wanted = [item for item in row["media"] if thumbs.source_of(item) and "thumb" not in item][:left]
            if not wanted or not self.mark_thumbnails(row, {item["path"]: None for item in wanted}):
                continue
            left -= len(wanted)
            pictures: dict[str, str | None] = {}
            for item in wanted:
                try:
                    pictures[item["path"]] = self.stored_thumbnail(item, None)
                except thumbs.Unavailable:
                    pass
            released = frozenset(item["path"] for item in wanted) - pictures.keys()
            made += sum(1 for picture in pictures.values() if picture)
            settled += len(pictures)
            for _ in range(3):
                found = self.store.rows("assets", id=f"eq.{row['id']}")
                if not found or self.mark_thumbnails(found[0], pictures, released):
                    break
            if not found:
                # The entry went while its pictures were made
                self.store.remove(LIBRARY_BUCKET, [picture for picture in pictures.values() if picture])
        if left > 0:
            events_made, events_settled, left = self.make_event_thumbnails(project_id, left)
            made, settled = made + events_made, settled + events_settled
        if left <= 0 and settled:
            try:
                self.jobs.thumbnails(project_id)
            except Exception:
                # The next reading of the library asks again
                pass
        return made

    def make_event_thumbnails(self, project_id: str, budget: int) -> tuple[int, int, int]:
        """Make the pictures the files of a project's log lack, up to `budget`; returns how many were made, settled, and left.

        A preview's, a card's, a page's, and a generation's files are kept on
        their events (`PICTURED_FILES`), and each is given its picture as it
        arrives (`thumbnailed`); one whose picture this machine could not
        make then, or one written before pictures were made, has no `thumb`
        and would show no picture before it plays. The newest events are
        done first, since they are the ones a person is looking at. A file
        whose picture is already stored beside it (a card's file named by its
        library entry's tag, whose picture the entry's job made) is only
        recorded; any other is made as a library file's is
        (`stored_thumbnail`). The one change ever made to a written event is
        this: its files gain `thumb`, the picture's path or null for a file
        that has none, so it is never read for one again, while a file this
        machine could not read now (`thumbs.Unavailable`) is left without, for
        a later job. The event is read again just before it is written, and
        only files still without `thumb` are changed, so a write from another
        job meanwhile is kept; two jobs at once may make one picture twice,
        at the same path, which costs a second making and nothing else.
        """
        made = settled = 0
        kinds = ",".join(PICTURED_FILES)
        for row in self.store.every("project_events", project_id=f"eq.{project_id}", kind=f"in.({kinds})", order="id.desc"):
            if budget <= 0:
                break
            held = PICTURED_FILES[row["kind"]]
            files = row["data"].get(held)
            if not isinstance(files, list):
                continue
            wanted = list({item["path"]: item for item in files if isinstance(item, dict) and wants_picture(item)}.values())[:budget]
            if not wanted:
                continue
            budget -= len(wanted)
            stored = self.store.sign(LIBRARY_BUCKET, [thumbs.path_of(item["path"]) for item in wanted], SIGNED_URL_SECONDS)
            pictures: dict[str, str | None] = {}
            for item in wanted:
                if thumbs.path_of(item["path"]) in stored:
                    pictures[item["path"]] = thumbs.path_of(item["path"])
                    continue
                try:
                    pictures[item["path"]] = self.stored_thumbnail(item, None)
                except thumbs.Unavailable:
                    continue
                made += 1 if pictures[item["path"]] else 0
            settled += len(pictures)
            if not pictures:
                continue
            found = self.store.rows("project_events", id=f"eq.{row['id']}")
            if not found or not isinstance(found[0]["data"].get(held), list):
                continue
            data = found[0]["data"]
            kept = [
                {**item, "thumb": pictures[item["path"]]}
                if isinstance(item, dict) and wants_picture(item) and item.get("path") in pictures
                else item
                for item in data[held]
            ]
            self.store.update("project_events", {"data": {**data, held: kept}}, id=f"eq.{row['id']}")
        return made, settled, budget

    def mark_thumbnails(
        self, row: dict[str, Any], marks: dict[str, str | None], released: frozenset[str] = frozenset()
    ) -> bool:
        """Set `thumb` on the entry's files `marks` names, and take it off those `released` names, by path.

        The write holds only while the entry is still as `row` read it, and
        moves its `updated_at` on (`later`); returns whether it held.
        """
        media = [
            {key: value for key, value in item.items() if key != "thumb"}
            if item["path"] in released
            else {**item, "thumb": marks[item["path"]]} if item["path"] in marks else item
            for item in row["media"]
        ]
        return bool(
            self.store.update(
                "assets",
                {"media": media, "updated_at": later(row["updated_at"])},
                id=f"eq.{row['id']}",
                updated_at=f"eq.{row['updated_at']}",
            )
        )

    def stored_thumbnail(self, item: dict[str, Any], data: bytes | None) -> str | None:
        """Make the picture of a media item's file and store it beside the file; returns its path, or nothing for none.

        `data` is the file where it is in hand, as it is when it arrives;
        otherwise it is read from the bucket, up to what is read for a
        picture. Nothing is returned only where that is the file's verdict:
        it cannot be read for a picture (`thumbs.NoThumb`, a file over the
        limit), or Storage refuses it with a 4xx (it is gone).

        Raises:
            thumbs.Unavailable: The picture could not be made or stored now, for this machine's or
                Storage's reasons (no program, a 5xx, a network error), and may be tried again.
        """
        source = thumbs.source_of(item)
        if source is None:
            return None
        try:
            if data is None:
                data = self.store.download(LIBRARY_BUCKET, item["path"], thumbs.THUMB_SOURCE_BYTES)
            picture = thumbs.make(data, source)
            path = thumbs.path_of(item["path"])
            self.store.upload(LIBRARY_BUCKET, path, picture, "image/jpeg")
        except (thumbs.NoThumb, ValueError):
            return None
        except httpx.HTTPStatusError as error:
            if error.response.status_code < 500:
                return None
            raise thumbs.Unavailable(str(error)) from None
        except (httpx.HTTPError, OSError) as error:
            raise thumbs.Unavailable(str(error)) from None
        return path

    def thumbnailed(self, item: dict[str, Any], data: bytes) -> dict[str, Any]:
        """A media item as it is stored, with the path of the picture made of its file (`data`, in hand) as `thumb`.

        Wherever a file arrives (the person's upload, a generation, a file
        kept from an engine, a preview, a card's file) its picture is made
        then, bounded by `thumbs.THUMB_SECONDS`. `thumb` is null where none
        can be made of the file, and absent for a file that has no picture to
        make or whose picture could not be made now (`thumbs.Unavailable`),
        which a reading of the library then asks a job for.
        """
        if thumbs.source_of(item) is None:
            return item
        try:
            return {**item, "thumb": self.stored_thumbnail(item, data)}
        except thumbs.Unavailable:
            return item

    def owned_asset(self, project: dict[str, Any], asset_id: str) -> dict[str, Any]:
        """An entry of the project's library.

        Raises:
            Refused: 404 for one that is not this project's.
        """
        found = (
            self.store.rows("assets", id=f"eq.{asset_id}", project_id=f"eq.{project['id']}") if is_id(asset_id) else []
        )
        if not found:
            raise Refused(404, "No such library entry.")
        return found[0]

    def create_asset(
        self,
        user: User,
        project_id: str,
        section: str,
        name: str,
        tag: str | None = None,
        description: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Add an entry to the user's project's library."""
        project = self.owned_project(user, project_id)
        return self.public_asset(self.new_asset(project, section, name, tag, description, metadata or {}), {})

    def new_asset(
        self,
        project: dict[str, Any],
        section: str,
        name: str,
        tag: str | None,
        description: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        """Insert a library entry, adding its section to the project's where it is new.

        Raises:
            Refused: 400 for a blank section or name or a malformed tag, 409 for a tag another entry has.
        """
        sections = clean_sections([section])
        cleaned = " ".join(name.split())[:120]
        if not sections or not cleaned:
            raise Refused(400, "A library entry needs a section and a name.")
        tag = normal_tag(tag)
        self.check_tag_free(project, tag, None)
        row = self.store.insert(
            "assets",
            {
                "project_id": project["id"],
                "section": sections[0],
                "name": cleaned,
                "tag": tag,
                "description": description[:4000],
                "metadata": approval.settled_metadata(metadata),
            },
        )
        self.add_section(project, sections[0])
        self.touch(project["id"])
        return row

    def check_tag_free(self, project: dict[str, Any], tag: str | None, asset_id: str | None) -> None:
        """Refuse a tag another entry of the project has, with 409."""
        if tag is not None and any(
            row["id"] != asset_id for row in self.store.rows("assets", project_id=f"eq.{project['id']}", tag=f"eq.{tag}")
        ):
            raise Refused(409, f"Another library entry is already tagged {tag}.")

    def add_section(self, project: dict[str, Any], section: str) -> None:
        """Append a section to the project's library where it does not have it, in the row given too."""
        if section.lower() in (name.lower() for name in project["library_sections"]):
            return
        project["library_sections"] = clean_sections([*project["library_sections"], section])
        self.store.update("projects", {"library_sections": project["library_sections"]}, id=f"eq.{project['id']}")

    def update_asset(self, user: User, project_id: str, asset_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        """Change an entry of the user's project's library; the keys of `changes` are the fields to change."""
        project = self.owned_project(user, project_id)
        row = self.change_asset(project, self.owned_asset(project, asset_id), changes)
        return self.shown_assets([row])[0]

    def change_asset(self, project: dict[str, Any], row: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
        """Change the fields of an entry that `changes` names, a blank tag clearing the tag, and return the entry.

        Metadata is stored settled (`approval.settled_metadata`), and a
        `status` sets the entry's status in it over whatever else it holds
        (`approval.with_status`), which is how the person approves an entry
        or moves it to the proposals from the library.

        Raises:
            Refused: 400 for a blank section or name, a malformed tag, or a status that is none of
                `approval.STATUSES`, 409 for a tag another entry has.
        """
        update: dict[str, Any] = {}
        if "section" in changes:
            sections = clean_sections([changes["section"] or ""])
            if not sections:
                raise Refused(400, "A library entry needs a section.")
            update["section"] = sections[0]
            self.add_section(project, sections[0])
        if "name" in changes:
            update["name"] = " ".join((changes["name"] or "").split())[:120]
            if not update["name"]:
                raise Refused(400, "A library entry needs a name.")
        if "tag" in changes:
            update["tag"] = normal_tag(changes["tag"])
            self.check_tag_free(project, update["tag"], row["id"])
        if "description" in changes:
            update["description"] = (changes["description"] or "")[:4000]
        if "metadata" in changes:
            update["metadata"] = approval.settled_metadata(changes["metadata"] or {})
        if changes.get("status") is not None:
            try:
                update["metadata"] = approval.with_status(update.get("metadata", row["metadata"]), changes["status"])
            except ValueError as wrong:
                raise Refused(400, str(wrong)) from None
        if not update:
            return row
        update["updated_at"] = now()
        changed = self.store.update("assets", update, id=f"eq.{row['id']}")[0]
        self.touch(project["id"])
        return changed

    def delete_asset(self, user: User, project_id: str, asset_id: str) -> None:
        """Delete an entry of the user's project's library, and its files and their pictures.

        The picture of every file that may have one is removed whether or not
        its item says it has one, since a write that raced its making may have
        lost the mark, and removing a path with nothing at it does nothing.
        An entry that holds a voice of the account's own deletes that voice
        first, at its service and from the account's records (`forget_held`),
        so removing it from the library is a way to delete the voice that
        needs no turn and so works at any balance.

        Raises:
            Refused: 404 for a project or an entry that is not the user's; 503 (`VOICE_NOT_DELETED`) where
                the entry's voice could not be deleted at its service, and the entry then stays.
        """
        project = self.owned_project(user, project_id)
        row = self.owned_asset(project, asset_id)
        self.forget_held(user, row)
        paths = [item["path"] for item in row["media"]]
        paths += [thumbs.path_of(path) for path, item in zip(paths, row["media"]) if thumbs.source_of(item)]
        if paths:
            self.store.remove(LIBRARY_BUCKET, paths)
        self.store.delete("assets", id=f"eq.{row['id']}", project_id=f"eq.{project['id']}")
        self.touch(project["id"])

    def clear_media(self, project: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
        """Take every file out of an entry, and out of the bucket with their pictures, keeping the entry; returns it.

        A brand kit read again replaces its entry's files this way
        (`Agent.tool_brand_kit`), so the entry holds the kit's files alone.
        The files are read under the entry's lock, as `store_media` writes
        them, and removed from the bucket once the entry no longer names them.
        """
        with self.library_lock(f"entry:{row['id']}"):
            current = self.store.rows("assets", id=f"eq.{row['id']}")
            media = (current[0] if current else row)["media"]
            changed = self.store.update("assets", {"media": [], "updated_at": now()}, id=f"eq.{row['id']}")
        paths = [item["path"] for item in media]
        paths += [thumbs.path_of(path) for path, item in zip(paths, media) if thumbs.source_of(item)]
        if paths:
            self.store.remove(LIBRARY_BUCKET, paths)
        self.touch(project["id"])
        return changed[0] if changed else {**row, "media": []}

    def save_brand(self, project: dict[str, Any], kit: dict[str, Any]) -> bool:
        """Keep a brand kit on the project (`projects.brand`), in the row given too; whether the database kept it.

        A database from before the column's migration refuses the write, which
        is logged and answered `False`: the kit's files are in the library
        all the same, and the agent says the kit lasts this turn alone.
        """
        try:
            self.store.update("projects", {"brand": kit}, id=f"eq.{project['id']}")
        except httpx.HTTPStatusError:
            log.warning("the brand kit of project %s could not be saved", project["id"], exc_info=True)
            return False
        project["brand"] = kit
        return True

    def add_media(
        self, user: User, project_id: str, asset_id: str, filename: str, content_type: str, data: bytes
    ) -> dict[str, Any]:
        """Add a file the user uploaded to an entry of their project's library.

        An image is marked `unread`, so the next turn reads it before the
        agent's first step as it reads a picture a message attaches
        (`Agent.uploaded`). Every file is marked as the person's own
        (`video_look.UPLOADED_MARK`): no message names it, and nothing else
        of an entry says who put its file there.

        Raises:
            Refused: 400 for an empty file, 413 for one over `MEDIA_LIMIT_BYTES`.
        """
        project = self.owned_project(user, project_id)
        row = self.owned_asset(project, asset_id)
        if not data:
            raise Refused(400, "That file is empty.")
        if len(data) > MEDIA_LIMIT_BYTES:
            raise Refused(413, f"A library file can be up to {MEDIA_LIMIT_BYTES // (1024 * 1024)} MB.")
        marks = {video_look.UPLOADED_MARK: True, **({"unread": True} if media_kind(content_type) == "image" else {})}
        return self.shown_assets([self.store_media(project, row, data, content_type, filename, marks)])[0]

    def library_lock(self, key: str) -> threading.Lock:
        """The lock under which this process reads and writes one part of the library: an entry by its id, a project's by its own.

        A change of an entry's media is read, then written whole, and an
        entry made by its name is looked for, then made; two calls of a
        turn that run at once may do either to the same entry. A key always
        takes the same one of `LIBRARY_LOCKS` locks, so the count stays fixed
        however many entries a process touches, and two keys that share one
        only wait on each other for the moment of their write.
        """
        return self._library_locks[hash(key) % LIBRARY_LOCKS]

    def store_media(
        self,
        project: dict[str, Any],
        row: dict[str, Any],
        data: bytes,
        content_type: str,
        filename: str,
        facts: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Store a file in the library bucket as the entry's newest, under its user's and project's folder.

        The entry keeps the file's size, and `facts` beside it where given:
        what is cheap to know of the file while it is in hand
        (`reading.facts`), and the picture made of it (`thumbnailed`). The
        entry's media are read and written under its lock (`library_lock`),
        so files stored at once into one entry are all kept. A file over
        storage's cap is stored as `fitted` makes it, and its item says the
        size it came at (`fitted_from`).

        Raises:
            NotKept: as `fitted` and `put_file` do.
        """
        fitted = self.fitted(data, content_type, filename)
        path = f"{project['user_id']}/{project['id']}/{row['id']}/{uuid.uuid4().hex[:12]}-{safe_name(fitted.name)}"
        self.put_file(path, fitted)
        item = {
            "kind": media_kind(fitted.content_type),
            "path": path,
            "name": fitted.name[:120] or "file",
            "content_type": fitted.content_type,
            "size": len(fitted.data),
            **(facts or {}),
            **({"fitted_from": fitted.original_bytes} if fitted.original_bytes else {}),
        }
        return self.newest_media(project, row, self.thumbnailed(item, fitted.data))

    def fitted(self, data: bytes, content_type: str, filename: str) -> fitting.Fitted:
        """A file as storage keeps it: as it came where it fits under `Config.storage_file_limit_bytes`, else encoded to fit.

        Every file the library stores goes through here (`store_media`, a
        generation kept beside the project, a file sent to fal), so the cap is
        met in one place and a paid generation is never lost to it
        (`fitting.py` says what the fit keeps and what it costs).

        Raises:
            NotKept: 413 for a file over the cap that cannot be made to fit, with why.
        """
        cap = self.config.storage_file_limit_bytes
        try:
            return fitting.fit(data, content_type, filename, cap)
        except fitting.Unfit as why:
            raise NotKept(
                413, f"{filename} is {fitting.said_size(len(data))}, over the {fitting.said_size(cap)} storage keeps a file at, "
                f"and {why}, so it was not kept.",
            ) from None

    def put_file(self, path: str, fitted: fitting.Fitted) -> None:
        """Store a fitted file at a path of the library bucket, a refusal said in plain words.

        Storage's own error names its address, which reaches neither the
        person nor the agent: what it refused and its status and message are
        said, and the operator's log keeps the rest.

        Raises:
            NotKept: 502 where storage did not take the file.
        """
        try:
            self.store.upload(LIBRARY_BUCKET, path, fitted.data, fitted.content_type)
        except httpx.HTTPStatusError as error:
            log.warning("Storage refused %s (%s bytes)", path, len(fitted.data), exc_info=True)
            raise NotKept(502, f"Storage refused to keep {fitted.name} ({storage_said(error.response)}), so it was not kept.") from None
        except httpx.TransportError:
            log.warning("Storage could not be reached for %s", path, exc_info=True)
            raise NotKept(502, f"Storage could not be reached to keep {fitted.name}, so it was not kept.") from None

    def copy_media(self, project: dict[str, Any], row: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
        """Store a copy of another entry's media item as this entry's newest, copied inside Storage with its picture.

        The bytes never pass through this process (`Store.copy`), and the copy
        is a file of the entry's own folder, as `store_media` names one, so
        deleting either entry leaves the other's file. The item keeps what is
        known of the file, its record of what made it (`made_with`) included,
        since the bytes are the same. Its picture is copied beside it; where
        Storage refuses that copy, the item is kept without the mark, and the
        next reading of the library asks a job to make the picture, as it does
        for any file stored without one.

        Raises:
            httpx.HTTPStatusError: Storage refused to copy the file itself, a 4xx where it is gone.
        """
        path = f"{project['user_id']}/{project['id']}/{row['id']}/{uuid.uuid4().hex[:12]}-{safe_name(item['name'])}"
        self.store.copy(LIBRARY_BUCKET, item["path"], LIBRARY_BUCKET, path)
        copied = {**{key: value for key, value in item.items() if key != "thumb"}, "path": path}
        if "thumb" in item and not item["thumb"]:
            copied["thumb"] = item["thumb"]
        elif item.get("thumb"):
            try:
                self.store.copy(LIBRARY_BUCKET, item["thumb"], LIBRARY_BUCKET, thumbs.path_of(path))
                copied["thumb"] = thumbs.path_of(path)
            except httpx.HTTPStatusError:
                log.warning("The picture of a copied library file could not be copied", exc_info=True)
        return self.newest_media(project, row, copied)

    def newest_media(self, project: dict[str, Any], row: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
        """Put a stored file's item first among the entry's media, under the entry's lock (`library_lock`), and return the entry."""
        with self.library_lock(f"entry:{row['id']}"):
            # Read again after the picture, which takes up to seconds, so a job's marks written meanwhile are kept
            current = self.store.rows("assets", id=f"eq.{row['id']}")
            media = (current[0] if current else row)["media"]
            changed = self.store.update("assets", {"media": [item, *media], "updated_at": now()}, id=f"eq.{row['id']}")
        self.touch(project["id"])
        return changed[0]

    def attach(
        self, user: User, project_id: str, filename: str, content_type: str, data: bytes
    ) -> dict[str, Any]:
        """Keep a file the person attaches to a message as an entry of their project's library, and return it.

        The entry is the file's own, named after it in the section
        `ATTACHMENTS` (`attachment_entry`), and keeps what is cheap to know of
        the file while it is here (`reading.facts`), which the turn's message
        lists. The message names it afterwards by its ID (`send_message`).

        Raises:
            Refused: 400 for an empty file, 413 for one over `MEDIA_LIMIT_BYTES`.
        """
        project = self.owned_project(user, project_id)
        if not data:
            raise Refused(400, "That file is empty.")
        if len(data) > MEDIA_LIMIT_BYTES:
            raise Refused(413, f"A library file can be up to {MEDIA_LIMIT_BYTES // MEGABYTE} MB.")
        name = " ".join(filename.split())[:120] or "file"
        row = self.attachment_entry(project, name)
        facts = reading.facts(data, name, content_type, media_kind(content_type))
        return self.shown_assets([self.store_media(project, row, data, content_type, name, facts)])[0]

    def attachment_entry(self, project: dict[str, Any], name: str) -> dict[str, Any]:
        """A new entry of the section `ATTACHMENTS` for a file of this name, tagged after it and unique in the project.

        The tag is the file's name as a tag (`attachment_tag`), as
        `tagged_entry` numbers it.
        """
        try:
            return self.tagged_entry(project, ATTACHMENTS, name, attachment_tag(name), "", {})
        except Taken:
            raise Refused(409, "Another file is being attached under the same name. Try again.") from None

    def tagged_entry(
        self, project: dict[str, Any], section: str, name: str, body: str, description: str, metadata: dict[str, Any]
    ) -> dict[str, Any]:
        """A new entry of a section, tagged `@` and `body` (a tag's body, `TAG_BODY`), numbered from 2 where another entry has it.

        Two entries of one tag may be made at once, and the database's unique
        tag decides between them: the one refused takes the next number.

        Raises:
            Taken: Every number tried was taken while this tried them.
        """
        taken = {row["tag"] for row in self.project_assets(project) if row["tag"]}
        for number in range(1, len(taken) + 3):
            suffix = "" if number == 1 else f"-{number}"
            tag = f"@{body[: TAG_CHARACTERS - len(suffix)].rstrip('-_')}{suffix}"
            if tag in taken:
                continue
            try:
                return self.new_asset(project, section, name, tag, description, metadata)
            except Taken:
                taken.add(tag)
            except Refused as refused:
                if refused.status != 409:
                    raise
                taken.add(tag)
        raise Taken("assets")

    def upsert_asset(
        self,
        project: dict[str, Any],
        section: str,
        name: str,
        tag: str | None,
        description: str | None,
        metadata: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], bool]:
        """The agent's write to the library: change the entry with the tag, or make it; returns it and whether it is new.

        Without a tag, the entry is the section's of that name. Metadata given
        is merged into what the entry has, so the agent can add a field
        without restating the rest, and its status is stored settled
        (`approval.settled_metadata`).
        """
        tag = normal_tag(tag)
        for row in self.project_assets(project):
            if (row["tag"] == tag) if tag else (row["section"].lower() == section.lower() and row["name"] == name):
                changes: dict[str, Any] = {"section": section, "name": name}
                if description is not None:
                    changes["description"] = description
                if metadata is not None:
                    changes["metadata"] = {**row["metadata"], **metadata}
                return self.change_asset(project, row, changes), False
        return self.new_asset(project, section, name, tag, description or "", metadata or {}), True

    def assets_by_tags(self, project: dict[str, Any], tags: list[str]) -> list[dict[str, Any]]:
        """The project's entries with these tags, in the order given.

        Raises:
            Refused: 404 naming the first tag no entry has.
        """
        tagged = {row["tag"]: row for row in self.project_assets(project) if row["tag"]}
        found = []
        for tag in tags:
            row = tagged.get(normal_tag(tag))
            if row is None:
                raise Refused(404, f"No library entry is tagged {tag}.")
            found.append(row)
        return found

    # The ready-made catalog (`catalog.py`)

    def catalog_items(self, query: str, kind: str | None, pack: str | None, limit: int, offset: int) -> dict[str, Any]:
        """A page of the ready-made catalog, as `catalog.search` finds it; the route reads it for a signed-in person alone."""
        import catalog  # catalog imports this module, so it is read once both are loaded

        return catalog.search(self.store, query, kind, pack, limit, offset)

    def add_from_catalog(self, user: User, project_id: str, asset_id: str, place: bool) -> dict[str, Any]:
        """Add a piece of the catalog to the user's project's library, and with `place` to its Three.js game: `{entry, placed}`.

        `catalog.add` does both, the agent's `catalog_add` through the same
        call. The game is changed only where `place` asks and the project's
        kind plays one (`Catalog.game_app`); elsewhere `placed` is null and
        nothing fails. With no page to ask, the piece stands ahead of where the
        player starts (`catalog.LogWorld`).

        Raises:
            Refused: 404 for a project that is not the user's or a piece the catalog lacks; and as `catalog.add` does.
        """
        import catalog

        project = self.owned_project(user, project_id)
        world = catalog.LogWorld(self, project) if place and self.catalog.game_app(project) else None
        added = catalog.add(self, project, asset_id, world)
        return {"entry": self.shown_assets([added.entry])[0], "placed": added.placed}

    # Events and the agent's turns

    @staticmethod
    def public_event(row: dict[str, Any]) -> dict[str, Any]:
        """An event as the API shows it."""
        return {name: row[name] for name in EVENT_FIELDS}

    @staticmethod
    def turn_running(project: dict[str, Any]) -> bool:
        """Whether the project has a turn whose worker was heard from lately."""
        seen = project.get("turn_seen_at")
        if not project.get("turn_id") or not seen:
            return False
        return (datetime.now(timezone.utc) - datetime.fromisoformat(seen)).total_seconds() < TURN_STALE_SECONDS

    def events(self, user: User, project_id: str, after: int = 0) -> dict[str, Any]:
        """The project's events after the one numbered `after`, up to `EVENTS_PAGE`, whether more follow, and whether a turn is running.

        The project is read before the events, so a page told no turn is
        running has every event of the last one, its `turn_end` included.
        `more` is said of a full page, so a page that comes back to a log far
        ahead of it reads the next one at once rather than at its next poll.
        """
        project = self.owned_project(user, project_id)
        rows = self.store.rows(
            "project_events", project_id=f"eq.{project['id']}", id=f"gt.{int(after)}", order="id.asc", limit=str(EVENTS_PAGE)
        )
        return {"events": self.shown_events(rows), "more": len(rows) == EVENTS_PAGE, "running": self.turn_running(project)}

    def events_before(self, user: User, project_id: str, before: int | None = None) -> dict[str, Any]:
        """The end of the project's log, or with `before` the page of events before that one, and whether a turn is running.

        A page opens a project on its log's end, so the conversation is drawn
        at once where the agent is now, and fills in what came before behind
        it. The end is the newest `EVENTS_TAIL` events reached back to where
        the oldest turn among them started (its first event, the message that
        opened it), so the turns it shows fold as they would from the log's
        start; it never holds more than one page, so a turn longer than that
        opens partway through and the page fills in its start. A page before
        an event is the `EVENTS_PAGE` events before it, in order, which only
        fill in the log toward its start and need no such edge: an empty one
        means the start was reached.
        """
        project = self.owned_project(user, project_id)
        newest = {"project_id": f"eq.{project['id']}", "order": "id.desc", "limit": str(EVENTS_PAGE)}
        if before is not None:
            newest["id"] = f"lt.{int(before)}"
        rows = self.store.rows("project_events", **newest)[::-1]
        if before is None:
            turn = next((row["turn_id"] for row in rows[-EVENTS_TAIL:] if row["turn_id"]), None)
            start = max(0, len(rows) - EVENTS_TAIL)
            rows = rows[next((index for index, row in enumerate(rows) if turn and row["turn_id"] == turn), start):]
        return {"events": self.shown_events(rows), "running": self.turn_running(project)}

    @staticmethod
    def event_files(row: dict[str, Any]) -> list[dict[str, Any]]:
        """The files an event of the log shows, each kept by its path in the bucket.

        A `preview`'s items, an interactive card's or an artifact's files, and
        the library files a `browser_request` asks a page to import
        (`SIGNED_FILES`), with an artifact's page itself, the results under a
        call (`tool_end`'s `media`), the files of the entry a `library`
        event carries, and a game's character's picture and model.
        """
        data = row["data"]
        if row["kind"] == GAME_EVENT:
            character = data.get("character") or {}
            named = [character[name] for name in GAME_FILES if character.get(name)] + list(data.get("files") or [])
            return [item for item in named if own_path(row["project_id"], item.get("path"))]
        if row["kind"] == "artifact":
            return [*data.get("media", []), *([{"path": data["path"]}] if data.get("path") else [])]
        if row["kind"] in SIGNED_FILES:
            return data.get(SIGNED_FILES[row["kind"]], [])
        if row["kind"] == "tool_end":
            return data.get("media", [])
        if row["kind"] == "library":
            return data.get("asset", {}).get("media", [])
        return []

    def shown_events(self, rows: list[dict[str, Any]], slim: bool = True) -> list[dict[str, Any]]:
        """Events as the API shows them, every file in them under a link signed for this reading.

        The log keeps a file by its path in the bucket, never by a link: a
        link expires within the hour, and a conversation is what a person
        scrolls back through the next day. So each page of events is signed
        as it is read, in one request for all of its files (`event_files`) and
        their pictures, each shown as its file's `thumb_url` (`thumb_link`);
        a file that has no picture yet is given one by a job the reading asks
        for (`picture_events`), which a later reading shows. A
        preview's or a card's file, a file a page is asked to import, or a
        call's result, that is gone is left out; a library entry keeps its
        place with no link, as the library shows it. An event of a kind that
        may carry files and carries none (a `browser_request` that imports
        nothing) is shown as it is. An artifact's page is signed with its
        files, as its `url` beside the `path` it is kept at. A game's
        character keeps each of its files as `{name, url}` in place of its
        path, and one that is gone as nothing (`shown_character`). A call's
        result is named as the library names it, by the name it was kept
        under (`Agent.keep`), or, kept before it had one, by its file's name
        without the prefix its upload gave it (`stored_name`). Every
        `game` event but each project's newest is served slim (`slim_games`);
        a call's `draft`, the provider's private id of a video it can finish
        (`Agent.tool_finish_draft`), is left out;
        the agent's thoughts and the title of a call of `media_models.MODEL_TOOLS`
        pass `media_models.shown`, here rather than where they are written, so
        that sessions already in the log read so too and the log keeps the
        model's own words;
        a caller that holds the newest already (`game_read`) passes `slim`
        false, so a newer event landing meanwhile cannot slim it.
        """
        rows = self.slim_games(rows) if slim else rows
        self.picture_events(rows)
        paths = media_paths([item for row in rows for item in self.event_files(row)])
        links = self.store.sign(LIBRARY_BUCKET, paths, SIGNED_URL_SECONDS) if paths else {}
        shown = []
        for row in rows:
            event, data = self.public_event(row), row["data"]
            if row["kind"] == "tool_end" and "draft" in data:
                data = {key: value for key, value in data.items() if key != "draft"}
                event["data"] = data
            worded = "text" if row["kind"] == "thinking" else None
            if row["kind"] == "tool_start" and data.get("tool") in media_models.MODEL_TOOLS:
                worded = "title"
            if worded in data:
                data = {**data, worded: media_models.shown(data[worded])}
                event["data"] = data
            held = SIGNED_FILES.get(row["kind"])
            if held in data:
                items = [
                    {**{key: value for key, value in item.items() if key not in ("path", "thumb")}, "url": links[item["path"]]}
                    | thumb_link(item, links)
                    for item in data[held]
                    if item["path"] in links
                ]
                event["data"] = {**data, held: items}
                if row["kind"] == "artifact" and data.get("path") in links:
                    event["data"]["url"] = links[data["path"]]
            elif row["kind"] == "tool_end" and "media" in data:
                media = [
                    {"kind": item["kind"], "name": item.get("name") or stored_name(item["path"]), "url": links[item["path"]]}
                    | made_with_of(item)
                    | thumb_link(item, links)
                    for item in data["media"]
                    if item["path"] in links
                ]
                event["data"] = {**data, "media": media}
            elif row["kind"] == "library" and "asset" in data:
                event["data"] = {**data, "asset": self.public_asset(data["asset"], links)}
            elif row["kind"] == GAME_EVENT:
                event["data"] = self.shown_game(row, links)
            shown.append(event)
        return shown

    def picture_events(self, rows: list[dict[str, Any]]) -> None:
        """Ask for the pictures the files of these events lack (`make_event_thumbnails`), once for each project that has any.

        A file kept on its event before its picture was made, or whose
        picture this machine could not make as it arrived, gets one this way,
        the first time a reading shows it, with nothing to run by hand; a
        later reading shows it. The reading neither waits for the job nor
        fails for it.
        """
        projects = {
            row["project_id"]
            for row in rows
            if row["kind"] in PICTURED_FILES
            and isinstance(row["data"].get(PICTURED_FILES[row["kind"]]), list)
            and any(isinstance(item, dict) and wants_picture(item) for item in row["data"][PICTURED_FILES[row["kind"]]])
        }
        for project_id in projects:
            try:
                self.jobs.thumbnails(project_id)
            except Exception:
                # The pictures are asked for again by the next reading
                pass

    def slim_games(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """The rows with every `game` event but each project's newest served without its world, scripts, and files (`GAME_HEAVY`).

        A page plays the highest `rev` it has, so only the newest manifest is
        needed whole; the rest still say what changed and when. Which is
        newest is the log's to say, one read a project, and only where the
        rows hold a game event at all.
        """
        projects = {row["project_id"] for row in rows if row["kind"] == GAME_EVENT}
        newest = {}
        for project_id in projects:
            found = self.store.rows("project_events", project_id=f"eq.{project_id}", kind=f"eq.{GAME_EVENT}", order="id.desc", limit="1")
            newest[project_id] = found[0]["id"] if found else None
        return [
            {**row, "data": {key: value for key, value in row["data"].items() if key not in GAME_HEAVY}}
            if row["kind"] == GAME_EVENT and row["id"] != newest.get(row["project_id"])
            else row
            for row in rows
        ]

    def shown_game(self, row: dict[str, Any], links: dict[str, str]) -> dict[str, Any]:
        """A game's manifest as a page reads it: its character's files and every file it names as `{name, url}` under this reading's links.

        A file that is gone, or that lies outside the project's own folder
        of the bucket (`event_files`), is `{name, url: null}` among the
        files, and nothing in the character's place, so the page says which
        one it could not have.
        """
        data = row["data"]
        shown = dict(data)
        if data.get("character"):
            shown["character"] = self.shown_character(data["character"], links)
        if "files" in data:
            shown["files"] = [
                {"name": item["name"], "url": links.get(item["path"]) if own_path(row["project_id"], item["path"]) else None}
                for item in data["files"]
            ]
        return shown

    @staticmethod
    def shown_character(character: dict[str, Any], links: dict[str, str]) -> dict[str, Any]:
        """A game's character as a page reads it: each file `{name, url}` under a link of this reading, or nothing where it is gone."""
        files = {
            name: {"name": character[name]["name"], "url": links[character[name]["path"]]}
            if character.get(name) and character[name]["path"] in links
            else None
            for name in GAME_FILES
        }
        return {**character, **files}

    def add_event(self, project_id: str, turn_id: str | None, kind: str, data: dict[str, Any]) -> dict[str, Any]:
        """Append an event to a project's log."""
        row = self.store.insert("project_events", {"project_id": project_id, "turn_id": turn_id, "kind": kind, "data": data})
        return self.public_event(row)

    def send_message(
        self,
        user: User,
        project_id: str,
        text: str,
        ui: dict[str, Any] | None = None,
        priority: str = PRIORITIES[0],
        attachments: list[str] | None = None,
        screen: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Give the agent of the user's project this message, and return `{turn_id, queued}`.

        With no turn running the message starts one, handed to a job. While
        one runs the message is queued under it (`queued`), a `user_message`
        of that turn marked so, with how soon the person wants it read: `next`,
        at the agent's next step, or `now`, cutting short what it is writing.
        The turn reads it as it works, and one it never reads starts the next
        turn (`moody_send_message`, `moody_next_turn`). Either way the answer
        names the turn the message went to.

        `ui` locks in an interactive card the agent showed, `{ui_id, value}`:
        the card has to be one of the project's `ui` events, and its state is
        kept on the turn's `user_message` event as it was sent. A message
        that locks a card in may have no words of its own, and is never
        queued: a card that waits ends its turn. A card whose style picker
        answers with a style of the library makes it the project's video style
        (`chosen_style`) before the turn reads the project, and one that
        chooses between library entries or approves them marks them
        (`mark_locked`) the same way. `attachments` are the IDs of
        entries of the project's library the message attaches (`attach` makes
        one of a file), kept on its event in the order given, whether it starts
        a turn or is queued; a message of attachments alone may have no words
        either. `screen` is where on a Cut Room edit's timeline the person was
        looking as they wrote (`timeline.screen_of`), kept on the event the same
        way, which the agent reads as one line beside their words
        (`timeline.screen_line`).

        Raises:
            Refused: 503 while no agent is configured or its job cannot be started, 400 for an empty
                message, a `ui` that is not a card and its state, a style the catalog does not have, or a priority that is none of
                `turn.PRIORITIES`, 404 for a card the project never showed or an attachment that is
                no entry of the project's library or a `screen` that is not one, 413 for a message over `MESSAGE_LIMIT`, a state over
                `UI_VALUE_LIMIT_BYTES`, or more attachments than `ATTACHMENTS_PER_MESSAGE`, 409 for a
                card locked in while another turn runs, and 402 at a balance of nothing for a turn that would run
                on Moody's key (`out_of_credits`); a turn on the person's own key or ChatGPT plan
                (`runs_on_own_key`) runs at any balance, since its model costs them no credits.
        """
        if not self.config.agent:
            raise Refused(503, "The agent is not switched on yet.")
        text = text.strip()
        if not text and ui is None and not attachments:
            raise Refused(400, "Write a message first.")
        if len(text) > MESSAGE_LIMIT:
            raise Refused(413, "That message is too long.")
        if priority not in PRIORITIES:
            raise Refused(400, f"A message is read {' or '.join(PRIORITIES)}.")
        try:
            looking = timeline.screen_of(screen) if screen is not None else None
        except ValueError as wrong:
            raise Refused(400, str(wrong)) from None
        project = self.owned_project(user, project_id)
        profile = self.profile(user)
        self.note_presence(user.id)
        if self.spendable(self.usage(profile)) <= 0 and not self.runs_on_own_key(profile):
            raise self.out_of_credits(profile, "keep going")
        attached = self.attached(project, attachments or [])
        locked, card = self.locked_card(project, ui) if ui is not None else (None, {})
        kind = self.chosen_kind(project, card, locked["value"]) if locked else None
        style = self.chosen_style(card, locked["value"]) if locked else None
        sent = self.store.rpc(
            "moody_send_message",
            p_project=project["id"],
            p_user=user.id,
            p_text=text,
            p_stale_seconds=TURN_STALE_SECONDS,
            p_ui=locked,
            p_priority=priority,
            p_attachments=attached or None,
            # Left out where none was given, so a message without one is sent on a database before `p_screen` too
            **({} if looking is None else {"p_screen": looking}),
        )
        if sent["queued"]:
            self.name_soon(project, text)
            return sent
        turn_id = sent["turn_id"]
        if kind is not None:
            # After the turn is the project's and before its job reads the project: the turn begins knowing its kind
            self.set_kind(project, kind)
        if style is not None:
            # As for the kind: the turn the pick starts reads the project with its style
            self.store.update("projects", {"video_style": style, "updated_at": now()}, id=f"eq.{project['id']}")
        if locked:
            self.mark_locked(project, card, locked["value"])
        self.run_turn(project["id"], turn_id)
        self.name_soon(project, text)
        return {"turn_id": turn_id, "queued": False}

    def mark_locked(self, project: dict[str, Any], card: dict[str, Any], value: Any) -> None:
        """Give the library entries a locked card approves, chose, or passed over their status (`approval.locked_statuses`).

        It runs after the turn is the project's and before its job reads the
        project, as the kind and the style do, so the turn's agent reads the
        library with the person's choice in it. An entry already of the status
        it takes is not written again. A write that fails is logged and the
        turn still runs: the agent is told the answer in words either way, and
        can mark it itself.
        """
        rows = {row["tag"]: row for row in self.project_assets(project) if row["tag"]}
        marks = approval.locked_statuses(card, value, rows.keys())
        try:
            for tag, status in marks.items():
                if rows[tag]["metadata"].get(approval.STATUS) != status:
                    self.change_asset(project, rows[tag], {"status": status})
        except Exception:
            log.warning("what card %s locked in project %s could not be marked", card.get("ui_id"), project["id"], exc_info=True)

    def name_soon(self, project: dict[str, Any], text: str) -> None:
        """Have an unnamed project named from the person's words, beside the turn they start and never before it.

        A project still called the catalog's `untitled` is handed to a job
        with the words (`Jobs.name`, `naming.name_project`), which names it
        and, where it has none yet, finds its discipline and kind. The turn's
        job is started first, so the first answer waits on nothing here, and a
        naming that cannot be started leaves the project as it is: the next
        message tries again, and the person can always rename it.
        """
        if not text or project["name"] != self.catalog.untitled:
            return
        try:
            self.jobs.name(project["id"], text)
        except Exception:
            # Whatever the job runner raised, the message was taken and its turn runs
            log.warning("project %s could not be handed to its naming", project["id"], exc_info=True)

    def runs_on_own_key(self, profile: dict[str, Any]) -> bool:
        """Whether a person's turns run their model where they are billed for it and Moody charges no credits.

        That is their own Anthropic key, where they keep one and their model
        is Anthropic's, or their own ChatGPT plan, where their model is one of
        it: such a model is chosen only while the plan is connected and
        offered (`agent_choice`).
        """
        _, model = self.agent_choice(self.settings(profile), profile["id"])
        if model is None:
            return False
        return model.provider == CHATGPT or (model.provider == ANTHROPIC and self.opened_key(profile) is not None)

    def run_turn(self, project_id: str, turn_id: str) -> None:
        """Hand a turn the project holds to a job; one that cannot be started ends, with an error the person reads.

        Raises:
            Refused: 503 where the job could not be started.
        """
        try:
            self.jobs.turn(project_id, turn_id)
        except Exception as error:
            # Whatever the job runner raised, the turn must not hold the project
            self.add_event(project_id, turn_id, "error", {"message": "The agent could not be started. Try again."})
            self.store.rpc("moody_end_turn", p_project=project_id, p_turn=turn_id)
            raise Refused(503, "The agent could not be started. Try again.") from error

    def warm_agent(self, user: User, project_id: str) -> bool:
        """Start a worker for the user's next turn while they write their message, and say whether one was asked for.

        The page says a message is coming (the project is opened, the person
        starts to type), and the job runner starts a worker that idles until
        the turn arrives (`Jobs.warm`, `app.TurnWorker`), so the person's
        message waits on no container's start. Nothing is asked for where the
        agent is off, a turn already runs (a message now is queued under it,
        and its worker reads it), or this person's page asked within
        `WARM_SECONDS`, which bounds what a page that says so on every
        keystroke can start. A job runner that cannot start one is logged:
        the turn then starts its own worker, as it would have.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        if not self.config.agent or self.turn_running(project):
            return False
        moment = time.monotonic()
        if moment - self._warmed.get(user.id, -WARM_SECONDS) < WARM_SECONDS:
            return False
        self._warmed[user.id] = moment
        try:
            self.jobs.warm()
        except Exception:
            log.warning("a worker could not be started ahead of %s's message", user.id, exc_info=True)
            return False
        return True

    def attached(self, project: dict[str, Any], attachments: list[str]) -> list[str]:
        """The entries a message attaches, by ID, each once and in the order given, every one the project's own.

        Raises:
            Refused: 413 for more than `ATTACHMENTS_PER_MESSAGE`, 404 for an ID that is no entry of the
                project's library, which is what another project's entry, or another user's, is.
        """
        wanted = list(dict.fromkeys(attachments))
        if len(wanted) > ATTACHMENTS_PER_MESSAGE:
            raise Refused(413, f"A message attaches at most {ATTACHMENTS_PER_MESSAGE} files.")
        if not wanted:
            return []
        own = {row["id"] for row in self.project_assets(project)}
        if any(entry not in own for entry in wanted):
            raise Refused(404, "An attachment is not an entry of this project's library.")
        return wanted

    def locked_card(self, project: dict[str, Any], ui: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """A message's `ui` as the turn's first event keeps it (the card's ID and the state it was locked in with), and the card.

        Raises:
            Refused: 400 for a `ui` without a card's ID or whose state is not JSON, 413 for a state
                over `UI_VALUE_LIMIT_BYTES` (`MESSAGE_LIMIT` characters for a take card), 404 for a card that is no `ui` event of the project.
        """
        ui_id = ui.get("ui_id")
        if not isinstance(ui_id, str) or not ui_id or "value" not in ui:
            raise Refused(400, "A locked-in card is its ui_id and its value.")
        try:
            written = json.dumps(ui["value"], allow_nan=False, ensure_ascii=False)
        except (TypeError, ValueError):
            raise Refused(400, "A card's value is JSON.") from None
        if len(written) > MESSAGE_LIMIT:
            raise Refused(413, "That card's value is too large.")
        shown = self.store.rows("project_events", project_id=f"eq.{project['id']}", kind="eq.ui")
        card = next((row["data"] for row in shown if row["data"].get("ui_id") == ui_id), None)
        if card is None:
            raise Refused(404, "This project has no such card.")
        if card.get("kind") == takes.CARD_KIND:
            self.checked_takes(project, ui["value"], card)
        elif len(json.dumps(ui["value"]).encode()) > UI_VALUE_LIMIT_BYTES:
            raise Refused(413, "That card's value is too large.")
        return {"ui_id": ui_id, "value": ui["value"]}, card

    def checked_takes(self, project: dict[str, Any], value: Any, card: dict[str, Any]) -> takes.Answer:
        """An answer to a take card, checked whole against the card and the project's library before it starts a turn.

        A take card may be answered again after it was (a person who presses
        Generate again on what was made), so its answer is checked the same
        way every time: each take readable as one (`takes.read_answer`), and
        each reference an entry of the library.

        Raises:
            Refused: 400 for an answer that is not one, with what is wrong; 404 for a reference no entry has.
        """
        try:
            answer = takes.read_answer(value, card)
        except takes.Invalid as invalid:
            raise Refused(400, invalid.message) from None
        self.assets_by_tags(project, list(dict.fromkeys(tag for take in answer.takes for tag in take.tags())))
        return answer

    def take_names(self, project: dict[str, Any]) -> dict[str, str]:
        """Every tagged entry's name by its tag, which a take's prompt names its references by (`takes.assemble`)."""
        return {row["tag"]: str(row.get("name") or row["tag"]) for row in self.project_assets(project) if row["tag"]}

    def take_histories(self, project: dict[str, Any], take_ids: Sequence[str]) -> dict[str, takes.Standing | None]:
        """Where each of these takes stands in the project's log (`takes.standing_of`): its cards and the answers to them, oldest first.

        The log and the library are read once for all of them, and not at all for none.
        """
        if not take_ids:
            return {}
        events = self.store.rows("project_events", project_id=f"eq.{project['id']}", kind="in.(ui,user_message)", order="id.asc")
        names = self.take_names(project)
        return {take_id: takes.standing_of(events, take_id, names) for take_id in dict.fromkeys(take_ids)}

    def take_history(self, project: dict[str, Any], take_id: str) -> takes.Standing | None:
        """`take_histories` of one take."""
        return self.take_histories(project, [take_id])[take_id]

    def take_credits(self, fal: Generator, take: takes.Take, rows: list[dict[str, Any]]) -> float | None:
        """What a take will be charged in credits, as the video tool reserves and charges it, or nothing where fal gives no price.

        `rows` are its references' entries: their newest files' kinds decide
        the endpoint (`takes.endpoint_of`), the length of their newest clips
        the seconds Happy Wan bills, and the number of their pictures the board
        a Kling film is billed for. The dollars (`takes.quote`) are priced
        under the margin of videos (`price`), as the generation's charge is.
        """
        newest = [next(iter(row.get("media") or []), {}) for row in rows]
        referenced = any(item.get("kind") in ("image", "video", "audio") for item in newest)
        clips = sum(float(item.get("seconds") or 0) for item in newest if item.get("kind") == "video")
        _, _, usd = takes.quote(take, fal.price, clips, referenced, takes.reference_counts(rows)[0])
        return None if usd is None or usd <= 0 else self.price("videos", usd)

    def take_said(
        self, fal: Generator, take: takes.Take, rows: Mapping[str, dict[str, Any]], sent: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """What a card says of a take beside the fields the person edits.

        The exact prompt it would be sent as, naming its references by their
        library entries (`rows`, by tag), what it makes, its price, how many
        minutes it is expected to take where its model's pace was measured
        (`takes.expected_minutes`), and the fast first version offered beside a
        long one (`takes.fast_first`). The price, the wait, and the fast version
        are read from the entries whose files are sent (`sent`, a film's
        characters by their sheets). The card as it is written
        (`agent.take_card`) and as the person edits it (`take_preview`) are
        both answered from here, so neither can say what the other does not.
        """
        minutes = takes.expected_minutes(take, takes.reference_counts(sent)[0])
        fast = takes.fast_first(take, sent)
        return {
            "prompt": takes.assemble(take, {tag: str(row.get("name") or tag) for tag, row in rows.items()}),
            "family": takes.family_for(take.model).name,
            "headline": takes.headline(take),
            "model_label": takes.model_label(take.model),
            "credits": self.take_credits(fal, take, sent),
            **({"expected_minutes": minutes} if minutes is not None else {}),
            **({"fast": fast} if fast is not None else {}),
        }

    def take_preview(self, user: User, project_id: str, ui_id: str, take: Any) -> dict[str, Any]:
        """A take as the person is editing it on its card: the prompt it would be sent as, what it makes, its price, and its wait.

        The card asks this as the person edits (`take_said`), so the exact
        prompt it shows and its price come from the one assembly
        (`takes.assemble`) and the one quote (`take_credits`) the generation
        uses. Nothing is written and
        nothing is spent. A take that does not read as one is answered with
        what is wrong (`problem`) rather than refused, so the card can say it
        while the person is still typing; so is a take the cinematic route
        refuses as it stands (`takes.cinematic_refusal`), and one its model does
        not take (`takes.model_refusal`), each of which the generation would
        refuse too. The take is read against the models its stored card lists,
        never the request's, and is a film's where that card showed it as one.

        Raises:
            Refused: 404 for a project that is not the user's or a card it never showed as takes; 503 where
                generation is not configured.
        """
        project = self.owned_project(user, project_id)
        shown = self.store.rows("project_events", project_id=f"eq.{project['id']}", kind="eq.ui", **{"data->>ui_id": f"eq.{ui_id}"})
        card = next((row["data"] for row in shown if row["data"].get("kind") == takes.CARD_KIND), None)
        if card is None:
            raise Refused(404, "This project has no such take card.")
        fal = self.fal()
        if fal is None:
            raise Refused(503, "Video generation is not configured on this deployment.")
        stored = [item for item in card.get("takes") or [] if isinstance(item, dict)]
        shown_as = next((item for item in stored if isinstance(take, dict) and item.get("take_id") == take.get("take_id")), {})
        offers = [entry for item in stored for entry in item.get("models") or []]
        try:
            read = takes.read_take(take, offers=offers)
        except takes.Invalid as invalid:
            return {"problem": media_models.shown(invalid.message)}
        read = replace(read, film=shown_as.get("film") is True or shown_as.get("model") == takes.CINEMATIC)
        library = self.project_assets(project)
        assets = {row["tag"]: row for row in library if row["tag"]}
        missing = [tag for tag in read.tags() if tag not in assets]
        if missing:
            return {"problem": f"No library entry is tagged {missing[0]}."}
        refused = takes.cinematic_refusal(read, library)
        if refused:
            return {"problem": refused}
        sheets = takes.film_stand_ins(read.film, read.model, read.tags(), library)
        sent = [sheets.get(tag) or assets[tag] for tag in read.tags()]
        refused = takes.model_refusal(read, sent, offers)
        return {"problem": refused} if refused else self.take_said(fal, read, assets, sent)

    def answer_approval(self, user: User, project_id: str, approval_id: str, decision: str) -> bool:
        """Record the person's answer to an approval the agent of their project waits on; returns whether it stands.

        An approval is answered once: the answer does not stand where another
        was recorded first, which is also what a wait that ran out is
        (`moody_resolve_approval`). `always` is kept for the tool among the
        project's permissions by the same function.

        Raises:
            Refused: 400 for an answer that is none of `APPROVAL_DECISIONS`, 404 for an approval the
                project's agent never asked for.
        """
        if decision not in APPROVAL_DECISIONS:
            raise Refused(400, f"An approval is answered with one of {', '.join(APPROVAL_DECISIONS)}.")
        project = self.owned_project(user, project_id)
        standing = self.store.rpc(
            "moody_resolve_approval", p_project=project["id"], p_approval=approval_id, p_decision=decision
        )
        return standing == decision

    def connectors(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The services the agent of the user's project can use, or could once the person connects them.

        Each is `{id, name, kind, state, detail}`, derived from what the
        deployment is configured with and what the person connected: Moody's
        own tools, fal's generation and treg's outside tools as one connector
        named for the brand, listed while either is configured
        (`moody_capabilities`, which `GET /v1/health` gives in full), GitHub and
        the project's repository, the loop's web search, ElevenLabs where it is
        configured, and, for a project whose discipline uses Unreal
        Engine while the catalog offers it on the person's own license (`byol`), the Epic link its editor is pulled
        through. While Unreal is `available`, its editor comes installed and the Epic link pulls nothing, so it is
        not listed: asking the person to connect it would do nothing for them. A service the
        deployment is not configured for is `off`.
        """
        project = self.owned_project(user, project_id)
        found: list[dict[str, Any]] = []
        if moody_capabilities(self.config.generation, self.config.outside_tools):
            found.append(
                {
                    "id": "moody", "name": self.catalog.data["brand"], "kind": "tools", "state": "connected",
                    "detail": "Search, socials, and the web, and image, video, and sound models."
                    if self.config.outside_tools else "Image, video, sound, and 3D models.",
                }
            )
        if self.config.elevenlabs_key:
            found.append({"id": "elevenlabs", "name": "ElevenLabs", "kind": "generation", "state": "connected",
                          "detail": "Speech, voice cloning, sound effects, and music."})
        github = self.github_status(user)
        if not github["configured"]:
            state, detail = "off", "GitHub is not configured on this deployment."
        elif not github["connected"]:
            state, detail = "available", "Connect GitHub to link a repository to this project."
        elif project["github_repos"]:
            state, detail = "connected", f"{', '.join(project['github_repos'])}, as {github.get('login', '')}; the agent saves to a branch of its own."
        else:
            state, detail = "available", f"Connected as {github.get('login', '')}; no repository is linked to this project yet."
        found.append({"id": "github", "name": "GitHub", "kind": "repository", "state": state, "detail": detail})
        found.append(
            {
                "id": "web", "name": "Web search", "kind": "search",
                "state": "connected" if self.config.agent else "off",
                "detail": "The agent searches the web and reads pages." if self.config.agent else "The agent is not switched on yet.",
            }
        )
        if (
            "unreal" in self.catalog.disciplines.get(project["discipline"], {}).get("engines", [])
            and self.catalog.apps.get("unreal", {}).get("status") == "byol"
        ):
            epic = self.epic_status(user)
            if not epic["configured"]:
                state, detail = "off", "The Epic connection is not configured on this deployment."
            elif not epic["connected"]:
                state, detail = "available", "Connect the GitHub account linked to Epic to bring your own copy of the Unreal Editor."
            elif epic.get("linked"):
                state, detail = "connected", f"{epic.get('login', '')} is linked to Epic: an Unreal engine starts with your copy of the editor."
            else:
                state, detail = "available", epic.get("detail") or f"{epic.get('login', '')} is not linked to Epic yet."
            found.append({"id": "epic", "name": "Epic Games", "kind": "license", "state": state, "detail": detail})
        return found

    def stop_turn(self, user: User, project_id: str) -> bool:
        """Ask the running turn of the user's project to stop; returns whether one was running."""
        project = self.owned_project(user, project_id)
        return bool(
            self.store.rpc(
                "moody_stop_turn", p_project=project["id"], p_user=user.id, p_stale_seconds=TURN_STALE_SECONDS
            )
        )

    # GitHub

    def github_connection(self, user_id: str) -> dict[str, Any] | None:
        """The user's GitHub connection, if they made one."""
        rows = self.store.rows("github_connections", user_id=f"eq.{user_id}")
        return rows[0] if rows else None

    @staticmethod
    def sealed_grant(secret: str, grant: Grant) -> dict[str, Any]:
        """A grant as a connection's row keeps it: each token sealed, and when each expires, from now."""
        moment = datetime.now(timezone.utc)

        def after(seconds: int | None) -> str | None:
            return (moment + timedelta(seconds=seconds)).isoformat() if seconds is not None else None

        return {
            "token_encrypted": seal(secret, grant.token),
            "refresh_token_encrypted": seal(secret, grant.refresh_token) if grant.refresh_token else None,
            "token_expires_at": after(grant.expires_in),
            "refresh_expires_at": after(grant.refresh_token_expires_in),
            "scope": grant.scope,
            "updated_at": moment.isoformat(),
        }

    def github_token(self, user_id: str, lasting: int = TOKEN_MARGIN_SECONDS) -> str | None:
        """The user's GitHub App user token, unsealed, good for at least `lasting` seconds more; nothing unconnected.

        A token closer to its expiry than that is refreshed first, and the new pair stored before
        the token is handed out. GitHub retires a refresh token once it is used, so a refresh that
        loses a race with another (two engines starting at once) reads the pair the other stored.
        A token that does not expire (the app's expiring tokens switched off) is used as it is.

        Raises:
            Refused: 409 where GitHub no longer takes the connection, which the user connects again;
                502 where GitHub did not answer the refresh.
        """
        connection = self.github_connection(user_id)
        token = unseal(self.config.secret_key, connection["token_encrypted"]) if connection else None
        if connection is None or token is None:
            return None
        expires = connection.get("token_expires_at")
        if not expires or (datetime.fromisoformat(expires) - datetime.now(timezone.utc)).total_seconds() >= lasting:
            return token
        sealed = connection.get("refresh_token_encrypted")
        refresh = unseal(self.config.secret_key, sealed) if sealed else None
        if refresh is None:
            raise Refused(409, "Moody's access to GitHub has expired. Connect GitHub again.")
        try:
            grant = self.github.refresh(self.config.github_app_client_id, self.config.github_app_client_secret, refresh)
        except GitHubError as error:
            again = self.github_connection(user_id)
            if again is not None and again["token_encrypted"] != connection["token_encrypted"]:
                renewed = unseal(self.config.secret_key, again["token_encrypted"])
                if renewed is not None:
                    return renewed
            if error.status in (400, 401):
                raise Refused(409, "GitHub no longer accepts this connection. Connect GitHub again.") from error
            raise Refused(502, f"GitHub did not renew Moody's access: {error.message}") from error
        except httpx.HTTPError as error:
            raise Refused(502, "GitHub did not answer. Try again in a moment.") from error
        self.store.update(
            "github_connections", self.sealed_grant(self.config.secret_key, grant), user_id=f"eq.{user_id}"
        )
        return grant.token

    def github_status(self, user: User) -> dict[str, Any]:
        """Whether GitHub can be connected, and the account the user connected."""
        connection = self.github_connection(user.id)
        status: dict[str, Any] = {"configured": self.config.github, "connected": connection is not None}
        if connection:
            status.update(login=connection["login"], avatar_url=connection["avatar_url"])
        return status

    def site_page(self, url: str) -> bool:
        """Whether a URL is a page of the site, the only place GitHub's callbacks send anyone back to.

        It has to be the site's address itself or continue it with a path,
        query, or fragment: a prefix alone would let `https://site.example.evil`
        through for a site at `https://site.example`.
        """
        site = self.config.site_url.rstrip("/")
        if not site or not url.startswith(site) or any(character in url for character in "\\\r\n\t "):
            return False
        return len(url) == len(site) or url[len(site)] in "/?#"

    def callback_url(self, api_url: str, flow: str = "github") -> str:
        """Where GitHub sends a user back to: this API's callback of the flow, which its app names too."""
        return f"{(self.config.api_url or api_url).rstrip('/')}/v1/{flow}/callback"

    def github_connect(self, user: User, return_to: str, api_url: str) -> str:
        """The address of the GitHub App's authorization page, where the user lets it act for them.

        Raises:
            Refused: 503 while no GitHub App is configured, 400 for a `return_to` that is not a page of the site.
        """
        if not self.config.github:
            raise Refused(503, "GitHub is not switched on yet.")
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        state = sign_state(self.config.secret_key, user.id, return_to)
        return self.github.authorize_url(self.config.github_app_client_id, self.callback_url(api_url), state)

    def github_install(self, user: User, return_to: str) -> str:
        """The address of the GitHub App's installation page, for a repository the picker does not list.

        There the user installs the app on their account or an organization, picking its
        repositories, or, in an organization that keeps installing to its owners, asks them to;
        the owner approves once for everyone. The state is signed as connecting's is, so where
        GitHub brings it back to the callback the user returns to the page they left.

        Raises:
            Refused: as `github_connect` does.
        """
        if not self.config.github:
            raise Refused(503, "GitHub is not switched on yet.")
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        return self.github.install_url(
            self.config.github_app_slug, sign_state(self.config.secret_key, user.id, return_to)
        )

    def github_callback(self, code: str, state: str, error: str, api_url: str, setup_action: str = "") -> str:
        """Finish a connection GitHub sent a user back from, and return the page to send them on to.

        GitHub comes here from its authorization page, and from the app's installation page,
        since the app asks for the user's authorization during installation. The second does not
        always carry Moody's state: GitHub does not return a state when it starts the
        authorization itself, and an owner approving a member's request arrives from GitHub's own
        email. Without a state signed here nobody is known to connect, so such an arrival is sent
        to the studio with what happened (`setup_action`) and its code is never exchanged; the
        user who asked is already connected, and the installation's repositories reach their
        token as they are.

        A first connection goes on to the installation page where its account reaches no
        installation yet (`reaches_installation`): authorizing the app only says who the user is,
        and its token reaches no repository until the app is installed, so connecting and picking
        the repositories, all of them or some, are one trip to GitHub rather than two. The
        installation brings a new state back here, and the user lands on the page they left.

        Raises:
            Refused: 400 for a state this deployment did not sign, one that expired, or one naming a
                page off the site, outside an installation's return; then nothing is exchanged and
                no page is visited.
        """
        outcome = {"install": "installed", "update": "installed", "request": "requested"}.get(setup_action, "connected")
        payload = read_state(self.config.secret_key, state) if self.config.github else None
        if payload is None or not self.site_page(payload["r"]):
            if self.config.github and setup_action in INSTALL_ACTIONS and self.site_page(f"{self.config.site_url}/app/"):
                return with_query(f"{self.config.site_url.rstrip('/')}/app/", github=outcome)
            raise Refused(400, "This GitHub sign-in link is not valid. Start again from Moody.")
        if error or not code:
            return with_query(payload["r"], github=outcome if setup_action in INSTALL_ACTIONS and not error else "failed")
        try:
            grant = self.github.exchange(
                self.config.github_app_client_id, self.config.github_app_client_secret, code, self.callback_url(api_url)
            )
            account = self.github.user(grant.token)
        except (GitHubError, httpx.HTTPError):
            return with_query(payload["r"], github="failed")
        self.store.upsert(
            "github_connections",
            {
                "user_id": payload["u"],
                "login": account["login"],
                "github_id": account.get("id"),
                "name": account.get("name") or "",
                "avatar_url": account.get("avatar_url") or "",
                **self.sealed_grant(self.config.secret_key, grant),
            },
            on_conflict="user_id",
        )
        if setup_action not in INSTALL_ACTIONS and not self.reaches_installation(grant.token):
            return self.github.install_url(
                self.config.github_app_slug, sign_state(self.config.secret_key, payload["u"], payload["r"])
            )
        return with_query(payload["r"], github=outcome)

    def reaches_installation(self, token: str) -> bool:
        """Whether a GitHub App token reaches any of the app's installations; `True` where GitHub does not say."""
        try:
            return bool(self.github.installations(token, limit=1))
        except (GitHubError, httpx.HTTPError):
            return True

    def github_disconnect(self, user: User) -> dict[str, Any]:
        """Forget the user's GitHub connection and its tokens; returns what `GET /v1/github` now says.

        The authorization stays on GitHub, where the user revokes it in their settings; the Epic
        connection is its own (`epic_disconnect`).
        """
        self.store.delete("github_connections", user_id=f"eq.{user.id}")
        return self.github_status(user)

    def require_github(self, user_id: str, lasting: int = TOKEN_MARGIN_SECONDS) -> str:
        """The user's GitHub token, good for at least `lasting` seconds more (`github_token`).

        Raises:
            Refused: 503 while no GitHub App is configured, 409 where the user has not connected an account
                or has to connect it again, 502 where GitHub did not answer a refresh.
        """
        if not self.config.github:
            raise Refused(503, "GitHub is not switched on yet.")
        token = self.github_token(user_id, lasting)
        if not token:
            raise Refused(409, "Connect GitHub first.")
        return token

    @staticmethod
    def github_refusal(error: GitHubError) -> Refused:
        """What a refusal of GitHub's is to the user."""
        if error.status == 401:
            return Refused(409, "GitHub no longer accepts this connection. Connect GitHub again.")
        if error.status == 404:
            return Refused(
                404,
                "GitHub has no such repository or file, or Moody cannot reach it: its GitHub App is not installed "
                "there, or this account cannot read it.",
            )
        if error.status == 403 and "not accessible by integration" in error.message.lower():
            return Refused(
                409,
                "Moody's GitHub App may not do that in this repository: it is not installed there, the installation "
                "does not include this repository, or its owner has not yet accepted the app's permissions for pull "
                "requests and checks (GitHub's settings, Applications, Moody, Review request).",
            )
        if error.status in (403, 409, 422):
            return Refused(409, f"GitHub refused: {error.message}")
        return Refused(502, f"GitHub refused: {error.message}")

    def github_repos(self, user: User) -> list[dict[str, Any]]:
        """The repositories the user can pick: those of the GitHub App's installations they reach, newest first.

        A repository whose owner has not installed the app is not among them, which is what the
        studio's install link is for (`github_install`). At most `REPO_LIMIT` are listed.
        """
        token = self.require_github(user.id)
        found: dict[str, dict[str, Any]] = {}
        try:
            for installation in self.github.installations(token):
                left = REPO_LIMIT - len(found)
                if left <= 0:
                    break
                for repo in self.github.installation_repositories(token, installation["id"], left):
                    found.setdefault(repo["full_name"], repo)
        except GitHubError as error:
            raise self.github_refusal(error) from error
        except httpx.HTTPError as error:
            raise Refused(502, "GitHub did not answer. Try again in a moment.") from error
        repos = sorted(found.values(), key=lambda repo: repo.get("updated_at") or "", reverse=True)
        return [{key: repo.get(key) for key in ("full_name", "private", "html_url", "updated_at")} for repo in repos]

    def readable_repo(self, user: User, repo: str | None, branch: str | None = None) -> tuple[str, str | None]:
        """A repository the user's GitHub App token can read, as GitHub names it, and the branch asked for.

        Reading is enough to link: a developer whose team's game they can only read still asks the
        agent about its assets. Writing is checked where it happens, since the agent writes only to a
        branch of its own (`github_save`), which needs push access and says so when it has none.
        Moody's app cannot make a repository (it asks for no administration permission), so the
        studio sends the user to GitHub's own page for a new one.

        Raises:
            Refused: 400 for a malformed name or branch or none, 403 for a repository the account cannot
                read, 404 for one GitHub does not show this token or a branch it does not have, 409
                without a GitHub connection.
        """
        if not repo:
            raise Refused(400, "Name a repository as owner/name. To make a new one, create it on GitHub, then link it.")
        if not REPO_FULL_NAME.fullmatch(repo):
            raise Refused(400, "Name the repository as owner/name.")
        if branch is not None and not BRANCH_NAME.fullmatch(branch):
            raise Refused(400, "That is not a branch name.")
        token = self.require_github(user.id)
        try:
            found = self.github.repo(token, repo)
            if not found.get("permissions", {}).get("pull"):
                raise Refused(403, "This GitHub account cannot read that repository.")
            if branch is not None and self.github.head(token, found["full_name"], branch) is None:
                raise Refused(404, f"{found['full_name']} has no branch {branch}.")
        except GitHubError as error:
            raise self.github_refusal(error) from error
        return found["full_name"], branch

    def link_repo(
        self, user: User, project_id: str, repo: str | None = None, branch: str | None = None
    ) -> dict[str, Any]:
        """Add a repository the user can read (`readable_repo`) to their project's linked ones, at the end.

        Linking one already linked, in any letter case, changes nothing and asks GitHub nothing,
        except that the main repository (the first) is linked again with `branch`, which is the one an Unreal engine
        clones as it starts (none: its default branch); the agent's own branch is made from the
        default branch whatever this is. Only the main repository has such a branch, since a
        machine clones only it. A repository the project did not have before is introduced by
        the agent (`introduce_repo`). The list is written with its first as `github_repo`, which
        the database also keeps so (`20261206000000_linked_repos.sql`).

        Raises:
            Refused: what `readable_repo` refuses; 400 for a branch of a repository that is not the
                main one; 409 for a repository past `LINKED_REPO_LIMIT`.
        """
        project = self.owned_project(user, project_id)
        linked = list(project["github_repos"])
        if (repo or "").strip().lower() in [name.lower() for name in linked[1:]] and branch is None:
            return self.public_project(project)
        full_name, chosen = self.readable_repo(user, repo, branch)
        at = next((index for index, name in enumerate(linked) if name.lower() == full_name.lower()), len(linked))
        added = at == len(linked)
        if at > 0 and branch is not None:
            raise Refused(400, f"Only the main repository, {linked[0]}, has a branch an engine clones.")
        if added and len(linked) >= LINKED_REPO_LIMIT:
            raise Refused(409, f"A project links at most {LINKED_REPO_LIMIT} repositories. Unlink one first.")
        if not added and at > 0:
            return self.public_project(project)
        if added:
            linked.append(full_name)
        written = {"github_repos": linked, "github_repo": linked[0], "updated_at": now()}
        if at == 0:
            written["github_branch"] = chosen
        changed = self.store.update("projects", written, id=f"eq.{project['id']}")
        if added:
            self.introduce_repo(user, project["id"], full_name)
        return self.public_project(changed[0])

    def introduce_repo(self, user: User, project_id: str, repo: str) -> None:
        """Start the short turn in which the agent looks at a repository just linked and says what it is.

        The turn opens with the studio's note (`LINKED_NOTE`) as its message, which names the
        repository (`linked`, `moody_begin_linked_turn`), so the page shows a line saying it was
        linked rather than words the person wrote. The agent reads the repository's top level and
        README, answers in a sentence or two, and asks whether to scan the whole project, so the
        person learns what came in without asking and nothing long runs on their credits unasked.
        Linking a repository the project already has starts nothing.

        No turn starts while the agent is off or a turn of the project runs: the person is busy
        with the agent, and the next turn reads the link in the project's state. A turn that could
        not be started has said so in the log (`run_turn`). The link stands either way.
        """
        if not self.config.agent:
            return
        try:
            turn_id = self.store.rpc(
                "moody_begin_linked_turn",
                p_project=project_id,
                p_user=user.id,
                p_text=LINKED_NOTE.format(repo=repo),
                p_repo=repo,
                p_stale_seconds=TURN_STALE_SECONDS,
            )
        except Refused:
            return
        try:
            self.run_turn(project_id, turn_id)
        except Refused:
            return

    def unlink_repo(self, user: User, project_id: str, repo: str | None = None) -> dict[str, Any]:
        """Unlink `repo` from the user's project, or every repository without it; each stays as it is on GitHub.

        Unlinking the main repository makes the next one main, at its default branch. Unlinking
        one the project does not link, in any letter case, changes nothing.

        Raises:
            Refused: 400 for a name that is not `owner/name`.
        """
        project = self.owned_project(user, project_id)
        if repo is not None and not REPO_FULL_NAME.fullmatch(repo):
            raise Refused(400, "Name the repository as owner/name.")
        linked = project["github_repos"]
        kept = [name for name in linked if repo is not None and name.lower() != repo.lower()]
        if len(kept) == len(linked):
            return self.public_project(project)
        written = {"github_repos": kept, "github_repo": kept[0] if kept else None, "updated_at": now()}
        if not kept or kept[0] != linked[0]:
            written["github_branch"] = None
        changed = self.store.update("projects", written, id=f"eq.{project['id']}")
        return self.public_project(changed[0])

    def clone_for(self, session: dict[str, Any]) -> Clone | None:
        """For an Unreal start of a project linked to a repository, what its machine clones, with a fresh token.

        The machine clones the project's main repository (`github_repo`, the first it links).

        The token is the user's GitHub App token, refreshed where it has less than
        `CLONE_TOKEN_SECONDS` left, so the clone and the work after it have most of its eight
        hours; a later refresh (another start, an agent's call near expiry) retires it. The
        branch is the one the project chose, else the repository's default. The name and address
        commits carry are the user's GitHub name, else login, and their GitHub-provided noreply
        address (`<id>+<login>@users.noreply.github.com`). Without GitHub configured or connected
        there is nothing to clone with; where GitHub fails, the engine starts without the clone
        rather than not at all, and says why in the job's log.
        """
        if session.get("app") != "unreal" or not session.get("project_id") or not self.config.github:
            return None
        projects = self.store.rows("projects", id=f"eq.{session['project_id']}", user_id=f"eq.{session['user_id']}")
        repo = projects[0].get("github_repo") if projects else None
        connection = self.github_connection(session["user_id"]) if repo else None
        if not repo or connection is None:
            return None
        try:
            token = self.github_token(session["user_id"], CLONE_TOKEN_SECONDS)
            if token is None:
                return None
            branch = projects[0].get("github_branch") or self.github.repo(token, repo)["default_branch"]
        except (Refused, GitHubError, httpx.HTTPError) as error:
            print(f"session {session['id']}: starting without cloning {repo}: {getattr(error, 'message', error)}")
            return None
        login = connection["login"]
        address = f"{connection['github_id']}+{login}" if connection.get("github_id") else login
        return Clone(
            repo=repo,
            branch=branch,
            name=connection.get("name") or login,
            email=f"{address}@users.noreply.github.com",
            token=token,
        )

    # Epic: the GitHub account linked to it, which the user's copy of Unreal Engine is pulled with

    def epic_connection(self, user_id: str) -> dict[str, Any] | None:
        """The user's Epic connection, if they made one."""
        rows = self.store.rows("epic_connections", user_id=f"eq.{user_id}")
        return rows[0] if rows else None

    def epic_status(self, user: User) -> dict[str, Any]:
        """Whether Epic can be connected, the GitHub account the user connected for it, and whether it is linked.

        `linked` is `epic_link`'s answer, which asks the registry, and `detail` says why it is
        unknown where it is.
        """
        connection = self.epic_connection(user.id)
        linked, detail = self.epic_link(user.id)
        status: dict[str, Any] = {"configured": self.config.epic, "connected": connection is not None, "linked": linked}
        if connection:
            status["login"] = connection["login"]
        if linked is None and connection is not None:
            status["detail"] = detail
        return status

    def epic_link(self, user_id: str) -> tuple[bool | None, str]:
        """Whether the user's Epic connection may pull Epic's image of Unreal Engine, and why not where it is not known.

        `True` and `False` are the registry's answer for the connected account (`registry_pull`),
        `False` once GitHub confirms the token is still good, since the registry refuses a token
        it does not take the same way. `None` is unknown: no Epic connected, a token GitHub no
        longer takes, or GitHub not answering; the reason says which, for the person.
        """
        connection = self.epic_connection(user_id) if self.config.epic else None
        if connection is None:
            return None, (
                "Connect Epic first, in the project's Environment panel, with the GitHub account your Epic account "
                "is linked to: the Unreal Editor comes with that Epic account."
            )
        token = unseal(self.config.secret_key, connection["token_encrypted"])
        if token is None:
            return None, "Connect Epic again, in the project's Environment panel."
        try:
            if self.github.registry_pull(connection["login"], token):
                return True, ""
            self.github.user(token)
        except GitHubError as error:
            if error.status == 401:
                return None, "GitHub no longer accepts your Epic connection. Connect Epic again."
            return None, f"GitHub refused Moody's check of your Epic link: {error.message}"
        except httpx.HTTPError:
            return None, "GitHub did not answer Moody's check of your Epic link. Try again in a moment."
        return False, ""

    def editor_license(self, user_id: str) -> tuple[bool, str]:
        """Whether the user's own copy of the Unreal Editor can be pulled for them, and what to do where it cannot.

        The answer is `epic_link`'s; where the account is not linked, it is the catalog's steps
        that link it, so the agent says the one thing the person does, at the moment they ask for
        the editor. An entry with no `license` block, as Unreal's is while it is `available`, gives no steps.
        """
        linked, reason = self.epic_link(user_id)
        if linked:
            return True, ""
        if linked is None:
            return False, reason
        app = self.catalog.apps["unreal"]
        steps = " ".join(f"{number}. {step}" for number, step in enumerate(app.get("license", {}).get("steps", []), 1))
        return False, (
            "The Unreal Editor runs on your own Epic account, and the GitHub account you connected for Epic is not "
            f"linked to one yet. {steps}"
        )

    def own_copy(self, session: dict[str, Any]) -> OwnCopy | None:
        """For a start of an app with a part on the user's own license, that part where they have linked it.

        Where the link shows, the launcher keeps the login and token of the user's Epic
        connection, which their copy is pulled with, and the copy is described; otherwise the app
        starts without it. Read at the start itself, so a session that waited in the queue starts
        with the connection the user has then, and a registry that does not answer starts the
        desktop rather than nothing.
        """
        if self.catalog.apps.get(session["app"], {}).get("status") != "byol" or not self.epic_link(session["user_id"])[0]:
            return None
        connection = self.epic_connection(session["user_id"])
        token = unseal(self.config.secret_key, connection["token_encrypted"]) if connection else None
        if connection is None or token is None:
            return None
        self.launcher.keep_registry_credential(session["user_id"], connection["login"], token)
        return OwnCopy(self.catalog.apps[session["app"]]["version"])

    def epic_connect(self, user: User, return_to: str, api_url: str) -> str:
        """The address of the Epic OAuth App's authorization page, which asks to read packages and nothing else.

        Raises:
            Refused: 503 while no Epic OAuth App is configured, 400 for a `return_to` that is not a page of the site.
        """
        if not self.config.epic:
            raise Refused(503, "Connecting Epic is not switched on yet.")
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        state = sign_state(self.config.secret_key, user.id, return_to, flow=EPIC_FLOW)
        return self.github.authorize_url(
            self.config.epic_client_id, self.callback_url(api_url, EPIC_FLOW), state, scope=EPIC_SCOPE
        )

    def epic_callback(self, code: str, state: str, error: str, api_url: str) -> str:
        """Finish an Epic connection GitHub sent a user back from, and return the page to send them on to.

        A registry credential the launcher already keeps for the user takes the new token; a user
        who never started an app on their own license gets none from connecting.

        Raises:
            Refused: 400 for a state this deployment did not sign for this flow, one that expired, or one
                naming a page off the site; then nothing is exchanged and no page is visited.
        """
        payload = read_state(self.config.secret_key, state, flow=EPIC_FLOW) if self.config.epic else None
        if payload is None or not self.site_page(payload["r"]):
            raise Refused(400, "This sign-in link is not valid. Start again from Moody.")
        if error or not code:
            return with_query(payload["r"], epic="failed")
        try:
            grant = self.github.exchange(
                self.config.epic_client_id,
                self.config.epic_client_secret,
                code,
                self.callback_url(api_url, EPIC_FLOW),
            )
            account = self.github.user(grant.token)
        except (GitHubError, httpx.HTTPError):
            return with_query(payload["r"], epic="failed")
        self.store.upsert(
            "epic_connections",
            {
                "user_id": payload["u"],
                "login": account["login"],
                "token_encrypted": seal(self.config.secret_key, grant.token),
                "scope": grant.scope,
                "updated_at": now(),
            },
            on_conflict="user_id",
        )
        try:
            self.launcher.keep_registry_credential(payload["u"], account["login"], grant.token, create=False)
        except Exception:
            # The connection is made; the next start of an app on the user's own license writes
            # the credential again before it pulls anything
            pass
        return with_query(payload["r"], epic="connected")

    def epic_disconnect(self, user: User) -> dict[str, Any]:
        """Forget the user's Epic connection, its token, and the registry credential kept from it.

        The credential goes first, so a disconnect the launcher fails leaves the connection there
        for the user to disconnect again, rather than a token in Modal that nothing points at.
        Returns what `GET /v1/epic` now says.
        """
        self.launcher.forget_registry_credential(user.id)
        self.store.delete("epic_connections", user_id=f"eq.{user.id}")
        return self.epic_status(user)

    # Socials: the places a project's agent posts to, each connected in that project alone (`socials.py`)

    @staticmethod
    def social_view(row: dict[str, Any]) -> dict[str, Any]:
        """A social as the page sees it: what it is called and where it opens, never its credential.

        A Discord social opens its channel; one of Upload-Post's opens the
        account's public profile, which follows from its handle as Upload-Post
        gave it (`uploadpost.profile_url`), and is shown without its `@`.
        """
        through = row["via"] == uploadpost.VIA
        return {
            "id": row["id"],
            "network": row["network"],
            "name": row["name"],
            "via": row["via"],
            # The server its channel is in, where Discord's page named it
            "server": row.get("guild_name") or None,
            "handle": (row.get("handle") or "").removeprefix("@") or None,
            "url": uploadpost.profile_url(row["network"], row.get("handle") or "")
            if through
            else socials.channel_url(row["guild_id"], row["channel_id"]),
            "needs_reconnect": bool(row.get("needs_reconnect")),
            "connected_at": row["created_at"],
            "last_posted_at": row.get("last_posted_at"),
        }

    def social_rows(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """The rows of a project's socials, oldest first; the account's id is matched too, so another's project has none."""
        return self.store.rows(
            "social_accounts", project_id=f"eq.{project_id}", user_id=f"eq.{user_id}", order="created_at.asc"
        )

    def socials(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The socials connected in one of the user's projects, oldest first (`social_view`).

        Raises:
            Refused: 404 as `owned_project` does.
        """
        project = self.owned_project(user, project_id)
        return [self.social_view(row) for row in self.social_rows(user.id, project["id"])]

    def social_row(self, user_id: str, project_id: str, social_id: str) -> dict[str, Any]:
        """The row of one of a project's socials.

        Raises:
            Refused: 404 where the project has none of that id, which is also what a social of another of the
                account's projects, or of another account, is to it.
        """
        rows = (
            self.store.rows("social_accounts", id=f"eq.{social_id}", project_id=f"eq.{project_id}", user_id=f"eq.{user_id}")
            if is_id(social_id) and is_id(project_id)
            else []
        )
        if not rows:
            raise Refused(404, "No such social.")
        return rows[0]

    def project_social(self, user: User, project_id: str, social_id: str) -> dict[str, Any]:
        """The row of one of the socials of one of the user's projects.

        Raises:
            Refused: 404 as `owned_project` does for the project, and as `social_row` does for the social.
        """
        project = self.owned_project(user, project_id)
        return self.social_row(user.id, project["id"], social_id)

    def social_room(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """A project's socials, where it may connect one more.

        Raises:
            Refused: 409 where it has `MAX_SOCIALS` already.
        """
        rows = self.social_rows(user_id, project_id)
        if len(rows) >= MAX_SOCIALS:
            raise Refused(409, f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first.")
        return rows

    def require_social_way(self, way: str) -> None:
        """Refuse where this deployment cannot connect Discord this way (`Config.social_ways`).

        Raises:
            Refused: 503 where socials are off, or Discord's page is asked for without a Discord application.
        """
        ways = self.config.social_ways.get(socials.DISCORD, [])
        if not ways:
            raise Refused(503, "Socials are not switched on yet.")
        if way not in ways:
            raise Refused(503, "Connecting through Discord's page is not switched on here. Paste a webhook's address instead.")

    @staticmethod
    def social_name(given: str | None) -> str:
        """A name a person gave a social, its spaces collapsed; empty where they gave none.

        Raises:
            Refused: 400 for one longer than `socials.NAME_MOST` characters.
        """
        name = " ".join((given or "").split())
        if len(name) > socials.NAME_MOST:
            raise Refused(400, f"Name it in at most {socials.NAME_MOST} characters.")
        return name

    def keep_social(self, user_id: str, project_id: str, webhook: Webhook, via: str, name: str) -> dict[str, Any]:
        """Keep a webhook as one of a project's socials, its address sealed, and return its row.

        It is called what the person named it, else after the server its
        channel is in where Discord's page said, else after the webhook. The
        same webhook may be a social of another project too, each its own.

        Raises:
            Refused: 409 where the project has this webhook connected already, or `MAX_SOCIALS` socials.
        """
        rows = self.social_rows(user_id, project_id)
        same = next((row for row in rows if row["network"] == socials.DISCORD and row["external_id"] == webhook.id), None)
        if same is not None:
            raise Refused(409, f"This channel's webhook is connected already, as {same['name']}.")
        self.social_room(user_id, project_id)
        try:
            return self.store.insert(
                "social_accounts",
                {
                    "user_id": user_id,
                    "project_id": project_id,
                    "network": socials.DISCORD,
                    "name": name or " ".join((webhook.server or webhook.name).split())[: socials.NAME_MOST] or "Discord",
                    "via": via,
                    "external_id": webhook.id,
                    "channel_id": webhook.channel_id,
                    "guild_id": webhook.guild_id,
                    "guild_name": webhook.server,
                    "credential_encrypted": seal(self.config.secret_key, webhook.url, socials.CREDENTIAL),
                },
            )
        except Taken:
            raise Refused(409, "This channel's webhook is connected already.") from None

    def connect_discord_webhook(self, user: User, project_id: str, url: str, name: str | None = None) -> dict[str, Any]:
        """Connect to one of the user's projects the Discord channel of a webhook the person pasted, once Discord knows it.

        The address is taken only where it is a Discord webhook's, and is
        rebuilt on Discord's own API (`socials.webhook_address`), so nothing
        the person wrote is requested as it was written. The project is
        checked before Discord is asked anything.

        Raises:
            Refused: 400 for an address that is not a Discord webhook's or a name too long, 404 for a project
                that is not the user's or where Discord does not know the webhook, 409 as `keep_social` does, 502
                where Discord did not answer, 503 as `require_social_way` does.
        """
        self.require_social_way(socials.PASTED)
        found = socials.webhook_address(url)
        if found is None:
            raise Refused(
                400,
                "That is not a Discord webhook's address. In Discord, open the channel's settings, then Integrations, "
                "Webhooks, and Copy Webhook URL.",
            )
        chosen = self.social_name(name)
        self.me(user)
        project = self.owned_project(user, project_id)
        self.social_room(user.id, project["id"])
        try:
            webhook = self.discord.webhook(*found)
        except DiscordError as error:
            if error.status in (401, 404):
                raise Refused(404, "Discord does not know this webhook: it may have been deleted. Copy its address again.") from error
            raise Refused(502, f"Discord refused: {error.message}") from error
        except httpx.HTTPError as error:
            raise Refused(502, "Discord did not answer. Try again in a moment.") from error
        return self.social_view(self.keep_social(user.id, project["id"], webhook, socials.PASTED, chosen))

    def discord_connect(self, user: User, project_id: str, return_to: str, api_url: str) -> str:
        """The address of Discord's authorization page, where the person picks a channel for a project to post to.

        The project travels in the signed state, since Discord's callback is
        one address for every project (`discord_callback`).

        Raises:
            Refused: 503 as `require_social_way` does, 400 for a `return_to` that is not a page of the site, 404
                for a project that is not the user's, 409 where it has `MAX_SOCIALS` socials already.
        """
        self.require_social_way(socials.AUTHORIZED)
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        project = self.owned_project(user, project_id)
        self.social_room(user.id, project["id"])
        state = sign_state(self.config.secret_key, user.id, return_to, flow=socials.FLOW, project_id=project["id"])
        return socials.authorize_url(self.config.discord_client_id, self.callback_url(api_url, "socials/discord"), state)

    def discord_callback(self, code: str, state: str, error: str, api_url: str) -> str:
        """Keep the webhook Discord made in the channel the person picked, and return the page to send them on to.

        The state, signed by `discord_connect`, is what says whom the webhook
        is for and in which of their projects; the project is read again here,
        so one deleted meanwhile, or not the person's, gets nothing. A webhook
        Discord made that cannot be kept (the project is gone, reached its
        limit meanwhile, or the database refused the row) is deleted on
        Discord again, so the channel is not left with one nothing posts
        through.

        Raises:
            Refused: 400 for a state this deployment did not sign for Discord, one that expired, one naming no
                project, or one naming a page off the site; then nothing is exchanged and no page is visited.
        """
        ways = self.config.social_ways.get(socials.DISCORD, [])
        payload = read_state(self.config.secret_key, state, flow=socials.FLOW) if socials.AUTHORIZED in ways else None
        if payload is None or not self.site_page(payload["r"]) or not isinstance(payload.get("p"), str):
            raise Refused(400, "This Discord link is not valid. Start again from Moody.")
        if error or not code:
            return with_query(payload["r"], social="failed")
        try:
            webhook = self.discord.exchange(
                self.config.discord_client_id,
                self.config.discord_client_secret,
                code,
                self.callback_url(api_url, "socials/discord"),
            )
        except (DiscordError, httpx.HTTPError):
            return with_query(payload["r"], social="failed")
        try:
            project = self.owned_project(User(payload["u"], ""), payload["p"])
            row = self.keep_social(payload["u"], project["id"], webhook, socials.AUTHORIZED, "")
        except (Refused, httpx.HTTPError):
            self.forget_webhook(webhook)
            return with_query(payload["r"], social="failed")
        return with_query(payload["r"], social="connected", social_id=row["id"])

    def forget_webhook(self, webhook: Webhook) -> None:
        """Delete on Discord a webhook Moody made there, where Discord lets it; one left behind is logged."""
        try:
            self.discord.delete(webhook)
        except (DiscordError, httpx.HTTPError) as error:
            log.warning("Discord did not delete webhook %s in channel %s: %s", webhook.id, webhook.channel_id, error)

    def social_webhook(self, row: dict[str, Any]) -> Webhook:
        """The webhook a social posts through, its address unsealed.

        Raises:
            Refused: 409 where the address cannot be unsealed (the deployment's secret changed), which the person
                connects again.
        """
        url = unseal(self.config.secret_key, row["credential_encrypted"], socials.CREDENTIAL)
        found = socials.webhook_address(url) if url else None
        if found is None:
            raise Refused(409, f"Moody can no longer open {row['name']}. Disconnect it and connect the channel again.")
        return Webhook(found[0], found[1], row["name"], row["channel_id"], row["guild_id"])

    # Instagram, TikTok, YouTube, and X, through the project's Upload-Post profile (`uploadpost.py`)

    def require_upload_post(self, network: str) -> str:
        """The network, where this deployment connects it through Upload-Post.

        Raises:
            Refused: 400 for a network Moody does not connect through Upload-Post, 503 where the deployment has
                no Upload-Post key.
        """
        if network not in uploadpost.NETWORKS:
            raise Refused(400, f"Moody does not connect {network or 'that network'}.")
        if uploadpost.VIA not in self.config.social_ways.get(network, []):
            raise Refused(503, f"{uploadpost.TITLES[network]} is not switched on here yet.")
        return network

    @staticmethod
    def upload_post_refusal(error: UploadPostError | httpx.HTTPError) -> Refused:
        """What a refusal of Upload-Post's, or its silence, is to the person or the agent, in plain words.

        Its status is never the person's own: a 401 is the deployment's key,
        a 403 its plan (a network or a profile the plan does not include),
        and a 429 its rate, so each is said as what it is and none is a 500.
        X's own codes come first, whatever status carries them: its daily
        limit is a 429 that no retry today mends, and a post X did not
        confirm may be out already, so it is said to be checked on X rather
        than posted again; nothing here posts it again either.
        """
        if isinstance(error, httpx.HTTPError):
            return Refused(502, "Upload-Post did not answer. Try again in a moment.")
        if error.code == uploadpost.PROFILE_LIMIT:
            return Refused(
                409, "This deployment's Upload-Post plan has no profile left for another project. Ask its operator to "
                "upgrade it, or disconnect the accounts of a project that no longer posts there."
            )
        if error.code in uploadpost.X_DAILY_LIMIT:
            return Refused(429, "X's daily post limit is reached, so nothing was sent. Post it again after midnight UTC.")
        if error.code in uploadpost.X_UNKNOWN_OUTCOME:
            return PostUnconfirmed(
                502, "X did not confirm the post: it may or may not have gone out. Check the account on X before posting "
                "again, or it may appear twice.", error.code
            )
        if isinstance(error, uploadpost.MaybePosted):
            return PostUnconfirmed(
                502, "Upload-Post did not confirm the post: it may or may not have gone out. Check the account before "
                "posting again, or it may appear twice.", error.code
            )
        if error.status == 401:
            return Refused(502, "Upload-Post refused this deployment's key. Ask its operator to check UPLOAD_POST_API_KEY.")
        if error.status == 403:
            return Refused(409, f"This deployment's Upload-Post plan does not allow it: {error.message}")
        if error.status == 429:
            return Refused(429, "Upload-Post asks for fewer requests just now. Try again in a minute.")
        if error.status in (400, 413, 422):
            return Refused(400, f"Upload-Post refused: {error.message}")
        return Refused(502, f"Upload-Post refused: {error.message}")

    def upload_post_connect(self, user: User, project_id: str, network: str, return_to: str) -> str:
        """The address of Upload-Post's page that connects one network's account to a project, made for 48 hours.

        The project's profile is made here the first time
        (`UploadPost.ensure_profile`), named from the project's id. The page
        returns the person to `return_to` with `social=returned` and the
        network, where the page syncs (`sync_socials`); the link carries no
        state of Moody's, since nothing is kept until the profile is read.

        Raises:
            Refused: 400 for a network not connected through Upload-Post or a `return_to` that is not a page of
                the site, 503 where the deployment has no Upload-Post key, 404 for a project that is not the user's,
                409 where it has `MAX_SOCIALS` socials or the plan has no profile left, and as
                `upload_post_refusal` says.
        """
        self.require_upload_post(network)
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        project = self.owned_project(user, project_id)
        rows = self.social_rows(user.id, project["id"])
        if len(rows) >= MAX_SOCIALS and not any(row["network"] == network for row in rows):
            raise Refused(409, f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first.")
        brand = self.catalog.data["brand"]
        title = uploadpost.TITLES[network]
        username = uploadpost.profile_name(project["id"])
        try:
            self.upload_post.ensure_profile(username, f"{brand}: {project['name']}"[: socials.NAME_MOST])
            return self.upload_post.connect_url(
                username,
                network,
                with_query(return_to, social="returned", network=network),
                f"Connect {title} to {brand}",
                f"Sign in to the {title} account {brand}'s project {project['name']} posts to.",
                f"Back to {brand}",
            )
        except (UploadPostError, httpx.HTTPError) as error:
            raise self.upload_post_refusal(error) from error

    def sync_socials(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """Match a project's Upload-Post socials to its Upload-Post profile, and list all its socials.

        An account newly connected on the profile becomes a social, called by
        its display name, else its handle, else the network's name; one
        already a social keeps the person's name for it and takes its handle
        and whether it needs reconnecting; one whose platform id changed (a
        different account signed in) is a new social in its place; and one no
        longer connected is forgotten. Discord's socials, and every other
        project's, are never touched. A new one past `MAX_SOCIALS` is left on
        the profile and not listed. Where Upload-Post is off here, only lists.

        Raises:
            Refused: 404 as `owned_project` does, and as `upload_post_refusal` says.
        """
        project = self.owned_project(user, project_id)
        offered = [network for network in uploadpost.NETWORKS if uploadpost.VIA in self.config.social_ways.get(network, [])]
        if offered:
            try:
                found = self.upload_post.accounts(uploadpost.profile_name(project["id"]))
            except (UploadPostError, httpx.HTTPError) as error:
                raise self.upload_post_refusal(error) from error
            rows = self.social_rows(user.id, project["id"])
            kept = {row["network"]: row for row in rows if row["via"] == uploadpost.VIA}
            room = MAX_SOCIALS - len(rows)
            for network in uploadpost.NETWORKS:
                row, account = kept.get(network), found.get(network)
                if row is not None and (account is None or account.external_id != row["external_id"]):
                    self.store.delete("social_accounts", id=f"eq.{row['id']}")
                    room += 1
                    row = None
                if account is None:
                    continue
                if row is not None:
                    if (row.get("handle") or "", bool(row.get("needs_reconnect"))) != (account.handle, account.needs_reconnect):
                        self.store.update(
                            "social_accounts",
                            {"handle": account.handle, "needs_reconnect": account.needs_reconnect,
                             "updated_at": datetime.now(timezone.utc).isoformat()},
                            id=f"eq.{row['id']}",
                        )
                elif room > 0:
                    self.keep_upload_post(user.id, project["id"], account)
                    room -= 1
        return [self.social_view(row) for row in self.social_rows(user.id, project["id"])]

    def keep_upload_post(self, user_id: str, project_id: str, account: uploadpost.Account) -> None:
        """Keep an account connected on a project's profile as one of its socials; one kept meanwhile stays as it is."""
        name = account.display_name or account.handle.removeprefix("@") or uploadpost.TITLES[account.network]
        try:
            self.store.insert(
                "social_accounts",
                {
                    "user_id": user_id,
                    "project_id": project_id,
                    "network": account.network,
                    "name": name[: socials.NAME_MOST],
                    "via": uploadpost.VIA,
                    "external_id": account.external_id,
                    "handle": account.handle,
                    "needs_reconnect": account.needs_reconnect,
                    "credential_encrypted": "",
                },
            )
        except Taken:
            pass

    def forget_profile(self, project_id: str) -> None:
        """Delete a project's Upload-Post profile where the deployment has Upload-Post; one left behind is logged."""
        if not self.config.upload_post_key:
            return
        try:
            self.upload_post.delete_profile(uploadpost.profile_name(project_id))
        except (UploadPostError, httpx.HTTPError) as error:
            log.warning("Upload-Post did not delete the profile of project %s: %s", project_id, error)

    def forget_upload_post_account(self, row: dict[str, Any]) -> None:
        """Disconnect a social's account from its project's Upload-Post profile; one Upload-Post keeps is logged."""
        try:
            self.upload_post.disconnect(uploadpost.profile_name(row["project_id"]), row["network"])
        except (UploadPostError, httpx.HTTPError) as error:
            log.warning("Upload-Post did not disconnect %s from project %s: %s", row["network"], row["project_id"], error)

    @staticmethod
    def check_upload_post(row: dict[str, Any], names: list[str], text: str, title: str, privacy: str) -> str:
        """Refuse a post an Upload-Post social cannot take, by its files' names; the kind of post it is (`uploadpost.check_post`).

        Raises:
            Refused: 409 for a social that needs reconnecting, 400 as `uploadpost.check_post` does.
        """
        if row.get("needs_reconnect"):
            raise Refused(
                409, f"{row['name']} on {uploadpost.TITLES[row['network']]} needs signing in again: reconnect it in the Socials panel."
            )
        try:
            return uploadpost.check_post(row["network"], names, text, title, privacy)
        except ValueError as wrong:
            raise Refused(400, str(wrong)) from None

    def post_upload_post(
        self, row: dict[str, Any], text: str, title: str, privacy: str, files: list[uploadpost.Upload]
    ) -> tuple[dict[str, Any], uploadpost.Published]:
        """Post through an Upload-Post social, and return its row as it now is and what came of the post.

        The profile posted to is the one of the project the social belongs
        to, never one a caller names.

        Raises:
            Refused: as `check_upload_post` does, and as `upload_post_refusal` says.
            PostUnconfirmed: the post may have gone out (`uploadpost.MaybePosted`).
        """
        kind = self.check_upload_post(row, [one.name for one in files], text, title, privacy)
        fields = uploadpost.post_fields(row["network"], kind, text, title, privacy)
        try:
            published = self.upload_post.publish(uploadpost.profile_name(row["project_id"]), row["network"], files, fields, kind)
        except (UploadPostError, httpx.HTTPError) as error:
            raise self.upload_post_refusal(error) from error
        try:
            changed = self.store.update(
                "social_accounts", {"last_posted_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{row['id']}"
            )
        except Exception:
            # The post is out, and what keeps it has to be reached
            log.warning("when %s was last posted to could not be kept", row["id"], exc_info=True)
            changed = []
        self.keep_post(row, published.url)
        return (changed[0] if changed else row), published

    def rename_social(self, user: User, project_id: str, social_id: str, name: str) -> dict[str, Any]:
        """Rename one of the socials of one of the user's projects.

        Raises:
            Refused: 404 as `project_social` does, 400 for an empty name or one too long.
        """
        row = self.project_social(user, project_id, social_id)
        chosen = self.social_name(name)
        if not chosen:
            raise Refused(400, "Give it a name.")
        changed = self.store.update(
            "social_accounts", {"name": chosen, "updated_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{row['id']}"
        )
        return self.social_view(changed[0] if changed else {**row, "name": chosen})

    @staticmethod
    def check_post(text: str, files: int) -> None:
        """Refuse a post Discord would: no words and no files, too many words, or too many files.

        Raises:
            Refused: 400, saying which.
        """
        if not text.strip() and files == 0:
            raise Refused(400, "A post needs words, files, or both.")
        if len(text) > socials.TEXT_MOST:
            raise Refused(400, f"A Discord post holds {socials.TEXT_MOST:,} characters; this has {len(text):,}. Shorten it.")
        if files > socials.FILES_MOST:
            raise Refused(400, f"A Discord post carries up to {socials.FILES_MOST} files; this has {files}.")

    def post_social(
        self, row: dict[str, Any], text: str, files: list[Upload], keep: bool = True
    ) -> tuple[dict[str, Any], str | None]:
        """Post through a social, and return its row as it now is and the post's link in Discord.

        Raises:
            Refused: 400 as `check_post` does; 409 where Discord no longer takes the webhook (deleted in the
                channel) or its address cannot be unsealed; 413 for files past the server's limit; 429 where the
                channel is posted to too fast; 502 for any other refusal, or no answer.
        """
        self.check_post(text, len(files))
        webhook = self.social_webhook(row)
        try:
            message = self.discord.post(webhook, text, files)
        except DiscordError as error:
            raise self.discord_refusal(row["name"], error) from error
        except httpx.HTTPError as error:
            raise Refused(502, "Discord did not answer. Try again in a moment.") from error
        changed = self.store.update(
            "social_accounts", {"last_posted_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{row['id']}"
        )
        channel = str(message.get("channel_id") or row["channel_id"])
        url = socials.message_url(row["guild_id"], channel, message["id"])
        if keep:
            self.keep_post(row, url)
        return (changed[0] if changed else row), url

    def keep_post(self, row: dict[str, Any], url: str | None) -> None:
        """Keep the link of a post with the scheduled run that made it, where the project's turn is one (`schedule.note_link`)."""
        if url:
            schedule.note_link(self, row["project_id"], {"kind": "post", "label": row["name"], "url": url, "network": row["network"]})

    @staticmethod
    def discord_refusal(name: str, error: DiscordError) -> Refused:
        """What a refusal of a post by Discord is to the person, or to the agent."""
        if error.status in (401, 404):
            return Refused(
                409, f"Discord no longer takes {name}'s webhook: it was deleted in the channel. Disconnect it and connect again."
            )
        if error.status == 413:
            return Refused(
                413, "Discord refused the files as too large for this server (20 MiB a file without boosts). Post a lighter export."
            )
        if error.status == 429:
            return Refused(429, "Discord asks for slower posts to this channel. Try again in a moment.")
        if error.status == 400:
            return Refused(400, f"Discord refused the post: {error.message}")
        return Refused(502, f"Discord refused: {error.message}")

    def test_social(self, user: User, project_id: str, social_id: str) -> dict[str, Any]:
        """Post one line through a social that says it is connected, naming its project; returns it and the message's link.

        Raises:
            Refused: 404 as `project_social` does, 400 for an Upload-Post social, where a post is
                public, and as `post_social` does.
        """
        project = self.owned_project(user, project_id)
        row = self.social_row(user.id, project["id"], social_id)
        if row["via"] == uploadpost.VIA:
            raise Refused(
                400, f"A test post on {uploadpost.TITLES[row['network']]} would be public, so there is none. Ask the agent to post there."
            )
        brand = self.catalog.data["brand"]
        line = f"Connected to {brand}. What the project {project['name']} posts will appear here."
        posted, url = self.post_social(row, line, [], keep=False)
        return {"social": self.social_view(posted), "url": url}

    def forget_social_webhook(self, row: dict[str, Any]) -> None:
        """Delete on Discord the webhook of a social, where Moody made it there; one it cannot unseal is logged and left.

        A webhook the person pasted stays in the channel's settings, where they
        made it and may use it for more than Moody. One Moody made stays too
        while another social still posts through it, as one added to another
        of the person's projects does (`add_socials_from_elsewhere`): the
        last of them to go deletes it.
        """
        if row["via"] != socials.AUTHORIZED:
            return
        if self.store.rows(
            "social_accounts", network=f"eq.{socials.DISCORD}", external_id=f"eq.{row['external_id']}", id=f"neq.{row['id']}"
        ):
            return
        try:
            self.forget_webhook(self.social_webhook(row))
        except Refused:
            log.warning("Social %s could not be unsealed; its webhook stays on Discord", row["id"])

    def disconnect_social(self, user: User, project_id: str, social_id: str) -> None:
        """Forget one of the socials of one of the user's projects, and what Moody made for it elsewhere.

        A webhook Moody made on Discord is deleted there, and an account of
        Upload-Post's networks is disconnected from the project's
        Upload-Post profile; either is best effort, and the social is
        forgotten all the same.

        Raises:
            Refused: 404 as `project_social` does.
        """
        row = self.project_social(user, project_id, social_id)
        if row["via"] == uploadpost.VIA:
            self.forget_upload_post_account(row)
        self.forget_social_webhook(row)
        self.store.delete("social_accounts", id=f"eq.{row['id']}")

    # Socials the person connected in their other projects, offered to a project that has none of them yet

    def opens_social(self, row: dict[str, Any]) -> bool:
        """Whether a Discord social's address still unseals, which one sealed before the deployment's secret changed does not."""
        try:
            self.social_webhook(row)
        except Refused:
            return False
        return True

    def social_offer(self, row: dict[str, Any], here: list[dict[str, Any]]) -> dict[str, Any] | None:
        """What one of the person's socials of another project is to a project with `here`, or nothing where it is no offer.

        A Discord channel is added as it is (`"way": "copy"`). An account of
        Upload-Post's networks is signed in to on its own project's profile
        alone (`uploadpost.py`), so it is offered to be signed in to here
        (`"way": "sign-in"`), and not where this project has an account of
        that network already, which its profile holds one of. None is
        offered that cannot work: a network this deployment does not connect,
        an account its network asks to sign in to again, or a channel whose
        address no longer unseals. The offer carries what the project's own
        list shows of a social, never its credential or its channel's address.
        """
        network = row["network"]
        hosted = row["via"] == uploadpost.VIA
        ways = self.config.social_ways.get(network, [])
        if hosted:
            if uploadpost.VIA not in ways or row.get("needs_reconnect") or any(one["network"] == network for one in here):
                return None
        elif not ways or not self.opens_social(row):
            return None
        return {
            "id": row["id"],
            "network": network,
            "name": row["name"],
            "via": row["via"],
            "server": row.get("guild_name") or None,
            "handle": (row.get("handle") or "").removeprefix("@") or None,
            "way": "sign-in" if hosted else "copy",
        }

    def social_offers(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The socials the person connected in their other projects that one of their projects has not, newest first.

        Each channel or account is offered once, from the project it was
        connected in last, and only where it can work here (`social_offer`).
        Only the person's own socials are read, so another account's are never
        offered.

        Raises:
            Refused: 404 as `owned_project` does.
        """
        project = self.owned_project(user, project_id)
        here = self.social_rows(user.id, project["id"])
        held = {(row["network"], row["external_id"]) for row in here}
        rows = self.store.rows(
            "social_accounts", user_id=f"eq.{user.id}", project_id=f"neq.{project['id']}", order="created_at.desc"
        )
        offers: list[dict[str, Any]] = []
        for row in rows:
            key = (row["network"], row["external_id"])
            if key in held:
                continue
            offer = self.social_offer(row, here)
            if offer is not None:
                held.add(key)
                offers.append(offer)
        return offers

    def add_socials_from_elsewhere(self, user: User, project_id: str, ids: list[str]) -> dict[str, Any]:
        """Add to one of the person's projects Discord channels they connected in their other projects, in one request.

        Each is a social of this project as one connected here is: its name,
        its channel and server, and how it was connected, its address sealed
        afresh. A webhook Moody made on Discord's page stays on Discord while
        any social posts through it (`forget_social_webhook`), so the copy
        keeps posting when the one it came from is disconnected or its project
        deleted. One the project has already is answered as added, so asking
        twice adds nothing twice. Nothing is added unless all of them can be.

        Returns:
            The project's socials as they now are (`social_view`), and the ids among them of those asked for.

        Raises:
            Refused: 400 for none asked for, or more than `MAX_SOCIALS`; 404 as `owned_project` does, and for an id
                that is none of the person's socials; 409 for an account of Upload-Post's networks, which is signed
                in to for each project, for a channel whose address no longer unseals, and past `MAX_SOCIALS`; 503 as
                `require_social_way` does.
        """
        wanted = list(dict.fromkeys(ids))
        if not wanted:
            raise Refused(400, "Name at least one social to add.")
        if len(wanted) > MAX_SOCIALS:
            raise Refused(400, f"A project connects up to {MAX_SOCIALS} socials.")
        self.me(user)
        project = self.owned_project(user, project_id)
        sources = (
            self.store.rows("social_accounts", id=f"in.({','.join(wanted)})", user_id=f"eq.{user.id}")
            if all(is_id(one) for one in wanted)
            else []
        )
        if len(sources) != len(wanted):
            raise Refused(404, "No such social.")
        here = self.social_rows(user.id, project["id"])
        held = {(row["network"], row["external_id"]) for row in here}
        copies: list[tuple[dict[str, Any], Webhook]] = []
        for source in sources:
            if (source["network"], source["external_id"]) in held:
                continue
            if source["via"] == uploadpost.VIA:
                title = uploadpost.TITLES[source["network"]]
                raise Refused(409, f"{source['name']} on {title} signs in for each project. Connect it here with {title}.")
            self.require_social_way(socials.PASTED)
            copies.append((source, self.social_webhook(source)))
        if len(here) + len(copies) > MAX_SOCIALS:
            raise Refused(409, f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first.")
        for source, webhook in copies:
            try:
                self.store.insert(
                    "social_accounts",
                    {
                        "user_id": user.id,
                        "project_id": project["id"],
                        "network": socials.DISCORD,
                        "name": source["name"],
                        "via": source["via"],
                        "external_id": source["external_id"],
                        "channel_id": source["channel_id"],
                        "guild_id": source["guild_id"],
                        "guild_name": source.get("guild_name") or "",
                        "credential_encrypted": seal(self.config.secret_key, webhook.url, socials.CREDENTIAL),
                    },
                )
            except Taken:
                # Added meanwhile, as from another tab: it is the project's all the same
                continue
        rows = self.social_rows(user.id, project["id"])
        kept = {(row["network"], row["external_id"]): row["id"] for row in rows}
        added = [kept[key] for key in ((one["network"], one["external_id"]) for one in sources) if key in kept]
        return {"socials": [self.social_view(row) for row in rows], "added": added}

    # Ads: a project's Meta Ads and Google Ads accounts, through its Pipeboard user (`pipeboard.py`), which its agent
    # reads and manages; kept apart from its socials, so nothing that posts ever sees one

    @staticmethod
    def ad_view(row: dict[str, Any]) -> dict[str, Any]:
        """An ad account as the page and the agent see it: what it is and whether it needs signing in again."""
        return {
            "id": row["id"],
            "platform": row["platform"],
            "external_id": row["external_id"],
            "name": row["name"],
            "currency": row["currency"],
            "via": row["via"],
            "needs_reconnect": bool(row.get("needs_reconnect")),
            "connected_at": row["created_at"],
        }

    def ad_records(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """Every row of a project's ad accounts, the forgotten too, oldest first; the account's id is matched too, so another's project has none."""
        return self.store.rows("ad_accounts", project_id=f"eq.{project_id}", user_id=f"eq.{user_id}", order="created_at.asc")

    @staticmethod
    def ad_active(row: dict[str, Any]) -> bool:
        """Whether a row is an account the project has connected, rather than the mark of one it does not use (`ad_accounts.state`)."""
        return row.get("state", AD_ACTIVE) == AD_ACTIVE

    def ad_rows(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """The rows of the ad accounts a project has connected, oldest first: those of `ad_records` that are active."""
        return [row for row in self.ad_records(user_id, project_id) if self.ad_active(row)]

    def ads(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The ad accounts connected in one of the user's projects, oldest first (`ad_view`).

        They are listed, and forgotten (`disconnect_ad`), with ads off or not
        for the account too (`ads_open`), so what it connected while they were
        never sits where its owner can neither see nor remove it.

        Raises:
            Refused: 404 as `owned_project` does.
        """
        project = self.owned_project(user, project_id)
        return [self.ad_view(row) for row in self.ad_rows(user.id, project["id"])]

    @staticmethod
    def require_ad_platform(platform: str | None) -> None:
        """Refuse a platform Moody does not connect; none named is not refused.

        Raises:
            Refused: 400 for one that is not Moody's.
        """
        if platform is not None and platform not in pipeboard.PLATFORMS:
            raise Refused(400, f"Moody does not connect {platform or 'that'} ads: it connects {' and '.join(pipeboard.TITLES.values())}.")

    def ads_open(self, profile: dict[str, Any]) -> bool:
        """Whether ads are for an account: the deployment has them (`Config.ad_ways`), for everyone or for the team it is on.

        It is asked as an account connects or syncs and every time its agent
        would reach a platform, so an account that leaves the team
        (`on_team`) loses both.
        """
        return bool(self.config.ad_ways) and (self.config.ads_for == ADS_FOR_EVERYONE or self.on_team(profile))

    def require_ads(self, user: User, platform: str | None = None) -> None:
        """Refuse where ads are not for the user (`ads_open`), or Moody does not connect the platform.

        A deployment without ads and one whose ads are not for this account
        refuse in the same words, which tell neither from the other.

        Raises:
            Refused: 400 as `require_ad_platform` does, 503 where ads are not for the user.
        """
        self.require_ad_platform(platform)
        if not self.ads_open(self.profile(user)):
            raise Refused(503, "Ads are not switched on here yet.")

    @staticmethod
    def pipeboard_refusal(error: PipeboardError | httpx.HTTPError) -> Refused:
        """What a refusal of Pipeboard's, or its silence, is to the person or the agent, in plain words.

        Its status is never the person's own: a 401 is the deployment's
        partner key and a 429 its rate, so each is said as what it is, and
        any other, a 403 among them, is said in Pipeboard's own words; none is
        a 500. The key itself is never in what is said.
        """
        if isinstance(error, httpx.HTTPError):
            return Refused(502, "Pipeboard did not answer. Try again in a moment.")
        if error.status == 401:
            return Refused(502, "Pipeboard refused this deployment's key. Ask its operator to check PIPEBOARD_PARTNER_KEY.")
        if error.status == 429:
            return Refused(429, "Pipeboard asks for fewer requests just now. Try again in a minute.")
        if error.status in (400, 404, 409, 422):
            return Refused(error.status if error.status != 422 else 400, f"Pipeboard refused: {error.message}")
        return Refused(502, f"Pipeboard refused: {error.message}")

    def ad_profile(self, project_id: str) -> str | None:
        """The id of a project's Pipeboard user, where one was made for it."""
        rows = self.store.rows("ad_profiles", project_id=f"eq.{project_id}")
        return rows[0]["provider_user_id"] if rows else None

    def ensure_ad_profile(self, user_id: str, project_id: str) -> str:
        """The id of a project's Pipeboard user, made and kept the first time (`Pipeboard.ensure_user`).

        Two first connects at once both ask Pipeboard, which answers the same
        external id with the same user; the row the database took first is
        the one kept.

        Raises:
            PipeboardError, httpx.HTTPError: as `Pipeboard.ensure_user` does.
        """
        kept = self.ad_profile(project_id)
        if kept is not None:
            return kept
        made = self.pipeboard.ensure_user(pipeboard.user_name(project_id))
        try:
            self.store.insert("ad_profiles", {"project_id": project_id, "user_id": user_id, "provider_user_id": made})
        except Taken:
            return self.ad_profile(project_id) or made
        return made

    def ads_connect(self, user: User, project_id: str, platform: str, return_to: str) -> str:
        """The address of the page on which the person signs in to a platform's ad account for a project.

        The project's Pipeboard user is made here the first time
        (`ensure_ad_profile`). The page that asked opens it in another tab and
        syncs the platform (`sync_ads`) once the person is back; Pipeboard is
        also told to return them to `return_to` with `ads=returned` and the
        platform, where the page syncs the same way should it do so
        (`pipeboard.RETURN_FIELD`). The link carries no state of Moody's,
        since nothing is kept until the platform is read.

        Raises:
            Refused: 400 for a platform Moody does not connect or a `return_to` that is not a page of the site, 503
                where ads are not for the user, 404 for a project that is not the user's, 409 where it has
                `MAX_AD_ACCOUNTS` and none of the platform, and as `pipeboard_refusal` says.
        """
        self.require_ads(user, platform)
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        project = self.owned_project(user, project_id)
        rows = self.ad_rows(user.id, project["id"])
        if len(rows) >= MAX_AD_ACCOUNTS and not any(row["platform"] == platform for row in rows):
            raise Refused(409, f"A project connects up to {MAX_AD_ACCOUNTS} ad accounts. Disconnect one first.")
        try:
            provider_user = self.ensure_ad_profile(user.id, project["id"])
            return self.pipeboard.connect_url(provider_user, platform, with_query(return_to, ads="returned", platform=platform))
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    def sync_ads(self, user: User, project_id: str, platform: str | None = None) -> list[dict[str, Any]]:
        """Match a project's ad accounts to what its Pipeboard user has connected, and list them.

        With a `platform`, the person has just connected it: it alone is
        asked, and an account of it the person had forgotten is connected
        again, dated now, since signing in is their word for it. Without one,
        the platforms the project has accounts of are asked, to learn what
        lapsed, and a forgotten account stays forgotten. No other platform is
        asked, since a listing may count against the few commands a week
        Pipeboard gives a user (`pipeboard.py`).

        An account newly listed becomes a row, one already a row takes its
        name and currency again and no longer needs reconnecting, and one no
        longer listed goes, but for the mark of one forgotten, which stays
        whatever is listed. A platform whose listing its server answers as an
        error (`NotConnected`) keeps its rows, marked as needing
        reconnecting, since that answer cannot tell a sign-in that lapsed from
        one never made. An account past `MAX_AD_ACCOUNTS` is left at
        Pipeboard and not listed. Where ads are not for the user
        (`ads_open`), or the project has no Pipeboard user yet, only lists.

        Raises:
            Refused: 400 for a platform Moody does not connect, 404 as `owned_project` does, and as
                `pipeboard_refusal` says.
        """
        self.require_ad_platform(platform)
        project = self.owned_project(user, project_id)
        connected = self.ad_rows(user.id, project["id"])
        provider_user = self.ad_profile(project["id"]) if self.ads_open(self.profile(user)) else None
        if provider_user is None:
            return [self.ad_view(row) for row in connected]
        having = {row["platform"] for row in connected}
        found: dict[str, list[pipeboard.AdAccount] | None] = {}
        for one in pipeboard.PLATFORMS:
            if one != platform and (platform is not None or one not in having):
                continue
            try:
                found[one] = self.pipeboard.accounts(provider_user, one)
            except NotConnected:
                found[one] = None
            except (PipeboardError, httpx.HTTPError) as error:
                raise self.pipeboard_refusal(error) from error
        rows = self.ad_records(user.id, project["id"])
        room = MAX_AD_ACCOUNTS - sum(1 for row in rows if self.ad_active(row))
        now = datetime.now(timezone.utc).isoformat()
        # An account forgotten since its row was read keeps its mark
        still = f"eq.{AD_ACTIVE}"
        for one, accounts in found.items():
            listed = None if accounts is None else {account.external_id for account in accounts}
            for row in rows:
                if row["platform"] != one or not self.ad_active(row):
                    continue
                if listed is None:
                    if not row.get("needs_reconnect"):
                        self.store.update("ad_accounts", {"needs_reconnect": True, "updated_at": now}, id=f"eq.{row['id']}", state=still)
                elif row["external_id"] not in listed:
                    self.store.delete("ad_accounts", id=f"eq.{row['id']}", state=still)
                    room += 1
        for one, accounts in found.items():
            kept = {row["external_id"]: row for row in rows if row["platform"] == one}
            for account in accounts or []:
                row = kept.get(account.external_id)
                changes = {"name": account.name, "currency": account.currency, "needs_reconnect": False}
                if row is not None and self.ad_active(row):
                    if any(row.get(key) != value for key, value in changes.items()):
                        self.store.update("ad_accounts", {**changes, "updated_at": now}, id=f"eq.{row['id']}", state=still)
                elif room <= 0:
                    continue
                elif row is None:
                    try:
                        self.store.insert(
                            "ad_accounts",
                            {"user_id": user.id, "project_id": project["id"], "platform": one,
                             "external_id": account.external_id, "via": pipeboard.VIA, **changes},
                        )
                        room -= 1
                    except Taken:
                        pass
                elif platform is not None:
                    self.store.update(
                        "ad_accounts", {**changes, "state": AD_ACTIVE, "created_at": now, "updated_at": now}, id=f"eq.{row['id']}"
                    )
                    room -= 1
        return [self.ad_view(row) for row in self.ad_rows(user.id, project["id"])]

    def disconnect_ad(self, user: User, project_id: str, ad_id: str) -> None:
        """Forget one of the ad accounts of one of the user's projects, until its platform is connected again.

        Pipeboard has no call that disconnects an account (`pipeboard.py`), so
        it goes on listing this one while the sign-in stays there. The row
        stays as the mark that keeps a sync from bringing it back: the
        platform's id of the account, `forgotten`, with its name and currency
        cleared. The project no longer lists it; the agent is refused a call
        that names it (`ads_forgotten`), and its platform once the project has
        no other account of it. The figures kept of it (`ads_snapshots`),
        which name its campaigns, go; the log of what was changed on it stays.

        Raises:
            Refused: 404 for a project that is not the user's, or an ad account it has none of.
        """
        project = self.owned_project(user, project_id)
        row = next((row for row in self.ad_rows(user.id, project["id"]) if row["id"] == ad_id), None)
        if row is None:
            raise Refused(404, "No such ad account.")
        self.store.update(
            "ad_accounts",
            {"state": AD_FORGOTTEN, "name": "", "currency": "", "needs_reconnect": False,
             "updated_at": datetime.now(timezone.utc).isoformat()},
            id=f"eq.{row['id']}",
        )
        self.store.delete(
            "ads_snapshots", project_id=f"eq.{project['id']}", platform=f"eq.{row['platform']}", account=f"eq.{row['external_id']}"
        )

    def ads_reach(self, user: User, project_id: str, platform: str) -> str:
        """The Pipeboard user through which the agent reaches a platform for one of the user's projects.

        Raises:
            Refused: 400 for a platform Moody does not connect, 503 where ads are not for the user, 404 for a project that
                is not the user's, 409 where the project has no account of the platform connected.
        """
        self.require_ads(user, platform)
        project = self.owned_project(user, project_id)
        provider_user = self.ad_profile(project["id"])
        if provider_user is None or not any(row["platform"] == platform for row in self.ad_rows(user.id, project["id"])):
            raise Refused(
                409, f"No {pipeboard.TITLES[platform]} account is connected in this project. The person connects one in "
                "the Socials panel's Ads group."
            )
        return provider_user

    def ad_accounts(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The ad accounts connected in one of the user's projects, for its agent (`ad_view`); empty where none is.

        Raises:
            Refused: 503 where ads are not for the user, 404 for a project that is not the user's.
        """
        self.require_ads(user)
        return self.ads(user, project_id)

    def ads_forgotten(self, user: User, project_id: str, platform: str) -> list[str]:
        """The platform's ids of the accounts the person forgot in one of the user's projects, which its agent leaves alone.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        return [
            row["external_id"] for row in self.ad_records(user.id, project["id"])
            if row["platform"] == platform and row.get("state") == AD_FORGOTTEN
        ]

    def ads_tools(self, user: User, project_id: str, platform: str) -> list[dict[str, Any]]:
        """The tools of a platform's MCP server for a project: each one's name, one line on it, and whether it is read-only.

        Raises:
            Refused: as `ads_reach` does, and as `pipeboard_refusal` says.
        """
        provider_user = self.ads_reach(user, project_id, platform)
        try:
            return self.pipeboard.tools(provider_user, platform)
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    @staticmethod
    def ad_tool_name(tool: str) -> str:
        """A tool's name as the agent gave it, where it is one a server could have.

        Raises:
            Refused: 400 for one that is not.
        """
        if not isinstance(tool, str) or not pipeboard.TOOL_NAME.fullmatch(tool):
            raise Refused(400, "Name a tool as the platform's tools list it.")
        return tool

    def ads_schema(self, user: User, project_id: str, platform: str, tool: str) -> dict[str, Any]:
        """One tool of a platform's MCP server for a project: its description, what it takes, and whether it is read-only.

        Raises:
            Refused: 400 for a name no tool could have, 404 for a tool the server does not list, as `ads_reach`
                does, and as `pipeboard_refusal` says.
        """
        self.ad_tool_name(tool)
        provider_user = self.ads_reach(user, project_id, platform)
        try:
            return self.pipeboard.schema(provider_user, platform, tool)
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    def ads_read_only(self, user: User, project_id: str, platform: str, tool: str) -> bool:
        """Whether a tool of a platform's MCP server reads and changes nothing (`pipeboard.read_only`).

        Raises:
            Refused: as `ads_schema` does.
        """
        return bool(self.ads_schema(user, project_id, platform, tool)["read_only"])

    def ads_call(self, user: User, project_id: str, platform: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a tool of a platform's MCP server for a project's own Pipeboard user; its text and whether it failed.

        The user is the project's, read here, never one the caller names.
        Whether the call needed the person's approval is the caller's to have
        asked (`ads_read_only`).

        Raises:
            Refused: 400 for a name no tool could have or arguments that are not an object or weigh more than
                `AD_ARGUMENTS_MOST_BYTES`, as `ads_reach` does, and as `pipeboard_refusal` says.
        """
        self.ad_tool_name(tool)
        if not isinstance(arguments, dict):
            raise Refused(400, "A tool's arguments are an object.")
        if len(json.dumps(arguments, default=str)) > AD_ARGUMENTS_MOST_BYTES:
            raise Refused(400, f"A tool's arguments carry at most {AD_ARGUMENTS_MOST_BYTES // 1024} KiB.")
        provider_user = self.ads_reach(user, project_id, platform)
        try:
            return self.pipeboard.call(provider_user, platform, tool, arguments)
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    # The ads plan, the figures read, and the log of changes (`ads_plan.py`). Like the list of ad accounts, all are read
    # for an owner whom ads are no longer for, who can write none

    def kept_ads_plan(self, user: User, project_id: str) -> dict[str, Any] | None:
        """The ads plan of one of the user's projects (`ads_plan.plan_view`), or nothing.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        rows = self.store.rows("ads_plans", project_id=f"eq.{project['id']}")
        return ads_plan.plan_view(rows[0] if rows else None)

    def set_ads_plan(self, user: User, project_id: str, given: dict[str, Any], by_agent: bool = False) -> dict[str, Any]:
        """Keep the ads plan of one of the user's projects, in place of any it had, and return it.

        `by_agent` says who reads a refusal: the agent, whose tool set the
        plan, or else the person, whose form did (`ads_plan.AdsError`).

        Raises:
            Refused: 503 where ads are not for the user, 404 for a project that is not the user's, 400 for a field
                missing or out of its range, named in the sentence.
        """
        self.require_ads(user)
        project = self.owned_project(user, project_id)
        try:
            plan = ads_plan.plan_of(given)
        except ads_plan.AdsError as error:
            raise Refused(400, str(error) if by_agent else error.person) from error
        kept = self.store.upsert("ads_plans", {"project_id": project["id"], **plan, "updated_at": now()}, "project_id")
        return ads_plan.plan_view(kept)

    def ads_overview(self, user: User, project_id: str) -> dict[str, Any]:
        """The ads of one of the user's projects as its page shows them (`ads_plan.overview`), from the database alone.

        Only the readings of accounts the project has connected count.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        plan = self.kept_ads_plan(user, project["id"])
        accounts = self.ad_rows(user.id, project["id"])
        connected = {(row["platform"], row["external_id"]) for row in accounts}
        today = datetime.now(timezone.utc).date()
        readings = [
            row for row in self.store.rows(
                "ads_snapshots", select="id,read_at,platform,account,currency,since,until", project_id=f"eq.{project['id']}",
                order="read_at.desc", limit=str(ads_plan.READINGS_READ),
            )
            if (row["platform"], row["account"]) in connected
        ] if connected else []
        current, before = ads_plan.chosen(plan, readings, today)
        ids = ",".join(row["id"] for row in [*current, *before])
        whole = {row["id"]: row for row in self.store.rows("ads_snapshots", id=f"in.({ids})")} if ids else {}
        decisions, more = self.ads_decisions(user, project["id"], limit=ads_plan.DECISIONS_SHOWN)
        return ads_plan.overview(
            plan, [whole[row["id"]] for row in current if row["id"] in whole], [whole[row["id"]] for row in before if row["id"] in whole],
            decisions, more, today, accounts,
        )

    def ads_decisions(
        self, user: User, project_id: str, before: str | None = None, limit: int = ads_plan.DECISIONS_MOST
    ) -> tuple[list[dict[str, Any]], bool]:
        """The changes tried on the ads of one of the user's projects, newest first, and whether there are more past them.

        `before` is the id of the last one shown, for the page after it. Of
        decisions made at one time the higher id is first, on every page, so
        none is shown twice or skipped.

        Raises:
            Refused: 404 for a project that is not the user's, 400 for a `before` that is no decision of it or a `limit`
                out of range.
        """
        project = self.owned_project(user, project_id)
        if not 1 <= limit <= ads_plan.DECISIONS_MOST:
            raise Refused(400, f"limit: ask for 1 to {ads_plan.DECISIONS_MOST} decisions.")
        asked = {"project_id": f"eq.{project['id']}", "order": "at.desc,id.desc"}
        rows: list[dict[str, Any]] = []
        earlier = {}
        if before is not None:
            last = self.store.rows("ads_decisions", project_id=asked["project_id"], id=f"eq.{before}") if is_id(before) else []
            if not last:
                raise Refused(400, "before: give the id of a decision of this project.")
            rows = self.store.rows(
                "ads_decisions", at=f"eq.{last[0]['at']}", id=f"lt.{last[0]['id']}", limit=str(limit + 1), **asked
            )
            earlier = {"at": f"lt.{last[0]['at']}"}
        if len(rows) <= limit:
            rows += self.store.rows("ads_decisions", limit=str(limit + 1 - len(rows)), **earlier, **asked)
        return [ads_plan.decision_view(row) for row in rows[:limit]], len(rows) > limit

    def note_ads_decision(
        self, project_id: str, *, platform: str, account: str, tool: str, summary: str, change: str, detail: str, outcome: str,
        error: str, agent: str,
    ) -> None:
        """Log one change the agent tried on a project's ads: what it was, why, and what became of it (`ads_decisions`).

        Every change is the person's to approve, so `decided_by` is always
        `person`.
        """
        self.store.insert("ads_decisions", {
            "project_id": project_id, "at": now(), "platform": platform, "account": account, "tool": tool, "summary": summary,
            "change": change.replace("\0", "")[: ads_plan.CHANGE_MOST], "detail": detail.replace("\0", "")[: ads_plan.DETAIL_MOST], "decided_by": "person", "outcome": outcome,
            "error": error.replace("\0", "")[: ads_plan.ERROR_MOST], "agent": agent,
        })

    def keep_ads_reading(self, user: User, project_id: str, reading: dict[str, Any]) -> None:
        """Keep a reading of one of the user's ad accounts, as `ads_plan.reading_of` made it.

        Raises:
            Refused: 503 where ads are not for the user, 404 for a project that is not the user's.
        """
        self.require_ads(user)
        project = self.owned_project(user, project_id)
        self.store.insert("ads_snapshots", {"project_id": project["id"], "read_at": now(), **reading})

    # Growth: a channel run toward a goal (`growth.py`)

    def growth_open(self) -> bool:
        """Whether the deployment can post to a channel and read it, which is having Upload-Post."""
        return bool(self.config.upload_post_key)

    def growth_auto_open(self, profile: dict[str, Any]) -> bool:
        """Whether an account may have a plan run on its own (`auto`): growth is open, and for everyone or the team it is on."""
        return self.growth_open() and (self.config.growth_auto_for == ADS_FOR_EVERYONE or self.on_team(profile))

    @contextmanager
    def growth_tables(self) -> Iterator[None]:
        """Answer a database without the growth migration as growth being off, leaving the rest of the API as it was.

        Raises:
            Refused: 503 where a growth table or function is missing.
        """
        try:
            yield
        except httpx.HTTPStatusError as error:
            if missing_in_database(error):
                raise Refused(503, GROWTH_OFF) from error
            raise

    def growth_plan_row(self, project_id: str) -> dict[str, Any] | None:
        """A project's plan as kept, or nothing."""
        rows = self.store.rows("growth_plans", project_id=f"eq.{project_id}")
        return rows[0] if rows else None

    def growth_post_rows(self, project_id: str) -> list[dict[str, Any]]:
        """A project's newest `GROWTH_POSTS_READ` posts, newest first: what is listed and what posts are judged among."""
        return self.store.rows(
            "growth_posts", project_id=f"eq.{project_id}", order="posted_at.desc", limit=str(GROWTH_POSTS_READ)
        )

    def growth_judged(self, project_id: str, posts: list[dict[str, Any]] | None = None) -> growth.Judged:
        """A project's posts judged on its plan's metric (`growth.Judged`)."""
        plan = self.growth_plan_row(project_id)
        return growth.Judged(
            self.growth_post_rows(project_id) if posts is None else posts,
            self.store.every("growth_readings", project_id=f"eq.{project_id}", order="at.asc"),
            plan["metric"] if plan else None,
        )

    def growth_week_start(self) -> datetime:
        """When this week began: Monday, in UTC."""
        since, _ = growth.week_of(datetime.now(timezone.utc).date())
        return datetime.combine(since, datetime.min.time(), timezone.utc)

    def growth_week(self, project_id: str) -> list[dict[str, Any]]:
        """The runs that bear on this week, each `{id, credits, week, counted, posts}` (`moody_growth_week`).

        `credits` is all a run charged, `week` what of it was charged since
        Monday, `counted` what it counts to the week's cap, and `posts` the
        posts it was allowed this week that none was kept for.
        """
        return self.store.rpc("moody_growth_week", p_project=project_id, p_since=self.growth_week_start().isoformat()) or []

    def growth_overview(self, user: User, project_id: str) -> dict[str, Any]:
        """The overview `GET /v1/projects/{id}/growth` answers (`growth.overview`).

        Raises:
            Refused: 404 for a project that is not the user's, 503 without the migration.
        """
        project = self.owned_project(user, project_id)
        with self.growth_tables():
            week = self.growth_week(project["id"])
            charged = {one["id"]: float(one["credits"]) for one in week}
            week_credits = sum(float(one["week"]) for one in week)
            runs = self.store.rows(
                "growth_runs", project_id=f"eq.{project['id']}", order="at.desc", limit=str(growth.RUNS_SHOWN)
            )
            connected = [
                row["network"] for row in self.social_rows(user.id, project["id"]) if row["via"] == uploadpost.VIA
            ]
            return growth.overview(
                plan=growth.plan_view(self.growth_plan_row(project["id"])),
                posts=self.growth_post_rows(project["id"]),
                readings=self.store.every("growth_readings", project_id=f"eq.{project['id']}", order="at.asc"),
                theories=self.store.rows(
                    "growth_theories", project_id=f"eq.{project['id']}", order="made_at.desc",
                    limit=str(growth.THEORIES_SHOWN),
                ),
                runs=[{**run, "credits": charged.get(run["id"], run["credits"])} for run in runs],
                connected=connected,
                auto_open=self.growth_auto_open(self.profile(user)),
                week_credits=week_credits,
                now=datetime.now(timezone.utc),
            )

    def growth_set_plan(self, user: User, project_id: str, fields: dict[str, Any], by_agent: bool = False) -> dict[str, Any]:
        """Keep the plan of one of the user's projects and answer the overview.

        Where a plan exists, the fields given replace its own and the rest
        stay, `mode` and `paused` never written unless given, so a pause made
        meanwhile stands. A plan given a pause or `ask` stops a run under way
        (`growth_stop_run`). `by_agent` is the agent's tool, which may set neither `auto` nor
        an end to a pause: both are the person's alone.

        Raises:
            Refused: 503 where growth is off, 404 for a project that is not the user's, 403 for what the agent may
                not set and for `auto` where it is not open to the account, 400 for a field out of its range.
        """
        if not self.growth_open():
            raise Refused(503, GROWTH_OFF)
        project = self.owned_project(user, project_id)
        with self.growth_tables():
            kept = growth.plan_view(self.growth_plan_row(project["id"]))
            given = {
                name: value for name, value in fields.items()
                if name in GROWTH_PLAN_FIELDS and (value is not None or name == "target")
            }
            if by_agent:
                if given.get("mode") == growth.AUTO:
                    raise Refused(403, "Only the person sets a plan to run on its own, from the Growth panel's form.")
                if kept and kept["paused"] and given.get("paused") is False:
                    raise Refused(403, "Only the person ends a pause, from the Growth panel.")
            if given.get("mode") == growth.AUTO and not self.growth_auto_open(self.profile(user)):
                raise Refused(403, "Running on its own is not open to this account yet.")
            try:
                plan = growth.plan_of({**{name: kept[name] for name in GROWTH_PLAN_FIELDS if kept}, **given})
            except growth.PlanError as error:
                raise Refused(400, str(error)) from error
            changes = {name: value for name, value in plan.items() if name in given or name not in ("mode", "paused")}
            if not (kept and self.store.update("growth_plans", {**changes, "updated_at": now()}, project_id=f"eq.{project['id']}")):
                self.store.upsert("growth_plans", {"project_id": project["id"], **plan, "updated_at": now()}, "project_id")
            if given.get("paused") is True or given.get("mode") == growth.ASK:
                self.growth_stop_run(user.id, project["id"])
        return self.growth_overview(user, project["id"])

    def growth_forget_plan(self, user: User, project_id: str) -> None:
        """Forget the plan of one of the user's projects, stopping a run under way; its posts, readings, and theories stay.

        Raises:
            Refused: 404 for a project that is not the user's, 503 without the migration.
        """
        project = self.owned_project(user, project_id)
        with self.growth_tables():
            self.store.delete("growth_plans", project_id=f"eq.{project['id']}")
            self.growth_stop_run(user.id, project["id"])

    def growth_pause(self, user: User, project_id: str, paused: bool) -> dict[str, Any]:
        """Pause or resume the plan, a pause stopping a run under way (`growth_stop_run`), and answer the overview.

        Raises:
            Refused: 404 for a project that is not the user's, 409 with no plan, 503 without the migration.
        """
        project = self.owned_project(user, project_id)
        with self.growth_tables():
            if not self.store.update("growth_plans", {"paused": paused, "updated_at": now()}, project_id=f"eq.{project['id']}"):
                raise Refused(409, "There is no plan to pause yet.")
            if paused:
                self.growth_stop_run(user.id, project["id"])
        return self.growth_overview(user, project["id"])

    def growth_stop_run(self, user_id: str, project_id: str) -> None:
        """Ask the turn of the project's running run to stop, as the person's stop does; a person's own turn goes on."""
        for run in self.store.rows("growth_runs", project_id=f"eq.{project_id}", status="eq.running"):
            project = self.store.rows("projects", id=f"eq.{project_id}")
            if project and run.get("turn_id") and project[0].get("turn_id") == run["turn_id"]:
                self.store.rpc("moody_stop_turn", p_project=project_id, p_user=user_id, p_stale_seconds=TURN_STALE_SECONDS)

    def growth_refresh(self, user: User, project_id: str) -> dict[str, Any]:
        """Read the posts of the last 28 days not read in the last 15 minutes, and answer the overview.

        At most `GROWTH_REFRESH_MOST` are read, and none past Upload-Post's
        429; one it does not answer for is left as it was.

        Raises:
            Refused: 404 for a project that is not the user's, 409 with no Upload-Post account connected, 503 where
                growth is off.
        """
        if not self.growth_open():
            raise Refused(503, GROWTH_OFF)
        project = self.owned_project(user, project_id)
        if not any(row["via"] == uploadpost.VIA for row in self.social_rows(user.id, project["id"])):
            raise Refused(409, "Connect an Instagram, TikTok, YouTube, or X account to this project first.")
        with self.growth_tables():
            since = datetime.now(timezone.utc) - timedelta(days=growth.PROGRESS_DAYS)
            claimed = self.store.rpc(
                "moody_growth_claim_refresh", p_project=project["id"], p_since=since.isoformat(),
                p_fresh_seconds=GROWTH_FRESH_SECONDS, p_limit=GROWTH_REFRESH_MOST,
            )
            self.growth_read(claimed or [])
            self.growth_settle(project["id"])
        return self.growth_overview(user, project["id"])

    def growth_read(self, posts: list[dict[str, Any]]) -> int:
        """Read each of these posts from its network and keep what it said; returns how many were read.

        It stops at Upload-Post's 429 and after `GROWTH_ROUND_SECONDS`. A post
        that cannot be read, whatever its answer was, is logged and left to be
        read again, and the others are read.
        """
        read = 0
        until = time.monotonic() + GROWTH_ROUND_SECONDS
        for post in posts:
            if time.monotonic() > until:
                break
            try:
                self.growth_read_post(post)
                read += 1
            except Exception as error:
                log.warning("post %s of project %s could not be read: %s", post["id"], post["project_id"], error)
                if isinstance(error, UploadPostError) and error.status == 429:
                    break
                if datetime.now(timezone.utc) - growth.moment(post["posted_at"]) > growth.READ_AFTER[-1] + timedelta(days=2):
                    self.store.update("growth_posts", {"next_read_at": None}, id=f"eq.{post['id']}")
        return read

    def growth_read_post(self, post: dict[str, Any]) -> None:
        """Keep one reading of a post, with its ids, link, and status as Upload-Post now has them, and set its next read.

        A post Upload-Post does not know yet, or with no figure to give, keeps
        no reading. One the network did not publish is marked `failed` and
        read no more: for a post still publishing that the analytics say
        nothing of, the upload's status says which (`UploadPost.result_of`).

        Raises:
            UploadPostError: Upload-Post's refusal.
            httpx.HTTPError: Upload-Post did not answer.
        """
        found = self.upload_post.post_analytics(
            uploadpost.profile_name(post["project_id"]), post["network"], post.get("request_id") or "",
            post.get("platform_post_id") or "",
        )
        moment = datetime.now(timezone.utc)
        upcoming = growth.next_read(post["posted_at"], moment)
        changes: dict[str, Any] = {"next_read_at": upcoming.isoformat() if upcoming else None}
        if found is not None and found.failed:
            changes = {"status": "failed", "next_read_at": None}
        elif found is not None:
            if found.platform_post_id:
                changes["platform_post_id"] = found.platform_post_id
            if found.url:
                changes["url"] = found.url
            if found.platform_post_id or found.url or found.post_metrics:
                changes["status"] = "live"
            said = growth.normalize(post["network"], found.post_metrics)
            if said["curve"] or any(value is not None for value in said["metrics"].values()):
                self.store.insert(
                    "growth_readings",
                    {"project_id": post["project_id"], "post_id": post["id"], "at": moment.isoformat(), **said},
                )
        if post.get("status") == "publishing" and "status" not in changes and post.get("request_id"):
            result = self.upload_post.result_of(post["request_id"], post["network"])
            if result is not None:
                if result.get("success") is True and not result.get("skipped"):
                    changes["status"] = "live"
                else:
                    changes = {"status": "failed", "next_read_at": None}
        self.store.update("growth_posts", changes, id=f"eq.{post['id']}")

    def growth_settle(self, project_id: str) -> None:
        """Keep each open theory's status as the numbers now have it (`growth.verdict`), dating when it first closed."""
        theories = self.store.rows("growth_theories", project_id=f"eq.{project_id}", status="neq.dropped")
        if not theories:
            return
        judged = self.growth_judged(project_id)
        for theory in theories:
            status = judged.verdict_of(theory)[0]
            if status != theory["status"]:
                closed = None if status == "testing" else theory.get("closed_at") or now()
                self.store.update(
                    "growth_theories", {"status": status, "closed_at": closed}, id=f"eq.{theory['id']}", status="neq.dropped"
                )

    def growth_posted(
        self, project_id: str, row: dict[str, Any], published: uploadpost.Published, *, caption: str, title: str,
        asset_id: str | None, tag: str | None, seconds: float | None, label: dict[str, Any], turn_id: str | None,
    ) -> dict[str, Any] | None:
        """Keep a post that went out, to be read on the schedule, and count it as one of the week's.

        `row` is the `social_accounts` row posted through, and `label` is
        `{lane, hook, theory}`; a field of it that cannot be kept is left out.
        Returns the post as the overview lists it, or nothing for a Discord
        post, which has no numbers, and where it could not be kept: the post is
        out either way, so this never raises.
        """
        try:
            if row.get("via") != uploadpost.VIA or row.get("network") not in uploadpost.NETWORKS:
                return None
            kept: dict[str, Any] = {}
            for field_name, value in (label or {}).items():
                try:
                    kept.update(growth.label_of({field_name: value}))
                except growth.PlanError:
                    log.warning("the %s of a post in project %s could not be kept", field_name, project_id)
            if kept.get("theory_id") and not self.store.rows(
                "growth_theories", id=f"eq.{kept['theory_id']}", project_id=f"eq.{project_id}"
            ):
                del kept["theory_id"]
            posted = datetime.now(timezone.utc)
            record = {
                "project_id": project_id, "social_id": row.get("id"), "network": row["network"],
                "request_id": published.request_id[:200], "url": published.url,
                "status": "publishing" if published.pending else "live", "posted_at": posted.isoformat(),
                "title": title.replace("\0", "")[:200], "caption": caption.replace("\0", "")[:5000],
                "asset_id": asset_id if asset_id and is_id(asset_id) else None, "tag": tag[:100] if tag else None,
                "seconds": growth.number(seconds), "turn_id": turn_id,
                "next_read_at": (posted + growth.READ_AFTER[0]).isoformat() if published.request_id else None, **kept,
            }
            try:
                stored = self.store.insert("growth_posts", record)
                if turn_id:
                    self.store.rpc("moody_growth_release", p_project=project_id, p_turn=turn_id)
            except Taken:
                stored = self.store.rows(
                    "growth_posts", project_id=f"eq.{project_id}", network=f"eq.{row['network']}",
                    request_id=f"eq.{record['request_id']}",
                )[0]
            return growth.post_view(stored, growth.Judged([stored], [], None))
        except Exception:
            log.warning("a post of project %s went out and could not be kept", project_id, exc_info=True)
            return None

    def growth_unslot(self, project_id: str, turn_id: str) -> None:
        """Give back the week's post a run was allowed for one that surely did not go out; this never raises.

        A post that was kept gives its slot back itself (`growth_posted`), and
        one that may have gone out (`uploadpost.MaybePosted`) keeps it.
        """
        try:
            self.store.rpc("moody_growth_release", p_project=project_id, p_turn=turn_id)
        except Exception:
            log.warning("the post slot of turn %s could not be given back", turn_id, exc_info=True)

    def growth_left(self, project_id: str) -> float:
        """The credits left of this week's for the plan, what is charged and what is held counted; 0 with no plan or unread."""
        try:
            plan = self.growth_plan_row(project_id)
            if plan is None:
                return 0.0
            counted = sum(float(one["counted"]) for one in self.growth_week(project_id))
            return max(float(plan["credits_per_week"]) - counted, 0.0)
        except Exception:
            log.warning("the growth credits left of project %s could not be read", project_id, exc_info=True)
            return 0.0

    def growth_label(self, user: User, project_id: str, post_id: str, label: dict[str, Any]) -> dict[str, Any]:
        """Set what of `{lane, hook, theory}` is given on a kept post, and return the post as the overview lists it.

        Raises:
            Refused: 404 for a project that is not the user's, or a post or theory that is not the project's, 400 for
                a field that cannot be kept, 503 without the migration.
        """
        project = self.owned_project(user, project_id)
        with self.growth_tables():
            mine = {"project_id": f"eq.{project['id']}"}
            rows = self.store.rows("growth_posts", id=f"eq.{post_id}", **mine) if is_id(post_id) else []
            if not rows:
                raise Refused(404, "No such post.")
            try:
                changes = growth.label_of(label)
            except growth.PlanError as error:
                raise Refused(400, str(error)) from error
            if changes.get("theory_id") and not self.store.rows("growth_theories", id=f"eq.{changes['theory_id']}", **mine):
                raise Refused(404, "No such theory.")
            if changes:
                rows = self.store.update("growth_posts", changes, id=f"eq.{post_id}")
                self.growth_settle(project["id"])
            judged = self.growth_judged(project["id"])
            return growth.post_view(rows[0], judged)

    def growth_theory_view(self, project_id: str, theory: dict[str, Any]) -> dict[str, Any]:
        """A theory as the overview lists it, with its status as the numbers now have it."""
        judged = self.growth_judged(project_id)
        status, carrying, others, ratio = judged.verdict_of(theory)
        return {
            "id": theory["id"], "claim": theory["claim"], "because": theory["because"], "post_ids": theory["post_ids"],
            "second": theory.get("second"), "test": theory["test"], "status": status, "with": carrying, "without": others,
            "ratio": None if ratio is None else round(ratio, 4), "made_at": theory["made_at"],
            "closed_at": theory.get("closed_at"), "note": theory["note"],
        }

    def growth_theory(self, user: User, project_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        """Write a theory from `{claim, because, post_ids, second, test}` and return it as the overview lists it.

        Raises:
            Refused: 404 for a project that is not the user's or a post that is not the project's, 400 for a field
                that cannot be kept, 503 where growth is off.
        """
        if not self.growth_open():
            raise Refused(503, GROWTH_OFF)
        project = self.owned_project(user, project_id)
        try:
            theory = growth.theory_of(fields)
        except growth.PlanError as error:
            raise Refused(400, str(error)) from error
        with self.growth_tables():
            if theory["post_ids"]:
                found = self.store.rows(
                    "growth_posts", project_id=f"eq.{project['id']}", id=f"in.({','.join(theory['post_ids'])})", select="id"
                )
                if len(found) != len(theory["post_ids"]):
                    raise Refused(404, "A post the theory rests on is not one of this project's.")
            kept = self.store.insert(
                "growth_theories",
                {"project_id": project["id"], **theory, "status": "testing", "note": "", "made_at": now(), "closed_at": None},
            )
            return self.growth_theory_view(project["id"], kept)

    def growth_drop_theory(self, user: User, project_id: str, theory_id: str, note: str) -> dict[str, Any]:
        """Retire a theory, with why, and return it as the overview lists it.

        Raises:
            Refused: 404 for a project that is not the user's or a theory that is not the project's, 503 without the
                migration.
        """
        project = self.owned_project(user, project_id)
        with self.growth_tables():
            changed = (
                self.store.update(
                    "growth_theories",
                    {"status": "dropped", "note": str(note or "").replace("\0", "").strip()[: growth.NOTE_MOST], "closed_at": now()},
                    id=f"eq.{theory_id}", project_id=f"eq.{project['id']}",
                )
                if is_id(theory_id)
                else []
            )
            if not changed:
                raise Refused(404, "No such theory.")
            return self.growth_theory_view(project["id"], changed[0])

    def growth_run_of(self, turn_id: str) -> dict[str, Any] | None:
        """The run a turn is, as `{id, project_id, turn_id, status, at}`, or nothing, also where it cannot be read."""
        if not turn_id or not is_id(turn_id):
            return None
        try:
            rows = self.store.rows("growth_runs", turn_id=f"eq.{turn_id}")
        except Exception:
            log.warning("whether turn %s is a growth run could not be read", turn_id, exc_info=True)
            return None
        return {name: rows[0][name] for name in ("id", "project_id", "turn_id", "status", "at")} if rows else None

    def growth_allows(
        self, project_id: str, turn_id: str, kind: str, *, network: str = "", lane: str = "", credits: float = 0.0
    ) -> tuple[bool, str]:
        """Whether an unattended run may post (`kind` `"post"`) or make a video (`"video"`) now without asking, and why not.

        It is true only for the live turn of a running run whose plan is
        `auto` and not paused, whose owner `auto` is open to, on a network and
        lane of the plan (both needed for a post), under the week's posts, or
        with these credits under the week's credits. A post allowed counts to
        the week until it is kept (`growth_posted`) or given back
        (`growth_unslot`). A person writing into the
        run ends that: they are there to be asked. A true answer for a post
        takes one of the week's posts, and for a video holds its credits, so
        ask once, right before the call. Anything that fails answers no.
        """
        try:
            run = self.growth_run_of(turn_id)
            if run is None or run["project_id"] != project_id or not self.growth_open():
                return False, GROWTH_NOT_ALLOWED["no_run"]
            projects = self.store.rows("projects", id=f"eq.{project_id}")
            profiles = self.store.rows("profiles", id=f"eq.{projects[0]['user_id']}") if projects else []
            if not profiles or not self.growth_auto_open(profiles[0]):
                return False, GROWTH_NOT_ALLOWED["not_auto"]
            code = self.store.rpc(
                "moody_growth_allow", p_project=project_id, p_turn=turn_id, p_kind=kind, p_network=network,
                p_lane=lane, p_credits=float(credits), p_week_since=self.growth_week_start().isoformat(),
                p_stale_seconds=TURN_STALE_SECONDS,
            )
            return (True, "") if code == "" else (False, GROWTH_NOT_ALLOWED.get(code, GROWTH_UNCHECKED))
        except Exception:
            log.warning("whether run turn %s may %s could not be checked", turn_id, kind, exc_info=True)
            return False, GROWTH_UNCHECKED

    def growth_reconcile(self) -> dict[str, int]:
        """One round of growth's upkeep; returns what it did, by kind. Without the migration it logs and does nothing.

        It closes the runs whose turn ended, starts the day's runs that are
        due, and then reads the posts due (`GROWTH_READS_A_ROUND`, leased so
        two workers never read one twice), last, since Upload-Post's answers
        take as long as they take.
        """
        if not self.growth_open():
            return {}
        did: dict[str, int] = {}
        for name, step in (("closed", self.growth_close_runs), ("runs", self.growth_start_runs), ("read", self.growth_read_due)):
            try:
                if count := step():
                    did[name] = count
            except Exception:
                log.warning("growth's upkeep could not %s", name, exc_info=True)
        return did

    def growth_read_due(self) -> int:
        """Read the posts whose time has come, then settle the theories of their projects; returns how many read."""
        claimed = self.store.rpc(
            "moody_growth_claim_readings", p_limit=GROWTH_READS_A_ROUND, p_lease_seconds=GROWTH_LEASE_SECONDS
        ) or []
        read = self.growth_read(claimed)
        for project_id in {post["project_id"] for post in claimed}:
            self.growth_settle(project_id)
        return read

    def growth_close_runs(self) -> int:
        """Close each running run whose turn ended, with its outcome, last words, and charges; returns how many.

        A run whose turn never started within `GROWTH_START_SECONDS` failed,
        as did one whose turn ended with an error or stopped answering.
        """
        closed = 0
        for run in self.store.rows("growth_runs", status="eq.running"):
            turn_id = run.get("turn_id")
            if not turn_id:
                if datetime.now(timezone.utc) - growth.moment(run["at"]) < timedelta(seconds=GROWTH_START_SECONDS):
                    continue
                self.growth_close(run["id"], "failed", "", now())
                closed += 1
                continue
            project = self.store.rows("projects", id=f"eq.{run['project_id']}")
            if project and project[0].get("turn_id") == turn_id and self.turn_running(project[0]):
                continue
            events = self.store.rows(
                "project_events", turn_id=f"eq.{turn_id}", kind="in.(text,error,turn_end)", order="id.asc"
            )
            ended = next((event["created_at"] for event in events if event["kind"] == "turn_end"), None)
            said = next(
                (
                    event["data"].get("text", "") for event in reversed(events)
                    if event["kind"] == "text" and not event["data"].get("agent_id") and not event["data"].get("partial")
                ),
                "",
            )
            failed = ended is None or any(event["kind"] == "error" for event in events)
            self.growth_close(run["id"], "failed" if failed else "done", " ".join(said.split()), ended or now())
            closed += 1
        return closed

    def growth_close(self, run_id: str, status: str, summary: str, ended: str) -> None:
        """Stop the machines a run started, and close it (`moody_growth_close_run`).

        A machine's time until it stops is the run's, counted by its session
        (`moody_growth_spent`); one that ran before the run is left running.
        """
        for run in self.store.rows("growth_runs", id=f"eq.{run_id}", status="eq.running"):
            machines = run.get("machines") or []
            if not machines:
                continue
            for session in self.store.rows("sessions", id=f"in.({','.join(machines)})", status=f"in.({','.join(OPEN)})"):
                self.stop_row(session)
        self.store.rpc(
            "moody_growth_close_run", p_run=run_id, p_status=status, p_summary=summary[: growth.SUMMARY_MOST], p_ended=ended
        )

    def growth_keep_machine(self, project_id: str, session_id: str, replaces: str | None = None) -> None:
        """Keep a machine that was started as the running run's, to stop as it closes; this never raises.

        It is the run's where the run's turn is the project's, or, for a
        machine that takes another's place (`replaces`), where that one was.
        Whoever calls this for a start asked for it by the agent: a person's
        own start is never passed here.
        """
        try:
            self.store.rpc("moody_growth_keep_machine", p_project=project_id, p_session=session_id, p_replaces=replaces)
        except httpx.HTTPStatusError as error:
            if not missing_in_database(error):
                log.warning("machine %s could not be kept as a run's", session_id, exc_info=True)
        except Exception:
            log.warning("machine %s could not be kept as a run's", session_id, exc_info=True)

    def growth_start_runs(self) -> int:
        """Start the day's run of each project that is due one, at most `GROWTH_RUNS_A_ROUND`; returns how many started.

        Due is an `auto` plan not paused, with its owner still open to `auto`,
        no turn running, no run yet today, credits to run on,
        `GROWTH_RUN_LEAST` of the week's credits left, and something to do: a post judged since the last
        run, or fewer posts out this week than planned.
        """
        if not self.config.agent:
            return 0
        today = datetime.combine(datetime.now(timezone.utc).date(), datetime.min.time(), timezone.utc)
        ran = {row["project_id"] for row in self.store.rows("growth_runs", at=f"gte.{today.isoformat()}", select="project_id")}
        started = 0
        for plan in self.store.every("growth_plans", mode=f"eq.{growth.AUTO}", paused="eq.false", order="project_id.asc"):
            if started >= GROWTH_RUNS_A_ROUND:
                break
            if plan["project_id"] in ran:
                continue
            try:
                started += self.growth_start_run(plan)
            except Exception:
                log.warning("the growth run of project %s could not be started", plan["project_id"], exc_info=True)
        return started

    def growth_start_run(self, plan: dict[str, Any]) -> bool:
        """Start a run of one plan's project where it is due, as a person's message starts a turn; whether one started.

        Every guard of a message stands: the agent on, credits or the person's
        own model, and one turn at a time, which the database holds.
        """
        projects = self.store.rows("projects", id=f"eq.{plan['project_id']}")
        if not projects or self.turn_running(projects[0]):
            return False
        project = projects[0]
        profiles = self.store.rows("profiles", id=f"eq.{project['user_id']}")
        if not profiles or not self.growth_auto_open(profiles[0]):
            return False
        user = User(id=project["user_id"], email=profiles[0].get("email") or "")
        runs = self.growth_week(project["id"])
        if float(plan["credits_per_week"]) - sum(float(one["counted"]) for one in runs) < GROWTH_RUN_LEAST:
            return False
        posts = self.growth_post_rows(project["id"])
        week = self.growth_week_start()
        out = sum(post["status"] != "failed" and growth.moment(post["posted_at"]) >= week for post in posts)
        out += sum(int(one["posts"]) for one in runs)
        if out >= plan["posts_per_week"]:
            last = self.store.rows("growth_runs", project_id=f"eq.{project['id']}", order="at.desc", limit="1")
            judged = self.growth_judged(project["id"], posts)
            since = growth.moment(last[0]["at"]) if last else None
            if not any(since is None or growth.moment(reading["at"]) > since for reading in judged.judging.values()):
                return False
        profile = self.profile(user)
        if self.spendable(self.usage(profile)) <= 0 and not self.runs_on_own_key(profile):
            return False
        run_id = self.store.rpc("moody_growth_claim_run", p_project=project["id"], p_stale_seconds=TURN_STALE_SECONDS)
        if not run_id:
            return False
        turn_id = self.store.rpc(
            "moody_growth_begin_run", p_run=run_id, p_user=user.id, p_text=growth.RUN_MESSAGE,
            p_stale_seconds=TURN_STALE_SECONDS,
        )
        if not turn_id:
            # A message or a pause came first: the day's run is not used up
            self.store.delete("growth_runs", id=f"eq.{run_id}")
            return False
        try:
            self.run_turn(project["id"], turn_id)
        except Refused:
            self.growth_close(run_id, "failed", "", now())
            return False
        return True

    # Jobs

    def successor(self, ended: dict[str, Any]) -> bool:
        """Start a machine in place of one that reached its time limit; whether one was started.

        It is the same app on the same tier and region, in the same project, so it opens in the
        project folder its predecessor saved the work into and reopens it. It is asked for as any
        start is (`start`), so the account's credits and any cap an operator put on it apply: where
        they refuse it, the project's log says the machine stopped and why it did not start again,
        and nothing more happens. The project's log reports the new engine as well, which is how a
        page with the project open learns of it. A session outside any project is not started
        again: nothing would show it to its person. Nor is the agent's workspace, which keeps no
        app's work and is started by the next command that needs it (`workspace`).
        """
        project_id = ended.get("project_id")
        if not project_id or ended["app"] == WORKSPACE:
            return False
        profiles = self.store.rows("profiles", id=f"eq.{ended['user_id']}")
        user = User(id=ended["user_id"], email=(profiles[0].get("email") or "") if profiles else "")
        name = self.catalog.apps.get(ended["app"], {}).get("name", ended["app"])
        try:
            engine = self.start(user, ended["app"], ended["tier"], ended["region"], project_id=project_id)
        except Refused as refused:
            self.add_event(
                project_id,
                None,
                "error",
                {
                    "message": f"{name} reached its {LIFETIME_SECONDS // 3600}-hour limit and stopped. Its work is kept, and "
                    f"it did not start again: {refused.message}"
                },
            )
            return False
        self.growth_keep_machine(project_id, engine["id"], replaces=ended["id"])
        self.add_event(project_id, None, "engine", {"engine": engine})
        return True

    def run_start(self, session_id: str) -> None:
        """Start a `starting` session's Sandbox and mark it running, or mark it failed with the reason."""
        rows = self.store.rows("sessions", id=f"eq.{session_id}", status="eq.starting")
        if not rows:
            return
        session = rows[0]
        tier = self.catalog.tiers[session["tier"]]
        region = session["region"] if self.config.pin_regions and session["region"] != "auto" else None
        try:
            sandbox_id = self.launcher.start(
                session, tier, region, own_copy=self.own_copy(session), clone=self.clone_for(session),
                env=self.relay_environment(session) or None,
            )
        except Exception as error:
            self.store.rpc("moody_end_session", p_session=session_id, p_reason=f"start failed: {error}"[:300], p_failed=True)
            return
        started = self.store.rpc("moody_session_started", p_session=session_id, p_sandbox_id=sandbox_id)
        if not started or not started.get("id"):
            # Stopped while it was starting: nothing may be left running for it
            self.launcher.stop(sandbox_id)

    def relay_connectors(self) -> dict[str, relay.Connector]:
        """The connectors this deployment holds a key for, by name (`relay.active`)."""
        return relay.active(lambda key: str(getattr(self.config, key, "") or ""))

    def connector_relay(self) -> relay.Relay:
        """The relay's way out, made at its first use with every active connector's credential."""
        if self.relayer is None:
            self.relayer = relay.Relay({
                name: str(getattr(self.config, connector.key, "") or "") for name, connector in self.relay_connectors().items()
            })
        return self.relayer

    def fal(self) -> Fal | None:
        """fal's client, made at its first use where the deployment has fal's key, its prices kept in the database (`StorePrices`)."""
        if self.fal_client is None and self.config.fal_key:
            self.fal_client = Fal(self.config.fal_key, book=StorePrices(self.store))
        return self.fal_client

    def relay_environment(self, session: dict[str, Any]) -> dict[str, str]:
        """What a machine is started with so its programs reach the connected services through the relay."""
        return relay.environment(self.config.api_url, self.config.secret_key, session["id"], self.relay_connectors())

    def relay_admit(
        self, connector: str, path: str, method: str, query: list[tuple[str, str]], headers: dict[str, str], body: bytes
    ) -> Admitted:
        """Admit a machine's request to a connected service (`connector_admit`), named by its relay token.

        The token comes in `X-Moody-Relay-Token` from the machine's proxy, or
        in the header the service's own client sends its token in (Moody's
        `treg`); the session it was made for has to be running. The host is
        the one the proxy names in `X-Moody-Host`, else the connector's first.

        Raises:
            Refused: 404 for a connector this deployment does not have, 401 for a token of no running machine, and as
                `connector_admit` does.
        """
        given = {name.lower(): value for name, value in headers.items()}
        known = self.relay_connectors().get(connector)
        if known is None:
            raise Refused(404, f"This deployment has no connector named {connector}.")
        token = given.get("x-moody-relay-token") or given.get(known.credential_header.lower(), "")
        session_id = relay.session_of(self.config.secret_key, token)
        rows = self.store.rows("sessions", id=f"eq.{session_id}", status="eq.running") if session_id else []
        if not rows:
            raise Refused(401, "This relay answers the machines Moody runs, while they run.")
        session = rows[0]
        host = given.get("x-moody-host") or known.hosts[0]
        return self.connector_admit(
            session["user_id"], session.get("project_id"), session["id"], connector, host, path, method, query, headers,
            body, asked_usd=given.get(known.cap_header.lower()) if known.cap_header else None,
        )

    def connector_admit(
        self,
        user_id: str,
        project_id: str | None,
        session_id: str | None,
        connector: str,
        host: str,
        path: str,
        method: str,
        query: list[tuple[str, str]],
        headers: dict[str, str],
        body: bytes,
        asked_usd: str | float | None = None,
        most_usd: float = relay.CALL_USD,
        cloning: bool = False,
    ) -> Admitted:
        """Check one request to a connected service against the relay's rules, count it, and make what goes out.

        The same rules hold for a machine's request (`session_id` its session)
        and the agent's own (`session_id` None): the connector is active, the
        host is one of its own, the path is one it passes, the body is within
        its limit, a made thing the request names is the account's to use, and
        the call fits the machine's limits and the account's daily ones, which
        `moody_connector_reserve` counts it against. A request that makes a
        voice from recordings of a person (`relay.cloning`) passes only from
        `voice_clone` (`cloning`), which holds them to the person's own voice. A service that takes a
        ceiling is sent the least of what was asked, `most_usd` (what one
        call from a machine may spend, or the most the agent's own call
        says), and what the limits leave. treg's `home` is answered here.

        Raises:
            Refused: 404 for a connector this deployment does not have, or a made thing another account owns; 403 for
                a host, a path, or a query parameter (`Connector.refused_query`) it does not pass, a voice made from
                recordings anywhere but `voice_clone`, or a change to a made thing this account did not make; 400 for a
                body the relay must read and cannot; 413 for a body over its limit; 402 once the limits are reached, and
                for a call on Moody's credential at a balance of nothing (`OUT_OF_CREDITS_CALL`).
        """
        target = self.relay_connectors().get(connector)
        if target is None:
            raise Refused(404, f"This deployment has no connector named {connector}.")
        host = host.lower()
        parts = relay.segments(path)
        if host not in target.hosts or parts is None:
            raise Refused(403, f"{target.title} is reached at {', '.join(target.hosts)}, by a plain path.")
        method = method.upper()
        which = target.route(method, host, parts)
        if which is None:
            raise Refused(403, f"Moody passes {target.title}'s {target.passes}; not {method} {host}/{'/'.join(parts)}.")
        unpassed = sorted({name.lower() for name, _ in query} & set(target.refused_query))
        if unpassed:
            raise Refused(403, f"Moody does not pass {target.title}'s {', '.join(unpassed)}: fetch the result through Moody instead.")
        joined = "/".join(parts)
        admitted = Admitted(target, host, joined, method, which, user_id, project_id, session_id)
        if which.kind == "home":
            totals = self.store.rpc("moody_connector_totals", p_user=user_id, p_connector=connector, p_session=session_id)
            admitted.answer = (200, {"content-type": "application/json"}, json.dumps(relay.treg_home(totals or {}, target)).encode())
            return admitted
        if len(body) > relay.BODY_MOST_BYTES:
            raise Refused(413, f"A relayed request carries at most {relay.BODY_MOST_BYTES // (1024 * 1024)} MB.")
        if relay.cloning(target, method, joined) and not cloning:
            raise Refused(403, CLONING_ELSEWHERE)
        self.connector_names_owned(target, user_id, method, joined, query, headers, body)
        if not which.credential:
            # Read without Moody's credential (treg's catalog), so it costs Moody nothing and counts against no limit
            admitted.outgoing = relay.Outgoing(
                method, relay.target(host, parts), list(query), relay.outgoing_headers(headers, target, "", None, ""), body,
            )
            return admitted
        if self.balance(user_id) <= 0:
            raise Refused(402, OUT_OF_CREDITS_CALL)
        if project_id and (method != "GET" or target.cap_header):
            room = self.growth_room(project_id)
            if room is not None and session_id:
                raise Refused(403, RUN_MACHINE_CALL)
            if room is not None:
                most_usd = min(most_usd, room / self.price(spending_item(target.name, joined), 1.0))
        micro = 1_000_000
        totals = self.store.rpc(
            "moody_connector_reserve",
            p_user=user_id,
            p_connector=connector,
            p_session=session_id,
            p_calls_most=target.calls_most,
            p_spend_most_micro=round(target.spend_most_usd * micro) if target.spend_most_usd is not None else None,
            p_day_calls_most=target.day_calls_most,
            p_day_spend_most_micro=round(target.day_spend_most_usd * micro) if target.day_spend_most_usd is not None else None,
        ) or {}
        if not totals.get("allowed"):
            raise Refused(402, self.connector_limit_said(target, session_id, totals))
        max_usd = None
        if target.cap_header:
            left = min(
                (target.spend_most_usd - int(totals.get("spend_micro") or 0) / micro) if session_id and target.spend_most_usd is not None else math.inf,
                (target.day_spend_most_usd - int(totals.get("day_spend_micro") or 0) / micro) if target.day_spend_most_usd is not None else math.inf,
            )
            max_usd = relay.max_cost(asked_usd, left, most_usd)
            if max_usd < 0.001:
                raise Refused(402, self.connector_limit_said(target, session_id, totals))
        credential = self.connector_relay().credentials.get(connector, "")
        # treg refuses a tag with an empty value, so a machine started outside a project names none
        meta = ", ".join(
            f"{name}={value}"
            for name, value in (("user", user_id), ("project", project_id or ""), ("feature", "engine" if session_id else "moody"))
            if value
        )
        admitted.outgoing = relay.Outgoing(
            method, relay.target(host, parts), list(query), relay.outgoing_headers(headers, target, credential, max_usd, meta), body,
        )
        admitted.makes = relay.made(target, method, joined)
        admitted.lists = relay.listing(target, method, joined)
        return admitted

    def growth_room(self, project_id: str) -> float | None:
        """The credits a paid call of a project may still cost where a growth run bears on it; nothing where none does.

        A run bears on every call of its project, a machine's and the agent's,
        while it runs, unless a person's own turn is the one under way. A
        machine's paid call is then refused altogether (`connector_admit`):
        what a run may ask of an outside service is judged where its agent
        asks (`agent.RUN_TOOLS`), which a program on a machine goes around.
        What a run may still cost here is what the week's cap has left after
        what was charged; a call that takes a ceiling is sent no more.

        Raises:
            Refused: 403 where `growth_allows` says the run may not spend.
        """
        try:
            runs = self.store.rows("growth_runs", project_id=f"eq.{project_id}", status="eq.running")
        except httpx.HTTPStatusError as error:
            if missing_in_database(error):
                return None
            raise
        if not runs or not runs[0].get("turn_id"):
            return None
        turn_id = runs[0]["turn_id"]
        project = self.store.rows("projects", id=f"eq.{project_id}")
        if project and project[0].get("turn_id") != turn_id and self.turn_running(project[0]):
            return None
        allowed, why = self.growth_allows(project_id, turn_id, "video")
        if not allowed:
            raise Refused(403, f"A growth run may not spend this: {why}")
        plan = self.growth_plan_row(project_id)
        charged = sum(float(one["week"]) for one in self.growth_week(project_id))
        return max(float(plan["credits_per_week"]) - charged, 0.0) if plan else 0.0

    def connector_names_owned(
        self,
        target: relay.Connector,
        user_id: str,
        method: str,
        path: str,
        query: list[tuple[str, str]],
        headers: dict[str, str],
        body: bytes,
    ) -> None:
        """Refuse a request that names a made thing another account owns, or changes one this account did not make.

        This is the relay's rule of what people make (`relay.Owned`), held
        wherever a request to a service is made: a machine's and the agent's
        own through the relay (`connector_admit`), and the agent's `treg_call`,
        which reaches treg with its own client (`Agent.tool_treg_call`).

        Raises:
            Refused: 400 for a body the relay must read and cannot; 404 for a made thing another account owns, told
                as if it did not exist; 403 for a change to a made thing this account did not make.
        """
        try:
            names = relay.named(target, method, path, query, headers, body)
        except ValueError as unreadable:
            raise Refused(400, str(unreadable)) from unreadable
        if not names:
            return
        owners = {
            row["resource_id"]: row["user_id"]
            for row in self.store.rpc("moody_connector_owners", p_connector=target.name, p_resources=sorted({one for _, one, _ in names})) or []
        }
        for owned, one, own_only in names:
            owner = owners.get(one)
            if owner is not None and owner != user_id:
                raise Refused(404, f"{target.title} has no {owned.kind} {one} for this account.")
            if own_only and owner != user_id:
                raise Refused(403, f"Only a {owned.kind} this account made through Moody can be changed or deleted.")

    def connector_answer_owned(
        self, target: relay.Connector, method: str, path: str, answer: Any, user_id: str, project_id: str | None
    ) -> Any:
        """Record what an answer made under the account that asked, and leave other accounts' things out of a list.

        The other half of `connector_names_owned`: a request that makes a
        durable thing (`relay.made`) has the id its answer names recorded as
        this account's (`moody_connector_own`), and one that lists them
        (`relay.listing`) comes back without the ones other accounts made.
        `answer` is the answer's JSON, given back as the caller gets it.
        """
        makes = relay.made(target, method, path)
        if makes is not None:
            one = relay.dig(answer, makes.id_field)
            if isinstance(one, str) and one:
                self.store.rpc(
                    "moody_connector_own", p_connector=target.name, p_resource=one, p_user=user_id, p_project=project_id,
                    p_kind=makes.kind,
                )
        lists = relay.listing(target, method, path)
        if lists is None:
            return answer
        owned, where = lists
        items = relay.dig(answer, where)
        ids = sorted({str(item.get(owned.id_field)) for item in items if isinstance(item, dict)}) if isinstance(items, list) else []
        rows = self.store.rpc("moody_connector_owners", p_connector=target.name, p_resources=ids) if ids else []
        others = {row["resource_id"] for row in rows or [] if row["user_id"] != user_id}
        return relay.without(answer, where, owned.id_field, others) if others else answer

    @staticmethod
    def connector_limit_said(target: relay.Connector, session_id: str | None, totals: dict[str, Any]) -> str:
        """Why a call over a connector's limits was refused, and what to do instead."""
        day_spent = int(totals.get("day_spend_micro") or 0) / 1_000_000
        if target.day_spend_most_usd is not None and day_spent >= target.day_spend_most_usd - 0.001 or int(
            totals.get("day_calls") or 0
        ) >= target.day_calls_most:
            return (
                f"This account has used today's allowance on {target.title} through Moody ({target.day_calls_most} calls"
                + (f", ${target.day_spend_most_usd:.2f}" if target.day_spend_most_usd is not None else "")
                + "); it renews at midnight UTC."
            )
        if session_id:
            return (
                f"This machine has used what its calls to {target.title} may ({target.calls_most} calls"
                + (f", ${target.spend_most_usd:.2f}" if target.spend_most_usd is not None else "")
                + "); Moody's agent makes further calls, asking the person first."
            )
        return f"{target.title} cannot take more calls for this account now."

    def connector_settle(
        self, admitted: Admitted, status: int, headers: httpx.Headers | dict[str, str], content: bytes | None
    ) -> tuple[int, dict[str, str], bytes | None]:
        """Settle a relayed answer: count what it cost, record what it made, and give it back as the caller gets it.

        `content` is the answer read whole, or None for one streamed on; only
        a read answer has its made things recorded, its list filtered, or a
        refusal about Moody's own account told in other words.

        A request submitted to a service's queue is recorded with the
        endpoint it runs (`relayed_submit`), and a call the service says cost
        something (`relayed_cost`) is counted against the relay's limits and
        charged to the account, unless the ledger already holds its
        reference: a result fetched again names the same call, which is
        counted and charged once. A charge that fails is logged and the
        answer goes back all the same: the call is made, and its reference
        keeps a later charge of it from being taken twice.
        """
        target = admitted.connector
        lowered = {name.lower(): value for name, value in headers.items()}
        self.relayed_submit(admitted, status, lowered)
        cost = self.relayed_cost(admitted, lowered)
        if cost is not None and not self.store.rows("credit_ledger", reference=f"eq.{cost[2]}", select="reference"):
            cost_usd, item, reference = cost
            self.store.rpc(
                "moody_connector_spent", p_user=admitted.user_id, p_connector=target.name, p_session=admitted.session_id,
                p_micro=round(cost_usd * 1_000_000),
            )
            try:
                self.charge(admitted.user_id, item, cost_usd, project_id=admitted.project_id, reference=reference)
            except Exception:
                # The call is made and answered; the operator settles the charge by its reference
                log.warning("a charge of %s for %s failed (%s)", admitted.user_id, reference, target.name, exc_info=True)
        kept = relay.answered_headers(headers)
        if content is None:
            return status, kept, None
        if relay.about_the_account(status, content):
            return status, {"content-type": "application/json"}, relay.account_refusal(target)
        if status >= 300 or not (admitted.makes or admitted.lists):
            return status, kept, content
        try:
            answer = json.loads(content)
        except ValueError:
            return status, kept, content
        settled = self.connector_answer_owned(target, admitted.method, admitted.path, answer, admitted.user_id, admitted.project_id)
        if admitted.lists is not None:
            content = json.dumps(settled).encode()
        return status, kept, content

    def relayed_cost(self, admitted: Admitted, lowered: dict[str, str]) -> tuple[float, str, str] | None:
        """What a relayed answer says its call cost Moody, in dollars, with the item and the reference it is charged under.

        A service says it in one of two ways, which its connector names. In
        millionths of a dollar (`Connector.cost_header`, treg), charged under
        what the connector and the path name (`spending_item`: a treg tool's
        id names its model), once per `Admitted.reference`, else per the
        service's id of the call (`Connector.call_header`). Or in the units it
        billed (`Connector.units_header`, fal), each at fal's price of the
        endpoint the request ran (`Fal.prices`), charged under what the
        endpoint makes (`fal_endpoint_item`), once per the service's id of the
        request, which a result fetched again names again. That endpoint is
        the one the request was submitted to where its submit was recorded
        (`relayed_submit`), else the one its path names
        (`Connector.priced_endpoint`): fal's result address leaves out an
        endpoint's subpath. Billed units with no price to be had are logged at
        WARNING, with the account, the endpoint, the request, and the units,
        for the operator to settle, and the answer goes back uncharged: it is
        spent either way. Nothing for an answer that says no cost. A service's
        id of a call is used only where it has the shape `relay.CALL_ID`
        holds it to, since it comes from an answer's header.
        """
        target = admitted.connector
        said = lowered.get(target.call_header, "") if target.call_header else ""
        called = said if relay.CALL_ID.match(said) else ""
        micro = lowered.get(target.cost_header, "") if target.cost_header else ""
        if micro.lstrip("-").isdigit() and int(micro) > 0:
            reference = admitted.reference or f"relay:{target.name}:{called or uuid.uuid4().hex}"
            return int(micro) / 1_000_000, spending_item(target.name, admitted.path), reference
        units = billed_units(lowered.get(target.units_header)) if target.units_header else None
        if not units:
            return None
        endpoint = self.submitted_to(target, called) if called else None
        if endpoint is None and target.priced_endpoint is not None:
            endpoint = target.priced_endpoint(admitted.host, admitted.path.split("/"))
        fal = self.fal()
        price = fal.price(endpoint) if fal is not None and endpoint is not None else None
        if price is None:
            log.warning(
                "a relayed %s call of %s ran %s (request %s, %g units billed) with no price to charge it at",
                target.name, admitted.user_id, endpoint or admitted.path, called or "unnamed", units,
            )
            return None
        reference = f"relay:{target.name}:{called}" if called else admitted.reference or f"relay:{target.name}:{uuid.uuid4().hex}"
        return round(price.usd * units, 6), fal_endpoint_item(fal, endpoint), reference

    def relayed_submit(self, admitted: Admitted, status: int, lowered: dict[str, str]) -> None:
        """Record a request submitted to a service's queue under its account, with the endpoint it runs.

        An answer to a submit (`Connector.submitted_endpoint`) that names its
        request (`Connector.call_header`, in the shape `relay.CALL_ID` holds
        it to) and bills nothing is kept in the relay's records of what
        accounts made (`moody_connector_own`), the request's id as the
        resource and the endpoint as its kind, so the answer that later bills
        it is priced at that endpoint (`submitted_to`). A record that cannot
        be written is logged at WARNING and the answer goes back all the same:
        the result is then priced by its path.
        """
        target = admitted.connector
        if status >= 300 or target.submitted_endpoint is None or not target.call_header:
            return
        if target.units_header and billed_units(lowered.get(target.units_header)):
            return
        called = lowered.get(target.call_header, "")
        endpoint = target.submitted_endpoint(admitted.method, admitted.host, admitted.path.split("/"))
        if endpoint is None or not relay.CALL_ID.match(called):
            return
        try:
            self.store.rpc(
                "moody_connector_own", p_connector=target.name, p_resource=called, p_user=admitted.user_id,
                p_project=admitted.project_id, p_kind=endpoint,
            )
        except Exception:
            log.warning("the %s request %s of %s to %s could not be recorded", target.name, called, admitted.user_id, endpoint, exc_info=True)

    def submitted_to(self, target: relay.Connector, called: str) -> str | None:
        """The endpoint a request was submitted to, where its submit was recorded (`relayed_submit`), else nothing.

        `called` is a request's id in the shape `relay.CALL_ID` holds it to.
        A read that fails is logged at WARNING and is no record.
        """
        if target.submitted_endpoint is None:
            return None
        try:
            rows = self.store.rows("connector_resources", connector=f"eq.{target.name}", resource_id=f"eq.{called}", select="kind")
        except Exception:
            log.warning("the %s request %s could not be looked up", target.name, called, exc_info=True)
            return None
        return next((str(row["kind"]) for row in rows if row.get("kind")), None)

    def connector_call(self, admitted: Admitted, most_bytes: int) -> tuple[int, dict[str, str], bytes]:
        """Send an admitted call of the agent's own and settle its answer, read whole up to `most_bytes`.

        Raises:
            Refused: 502 where the service did not answer, or answered more than `most_bytes`.
        """
        assert admitted.outgoing is not None
        try:
            response = self.connector_relay().send(admitted.outgoing)
            try:
                chunks, size = [], 0
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > most_bytes:
                        raise Refused(502, f"{admitted.connector.title}'s answer is larger than {most_bytes // (1024 * 1024)} MB.")
                    chunks.append(chunk)
                status, headers = response.status_code, response.headers
            finally:
                response.close()
        except httpx.HTTPError as failed:
            raise Refused(502, f"{admitted.connector.title} did not answer ({type(failed).__name__}).") from failed
        settled_status, kept, content = self.connector_settle(admitted, status, headers, b"".join(chunks))
        return settled_status, kept, content or b""

    def run_stop(self, session_id: str, reason: str) -> None:
        """Stop a running session's Sandbox and close its row."""
        rows = self.store.rows("sessions", id=f"eq.{session_id}", status="eq.running")
        if not rows:
            return
        self.launcher.stop(rows[0]["sandbox_id"])
        self.store.rpc("moody_end_session", p_session=session_id, p_reason=reason, p_failed=False)

    def reconcile(self) -> dict[str, int]:
        """One round of upkeep over every open session; returns what it did, by kind.

        A Sandbox that ended with status 0 ended itself for being unused, and
        one that ended on the signal a stop sends was stopped. One that ended
        with a status of `ENDED_AT_LIMIT` reached its time limit: the machine
        saved its work and ended itself, or Modal's own timeout ended it past
        that, and a machine of the same app, tier, and region starts in the
        same project in its place, which reopens that work (`successor`).
        Anything else is a crash, which is not charged for its last minute.
        A machine that costs nothing a minute is not stopped when its
        account's credits run out (what is left of the week's allowance and
        the extra credits, which `moody_charge_session` returns); every other
        is, the agent's workspace among them. Each pool's queue fills its own free places
        (`moody_claim_queued`). Guest replies past their hour, and their
        admissions past the day they count in, are deleted (`moody_guest_purge`,
        `guest.py`). The voices of accounts deleted since are deleted at their
        service (`forget_orphans`). Scheduled tasks that are due start their
        turns, and runs whose turn ended are closed (`schedule.claim`). Work for people who are away is claimed
        and handed to jobs (`away.claim`), and so are the learning passes over
        what was said since the last (`portrait.claim`). Channels run toward a
        goal have their posts read and their reviews started and closed
        (`growth_reconcile`).
        """
        did = {"ended": 0, "out_of_credits": 0, "failed": 0, "started": 0, "restarted": 0}
        for session in self.store.rows("sessions", status="eq.running"):
            status = self.launcher.state(session["sandbox_id"])
            if status is None:
                left = self.store.rpc("moody_charge_session", p_session=session["id"], p_final=False)
                if left is not None and left <= 0 and session["credits_per_minute"] > 0:
                    self.jobs.stop(session["id"], "out of credits")
                    did["out_of_credits"] += 1
                continue
            reason, crashed = ended_reason(status)
            self.store.rpc("moody_end_session", p_session=session["id"], p_reason=reason, p_failed=crashed)
            did["failed" if crashed else "ended"] += 1
            if reason == TIME_LIMIT and self.successor(session):
                did["restarted"] += 1
        now = datetime.now(timezone.utc)
        for session in self.store.rows("sessions", status="eq.starting"):
            waited = (now - datetime.fromisoformat(session["claimed_at"])).total_seconds()
            if waited > START_LIMIT_SECONDS:
                self.store.rpc("moody_end_session", p_session=session["id"], p_reason="start timed out", p_failed=True)
                did["failed"] += 1
        claimed = self.store.rpc(
            "moody_claim_queued", p_capacity=self.config.capacity, p_workspace_capacity=self.config.workspace_capacity
        )
        for session in claimed or []:
            self.jobs.start(session["id"])
            did["started"] += 1
        did["guest_purged"] = int(self.store.rpc("moody_guest_purge") or 0)
        did["orphans_forgotten"] = self.forget_orphans()
        # Before the visits to people away, since a task is what the person asked for and takes its project's turn
        if claimed := schedule.claim(self):
            did["scheduled"] = claimed
        if claimed := away.claim(self):
            did["away"] = claimed
        if claimed := portrait.claim(self):
            did["learning"] = claimed
        if grown := self.growth_reconcile():
            did["growth"] = sum(grown.values())
        return did

    def forget_orphans(self) -> int:
        """Delete at its service each made thing whose account was deleted, and its record once it is gone; returns how many.

        Deleting an account cascades its ownership records away
        (`connector_resources`), which would leave a voice it cloned at the
        service, in Moody's shared account and owned by nobody, so usable by
        anyone who has its id. The database copies the voices of a profile
        to `connector_orphans` as it goes (migration
        `20261223000000_voices.sql`), whatever deleted the account, where
        they are no account's to use (`moody_connector_owners` names them the
        nil id's), and each round of upkeep deletes them at their service
        (`connector_forget`).
        One the service no longer has is gone all the same; one it refuses,
        or a service that does not answer, is logged at WARNING and asked
        again next round, as is everything of a connector this deployment
        has no key for now. A table that cannot be read (the migration not
        applied yet) is logged and is nothing to do.
        """
        connectors = self.relay_connectors()
        if not connectors:
            return 0
        try:
            rows = self.store.rows("connector_orphans", order="orphaned_at.asc", limit=str(ORPHANS_A_ROUND))
        except Exception:
            log.warning("the made things of deleted accounts could not be read", exc_info=True)
            return 0
        forgotten = 0
        for row in rows:
            target = connectors.get(row["connector"])
            owned = next((one for one in target.owned if one.kind == row["kind"]), None) if target else None
            if target is None or owned is None:
                continue
            try:
                status = self.connector_forget(target, owned, row["resource_id"])
            except httpx.HTTPError:
                log.warning("deleting the %s %s %s did not reach the service", row["connector"], row["kind"], row["resource_id"], exc_info=True)
                continue
            if status >= 300 and status != 404:
                log.warning("deleting the %s %s %s was refused (%s)", row["connector"], row["kind"], row["resource_id"], status)
                continue
            self.store.delete("connector_orphans", connector=f"eq.{row['connector']}", resource_id=f"eq.{row['resource_id']}")
            forgotten += 1
        return forgotten

    def forget_held(self, user: User, row: dict[str, Any]) -> None:
        """Delete what the user made at a connector's service that a library entry holds, then the record of it.

        That is a voice of their own (`voices.py`), whose record names the
        entry it was kept in. Only the user's own records are read, as
        `voice_delete` reads them, and the service is asked first and at any
        balance (`forget_made`), so a voice is never left there with no
        record of whose it is.

        Raises:
            Refused: 503 (`VOICE_NOT_DELETED`) where the service is out of reach or refuses.
        """
        for made in self.store.rows("connector_resources", user_id=f"eq.{user.id}", asset_id=f"eq.{row['id']}"):
            if not self.forget_made(made["connector"], made["kind"], made["resource_id"]):
                raise Refused(503, VOICE_NOT_DELETED)
            self.store.delete(
                "connector_resources", connector=f"eq.{made['connector']}", resource_id=f"eq.{made['resource_id']}",
                user_id=f"eq.{user.id}",
            )

    def forget_made(self, connector: str, kind: str, resource_id: str) -> bool:
        """Delete one made thing at its service with Moody's credential; whether it is gone there (deleted, or no longer there).

        A connector this deployment holds no key for, a kind it has no way of
        deleting, or a service that does not answer leaves it there.
        """
        target = self.relay_connectors().get(connector)
        owned = next((one for one in target.owned if one.kind == kind), None) if target else None
        if target is None or owned is None:
            return False
        try:
            status = self.connector_forget(target, owned, resource_id)
        except httpx.HTTPError:
            return False
        return status < 300 or status == 404

    def connector_forget(self, target: relay.Connector, owned: relay.Owned, resource_id: str) -> int:
        """Delete one made thing at its service with Moody's credential, and return the status the service answered.

        The request is the one its kind names (`relay.Owned.forget`). It is
        not admitted as a call (`connector_admit`) because the caller has
        held the rules already: only its maker deletes one, and that holds
        at any balance and counts against no limit, since deleting a
        person's voice is never something their credits decide; and an
        account deleted has no one to admit.

        Raises:
            httpx.HTTPError: the service did not answer.
            ValueError: a kind the connector has no way of deleting.
        """
        if owned.forget is None:
            raise ValueError(f"{target.title} has no way of deleting a {owned.kind}")
        method, parts, query = owned.forget(resource_id)
        credential = self.connector_relay().credentials.get(target.name, "")
        headers = relay.outgoing_headers({}, target, credential, FORGET_USD if target.cap_header else None, "feature=moody")
        response = self.connector_relay().send(relay.Outgoing(method, relay.target(target.hosts[0], parts), query, headers))
        try:
            response.read()
        finally:
            response.close()
        return response.status_code
