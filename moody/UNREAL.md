# Unreal Engine in Moody: the plan

An Unreal engine is one machine that runs the Unreal Editor and Blender side
by side, on a GPU, for one user and their project, streamed to their browser.
This file is what was measured and found, the design that follows from it, and
what is built in which order. The code that implements each part documents its
mechanism.

## The editor, installed (2026-11-30)

The engine offers one version, Unreal Engine 5.9, and no longer asks
for a GitHub account linked to Epic. The editor is Epic's precompiled Linux
download, made once by an operator signed in to Epic in an Unreal session, kept
on the workspace Volume (`shared/unreal/`, `selkies-modal unreal-editor`), and
unpacked into the Unreal image as its lowest layer. Every start is a machine of
its own from that image, with the editor already installed, the person's own
workspace, and Firefox open on Epic's sign-in page, where they sign in to their
Epic account or make one (Google, Apple, Steam, and others sign in there; GitHub
does not). Checked on Modal: the layer unpacks a download from the Volume with
the editor executable and the session user's, the templates kept and the debug
symbols left out; the desktop opens on Epic's sign-in page in Firefox, full
screen, after Firefox's own welcome and at times Cloudflare's check. Firefox's
profile cannot live on the Volume, so the Epic sign-in is not kept between
sessions.

A stock of machines installed ahead of time per person would change nothing a
person sees: the editor is installed in the image, so each new machine has it
the moment it starts, and a machine held running for someone costs its GPU by
the second while it waits.

The license question above stands, and is sharper for this design: one
download made by Moody's operator, installed in every machine, is Moody making
the editor available to others, which Epic's EULA reserves to its own
channels. Epic's written confirmation is still to be had before Unreal is
offered beyond the closed beta. The catalog lists Unreal as `available`: who
reaches it is whoever the deployment admits, which during the beta is its
invite list (`MOODY_INVITE_ONLY`), with no list of its own. The editor's stream
to the Unreal view is under What is open, below.

## What was measured and found (2026-11-24)

**Unreal versions.** 5.9 is released, and it is the version the engine runs.
Its MCP server starts with the editor, and Epic still labels Unreal MCP
Experimental; the editor's Python is 3.13. Its Web platform (WebAssembly and
WebGPU) is Experimental and for code-based projects, and builds with
Emscripten SDK 6.0.10, the release `EMSDK_VERSION` in `addons/modal/sandbox.py`
pins. The measurements in this file that name 5.9 were taken on Preview 2
(2026-11-19), which also had an in-editor assistant.

**GPU graphics on Modal.** In a Sandbox whose image sets
`NVIDIA_DRIVER_CAPABILITIES=all`, Modal mounts NVIDIA's graphics libraries and
Vulkan reaches the GPU (`vulkaninfo`: Tesla T4, NVIDIA 620.70.06, Vulkan
1.4), and Vulkan renders with no window (`vkcube --wsi headless`). Vulkan
cannot present into the X display Selkies streams (`vkcube` on the display
fails creating its swapchain): presenting needs `/dev/nvidia-modeset`, which
gVisor does not provide. Without the capability set, the graphics libraries
are not mounted at all, which is why `vulkaninfo` crashed in earlier tests. Epic
says the editor does not work on a software Vulkan driver.

So the editor renders off screen on the GPU and streams itself: Unreal's
editor streaming (Pixel Streaming 2, `-RenderOffScreen`), encoded with NVENC.
Blender and the rest of the desktop stay in the Selkies session beside it.

**Getting the editor.** Every way to the Linux editor goes through a
licensee's identity: the precompiled build behind an Epic sign-in (about 39 GB
to download, 70 GB installed), the source on GitHub, or Epic's container
images on `ghcr.io/epicgames/unreal-engine`. The last two need a GitHub account
linked to an Epic account.

