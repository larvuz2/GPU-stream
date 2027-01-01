# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's two front doors over one service: the JSON API the site calls, and the MCP endpoint an agent calls.

Both take a bearer credential and answer for the user it names
(`Sessions.authenticate`): the site sends the Supabase access token of whoever
is signed in, an agent sends an API key that user made. Neither route holds a
rule of its own; `service.py` decides, and a refusal there becomes
`{"detail": ..., "error": ...}` (the same text under both names: `detail` is
the Studio contract's, `error` what the first pages read) with its status
here, or the text of a failed tool call.

The Studio's routes (`moody/STUDIO.md`, its contract) are projects, their
library, the ready-made catalog and a piece of it added to a project
(`catalog.py`), their engines, their event log and agent (a message, which may lock
in an interactive card and attach files the page first keeps in the library
through the attachments route; the answer to an approval the agent waits on;
and what the project's agent can use: its connectors, subagents, and skills), the
page's side of an engine that runs in the person's browser (what it is, the
requests of the agent it claims and answers, and its files), a Three.js
game's manifest and its link, an Unreal project's web build (what it last
published, and a publish to start) and its Unreal Editor (opened and closed by
handing the project between machines), the GitHub connection, the Epic connection, the person's agreement to Epic's
license for Unreal Engine (recorded only by their own request: no tool of the
agent's reaches it), the person's own Anthropic key, the
account's secrets (names listed, values set and deleted, never read back), the account's memory (its switch, its preferences, its notes, and its skills, each read, written, and deleted by the person, and exported whole), and the loops and models a person may run their agent on. Billing is a plan's checkout
or a top-up's, a plan's change and the customer portal (both pages of Stripe's
portal), and the sync the page calls on its way back from Stripe
(`Sessions.checkout`, `change_plan`, `portal`, `sync`). Some routes take no
credential. GitHub's callbacks, one for the GitHub App and one for the Epic
OAuth App, are reached by a browser's redirect, and their signed `state` names
the user instead (`Sessions.github_callback`, `Sessions.epic_callback`), and
Stripe's webhook is admitted by Stripe's signature (`Sessions.stripe_event`).
Two serve whoever holds a link a person made, signed in or not, and read one
project's content through it: a shared game (`GET /v1/play/{share}`,
`Sessions.played`) and a public page (`GET /v1/page/{share}`,
`Sessions.public_page`). Only the project's owner makes or ends either link.

Two more take no credential and serve a visitor who has no account: a
signed-out visitor's first reply (`POST /v1/guest/replies`, streamed as
newline-delimited JSON) and its reading by the secret the visitor's page holds
(`GET /v1/guest/replies/{id}`, the secret in `X-Moody-Guest`). `guest.py`
holds their rules: a Turnstile token, caps per
network and on the day's spend, one short reply with no tools. A new account
claims the reply into its first project (`POST /v1/projects` with `guest`).
Every route reads the client's address once, as `guest.client_address` says,
for the caps and for the network a new account's free credits count under
(`User.address`).

The API is open to any origin. It answers only to a bearer credential, which a
browser never attaches by itself, so another site's page gains nothing by
calling it, and the site's own origin need not be known in advance.

The operator's admin page reads eleven routes of its own, `GET /v1/admin/overview`,
`users`, `turns`, `first-minutes` (how long people waited for the first words
and the first real thing of a project), `sessions`, `pricing`, `models`, `users/{user_id}/grants`,
`approaches` (every way Moody makes video and music, and the models on offer;
nothing of a user), `agent` (the tools, skills, subagents, and ways the agent
has, how often each was used, and the operator's settings of them), and
`agent/history` (those settings' versions). It tries a request on settings not
saved yet with `POST /v1/admin/agent/preview` and `POST /v1/admin/agent/ask`,
which run no tool (`workings.py`). It writes four, `PUT /v1/admin/agent`, a new
version of those settings, `PUT /v1/admin/pricing/{item}`, an item's margin, `PUT
/v1/admin/models/{role}`, the default or builder model, and `POST
/v1/admin/users/{user_id}/credits`, credits granted to an account by hand.
The offers have routes of their own beside them: `GET /v1/admin/offers`, the
plans with their versions and subscribers, the promotions, the perks, and
what each brought in over a period; the writes of plans and their versions
(`/v1/admin/plans`, append-only: a version's money is never edited), of
promotions and perks (`/v1/admin/promotions`, `/v1/admin/perks`, each ended
early with `/end`), of the showcase (`PUT /v1/admin/offers/settings`), and
`POST /v1/admin/offers/stripe`, which makes in Stripe everything on sale and
reports each object. `offers.py` bounds every write before anything is
written, and each clears this container's offers (`Sessions.forget_offers`).
They take no user's credential
but the deployment's admin password, in a header of their own
(`X-Moody-Admin`). They are declared only where the deployment sets that
password, and answer 404 as any unknown path does otherwise; whatever they
answer, a refusal included, is marked never to be stored (`uncached`).
`admin.py` holds their rules and computes what they answer. They are declared
before the MCP endpoint is mounted at the root, which would otherwise take
their paths.

The MCP endpoint is stateless streamable HTTP at `/mcp`: every call carries its
key, so any container can answer any call and nothing is held between them. Its
tools are the service's verbs, plus the two an agent needs to work in a
session it cannot see: running Python in the session's Blender, and a
screenshot of the result.
"""

from contextlib import asynccontextmanager
from functools import cache
from datetime import datetime
from typing import TYPE_CHECKING, Annotated, Any, Callable, Literal

import anyio
import httpx
from fastapi import Depends, FastAPI, File, Header, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from mcp.server.mcpserver import Context, Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, ConfigDict, Field
from starlette.background import BackgroundTask

from admin import DEFAULT_PERIOD, TURN_ROWS, Gate, Reports
import approaches
import billing
import genui
import offers
import relay
import schedule
from catalog import ID_CHARACTERS, QUERY_CHARACTERS
from catalog import LISTED as CATALOG_LISTED
from catalog import MOST as CATALOG_MOST
from correcting import comment_on
from definitions import AgentSpec, Skill, account_skills, agents_directory, agents_for, deployed_skills, operators, read_agents, skills_for
from guest import PROMPT_CHARACTERS, Guests, Turnstile, client_address
from launcher import origin
from models import Model
from providers import Provider
from sketching import Sketches
from service import MEDIA_LIMIT_BYTES, Catalog, Config, Refused, Sessions, User, is_id, moody_capabilities
from service_payments import MISSING
from turn import PRIORITIES

if TYPE_CHECKING:
    from workings import Workings

START_WAIT_SECONDS = 150
# The longest address a person pastes back from signing in with ChatGPT: OpenAI's loopback return, with its code
PASTED_CHARACTERS = 4096
# The routes of the operator's admin page, whose answers show other people's data and are never stored
ADMIN_PATH = "/v1/admin/"
# What a shared link's answer is sent under: its file links are signed for this reading, so no browser or cache stores
# it, no search engine indexes it, and no address of the page asking is passed on
SHARED_HEADERS = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer"}


class NewSession(BaseModel):
    """What `POST /v1/sessions` takes."""

    app: str
    tier: str
    region: str = "auto"


class LinkChoice(BaseModel):
    """What `POST /v1/sessions/{sid}/link` takes, all of it optional: the picture to open, its desktop by default."""

    stream: str | None = None


class NewTask(BaseModel):
    """What `POST /v1/projects/{project_id}/schedule` takes: what to do, and one time or how often (`schedule.create`)."""

    title: str | None = None
    instructions: str | None = None
    run_at: str | None = None
    repeats: dict[str, Any] | None = None
    timezone: str | None = None
    may_post: list[str] | None = None
    may_make_video: bool = False


class TaskChanges(BaseModel):
    """What `PATCH /v1/schedule/{id}` takes: any of a new task's fields, and whether it is active or paused."""

    title: str | None = None
    instructions: str | None = None
    run_at: str | None = None
    repeats: dict[str, Any] | None = None
    timezone: str | None = None
    may_post: list[str] | None = None
    may_make_video: bool | None = None
    status: str | None = None


class Presence(BaseModel):
    """What `POST /v1/projects/{project_id}/seen` takes, optional: the browser's IANA time zone."""

    timezone: str | None = None


class NewKey(BaseModel):
    """What `POST /v1/api-keys` takes."""

    name: str = ""


class Checkout(BaseModel):
    """What `POST /v1/billing/checkout` takes: a plan to subscribe to, or a top-up's pack, and never both.

    A plan's checkout names its interval, and the version and promotion the
    page showed: a version left out is the current one, and a promotion left
    out is whatever applies, while an explicit `null` says the page showed
    none (`Sessions.checkout`).
    """

    plan: str | None = None
    pack: str | None = None
    interval: Literal["month", "year"] = "month"
    version: int | None = None
    promotion: str | None = None


class PlanChange(BaseModel):
    """What `POST /v1/billing/change` takes: the plan and interval to switch to."""

    plan: str
    interval: Literal["month", "year"] = "month"


class Strict(BaseModel):
    """An admin body: a field it does not name is refused, so a typo never passes as a value left out."""

    model_config = ConfigDict(extra="forbid")


class NewPlan(Strict):
    """What `POST /v1/admin/plans` takes: the plan and the money of its version 1 (`offers.create_plan`)."""

    id: str
    name: str
    blurb: str = ""
    featured: bool = False
    sort: int = 0
    monthly_cents: int
    annual_cents: int | None = None
    # Credits a week, the allowance the version's subscribers spend before their extra credits
    week_credits: int
    accept_below_cost: bool = False


class PlanEdit(Strict):
    """What `PATCH /v1/admin/plans/{id}` takes: the plan's face, never its money (`offers.update_plan`)."""

    name: str | None = None
    blurb: str | None = None
    featured: bool | None = None
    sort: int | None = None
    on_sale: bool | None = None


class NewVersion(Strict):
    """What `POST /v1/admin/plans/{id}/versions` takes: the next version's money, effective now or later."""

    monthly_cents: int
    annual_cents: int | None = None
    # Credits a week, the allowance the version's subscribers spend before their extra credits
    week_credits: int
    effective_at: str | None = None
    accept_below_cost: bool = False


class AnnualPrice(Strict):
    """What `PUT /v1/admin/plans/{id}/versions/{version}/annual` takes: a version's annual price, set once."""

    annual_cents: int
    accept_below_cost: bool = False


class NewPromotion(Strict):
    """What `POST /v1/admin/promotions` takes (`offers.create_promotion`): a percent off, or a monthly price on each plan.

    Exactly one of `percent_off` and `prices` is given; `prices` is checked
    there, so a value that is not whole cents is the rules' 400, not a 422.
    """

    name: str
    headline: str
    percent_off: float | None = None
    prices: dict[str, Any] | None = None
    intervals: list[str]
    months: int | None = None
    plan_ids: list[str] | None = None
    new_subscribers_only: bool = False
    max_redemptions: int | None = None
    starts_at: str
    ends_at: str
    accept_below_cost: bool = False


class PromotionEdit(Strict):
    """What `PATCH /v1/admin/promotions/{id}` takes: its names and its window, never its money."""

    name: str | None = None
    headline: str | None = None
    starts_at: str | None = None
    ends_at: str | None = None


class NewPerk(Strict):
    """What `POST /v1/admin/perks` takes (`offers.create_perk`)."""

    name: str
    headline: str
    model: str
    plan_ids: list[str]
    new_subscribers_only: bool = False
    days: int
    day_cap: float
    period_cap: float
    starts_at: str
    ends_at: str


class PerkEdit(Strict):
    """What `PATCH /v1/admin/perks/{id}` takes: its names and its claim window."""

    name: str | None = None
    headline: str | None = None
    starts_at: str | None = None
    ends_at: str | None = None


class OfferSettings(Strict):
    """What `PUT /v1/admin/offers/settings` takes: the showcase models and the pricing page's default interval."""

    showcase: list[str]
    default_interval: str


class BillingSync(BaseModel):
    """What `POST /v1/billing/sync` takes: the checkout the page came back from, where it came back from one."""

    session_id: str | None = None


class Margin(BaseModel):
    """What `PUT /v1/admin/pricing/{item}` takes: the item's percent, from 0 to 100."""

    percent: float


class ModelChoice(BaseModel):
    """What `PUT /v1/admin/models/{role}` takes: a Claude model's id, or empty to leave the role to the configuration."""

    model: str = Field(max_length=80)


class ControlsDraft(BaseModel):
    """What the agent tab sends of the operator's settings: the whole document, saved or not (`controls.py`)."""

    controls: dict[str, Any]


class ControlsChange(ControlsDraft):
    """What `PUT /v1/admin/agent` takes: the document, a note of what changed, and the version it was changed from."""

    note: str = Field(default="", max_length=200)
    after: int | None = None


class TriedRequest(ControlsDraft):
    """What the two `POST /v1/admin/agent/...` take: a person's words, the kind of project, and the settings to try them on."""

    text: str = Field(max_length=4000)
    discipline: str = Field(max_length=80)


class Grant(BaseModel):
    """What `POST /v1/admin/users/{user_id}/credits` takes: the credits, and the reference the page made for the attempt."""

    credits: float
    reference: str


class GuestClaim(BaseModel):
    """A guest reply a new project starts from: its id, and the secret the visitor's page was given with it."""

    id: str
    secret: str


class NewProject(BaseModel):
    """What `POST /v1/projects` takes; with `github_repo`, the project starts linked to it.

    Every field may be left out: a project made with no name and no
    discipline is named, and given its discipline and kind, from its first
    message (`Sessions.create_project`). With `guest`, it starts from the
    first reply the person was given before they signed in. `style` is the id
    of the video style chosen on the landing page (`styles.py`), kept as the
    project's `video_style`; with `guest` and no `style`, the reply's own.
    """

    name: str = ""
    discipline: str = ""
    format: str = ""
    github_repo: str | None = None
    github_branch: str | None = None
    guest: GuestClaim | None = None
    style: str = ""


class GuestPrompt(BaseModel):
    """What `POST /v1/guest/replies` takes: the visitor's prompt, the discipline, kind, and video style they started from, and Turnstile's token."""

    prompt: str
    discipline: str = ""
    format: str = ""
    style: str = ""
    captcha: str


class ProjectChanges(BaseModel):
    """What `PATCH /v1/projects/{pid}` takes; a field left out is left as it is."""

    name: str | None = None
    pinned: bool | None = None
    library_sections: list[str] | None = None
    permissions: dict[str, Any] | None = None
    # Whether the project's turns use the account's memory
    memory: bool | None = None


class NewEngine(BaseModel):
    """What `POST /v1/projects/{pid}/engines` takes."""

    app: str
    tier: str = "cpu"
    region: str = "auto"


class EditorTier(BaseModel):
    """What `POST /v1/projects/{pid}/unreal/editor` takes: the tier with a GPU the Unreal Editor opens on, the cheapest where left out."""

    tier: str | None = None


class Account(BaseModel):
    """What `PATCH /v1/me` takes: the limits of one turn, the name, and the settings to change.

    What is left out is left as it is, which `model_fields_set` tells from
    what is sent as `null`: a limit or a setting put back on its default, a
    name cleared. What each may be is the service's to say
    (`Sessions.change_me`), so that a value it refuses is refused in its
    words.
    """

    turn_budget_usd: Any = None
    turn_limit: Any = None
    name: Any = None
    settings: Any = None


class OwnKey(BaseModel):
    """What `PUT /v1/me/anthropic-key` takes: the person's own Anthropic API key, which no answer ever repeats."""

    key: Any = None


class PlanReturn(BaseModel):
    """What `POST /v1/me/chatgpt/callback` takes: the address the person's browser landed on after signing in with ChatGPT.

    It carries a single-use code and is never repeated in an answer.
    """

    url: str = Field(max_length=PASTED_CHARACTERS)


class LicenseAcceptance(BaseModel):
    """What `POST /v1/me/licenses/unreal` takes: the version of Epic's license the person read and agreed to."""

    version: str


class SignupSource(BaseModel):
    """What `POST /v1/me/source` takes: where the person's browser first arrived from, and how they say they found Moody.

    Every field may be left out. `arrival` is the browser's first landing
    (`referrer`, `utm_source`, `utm_medium`, `utm_campaign`, `ref`,
    `landing`, `at`), `answer` one of the catalog's `signup_sources` ids with
    an optional `detail`, and `skipped` true where the person skipped the
    question. The service checks and cleans each (`Sessions.record_source`),
    so a value it refuses is refused in its words.
    """

    arrival: Any = None
    answer: Any = None
    detail: Any = None
    skipped: Any = None


class MemorySettings(BaseModel):
    """What `PUT /v1/memory/settings` takes: the account's memory switch and its preferences, either left out as it is.

    Each is checked by the service (`Sessions.set_memory_settings`), so a
    value it refuses is refused in its words.
    """

    on: Any = None
    preferences: Any = None


class MemoryNote(BaseModel):
    """What `POST /v1/memory/items` takes, and `PATCH /v1/memory/items/{id}`, where either left out is kept.

    `origin` is `agent` where the person accepts a note the agent proposed,
    and left out for one they write; `project_id` is the project it was
    proposed in, recorded only for a note the agent proposed and only where
    the project is the account's. A patch reads neither: a note keeps its
    origin and its project.
    """

    kind: Any = None
    text: Any = None
    origin: Any = None
    project_id: Any = None


class MemoryComment(BaseModel):
    """What `POST /v1/memory/items/{id}/comment` takes: what the person says of the note, in their words."""

    comment: Any = None


class AccountSkill(BaseModel):
    """What `PUT /v1/memory/skills/{name}` takes: the skill's description and body, whether it is offered, and its origin.

    `origin` is `agent` where the person accepts a skill the agent proposed,
    and left out for one they write.
    """

    description: Any = None
    body: Any = None
    enabled: Any = None
    origin: Any = None


class SecretValue(BaseModel):
    """What `PUT /v1/secrets/{name}` takes: the secret's value, which no answer ever repeats."""

    value: str


class Message(BaseModel):
    """What `POST /v1/projects/{pid}/messages` takes: the person's words, the card they lock in, and what they attach.

    `priority` is how soon a message sent while a turn runs is read
    (`turn.PRIORITIES`). `attachments` are the IDs of the library entries the
    message attaches, each one made of a file by
    `POST /v1/projects/{pid}/attachments`. `screen` is where on a Cut Room
    edit's timeline the person was looking as they wrote, `{timeline, at,
    shot}` (`timeline.screen_of`).
    """

    text: str = ""
    ui: dict[str, Any] | None = None
    priority: str = PRIORITIES[0]
    attachments: list[str] | None = None
    screen: dict[str, Any] | None = None


class Approval(BaseModel):
    """What `POST /v1/projects/{pid}/approvals/{aid}` takes: `once`, `always`, or `deny`."""

    decision: str


class TakePreview(BaseModel):
    """What `POST /v1/projects/{pid}/takes/preview` takes: the take card's id and one of its takes as the person is editing it."""

    ui_id: str
    take: dict[str, Any]


class BrowserState(BaseModel):
    """What `POST /v1/projects/{pid}/browser/state` takes: what the page's engine of an app is, and why where it failed."""

    app: str
    state: str
    error: str | None = None


class BrowserClaim(BaseModel):
    """What `POST /v1/projects/{pid}/browser/requests/{request}/claim` takes: the name the claiming page gives itself."""

    client: str


class BrowserResult(BaseModel):
    """What `POST /v1/projects/{pid}/browser/requests/{request}/result` takes: the claiming page's answer.

    `result` is whatever JSON the operation answers with, `error` why it
    failed, and `files` the names of the files the page uploaded for it.
    """

    client: str
    ok: bool
    result: Any = None
    error: str | None = None
    files: list[str] | None = None


class NewAsset(BaseModel):
    """What `POST /v1/projects/{pid}/library` takes."""

    section: str
    name: str
    tag: str | None = None
    description: str = ""
    metadata: dict[str, Any] = {}


class CatalogAdd(BaseModel):
    """What `POST /v1/projects/{pid}/catalog` takes: the piece's id, and whether to put it in the project's game too."""

    id: str
    place: bool = False


class HeldLink(BaseModel):
    """What `POST /v1/projects/{pid}/links` and `.../links/picture` take: the link the page holds to a file of the project."""

    url: str


class AssetChanges(BaseModel):
    """What `PATCH /v1/projects/{pid}/library/{aid}` takes; only the fields sent change, and a blank tag clears it.

    `status` sets whether the project is built from the entry (`approval.STATUSES`) inside its metadata.
    """

    section: str | None = None
    name: str | None = None
    tag: str | None = None
    description: str | None = None
    metadata: dict[str, Any] | None = None
    status: str | None = None


class Connect(BaseModel):
    """What the connect and install routes take: the page of the site to come back to."""

    return_to: str


class AdsSync(BaseModel):
    """What syncing a project's ad accounts takes: the ad platform the person just connected, or none for a quiet sync."""

    platform: str | None = None


class AdsPlan(BaseModel):
    """What setting a project's ads plan takes, each field as it was sent: `ads_plan.plan_of` says what is wrong with one."""

    objective: Any = None
    budget: Any = None
    currency: Any = None
    period: Any = None
    kpis: Any = None
    notes: Any = None


class DiscordWebhook(BaseModel):
    """What connecting a Discord channel by a webhook takes: the webhook's address, and a name for it if the person gave one."""

    url: str
    name: str | None = None


class SocialChanges(BaseModel):
    """What renaming a social takes."""

    name: str


class SocialsFromElsewhere(BaseModel):
    """What adding socials the person connected in their other projects takes: the ids those projects list them by."""

    ids: list[str]


class LinkRepo(BaseModel):
    """What `POST /v1/projects/{pid}/github` takes: a repository to add, and, for the main one, the branch an engine clones."""

    repo: str | None = None
    branch: str | None = None


def bearer(authorization: str | None) -> str:
    """The credential of an `Authorization: Bearer` header.

    Raises:
        Refused: 401 where there is none.
    """
    scheme, _, credential = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not credential.strip():
        raise Refused(401, "Sign in to use this.")
    return credential.strip()


def uncached(request: Request, response: JSONResponse) -> JSONResponse:
    """A refusal as it leaves, marked `Cache-Control: no-store` where it answers an admin route.

    An admin route's own answers are marked by the route's dependency; a
    refusal is a response of its own, made by a handler, so it is marked here.
    """
    if request.url.path.startswith(ADMIN_PATH):
        response.headers["Cache-Control"] = "no-store"
    return response


async def body_up_to(request: Request, limit: int) -> bytes:
    """A request's body, read no further than just past `limit` bytes.

    A body sent as it is, with no form around it, is as large as its sender
    makes it, so the reading stops at the first chunk that takes it over the
    limit. What comes back is then longer than the limit, which is how the
    service knows to refuse it, in its own words.
    """
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > limit:
            break
    return bytes(data)


async def read_most(answer: httpx.Response, limit: int) -> bytes | None:
    """A streamed answer's body read whole, or `None` for one longer than `limit` bytes, which is left unread past it."""
    data = bytearray()
    async for chunk in answer.aiter_bytes():
        data += chunk
        if len(data) > limit:
            return None
    return bytes(data)


def hour_rates(sessions: Sessions | None, catalog: Catalog, tiers: list[str]) -> dict[str, int]:
    """Each tier's price in credits an hour, by id: at the margin of `compute` now, or the catalog's without a service."""
    if sessions is None:
        return {tier: catalog.hour_credits(tier) for tier in tiers}
    return {tier: sessions.hour_credits(tier) for tier in tiers}


def mcp_server(sessions: Sessions | None, catalog: Catalog) -> MCPServer:
    """The MCP server: one tool per thing an agent can do for the user its key names.

    Each tool is a coroutine that does its blocking work on a thread, since the
    service talks to Supabase and Modal over blocking clients and a tool that
    blocked the loop would hold every other call behind it.
    """
    brand = catalog.data["brand"]
    server = MCPServer(
        brand,
        instructions=(
            f"{brand} runs creative apps on cloud workstations that stream to the user's browser. "
            "Start a session, give the user its link so they can watch, then work in it: "
            "run_blender_python runs code in the Blender they see, and screenshot shows you the result. "
            "Sessions cost credits while they run, stop themselves after 10 idle minutes, and start again after "
            "8 hours; each keeps the work in its apps as it stops, and the next session reopens it. "
            "stop_session ends one sooner. Files under /home/ubuntu/workspace persist between sessions."
        ),
    )

    async def call(context: Context, work: Any, *arguments: Any) -> Any:
        """Run one service call for the user the request's key names, off the event loop.

        A refusal is raised as the error a tool anticipates, which is the kind
        whose message reaches the model; anything else is a crash, and the SDK
        keeps its text on the server.
        """
        if sessions is None:
            raise ToolError("The service is not configured yet.")

        def run() -> Any:
            user = sessions.authenticate(bearer((context.headers or {}).get("authorization")))
            return work(user, *arguments)

        try:
            return await anyio.to_thread.run_sync(run)
        except Refused as refused:
            raise ToolError(refused.message) from None

    @server.tool()
    async def list_apps() -> dict[str, Any]:
        """List the apps that can be started and the machine tiers they run on, with prices in credits an hour."""
        prices = await anyio.to_thread.run_sync(hour_rates, sessions, catalog, list(catalog.tiers))
        return {
            "apps": [
                {"id": app["id"], "name": app["name"], "version": app["version"], "status": app["status"]}
                for app in catalog.data["apps"]
                if app["id"] not in catalog.tab_only_apps
            ],
            "tiers": [
                {key: tier[key] for key in ("id", "name", "gpu", "vram_gb", "cpu", "memory_gb")} | {"hour_credits": prices[tier["id"]]}
                for tier in catalog.data["tiers"]
            ],
            "regions": sorted(catalog.regions),
            "credit_usd": catalog.data["credit_usd"],
        }

    @server.tool()
    async def start_session(context: Context, app: str = "blender", tier: str = "cpu", region: str = "auto") -> dict[str, Any]:
        """Start a session and wait until it streams. Returns the session and a link for the user to open and watch.

        A session that had to queue comes back with status "queued" and no link;
        ask again with list_sessions and get_session_link once it runs.
        """
        session = await call(context, lambda user: sessions.start(user, app, tier, region))
        session_id = session["id"]
        with anyio.move_on_after(START_WAIT_SECONDS):
            while session["status"] == "starting":
                await anyio.sleep(2)
                session = await call(context, lambda user: sessions.public(sessions.owned(user, session_id)))
        if session["status"] == "running":
            session["link"] = await call(context, lambda user: sessions.link(user, session_id))
        return session

    @server.tool()
    async def list_sessions(context: Context) -> list[dict[str, Any]]:
        """List the user's sessions: the ones that are open, then the most recent that ended."""
        return await call(context, lambda user: sessions.list(user))

    @server.tool()
    async def get_session_link(context: Context, session_id: str) -> str:
        """Get a fresh link that opens a running session in a browser. Whoever has the link controls the session."""
        return await call(context, lambda user: sessions.link(user, session_id))

    @server.tool()
    async def stop_session(context: Context, session_id: str) -> dict[str, Any]:
        """Stop a session, which stops its billing. The scene open in Blender is kept and reopens in the next session."""
        return await call(context, lambda user: sessions.stop(user, session_id))

    @server.tool()
    async def run_blender_python(context: Context, session_id: str, code: str) -> str:
        """Run Python in the session's live Blender, the one the user is watching, and return what it printed.

        `bpy` is imported. The code runs as if from the 3D viewport, so operators
        such as bpy.ops.mesh.primitive_cube_add() work. Print what you want back.
        An exception comes back as its traceback after the output.
        """

        def run(user: User) -> str:
            status, output = sessions.launcher.blender_python(sessions.running(user, session_id), code)
            return output if status == 0 else f"{output}\n[exit status {status}]"

        return await call(context, run)

    @server.tool()
    async def screenshot(context: Context, session_id: str) -> Image:
        """Take a picture of the session's screen, to see what Blender shows."""
        picture = await call(context, lambda user: sessions.launcher.screenshot(sessions.running(user, session_id)))
        return Image(data=picture, format="jpeg")

    return server


def create_app(
    sessions: Sessions | None,
    config: Config,
    catalog: Catalog,
    skills: list[Skill] | None = None,
    agents: list[AgentSpec] | None = None,
    derived: list[AgentSpec] | None = None,
    guests: Guests | None = None,
    providers: Callable[[Model, str | None], Provider] | None = None,
) -> FastAPI:
    """The ASGI app: the `/v1` routes, and the MCP endpoint mounted beside them.

    `sessions` is nothing while no Supabase project is configured. The app then
    still answers `/v1/health`, which is how the site tells an unconfigured
    service from one that is down, and refuses the rest with 503. The skills
    and subagents a project's environment lists are read from the image's
    definitions (`definitions.py`) unless given, and the guest replies are
    checked by Turnstile and written through the deployment's providers
    (`agent.deployed_providers`) unless `guests` is given. The same
    providers correct a note of the memory (`correcting.py`) unless
    `providers` is given.
    """
    if skills is None:
        skills = deployed_skills()
    if agents is None:
        agents = read_agents(agents_directory())
    if derived is None:
        derived = operators(agents_directory(), catalog, skills)
    if sessions is not None and (providers is None or guests is None):
        from agent import deployed_providers

        providers = providers or deployed_providers(sessions)
        sessions.sketches = sessions.sketches or Sketches(sessions, providers)
        guests = guests or Guests(sessions, Turnstile(config.turnstile_secret), providers, sessions.sketches)
    agent = mcp_server(sessions, catalog)
    agent_app = agent.streamable_http_app(
        json_response=True,
        stateless_http=True,
        # The endpoint is public and takes a key on every call; the check this turns off guards
        # servers on a developer's own machine against pages that reach them through DNS.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        async with agent.session_manager.run():
            yield

    app = FastAPI(title=catalog.data["brand"], lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["authorization", "content-type", "x-moody-admin", "x-moody-guest"],
    )

    @app.exception_handler(Refused)
    async def refused(request: Request, error: Refused) -> JSONResponse:
        return uncached(request, JSONResponse({"detail": error.message, "error": error.message}, status_code=error.status))

    @app.exception_handler(offers.OfferRefused)
    async def offer_refused(request: Request, error: offers.OfferRefused) -> JSONResponse:
        return uncached(request, JSONResponse({"detail": error.message, "error": error.message}, status_code=error.status))

    @app.exception_handler(RequestValidationError)
    async def malformed(request: Request, error: RequestValidationError) -> JSONResponse:
        problem = error.errors()[0] if error.errors() else {}
        where = ".".join(str(part) for part in problem.get("loc", ())[1:]) or "the request"
        message = f"{where}: {problem.get('msg', 'not valid')}"
        return uncached(request, JSONResponse({"detail": message, "error": message}, status_code=422))

    def service() -> Sessions:
        if sessions is None:
            raise Refused(503, "The service is not configured yet.")
        return sessions

    def address(request: Request) -> str:
        """The client's address, as `guest.client_address` reads it behind the platform's proxy."""
        return client_address(request.client.host if request.client else "", request.headers.get("x-forwarded-for"))

    def user(request: Request, authorization: Annotated[str | None, Header()] = None) -> User:
        return service().authenticate(bearer(authorization), address(request))

    def guest_replies() -> Guests:
        if guests is None:
            raise Refused(503, "The service is not configured yet.")
        return guests

    Who = Annotated[User, Depends(user)]

    def maybe_user(request: Request, authorization: Annotated[str | None, Header()] = None) -> User | None:
        """The user a bearer names where the request carries one, else nobody; a bearer that names nobody is a 401."""
        if authorization is None:
            return None
        return service().authenticate(bearer(authorization), address(request))

    @app.get("/v1/offers")
    def public_offers(response: Response, who: Annotated[User | None, Depends(maybe_user)]) -> dict[str, Any]:
        """What is on offer now (`Sessions.public_offers`): stored briefly by anyone without a bearer, never with one."""
        answer = service().public_offers(who)
        response.headers["Cache-Control"] = "public, max-age=15" if who is None else "private, no-store"
        return answer

    @app.get("/v1/health")
    def health() -> dict[str, Any]:
        tiers = [tier["id"] for tier in catalog.data["tiers"] if tier["id"] in config.tiers]
        return {
            "ok": True,
            "agent": config.agent and config.supabase,
            "github": config.github and config.supabase,
            "epic": config.epic and config.supabase,
            "generation": config.generation,
            # Whether scheduled tasks run here (`schedule.py`); a page that reads none shows nothing of them
            "schedule": config.schedule and config.agent and config.supabase,
            # The ways each social network can be connected here, by network; none where socials are off
            "socials": config.social_ways,
            # The ways each ad platform can be connected here, by platform; none where ads are off
            "ads": config.ad_ways,
            "outside_tools": config.outside_tools,
            # What Moody's own connector does here, in groups, with each kind's top models; none where it is not listed
            "moody": moody_capabilities(config.generation, config.outside_tools),
            "supabase": config.supabase,
            "billing": config.billing,
            "tiers": tiers,
            # Each tier's price in credits an hour, at the margin of `compute` now
            "rates": hour_rates(sessions, catalog, tiers),
            # The largest file the library takes, which a page checks before it uploads one
            "media_limit_bytes": MEDIA_LIMIT_BYTES,
            # Whether a signed-out visitor's first prompt is answered here, and the Turnstile site key its page uses
            "guest": {
                "open": guests is not None and guests.open(),
                "turnstile_site_key": config.turnstile_site_key,
                "prompt_characters": PROMPT_CHARACTERS,
            },
        }

    @app.post("/v1/guest/replies")
    def guest_reply(body: GuestPrompt, request: Request) -> StreamingResponse:
        """A signed-out visitor's first reply, streamed as it is written (`guest.Guests.stream`).

        It takes no credential: Turnstile's token and the caps admit it
        (`Guests.admit`), and every refusal is answered before the stream
        starts, with its status. The stream is newline-delimited JSON, never
        stored by a browser or a cache.
        """
        replies = guest_replies()
        admitted = replies.admit(body.prompt, body.discipline, body.format, body.captcha, address(request), body.style)
        return StreamingResponse(
            replies.stream(admitted),
            media_type="application/x-ndjson",
            headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex", "X-Accel-Buffering": "no"},
        )

    @app.get("/v1/guest/replies/{reply_id}")
    def read_guest_reply(reply_id: str, x_moody_guest: Annotated[str | None, Header()] = None) -> JSONResponse:
        """A guest reply as it stands, for the page that holds its secret (`Guests.read`), never stored."""
        return JSONResponse(guest_replies().read(reply_id, x_moody_guest or ""), headers={"Cache-Control": "no-store"})

    @app.get("/v1/card-frame", response_class=HTMLResponse)
    def card_frame() -> HTMLResponse:
        """The document an `html` card runs in, with the policy that confines it (`genui.CARD_FRAME`).

        It is the same for everyone and holds nothing, so it takes no
        credential and is served whether or not the service is configured.
        """
        return HTMLResponse(
            genui.CARD_FRAME,
            headers={
                "Content-Security-Policy": genui.card_frame_policy(origin(config.site_url)),
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "public, max-age=300",
            },
        )

    @app.get("/v1/artifact-frame", response_class=HTMLResponse)
    def artifact_frame() -> HTMLResponse:
        """The document an artifact's page runs in: the card's, under the artifact's policy (`genui.artifact_frame_policy`).

        It holds nothing, as the card's does, so it is served to anyone on
        the same terms.
        """
        return HTMLResponse(
            genui.CARD_FRAME,
            headers={
                "Content-Security-Policy": genui.artifact_frame_policy(origin(config.site_url), genui.catalog()),
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "public, max-age=300",
            },
        )

    @app.get("/v1/game-frame", response_class=HTMLResponse)
    def game_frame() -> HTMLResponse:
        """The document a Three.js game runs in, with the policy that confines it (`genui.GAME_FRAME`).

        It holds nothing, as the card's does, so it is served to anyone on the
        same terms, and kept for as short a time as the card's, so a deployment
        that changes it, or the site its policy lets frame it, reaches every
        page within minutes.
        """
        return HTMLResponse(
            genui.GAME_FRAME,
            headers={
                "Content-Security-Policy": genui.game_frame_policy(origin(config.site_url)),
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "public, max-age=300",
            },
        )

    @app.get("/v1/me")
    def me(who: Who) -> dict[str, Any]:
        """The account, with its sign-up credits decided on its first reading from the address it came from (`Sessions.profile`)."""
        return service().me(who)

    @app.patch("/v1/me")
    def change_me(body: Account, who: Who) -> dict[str, Any]:
        return service().change_me(who, {name: getattr(body, name) for name in body.model_fields_set})

    @app.put("/v1/me/anthropic-key")
    def set_own_key(body: OwnKey, who: Who) -> dict[str, Any]:
        """Keep the person's own Anthropic key once Anthropic accepts it (`Sessions.set_own_key`).

        The check waits on Anthropic, so like every route that blocks it is a
        plain function, which the server runs on a thread.
        """
        return service().set_own_key(who, body.key)

    @app.post("/v1/me/licenses/unreal")
    def accept_unreal_license(body: LicenseAcceptance, who: Who) -> dict[str, Any]:
        """Record the person's agreement to Epic's license, answered as `GET /v1/me`'s `unreal_license` (`Sessions.accept_unreal_license`)."""
        return service().accept_unreal_license(who, body.version)

    @app.post("/v1/me/source")
    def record_source(body: SignupSource, who: Who) -> dict[str, Any]:
        """Keep where the person came from and what they answered, each once, answered as `GET /v1/me`'s `source` (`Sessions.record_source`)."""
        return {"source": service().record_source(who, body.arrival, body.answer, body.detail, body.skipped)}

    @app.delete("/v1/me/anthropic-key", status_code=204)
    def remove_own_key(who: Who) -> Response:
        service().remove_own_key(who)
        return Response(status_code=204)

    @app.post("/v1/me/chatgpt/sign-in")
    def chatgpt_sign_in(who: Who) -> dict[str, Any]:
        """Begin a sign-in with ChatGPT for the person's own plan, answered with OpenAI's address (`Sessions.chatgpt_sign_in`)."""
        return service().chatgpt_sign_in(who)

    @app.post("/v1/me/chatgpt/callback")
    def chatgpt_finish(body: PlanReturn, who: Who) -> dict[str, Any]:
        """Finish the sign-in with the address the person pasted, answered as `GET /v1/me`'s `chatgpt` (`Sessions.chatgpt_finish`).

        The exchange waits on OpenAI, so like every route that blocks it is a
        plain function, which the server runs on a thread.
        """
        return service().chatgpt_finish(who, body.url)

    @app.delete("/v1/me/chatgpt", status_code=204)
    def chatgpt_disconnect(who: Who) -> Response:
        """Revoke the person's ChatGPT plan at OpenAI and forget it (`Sessions.chatgpt_disconnect`); it blocks on OpenAI."""
        service().chatgpt_disconnect(who)
        return Response(status_code=204)

    # The account's secrets, which its agents use by name (`account_secrets.py`)

    @app.get("/v1/secrets")
    def list_secrets(who: Who) -> dict[str, Any]:
        return {"secrets": service().secrets(who)}

    @app.put("/v1/secrets/{name}")
    def set_secret(name: str, body: SecretValue, who: Who) -> dict[str, Any]:
        return {"secret": service().set_secret(who, name, body.value)}

    @app.delete("/v1/secrets/{name}", status_code=204)
    def remove_secret(name: str, who: Who) -> Response:
        service().remove_secret(who, name)
        return Response(status_code=204)

    # The account's memory: its preferences, its notes, and its skills (`memory.py`)

    @app.get("/v1/memory")
    def account_memory(who: Who) -> dict[str, Any]:
        return service().account_memory(who)

    @app.put("/v1/memory/settings")
    def memory_settings(body: MemorySettings, who: Who) -> dict[str, Any]:
        return service().set_memory_settings(who, body.on, body.preferences)

    @app.post("/v1/memory/items")
    def add_memory(body: MemoryNote, who: Who) -> dict[str, Any]:
        """A note the person adds themselves, or one the agent proposed that they accept, with its project.

        A note whose text the account already keeps is answered as kept,
        with `existing` true, and nothing is added, so the page does not
        offer to undo a note it did not make: undoing it would forget the
        note kept before. The status is the same either way.
        """
        origin = Sessions.given_origin(body.origin)
        proposed = origin == "agent" and isinstance(body.project_id, str) and is_id(body.project_id)
        view, _, existing = service().save_memory(who, body.kind, body.text, origin, body.project_id if proposed else None)
        return {**view, "existing": True} if existing else view

    @app.patch("/v1/memory/items/{memory_id}")
    def change_memory(memory_id: str, body: MemoryNote, who: Who) -> dict[str, Any]:
        return service().change_memory(who, memory_id, body.kind, body.text)[0]

    @app.post("/v1/memory/items/{memory_id}/comment")
    def comment_on_memory(memory_id: str, body: MemoryComment, who: Who) -> dict[str, Any]:
        """Correct a note by what the person says of it, or forget it, as they mean (`correcting.comment_on`)."""
        if providers is None:
            raise Refused(503, "The agent is not switched on yet.")
        return comment_on(service(), providers, who, memory_id, body.comment)

    @app.delete("/v1/memory/items/{memory_id}", status_code=204)
    def forget_memory(memory_id: str, who: Who) -> Response:
        service().forget_memory(who, memory_id)
        return Response(status_code=204)

    @app.delete("/v1/memory/items", status_code=204)
    def forget_memories(who: Who) -> Response:
        service().forget_memories(who)
        return Response(status_code=204)

    @app.get("/v1/memory/skills/{name}")
    def account_skill(name: str, who: Who) -> dict[str, Any]:
        return service().account_skill(who, name)

    @app.put("/v1/memory/skills/{name}")
    def save_account_skill(name: str, body: AccountSkill, who: Who) -> dict[str, Any]:
        """Keep a skill the person writes or accepts from the agent, never under the name of a skill the deployment offers."""
        deployed = [skill.name for skill in skills]
        origin = Sessions.given_origin(body.origin)
        return service().save_account_skill(who, name, body.description, body.body, body.enabled, origin, deployed)

    @app.delete("/v1/memory/skills/{name}", status_code=204)
    def remove_account_skill(name: str, who: Who) -> Response:
        service().remove_account_skill(who, name)
        return Response(status_code=204)

    @app.get("/v1/memory/export")
    def export_memory(who: Who) -> JSONResponse:
        """Everything the account's memory keeps, as a download that is never stored on the way."""
        return JSONResponse(
            service().memory_export(who),
            headers={"Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="moody-memory.json"'},
        )

    @app.get("/v1/agent/models")
    def agent_models(who: Who) -> dict[str, Any]:
        """The loops and models a person may run their agent on, at what each costs them (`Sessions.agent_models`).

        It reads OpenRouter's list the first time in an hour that one of its
        models is needed, which waits on the network, so like every route that
        blocks it is a plain function, which the server runs on a thread.
        """
        return service().agent_models(who)

    @app.get("/v1/media/models")
    def media_list(who: Who) -> dict[str, Any]:
        """The video and image models a person may choose from (`Sessions.media_list`).

        It reads the model catalog the first time in an hour, which waits on the
        network, so it is a plain function, which the server runs on a thread.
        """
        return service().media_list(who)

    @app.get("/v1/sessions")
    def list_sessions(who: Who) -> dict[str, Any]:
        return {"sessions": service().list(who)}

    @app.post("/v1/sessions")
    def start_session(body: NewSession, who: Who) -> dict[str, Any]:
        return {"session": service().start(who, body.app, body.tier, body.region)}

    @app.post("/v1/sessions/{session_id}/link")
    def session_link(session_id: str, who: Who, body: LinkChoice | None = None) -> dict[str, str]:
        return {"url": service().link(who, session_id, body.stream if body else None)}

    @app.delete("/v1/sessions/{session_id}")
    def stop_session(session_id: str, who: Who) -> dict[str, Any]:
        return {"session": service().stop(who, session_id)}

    @app.get("/v1/api-keys")
    def list_keys(who: Who) -> dict[str, Any]:
        return {"keys": service().keys(who)}

    @app.post("/v1/api-keys")
    def create_key(body: NewKey, who: Who) -> dict[str, Any]:
        key, secret = service().create_key(who, body.name)
        return {"key": key, "secret": secret}

    @app.delete("/v1/api-keys/{key_id}", status_code=204)
    def revoke_key(key_id: str, who: Who) -> Response:
        service().revoke_key(who, key_id)
        return Response(status_code=204)

    @app.post("/v1/billing/checkout")
    def checkout(body: Checkout, who: Who) -> dict[str, str]:
        promotion = body.promotion if "promotion" in body.model_fields_set else MISSING
        return {"url": service().checkout(who, body.plan, body.pack, body.interval, body.version, promotion)}

    @app.post("/v1/billing/change")
    def change_plan(body: PlanChange, who: Who) -> dict[str, Any]:
        return service().change_plan(who, body.plan, body.interval)

    @app.post("/v1/billing/portal")
    def billing_portal(who: Who) -> dict[str, str]:
        return {"url": service().portal(who)}

    @app.post("/v1/billing/sync")
    def billing_sync(who: Who, body: BillingSync | None = None) -> dict[str, Any]:
        """The account as `GET /v1/me` answers, once what Stripe holds for it now is settled (`Sessions.sync`).

        It waits on Stripe, so like every route that blocks it is a plain
        function, which the server runs on a thread.
        """
        return service().sync(who, body.session_id if body else None)

    @app.api_route("/v1/relay/{connector}/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"])
    async def relayed(connector: str, path: str, request: Request) -> Response:
        """A machine's request to a connected service, sent on with Moody's credential and its answer streamed back.

        The checks and the counting run in a worker thread (`Sessions.relay_admit`),
        the request and its answer in the event loop (`relay.Relay.open`), so a
        slow service holds no thread; only an answer the relay settles is read
        whole first (`Sessions.connector_settle`).
        """
        sessions = service()
        body = await body_up_to(request, relay.BODY_MOST_BYTES)
        admitted = await anyio.to_thread.run_sync(
            sessions.relay_admit, connector, path, request.method, list(request.query_params.multi_items()),
            dict(request.headers), body,
        )
        if admitted.answer is not None:
            status, headers, content = admitted.answer
            return Response(content=content, status_code=status, headers=headers)
        try:
            answer = await sessions.connector_relay().open(admitted.outgoing)
        except httpx.HTTPError as failed:
            return JSONResponse({"detail": f"{admitted.connector.title} did not answer ({type(failed).__name__})."}, status_code=502)
        if admitted.reads_answer or relay.may_be_about_the_account(answer.status_code):
            try:
                content = await read_most(answer, relay.READ_MOST_BYTES)
            finally:
                await answer.aclose()
            if content is None:
                return JSONResponse({"detail": f"{admitted.connector.title}'s answer is too large for Moody to check."}, status_code=502)
            status, headers, settled = await anyio.to_thread.run_sync(
                sessions.connector_settle, admitted, answer.status_code, answer.headers, content
            )
            return Response(content=settled, status_code=status, headers=headers)
        status, headers, _ = await anyio.to_thread.run_sync(sessions.connector_settle, admitted, answer.status_code, answer.headers, None)
        return StreamingResponse(answer.aiter_bytes(), status_code=status, headers=headers, background=BackgroundTask(answer.aclose))

    @app.post("/v1/billing/webhook")
    async def stripe_webhook(request: Request) -> dict[str, bool]:
        """Settle what Stripe's webhook reports (`Sessions.stripe_event`).

        The route takes no credential, so its body is read no further than
        just past `billing.WEBHOOK_LIMIT_BYTES`, which the service refuses.
        """
        payload = await body_up_to(request, billing.WEBHOOK_LIMIT_BYTES)
        signature = request.headers.get("stripe-signature", "")
        await anyio.to_thread.run_sync(service().stripe_event, payload, signature)
        return {"received": True}

    # Projects

    @app.get("/v1/projects")
    def list_projects(who: Who) -> dict[str, Any]:
        return {"projects": service().projects(who)}

    @app.post("/v1/projects")
    def create_project(body: NewProject, who: Who) -> dict[str, Any]:
        guest = (body.guest.id, body.guest.secret) if body.guest is not None else None
        project = service().create_project(
            who, body.name, body.discipline, body.format, body.github_repo, body.github_branch, guest, body.style
        )
        return {"project": project}

    @app.get("/v1/projects/{project_id}")
    def get_project(project_id: str, who: Who) -> dict[str, Any]:
        return {"project": service().public_project(service().owned_project(who, project_id))}

    # Scheduled tasks (`schedule.py`)

    @app.get("/v1/schedule")
    def scheduled(who: Who, project: str | None = None) -> dict[str, Any]:
        return schedule.listing(service(), who, project)

    @app.get("/v1/schedule/{task_id}/runs")
    def scheduled_runs(task_id: str, who: Who, before: str | None = None) -> dict[str, Any]:
        return schedule.runs(service(), who, task_id, before)

    @app.post("/v1/projects/{project_id}/schedule")
    def schedule_task(project_id: str, body: NewTask, who: Who) -> dict[str, Any]:
        return schedule.create(service(), who, project_id, body.model_dump(exclude_unset=True), "person")

    @app.patch("/v1/schedule/{task_id}")
    def change_task(task_id: str, body: TaskChanges, who: Who) -> dict[str, Any]:
        return schedule.change(service(), who, task_id, body.model_dump(exclude_unset=True), "person")

    @app.post("/v1/schedule/{task_id}/run")
    def run_task(task_id: str, who: Who) -> dict[str, Any]:
        return schedule.run_now(service(), who, task_id)

    @app.delete("/v1/schedule/{task_id}")
    def delete_task(task_id: str, who: Who) -> dict[str, bool]:
        schedule.remove(service(), who, task_id)
        return {"deleted": True}

    @app.post("/v1/projects/{project_id}/seen")
    def project_seen(project_id: str, who: Who, body: Presence | None = None) -> dict[str, Any]:
        return {"project": service().mark_seen(who, project_id, body.timezone if body else None)}

    @app.patch("/v1/projects/{project_id}")
    def update_project(project_id: str, body: ProjectChanges, who: Who) -> dict[str, Any]:
        changed = service().update_project(
            who, project_id, body.name, body.pinned, body.library_sections, body.permissions, body.memory
        )
        return {"project": changed}

    @app.delete("/v1/projects/{project_id}", status_code=204)
    def delete_project(project_id: str, who: Who) -> Response:
        service().delete_project(who, project_id)
        return Response(status_code=204)

    @app.get("/v1/projects/{project_id}/engines")
    def list_engines(project_id: str, who: Who) -> dict[str, Any]:
        return {"engines": service().engines(who, project_id, links=True)}

    @app.post("/v1/projects/{project_id}/engines")
    def start_engine(project_id: str, body: NewEngine, who: Who) -> dict[str, Any]:
        return {"engine": service().start_engine(who, project_id, body.app, body.tier, body.region)}

    @app.get("/v1/projects/{project_id}/engines/{session_id}/clock")
    def engine_clock(project_id: str, session_id: str, who: Who) -> dict[str, Any]:
        """When a running engine stops for being unused, and when it reaches its time limit; reading it is not use."""
        return {"clock": service().engine_clock(who, project_id, session_id)}

    @app.post("/v1/projects/{project_id}/engines/{session_id}/keep")
    def keep_engine(project_id: str, session_id: str, who: Who) -> dict[str, Any]:
        """Count now as use of a running engine, so its idle clock starts over, and return the clock after."""
        return {"clock": service().keep_engine(who, project_id, session_id)}

    @app.get("/v1/projects/{project_id}/engines/{session_id}/unreal-projects")
    def unreal_projects(project_id: str, session_id: str, who: Who) -> dict[str, Any]:
        return {"projects": service().unreal_projects(who, project_id, session_id)}

    # The agent

    @app.get("/v1/projects/{project_id}/events")
    def project_events(
        project_id: str, who: Who, after: int = 0, before: int | None = None, tail: bool = False
    ) -> dict[str, Any]:
        """The events after `after`, as a page polls; or the log's end (`tail`), or the page before `before`, as it opens."""
        if tail or before is not None:
            return service().events_before(who, project_id, before)
        return service().events(who, project_id, after)

    @app.post("/v1/projects/{project_id}/messages", status_code=202)
    def send_message(project_id: str, body: Message, who: Who) -> dict[str, Any]:
        return service().send_message(who, project_id, body.text, body.ui, body.priority, body.attachments, body.screen)

    @app.post("/v1/projects/{project_id}/warm", status_code=202)
    def warm_agent(project_id: str, who: Who) -> dict[str, bool]:
        """Have the agent's worker start while the person writes, so their message waits on no container (`Sessions.warm_agent`)."""
        return {"warming": service().warm_agent(who, project_id)}

    @app.post("/v1/projects/{project_id}/attachments")
    def attach(project_id: str, file: Annotated[UploadFile, File()], who: Who) -> dict[str, Any]:
        """Keep a file the person attaches to a message as a library entry of its own (`Sessions.attach`).

        The form's file is read no further than just past the library's
        limit, so a larger one is refused in the service's words without being
        held whole.
        """
        data = file.file.read(MEDIA_LIMIT_BYTES + 1)
        content_type = file.content_type or "application/octet-stream"
        return {"asset": service().attach(who, project_id, file.filename or "file", content_type, data)}

    @app.post("/v1/projects/{project_id}/approvals/{approval_id}")
    def answer_approval(project_id: str, approval_id: str, body: Approval, who: Who) -> dict[str, bool]:
        return {"recorded": service().answer_approval(who, project_id, approval_id, body.decision)}

    @app.post("/v1/projects/{project_id}/takes/preview")
    def take_preview(project_id: str, body: TakePreview, who: Who) -> dict[str, Any]:
        """A take being edited on its card, as it would be sent: its prompt, what it makes, and its price (`Sessions.take_preview`)."""
        return service().take_preview(who, project_id, body.ui_id, body.take)

    @app.get("/v1/projects/{project_id}/environment")
    def environment(project_id: str, who: Who) -> dict[str, Any]:
        """What the project's agent can use: its connectors, its subagents, and its skills, the account's own among them.

        The account's skills are listed as a turn offers them: where memory is
        on for the account and the project, the enabled ones whose names no
        deployed skill has (`definitions.account_skills`), each marked
        `account: true`.
        """
        project = service().owned_project(who, project_id)
        tuned = service().controls()
        offered = skills_for(tuned.skills(skills), catalog, project["discipline"])
        kept = service().turn_memory(who.id, project)
        own = account_skills(kept.skills, skills) if kept is not None else []
        withheld = frozenset() if service().ads_open(service().profile(who)) else frozenset({"ads"})
        return {
            "connectors": service().connectors(who, project_id),
            "agents": [
                {"name": one.name, "title": one.title, "description": one.description}
                for one in tuned.agents(agents_for(agents, derived, offered, catalog, project["discipline"], withheld))
            ],
            "skills": [
                {"name": skill.name, "description": skill.description, **({"account": True} if skill.account else {})}
                for skill in [*offered, *own]
            ],
        }

    @app.post("/v1/projects/{project_id}/stop")
    def stop_turn(project_id: str, who: Who) -> dict[str, bool]:
        return {"stopped": service().stop_turn(who, project_id)}

    # Engines in the person's browser: the page's side

    @app.post("/v1/projects/{project_id}/browser/state", status_code=204)
    def browser_state(project_id: str, body: BrowserState, who: Who) -> Response:
        service().browser_state(who, project_id, body.app, body.state, body.error)
        return Response(status_code=204)

    @app.post("/v1/projects/{project_id}/browser/requests/{request_id}/claim")
    def claim_browser_request(project_id: str, request_id: str, body: BrowserClaim, who: Who) -> dict[str, bool]:
        return {"claimed": service().claim_browser_request(who, project_id, request_id, body.client)}

    @app.post("/v1/projects/{project_id}/browser/requests/{request_id}/result", status_code=204)
    def answer_browser_request(project_id: str, request_id: str, body: BrowserResult, who: Who) -> Response:
        service().answer_browser_request(
            who, project_id, request_id, body.client, body.ok, body.result, body.error, body.files
        )
        return Response(status_code=204)

    @app.put("/v1/projects/{project_id}/browser/{app_id}/files/{name}")
    async def put_browser_file(project_id: str, app_id: str, name: str, request: Request, who: Who) -> dict[str, Any]:
        data = await body_up_to(request, MEDIA_LIMIT_BYTES)
        content_type = request.headers.get("content-type") or "application/octet-stream"
        return await anyio.to_thread.run_sync(service().put_browser_file, who, project_id, app_id, name, content_type, data)

    @app.get("/v1/projects/{project_id}/browser/{app_id}/files/{name}")
    def browser_file_link(project_id: str, app_id: str, name: str, who: Who) -> dict[str, str]:
        return {"url": service().browser_file_link(who, project_id, app_id, name)}

    @app.get("/v1/projects/{project_id}/game")
    def game(project_id: str, who: Who) -> dict[str, Any]:
        """The project's Three.js game, its files signed for this reading, and the server's clock (`Sessions.game`)."""
        return service().game(who, project_id)

    @app.post("/v1/projects/{project_id}/game/share")
    def share_game(project_id: str, who: Who) -> dict[str, str]:
        """The link anyone plays the project's game by, made where there is none (`Sessions.share_game`)."""
        return service().share_game(who, project_id)

    @app.delete("/v1/projects/{project_id}/game/share", status_code=204)
    def stop_sharing_game(project_id: str, who: Who) -> Response:
        """Stop the game's link; sharing again makes a new one (`Sessions.stop_sharing_game`)."""
        service().stop_sharing_game(who, project_id)
        return Response(status_code=204)

    @app.get("/v1/projects/{project_id}/web")
    def web(project_id: str, who: Who) -> dict[str, Any]:
        """An Unreal project's link and web build, and the server's clock (`Sessions.web`)."""
        return service().web(who, project_id)

    @app.post("/v1/projects/{project_id}/web/publish", status_code=202)
    def publish_web(project_id: str, who: Who) -> dict[str, Any]:
        """Start publishing an Unreal project to the web, answered as `web` is with the publish under way (`Sessions.request_publish`)."""
        return service().request_publish(who, project_id)

    @app.post("/v1/projects/{project_id}/unreal/editor", status_code=202)
    def open_unreal_editor(project_id: str, who: Who, body: EditorTier | None = None) -> dict[str, Any]:
        """Open the Unreal Editor: hand the project's Unreal Engine over to a machine with a GPU, or start one there (`Sessions.open_unreal_editor`)."""
        return service().open_unreal_editor(who, project_id, body.tier if body else None)

    @app.delete("/v1/projects/{project_id}/unreal/editor", status_code=202)
    def close_unreal_editor(project_id: str, who: Who) -> dict[str, Any]:
        """Close the Unreal Editor: hand the project back to Unreal Engine's machine without a GPU (`Sessions.close_unreal_editor`)."""
        return service().close_unreal_editor(who, project_id)

    @app.get("/v1/play/{share}")
    def play(share: str, request: Request) -> JSONResponse:
        """A shared game, for anyone with its link: `{name, game, web, unreal, now}` and nothing else (`Sessions.played`).

        It takes no credential. Its links are signed for this reading, so it
        is never stored by a browser or a cache, and no search engine indexes
        what it answers. The reads it causes are counted against the
        client's address as the API sees it, as the admin gate counts its
        tries.
        """
        return JSONResponse(service().played(share, address(request)), headers=SHARED_HEADERS)

    @app.get("/v1/projects/{project_id}/pages/{name}/share")
    def page_share(project_id: str, name: str, who: Who) -> dict[str, str | None]:
        """Whether a published page is public, and by which link: `{share, url}`, both null while private (`Sessions.page_share`)."""
        return service().page_share(who, project_id, name)

    @app.post("/v1/projects/{project_id}/pages/{name}/share")
    def share_page(project_id: str, name: str, who: Who) -> dict[str, str | None]:
        """Make a published page public and answer its link, the one it has where it is public already (`Sessions.share_page`)."""
        return service().share_page(who, project_id, name)

    @app.delete("/v1/projects/{project_id}/pages/{name}/share", status_code=204)
    def stop_sharing_page(project_id: str, name: str, who: Who) -> Response:
        """Make a published page private, ending its link (`Sessions.stop_sharing_page`)."""
        service().stop_sharing_page(who, project_id, name)
        return Response(status_code=204)

    @app.get("/v1/page/{share}")
    def public_page(share: str, request: Request) -> JSONResponse:
        """A public page, for anyone with its link: `{title, url, media}` and nothing else (`Sessions.public_page`).

        It takes no credential, and is answered, stored, indexed, and counted
        as `play` is.
        """
        return JSONResponse(service().public_page(share, address(request)), headers=SHARED_HEADERS)

    @app.post("/v1/projects/{project_id}/links")
    def fresh_link(project_id: str, body: HeldLink, who: Who) -> dict[str, str]:
        return {"url": service().fresh_link(who, project_id, body.url)}

    @app.post("/v1/projects/{project_id}/links/picture")
    def picture_link(project_id: str, body: HeldLink, who: Who) -> dict[str, str | None]:
        return {"url": service().picture_link(who, project_id, body.url)}

    @app.get("/v1/projects/{project_id}/made-with/{record_id}")
    def made_with(project_id: str, record_id: str, who: Who) -> JSONResponse:
        """What was sent to fal for a file of the project, for its owner alone (`Sessions.made_with`); 404 for any other.

        Its links are signed for this reading, so it is never stored by a
        browser or a cache.
        """
        return JSONResponse(service().made_with(who, project_id, record_id), headers={"Cache-Control": "no-store"})

    # The library

    @app.get("/v1/projects/{project_id}/library")
    def library(project_id: str, who: Who) -> dict[str, Any]:
        return service().library(who, project_id)

    @app.post("/v1/projects/{project_id}/library")
    def create_asset(project_id: str, body: NewAsset, who: Who) -> dict[str, Any]:
        asset = service().create_asset(
            who, project_id, body.section, body.name, body.tag, body.description, body.metadata
        )
        return {"asset": asset}

    @app.post("/v1/projects/{project_id}/library/{asset_id}/media")
    def add_media(project_id: str, asset_id: str, file: Annotated[UploadFile, File()], who: Who) -> dict[str, Any]:
        data = file.file.read()
        content_type = file.content_type or "application/octet-stream"
        asset = service().add_media(who, project_id, asset_id, file.filename or "file", content_type, data)
        return {"asset": asset}

    @app.patch("/v1/projects/{project_id}/library/{asset_id}")
    def update_asset(project_id: str, asset_id: str, body: AssetChanges, who: Who) -> dict[str, Any]:
        return {"asset": service().update_asset(who, project_id, asset_id, body.model_dump(exclude_unset=True))}

    @app.delete("/v1/projects/{project_id}/library/{asset_id}", status_code=204)
    def delete_asset(project_id: str, asset_id: str, who: Who) -> Response:
        service().delete_asset(who, project_id, asset_id)
        return Response(status_code=204)

    # The ready-made catalog

    @app.get("/v1/catalog")
    def catalog_items(
        who: Who,
        q: Annotated[str, Query(max_length=QUERY_CHARACTERS)] = "",
        kind: Annotated[str | None, Query(max_length=ID_CHARACTERS)] = None,
        pack: Annotated[str | None, Query(max_length=ID_CHARACTERS)] = None,
        limit: Annotated[int, Query(ge=1, le=CATALOG_MOST)] = CATALOG_LISTED,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> dict[str, Any]:
        """A page of the catalog for anyone signed in: `{items, total, packs}` (`Sessions.catalog_items`)."""
        return service().catalog_items(q, kind, pack, limit, offset)

    @app.post("/v1/projects/{project_id}/catalog")
    def add_from_catalog(project_id: str, body: CatalogAdd, who: Who) -> dict[str, Any]:
        """Add a piece of the catalog to the project's library, and with `place` to its game: `{entry, placed}` (`Sessions.add_from_catalog`)."""
        return service().add_from_catalog(who, project_id, body.id, body.place)

    # GitHub

    @app.get("/v1/github")
    def github_status(who: Who) -> dict[str, Any]:
        return service().github_status(who)

    @app.post("/v1/github/connect")
    def github_connect(body: Connect, request: Request, who: Who) -> dict[str, str]:
        return {"url": service().github_connect(who, body.return_to, str(request.base_url))}

    @app.post("/v1/github/install")
    def github_install(body: Connect, who: Who) -> dict[str, str]:
        return {"url": service().github_install(who, body.return_to)}

    @app.get("/v1/github/callback")
    def github_callback(
        request: Request, state: str = "", code: str = "", error: str = "", setup_action: str = ""
    ) -> Response:
        destination = service().github_callback(code, state, error, str(request.base_url), setup_action)
        return RedirectResponse(destination, status_code=303)

    @app.get("/v1/github/repos")
    def github_repos(who: Who) -> dict[str, Any]:
        return {"repos": service().github_repos(who)}

    @app.delete("/v1/github")
    def github_disconnect(who: Who) -> dict[str, Any]:
        return service().github_disconnect(who)

    @app.post("/v1/projects/{project_id}/github")
    def link_repo(project_id: str, body: LinkRepo, who: Who) -> dict[str, Any]:
        return {"project": service().link_repo(who, project_id, body.repo, body.branch)}

    @app.delete("/v1/projects/{project_id}/github")
    def unlink_repo(project_id: str, who: Who, repo: str | None = None) -> dict[str, Any]:
        return {"project": service().unlink_repo(who, project_id, repo)}

    # Epic: the GitHub account linked to it, which Unreal Engine's editor is pulled with

    @app.get("/v1/epic")
    def epic_status(who: Who) -> dict[str, Any]:
        return service().epic_status(who)

    @app.post("/v1/epic/connect")
    def epic_connect(body: Connect, request: Request, who: Who) -> dict[str, str]:
        return {"url": service().epic_connect(who, body.return_to, str(request.base_url))}

    @app.get("/v1/epic/callback")
    def epic_callback(request: Request, state: str = "", code: str = "", error: str = "") -> Response:
        destination = service().epic_callback(code, state, error, str(request.base_url))
        return RedirectResponse(destination, status_code=303)

    @app.delete("/v1/epic")
    def epic_disconnect(who: Who) -> dict[str, Any]:
        return service().epic_disconnect(who)

    # Socials: the places a project's agent posts to, each connected in that project alone (`socials.py`,
    # `uploadpost.py`). Discord's callback is one address for every project, as Discord's application registers it;
    # its state names the project. Upload-Post's page returns the person to the page they left, which then syncs.
    # `elsewhere` lists the person's socials of their other projects that this one has not, and adds them

    @app.get("/v1/projects/{project_id}/socials")
    def list_socials(project_id: str, who: Who) -> dict[str, Any]:
        return {"socials": service().socials(who, project_id)}

    @app.post("/v1/projects/{project_id}/socials/discord/webhook")
    def connect_discord_webhook(project_id: str, body: DiscordWebhook, who: Who) -> dict[str, Any]:
        return {"social": service().connect_discord_webhook(who, project_id, body.url, body.name)}

    @app.get("/v1/projects/{project_id}/socials/elsewhere")
    def socials_elsewhere(project_id: str, who: Who) -> dict[str, Any]:
        return {"socials": service().social_offers(who, project_id)}

    @app.post("/v1/projects/{project_id}/socials/elsewhere")
    def add_socials_from_elsewhere(project_id: str, body: SocialsFromElsewhere, who: Who) -> dict[str, Any]:
        return service().add_socials_from_elsewhere(who, project_id, body.ids)

    @app.post("/v1/projects/{project_id}/socials/sync")
    def sync_socials(project_id: str, who: Who) -> dict[str, Any]:
        return {"socials": service().sync_socials(who, project_id)}

    @app.post("/v1/projects/{project_id}/socials/{network}/connect")
    def social_connect(project_id: str, network: str, body: Connect, request: Request, who: Who) -> dict[str, str]:
        if network == "discord":
            return {"url": service().discord_connect(who, project_id, body.return_to, str(request.base_url))}
        return {"url": service().upload_post_connect(who, project_id, network, body.return_to)}

    @app.get("/v1/socials/discord/callback")
    def discord_callback(request: Request, state: str = "", code: str = "", error: str = "") -> Response:
        destination = service().discord_callback(code, state, error, str(request.base_url))
        return RedirectResponse(destination, status_code=303)

    @app.patch("/v1/projects/{project_id}/socials/{social_id}")
    def rename_social(project_id: str, social_id: str, body: SocialChanges, who: Who) -> dict[str, Any]:
        return {"social": service().rename_social(who, project_id, social_id, body.name)}

    @app.post("/v1/projects/{project_id}/socials/{social_id}/test")
    def test_social(project_id: str, social_id: str, who: Who) -> dict[str, Any]:
        return service().test_social(who, project_id, social_id)

    @app.delete("/v1/projects/{project_id}/socials/{social_id}", status_code=204)
    def disconnect_social(project_id: str, social_id: str, who: Who) -> Response:
        service().disconnect_social(who, project_id, social_id)
        return Response(status_code=204)

    # Ads: a project's Meta Ads and Google Ads accounts, connected through Pipeboard (`pipeboard.py`) in another tab,
    # after which the page they are connected from syncs that platform

    @app.get("/v1/projects/{project_id}/ads")
    def list_ads(project_id: str, who: Who) -> dict[str, Any]:
        return {"ads": service().ads(who, project_id)}

    @app.post("/v1/projects/{project_id}/ads/sync")
    def sync_ads(project_id: str, who: Who, body: AdsSync | None = None) -> dict[str, Any]:
        return {"ads": service().sync_ads(who, project_id, body.platform if body is not None else None)}

    @app.post("/v1/projects/{project_id}/ads/{platform}/connect")
    def ads_connect(project_id: str, platform: str, body: Connect, who: Who) -> dict[str, str]:
        return {"url": service().ads_connect(who, project_id, platform, body.return_to)}

    @app.delete("/v1/projects/{project_id}/ads/{ad_id}", status_code=204)
    def disconnect_ad(project_id: str, ad_id: str, who: Who) -> Response:
        service().disconnect_ad(who, project_id, ad_id)
        return Response(status_code=204)

    @app.get("/v1/projects/{project_id}/ads/plan")
    def get_ads_plan(project_id: str, who: Who) -> dict[str, Any]:
        return {"plan": service().kept_ads_plan(who, project_id)}

    @app.put("/v1/projects/{project_id}/ads/plan")
    def set_ads_plan(project_id: str, body: AdsPlan, who: Who) -> dict[str, Any]:
        return {"plan": service().set_ads_plan(who, project_id, body.model_dump())}

    @app.get("/v1/projects/{project_id}/ads/overview")
    def ads_overview(project_id: str, who: Who) -> dict[str, Any]:
        return service().ads_overview(who, project_id)

    @app.get("/v1/projects/{project_id}/ads/decisions")
    def ads_decisions(project_id: str, who: Who, before: str | None = None, limit: int = 50) -> dict[str, Any]:
        decisions, more = service().ads_decisions(who, project_id, before, limit)
        return {"decisions": decisions, "more": more}

    # The operator's admin page, only where the deployment sets its password (`admin.py`)

    if config.admin_password:
        gate = Gate(config.admin_password)
        reports = Reports(sessions.store, catalog) if sessions is not None else None

        def operator(request: Request, response: Response, x_moody_admin: Annotated[str | None, Header()] = None) -> Reports:
            """The reports, for a request that carries the admin password from a client that is not locked out.

            Its answer is marked never to be stored before anything else, and the
            password is checked before the service, so a deployment without a
            Supabase project tells nothing to a caller without the password.
            """
            response.headers["Cache-Control"] = "no-store"
            gate.check(x_moody_admin, address(request))
            if reports is None:
                raise Refused(503, "The service is not configured yet.")
            return reports

        Operator = Annotated[Reports, Depends(operator)]

        @app.get("/v1/admin/overview")
        def admin_overview(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            return admin.overview(days)

        @app.get("/v1/admin/users")
        def admin_users(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            return admin.users(days, service())

        @app.get("/v1/admin/turns")
        def admin_turns(admin: Operator, days: int = DEFAULT_PERIOD, user: str | None = None, limit: int = TURN_ROWS) -> dict[str, Any]:
            return admin.turns(days, user, limit)

        @app.get("/v1/admin/first-minutes")
        def admin_first_minutes(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            return admin.first_minutes(days, service())

        @app.get("/v1/admin/sessions")
        def admin_sessions(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            return admin.sessions(days)

        @app.get("/v1/admin/pricing")
        def admin_pricing(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            return admin.pricing(days)

        @app.put("/v1/admin/pricing/{item}")
        def admin_set_margin(admin: Operator, item: str, body: Margin) -> dict[str, Any]:
            changed = admin.set_margin(item, body.percent)
            service().forget_margins()
            return changed

        @app.get("/v1/admin/models")
        def admin_models(admin: Operator) -> dict[str, Any]:
            return admin.agent_models(service().models)

        @app.get("/v1/admin/approaches")
        def admin_approaches(admin: Operator) -> dict[str, Any]:
            return approaches.admin_view()

        @cache
        def workings() -> "Workings":
            """The agent's definitions as the operator reads and sets them (`workings.py`), made at their first use."""
            from agent import Agent
            from loop import sdk_loop
            from workings import Workings

            return Workings(Agent(service(), sdk_loop, None, skills, agents, derived), providers)

        @app.get("/v1/admin/agent")
        def admin_agent(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            admin.period(days)
            return workings().view(days)

        @app.put("/v1/admin/agent")
        def admin_set_agent(admin: Operator, body: ControlsChange) -> dict[str, Any]:
            return workings().save(body.controls, body.note, body.after)

        @app.get("/v1/admin/agent/history")
        def admin_agent_history(admin: Operator) -> dict[str, Any]:
            return workings().history()

        @app.post("/v1/admin/agent/preview")
        def admin_agent_preview(admin: Operator, body: TriedRequest) -> dict[str, Any]:
            return workings().preview(body.text, body.discipline, body.controls)

        @app.post("/v1/admin/agent/ask")
        def admin_agent_ask(admin: Operator, body: TriedRequest) -> dict[str, Any]:
            return workings().ask(body.text, body.discipline, body.controls)

        @app.put("/v1/admin/models/{role}")
        def admin_set_model(admin: Operator, role: str, body: ModelChoice) -> dict[str, Any]:
            admin.set_agent_model(service().models, role, body.model)
            service().forget_model_choices()
            return admin.agent_models(service().models)

        @app.post("/v1/admin/users/{user_id}/credits")
        def admin_grant_credits(admin: Operator, user_id: str, body: Grant) -> dict[str, Any]:
            return admin.grant_credits(user_id, body.credits, body.reference)

        @app.get("/v1/admin/users/{user_id}/grants")
        def admin_grants(admin: Operator, user_id: str) -> dict[str, Any]:
            return admin.grants(user_id)

        def offer_view(days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            """The admin's view of the offers over a period (`offers.admin_offers`), read afresh."""
            found = service()
            found.forget_offers()
            book, now = found.offers(), found.clock()
            return offers.admin_offers(
                found.store, catalog, book, days, now, found.public_offers(None), found.cost_models(), found.margins(),
            )

        def written(kind: str, made_id: str) -> dict[str, Any]:
            """One plan, promotion, or perk as the admin shows it after a write that changed it."""
            return next(item for item in offer_view()[kind] if item["id"] == made_id)

        def offer_writes() -> tuple[Sessions, offers.OfferBook, datetime]:
            """The service, its offers read afresh, and now: what every admin write of the offers starts from."""
            found = service()
            found.forget_offers()
            return found, found.offers(), found.clock()

        @app.get("/v1/admin/offers")
        def admin_offers(admin: Operator, days: int = DEFAULT_PERIOD) -> dict[str, Any]:
            admin.period(days)
            return offer_view(days)

        @app.post("/v1/admin/plans")
        def admin_create_plan(admin: Operator, body: NewPlan) -> dict[str, Any]:
            found, book, now = offer_writes()
            made = offers.create_plan(found.store, catalog, book, found.margins(), body.model_dump(), now)
            return written("plans", made)

        @app.patch("/v1/admin/plans/{plan_id}")
        def admin_update_plan(admin: Operator, plan_id: str, body: PlanEdit) -> dict[str, Any]:
            found, book, now = offer_writes()
            changes = body.model_dump(exclude_unset=True)
            offers.update_plan(found.store, catalog, book, plan_id, changes, now)
            if "name" in changes and found.config.billing:
                with found.stripe_refusal():
                    found.stripe.rename_product(plan_id, changes["name"], found.brand())
            return written("plans", plan_id)

        @app.post("/v1/admin/plans/{plan_id}/versions")
        def admin_create_version(admin: Operator, plan_id: str, body: NewVersion) -> dict[str, Any]:
            found, book, now = offer_writes()
            offers.create_version(found.store, catalog, book, found.margins(), plan_id, body.model_dump(exclude_unset=True), now)
            return written("plans", plan_id)

        @app.put("/v1/admin/plans/{plan_id}/versions/{version}/annual")
        def admin_set_annual(admin: Operator, plan_id: str, version: int, body: AnnualPrice) -> dict[str, Any]:
            found, book, _ = offer_writes()
            offers.set_annual(found.store, catalog, book, found.margins(), plan_id, version, body.model_dump())
            return written("plans", plan_id)

        @app.delete("/v1/admin/plans/{plan_id}/versions/{version}", status_code=204)
        def admin_delete_version(admin: Operator, plan_id: str, version: int) -> Response:
            found, book, now = offer_writes()
            offers.delete_version(found.store, book, plan_id, version, now)
            found.forget_offers()
            return Response(status_code=204, headers={"Cache-Control": "no-store"})

        @app.post("/v1/admin/promotions")
        def admin_create_promotion(admin: Operator, body: NewPromotion) -> dict[str, Any]:
            found, book, now = offer_writes()
            made = offers.create_promotion(found.store, catalog, book, found.margins(), body.model_dump(), now)
            return written("promotions", made)

        @app.patch("/v1/admin/promotions/{promotion_id}")
        def admin_update_promotion(admin: Operator, promotion_id: str, body: PromotionEdit) -> dict[str, Any]:
            found, book, now = offer_writes()
            offers.update_promotion(found.store, book, promotion_id, body.model_dump(exclude_unset=True), now)
            return written("promotions", promotion_id)

        @app.post("/v1/admin/promotions/{promotion_id}/end")
        def admin_end_promotion(admin: Operator, promotion_id: str) -> dict[str, Any]:
            found, book, now = offer_writes()
            offers.end_promotion(found.store, book, promotion_id, now)
            return written("promotions", promotion_id)

        @app.post("/v1/admin/perks")
        def admin_create_perk(admin: Operator, body: NewPerk) -> dict[str, Any]:
            found, book, now = offer_writes()
            made = offers.create_perk(found.store, catalog, book, found.cost_models(), body.model_dump(), now)
            return written("perks", made)

        @app.patch("/v1/admin/perks/{perk_id}")
        def admin_update_perk(admin: Operator, perk_id: str, body: PerkEdit) -> dict[str, Any]:
            found, book, now = offer_writes()
            offers.update_perk(found.store, book, perk_id, body.model_dump(exclude_unset=True), now)
            return written("perks", perk_id)

        @app.post("/v1/admin/perks/{perk_id}/end")
        def admin_end_perk(admin: Operator, perk_id: str) -> dict[str, Any]:
            found, book, now = offer_writes()
            offers.end_perk(found.store, book, perk_id, now)
            return written("perks", perk_id)

        @app.put("/v1/admin/offers/settings")
        def admin_offer_settings(admin: Operator, body: OfferSettings) -> dict[str, Any]:
            found, book, now = offer_writes()
            saved = offers.save_settings(found.store, book, found.cost_models(), body.model_dump(), now)
            found.forget_offers()
            return saved

        @app.post("/v1/admin/offers/stripe")
        def admin_sync_stripe(admin: Operator) -> dict[str, Any]:
            found = service()
            found.forget_offers()
            return found.sync_stripe_offers()

    app.mount("/", agent_app)
    return app
