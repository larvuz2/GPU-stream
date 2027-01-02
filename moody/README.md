# Moody

Rent a cloud workstation that runs a creative app and streams it to a browser
tab: Blender today, with the other apps of `catalog.json` listed as coming.
Moody is a service built on this repository's Selkies session for Modal
([`addons/modal`](../addons/modal/README.md)): that integration is the Sandbox a
user works in, and this directory is everything around it.

| Part | What it is | Where it runs |
| --- | --- | --- |
| [`web/`](web) | The site: the landing page and the content pages, written as static HTML at build time, sign-up, and the studio: a user's projects, the agent, and the engines it opens | Netlify, built from this repository (`netlify.toml`) |
| [`control/`](control) | The control plane: the API the site calls, the MCP endpoint an agent calls, the Studio's projects and their agent, and the upkeep that meters and monitors sessions | Modal (`modal deploy`) |
| [`supabase/`](supabase) | Accounts, credits, sessions, API keys, projects, their libraries and conversations, and GitHub connections | A Supabase project |
| [`catalog.json`](catalog.json) | The disciplines, apps, machine tiers, regions, prices, and the name | Read by the site and the control plane alike |
| [`skills/`](skills) | What the Studio's agent knows of a craft, one `SKILL.md` per skill | Carried into the control plane's image |
| [`skills-upstream/`](skills-upstream) | The skills taken from other repositories, Anthropic's skills (documents, decks, spreadsheets, PDFs, page design, visuals) and Shader Edit Skills (editing a clip with shaders), vendored unmodified and pinned by `lock.json`, each offered through an overlay of Moody's | Carried into the control plane's image; synced by a reviewed pull request (`control/upstream_skills.py`) |
| [`agents/`](agents) | The subagents the Studio's agent hands jobs to, one definition per file | Carried into the control plane's image |

`catalog.json` is the one place to change what a machine costs Moody
(`tiers`, `cost_usd_hour`) or the margin each kind of spending is charged at
(`margins`), switch an app from `soon` to `available`, or rename the service
(`brand`). A margin is the catalog's until the operator sets another on the
admin page. It is also where a
discipline's kinds are (`formats`, with the card that asks a new project's
kind: `opening`, and each kind's line, icon, and first library sections under
`kinds`), and where a setting of the app's Settings is added (`settings`).

## How a session happens

1. The user signs in on the site with Supabase Auth, which hands the browser an
   access token.
2. The studio asks the control plane for a session, with that token. The
   control plane asks Supabase who the token belongs to, then records the
   session through a database function that checks the user's credits, what is
   left of their plan's weekly allowance and their extra credits together (a
   first minute of every machine the account has open, the new one with them),
   and whether there is room, in one transaction. An account runs as many
   machines as its credits cover, in one project or many, unless an operator
   capped it (`profiles.max_sessions`, empty for none).
3. A job starts a Modal Sandbox for it, with only that user's directory of the
   workspace Volume mounted, and marks the session running when Selkies
   answers. A session beyond the deployment's capacity waits in a queue and
   starts when one ends.
4. The studio asks for a link and shows it on its Screen panel, in a frame: the stream, guarded by
   a path of the session's own and the Selkies session token, both in the link, with no cookie a
   frame would lose.