**The license.** The EULA counts making the editor available over a network as
distribution (section 4), and allows public distribution of the editor only
through Fab or Epic's GitHub fork network (sections 5(a)(i) and 6(d)); it also
forbids renting it (6(e)). One shared image of the editor served to every user
is Moody distributing it, which needs Epic's written agreement. What fits the
text is each user getting their own copy with their own identity: Moody pulls
Epic's container image with the user's own GitHub token, from the account they
linked to Epic, into an image only their sessions use. Every user needs an Epic
account (9(c)) and accepts the EULA themselves. Epic should confirm this before
it is offered to the public.

## The design

| Part | What it is |
| --- | --- |
| Identity | Needed for the editor only. The user links a GitHub account to their Epic account on epicgames.com and connects it in Moody with "Connect Epic", an OAuth App that asks for `read:packages` alone, apart from the GitHub App their repositories come through. Moody checks the link with the registry itself: whether `ghcr.io`'s token service grants that account a pull of `epicgames/unreal-engine`. The studio shows the steps with the button, and the agent says them when the user asks for the editor without the link. |
| Image | Without the Epic link: one shared desktop image (`session_image("unreal")`) with the GitHub client, Git LFS, Firefox, and Blender, nothing of Epic's in it. With it, per user: Epic's development image of 5.8.4 pulled with the user's token, with the same desktop, the bridge, and a TURN relay layered on it. Built once per user and version, then cached; never shared between users. |
| Machine | L4 (24 GB, two NVENC, AV1), 8 cores, 32 GB by default; L40S (48 GB) for heavy scenes. Its CPU limit is its cores plus 16, which its shader compilers use while they build and which are billed only while used (`BUILD_CORES` in `moody/control/launcher.py`). A100 and H100 have no NVENC and are not offered. |
| Picture | Two streams of one machine, `Desktop` (files, the GitHub client, Blender, the browser for Epic and Fab sign-ins) and `Unreal` (the editor's own stream, a placeholder page until it streams). The studio's Screen panel switches between them with a toggle (Alt+1, Alt+2), both kept loaded, and the agent switches it too (a `screen` event). |
| Transport | The editor's stream is WebRTC. Its signalling and player page pass Modal's HTTPS proxy; its media goes through a TURN relay inside the Sandbox, reached over TCP through a raw port Modal exposes (`unencrypted_ports`), with per-session credentials. |
| Blender and Unreal | One machine, one project folder. A Blender add-on exports the selection (glTF, or FBX for rigs) into the project's `bridge/` folder and asks the editor to import it through its Remote Control API on loopback, which runs the import in the editor's Python; the editor sends back the same way to Blender's Python spool. No network between machines is needed for the hand-off. |
| The agent | Drives the editor through the Remote Control API and its Python, and through the editor's MCP server. |

## A studio's existing project

Studios do not start from nothing: a team keeps its game in a GitHub
repository, each developer clones it into a folder of their choosing, opens the
`.uproject` there with the Unreal Editor, and commits what changed from their
own Git client under their own name. The engine does the same thing for them in
the cloud, without changing how the team works.

**The first time.**

1. The developer signs up, connects GitHub (Moody's GitHub App), and makes a
   Games project with "Import from GitHub", picking the game's repository, or
   links an existing project to it in the Environment panel. A repository the
   list lacks is one the app is not installed on: "Don't see your repository?"
   opens the app's installation page, where the developer installs it, or, in
   an organization that keeps installing to its owners, sends them the request
   an owner approves once for everyone.
2. They start an Unreal engine: one click, on a tier with a GPU. The engine
   clones the repository into the project's folder of their workspace
   (`<project folder>/<repository name>`), Git LFS included, with their own
   GitHub App token and under their own GitHub name and noreply address, and
   its card says "Cloning MultiverseBR…" until it is done. The clone is on the
   workspace Volume, so it is there at every later start. Without a linked
   repository, the Desktop's GitHub client clones it as on their own machine.
3. At the start of each turn while an Unreal engine runs, the agent is told of
   a clone still running or one that failed, and of any `.uproject` in its
   workspace it has not looked at yet (or the developer names the path), and
   says what it found: the engine version it was saved with
   (`EngineAssociation`) against the engine's, C++ modules or Blueprints only,
   its plugins, Git LFS, and its size. The engine's card in the Environment
   panel lists the same, each with "Open in Unreal".
4. The developer asks to open it. The agent opens it in the editor
   (`unreal_open`) and switches the screen to the Unreal view.

The Epic link is asked for at step 4 and only there: where the editor is not
in the engine, the agent gives the steps that link a GitHub account to Epic,
and the studio shows them under "Connect Epic", after which the next start of
the engine brings the user's own copy. An organization's restrictions on
third-party OAuth Apps do not apply to the GitHub App: the organization
installs it, once, which is the approval. Commits carry the person's own
GitHub name and address, whether made in the clone the engine started with or
from the GitHub client as on their own machine.

**A new project.** With no repository yet, the agent copies one of the
engine's Blueprint templates into the project's folder under the name the
developer gives, with Unreal's `.gitignore` and a `.gitattributes` that keeps
`.uasset` and `.umap` in Git LFS, and opens it. A repository comes after,
when they want one: made on GitHub's own page (the Environment panel's Create
new opens it, since Moody's GitHub App makes no repositories), linked, and
cloned at the engine's next start or in the GitHub client, with the project
copied into the clone.

**Versions.** The engine runs one version, Unreal Engine 5.9, which carries
Epic's Unreal MCP server (Experimental in 5.9). A project is never converted
on the team's own branches:

| The project was saved with | What the engine does |
| --- | --- |
| The engine's version | Opens it as it is. |
| An older version | Opens it on the agent's branch (`moody/<project>`), where the editor upgrades what it saves. Assets saved by a newer editor do not open in an older one, so the upgrade stays on that branch until the team decides to move. |
| A newer version | Says so: Unreal does not open a project in an older editor. |

**What may not come along.** C++ modules are compiled for Linux in the machine
with the engine's own toolchain (the first build takes the longest); where code
written for an older engine no longer compiles, the agent shows the errors and
helps fix them on its branch. A plugin with its source is compiled the same
way; one distributed as binaries only, without a Linux build for this version,
is switched off in the agent's copy of the `.uproject` and listed, so the
editor opens without it. The team still packages Windows builds on their own
machines: the engine runs Linux.

## Order of work

1. Prove the transport: WebRTC media from a Sandbox to a browser outside Modal
   through the TURN relay over the raw TCP port, measured.
2. The image recipe and the session: Epic's image pulled with a registry
   credential, the Selkies session and Blender on it, the editor started off
   screen with editor streaming, the relay, the bridge.
3. Moody: the Epic link check, the `read:packages` scope, per-user image builds,
   the Unreal engine in the catalog, and the Screen panel's second stream.
4. With a GitHub token linked to Epic: build the real image, open the editor,
   stream it, send a mesh from Blender, and measure start time, frame rate, and
   latency.

## What is built (2026-11-24)

The parts that need no Unreal binary: nobody on the team has a GitHub account
linked to Epic, so the editor cannot be pulled, and each part below is tested
against stand-ins for it.

- **The transport** (step 1, measured). WebRTC video from a Sandbox reached
  headless Chromium and Firefox in a second Sandbox through coturn over TCP,
  on the public address Modal gives a raw port, with the browsers relay-only:
  connected in 0.2 s in one region (0.5 s across the country), the first frame
  in 0.35 s (1.3 s), 30 frames a second with none dropped, a round trip of
  15-17 ms (66-97 ms), at 2.9 to 12 Mbps. A wrong credential and a peer
  outside the Sandbox are refused. The launcher has it as `start_session(...,
  tcp_ports=...)`, `tcp_address()`, `up --tcp-port`, and `with_turn(image)`
  (`addons/modal/webrtc`). Chromium cannot be the test browser inside gVisor
  (it gathers no candidates there); people's own browsers are not affected.
- **Fetching the editor** (`addons/modal/unreal/fetch-engine.sh`). A build step
  that streams one directory out of a container image with crane, logged in
  with the build's secret, which no layer keeps. Checked on Modal: a public
  image's directory arrives owned by the session's user with no login left in
  the image, and `ghcr.io/epicgames/unreal-engine:dev-slim-5.8.4` with a token
  not linked to Epic is refused by ghcr (`DENIED`) with the explanation of what
  the user needs.
- **The machine's desktop and image** (`addons/modal/unreal`, `up --app
  unreal`). A developer brings their team's project in as they do at their
  desk with GitHub Desktop. `session_image("unreal")` is the Selkies desktop
  (with `NVIDIA_DRIVER_CAPABILITIES=all`) opening on a GitHub client with one
  line: sign in, then clone the game here. The client is Desktop Plus, the fork
  of GitHub Desktop that follows it (3.6.12); the Linux fork people know,
  shiftkey/desktop, stops at 3.4.13 of February 2025. Its sign-in goes to
  Firefox and back without a prompt. It is kept in GNOME's keyring in the
  workspace, with the client's settings and Git's name and address. The clone
  dialog offers the project folder (`SELKIES_MODAL_PROJECT`), else `projects`,
  and Git LFS is set up for every repository. Blender is there with Send to
  Unreal enabled. `selkies-modal-unreal-projects`, which
  `unreal_projects(sandbox)` returns, describes every `.uproject` in the
  workspace: the engine it was saved with, its C++ modules, its enabled plugins
  and whether each has its source in `Plugins/`, whether its files are in Git
  LFS and fetched, and its size. Each description is stored in the
  workspace's `.moody/projects.json`, which `selkies-modal-projects` keeps for
  every app's project files, under a fingerprint of the project and its
  repository, so it is computed once per change. The Unreal view is port 8090, reached with
  `unreal_view_link(sandbox)`: a page saying Unreal is not open yet, served by
  an s6 service whose server the player is to replace.
  `selkies-modal-unreal-open` starts the editor off screen with editor
  streaming and Unreal MCP on loopback, after building the project's C++, and
  says so when the machine has no editor. `unreal_image(registry_secret,
  version)` is the same desktop over the engine layer, which sits right above
  the base so no other change fetches it again. Checked on Modal (timings in
  `addons/modal/README.md`, Unreal):
  - The desktop came up on CPU and on a T4.
  - A UE 5.4 sample with 109 LFS files was cloned with git, and a 5.5 one
    through the client into the folder it offered; both were described
    correctly.
  - The view opened through its link and refused the address without its token.
  - Blender's add-on was enabled.
  - The missing editor was reported.
  - The sign-in went as far as GitHub's token exchange, which refused a
    made-up code.
  - The keyring, the repository list, and Git's identity were back in the next
    session.
  - `unreal_image`'s recipe built with a public image in place of Epic's, and
    rebuilt after a script change with the engine layer taken from the cache.
  - The open script's other outcomes ran against stand-ins for the editor.

- **The team's repository, cloned at start** (`addons/modal/unreal/clone.py`,
  README's Unreal section). A session started with `start_session(...,
  secrets=[...])` holding `MOODY_GIT_REPO`, `MOODY_GIT_BRANCH`,
  `MOODY_GIT_TOKEN`, `MOODY_GIT_NAME`, and `MOODY_GIT_EMAIL` clones the branch
  into `<project folder>/<name>` in the background as the desktop comes up, Git
  LFS's files included, with a progress line over the GitHub client, and opens
  the clone in the client when it is there: no sign-in, no welcome, no
  "Initialize Git LFS". An earlier clone on the workspace is fetched, and
  fast-forwarded only when it is clean and on the branch; otherwise the status
  says it was not updated and why. `clone_status(sandbox)` returns `{state:
  cloning | done | failed, path, detail}`. The token reaches the session's Git
  through a credential helper reading the environment (username
  `x-access-token`), cleared of every other helper so none keeps it, and the
  client's Git through an `Authorization` header for that repository alone in
  the client's environment: the client runs every Git with only its own
  helper, which answers github.com from its own signed-in accounts and asks no
  other helper (`trampoline-credential-helper.ts` in its source). Its "Initialize
  Git LFS" was asked for every repository tracking LFS files, whatever was
  installed (`git lfs install --system` was already in the image); the bundle
  now asks only where the repository's hooks do not run LFS, and a clone made
  in the session has them. Checked on Modal with a public UE 5.3 sample
  (228 MB and 109 LFS files) and a recognizable dummy token, timings in the
  README:
  - A first start cloned it and fetched every LFS file, `unreal_projects`
    found the project, and the client opened on it with no prompt.
  - Later starts fast-forwarded a clean clone one commit behind, and left a
    clone with a changed file as it was ("has local changes, not updated").
  - A repository that does not exist failed with GitHub's refusal in words,
    after the helper had offered GitHub the token.
  - The client's own fetch carried the token to GitHub, which refused the dummy.
  - The token was in no file of the home, the workspace, `/tmp`, `/etc`, `/var`,
    or `/root` but the base image's two copies of the session environment in
    `/tmp/runtime-ubuntu`, and in no file of any of the four workspaces after
    their sessions ended.

- **The bridge** (`addons/modal/unreal`). Blender's add-on `send_to_unreal.py`
  (3D viewport sidebar, tab Unreal) exports the selection into the project's
  `bridge/` folder, as glTF binary for meshes and FBX for anything with an
  armature, beside a manifest, and asks the editor to import it:
  `PUT http://127.0.0.1:30010/remote/object/call` on
  `/Script/PythonScriptPlugin.Default__PythonScriptLibrary`, function
  `ExecutePythonCommandEx`, with a `PythonCommand` that runs `unreal_import.py`
  (one `AssetImportTask` into `/Game/Blender/<name>`, placed in the open level
  when asked). The way back, `send_to_blender.py` (Tools, Send to Blender, which
  `init_unreal.py` adds), exports the selected actors or static meshes as FBX
  and puts a request in Blender's spool. `DefaultRemoteControl.ini` is what the
  editor's project needs for the call. Tested in Blender 5.2.4: real exports, a
  stand-in for the Remote Control API that records the request and runs its
  command against a stand-in `unreal` module, and the way back served by
  `blender/session.py` itself (`pytest addons/modal/unreal`).
- **The control plane.** "Connect Epic" is an OAuth App of its own that asks
  for `read:packages` alone; `epic_link` asks `ghcr.io`'s token service for a
  pull of `epicgames/unreal-engine` with the connected login and token (`GET
  /v1/epic`: `linked`, `null` without the connection or an answer). Starting
  `unreal` (catalog status `byol`) asks for no link: a start reads it, and
  without it the engine is `session_image("unreal")`, the desktop alone. A
  start of a project linked to a repository mints the user's GitHub App token
  and hands it to the machine in an ephemeral Secret with the repository, the
  branch, and the name and address to commit under (`MOODY_GIT_*`), and the
  engine's listing reports the clone the machine made (`clone`, from
  `clone_status`). A start on a linked account
  writes the Epic connection's login and token into the user's own named Modal
  Secret, `moody-ghcr-<user id>` (`REGISTRY_USERNAME`, `REGISTRY_PASSWORD`),
  which a reconnect refreshes and a disconnect deletes, and `launcher.py` passes that
  Secret to `unreal_image(registry_secret, version)` where the launcher has
  one. Named rather than made per start, so the layer that pulls the engine
  (about 40 GB) stays cached per user. A running Unreal engine's listing
  reports `streams` (`Desktop` through `session_link`, `Unreal` through
  `unreal_view_link`), minted for that listing and never written to the log;
  `POST /v1/sessions/{sid}/link` takes `{stream}` to mint either again.
  `GET /v1/projects/{pid}/engines/{sid}/unreal-projects` is what the machine
  found (`unreal_projects`), each with how this engine opens it.
- **The agent.** `unreal_projects(engine_id)` lists the projects in an
  engine's workspace; `unreal_open(engine_id, path)` refuses a newer project,
  puts the clone of an older one on its own branch (`git switch -c`, nothing
  committed or pushed), runs `selkies-modal-unreal-open`, and on success writes
  a `screen` event that switches the studio to the Unreal view; where the
  editor is missing it answers with the Epic steps, or with the restart a start
  from before the link needs. `engine_show` switches the view itself. A turn
  that starts while an Unreal engine runs asks the machine once for its
  projects and tells the agent which it has not looked at yet. The `unreal`
  skill holds the onboarding, step by step.
- **The studio.** The catalog lists Unreal Engine 5.9 as `available`, labeled
  "Your Epic account" on the landing page. Start in the Environment panel says what
  the engine comes with, and where the editor would not come, shows the steps
  that link GitHub to Epic with "Connect Epic"; nothing of it is needed to
  start. A running Unreal engine's card says "Cloning …" while the engine
  clones the linked repository, then lists what it found. The Screen panel's header has
  a two-option toggle, Desktop and Unreal (Alt+1, Alt+2), kept in focus mode,
  with both pictures loaded at once so a switch is instant, and it follows the
  agent's `screen` events. A running Unreal engine's card lists its projects
  with "Open in Unreal", which asks the agent. The demo's Games project, Ember
  Ridge (`/app/?demo`), shows the flow up to that question, and opening from
  there switches the screen to the Unreal view.

## The game on the web

An Unreal project gets a link anyone plays in a browser with no machine
running, and the link follows the project as it changes.

- **A publish.** The project's running Unreal machine packages the project for
  the browser (`selkies-modal-unreal-tool web-publish --project-id <id>
  [--if-changed] [--keep <build id>]...`, which prints one JSON object on its
  last line) into
  `web/<project id>/<build id>/` of the owner's directory of the workspace
  Volume, a build's id being the UTC time of its publish (`YYYYMMDD-HHMMSS`).
  The control plane runs it in a job of its own (`publish_job`,
  `Sessions.publish_web`), bounded at 45 minutes, and keeps how it stands in
  `projects.web_build` (migration `20261211000000_web_build.sql`): `building`
  while it runs, `live` with the build, when it went live, how long it took,
  and its size, or `failed` with the sentence the person reads. While a
  publish runs or after one failed, `id` still names the last good build, and
  the link plays it. A second publish while one is under way (and younger
  than 45 minutes) starts nothing. The first build that goes live makes the
  project's link (`projects.game_share`, the id a Three.js game's link has).
