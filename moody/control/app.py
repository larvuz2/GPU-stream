# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's control plane as a Modal app: `modal deploy moody/control/app.py`.

Its functions share one image. `api` serves the web API and the MCP endpoint
(`api.py`). `start_job`, `stop_job`, and `thumbnail_job` do the seconds-long
work a request hands off (a Sandbox's start and stop, and the small pictures of a
project's library files that have none, `Sessions.make_thumbnails`), each in a
container of its own so a request never holds one, and `TurnWorker` runs one
turn of a project's agent (`agent.py`), which can take minutes. `shader_segment`
draws one run of a shader clip's frames (`shaders.draw_segment`) on a container
of its own, so a long clip is drawn by `SHADER_LANES` of them at once; it is
given no Secret and no network, since what it runs is a shader a model wrote,
and holds no key the shader could reach. `publish_job`
publishes an Unreal project to the web from its running machine
(`Sessions.publish_web`), which takes minutes the first time; `handover_job`
moves an Unreal project between its machine without a picture and its machine
with the editor's (`Sessions.run_handover`), a few minutes each way; and
`play` is the public site that serves what was published (`playsite.py`): an
origin of its own, with the workspace Volume mounted read-only, whose address
the API learns as it learns its own (`own_address`), and which also answers at
a custom domain where the deploy names one (`PLAY_DOMAIN`). `reconcile`
runs once a minute and is the service's upkeep (`Sessions.reconcile`), which
hands `away_job` the work it claims for people who are away (`away.py`).
`watch_storage` runs once an hour and mails the operator, and nobody else,
before the workspace Volume fills up (`storage_watch.py`). `check`
is for an operator: it starts and stops one session the way the service does,
and so are `publish_catalog`, which publishes the ready-made catalog from a
staging folder of the workspace Volume, mounted read-only as `play` and
`publish_job` mount it (`catalog.publish`), and `publish_styles`, which
publishes the catalog of video styles the same way (`styles.publish`). Both
are called on the deployed app, never through `modal run` of this file, whose
ephemeral app would take the deployed endpoints' labels.

`api` keeps its container for `API_IDLE_SECONDS` after its last request. A new
container's first answer takes 7.5 to 9.6 seconds against a quarter to half a
second from a running one, and a studio page left in a hidden tab reads once a
minute at most, so Modal's default of a minute would have every return to the
page meet that wait. A container that idles is still billed for what it
reserves, an eighth of a core and its memory, which is why the window is
minutes and not a container kept for good (`min_containers`).

A turn's worker is kept the same way (`TurnWorker`, `TURN_IDLE_SECONDS`). What a
turn does before it asks the model takes about half a second where everything
is loaded already (its database reads, the loop's program starting), where
production took some eleven seconds from a message to the model being asked,
and the rest is the worker's own start: Modal starts a container for the
call, the worker imports the agent with the Anthropic and Agent SDKs and MCP
(two seconds of a warm disk's imports here, more on a container's first read
of its image), and the configuration asks Modal twice for the app's own
addresses (`own_address`).
The worker does all of that once, as its container starts (`TurnWorker.ready`),
with the agent and its database client built then and kept for every turn the
container serves after, one at a time; a turn on a container that is already
up starts at once, on a database connection that is already open. A person's
message seldom comes without warning, so the API starts a worker as their
page says they are about to write (`TurnWorker.warm`, `Sessions.warm_agent`),
and the turn their message starts finds it up. A worker that idles holds what
it reserves for the window and no longer, so it reserves little and uses more
as it works.

A turn is the Claude Agent SDK's loop (`loop.py`), whose `claude` program the
SDK's package carries and the worker runs as a child process, so `TurnWorker`
reserves for both (`AGENT_TURN_CPUS`, `AGENT_TURN_MEMORY_MB`). A turn mostly
waits, on the model, on a generation, on the person, and Modal bills the higher
of what is reserved and what is used, lending up to 16 cores and the host's
memory beyond the reservation, so what is reserved is what a waiting turn
needs: half a core, and a gibibyte of memory, where a turn of two model calls
and one tool, measured in this image (`trial.py`), peaks near 760 MiB, of which
the program is 620 and the worker's Python 140. A real conversation, a
subagent's beside it, and a picture in a result go past it and are billed while
they do. The disk is within what every Modal container has. A turn that waits
(for the person's approval, for an engine to start) holds its worker for that
long and no other.

Everything the deployment is configured with is the environment of the Modal
Secret `moody`, read once per container (`config`). The Supabase secret key,
the Anthropic, OpenRouter, fal, Upload-Post, and Resend keys, the GitHub App's and the Epic OAuth App's client
secrets, the secret that seals GitHub's tokens and a person's own Anthropic key, the Cloudflare Turnstile secret
(`MOODY_TURNSTILE_SECRET`, without which no signed-out visitor's first reply is written, `guest.py`), and the operator's
admin password (`MOODY_ADMIN_PASSWORD`, without which the admin routes are off, `admin.py`) live only there; Modal's own credentials are the function's identity,
so this app starts Sandboxes without holding a Modal token.

The Sandboxes are the launcher's (`addons/modal/sandbox.py`), which this image
carries beside the code that calls it, with the scripts the session image is
built from: the image a session runs is defined in one place, and the Sandbox
this service starts is the one `selkies-modal up` starts (`launcher.py`). The
agent's skills (`moody/skills`, and `moody/skills-upstream`, the skills taken
from other repositories with their files whole, about 10 MB, most of it
fonts and schemas their scripts use) and its subagents' definitions
(`moody/agents`) are carried too, read when a turn starts and when the API
lists what a project is offered. The launcher also gives `moody/skills-upstream`
to the agent's workspace image, with `upstream_skills.py` to check it there
(`with_skills` in `addons/modal/sandbox.py`), so the files a skill's text sends
the agent to are the ones this image read it from.

The image is made in two steps so that another app can stand on it:
`packages` is what is installed (ffmpeg, with which a turn's worker makes the
pictures the agent looks at a file by, `looking.py`; poppler's programs, with
which it reads a PDF's text and draws its pages, and the API counts the pages
of one a person attaches, `reading.py`; glslang, which compiles a shader, and
Mesa's EGL and OpenGL ES with its llvmpipe driver, which renders one on the
CPU, `shaders.py`; and the Python the requirements name),
and `carried` puts the control plane's code and data on an image. `trial.py`
builds its own from the two, with the test modules beside the code.
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Iterator, TypeVar

import modal

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
# The definitions the agent reads, each a directory of `moody/` carried beside the code under its own name: Moody's
# skills, those it takes from upstream with their lock and overlays (`definitions.read_upstream_skills`), and the
# subagents
DEFINITIONS = ("skills", "skills-upstream", "agents")
# The fal cost study (`moody/catalog/fal_costs.py`), carried beside the modules where it exists
COST_STUDY = HERE.parent / "catalog" / "fal_costs.json"
MODULES = (
    "service.py",
    # What `Sessions` is put together from (`service.py`)
    "service_base.py",
    "service_payments.py",
    "service_chatgpt.py",
    "service_github.py",
    "service_socials.py",
    "service_ads.py",
    "made_with.py",
    "account_secrets.py",
    "approval.py",
    "memory.py",
    "portrait.py",
    "across.py",
    "signup_source.py",
    "socials.py",
    "uploadpost.py",
    "voices.py",
    "voice_prepare.py",
    "pipeboard.py",
    "ads_plan.py",
    "billing.py",
    "mail.py",
    "offers.py",
    "api.py",
    "admin.py",
    "agent.py",
    # The agent's tools, one module per concern, and what they share (`agent.py`)
    "gates.py",
    "agent_base.py",
    "agent_prompt.py",
    "agent_tools.py",
    "agent_library.py",
    "agent_generation.py",
    "agent_video.py",
    "agent_guides.py",
    "agent_editing.py",
    "agent_games.py",
    "agent_services.py",
    "agent_engines.py",
    "agent_preview.py",
    "agent_shaders.py",
    "agent_browser.py",
    "agent_github.py",
    "agent_schedule.py",
    "agent_ads.py",
    "agent_unreal.py",
    "loop.py",
    "turn.py",
    "tool_search.py",
    "toolbox.py",
    "merged.py",
    "controls.py",
    "workings.py",
    "own_loop.py",
    "history.py",
    "providers.py",
    "provider_anthropic.py",
    "citations.py",
    "outage.py",
    "provider_openrouter.py",
    "provider_chatgpt.py",
    "chatgpt_plan.py",
    "models.py",
    "naming.py",
    "sketching.py",
    "correcting.py",
    "away.py",
    "rhythm.py",
    "schedule.py",
    "storage_watch.py",
    "volume_walk.py",
    "replying.py",
    "scoring.py",
    "proving.py",
    "guest.py",
    "transcript.py",
    "definitions.py",
    "looking.py",
    "board.py",
    "media_models.py",
    "fitting.py",
    "thumbs.py",
    "frames.py",
    "shaders.py",
    "shader_inputs.py",
    "repository_listing.py",
    "repository_save.py",
    "reading.py",
    "seeing.py",
    "edits.py",
    "timeline.py",
    "movie.py",
    "browser.py",
    "game.py",
    "catalog.py",
    "styles.py",
    "genui.py",
    "launcher.py",
    # The check of the vendored skills, which the launcher runs on the agent's workspace image as it builds it
    "upstream_skills.py",
    "generation.py",
    "takes.py",
    "video_look.py",
    "looks.py",
    "palettes.py",
    "soundtrack.py",
    "guide_plan.py",
    "guide_spec.py",
    "guide_openai.py",
    "guide_handoff.py",
    "media_route.py",
    "approaches.py",
    "media_edit.py",
    "media_outcomes.py",
    "shot_dialogue.py",
    "fal_queue.py",
    "fal_jobs.py",
    # What the free sign-up credits open, with the disposable mail domains it grants none to (`free.py`)
    "free.py",
    "disposable_domains.txt",
    "treg.py",
    "brand.py",
    "relay.py",
    "github_client.py",
    "unreal.py",
    "playsite.py",
    # Data the tools read beside the code: every tool of the Unreal Editor's MCP (`agent_unreal.unreal_mcp_catalog`)
    "unreal_mcp_catalog.json",
    # Moody's catalog of video styles as the agent's `video_styles` looks it up (`styles.py`)
    "video_styles.json",
    # The look library's frames, their words, and what each measures as (`looks.py`)
    "look_frames.json",
    # Every way to make video, film, and music the agent has, each with its source (`approaches.py`)
    "approaches.json",
    # The page a shader runs live in, and the program that renders one, run as a child (`shaders.py`)
    "shader_player.html",
    "shader_raster.py",
)
# A turn's worker may run this long; a turn is a few model calls, a few generations, and an engine's start
AGENT_TURN_SECONDS = 3600
# What a turn's worker reserves, and may go past: the loop's program runs beside the worker's own Python
AGENT_TURN_CPUS = 0.5
AGENT_TURN_MEMORY_MB = 1024
# How long the API's container outlives its last request, so a page that comes back finds one running
API_IDLE_SECONDS = 1200
# How long a turn's worker outlives its last turn, so the person's next message, written after reading the answer,
# finds one up; past it, one is started as they begin to write (`TurnWorker.warm`)
TURN_IDLE_SECONDS = 600
# How long a publish's job may run: past the bound its command has on the machine (`service.PUBLISH_SECONDS`, 45
# minutes) and the wait for its build to show (`service.BUILD_ARRIVAL_SECONDS`), so the job writes how it ended
PUBLISH_JOB_SECONDS = 3000
# Where the play site, the publish job, and the hand-over job mount the workspace Volume, read-only
PLAY_ROOT = "/workspace"
# How long an Unreal project's hand-over between machines may run: every bound of its steps together
# (`service.HANDOVER_SECONDS`), past which a hand-over still marked under way is taken as lost
HANDOVER_JOB_SECONDS = 1200
# What one shader renderer is given, and how many of them draw one clip at once (`shader_segment`): llvmpipe draws
# with every core it has, so a renderer is wider than a turn's worker, and a clip's frames are split across several
SHADER_SEGMENT_CPUS = 8.0
SHADER_SEGMENT_MEMORY_MB = 4096
SHADER_LANES = 8
# How long one renderer may run: past the bound of a render (`shaders.RENDER_SECONDS`) and its encoding's
SHADER_SEGMENT_SECONDS = 480
# How long a renderer outlives the segment it drew, the least Modal takes: a clip's segments all start at once, so the
# cores a renderer would hold for the next one wait for nothing
SHADER_IDLE_SECONDS = 2
# How long one run of work for a person who is away may take, under `away.DEAD_SECONDS`
AWAY_JOB_SECONDS = 900
# How long one learning pass over an account's sessions may take, under the time its claim lapses (`portrait.STALE_MINUTES`)
LEARN_JOB_SECONDS = 1500
# The custom domain the play site answers at besides Modal's own address (`play.moody.tools`), read from the shell
# that deploys: Modal attaches a domain to a web function when the app is deployed, so the Secret, which reaches only
# the running containers, cannot name it. Empty, the play site has Modal's address alone
PLAY_DOMAIN = os.environ.get("MOODY_PLAY_DOMAIN", "").strip()
# How long one check of the workspace Volume may run: its walk of some 290,000 entries takes about half a minute
STORAGE_WATCH_SECONDS = 900
# What it is given for that walk, which peaks at 365 MB
STORAGE_WATCH_MEMORY_MB = 512
# The Modal Dict that keeps which storage mail went out last (`storage_watch.check`)
STORAGE_MAILS = "moody-storage-mails"
# How long publishing the ready-made catalog may run: thousands of small files, uploaded a few at a time
CATALOG_PUBLISH_SECONDS = 3600
# The folder of the workspace Volume that holds every person's own files, which a catalog is never published from
PEOPLE_FOLDER = "users"

T = TypeVar("T")

app = modal.App("moody-control")


def own_address(function: str = "api") -> str:
    """The address one of this app's web functions answers at, as Modal published it: the API by default.

    A machine reaches the connector relay at the API's, where
    `MOODY_API_URL` does not name it (`relay.environment`), and a start runs
    in a job, with no request whose address it could take instead. The play
    route names the play site's (`play`), where `MOODY_PLAY_URL` does not.
    """
    try:
        return modal.Function.from_name("moody-control", function).get_web_url() or ""
    except Exception:  # no deployment to ask, as in a local run: the relay is not offered, nor is the play site
        return ""


def workspace_volume() -> str:
    """The name of the workspace Volume the sessions mount, as the launcher defines it (`VOLUME_NAME`).

    The launcher sits beside this file in the tree, where the app is
    deployed from, and at `/root/launcher` in the image (`carried`).
    """
    sys.path[:0] = [str(REPO / "addons" / "modal"), "/root/launcher"]
    from sandbox import VOLUME_NAME

    return VOLUME_NAME


secret = modal.Secret.from_name("moody")
workspace = modal.Volume.from_name(workspace_volume())
packages = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg", "poppler-utils", "glslang-tools", "libegl1", "libgles2", "libegl-mesa0", "libgl1-mesa-dri")
    .pip_install_from_requirements(str(HERE / "requirements.txt"))
)


def carried(base: modal.Image) -> modal.Image:
    """An image with the control plane's code and data on it: the launcher, the catalog, the modules, the definitions."""
    made = base.add_local_dir(
        REPO / "addons" / "modal", "/root/launcher", ignore=["**/__pycache__", "*.md", "requirements.txt"]
    ).add_local_file(HERE.parent / "catalog.json", "/root/catalog.json")
    # The catalog of interactive cards, which `genui.py` reads beside the code
    made = made.add_local_file(HERE.parent / "ui.json", "/root/ui.json")
    # What a Three.js game is made of, which `game.py` reads beside the code
    made = made.add_local_file(HERE.parent / "game.json", "/root/game.json")
    for module in MODULES:
        made = made.add_local_file(HERE / module, f"/root/{module}")
    # The fal cost study the offers' examples and perks read (`offers.cost_models`), where it has been made; without
    # it the offers show no examples
    if COST_STUDY.exists():
        made = made.add_local_file(COST_STUDY, "/root/fal_costs.json")
    # The pre-built Unreal templates (`agent_tools.unreal_templates`), read from their one home beside the machine command
    # that copies them, never kept a second time in this folder
    made = made.add_local_file(REPO / "addons" / "modal" / "unreal" / "templates.json", "/root/unreal_templates.json")
    # The look library's pictures, which the site serves and a scene's look keeps a copy of (`looks.picture`); the
    # small ones beside them are the page's alone
    made = made.add_local_dir(HERE.parent / "web" / "public" / "media" / "looks", "/root/looks", ignore=["small"])
    # The page kit of moody-sound, which the workspace's image builds (`soundmap_sources` in addons/modal/sandbox.py)
    web = HERE.parent / "web"
    made = made.add_local_dir(web / "src" / "soundmap", "/root/soundmap-web/src/soundmap", ignore=["fixtures", "**/*.test.ts"])
    for name in ("src/lib/narrow.ts", "scripts/soundmap.ts"):
        made = made.add_local_file(web / name, f"/root/soundmap-web/{name}")
    for name in DEFINITIONS:
        if (HERE.parent / name).is_dir():
            made = made.add_local_dir(HERE.parent / name, f"/root/{name}")
    return made


image = carried(packages)


def given(read: Callable[[str], T], **names: str) -> dict[str, T]:
    """The settings the environment gives, by `Config` field, each read from the variable named for it.

    A variable that is unset or empty leaves its field out, so the default is
    the one `Config` declares and is written nowhere else.
    """
    return {field: read(os.environ[name]) for field, name in names.items() if os.environ.get(name)}


def switch(value: str) -> bool:
    """A setting that is on or off, as the environment spells it."""
    return value.strip().lower() in ("true", "1", "yes", "on")


def listed(value: str) -> frozenset[str]:
    """A setting that is a list of names, separated by commas."""
    return frozenset(name.strip() for name in value.split(",") if name.strip())


def config() -> Any:
    """The deployment's configuration, from the Secret's environment."""
    from service import Config

    return Config(
        **given(
            str,
            agent_effort="MOODY_AGENT_EFFORT",
            opening_effort="MOODY_OPENING_EFFORT",
            agent_fallback_model="MOODY_AGENT_FALLBACK_MODEL",
            agent_model_balanced="MOODY_AGENT_MODEL_BALANCED",
            agent_model_light="MOODY_AGENT_MODEL_LIGHT",
            anthropic_base_url="ANTHROPIC_BASE_URL",
            loop_root="MOODY_LOOP_ROOT",
            loop_cli="MOODY_LOOP_CLI",
            agent_loop="MOODY_AGENT_LOOP",
            admin_password="MOODY_ADMIN_PASSWORD",
            ads_for="MOODY_ADS_FOR",
            turnstile_secret="MOODY_TURNSTILE_SECRET",
            turnstile_site_key="MOODY_TURNSTILE_SITE_KEY",
        ),
        **given(
            float,
            turn_budget_usd="MOODY_TURN_BUDGET_USD",
            turn_budget_max_usd="MOODY_TURN_BUDGET_MAX_USD",
            approval_seconds="MOODY_APPROVAL_SECONDS",
            guest_day_usd="MOODY_GUEST_DAY_USD",
            away_day_usd="MOODY_AWAY_DAY_USD",
        ),
        **given(
            int,
            turn_limit="MOODY_TURN_LIMIT",
            turn_limit_max="MOODY_TURN_LIMIT_MAX",
            agent_context_tokens="MOODY_AGENT_CONTEXT_TOKENS",
            media_ranking_percent="MOODY_MEDIA_RANKING_PERCENT",
            guest_hour_cap="MOODY_GUEST_HOUR_CAP",
            guest_day_cap="MOODY_GUEST_DAY_CAP",
            signup_grants_per_network="MOODY_SIGNUP_GRANTS_PER_NETWORK",
        ),
        **given(
            switch, agent_thinking="MOODY_AGENT_THINKING", checkout_terms="MOODY_CHECKOUT_TERMS", away_work="MOODY_AWAY_WORK",
            schedule="MOODY_SCHEDULE",
        ),
        **given(listed, loop_env="MOODY_LOOP_ENV", agent_loops="MOODY_AGENT_LOOPS"),
        supabase_url=os.environ.get("SUPABASE_URL", ""),
        supabase_key=os.environ.get("SUPABASE_SECRET_KEY", ""),
        stripe_key=os.environ.get("STRIPE_SECRET_KEY", ""),
        stripe_webhook_secret=os.environ.get("STRIPE_WEBHOOK_SECRET", ""),
        resend_key=os.environ.get("RESEND_API_KEY", ""),
        mail_from=os.environ.get("MOODY_MAIL_FROM", "").strip(),
        alert_email=os.environ.get("MOODY_ALERT_EMAIL", "").strip(),
        site_url=os.environ.get("MOODY_SITE_URL", "").rstrip("/"),
        capacity=int(os.environ.get("MOODY_CAPACITY", "10")),
        tiers=frozenset(filter(None, os.environ.get("MOODY_TIERS", "cpu").split(","))),
        pin_regions=os.environ.get("MOODY_PIN_REGIONS", "true").lower() == "true",
        anthropic_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        openrouter_key=os.environ.get("OPENROUTER_API_KEY", ""),
        agent_model=os.environ.get("MOODY_AGENT_MODEL", ""),
        fal_key=os.environ.get("FAL_KEY", ""),
        treg_token=os.environ.get("TREG_TOKEN", ""),
        elevenlabs_key=os.environ.get("ELEVENLABS_API_KEY", ""),
        github_app_client_id=os.environ.get("GITHUB_APP_CLIENT_ID", ""),
        github_app_client_secret=os.environ.get("GITHUB_APP_CLIENT_SECRET", ""),
        github_app_slug=os.environ.get("GITHUB_APP_SLUG", ""),
        epic_client_id=os.environ.get("EPIC_GITHUB_CLIENT_ID", ""),
        epic_client_secret=os.environ.get("EPIC_GITHUB_CLIENT_SECRET", ""),
        discord_client_id=os.environ.get("DISCORD_CLIENT_ID", ""),
        discord_client_secret=os.environ.get("DISCORD_CLIENT_SECRET", ""),
        upload_post_key=os.environ.get("UPLOAD_POST_API_KEY", ""),
        pipeboard_key=os.environ.get("PIPEBOARD_PARTNER_KEY", ""),
        secret_key=os.environ.get("MOODY_SECRET_KEY", ""),
        team_emails=frozenset(
            email.strip().lower() for email in os.environ.get("MOODY_TEAM_EMAILS", "").split(",") if email.strip()
        ),
        nuke_seats=int(os.environ.get("MOODY_NUKE_SEATS", "2")),
        workspace_capacity=int(os.environ.get("MOODY_WORKSPACE_CAPACITY", "50")),
        workspace_per_account=int(os.environ.get("MOODY_WORKSPACE_PER_ACCOUNT", "5")),
        workspace_start_seconds=float(os.environ.get("MOODY_WORKSPACE_START_SECONDS", "300")),
        workspace_command_seconds=int(os.environ.get("MOODY_WORKSPACE_COMMAND_SECONDS", "1800")),
        api_url=(os.environ.get("MOODY_API_URL", "") or own_address()).rstrip("/"),
        play_url=(os.environ.get("MOODY_PLAY_URL", "") or own_address("play")).rstrip("/"),
        preview_limit_bytes=megabytes("MOODY_PREVIEW_MAX_MB", 50),
        preview_original_bytes=megabytes("MOODY_PREVIEW_ORIGINAL_MAX_MB", 8),
        preview_files=int(os.environ.get("MOODY_PREVIEW_MAX_FILES", "12")),
        transfer_limit_bytes=megabytes("MOODY_TRANSFER_MAX_MB", 4096),
        library_file_limit_bytes=megabytes("MOODY_LIBRARY_FILE_MAX_MB", 256),
        storage_file_limit_bytes=megabytes("MOODY_STORAGE_FILE_MB", 50),
    )


def megabytes(name: str, default: int) -> int:
    """A size the environment gives in megabytes, in bytes."""
    return int(os.environ.get(name, str(default))) * 1024 * 1024


class ModalJobs:
    """The service's `Jobs`: each one a call of a function of this app, which outlives the request that made it."""

    def start(self, session_id: str) -> None:
        start_job.spawn(session_id)

    def stop(self, session_id: str, reason: str) -> None:
        stop_job.spawn(session_id, reason)

    def turn(self, project_id: str, turn_id: str) -> None:
        TurnWorker().run.spawn(project_id, turn_id)

    def warm(self) -> None:
        TurnWorker().warm.spawn()

    def thumbnails(self, project_id: str) -> None:
        thumbnail_job.spawn(project_id)

    def name(self, project_id: str, text: str) -> None:
        name_job.spawn(project_id, text)

    def publish(self, project_id: str, if_changed: bool, claimed: str | None) -> None:
        publish_job.spawn(project_id, if_changed, claimed)

    def handover(self, project_id: str, started: str) -> None:
        handover_job.spawn(project_id, started)

    def away(self, run_id: str) -> None:
        away_job.spawn(run_id)

    def learn(self, user_id: str, claim: str) -> None:
        learn_job.spawn(user_id, claim)

    # How many renderers `shader_segments` draws a clip's segments on at once (`Agent.shader_fan_out`)
    shader_lanes = SHADER_LANES

    def shader_segments(self, segments: list[Any]) -> list[Any]:
        """Draw a shader clip's segments, each on a renderer's container (`shader_segment`), in order.

        A thread reads each renderer's pieces as they come. The first segment
        that fails fails the clip at once, without waiting for the rest.
        """
        import shaders

        pool = ThreadPoolExecutor(max(1, len(segments)))
        try:
            return list(pool.map(lambda one: shaders.received(shader_segment.remote_gen(one)), segments))
        finally:
            pool.shutdown(wait=False, cancel_futures=True)


def sessions(sees_build: Callable[[str], bool] | None = None, reads_volume: Callable[[str], bytes | None] | None = None) -> Any:
    """The service, or nothing while no Supabase project is configured; `sees_build` and `reads_volume` where the function mounts the Volume."""
    from launcher import ModalLauncher
    from service import WORKSPACE, Catalog, Sessions, Store

    settings = config()
    if not settings.supabase:
        return None
    store = Store(settings.supabase_url, settings.supabase_key)
    catalog = Catalog(Path("/root/catalog.json"))
    # The agent's workspace runs on another app's machine, the one its catalog entry names
    launcher = ModalLauncher(site_url=settings.site_url, runs_as={WORKSPACE: catalog.workspace["image"]})
    return Sessions(settings, catalog, store, launcher, ModalJobs(), sees_build=sees_build, reads_volume=reads_volume)


@app.function(image=image, secrets=[secret], timeout=600)
def start_job(session_id: str) -> None:
    """Start one session's Sandbox (`Sessions.run_start`)."""
    sessions().run_start(session_id)


@app.function(image=image, secrets=[secret], timeout=600)
def stop_job(session_id: str, reason: str) -> None:
    """Stop one session's Sandbox (`Sessions.run_stop`)."""
    sessions().run_stop(session_id, reason)


@app.function(
    image=image, cpu=SHADER_SEGMENT_CPUS, memory=SHADER_SEGMENT_MEMORY_MB, timeout=SHADER_SEGMENT_SECONDS,
    scaledown_window=SHADER_IDLE_SECONDS, block_network=True,
)
def shader_segment(segment: Any) -> Iterator[Any]:
    """Draw one segment of a shader clip (`shaders.draw_segment`): with no Secret and no network, since the shader is code a model wrote.

    It answers in pieces (`shaders.sent`): Modal hands back a result past
    2 MiB through storage on the internet, which this container cannot reach,
    so a detailed clip's segment returned whole would fail.
    """
    import shaders

    yield from shaders.sent(shaders.draw_segment(segment))


@app.function(image=image, secrets=[secret], timeout=600)
def thumbnail_job(project_id: str) -> None:
    """Make the pictures a project's library files have none of (`Sessions.make_thumbnails`)."""
    sessions().make_thumbnails(project_id)


@app.function(image=image, secrets=[secret], timeout=120)
def name_job(project_id: str, text: str) -> None:
    """Name a project from the person's first message, beside the turn it starts (`naming.name_project`)."""
    from agent import deployed_providers
    from naming import name_project

    service = sessions()
    name_project(service, deployed_providers(service), project_id, text)


@app.function(image=image, secrets=[secret], timeout=AWAY_JOB_SECONDS)
def away_job(run_id: str) -> None:
    """Do one run of work for a person who is away (`away.run_away`)."""
    from agent import deployed_providers
    from away import run_away

    service = sessions()
    run_away(service, deployed_providers(service), service.fal(), run_id)


@app.function(image=image, secrets=[secret], timeout=LEARN_JOB_SECONDS)
def learn_job(user_id: str, claim: str) -> None:
    """Learn what an account's sessions say of the person since the last pass (`portrait.learn`)."""
    from agent import deployed_providers
    from portrait import learn

    service = sessions()
    learn(service, deployed_providers(service), user_id, claim)


@app.cls(
    image=image,
    secrets=[secret],
    timeout=AGENT_TURN_SECONDS,
    cpu=AGENT_TURN_CPUS,
    memory=AGENT_TURN_MEMORY_MB,
    scaledown_window=TURN_IDLE_SECONDS,
)
class TurnWorker:
    """The worker of a project's agent: built as its container starts, then one turn at a time (the module's docblock)."""

    @modal.enter()
    def ready(self) -> None:
        """Import the agent and build it, with the service it works through, once for every turn this container serves."""
        from agent import Agent

        self.agent = Agent.for_deployment(sessions())

    @modal.method()
    def run(self, project_id: str, turn_id: str) -> None:
        """Run one turn of a project's agent (`agent.Agent.run`), within this worker's time."""
        self.agent.run(project_id, turn_id, AGENT_TURN_SECONDS)

    @modal.method()
    def warm(self) -> None:
        """Nothing: the call is for the container it starts, which is ready for a turn once this returns."""


def build_shows(folder: str) -> bool:
    """Whether a build's page shows in this container's view of the workspace Volume, reloaded first.

    A reload that fails (the Volume refuses one while a file of it is open)
    leaves the view as it was, and the caller looks again later.
    """
    from playsite import INDEX

    try:
        workspace.reload()
    except Exception as error:
        print(f"publish_job: the workspace Volume could not be reloaded: {error}")
    return (Path(PLAY_ROOT) / folder / INDEX).is_file()


@app.function(
    image=image, secrets=[secret], timeout=PUBLISH_JOB_SECONDS,
    volumes={PLAY_ROOT: workspace.with_mount_options(read_only=True)},
)
def publish_job(project_id: str, if_changed: bool = False, claimed: str | None = None) -> None:
    """Publish an Unreal project to the web from its running machine (`Sessions.publish_web`).

    It mounts the workspace Volume read-only, as `play` does, so a new
    build is called live only once it shows in a container's view of the
    Volume (`build_shows`). A refusal (no machine running any more, a
    project that is no Unreal project) leaves nothing to publish, and is
    logged rather than raised.
    """
    from service import Refused

    try:
        sessions(build_shows).publish_web(project_id, if_changed, claimed)
    except Refused as refused:
        print(f"publish_job: {project_id}: {refused.message}")


def volume_file(path: str) -> bytes | None:
    """A small file of the workspace Volume, from its top, in this container's view reloaded first; nothing where it is not there.

    A reload that fails leaves the view as it was, and the caller looks again
    later, as `build_shows` does. What is read is bounded, since the file is
    the few bytes of a hand-over's nonce (`Sessions.handover_arrived`).
    """
    try:
        workspace.reload()
    except Exception as error:
        print(f"handover_job: the workspace Volume could not be reloaded: {error}")
    try:
        with open(Path(PLAY_ROOT) / path, "rb") as file:
            return file.read(64 * 1024)
    except OSError:
        return None


@app.function(
    image=image, secrets=[secret], timeout=HANDOVER_JOB_SECONDS,
    volumes={PLAY_ROOT: workspace.with_mount_options(read_only=True)},
)
def handover_job(project_id: str, started: str) -> None:
    """Hand an Unreal project over between its machine without a picture and its machine with the editor's (`Sessions.run_handover`).

    It mounts the workspace Volume read-only, as `publish_job` does, so the
    next machine starts only once the last one's writes show in a
    container's view of the Volume (`volume_file`).
    """
    sessions(reads_volume=volume_file).run_handover(project_id, started)


def staging_folder(folder: str) -> Path:
    """The staging folder a catalog is published from: a folder of the workspace Volume, as mounted here, outside every person's own.

    Raises:
        ValueError: The path climbs out of the Volume, lies in the people's folder, or names no folder.
    """
    root = Path(PLAY_ROOT).resolve()
    target = (root / folder.strip().lstrip("/")).resolve()
    if not target.is_relative_to(root) or target == root:
        raise ValueError(f"{folder} is not a folder of the workspace Volume")
    if target.relative_to(root).parts[0] == PEOPLE_FOLDER:
        raise ValueError(f"{folder} is a person's own folder, never a catalog's")
    if not target.is_dir():
        raise ValueError(f"{folder} is no folder of the workspace Volume")
    return target


@app.function(
    image=image, secrets=[secret], timeout=CATALOG_PUBLISH_SECONDS,
    volumes={PLAY_ROOT: workspace.with_mount_options(read_only=True)},
)
def publish_catalog(folder: str) -> dict[str, int]:
    """Publish the ready-made catalog from a staging folder of the workspace Volume (`catalog.publish`).

    For an operator: put the staging folder on the Volume (`modal volume put
    <workspace volume> <staging folder> catalog/<date>`), then call the
    deployed function, `modal.Function.from_name("moody-control",
    "publish_catalog").remote("catalog/<date>")`; a `modal run` of this file
    would start an ephemeral app that takes the deployed endpoints' labels. The
    Volume is mounted read-only, and the folder must lie outside `users/`
    (`staging_folder`).
    The whole index is checked before anything is uploaded, and a run again
    with the same folder changes nothing.
    """
    from catalog import publish
    from service import Store

    settings = config()
    if not settings.supabase:
        raise RuntimeError("publish_catalog needs SUPABASE_URL and SUPABASE_SECRET_KEY in the Secret moody")
    return publish(Store(settings.supabase_url, settings.supabase_key), staging_folder(folder))


@app.function(
    image=image, secrets=[secret], timeout=CATALOG_PUBLISH_SECONDS,
    volumes={PLAY_ROOT: workspace.with_mount_options(read_only=True)},
)
def publish_styles(folder: str) -> dict[str, int]:
    """Publish the catalog of video styles from a staging folder of the workspace Volume (`styles.publish`).

    For an operator: lay the folder out (`styles_build.py stage`), put it on
    the Volume (`modal volume put <workspace volume> <staging folder>
    styles/<date>`), then call the deployed function,
    `modal.Function.from_name("moody-control", "publish_styles").remote("styles/<date>")`;
    a `modal run` of this file would start an ephemeral app that takes the
    deployed endpoints' labels. The Volume is mounted read-only, the folder
    must lie outside `users/` (`staging_folder`), the whole index is checked
    before anything is uploaded, and a run again with the same folder changes
    nothing. The agent's lookup reads the copy bundled with the image
    (`video_styles.json`), so a publish changes what the site and other
    readers of the database find, not what the agent answers.
    """
    from service import Store
    from styles import publish

    settings = config()
    if not settings.supabase:
        raise RuntimeError("publish_styles needs SUPABASE_URL and SUPABASE_SECRET_KEY in the Secret moody")
    return publish(Store(settings.supabase_url, settings.supabase_key), staging_folder(folder))


@app.function(image=image, secrets=[secret], schedule=modal.Period(minutes=1), timeout=300)
def reconcile() -> None:
    """One round of upkeep, logged where it did anything."""
    service = sessions()
    if service is None:
        return
    did = service.reconcile()
    if any(did.values()):
        print(f"reconcile: {did}")


# At a minute of its own rather than every hour from the deploy, which a day of many deploys would keep putting off
@app.function(
    image=image, secrets=[secret], schedule=modal.Cron("17 * * * *"), timeout=STORAGE_WATCH_SECONDS, memory=STORAGE_WATCH_MEMORY_MB,
    volumes={PLAY_ROOT: workspace.with_mount_options(read_only=True)},
)
def watch_storage(test: bool = False) -> dict[str, Any] | None:
    """One check of how full the workspace Volume is, mailed to the operator where it is due; `test` mails whatever it finds.

    For a test mail, call it on the deployed app:
    `modal.Function.from_name("moody-control", "watch_storage").remote(test=True)`.
    """
    from datetime import datetime, timezone

    from storage_watch import check as check_storage

    service = sessions()
    if service is None:
        return None
    mails = modal.Dict.from_name(STORAGE_MAILS, create_if_missing=True)
    found = check_storage(service, PLAY_ROOT, mails, datetime.now(timezone.utc), test)
    print(f"watch_storage: {found}")
    return found


@app.function(image=image, secrets=[secret], timeout=900)
def check(gpu: str = "") -> dict[str, Any]:
    """Start, use, and stop one session the way the service does, and report what happened.

    For an operator, after a deploy or a change of tiers:
    `modal run moody/control/app.py::check`, with `--gpu T4` to try a GPU. It
    needs no Supabase project, and its workspace is a directory of its own.
    """
    import time

    from launcher import ModalLauncher

    launcher = ModalLauncher()
    session = {"id": f"check-{int(time.time())}", "user_id": "check", "app": "blender"}
    tier = {"gpu": gpu or None, "cpu": 2, "cpu_reserved": 1, "memory_gb": 4}
    started = time.monotonic()
    sandbox_id = launcher.start(session, tier, None)
    report: dict[str, Any] = {"sandbox": sandbox_id, "ready_seconds": round(time.monotonic() - started, 1)}
    try:
        report["link_host"] = launcher.link(sandbox_id).split("/")[2]
        report["blender"] = launcher.blender_python(
            sandbox_id, "import bpy, os\nprint(bpy.app.version_string, os.environ['SELKIES_MODAL_WORKSPACE'])"
        )
        report["workspace_files"] = launcher.blender_python(
            sandbox_id, "import os\nprint(sorted(os.listdir(os.environ['SELKIES_MODAL_WORKSPACE'])))"
        )[1].strip()
        report["screenshot_bytes"] = len(launcher.screenshot(sandbox_id))
    finally:
        launcher.stop(sandbox_id)
    report["exit_status"] = launcher.state(sandbox_id)
    return report


@app.function(image=image, secrets=[secret], scaledown_window=API_IDLE_SECONDS)
@modal.concurrent(max_inputs=100)
@modal.asgi_app()
def api() -> Any:
    """The web API and the MCP endpoint."""
    from api import create_app
    from service import Catalog

    return create_app(sessions(), config(), Catalog(Path("/root/catalog.json")))


@app.function(
    image=image, secrets=[secret], volumes={PLAY_ROOT: workspace.with_mount_options(read_only=True)},
    scaledown_window=API_IDLE_SECONDS,
)
@modal.concurrent(max_inputs=100)
@modal.asgi_app(custom_domains=[PLAY_DOMAIN] if PLAY_DOMAIN else None)
def play() -> Any:
    """The play site: every shared Unreal game's published build, from the workspace Volume, its page crediting Epic's engine under the game's name (`playsite.py`).

    It answers at Modal's own address and, where the deploy names one, at
    `PLAY_DOMAIN`. Which of the two a shared game's page is sent to is
    `MOODY_PLAY_URL`'s to say, read as each link is answered
    (`Sessions.shared_game`): pinned to Modal's address, a domain can be
    attached and checked (`/healthz`) before any player is sent to it, and
    moving players to it, or back, is a change of the Secret alone.
    """
    from playsite import Reloading, create_site

    service = sessions()
    root = Path(PLAY_ROOT)
    return create_site(root, Reloading(root, service.shared_web, workspace.reload), service.shared_name)


@app.local_entrypoint()
def main(gpu: str = "") -> None:
    """`modal run moody/control/app.py`: run `check` and print its report."""
    print(check.remote(gpu))