5. Once a minute the control plane charges every running session, stops the
   ones whose user ran out of credits, and closes the row of every Sandbox that
   ended itself: unused for ten minutes (the agent's own workspace, for five),
   stopped, or crashed. A machine's price
   is a whole number of credits an hour, what it costs Moody plus the margin
   of `compute`, and each minute is charged a sixtieth of it; credits are kept
   to three decimals, so the charge is exact. The agent's turns on Moody's key
   and its calls that spend (generation, treg, connectors, and a machine's
   relayed calls) are charged as they end at the margin of their item. Every
   charge takes what is left of the week's allowance of the account's plan
   first and its extra credits after (below, Stripe).

An agent does the same over MCP with an API key the user made in the
studio (Connect Claude), and has two tools more: running Python in the session's Blender,
and a screenshot of the result.

## Moody Studio

The Studio ([`STUDIO.md`](STUDIO.md), the plan and the API's contract) puts
projects around sessions. A user makes a project of a discipline of the
catalog, and talks with its agent: Claude, with tools to keep the project's
plan and library, generate images and video on fal.ai from the library's
reference images, start engines (sessions opened in the project's folder of
the user's workspace) and drive them, and save the project's documents to a
branch of its own in the GitHub repository the user linked. Each message runs one turn of the agent as a
Modal worker (`TurnWorker`), which writes what it does to the project's event
log as it goes; the page polls the log. The agent's loop is the Claude Agent
SDK: it hands jobs to subagents, opens a skill when the work calls for it,
asks the person before a step others see done in their name (a pull request,
a social post), never about spending, and keeps the conversation as
a session in the database, so a turn resumes on any machine. The mechanism is
in the docblocks of [`control/agent.py`](control/agent.py),
[`control/loop.py`](control/loop.py), and
[`control/service.py`](control/service.py). The agent's tools are in the
`control/agent_*.py` modules, one per concern, and its holds before a paid or
public action are in [`control/gates.py`](control/gates.py). Payments, the
ChatGPT and GitHub connections, socials, and ads are the service's
`control/service_*.py` modules.

Where the person asks for it by name, the agent writes a 3D scene, a shader
piece, or a visual that moves to sound in the Blood language, on its own or as
the simulation under Three.js, and publishes it as a page that runs in the
person's browser ([`skills/blood`](skills/blood/SKILL.md); the compiler and kit
its workspace holds are in [`addons/modal/blood`](../addons/modal/blood)).

By name too, it makes a video written in that language: with Bloodshot in any
style ([`skills/blood/references/bloodshot.md`](skills/blood/references/bloodshot.md)), or with Retina, a path
tracer, for 3D character and object films
([`skills/blood/references/retina.md`](skills/blood/references/retina.md)).

## Setting it up

**What to configure.** Each part below says how; this is the whole list.

1. A Supabase project with every migration in `supabase/migrations` run, in
   the order of their names, its Site URL and redirect URL, and the ways to
   sign in turned on.
2. The Modal Secret `moody`: at least `SUPABASE_URL`, `SUPABASE_SECRET_KEY`,
   `MOODY_SITE_URL`, and `MOODY_SECRET_KEY`, then whichever integrations are
   wanted (the table). The agent needs `ANTHROPIC_API_KEY` and nothing else:
   every other setting of its loop has a default.
3. A GitHub App, for "Connect GitHub": `GITHUB_APP_CLIENT_ID`,
   `GITHUB_APP_CLIENT_SECRET`, and `GITHUB_APP_SLUG`.
4. A GitHub OAuth App, for "Connect Epic": `EPIC_GITHUB_CLIENT_ID` and
   `EPIC_GITHUB_CLIENT_SECRET`. Optional: only Unreal listed as `byol` uses
   it (Unreal Engine, below).
5. A Discord application, for "Continue on Discord" in the Socials panel:
   `DISCORD_CLIENT_ID` and `DISCORD_CLIENT_SECRET`. Optional: without it a
   person connects a channel by pasting a webhook's address.
6. An Upload-Post API key, for Instagram, TikTok, YouTube, and X in the Socials
   panel: `UPLOAD_POST_API_KEY`. Optional: without it those networks are not
   offered.
7. The deploy, whose address is the apps' callback (`<api>/v1/github/callback`,
   `<api>/v1/epic/callback`, `<api>/v1/socials/discord/callback`) and
   `MOODY_API_URL`.
8. Stripe, to take payments: `STRIPE_SECRET_KEY`, and a webhook endpoint at
   `<api>/v1/billing/webhook`, made in the same mode as the key, whose signing
   secret is `STRIPE_WEBHOOK_SECRET`.
9. Netlify: `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, and
   `VITE_MOODY_API_URL`.
10. Resend, to mail customers their welcome, their receipts, and a failed
    payment: `RESEND_API_KEY` and `MOODY_MAIL_FROM`, on a domain verified in
    Resend (Mail, below). Optional: without both no mail is sent.

The order matters only in that the site needs the control plane's address and
both need the Supabase project.

**Supabase.** Create a project, open its SQL editor, and run the migrations of
[`supabase/migrations`](supabase/migrations) in the order of their names:
[`20261121000000_moody.sql`](supabase/migrations/20261121000000_moody.sql), then
[`20261124000000_studio.sql`](supabase/migrations/20261124000000_studio.sql),
which adds the Studio's tables and the private Storage bucket `library` its
media is kept in, then
[`20261125000000_github_app.sql`](supabase/migrations/20261125000000_github_app.sql),
which keeps the GitHub App's expiring tokens and adds the Epic connection, then
[`20261126000000_agent_loop.sql`](supabase/migrations/20261126000000_agent_loop.sql),
which adds what the agent's loop keeps: a project's session and its transcript
(`agent_transcripts`), and what the person no longer wants to be asked about
(`projects.permissions`), then
[`20261127000000_limits.sql`](supabase/migrations/20261127000000_limits.sql),
which lets an account set what one turn of the agent may spend and how many
steps it may take (`profiles.turn_budget_usd`, `profiles.turn_limit`), then
[`20261128000000_settings.sql`](supabase/migrations/20261128000000_settings.sql),
which keeps a person's name and the settings they changed (`profiles.name`,
`profiles.settings`), then
[`20261129000000_invites.sql`](supabase/migrations/20261129000000_invites.sql),
which adds the list of invites (`invites`, whose credits still set what an
invited account starts with), then `20261130000000_browser_engines.sql`,
`20261201000000_queued_messages.sql`, and `20261201000001_attachments.sql`,
each of which says at its top what it adds, then
[`20261202000000_linked_turn.sql`](supabase/migrations/20261202000000_linked_turn.sql),
which starts the agent's short turn when a project is linked to a repository,
then
[`20261203000000_many_machines.sql`](supabase/migrations/20261203000000_many_machines.sql),
which lifts the cap of one machine per account, then the later ones in date
order, each of which says at its top what it adds; the newest,
[`20261218100000_signup_grant.sql`](supabase/migrations/20261218100000_signup_grant.sql),
gives the free credits once per person and lets an operator exempt an account
from the plan (`profiles.plan_free`), after
[`20261218000000_guest_replies.sql`](supabase/migrations/20261218000000_guest_replies.sql),
which keeps a signed-out visitor's first reply for an hour under its caps
(`STUDIO.md`, "Contract: a signed-out visitor's first reply"). Among the later
ones,
[`20261220000000_catalog.sql`](supabase/migrations/20261220000000_catalog.sql)
adds the ready-made catalog: its packs and pieces (`catalog_packs`,
`catalog_assets`), read only by the control plane, their full-text search, and
the public Storage bucket `catalog` their files are served from, and
[`20261224000000_offers.sql`](supabase/migrations/20261224000000_offers.sql)
adds what is on offer: plans and their append-only price versions (seeded with
today's three plans at version 1, on the lookup keys their Stripe Prices
already carry), promotions and the Coupons made for them, perks, and the
offer settings. A control plane
deployed before it runs sells exactly what it sold before, from `catalog.json`,
and its admin's offer writes answer 503 until it is applied. Apply both before
deploying the control plane that reads them: without the first, every new
account starts with no credits.
[`20261229000000_weekly_allowance.sql`](supabase/migrations/20261229000000_weekly_allowance.sql)
turns a plan into a weekly allowance spent before the balance (below, Stripe):
each price version gets its `week_credits`, filled in for the versions already
there from their monthly credits times 12 over 52; apply it before deploying the
control plane that calls its functions (`moody_week`, `moody_refund`) and
reads its columns. It is safe under the control plane deployed before it, and
it rewrites no balance, so every balance stays as it is, now as extra
credits. A project that already ran the earlier ones runs
only those it has not. `github_app` deletes the GitHub connections an OAuth
App made before, whose users connect again. `agent_loop` drops
`agent_messages`, the conversation the agent replayed to the model before it
kept a session: what was said in a project stays in its event log, which the
page reads, and the first turn after the migration starts the project's
session with a recap of it. Run it with no turn running and deploy the control
plane with it, since each side needs the other. Under Authentication, set the
Site URL to the site's address and add
`<site>/app/` to the redirect URLs. Under its sign-in providers, turn on the
ways people may sign in: Google, GitHub, and email (a password or a magic
link). The sign-in dialog reads which are on from the project and offers those
and no other, so a project with Google alone shows one button. Leave "Confirm
email" on: an account's address is who it is to the team's apps, and the free
credits are given once per address, which holds only while a sign-up has to
prove it. Under Attack Protection, turn on captcha with Cloudflare Turnstile
and the same site's secret.

[`20270109000000_free_taste.sql`](supabase/migrations/20270109000000_free_taste.sql)
adds what an account on its free credits is given: the free videos claimed
(`free_clips`), the disposable mail domains the operator adds
(`blocked_mail_domains`), and the `free` model role. Until it runs, no free
video is opened and everything else works.

[`20270110000000_sketches.sql`](supabase/migrations/20270110000000_sketches.sql)
adds the instant sketch drawn beside a visitor's first reply (`STUDIO.md`,
"Contract: the instant sketch"): the event kind `sketch`, and the column of a
reply that holds its sketch until the project that claims it takes it. The table
`sketches` and `moody_sketch_admit`, which it also makes, serve nothing. Until it
runs, no sketch is drawn and everything else works; the log says so once.

**Sign-up is open.** Anyone who signs in gets an account, with the catalog's
`signup_credits` once per person (`STUDIO.md`), none for an address at a
disposable mail domain. To refuse one more domain, subdomains with it, add it
in lowercase to `blocked_mail_domains` in the table editor. The vendored list
(`control/disposable_domains.txt`) is
[disposable-email-domains](https://github.com/disposable-email-domains/disposable-email-domains)'
blocklist, under CC0 1.0 (`third-party/disposable-email-domains/LICENSE.txt`);
replace the file with a newer copy of `disposable_email_blocklist.conf` to
update it. An invite still sets what an
account starts with where that is not the sign-up credits; leave `credits`
null for those:

```sql
insert into invites (email, credits, note) values ('mara@example.com', 1000, 'first testers');
```

It is read once, when the person first signs in. An account opens cloud
engines and video with a plan, or once credits are granted to it (the admin
page's grant) or bought; the free sign-up credits open only what `catalog.json`'s
`free` names (below, `STUDIO.md`), and the
agent's own workspace needs only credits. To let an account open them with
none of these (a tester, a partner), set its `profiles.plan_free` in the table
editor. Until Stripe's keys are in the
Secret below, no account is asked for a plan.

**Modal.** Edit the Secret named `moody` (the deploy below needs it to exist)
and set:

| Variable | Value |
| --- | --- |
| `SUPABASE_URL` | The project's URL |
| `SUPABASE_SECRET_KEY` | Its secret key (`sb_secret_...`; a legacy `service_role` key works too), which never leaves this Secret |
| `MOODY_TIERS` | The tier ids users may start, `cpu` unless set; add `builder`, the machine without a GPU Unreal Engine starts on, and `t4,l4,a10` once the Modal account can start GPUs. Without `builder`, Unreal starts on the cheapest GPU tier listed |
| `MOODY_PLAY_URL` | The play site's address the shared Unreal games' pages send players to, Modal's own address of the `play` function unless set. Pin it to that address before attaching a custom domain, and change it to `https://<domain>` once `<domain>/healthz` answers `ok` |
| `MOODY_CAPACITY` | Sessions that may run at once across all users, `10` unless set; more are queued |
| `MOODY_SITE_URL` | The site's address, which a finished payment returns to; without it no payment is taken, as without Stripe's keys |
| `MOODY_PIN_REGIONS` | `false` to let Modal place every session; unset, a session whose user picked a region is pinned to it, which Modal bills at a higher rate, and one left on automatic is not |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | Stripe's secret key and the signing secret of the webhook endpoint made in the same mode (test or live), to sell plans and top-ups (below); without both, or without `MOODY_SITE_URL`, every billing route answers 503 |
| `RESEND_API_KEY`, `MOODY_MAIL_FROM` | Resend's API key (`re_...`, with sending access) and who Moody's mail is from, such as `Moody <hello@moody.tools>`, on a domain verified in Resend (Mail, below); without both, or without `MOODY_SITE_URL`, no mail is sent. The key never leaves this Secret |
| `MOODY_ALERT_EMAIL` | The operator's own address, mailed when the workspace Volume fills up (Storage, below); without it, or without mail, the control plane's log says so instead. Customers are never told |
| `MOODY_CHECKOUT_TERMS` | `1` to have a plan's Checkout ask the buyer to accept the terms of service; set a terms of service URL in Stripe's public details first, since Stripe refuses the request without one. Off unless set; the offer's terms are linked on the Checkout page either way |
| `ANTHROPIC_API_KEY` | The Anthropic API key the Studio's agent runs on; without it a message to the agent is refused with 503. Its default model, Claude Opus 5.6, needs the key's organization to keep 30-day data retention (not zero data retention) |
| `MOODY_AGENT_MODEL` | The agent's model, `claude-opus-5-6` unless set, which plans the work and checks it, for a person who chose none. The default model picked in the admin page (`/admin/`, Agent models) comes first, then this, then the catalog's `agent.default_model`; one that is not on offer falls through to the next. On offer are the catalog's models and, with `ANTHROPIC_API_KEY`, each newer Claude model that Anthropic's list says the key reaches and OpenRouter's public list prices |
| `MOODY_AGENT_MODEL_BALANCED`, `MOODY_AGENT_MODEL_LIGHT` | The models a subagent runs on when its definition says `model: balanced` or `light`, `claude-sonnet-5-6` and `claude-haiku-5-5` unless set; `inherit` is the agent's own. The builder model picked in the admin page comes before `..._BALANCED` |
| `MOODY_AGENT_FALLBACK_MODEL` | A model the loop asks instead where the agent's own is overloaded or declines a request; none unless set |
| `MOODY_AGENT_EFFORT` | How hard the model works on each step: `low`, `medium`, `high`, `xhigh`, or `max`; `high` unless set |
| `MOODY_OPENING_EFFORT` | How hard it works, instead, while a film's, commercial's, series', or music video's ideas are still being found, in the same words; `medium` unless set, and never above `MOODY_AGENT_EFFORT` |
| `MOODY_AGENT_THINKING` | `false` to run the agent without thinking; unset, it thinks as much as a step needs and the conversation shows a summary |
| `MOODY_TURN_BUDGET_USD` | What one turn may spend on the model, in dollars as the loop prices it, for an account that has not set its own in the app; `15` unless set. Generation and engines are not in it |
| `MOODY_TURN_LIMIT` | The most steps one turn may take, for an account that has not set its own; `200` unless set |
| `MOODY_TURN_BUDGET_MAX_USD`, `MOODY_TURN_LIMIT_MAX` | The most an account may set either limit to, `100` dollars and `1000` steps unless set. A default above its ceiling runs at the ceiling. All four are positive: a deployment that wants turns to run further raises the ceilings |
| `MOODY_APPROVAL_SECONDS` | How long a step waits for the person's approval before the agent is told to end its turn and ask, `600` unless set. A waiting turn holds its worker |
| `ANTHROPIC_BASE_URL` | Where the loop reaches the Messages API where not Anthropic's own address: a proxy that holds the key, in which case `ANTHROPIC_API_KEY` is whatever the proxy takes |
| `MOODY_LOOP_ENV` | Variables of this Secret, comma-separated, the loop's program also gets (a proxy's address, a certificate bundle). It gets `ANTHROPIC_API_KEY` and nothing else of the Secret unless named here |
| `MOODY_LOOP_ROOT` | Under which a turn's working directory is made, `/tmp/moody-loop` unless set. The loop keys a project's session by that path, so changing it starts every project's conversation anew |
| `MOODY_LOOP_CLI` | The `claude` program the loop runs, where not the one the SDK's package carries |
| `FAL_KEY` | fal.ai's key, for the agent's image, video, and sound generation; without it those tools say generation is not configured. It also draws a visitor's instant sketch, on Moody's account and charged to nobody (the catalog's `sketch`, and the admin page's dial "Sketch for visitors") |
| `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET` | The client ID and a client secret of the GitHub App users connect their accounts through (below) |
| `GITHUB_APP_SLUG` | That app's name in its address, `https://github.com/apps/<slug>`, where "Don't see your repository?" sends a user to install it |
| `EPIC_GITHUB_CLIENT_ID`, `EPIC_GITHUB_CLIENT_SECRET` | The client ID and a client secret of the OAuth App that reads packages, through which a user's own copy of Unreal Engine is pulled (below) |
| `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET` | The client ID and secret of the Discord application through which a person picks a channel for a project's socials on Discord's own page (below); without them a channel is connected by its webhook's address. Socials need `MOODY_SECRET_KEY`, which seals each channel's webhook |
| `UPLOAD_POST_API_KEY` | Upload-Post's API key, through which a project connects and posts to Instagram, TikTok, YouTube, and X (below); without it those networks are not offered. It never leaves the control plane |
| `PIPEBOARD_PARTNER_KEY` | Pipeboard's partner key, through which a project connects its Meta Ads and Google Ads accounts and its agent reads and manages them (below); without it ads are not offered. It never leaves the control plane |
| `MOODY_ADS_FOR` | Who those ads are for once the key is set: `everyone`, unless set, or `team`, the accounts of `MOODY_TEAM_EMAILS` alone. Any other word stops the service from starting |
| `MOODY_SECRET_KEY` | A long random string (`python -c 'import secrets; print(secrets.token_urlsafe(48))'`) that signs GitHub's `state` and encrypts the tokens GitHub grants and the Anthropic keys people bring (`STUDIO.md`). Changing it disconnects every GitHub and Epic connection, which their users connect again, and drops every person's own Anthropic key, whose turns run on Moody's key until they add it again, and every person's ChatGPT plan, which they connect again, and every account's secrets, which their agents no longer get until they are set again, and starts the count of who had the free credits anew, since inboxes and networks are kept as hashes under it. Without it, nobody can bring their own key, connect a ChatGPT plan, or keep a secret, and no signed-out first reply is written |
| `MOODY_TURNSTILE_SECRET`, `MOODY_TURNSTILE_SITE_KEY` | The secret and the public site key of a Cloudflare Turnstile site for the site's domain. With both (and `MOODY_SECRET_KEY`), a signed-out visitor's first prompt is answered before they sign in (`STUDIO.md`); without either, the page asks them to sign in first. The site key is served to the page by `/v1/health` |
| `MOODY_GUEST_HOUR_CAP`, `MOODY_GUEST_DAY_CAP` | A network's signed-out first replies an hour and a day, `3` and `10` unless set |
| `MOODY_SCHEDULE` | Whether scheduled tasks that are due are run (`STUDIO.md`), on unless set to `0` or `false` |
| `MOODY_GUEST_DAY_USD` | What the signed-out first replies may cost across everyone in a day, in dollars, `25` unless set |
| `MOODY_SIGNUP_GRANTS_PER_NETWORK` | How many new accounts from one network a day are given the sign-up credits, `3` unless set |
| `MOODY_TEAM_EMAILS` | The accounts, by email and comma-separated, that may start apps of status `team` (Nuke), connect ad accounts while `MOODY_ADS_FOR` is `team`, and connect their own ChatGPT plan (`STUDIO.md`); an account outside the list connects a plan once an operator marks it: `update public.profiles set chatgpt_plan = true where email = '...'` |
| `MOODY_NUKE_SEATS` | Nuke sessions that may be open at once across all users, `2` unless set: the seats its license has |
| `MOODY_WORKSPACE_CAPACITY` | The agents' workspaces that may run at once across all users, `50` unless set, apart from `MOODY_CAPACITY`; more are queued |
| `MOODY_WORKSPACE_PER_ACCOUNT` | The workspaces one account's agents may have open at once, one per project, `5` unless set |
| `MOODY_WORKSPACE_START_SECONDS` | How long an agent's tool waits for its workspace to come up, `300` unless set |
| `MOODY_WORKSPACE_COMMAND_SECONDS` | The longest one command of the agent's `workspace` tool may run, `1800` unless set |
| `MOODY_API_URL` | The API's own address, where GitHub's callbacks should not be built from the address a request arrives at |
| `MOODY_PREVIEW_MAX_MB` | The largest copy of a file, in megabytes, the agent's `preview` puts in a conversation, `50` unless set; a larger one is refused |
| `MOODY_PREVIEW_ORIGINAL_MAX_MB` | The size over which a preview is a lighter copy the engine encodes rather than the file itself, `8` unless set |
| `MOODY_PREVIEW_MAX_FILES` | The files one preview may show, `12` unless set |
| `MOODY_STORAGE_FILE_MB` | The largest file, in megabytes, storage keeps, `50` unless set (the free Supabase plan's); a video or sound over it is encoded again to fit before it is stored |
| `MOODY_TRANSFER_MAX_MB` | The largest file or folder, in megabytes, `engine_send` carries between two running engines, `4096` unless set |

**GitHub.** "Connect GitHub" is a GitHub App's user authorization, and the
repositories a user can pick are those the app is installed on that they can
reach. On GitHub, open Settings (of the organization that should own the app,
or of a user), Developer settings, GitHub Apps, New GitHub App, and fill in:

| Field | Value |
| --- | --- |
| GitHub App name | The name users see when they authorize and install it, such as `Moody Studio` (34 characters at most, unique on GitHub). Its address, `https://github.com/apps/<slug>`, names the slug |
| Homepage URL | The site's address |
| Callback URL | `<api>/v1/github/callback`, with the API's address the deploy below prints |
| Expire user authorization tokens | On (the default): a token lasts eight hours and is renewed with a refresh token that lasts six months |
| Request user authorization (OAuth) during installation | On: whoever installs it is connected too. GitHub then sends them to the callback URL and lets no Setup URL be set |
| Enable Device Flow | Off |
| Setup URL, Redirect on update | Empty, off |
| Webhook, Active | Off: Moody reads installations when a user lists them |
| Repository permissions | Contents: Read and write. Pull requests: Read and write. Checks: Read-only. Commit statuses: Read-only. Metadata: Read-only (GitHub selects it). Everything else: No access |
| Organization and account permissions | No access |
| Where can this GitHub App be installed? | Any account, so every user and organization can install it on their own repositories |

This link opens GitHub's form with the fields above filled in, for the
deployment at `gus-65846--moody-control-api.us-east.modal.run` (change the
name if GitHub says it is taken; an organization's form is
`https://github.com/organizations/<org>/settings/apps/new` with the same query):

```text
https://github.com/settings/apps/new?name=Moody%20Studio&description=Connect%20GitHub%20to%20Moody&url=https%3A%2F%2Fmoody.tools&callback_urls[]=https%3A%2F%2Fgus-65846--moody-control-api.us-east.modal.run%2Fv1%2Fgithub%2Fcallback&request_oauth_on_install=true&setup_on_update=false&public=true&webhook_active=false&contents=write&pull_requests=write&checks=read&statuses=read&metadata=read
```

Create it, then copy its Client ID to `GITHUB_APP_CLIENT_ID`, generate a client
secret and copy it to `GITHUB_APP_CLIENT_SECRET`, put the slug in
`GITHUB_APP_SLUG`, and set `MOODY_SECRET_KEY`. No private key is needed: the
control plane only acts as users, with their own tokens. A user connects from
Settings, Connections, or a project's Environment panel; where the app is
installed nowhere their account reaches yet, GitHub goes on from approving to
choosing the repositories (all, or some) before sending them back. A
repository the list lacks later is one the app is not installed on, and "Don't
see your repository?" and "Add repositories" open the app's installation
page, where the user installs it on their account or an organization, picking
its repositories. A member of an organization who may not install apps there
sends a request from the same page, which emails the organization's owners; an
owner approves once, and the repositories appear for everyone in it who can
reach them. The app makes no repositories (it asks for no Administration
permission): the studio sends a user to GitHub's own page for a new one.

An app made before pull requests needs those three permissions added on its
page (Permissions & events); each account that installed it then accepts them
under Settings, Applications, before the agent can open, read, or merge a pull
request there.

The agent saves only to a branch of its own (`moody/...`), opens a pull request
from it when the person asks, and merges it only when the person says so and
every check on its head passed. An Unreal engine
of a project linked to a repository clones it as it starts: the control plane
refreshes the user's token where it has less than seven hours left and hands
it, with the repository, its branch, and the user's name and noreply address,
to that engine's Sandbox in an ephemeral Secret of its start alone. The token
is in no row, event, or log.

**Epic.** Only for Unreal listed as `byol` (Unreal Engine, below). Pulling a user's own copy of Unreal Engine from
`ghcr.io/epicgames/unreal-engine` takes a token that reads packages across
GitHub, which a GitHub App's token cannot (the app is not installed on
EpicGames), so "Connect Epic" is a small OAuth App of its own that asks for
`read:packages` and nothing else. Open Settings, Developer settings, OAuth Apps,
New OAuth App, and fill in:

| Field | Value |
| --- | --- |
| Application name | The name users see when they authorize it, such as `Moody Studio: Unreal Engine` |
| Homepage URL | The site's address |
| Authorization callback URL | `<api>/v1/epic/callback` |
| Enable Device Flow | Off |

Register it, copy its Client ID to `EPIC_GITHUB_CLIENT_ID`, and generate a
client secret for `EPIC_GITHUB_CLIENT_SECRET`. The scope is asked for at each
authorization; nothing on the app sets it. An OAuth App an earlier deployment
used for `GITHUB_CLIENT_ID` asked for `repo` too: make a new one for Epic, and
delete the old one (its page, Advanced, Delete application) with any
`moody-ghcr-<user id>` Secret it left in Modal.

**Discord.** A project's Socials panel connects a Discord channel for that
project's agent to post to, on Discord's own page where the deployment has a
Discord application; the channel is that project's alone, and the person's
other projects offer it in their connect dialog, added there in one click
(STUDIO.md, Socials). The one redirect serves every project, which the signed
state names. In the
[Developer Portal](https://discord.com/developers/applications), New
Application, named as people should see it on Discord's page (its name is the
webhook's in the channel); under OAuth2, add the redirect
`<api>/v1/socials/discord/callback`, copy the Client ID to `DISCORD_CLIENT_ID`,
and reset the secret for `DISCORD_CLIENT_SECRET`. It needs no bot and no
review: it asks for the `webhook.incoming` scope, which lets it post to the one
channel the person picks, and `guilds`, which reads the name of the server that
channel is in once to name the social, and nothing else of their account.

**Instagram, TikTok, YouTube, and X.** A project's Socials panel connects these
through [Upload-Post](https://upload-post.com), which holds the platforms'
sign-ins and posts with them. In Upload-Post's dashboard, create an API key
and set it as `UPLOAD_POST_API_KEY`; nothing else is registered, and no
redirect is set up, since Upload-Post's connect page returns the person to the
page they left. Moody makes one Upload-Post profile per project that connects
one of these networks (`moody-<project id>`) and deletes it with the project,
so the plan's profile limit is the number of projects that can post there at
once: where it is reached, connecting is refused with that said. An account
signed in to on one project's profile is offered to the person's other projects
to sign in to again there, never copied. The plan also
decides which networks a profile may connect (TikTok, for one, is not on every
plan), which Upload-Post's own refusal says, and how many X posts a day it
allows; Upload-Post also strips links from X posts unless the plan has its X
Links add-on.

**Meta Ads and Google Ads.** The Socials panel's Ads group connects these
through [Pipeboard](https://pipeboard.co)'s Partner Program, which holds the
ad platforms' sign-ins and serves an MCP server for each that the project's
agent calls. Set the partner key from its portal as `PIPEBOARD_PARTNER_KEY` in
the `moody` secret, with
[`20270102000000_ads_forgotten.sql`](supabase/migrations/20270102000000_ads_forgotten.sql),
[`20270105000000_ads_department.sql`](supabase/migrations/20270105000000_ads_department.sql),
and [`20270106000000_ads_empty_reading.sql`](supabase/migrations/20270106000000_ads_empty_reading.sql)
applied first; nothing else is registered. The key opens ads to every account;
`MOODY_ADS_FOR=team` in the same secret keeps them to the team's accounts
(`MOODY_TEAM_EMAILS`) and leaves everyone else as if there were none.
Moody makes one Pipeboard user per
project that connects an ad account (`moody-<project id>`) and keeps its id. A
person signs in in another tab and the studio reads what they connected once
they are back. Disconnecting an account keeps a mark of its id alone, so it
stays away until the platform is connected again, and deleting the project
removes Moody's record of both, while the sign-in stays at Pipeboard until the
person revokes it on the platform. A user without a paid slot has 30 commands a
week at Pipeboard. What its Partner API answers, and what is not yet observed,
is in `control/pipeboard.py`'s docblock.

**Unreal Engine.** Moody's Unreal engine is a fork of Unreal Engine that is
independently maintained. Moody hosts it under Epic's Unreal Engine EULA dated
2026-12-10: people use it under Moody's own Terms, and each person agrees to
Epic's license on the page before their first export, a publish or share of a
game made with it (`POST /v1/me/licenses/unreal`, kept in
`license_acceptances`; `UNREAL.md`,
Epic's license, says what Moody does toward the license's conditions and what
the operator still has to settle before offering it, the Release Form among
them). The catalog offers it as `available`: anyone the deployment admits
starts it with the editor installed. What each user needs:

1. Nothing of Epic's to use the editor: no Epic account and no sign-in.
2. Their agreement to Epic's license, given once in the studio before their
   first publish or share of an Unreal game, and again when Epic's text
   changes (`UNREAL_LICENSE_VERSION`).
3. An Epic account only if they want their own Fab library, signed in to in
   Firefox on the machine's desktop; Moody needs none.

What the deployment needs: the editor, made once by an operator from Epic's
Linux download in an Unreal session and kept on the workspace Volume
(`selkies-modal unreal-editor`; `UNREAL.md`, The editor, installed), which
every Unreal image unpacks. Listing Unreal as `byol` instead brings back the
per-person route, where each person's editor comes from Epic's registry on
their own linked Epic account: the launcher's `unreal_image(registry_secret,
version)` in `addons/modal/sandbox.py`, which pulls Epic's image with the
user's own named Modal Secret and layers the session, Blender, and the bridge on
it; until it is there, an Unreal start fails saying so. The control plane keeps
that Secret, `moody-ghcr-<user id>` (`REGISTRY_USERNAME` and
`REGISTRY_PASSWORD`, the login and token of the user's Epic connection),
writing it before each Unreal start on a linked account and when the user
connects Epic again, and deleting it when they disconnect Epic; a named Secret
keeps the layer that pulls the engine cached
per user, where one made for each start would pull it again every time.

Either way, Unreal Engine runs on the `builder` tier, which has no GPU, and
opens a project there with no picture of the editor, with Moody's engine
plugin (`addons/modal/unreal/plugin`, built into the image) serving the
agent's tools; the deployment lists `builder` in `MOODY_TIERS` for that. The
Unreal Editor's picture needs a GPU tier with NVENC, where the editor renders
off screen on the GPU and streams itself; the person opens it on request,
which moves the project to that machine (`UNREAL.md`, Building without a
picture). In the editor, Blender's Send to Unreal asks it to import through
its Python Editor Script Plugin and Remote Control API plugin, with
`addons/modal/unreal/DefaultRemoteControl.ini` in the project's `Config`
folder (`addons/modal/unreal/send_to_unreal.py`). What is open with Epic before the
editor is offered to the public is listed in `UNREAL.md`, Epic's license.

Then deploy, and build every engine's session image:

```bash
addons/modal/selkies-modal modal deploy moody/control/app.py
```

To serve the shared Unreal games at a domain of your own (`play.moody.tools`),
deploy with `MOODY_PLAY_DOMAIN` set to it in the shell that deploys (not the
Secret: Modal reads it as it registers the `play` function), after pinning
`MOODY_PLAY_URL` above to Modal's address so no player is sent to the domain
before it answers. The domain is added and verified in the Modal workspace's
settings (Custom Domains) first, with the DNS records Modal shows; a deploy
naming a domain the workspace has not verified fails. Once
`https://<domain>/healthz` answers `ok`, set `MOODY_PLAY_URL` to
`https://<domain>`. Deploying without it serves the site at Modal's address
alone.

```bash
addons/modal/selkies-modal build
```

Modal builds an engine's image the first time a session asks for it, so after
any change under `addons/modal` the first person to start each engine would
wait a minute or more for the build. `build` makes all of them at once, in
parallel, and returns at once for those already built; run it after every
deploy that touches `addons/modal`.

The deploy prints the API's address. A change to the Secret reaches new
containers; deploy again to have it take effect at once.

**The ready-made catalog.** It starts empty, and the Studio works without it.
To fill it, put a staging folder (its `index.json` beside each piece's `.glb`
and `.webp`, as `STUDIO.md`'s "Publishing the ready-made catalog" lays out) on
the workspace Volume, then publish it:

```bash
addons/modal/selkies-modal modal volume put selkies-workspace <staging folder> catalog/<date>
addons/modal/selkies-modal modal run moody/control/app.py::publish_catalog --folder catalog/<date>
```

It checks the whole folder before it uploads anything and prints every problem
it finds; run again, it changes nothing. The files are third-party pieces, so
they stay in the staging folder and the bucket, never in this repository.

The control plane's image installs ffmpeg beside its Python packages: a turn's
worker makes with it the small pictures the agent looks at what it generated
or at the library by (`control/looking.py`). A worker without ffmpeg still
runs; a look then says no picture could be made.

**Stripe.** Moody sells its plans as subscriptions, by the month or the year,
at the current version of each plan's price (`control/offers.py`; the admin's
Offers page writes them, and with an empty or not-yet-migrated `plans` table
the catalog's `plans` at version 1), and its `credit_packs` as top-ups, which
only an account with an active plan may buy.
Nothing is set up in Stripe's dashboard but three things: the secret key, as
`STRIPE_SECRET_KEY` in the Modal Secret `moody`, a webhook endpoint, and one
Checkout setting. The
control plane makes each plan's Product, each version's monthly and annual
Price, each running promotion's Coupon, and the customer portal's configuration
through the API the first time it needs them, and finds them again after
(`control/billing.py`); the admin's Offers page has a button that makes them all
at once and reports any Stripe refuses, which is where a restricted key missing
a permission shows; it also reads the account's webhook endpoints and reports
any event below the endpoint at `<api>/v1/billing/webhook` does not send. Each
plan has a Product per interval: `moody-plan-<id>` for its monthly Prices (the
one today's subscribers' Prices are on) and `moody-annual-<id>` for its annual
ones, so a promotion's Coupon applies to the Prices of the interval it was made
for and no other, and the portal lists both, ten Products at most, which the
Offers page keeps the plans within. A restricted key needs write access to
Products, Prices, Coupons, Customers, Checkout Sessions, and Customer portal
(billing portal configurations and sessions), and read access to
Subscriptions, Subscription Schedules, Invoices (which covers invoice
payments), Charges, Disputes, and Webhook Endpoints. In Workbench, Webhooks,
create an event destination for your account, with snapshot events (of any API
version: only an event's type and its object's id are read), at
`<api>/v1/billing/webhook`, sending exactly these events, the list
`billing.EVENT_OBJECTS` holds:

- `checkout.session.completed`
- `checkout.session.async_payment_succeeded`
- `customer.subscription.created`
- `customer.subscription.updated`
- `customer.subscription.deleted`
- `charge.refunded`
- `charge.dispute.created`
- `charge.dispute.closed`
- `invoice.paid`
- `invoice.payment_failed`

The last two send mail alone (Mail, below), and are taken and left unread
while mail is off. An endpoint made before them does not send them: add both
to it in Workbench. The Offers page's button reports them missing until then;
it only reports, and never changes the endpoint.

A refund or a dispute made in Stripe moves no credits and no allowance: a
refund in full or a dispute closed lost is recorded against its invoice
(`payment_reversals`) and logged as a WARNING naming it, and a partial refund
or a dispute just opened is logged as a WARNING alone, for you to adjust the
account by hand.

Make it in the same mode as the secret key, a sandbox's for a test key
(`sk_test_`, `rk_test_`) and live mode's for a live one (`sk_live_`,
`rk_live_`): its signing secret (`whsec_...`) is `STRIPE_WEBHOOK_SECRET` in the
same Secret, and each mode's endpoint has its own. An event from the other mode
than the key is answered 500 and logged as an ERROR saying the two are in
different modes, so Stripe keeps retrying it and its dashboard shows the
endpoint failing until the secret is replaced. In Settings, Checkout and Payment
Links, also turn on limiting customers to one subscription, redirecting to
`<site>/app/?settings=billing`: a plan's checkout already expires any other
open one of the account's and lasts half an hour, and Stripe's setting turns a
customer who already has a subscription away from another checkout, which
covers two opened at the same moment. Two subscriptions paid anyway are both
settled, and a WARNING names them for you to cancel and refund one. A Stripe
call that fails a request or an event is logged as a WARNING with its status,
Stripe's reason, and its request id, which finds it in Stripe's request log.

An event only tells the control plane what to read: it retrieves the
checkout or subscription from Stripe in the one API version it pins
(`2026-11-18.endive`) and settles it as the page's return from Stripe does
(`POST /v1/billing/sync`), so a plan shows before its webhook arrives and an
event delivered twice grants nothing twice. An invoice's event is read the same
way, for its mail alone. Any other event is taken and left.

A plan is a weekly allowance, not credits into the balance: each week it gives
its version's `week_credits` (Lite 462, Plus 2,423, Ultra 5,077 in the
catalog), counted in seven-day weeks from when the subscription began
(Stripe's `start_date`), so the reset comes at the same moment every week. A
charge takes what is left of the week's allowance first and the extra credits
(the balance: top-ups, your grants, and sign-up and invite credits) after, and
the ledger keeps which part came from where; an allowance unused at the end of
its week is gone. A perk's free room comes before both, and what it covers
never counts against the week. The page shows the week as a percent used and
when it resets (`GET /v1/me`'s `usage`). An allowance holds while the
subscription is active, trialing, or past due, and is the same for a monthly
and an annual subscription. A switch up takes effect at once with its
proration invoiced and gives the new version's allowance at once, keeping what
the week already used; a switch down, or to a shorter interval, waits for the
end of the period. No invoice grants credits, promoted or not. A top-up grants
its pack's credits once, when its payment succeeds (later, for a bank debit).
A canceled plan ends the allowance and keeps the extra credits.

A promotion's Coupon is chosen by the control plane, never the page, carries
the offer's sentence and a link to its terms on the Checkout page, and stops
being redeemable an hour after the promotion ends. To have Checkout also ask
the buyer to accept the terms, set a terms of service URL in Stripe's public
details first, then `MOODY_CHECKOUT_TERMS=1` (Stripe refuses the request
without the URL). A subscriber who switches a promoted plan to the other
interval, or to a plan the promotion does not cover, pays that Price in full:
the Coupon stays on the subscription but applies only to the Products it was
made for, and discounts them again within its months if they switch back. A
promotion with a redemption limit stops at its count of redemptions: Checkout
refuses it at the limit before asking Stripe, and a Coupon Stripe holds spent
is never replaced.

A promotion takes either a percent off every plan it covers or a fixed monthly
price for each plan (`$20` for a plan listed at `$30`, for its first months).
A fixed-price promotion is monthly alone and has a Coupon per plan, taking a
fixed amount off that plan's monthly Product: the list price less the promotion's
price. When a plan's list price changes, the next checkout makes that plan a new
Coupon for the new difference, and subscribers already on the old one keep it;
a plan whose list price falls to its promotion's price or under drops out of
the promotion and is sold at its list price. A fixed-price promotion needs the
migration `20261225000000_fixed_price_promotions.sql`; the control plane
refuses to make one before it is applied and serves percent promotions either
way.

[`20261228000000_chatgpt_plan.sql`](supabase/migrations/20261228000000_chatgpt_plan.sql)
adds a person's own ChatGPT plan (`STUDIO.md`): one connection per account
(`chatgpt_connections`), the lease its token's refresh runs under, and the mark
by which an operator lets an account connect one (`profiles.chatgpt_plan`).
Apply it before deploying the control plane that reads it: without it, the
account of every address in `MOODY_TEAM_EMAILS` fails to load.

[`20261231000000_signup_source.sql`](supabase/migrations/20261231000000_signup_source.sql)
adds where an account came from (`control/signup_source.py`): one row per
account in `signup_sources`, holding what its browser saw on first landing on
the site (the referring site's host, the `utm_source`, `utm_medium`,
`utm_campaign`, and `ref` tags, the path it landed on, and when) and how the
person said they found Moody, one of the catalog's `signup_sources`, or that
they skipped the question. The page sends both after sign-in
(`POST /v1/me/source`); the control plane cleans every value, keeps an arrival
only where the browser recorded it before the account was made (its time no
later than the account's making plus ten minutes), keeps the first such
arrival and the first answer or skip, and answers whether the person was asked,
as `GET /v1/me`'s `source` does. The operator's users table shows each
account's row and a tally of the answers (`GET /v1/admin/users`'s `source` and
`sources`). Without the migration nothing is kept and the page never asks.

[`20270108000000_agent_controls.sql`](supabase/migrations/20270108000000_agent_controls.sql)
keeps what the operator sets of the agent on the admin page's Agent view
(`STUDIO.md`, The operator's settings for the agent): one row per save in
`agent_controls`, which nothing changes or deletes after. Without it the agent
runs as shipped, and the view shows everything and tries requests but cannot
save.

[`20270109120000_scheduled_tasks.sql`](supabase/migrations/20270109120000_scheduled_tasks.sql)
adds scheduled tasks (`STUDIO.md`, `control/schedule.py`): what a person asked to
have done at a time (`scheduled_tasks`) and each time it was due
(`scheduled_runs`). It can be applied before the control plane that reads it,
since the one deployed keeps working on it. Without it the scheduled routes answer
503 and nothing is run.

**Mail.** Moody mails a customer four times, through Resend
(`control/mail.py`): a welcome when a new account is first read, if the
auth server holds its sign-in address confirmed; a receipt for every payment of
more than nothing, of three kinds: a plan's invoice Stripe holds paid (a new
plan's first payment, a renewal, or a switch up's proration), and a paid
top-up, which makes no invoice, so its receipt is sent when its Checkout is
settled, names the pack as Checkout does ("1,000 Moody credits"), carries no
invoice number, and links to Billing; and a note when a
renewal's or a switch's payment fails, with a button to Billing
(`<site>/app/?settings=billing`); a first payment declined at Checkout gets
none, since the person is there to see it; and a note when a scheduled task paused itself or a one-off did not go out (`control/schedule.py`), once for that run. Each goes to the account's own
sign-in address, and once: a row of `mail_sends` claims each mail by its
template and its key (the account, the invoice, or the top-up's Checkout)
before Resend is asked, and
keeps no address and no part of the mail. A mail Resend refuses (a key or a
domain it does not accept) is marked failed and logged as an ERROR; one it
could not take yet (its rate limit, its own error) answers an invoice's event
with 502, so Stripe delivers it again; a top-up's receipt never fails its
settling, so its credits are granted whatever mail does, and the next of
Stripe's deliveries or the person's return to the app tries it again. Every mail is dark like the app, with the
wordmark at its head (`web/public/logos/moody-mail.png`, served from the site),
and ends with why it was sent and the postal address (`mail.POSTAL_ADDRESS`).
A fifth goes to the operator and to no customer (Storage, below). To see all
five with invented data, run
`python -c "import mail; mail.write_samples('/tmp/moody-mail')"` in `control/`
and open the files it writes.

To turn mail on:

1. Make a Resend account, and under Domains add the domain the mail is from
   (`moody.tools`, or a subdomain of it such as `mail.moody.tools`).
2. Add the DNS records Resend lists for it at the domain's DNS host: the DKIM
   record (a `TXT` at `resend._domainkey`), and the SPF `TXT` and `MX` records
   of the sending subdomain Resend names (`send` unless changed). Add a DMARC
   record (`TXT` at `_dmarc`, `v=DMARC1; p=none;` to begin with) if the domain
   has none. Wait for Resend to show the domain verified.
3. Under API Keys, create a key with sending access only, limited to that
   domain, and put it in the Modal Secret `moody` as `RESEND_API_KEY`, with
   `MOODY_MAIL_FROM` set to the sender (`Moody <hello@moody.tools>`). The
   sender's mailbox need not exist for Resend to send, but a reply goes there.
4. Apply
   [`20270101000000_mail_sends.sql`](supabase/migrations/20270101000000_mail_sends.sql);
   without it no mail is sent and a WARNING says the migration has not run.
5. Add `invoice.paid` and `invoice.payment_failed` to the Stripe webhook
   endpoint (Stripe, above), and restart the service.

**The owner's daily report.** `control/report_app.py` is a Modal app of its own
that mails one address once a day (07:43 in the zone it names): the sign-ups,
the people who wrote and how many messages, the share of requests that were
delivered, each person's outcome and mood, and what Stripe took
(`control/daily_report.py`). The share, the mood, and the reasons are a model's
reading of each conversation, a cent or two a person. It changes nothing in the
database and is apart from the control plane, so neither's deploy touches the
other. To turn it on, make the Modal Secret `moody-report`, whose
`MOODY_REPORT_TO` is exactly one address and whose
`MOODY_REPORT_TEAM_DOMAINS` lists, with commas, the mail domains whose accounts
are the team's and are left out, then deploy it:

```bash
addons/modal/selkies-modal modal deploy moody/control/report_app.py
```

`modal run moody/control/report_app.py::preview` prints the report and sends
nothing.

**Storage.** Every account's files are on one Modal Volume, `selkies-workspace`,
a version 1 Volume with room for 500,000 files and folders; when it is full, no
project can save a new file. `watch_storage` in `control/app.py` checks it once
an hour (`control/storage_watch.py`) and mails the operator, at
`MOODY_ALERT_EMAIL`: a notice from 70% full, again each week, and a mail marked
URGENT from 85%, every day, each naming the projects that hold the most. Once a
day it counts the bytes too, and mails at the same shares of the 1 TiB a month
Modal stores at no charge, which is what there is to watch on a version 2
Volume. No page, route, or customer's mail says any of it. To turn it on, mail
being on already, put the address in the Secret and deploy, then have it send a
test mail with the real figures, from a Python that has the Modal client:

```bash
python -c 'import modal; print(modal.Function.from_name("moody-control", "watch_storage").remote(test=True))'
```

A version 2 Volume has no such limit, and Modal does not turn one into the
other, so moving to it is a copy. `control/storage_move.py` makes it and proves
it, with the first Volume mounted read-only throughout:

```bash
addons/modal/selkies-modal modal volume create --version 2 selkies-workspace-v2
export MOODY_MOVE_TO=selkies-workspace-v2
addons/modal/selkies-modal modal run moody/control/storage_move.py --step copy
addons/modal/selkies-modal modal run moody/control/storage_move.py --step verify
```

`copy` may run while Moody works, and again as often as wanted, each run
copying only what changed; it ends with status 1 while files still change under
it. `verify` reads every byte on both. The last two runs are made with every
session and job stopped, and only then are the Volumes renamed, so that the new
one has the old one's name. Git reads every file of a working copy again the
first time it is asked about one on the new Volume, since a file's inode is not
what it was.

**Netlify.** Connect the repository; `netlify.toml` holds the build. Set
`VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` (the project's
publishable key, `sb_publishable_...`; a legacy `anon` key works too),
and `VITE_MOODY_API_URL` (the API's address, no trailing slash), then deploy.
Without them the site still builds and shows sign-ups as opening soon.

## Checking it

```bash
addons/modal/selkies-modal modal run moody/control/app.py
```

starts one session the way the service does, runs Python in its Blender, takes
a screenshot, stops it, and prints what happened; `--gpu T4` tries a GPU. It
needs no Supabase project.

```bash
pip install -r moody/control/requirements.txt pytest && pytest moody/control
```

runs the API, the MCP endpoint, and the agent against stand-ins for Supabase,
Modal, Anthropic, fal, and GitHub: who a credential names, what each route and
tool returns and refuses, that one user's sessions, projects, and connections do not exist
for another, the agent driven by a scripted model through every tool, its
subagents, approvals, and skills, that a project made without its kind opens
on the card that asks it and the message that locks the card sets it, the
sound the agent generates by kind, an account's name and settings, that
`ask_user` ends a turn and a second
message waits for the first, that a question may name the option the agent
recommends, that a turn runs on its person's own limits and says which one
stopped it, the pictures the agent looks at its generations
and the library by (made by a real ffmpeg, so those tests skip where there is
none) and that the ffmpeg which makes them gets nothing of the worker's
environment, Nuke's gate and seats, Unreal Engine's gate on an
Epic connection the registry lets pull it and the user's own credential it is
pulled with, the gate on agreeing to Epic's license before an Unreal game is
published or shared (`test_licenses.py`), the GitHub App's token refreshed before it expires and its
repositories read from its installations, the clone an Unreal engine of a
linked project starts with and that no row keeps its token, that GitHub's
callbacks refuse a state they did not sign and a page off the site, and an
account's memory (`test_memory.py`): its routes, bounds, caps, and export, the
block a turn reads, its bound, its quoting, and when it is sent again (after
a compaction by either loop or the provider too) or set aside, a failed read
that says nothing, the agent's four memory tools, the proposals a save becomes
in a project that took in outside content, the content withheld where that
mark cannot be written, a note kept once however it was typed,
the credentials and numbers it refuses and the links it keeps, and the
person's skills offered on both loops, and where an account came from: its
first arrival and its first answer or skip kept once, cleaned, refused where
the answer is not the catalog's, and tallied for the operator.
`test_api.py` stands in for the Claude Agent SDK at its boundary
(`scripted_loop.py`) and runs in seconds. `test_loop.py` runs the SDK as it
ships, with the `claude` program its package carries as a child process and
only the Messages API scripted (`scripted_api.py`): that Moody's tools run and
the program's file and shell tools are not offered, what the program's process
has in its environment, a subagent's steps, a session resumed in a fresh
process from the database's rows, an approval answered and one that runs out,
a stop while the model answers, a skill opened on demand. Its tests skip, with
the reason, where the program cannot start.

```bash
modal run moody/control/trial.py::scripted
```

runs those turns on Modal in the control plane's image, as the throwaway app
`moody-trial-loop` with no Secret: the scripted model, two workers, the answer
to a question resuming the session on the second, then both suites inside the
image. It prints how long a worker took to start and each turn to run. `::real`
in place of `::scripted` runs the same checks with a real model and the Secret
`moody`'s `ANTHROPIC_API_KEY`, and spends a few model calls.

```bash
BLENDER=/path/to/blender pytest addons/modal/unreal
```

runs the Blender side of the bridge to Unreal in a real Blender, against a
stand-in for the editor's Remote Control API, and the way back through
Blender's own spool.

```bash
cd moody/supabase && npm install && npm test
```

applies the migrations to a Postgres that runs in the test's own process and
calls every function: what is refused and by which name, how a minute is
charged and that a balance never goes below zero, that a payment delivered
twice is credited once, that a charge takes the exact fraction of a credit it
names under its item, never below zero and once per reference, that a margin
is a percent from 0 to 100, that a profile starts with no plan and no two share a
Stripe customer, that a project runs one agent turn at a time and a dead
turn does not hold it, that the agent's transcript keeps its order and a batch
sent twice is kept once, that an approval is answered once, that an account's
limits of a turn are unset until it sets them, that an account's memory keeps
its notes and skills within their sizes and caps, one note to a text however
it was typed, and goes with the account, that a project's outside-content mark
is never cleared, that a session's last compaction is found by either loop's
entry, that an account keeps one sign-up source within its bounds, that a
mail is claimed once for its template and key and goes with its account, and
that the keys a browser holds reach no row and no function.

```bash
cd moody/web && npm install && npm test
```

runs every `*.test.ts` of the site, each as a Node program of its own
(`scripts/tests.ts`); words after `--` keep the run to the tests whose path
holds one.

GitHub runs all but the run on Modal on a pull request that changes Moody's files
(`.github/workflows/moody.yaml`). The tests that need Blender run in one of
their own (`moody-blender.yaml`), where what they read changed.

## What is not here yet

Plans and top-ups have run only against a scripted Stripe
(`control/scripted_stripe.py`), not yet against Stripe itself, and mail only
against a scripted Resend (`control/scripted_resend.py`). Regions are a
broad choice (`us`, `eu`, `ap`) the user makes; nothing measures latency to
pick one. The GPU tiers are switched off until the Modal account can start
GPUs; Unreal Engine builds on `builder` without one, and only the Unreal
Editor's picture waits on them.

The Studio's backend has run only against its tests' stand-ins: not yet against
Anthropic, GitHub, or Supabase Storage, and against fal only for sound, where
one instrumental, one sound effect, and one spoken line were generated
through the agent's tool. The agent's loop has run as it
ships, on Modal too, with the model scripted; no turn has been answered by a
real model, so how the model uses its subagents, skills, and approvals, what a
turn costs, and how the loop summarizes a conversation that outgrows the
model's context window are unmeasured (`trial.py::real` is the first step).
The transcript's store has run against the tests' database and the SDK's
conformance suite, not against Supabase, and neither has the read of a library
file the agent looks at (`Store.download`) or the write of an account's limits
(`PATCH /v1/me`). An account's memory has run against the tests' database
alone, so two of its writes at once have held its caps only there (PGlite has
one connection). Where an account came from has been kept only in the tests'
databases. The charges of the agent's turns and calls have
run only against the tests' database, and only an Unreal engine clones the project's
repository as it starts. The MCP endpoint has no project tools. A person's
own Anthropic key has been checked and used only against stand-ins of
Anthropic, never against its API. A person's own ChatGPT plan has been signed
in to, refreshed, and asked only against stand-ins of OpenAI: its sign-in
addresses and the refusal of an unknown client were read from OpenAI itself,
but no sign-in has been finished and no model of a plan has answered, so
whether a plan takes Moody's tools in a namespace and searches the web is
unmeasured (the provider falls back where either is refused).

The GitHub App and the Epic connection have run only against stand-ins too.
Whether the registry grants an OAuth App's token a pull of Epic's image is
unchecked (GitHub's container registry documentation names only personal
access tokens (classic)), and an authorization GitHub starts during an
installation may come back without Moody's state, which the callback answers by
sending the user to the studio with nothing exchanged (`UNREAL.md`, What is
open).

The `byol` route's editor cannot be pulled yet: nobody on the team has a GitHub
account linked to Epic to build and test `unreal_image` with. The Epic link check, the bridge to Blender, and the studio's handling of
the engine are built and tested against stand-ins (`UNREAL.md`).