- **On the machine.** `web-publish` (`addons/modal/unreal/web_publish.py`
  says how) saves the editor's unsaved work without closing it, leaving a
  play session running, and packages the project with Epic's
  `RunUAT.sh BuildCookRun -platform=Wasm -clientconfig=Shipping` beside the
  open editor, against a Zen storage server reachable on 127.0.0.1 (one is
  started where none answers, since the editor's own reaches for [::1]). The
  engine's `check_stage.py` must pass before the site is copied into the
  workspace under a dotted name and renamed to its build id, so a build's
  folder is whole whenever it exists; the two newest builds are kept. The
  stage, the archive, and `Wasm-Debug` stay on the machine's own disk; the
  cook's output stays in the project's `Saved/Cooked` (45 files), and the
  Zen server's data, which is the incremental cook's state and the derived
  data together, is copied to the workspace's `.cache/zen` after each
  successful publish and brought back on a machine that has none, so a
  republish cooks only what changed on any machine. A first publish of the
  Third Person template added 315 files to the workspace (the 55-file site,
  Zen's copy, and the editor's `Saved`); a republish adds about 15. The
  `.br` siblings the page downloads are written by the publish, not the
  engine, which compresses every file again on every package: a file whose
  bytes an earlier build of any of the owner's projects already compressed
  takes that build's sibling, and the prebuilt game's is compressed once in
  the image. On a T4 machine with the editor open, the template's first
  publish took 302 s, a republish after placing one actor 74 s (cook 45 s,
  the engine's check 27 s), and `--if-changed` with nothing changed 0.3 s.
  `--if-changed` compares a digest of the place, size, and time written of
  every file in the project's `Content`, `Config`, `Platforms`, `Plugins`,
  and `Source`, and its `.uproject`, with the one kept beside the newest
  build (`<build id>.sources`), so a deleted or renamed asset is a change.
  The machine keeps its two newest builds and every build `--keep` names:
  the control plane names `web_build.id` and `web_build.previous`, since a
  build it recorded as failed is not the one the link plays. One publish
  runs at a time per machine, bounded at 40 minutes for every step, and
  counts as use of the machine. Every Unreal image with Epic's download carries
  emscripten at the one release the engine takes (`EMSDK_VERSION` in
  `addons/modal/sandbox.py`, `emscripten_layer`) and Brotli's encoder.
- **Who starts one.** The Share control (`POST /v1/projects/{pid}/web/publish`,
  202, read back with `GET /v1/projects/{pid}/web`); the agent's
  `unreal_publish`, which waits for it and answers with the link, the time,
  and the size, or why it failed; and the end of every agent turn of a
  project already published whose machine runs, with `--if-changed`, which
  answers in about a second where nothing changed. That last is what keeps
  the link in sync; a failure to start it never fails the turn.
- **The link.** `https://<site>/play/<id>` asks `GET /v1/play/{id}`, whose
  `web` names the play site's `<play site>/<id>/` once a build is live. The
  play site (`play` in `moody/control/app.py`, `moody/control/playsite.py`)
  serves the live build's folder under the link's id from the Volume, mounted
  read-only, with the headers Epic's hosting rules ask for (cross-origin
  isolation on the page and its scripts, byte ranges, the `.br` beside a
  file). It is an origin of its own, apart from the API and the site: what it
  serves is each owner's own page and script. Stopping the share makes the
  play route stop answering for the link at once in the container that
  stopped it, and the public site stop serving it within 20 seconds
  (`PLAY_CACHE_SECONDS`). While the newest build is not visible to the site
  yet, it serves the one before (`web_build.previous`), which the machine
  never deletes while the control plane names it (`--keep`).

## What is open

- The editor streams (2026-11-30): on a T4, 5.9 Preview 2 opened Epic's blank
  template off screen on Vulkan, compiled its shaders in about four minutes
  into a file cache in the workspace (Unreal Zen Storage is unreachable in a
  Sandbox, whose `localhost` is [::1]), and streamed through Pixel Streaming
  2 to the Unreal view, which Firefox in a second Sandbox showed through the
  relay (`addons/modal/README.md`, The Unreal view). The Unreal MCP plugin is
  `ModelContextProtocol` (Experimental), as `-EnablePlugins` names it. Seen
  from a second Sandbox: 1920x1080 at 48 fps, no frames dropped, but a 288 ms
  round trip and a 379 ms jitter buffer between two Sandboxes in regions Modal
  chose (one region measured 15-17 ms). Still to check: input from the page
  into the editor, latency from a person's own browser and pinning a session's
  region near them, the agent driving the editor through Unreal MCP, and a
  page on the player counting as use of the session (the editor's job counts
  while it runs).
- The clone at start with a real GitHub App user token: a private repository's
  clone and fetch, and a push from the client, are unchecked; with the dummy
  token GitHub refused the token where it was offered, which is as far as a
  check without one goes. Git run in a terminal reaches the token only where the
  terminal was opened from the client, whose environment carries it. A token
  that expires in a session that outlives it (eight hours) leaves the client
  refused for that repository until the next start, even after a sign-in, since
  its header takes the place of any credential. The base image's entrypoint
  writes the whole session environment, this token and the session's own tokens
  with it, to `/tmp/runtime-ubuntu/container-env` (readable by every account in
  the Sandbox) and `selkies-session-env.json`; they go with the Sandbox, and
  narrowing them is a change to the base image or to `session.sh`, which every
  app's image runs.
- The GitHub client's sign-in with a real account: it is checked as far as
  GitHub's token exchange. The client signs in through Desktop Plus's own OAuth
  app, so an organization that restricts third-party apps has an owner approve
  it once, as for Moody's.
- Firefox shows its own terms of use at its first start in each session, since
  its profile is not kept. The policy that skips them accepts them on every
  user's behalf, so it is not set.
- The studio's Alt+1 and Alt+2 reach the page only while it, not the stream,
  has the keyboard: a stream in focus takes its keys, as it must for the
  editor's own shortcuts.
- Unverified against a running editor: the Remote Control body follows Epic's
  HTTP reference and the function's names in Epic's Python reference (the C++
  parameter names are from a third-party quote of its declaration); the two
  settings that gate remote Python, and the errors each gives, are from a
  third-party package's notes, since Epic's settings page renders only in a
  browser. The add-on shows Unreal's own refusal either way.
- Unverified against GitHub: whether `ghcr.io` grants an OAuth App's token
  with `read:packages` a pull of Epic's image (GitHub's container registry
  documentation names only personal access tokens (classic) and
  `GITHUB_TOKEN`), and whether the EpicGames organization's restrictions on
  third-party OAuth Apps reach its packages. The link check is the registry's
  own answer, so either refusal reads "not linked"; Moody would then need
  Epic's approval of its Epic OAuth App, or another way for a user to grant the
  pull.
- Unverified against GitHub: the GitHub App, its installation page, and its
  expiring tokens have run only against stand-ins. GitHub's documentation (of
  Enterprise Server 3.2; today's says nothing either way) has it return no state
  when it starts the authorization itself during an installation, and an owner
  approving a member's request arrives from GitHub's email; the callback sends
  such an arrival to the studio with nothing exchanged, where the user who
  asked is already connected. Git over HTTPS with
  a GitHub App user token, as the machine clones with, is not in GitHub's
  documentation of those tokens and has to be checked on the machine.
- **The base image the sessions are built on is gone from its registry.** The
  Selkies base digest `addons/modal/sandbox.py` pins
  (`ghcr.io/selkies-project/selkies/base@sha256:5e9d022a...`) answers 404 on
  ghcr now; the newest release there is `2.2.1-ubuntu26.04`. Every session
  image builds today only because Modal has the base cached, so a build that
  has to pull it again (a two-stage Dockerfile did, and failed with "manifest
  unknown") fails. Moving the pin to a published release changes every app's
  image, the Nuke copy among them (about 50 minutes to rebuild), so it is its
  own change, with every app checked and the team's Nuke image built before it
  reaches main.

An Unreal start on a tier without a GPU is refused (`requires_gpu` in the
catalog), and the Environment panel marks such a tier "needs a GPU".

The agent answers questions about a project's assets from its repository
before any engine runs: `unreal_assets` (`moody/control/unreal.py`) reads the
`.uproject` (the engine it needs, its plugins), lists `Content/` and each
plugin's `Content/` through the Git Trees API, and classifies each asset by its
name's prefix under Epic's naming conventions and its folder, saying that the
exact classes come from the editor's Asset Registry. The `unreal` skill
(`moody/skills/unreal`), which Games, Architecture, and Experiences projects
load, has it answer that way and leave the team's repository as it is: it
writes only when asked, only to its own branch.
