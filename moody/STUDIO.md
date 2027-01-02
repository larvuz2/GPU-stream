# Moody Studio: the plan

Moody becomes a project-based creative studio: a person describes what they want
to make, and an agent builds it with them, step by step, by opening creative
engines on cloud GPUs (FilmCraft, Blender, PhotoCraft, Nuke, and later Unreal
Engine), moving files between them, and asking the person at every decision that
is theirs. This file is the plan and the contract the pieces are built against;
the code that implements each part documents its mechanism.

## What a person sees

The app is three panes, the layout of a coding agent's workspace:

| Pane | Holds |
| --- | --- |
| Left sidebar | New project (an empty conversation, ready to type into), **Create** (the short list of things to start, which is `catalog.json`'s `shortcuts`: each starts a project of a discipline, with a format where it means one, and one that is not available yet shows what is coming instead), **Pinned** and **Recent** projects with search opened from the Recent row, the account (**Settings**, the balance, sign out; Settings is a dialog of tabs: Profile, Billing, Agent, Video editing, Connections, API keys) |
| Center | The project's conversation with the agent: messages, one progress line while the agent works (its steps, helpers, and plan behind it, and behind "Worked for" once it ends), the agent's questions as choices, generated images and videos inline, one menu by each file the agent shows that opens and downloads it, the composer |
| Right pane | Modular panels the project shows as it needs them, each folded and unfolded by a quiet arrow: **Screen** (what the project is working on, always in view: the live stream of an engine while one is on it, else the piece itself, whatever it is, as the project was left or as the agent is making it; a click opens it in full), **Latest** (while an engine has the Screen, the newest version of the piece, to play, to open full screen, and to download, with the versions before it), **Environment** (the engines running, start and stop, **Connect GitHub**, and, for Unreal Engine listed as `byol` alone, **Connect Epic**), **Library** (the project's characters, environments, props, products, or whatever sections the project has) |

The agent's words are GitHub Flavored Markdown, drawn as the things they describe
(`web/src/studio/markdown.ts`, `Prose.tsx`, `rich/`): tables, checklists, callouts,
highlighted code, math as MathML, Mermaid diagrams (flowcharts, sequences, state
machines, timelines, and shares) drawn as SVG, an `html` block running live in the
sandbox an `html` card runs in, an SVG picture, a spreadsheet from `csv`, a chart from
`chart`, a document from `markdown`, a deck from `slides`, and media whose address stands
alone on a line. Nothing the agent writes becomes markup in the page, and no library
is fetched to draw any of it. The development gallery shows every form at
`/app/cards/?replies`, and the studio skill tells the agent how to write each
(`skills/studio/references/replies.md`).

Options that are judged by eye come as a **showcase** (`web/src/studio/ui/showcase/`):
large rounded cards under a row of tabs, one shape to a row (vertical, horizontal,
ultra-wide), whose clips play muted by themselves, four at most on the page, and which
opens folded under a fade with Show more on it. A menu frames every card in one shape.
Three components of `ui.json` draw it. `look_picker` asks how a filmed or animated video
looks, the first question of a video whose look is open, under the tabs Style, Lighting,
and Color, one pick on each. The card opens with the agent's recommendation picked on every
tab, so its button can be pressed at once, and shows the picks in a row under the pictures.
The styles are the art styles: how a video a model generates can look, shown as the same
moment in each, a place or a person (`scene`), hyper-realistic first and 3D animated second.
The lights and the palettes are frames of Moody's own look library (`control/looks.py`).
Each tab has the rest of its library behind Show more, a tab is left out with its list, and
a style of the person's own, a picture or a line, takes the place of the picked one.
`style_picker` asks the look of a video drawn in code, and offers one of two sets, never
both: the drawn styles, with the explainers, all of them with a search, and each visual
style behind their tabs, where no art style is shown or counted; or the art styles, the rest
of them by group behind the other tabs (realistic, animated, painted, and handmade), each on
both a person and a place, two cards with one answer. Its first card leads on a wide row of
its own, or two cards tall, every row is full, and what a look is stands under its name
wherever the card has room for it. `showcase` shows Moody's own examples of light or of
camera moves (`libraries` in the page's style catalog, which `control/styles_build.py`
chooses), or the agent's own pictures and clips (a card the agent is no longer offered, so it
is seen in stored conversations); with an `id` it asks for one of them and is
answered with `{id, name}`. Locked, each is one short row, the picked cards first, and a
picked art style keeps the example that was pressed while the page stays open. `/app/cards/`
has one of each, and both sets of styles.

A piece of music comes as a **track** (`web/src/studio/ui/track/`), one component of
`ui.json`: the mix under its waveform, which is the seek bar and carries the agent's
markers; its stems, a row each with mute, solo, and volume; and a download of every file
the card carries, by a plain name (Mix, WAV; Notes, MIDI) or all of them in a zip the page
writes. The mix streams from a media element, as every sound does. The stems are fetched
and decoded when the person opens them, then play from one audio clock, so they cannot
drift apart, and take over from the mix where it is; one track of the page holds decoded
stems at a time. A track stops for any other sound that starts in the page. `control/genui.py`
refuses a marker outside the piece's `length` and a stem that is the mix itself. A MIDI
file is kept as a file to take away and never as a sound (`media_kind` in
`control/service.py`), since no browser plays one. `/app/cards/?only=low-tide` has a piece
made from code.

Clicking the screen rearranges the panes: the stream becomes the largest area,
above the conversation, which stays visible below it. The library's sections are
the project's own, never a fixed list: a film has characters, environments, and
props; a commercial has products and shots; the agent adds sections as the work
needs them.

**New project** opens an empty conversation with the cursor in the composer
and nothing asked: above it, "What are we building?" and the `shortcuts` as
cards, which disappear once the conversation begins. Picking one starts that
kind's opening; writing without picking is as good. No project exists until
the first message, a card picked, or a file added, and none is ever asked a
name: a project made from its first message carries the catalog's placeholder
(`untitled`) and no discipline, and a small model names it, and gives it a
discipline where it has none, from that message ("Contract: starting a project
by its kind").

A project is of one of twelve disciplines (`catalog.json`,
`disciplines`), the first being **Media**, which is video of every kind: film
and television, social media, vertical shows, commercials, music videos, and
education. A video asks no kind: the kind is read from the first message
("Contract: starting a project by its kind"), and the look of a video is on the
card that approves it, already chosen (`moody/skills/studio`, "A video"). No
generated video is shown for approval without one ("Contract: a generated
video's look comes before its take").

## The film workflow (the first one built)

1. **Script.** The person brings one or the agent writes it with them.
2. **Bible.** Characters, environments, and props become library entries, each
   with a tag (`@mara`), a description, and reference images the agent
   generates and the person approves.
3. **Shots.** A shot list; each shot's video is generated from the library's
   reference images with a reference-to-video model (Seedance on fal), the tags
   naming which reference is which in the prompt.
4. **Edit.** The agent opens the Cut Room, imports the selected shots, and
   cuts them together by commands: a glimpse of every cut, the person's notes a
   command each, sound laid, and the render in full on their yes. What a
   timeline alone does (a grade, picture over picture, a mix on tracks, a
   ProRes master, cutting by hand) goes on in FilmCraft, through its command
   channel (650+ engine commands, the same the UI runs).
5. **Spin-offs.** A poster opens a PhotoCraft engine on the same project files;
   blocking a scene opens Blender. Engines of one project share its folder.

The agent's craft knowledge is in skills. `moody/skills/video` is how a video
starts and which road it takes: a short video drawn in code in a look from the
style catalog (`moody/skills/code-film`, `moody/skills/motion`; an explainer's
default), generated and acted (`moody/skills/cinematic`), animated from
generated pictures (`moody/skills/video/references/animated-short.md`), or footage edited by code;
longer work, the workflow above, is `moody/skills/movie`'s. Its kind references
hold what each kind decides, and its `references/parable.md` is the script
format of an ad that teaches one idea before it sells.
`moody/skills/architecture` is how a design starts by its kind and the order
its work goes in: the brief, the idea as generated pictures before any engine,
the sizes in numbers, then the drawing (`moody/skills/cadcraft`), the model,
the light, and the renders (`moody/skills/blender`), and the board. It also
reads a plan picture or a sketch into meters on the Blender engine before
anything is drawn from it, and makes the film of the design building itself on
the person's plan (its `references/plan-pictures.md` and `build-film.md`).
`moody/skills/storytelling` is how any of it is told so people watch: five
steps from the scroll to the share, each rule with its source, the concept form
every pitch takes, and the story check the `story` agent writes to and `review`
scores; a story the person brings stays theirs.
`moody/skills/movie` is the production
before the edit: the opening (the key picture beside the look, then the story, that picture, and the main
characters on one card), the library, prompting with references, animation tests, and the shots,
all of it generated with no engine running, for work over about a minute.
`moody/skills/seeing` is how a posted picture is read, which the control plane
does before the turn (Reading what a person posts, below).
`moody/skills/cinematic` is a generated, acted film in two ways. Long takes are
the default, wherever Cinematic is picked or a cinematic story or film is asked
for with no way named: a story acted in chunks with dialogue, each one
generation as long as its beat needs, in the art style the person brought
or picked on the film card, its story, key picture, faces, and look locked by the person on
that one card, its voices cast, each chunk staged on one storyboard sheet of nine panels that
is written into its beats, the take sent its characters' sheets and its places and its voices said
in words, all kept in the library and named in every prompt; a show is made episode by
episode, each beginning from the last frame of the one before. Short shots
with subtitles, photoreal, a still a shot and a clip from every still, cut by
`cutroom minifilm`, are made when the person asks for them or picks the style
`mf-photoreal`, which names them. `moody/skills/cutroom` is the
edit, by the Cut Room's commands, and the point at which the first engine
starts; `moody/skills/filmcraft` is what a timeline adds to it, mapped to
FilmCraft's commands. `moody/skills/motion` is a motion-graphics video drawn
in code on the Cut Room from an idea, a script, or a voice-over, in a style
made for the video or one of seven ready-made ones, with the plan settled before anything is drawn. How a production runs across engines and subagents is a
skill of its own, offered to every project (`moody/skills/studio`), as is how
to answer with an interactive card (`moody/skills/cards`). Beside them are
skills taken from Anthropic's skills repository, vendored unmodified under
`moody/skills-upstream` and offered through an overlay of Moody's each: Word,
PowerPoint, Excel, and PDF files (`docx`, `pptx`, `xlsx`, `pdf`), the design of
a page (`frontend-design`, and `web-artifacts-builder` for a built app in
Technology and Experiences projects), themes (`theme-factory`), art drawn by
code (`canvas-design`, `algorithmic-art`), animated GIFs
(`slack-gif-creator`), and team updates (`internal-comms`). One more is Başak
Özsoy's, from Shader Edit Skills, taken the same way: editing a clip that
exists with shaders (`shader-video-editing`, in Media, Animation, and Art
projects), where Moody's own `shaders` draws one from nothing.
`moody/skills/README.md` is the guide to writing another, and
`moody/agents/README.md` to writing a subagent.

## Engines

An engine is a catalog app (`catalog.json`, `apps`) running as a Selkies
session on a Modal Sandbox (`addons/modal`). Status: `available` (anyone),
`team` (only the team's accounts, for software whose license is the user's own,
such as Nuke), `byol` (anyone, with the part of it on the user's own license
coming once they have linked that license, which the app's `license` names with
the steps that link it: Unreal Engine's editor on the user's Epic account,
`UNREAL.md`), `next` (being built), `soon`.

Every engine's machine has the studio's Python first on PATH: a hash-locked
environment of the few dozen packages a project's scripts reach for, from
NumPy, OpenCV, MoviePy, and faster-whisper to ReportLab, ezdxf, and trimesh,
with `pip` for anything else for the session's length (`addons/modal/README.md`,
"The studio's Python"; the agent's list is in
`studio/references/engines.md`).

- **FilmCraft** is built from the release the fork tracks
  (`github.com/larvuz2/filmcraft`, a fork of `storytold/filmcraft`), pinned by
  version and checksum in `addons/modal/sandbox.py`; updating is a version bump
  after the fork syncs with upstream. The agent drives it through its control
  channel from the control plane (`filmcraft_call` in `addons/modal/sandbox.py`).
- **PhotoCraft** is installed the same way from `storytold/photocraft`'s release
  and driven the same way (`photocraft_call`). It keeps a project's open work
  in the project folder, saved and unsaved, so an engine started later opens
  on it; its skill is `moody/skills/photocraft`.
- **Nuke** runs from the image `selkies-modal` builds from a workspace's own
  install (`nuke_image`). Foundry licenses Nuke per person: a user signs in with
  their own Foundry account in the session, and serving the team's install to
  people outside the team needs Foundry's agreement, so the app is `team`.
  Machines scale per demand up to `MOODY_CAPACITY`, and Nuke additionally to
  the seats its license has (`MOODY_NUKE_SEATS`, two for the trial).
- **Agents spawn engines.** Every engine of a project mounts the user's
  directory of the workspace Volume and opens in the project's folder
  (`projects/<project id>`), so a FilmCraft edit and a PhotoCraft poster read and
  write the same files.
- **The agent's own workspace.** The agent's own commands (ffmpeg, Python,
  `treg`, the connected services through the relay) run on a machine of the
  project's own, never an app started for them: the `workspace` tool, and the
  engine id `"workspace"` every tool that takes an engine accepts. It is a
  session of the internal app `workspace` (the catalog's `workspace` entry: the
  Cut Room's image, on a machine of its own size that reserves half a core and
  2 GiB and may use four cores while it works), opened in the project's folder
  and started on the first call that needs it. Nobody looks at it, so it stops
  after five minutes unused (`service.WORKSPACE_IDLE_SECONDS`), where a machine
  a person has open waits ten, and as soon as a scheduled run ends
  (`Sessions.close_workspace`); a command still running keeps it. Its
  minutes are charged at its own price with the margin of `compute`, as
  every machine's are, and it is stopped when the account's credits run out; an
  account whose credits do not pay a minute of it is refused a new one, which
  the agent is told as any spend refused for credits (migration
  `20261208100000_charged_workspace.sql`). No person sees it: it is in no app list, engine listing, session
  route, event, or Screen, and the end of a turn does not raise it. The database
  keeps it to one per project however many containers ask at once, in a pool
  of its own apart from `MOODY_CAPACITY` (`MOODY_WORKSPACE_CAPACITY`), with at
  most `MOODY_WORKSPACE_PER_ACCOUNT` open per account (`moody_request_session`,
  migration `20261204100000_agent_workspace.sql`). A link the person pastes,
  a Google Drive share link among them, is downloaded there with
  `selkies-modal-download` (`addons/modal/download.py`), which every engine has too. Its image has Blender and
  Moody's Blender tools (`with_blender_tools`), so making, converting, checking,
  and glimpsing 3D work, and running a Blender script, need no engine and no
  GPU: the live Blender app is for work in its window, GPU renders, and long
  animation.
  Its image also holds the skills taken from other repositories at
  `/opt/moody-skills/<name>`, read-only and checked against their lock as it is
  built, with what their recipes call: LibreOffice, Poppler, qpdf, Tesseract,
  ImageMagick, their Node.js packages on `NODE_PATH`, and Chrome for Testing
  under the studio's Playwright (`with_skills`, `with_skills_proven`,
  `addons/modal/README.md`, "Skills taken from upstream").
- **One tool drives every engine.** An app's command channel is the launcher
  function named after it, `<app id>_call(sandbox, method, params=None,
  timeout=60) -> dict` in `addons/modal/sandbox.py` (`filmcraft_call`,
  `soundcraft_call`, `cadcraft_call`), which the control plane finds by that
  name. The agent's `engine_call(engine_id, method, params)` reaches whichever
  app the engine runs, so an app gains a channel with no change to the control
  plane, and an engine without one answers that it has none and is driven
  through `engine_exec` and its screen. `filmcraft(engine_id, method, params)`
  is the same call for a FilmCraft engine.
- **Work moves between engines as files.** `engine_files(engine_id, path?)`
  lists the project's folder as one engine's machine sees it (each entry's
  name, kind, size, and modification time), and the agent confirms a hand-off
  there, on the engine that receives it, before that engine opens the file.
  Hand-offs are kept in `handoff/<from app id>-to-<to app id>/`. Each turn
  starts with the project folder's path and, for each open engine, its app and
  whether it has a command channel.
- **Engines that run at the same time exchange files through the control
  plane.** An engine's machine sees the project's folder as it was when the
  machine started, plus what it wrote itself: what it writes is on the Volume
  within seconds, for every engine started later, but a running engine never
  sees another's new file, and Modal refuses to reload the Volume under an
  application with files open (measured on SoundCraft, FilmCraft, PhotoCraft,
  and CADCraft). `engine_send(from_engine_id, path, to_engine_id, to_path?)`
  carries a file or a folder from one running engine of the project into the
  other's folder, at the same path unless `to_path` says otherwise: the bytes
  stream from a command of the one machine to a command of the other, 8 MiB in
  hand at a time (`send_file` in `addons/modal/sandbox.py`), the file appears
  only once whole, and the result is its entry as the receiving engine lists
  it. It is on the Volume from both machines. From a machine outside Modal,
  between two CPU engines: 1 MB in 1.7 s, 100 MB in 5.6 s, 1 GB in 42.7 s. The
  largest transfer is configuration (`MOODY_TRANSFER_MAX_MB`, 4096 by
  default); beyond it the agent is told to send less or to restart the
  receiver, which then opens on everything the folder holds.
- **Work also passes through the library, to any app.**
  `library_keep(engine_id, path, save_to, asked?)` keeps a file an engine made as the
  newest media of a library entry, the reverse of `engine_import`, which then
  brings it into any app. `save_to` is `{tag}` for an entry there is, or
  `{section, name, tag}` for a new one, which needs the tag `engine_import`
  names it by; the entry is held to being one before the file is read, and a
  new one is made only once the file is in hand. On a machine the file is
  read from the project's folder after the checks `preview` makes; in the
  person's tab it is read through the page, as a preview's file is. This is
  the route into an app in the person's browser, which has no folder for
  `engine_send` to fill, and out of one for any other app: export,
  `library_keep`, `engine_import`. The turn's worker holds the file whole
  while it stores it, so the largest is configuration
  (`MOODY_LIBRARY_FILE_MAX_MB`, 256 by default); a larger file stays where it
  is, and the refusal says that `engine_send` carries large files between
  machines. A file kept from a tab also meets the 200 MB bound of the page's
  upload first. `asked` is true only for a file the person asked for itself
  (an export, an archive, a document): its `library` event then says
  `asked: true`, and the conversation shows such a file with its download, as
  the turn's answer. Any other file is kept for the work, quietly.
- **Every file stored fits storage's cap.** Storage keeps a file up to a size
  (`MOODY_STORAGE_FILE_MB`, 50 by default, the free Supabase plan's), and a
  long generated take runs past it (1.2 to 1.5 MB a second). Every path that
  stores a file (`Sessions.store_media`, a generation kept beside the project,
  a file sent to fal) goes through `Sessions.fitted` (`fitting.py`): a video
  or a sound over the cap is encoded again under it with ffmpeg, keeping its
  frame size, frame rate, length, and sound (H.264 and AAC, `+faststart`, the
  bitrate from its measured length with a margin, and a second, lower step
  where the first lands over), and its media item records the size it came at
  (`fitted_from`). A file that cannot be fitted (a picture, or one whose
  bitrate would fall too low) is refused in plain words, and a refusal from
  storage is said by its status and message, never its address. A
  generation storage does not keep ends with the result still held at fal:
  calling the tool again with the same arguments fetches it again, neither
  made nor charged twice.
- **The agent shows its work.** `preview(engine_id, path | paths, caption,
  kind?, compare?, look?, step?)` brings files an engine wrote in the project's
  folder into the conversation as a work-in-progress card: a frame, a range
  the agent bounced or exported, a render, a document, of whatever length the
  agent chose with that engine's own commands. Nothing in the tool is about
  one engine or one length. A file is shown as it is where a browser plays it
  and it is light; otherwise the engine's own ffmpeg, which every session
  image carries, encodes a lighter copy outside the project's folder (sound to
  AAC, video to H.264 no wider than 1280 pixels, a picture to WebP no wider
  than 2048), the original untouched. What bounds a preview is configuration:
  the largest copy shown (`MOODY_PREVIEW_MAX_MB`, 50), the size over which a
  lighter copy is encoded (`MOODY_PREVIEW_ORIGINAL_MAX_MB`, 8), and the files
  in one preview (`MOODY_PREVIEW_MAX_FILES`, 12); a preview over the first is
  refused with what to render instead. `compare` shows two files of one kind
  as before and after. The model is told each file's facts (length,
  dimensions, size, and for sound its integrated loudness and true peak, read
  by ffmpeg), not the picture or the sound; `look` also hands it one small
  picture of each file (the image, four frames of a video, a sound's
  waveform). `step` marks a look at work in progress (a viewport, a draft
  frame), which the page draws small among the agent's steps rather than as a
  result card; a version is never one. `engine_screenshot` hands the model a
  picture of the engine: a machine's desktop, or in an Unreal engine whose
  editor answers within 15 seconds, the editor's own view of its level
  (`CaptureActiveEditorView`), since the editor draws off the desktop. Only
  that view is shown to the person, as a step under the `caption` the agent
  gives it; a desktop is the program's window and is never shown (beside an
  editor that ended or is not open, the model is told the machine's report
  on it, a crash's fatal line included), and an editor that is open but busy,
  or whose capture failed, gives no picture at all: a failed capture tells
  the model the editor's own error. Previews
  are files of the bucket under `<user id>/<project id>/previews/`, never
  library entries, and go when the project does.
- **An engine can run in the person's own browser tab.** An app whose catalog
  entry has a `browser` object (`{version, sha256, project?}`: its build for
  the browser, of the release its machine image is built from, and the ending
  of its own project file) also runs inside the studio's page, in a frame of
  the site, with no machine and no credits: FilmCraft, CADCraft, VectorCraft,
  and LightCraft do. Its tier is `browser` and its id `browser:<app id>`
  (`browser:filmcraft`).
  No session is recorded for it, and the route that starts an engine refuses
  the tier, since the page starts it. The agent's tools run on the server, so
  they reach the app through the project's event log, which the page already
  polls every second while a turn runs (`moody/control/browser.py`): a tool
  writes a `browser_request`, one page claims it (`browser_claim`), does it
  through the app's own command interface (its `request`, or LightCraft's
  `command`), and answers (`browser_result`), with any file it makes, a
  screenshot or an export, uploaded beside the answer. A project open in two tabs runs a
  command once: the database keeps one claim and one result per request. A
  request no page claims within 15 seconds is withdrawn, so that no page runs
  it later, the engine is recorded as `closed`, and the agent is told that
  the person's tab is closed or in the background and what to ask of them. A
  claimed request has a bound by operation: 120 seconds to open, call, or
  read, 30 for a screenshot, 300 for an import and 30 more for each file it
  brings (an app with no import of its own takes up to 30 seconds to refuse
  a file it does not read, 10 on LightCraft), and 15 to close. The same
  tools drive it: `engine_start(app, "browser")` opens it, writes no
  `engine` event, and asks the person nothing, as no start does;
  `engine_list` lists it while its page last said `ready`,
  `engine_call` and `filmcraft` call it, `engine_screenshot` hands the model
  its window (never shown to the person, who has the tab), `preview` shows files the app holds or exported, by their path or
  name, as they are (a tab has no ffmpeg, so nothing is measured or encoded
  lighter, a file a browser does not play is a file to open, and a `look` is
  made by the turn's worker), `library_keep` keeps one in the library,
  `engine_import` has the page fetch each entry's newest file by a signed
  link, `engine_show` puts it on the Screen, and `engine_stop` closes it.
  FilmCraft takes an imported file into its own file table and answers with
  its path there; every other app is handed it as a dropped file is (a
  document of its own, or a photo into LightCraft's library), and the answer
  says for each file whether the app showed it took it (`opened`), with
  `path` null and `how` it was done, and lists a refused file under
  `errors`. `engine_exec`, `engine_files`, and the Unreal tools need a
  machine and answer with what works instead. Measured on FilmCraft 0.20.1's
  build for the browser: it answers only while the person's Moody tab is in
  front (a tab in the background gets no frames, and the page answers such a
  request at once with an error), it has no shell and no project folder (its
  files are in a table of its own: `/files/<name>` for imported media,
  `/exports/...`, `/projects/...`), and H.264 export fails there, while
  frames (PNG, JPEG), GIF, WAV, and MJPEG `.mov` export. What each app's
  build does in a tab, as measured on it (FilmCraft 0.20.1, CADCraft 0.20.1,
  VectorCraft 0.24.1, LightCraft 0.21.1), is told to the model in one wording
  (`browser.MEASURED`): the system prompt carries it for the discipline's own
  engines, and a start in the tab answers with it for its app. CADCraft
  starts with no drawing open, opens DXF and SVG, keeps the drawing in front
  as DXF, and writes no DWG there; VectorCraft opens SVG, PDF, PNG, and JPEG,
  each as a document, keeps the document in front, reopens it under the
  title stored inside it, and keeps an export for the agent only when it is
  asked with `wait: true`; LightCraft runs commands by id only, with no
  `ui.*` methods, takes photos only through the page's import, and keeps its
  library in the browser, one for every project there, with nothing stored
  with the project. So the agent prefers a tab while the person is there and
  watching, and what a tab cannot do (FilmCraft's H.264 export, proxies, and
  mask tracking, CADCraft's DWG, a measured LightCraft render, anything that
  needs a shell) and work while the person is away go to a cloud engine.
  `engine_send(from_engine_id: "browser:<app id>", to_engine_id)` is that
  hand-off: the page keeps the project file its engine saved and a manifest
  of the library media the project uses in storage, and the machine
  downloads both, by signed links, into `<project folder>/browser/<app id>/`
  (the media under `files/`), and answers with where each file landed, which
  media the library no longer has, and how the project is opened there
  (`browser.REOPENED`): FilmCraft's names its media as `/files/<name>` and is
  relinked to where they landed, and every other app's is the one document
  that was in front. An app the catalog names no project file for
  (LightCraft) keeps nothing with the project, and a send from it is refused
  with the library's route. Nothing is sent the other way: a file reaches a
  tab through the library.

## GitHub

A person connects their own GitHub account once, as the user authorization of a
GitHub App the control plane holds (`GITHUB_APP_CLIENT_ID`,
`GITHUB_APP_CLIENT_SECRET`, `GITHUB_APP_SLUG`), with repository Contents (read
and write) and Metadata (read). Its user token lasts eight hours and is kept
sealed beside the refresh token that renews it; the control plane refreshes it
before using one about to expire. The repositories a person can link are those
the app is installed on that they reach; where one is missing ("Don't see your
repository?"), the app's installation page installs it, or sends an
organization's owners the member's request, which an owner approves once. A
Games project can start linked, imported from GitHub in the new-project
dialog. The app makes no repositories: a new one is made on GitHub's own page,
then linked. The token stays in the control plane. The repository may be a
whole team's, so the agent reads it freely and saves the project's documents
only to a branch of its own, `moody/<project name>-<the project id's first
eight characters>`, made from the default branch's head the first time; it
never writes to the default branch or to a branch it did not make, and each
save gives the person the compare link from which they open a pull request.
A project links up to eight repositories; each GitHub tool takes `repo`, one of
them, and acts on the main one without it. The agent's branch has the same
name in each repository it saves to, with a pull request of its own in each.

`github_save` takes a text (`content`) or, instead, `from`: a file or a folder
of the project's folder on the workspace, saved at `path` as one commit, binary
files included (`repository_save.py`). The workspace lists it first
(`repository_listing.py`): a path or link that leads out of the project's folder
refuses the save, as does a file that looks like a credential; `.git` is left
out; and more than 1,000 files, a file over 25 MB, or 100 MB in all is refused
with the largest named, for Git LFS or the person's own push. A file the branch
already holds is not sent again, nothing in the repository is deleted (the
result names what the folder no longer has), and a head that moved is built
over once more, never forced. Workflows are never written.

An Unreal engine of a project linked to a repository clones its main one (the
first it links) as it starts: the control plane mints the person's token afresh (refreshing it where it has
less than seven hours left) and hands it to the machine in an ephemeral Secret
of that start, with the repository, the branch (the project's, else the
default), and the name and `<id>+<login>@users.noreply.github.com` address the
person commits under. The machine clones into `<project folder>/<repository
name>` with Git LFS and reports how far it has come (`clone`), which the
engine's card and the agent's turn read.

Unreal Engine's editor comes installed on every Unreal machine while the
catalog lists Unreal as `available`, and nothing asks a person for Epic: the
Epic Games connector and "Connect Epic" show only while it is listed as `byol`
(Settings, Connections, keeps a Disconnect for an account that connected Epic
before). In that `byol` route the editor is licensed through a second, narrow connection,
"Connect Epic": an OAuth App that asks for `read:packages` alone
(`EPIC_GITHUB_CLIENT_ID`, `EPIC_GITHUB_CLIENT_SECRET`), since pulling from
`ghcr.io/epicgames/unreal-engine` takes a token that reads packages across
GitHub, which a GitHub App's token cannot. Whether the connected account is
linked to Epic is the registry's own answer (`linked`), and an Unreal engine
started while it is brings the user's own copy of the editor, pulled with that
token. Without the link the engine still starts, as the desktop the editor
would stream beside, and the studio shows the steps that link GitHub to Epic
with the "Connect Epic" button.

## Socials

A person connects to a project the places its work is posted to, and that
project's agent can post there: a render a routine made every morning goes to
the team's Discord channel without anyone carrying it. A social belongs to the
one project it was connected in, unlike GitHub, which is the account's: that
project's Socials panel lists it, and it is posted to, renamed, tested, and
disconnected there alone. Every other project of the account lists none of it,
and shows "Connect socials" until one is connected or added in it (below); the
same channel may be connected in several projects, each its own social. This holds for every
network. A project connects up to `MAX_SOCIALS` (20), and deleting a project
forgets its socials, deleting on Discord first the webhooks Moody made there
and on Upload-Post the project's profile (a failure there does not keep the
project). The networks the panel offers are `catalog.json`'s `socials`, each
`available` or `soon`; the ways this deployment can connect each are the
health's `socials`, which names Discord only where the deployment can keep a
credential (`MOODY_SECRET_KEY`), and Instagram, TikTok, YouTube, and X only where
it has Upload-Post's key (`UPLOAD_POST_API_KEY`); a network it does not name is
not offered.

The dialog the panel opens is one page of everything there is to connect, in
four sections: the socials, the ad platforms (below), analytics and commerce,
and creative assets. A service that can be connected here has a button in its
brand's colors, and says so where the project has accounts of it; every other
says "Soon". The services Moody only announces, which are the last two sections
and every ad platform but Meta Ads and Google Ads, are named in one place,
`ANNOUNCED` in `web/src/studio/connectionRows.ts`, and nothing connects them.

Discord is the first, and needs no service between Moody and it: a Discord
webhook posts a message with files to one channel, and its address is the
whole credential. A person connects a channel one of two ways:

- **Through Discord's page** (`oauth`), where the deployment has a Discord
  application (`DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, its redirect
  `<api>/v1/socials/discord/callback`, one address for every project): the
  control plane sends the person to Discord's authorization with the
  `webhook.incoming` and `guilds` scopes and a signed `state` that names the
  person, the project, and the page to return to, Discord has them pick a server and a channel, and the code it
  returns is traded for the webhook Discord made there, which is kept in the
  project the state names where that project is still the person's (else the
  webhook is deleted on Discord again). The access token that
  comes with it reads the picked server's name once, from the person's list of
  servers, which names the social (Discord names the webhook after the
  application, and names a channel to an app only through a bot in its server);
  nothing else of the person's Discord account is asked for, and the token is
  not kept.
- **By pasting a webhook's address** (`webhook`), which needs no application
  and works on every deployment: in Discord, the channel's settings,
  Integrations, Webhooks, New Webhook, Copy Webhook URL (it takes the Manage
  Webhooks permission). The control plane accepts only a Discord webhook's
  address, rewrites it onto `https://discord.com/api/webhooks/`, and asks
  Discord for it before keeping it, so a mistyped one is refused at once.

The address is sealed under `MOODY_SECRET_KEY` (purpose `social credential`)
and never leaves the control plane: not to the page, which sees a social's
name and where it opens, and not to a machine. Disconnecting forgets it, and
deletes on Discord a webhook Moody made through Discord's page; one the person
pasted stays in the channel's settings, where they made it.

A project starts with no socials, but the person need not connect again what
they connected elsewhere: the dialog the Socials panel's + opens lists above
its sections, where there are any, the channels and accounts the person connected in their
other projects that this project has not (`GET .../socials/elsewhere`), each
once, newest first, with an Add on each and one Add all; connecting another
account follows below it as before. Only the person's own socials are listed,
with what the project's own list shows of them and never a credential, and
none that cannot work: a network this deployment does not offer, an account
its network asks to sign in to again, or a channel whose address no longer
unseals. A Discord channel is added as it is (`POST .../socials/elsewhere`): a
social of this project with the same name, channel, server, and way it was
connected, its address sealed afresh. A webhook Moody made on Discord's page
stays on Discord while any social posts through it, so the copy keeps posting
after the one it came from is disconnected or its project deleted, and the last
of them to go deletes it there. An Instagram, TikTok, YouTube, or X account
cannot be copied, since Upload-Post holds its sign-in on its own project's
profile: it is listed with a Sign in that opens that network's sign-in page for
this project, and only where this project has no account of that network yet.

The agent posts with `social_post`: a message of up to 2,000 characters and up
to ten files, from the library by tag or from the project's folder on an engine
or its workspace, read whole up to 100 MiB in all (Discord itself takes 20 MiB a
file on a server without boosts, more on a boosted one, and says so where a post
is larger). A post is seen
by everyone in the channel, in the person's name, so the person approves each
one, unless they answered "always" for the project, which is what a routine
that posts runs on. That approval is no way of asking: the agent posts only
when the person asks for a post (or a routine they set up says to), and files
the person asks to be sent or shown go to the conversation (`preview`). The
project's state lists its socials by id and name each turn, and the agent
posts to those alone: an id of another project's social is refused as unknown.
Discord answers a post with the message, whose link the tool returns.

Instagram, TikTok, YouTube, and X are reached through Upload-Post
(`api.upload-post.com`), where the deployment has its API key
(`UPLOAD_POST_API_KEY`); without it the health's `socials` does not name them
and the panel does not offer them. The key never leaves the control plane, and
a social of these holds no credential of its own: each project is one
Upload-Post profile, `moody-<project id>`, made the first time the project
connects one of them, and the accounts the person signs in to on Upload-Post's
page are that profile's. A person presses +, picks the network, and the
control plane asks Upload-Post for a page, good for 48 hours, that connects
only that network to the project's profile (`POST .../socials/{network}/connect`);
they sign in there and press its button back to Moody, which returns them to
the page they left with `social=returned&network=<network>`. The page then
reads the profile again (`POST .../socials/sync`), which adds a social for each
of these networks connected on it, updates the handle and whether
Upload-Post asks for the account to be signed in to again, and forgets one no
longer connected; the panel does the same each time it opens. `GET .../socials`
reads Moody's database alone. The same route connects the network again where
it needs it (`needs_reconnect`). Disconnecting one disconnects the account from
the project's profile on Upload-Post as well, and deleting a project deletes
its profile there (best effort, as Discord's webhooks are). A project's agent
reaches its own profile alone: the profile's name is derived from the project
the social belongs to, never taken from the page or the model. Where the
deployment's Upload-Post plan has no profile left, connecting is refused with
that said plainly.

`social_post` posts to these with the text as the caption: YouTube takes one
video and a `title` (up to 100 characters); Instagram and TikTok take one
video, or images (Instagram up to 10, TikTok up to 35). X takes text alone
(Upload-Post's text endpoint), or text with one video or up to 4 images, and
has no title (one given is refused); its text is one post of up to 280 characters, counted as code
points (X weighs most emoji and CJK as two and a link as 23), and a
longer one is refused with its count rather than threaded or cut, so what the
person approved is what goes out. Upload-Post strips links from X posts unless
the deployment's plan has its X Links add-on. A post's files and its kind are
checked by name before any file is read. `privacy` is `public` (the default),
`unlisted` (YouTube alone), or `private` (YouTube and TikTok; Instagram and X
have none and refuse it). The files are read whole up to 300 MiB in
all, which takes any file the library keeps and leaves the agent's worker
(2 GiB, of which its own program takes near 760 MiB) room for the files and a
copy of them as the form is sent. Upload-Post publishes in the background: the tool waits up to three
minutes for its result and returns the post's link, or says the post was
accepted and is still publishing, with its request id. A social that needs
reconnecting is refused until it is. An X post past the account's daily limit
(or the plan's daily X allowance) is refused as a 429 saying so, and one X did
not confirm is reported as possibly out, to be checked on X before posting
again, and is never sent again on its own. The panel's test post is Discord's
alone, since a post on these is public.

### Ads

The Socials panel has an Ads group for the project's Meta Ads and Google Ads
accounts, whose agent reads their performance and manages their campaigns. They
are reached through Pipeboard's Partner API (`pipeboard.co`) and its MCP
servers (`meta-ads.mcp.pipeboard.co`, `google-ads.mcp.pipeboard.co`), where the
deployment has its partner key (`PIPEBOARD_PARTNER_KEY`); without it the
health's `ads` is `{}`, the panel shows the platforms as coming soon, and the
agent has no `ads` tool. The key never leaves the control plane.

With the key, `MOODY_ADS_FOR` says who ads are for: `everyone`, which it is
unless set, or `team`, for the accounts of `MOODY_TEAM_EMAILS` alone. The health answers
anyone alike, so its `ads` says what the deployment connects, and the person's
own `GET /v1/me` says whether that is for them (`ads_open`). The page offers a
platform only where both do, and until both are read shows what a deployment
without ads shows. For a person ads are not for, the control plane does as
without the key: connecting is refused in the same words, a sync only lists,
and their agent has no `ads` tool and is told of no account. One who connected
accounts before ads were kept to the team, or who then left it, still sees them
and disconnects them, and cannot reconnect one.

Each project is one Pipeboard user, made under the external id `moody-<project
id>` the first time the project connects an ad account, whose id the control
plane keeps (`ad_profiles`) and sends on every request for the project, never
taking one from the page or the model.

A person picks a platform and presses on, and the page opens a tab within that
press, asks for the sign-in link (`POST .../ads/{platform}/connect`), and sends
the tab to it; where the browser keeps the tab from opening, the page shows the
link to press instead. Where Pipeboard lands the person once they signed in is
not known, so nothing depends on it: the page they left says to finish in the
other tab, and reads what was connected (`POST .../ads/sync` with the platform)
when they press "I've finished", and once by itself the first time the page is
in front again. It never asks on a timer. Pipeboard is told a page to return
them to all the same (`return_to?ads=returned&platform=<platform>`), and a
studio opened at that address reads the platform the same way. A read that
fails says why; one that finds no new account says that, and that the sign-in
may not be finished.

A sync goes through each platform's own listing tool, and asks as few as it
can, since a listing may count against the 30 commands a week Pipeboard gives a
user without a paid slot: one that follows a connection asks that platform
alone, and the quiet one, as a project with ad accounts opens, only the
platforms it has accounts of. An account newly listed is kept, one kept takes
its name and currency again, and one no longer listed goes; a platform whose
listing its server answers as an error keeps its accounts, marked as needing
reconnecting. An answer Moody cannot read as a listing is a refusal, and changes
nothing. A project keeps at most 20 ad accounts.

Disconnecting an account forgets it for good as far as Moody goes. Pipeboard
offers no call that disconnects an account or deletes a user, so it goes on
listing the account until the person revokes the sign-in on the platform;
Moody's row stays as the mark of that (`ad_accounts.state`, `forgotten`, with
the account's id on the platform and neither its name nor its currency), and a
quiet sync leaves it. Connecting the platform again is the person's word to use
its accounts, and brings back every one it lists. Only an `active` row is an
account of the project's: no other counts toward its 20, is listed, or lets the
agent reach the platform, and a call of the agent's that names a forgotten
account is refused. The sign-in is a platform's, not one account's, so while
another account of the platform stays connected, a listing of all of them, or a
call by the id of a campaign, still reaches the forgotten one's; a change there
asks as every change does. Deleting a project deletes its rows and its Pipeboard user's id. Ad accounts are
their own table, so `social_post` and the socials the agent's state lists never
see one. What the Partner API answers, and what of Pipeboard is not yet
observed, is in one place (`moody/control/pipeboard.py`).

**The ads department.** A project has one ads plan (`ads_plans`): the
objective in the person's words, a budget for each calendar week or month, one
to four metrics to judge by with the deciding one first, and notes. The person
sets it on the page, or approves the card the agent proposes it on. It says
what the agent works toward and is no cap on the platform. The ads specialist
(`moody/agents/ads.md`) is the subagent the agent hands ads work to: it judges
by the plan and by the account's own history, proposes, and carries out what
was agreed. Every change on a platform waits for the person, each time, whoever
of the two asks, and none is made on a clock: work while the person is
away has no tools, so it reaches neither `ads` nor the plan.

Each change tried is logged once with the reason the agent gave for it
(`ads_decisions`): `done`, `declined`, `expired` where nobody answered or the
turn stopped first, or `failed` with the platform's words. Beside the reason
and what the card said, it has the change in one plain line (`change`): the
tool, the account by its name, and each argument, with money in the account's
currency. The control plane writes it from the tool and the arguments. One
refused before the person was asked, one approved in a turn that stopped before
it ran, and one whose worker was lost while the platform had it, leave no
entry. A change that was made and could not be logged stands, and the log of
the service says so.

The figures of the overview are readings (`ads_snapshots`), an account over a
span of days by campaign, which the agent keeps with `ads`'s `record` from
platform reads of the same turn. The server looks for each figure's digits in
the answer and divides by the unit itself, and refuses the reading, naming the
figure, where they are not a number there; a ratio is worked out of the sums on
each read and never stored. That a figure is its campaign's own and not another
of the same answer's, and that the span is the one the platform was asked for,
are the agent's word. The period is the calendar week from Monday, or the
calendar month, in UTC. With a plan, each account's latest reading from the
period's first day is shown; where there is none, the newest span read is, and
the period's `spent` is null. The project's connected accounts that no reading
shown is of are named beside the figures (`unread_accounts`): until none is
left, the spend is that of the accounts read and is never said to be the whole,
on the page or to the agent. An account the agent read and found without
campaigns is kept as a reading that holds none, from a read of that very
account; its spend, results, clicks, and impressions are 0, its ratios null,
and the counts 0, which is another answer than no reading at all. Forgetting an
ad account deletes its readings and keeps the log. `moody/control/ads_plan.py`
holds these rules.

#### The Ads panel and the dashboard

The right column's Ads panel, after Socials, shows where ads are for the person
and the project has an ad account or a plan: the period's budget and what was
spent of it, the days the figures cover, the plan's metrics with their change
against as many days before and what a result is, how many campaigns run, and
when the figures were read. It says so where the period is not read yet, where
a connected account is not in the figures ("Not read yet:" and its name), where
the campaigns count different results, and where accounts in another currency
than the plan's are left out of the sums. "Open dashboard" opens the same over
the whole window with every metric that has a value, the campaigns in the order
the person picks, each decision with its reason, what it changes, and its
outcome, the card's whole text folded under it, and the plan in a form. The
studio stays mounted under it.

The page never changes an ad platform. "Refresh figures", "Review with Moody",
"Pause", "Resume", "Change budget", and "Set up the plan" each send a message
in the chat as the person, naming the campaign, its identifier, its platform,
and its account, and the agent asks before each change. While a turn runs, or
where the agent cannot take a message, the request waits in the message box. The
plan is the one thing the form saves itself. The page reads the overview as the
project opens, as the window is come back to, as a turn ends, and as the
dashboard opens, and on no timer (`moody/web/src/studio/ads/`).

## Contract: the control plane's API

Every route takes the Supabase access token (`Authorization: Bearer`), as the
existing routes do, except GitHub's and Discord's callbacks, which their
redirects reach with a signed `state` instead, the play route (`GET /v1/play/{share}`)
and the page route (`GET /v1/page/{share}`), which anyone with a shared game's or a public
page's link reaches without one and which answer JSON, and the two
guest routes ("Contract: a signed-out visitor's first reply"). Refusals are
`{"detail": "..."}`, with the same text under `error` for the first pages, and
the status that says why.

```text
GET    /v1/health                          {ok, agent, github, epic, generation, socials, ads, media_limit_bytes, rates}:
                                           which integrations are configured, the ways each social network can
                                           be connected here, a network missing where it cannot be (`{"discord":
                                           ["webhook", "oauth"], "instagram": ["upload-post"], "tiktok":
                                           ["upload-post"], "youtube": ["upload-post"], "x": ["upload-post"]}`
                                           at most, `{}` for none), the ways each ad platform can be connected
                                           (`{"meta": ["pipeboard"], "google": ["pipeboard"]}` where
                                           PIPEBOARD_PARTNER_KEY is set, else `{}`; whether they are for
                                           the person is `ads_open` of GET /v1/me),
                                           the largest file the library takes, and each machine tier's price in
                                           credits an hour, by tier; `guest: {open, turnstile_site_key,
                                           prompt_characters}`, whether a signed-out visitor's first prompt is
                                           answered here and the Turnstile site key its page uses; `moody:
                                           [MoodyGroup]`, what Moody's own connector does here, `[]` where it
                                           is not listed
GET    /v1/card-frame                      the document an `html` card's frame is opened on, with the policy that
                                           confines the card; no credential, the same for everyone. The frame it
                                           makes for the card is given `allow="midi"`, so a card may use Web MIDI
GET    /v1/artifact-frame                  the same document, for an artifact's page, with the card's policy
                                           widened to the hosts `ui.json`'s `artifact` lists for scripts, style
                                           sheets, and fonts, and with `'wasm-unsafe-eval'`; no credential, the
                                           same for everyone
GET    /v1/game-frame                      the document a Three.js game runs in, with a policy that lets it reach
                                           no network; no credential, the same for everyone, cached for five
                                           minutes as the card's
GET    /v1/play/{share}                    {name, game: GameManifest | null, web: string | null, unreal: bool,
                                           now}: a shared game, exactly these keys. `unreal` is true for a game
                                           made with Unreal Engine, which the play page credits as Epic's
                                           license asks (moody/UNREAL.md), false for a Three.js game. A Three.js game's `game` has its files
                                           signed for this reading, a game never changed yet being the new
                                           game's manifest (rev 0), and `web` null; an Unreal project's `web` is
                                           the play site's `<play site>/<share>/` once a build is live, null
                                           before, and `game` null. No credential. 404 "This game is no
                                           longer shared." for an id not shaped as one, unknown, stopped, or a
                                           project whose kind plays no game and that is no Unreal project; 429
                                           for a client past its reads of the database this minute. Writes nothing;
                                           `Cache-Control: no-store`, `X-Robots-Tag: noindex`, `Referrer-Policy:
                                           no-referrer`. "Contract: a Three.js game" has its rules
GET    /v1/page/{share}                    {title, url, media: [{name, kind, url, thumb_url?}]}: a public page,
                                           exactly these keys, its HTML at `url` and the library files it shows,
                                           signed for this reading. No credential. 404 "This page is no longer
                                           shared." for an id not shaped as one, unknown, or ended, and for a page
                                           whose entry or file is gone; 429 for a client past its reads of the
                                           database this minute. Writes nothing; `Cache-Control: no-store`,
                                           `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`. "A public page"
                                           has its rules
GET    /v1/projects/{pid}/pages/{name}/share
                                           {share: string | null, url: string | null}: whether a published page is
                                           public, `url` the site's `/page/{share}`; both null while private.
                                           `{name}` is the name its `artifact` events carry. 404 for a project that
                                           is not the person's, and 404 "There is no such page in this project."
                                           for a name no page was published under, or whose entry is gone
POST   /v1/projects/{pid}/pages/{name}/share
                                           {share, url}: makes the page public, the existing link while it is one.
                                           Owner only, refused as GET is
DELETE /v1/projects/{pid}/pages/{name}/share
                                           204: the page is private and its link ends, also where it was private
                                           already; public again makes a new id. Refused as GET is
GET    /v1/projects                        {projects: [Project]}, most recently updated first
POST   /v1/projects                        {name?, discipline?, format?, github_repo?, github_branch?, guest?: {id,
                                           secret}, style?} -> {project}; with `guest`, the project starts from that
                                           first reply (404 gone, 409 still being written, no project made);
                                           `style` is a video style's id (`styles.py`), 400 "Unknown video
                                           style." for one the catalog has not, and with `guest` and no
                                           `style` the reply's own
GET    /v1/projects/{pid}                  {project}
PATCH  /v1/projects/{pid}                  {name?, pinned?, library_sections?} -> {project}
DELETE /v1/projects/{pid}                  204
GET    /v1/projects/{pid}/engines          {engines: [Session]}
POST   /v1/projects/{pid}/engines          {app, tier, region} -> {engine: Session}. 400 "{App} needs a machine with
                                           16 GB of memory or more." on a tier short of the app's `min_memory_gb`;
                                           409 "This project's Unreal Engine is open already: use that one, or
                                           stop it first." for a second Unreal engine of a project (queued,
                                           starting, or running), which adds " To watch it work, choose Open
                                           Unreal Editor." where the open one has no editor picture
GET    <play site>/healthz                 200 "ok", `Cache-Control: no-store`, with no lookup: how an operator
                                           checks that an address (the custom domain `MOODY_PLAY_DOMAIN`)
                                           reaches the play site before players are sent to it
GET    /v1/projects/{pid}/engines/{sid}/unreal-projects   {projects: [UnrealProject]}; 409 unless a running Unreal engine
GET    /v1/projects/{pid}/engines/{sid}/clock   {clock: {idle_stop_at, limit_at}}: when the machine stops unused
                                           and when its 8 hours end; reading it is not use. 404, 409 unless running
POST   /v1/projects/{pid}/engines/{sid}/keep    {clock}: counts as use, so the idle stop moves away (the Screen's
                                           "I'm here"). 404, 409 unless running
ANY    /v1/relay/{connector}/{path}        a machine's request to a connected service (treg, fal, ElevenLabs),
                                           sent on with Moody's key and its answer streamed back: the machine's
                                           relay token in X-Moody-Relay-Token (from its proxy, with the host in
                                           X-Moody-Host) or the service's own header (Moody's `treg`). Only the
                                           paths each connector passes; counted against the machine's and the
                                           account's daily limits; a thing an account made (a voice) is its own
                                           (relay.py). 404 for no such connector, 401 for no running machine's
                                           token, 403 for another host or path, 402 at a limit or at no
                                           credits. A call treg names a cost for is charged it under what it
                                           made, as the agent's calls are
POST   /v1/sessions                        a start by an account without a plan or credits bought or granted is
                                           refused 402, "Cloud engines and video open with a plan or with
                                           credits added to your account; free sign-up credits don't cover
                                           them."; at no credits 402, "You are out of credits. Top up to
                                           start a session."
POST   /v1/sessions/{sid}/link             {stream?} -> {url}: a fresh link to the desktop, or to the stream named;
                                           404 for `Unreal` on an Unreal engine without the editor's picture
DELETE /v1/sessions/{sid}                  stops an engine (existing)
GET    /v1/projects/{pid}/events?after=N   {events: [Event], more, running}: up to 500 events after N, as a page
                                           polls; `more` on a full page, which the page follows with the next
                                           at once
GET    /v1/projects/{pid}/events?tail=true {events, running}: the log's end, the newest 200 events reached back to
                                           where the oldest turn among them started (its opening message), 500 at
                                           most, so a page opens a session at its end in one request and the
                                           turns fold
GET    /v1/projects/{pid}/events?before=N  {events, running}: up to 500 events before N, in order, which a page
                                           fills in behind the end with, toward the start; empty at the start
POST   /v1/projects/{pid}/seen             {timezone?} -> {project}: clears `attention`, as the page does while the
                                           person looks at the session (open, tab in view); leaves `updated_at`
                                           as it was; records that they are there (`away.py`)
POST   /v1/projects/{pid}/messages         {text, priority?, attachments?: [asset id], screen?} -> 202 {turn_id,
                                           queued}: starts a turn, or, while one runs, is queued in it (`queued:
                                           true`, the running turn's id). `attachments` are entries of this
                                           project's library, each once, at most 20; 404 for one that is not
                                           (another project's, another person's), 413 for more, and 413 for a
                                           `text` over 200,000 characters. `text` may be empty with
                                           attachments. `screen` is where on an edit's timeline the
                                           person was looking as they wrote (a movie on the Cut Room, below);
                                           400 for one that is not one
POST   /v1/projects/{pid}/warm             202 {warming}: a message is coming (the session is opened, the person
                                           starts to type), so a worker for the agent's turn starts now and the
                                           message waits on no machine's start. `warming` is whether one was
                                           asked for: false while the agent is off, while a turn runs (a message
                                           now is queued in it), or within a minute of this person's last call
                                           that asked for one (`WARM_SECONDS`), so a page may call it on every
                                           keystroke at no cost; a worker stays up 20 minutes after its last
                                           turn. 404 for a project that is not the person's
POST   /v1/projects/{pid}/attachments      multipart file -> {asset}: the file a message will attach, kept as an
                                           entry of its own in the library's Attachments section, tagged after
                                           the file's name and unique in the project (`@brief`, `@brief-2`); 400
                                           for an empty file, 413 over 200 MB (`media_limit_bytes`)
POST   /v1/projects/{pid}/stop             stops the running turn -> {stopped}: whether one ran
GET    /v1/projects/{pid}/game             {game: GameManifest | null, now, share: string | null}: a Three.js
                                           game's newest manifest, its files signed for this reading, the
                                           server's clock in epoch seconds, and the id of its shared link;
                                           null for a project whose kind plays no game, or before the game's
                                           first change. 404 for a project that is not the person's
POST   /v1/projects/{pid}/game/share       {share, url}: the link anyone plays the game by, `url` the site's
                                           `/play/{share}`; the existing one while it is shared. A Three.js
                                           game or an Unreal project; owner only (404 otherwise), 409 for any
                                           other project, and 409 "Publishing an Unreal game opens once you
                                           agree to Epic's license." for an Unreal project until the account
                                           agreed to its current version
DELETE /v1/projects/{pid}/game/share       204: the link stops playing; the play site stops serving it within 20
                                           s (its own cache); sharing again makes a new id
GET    /v1/projects/{pid}/web              {share, url, build: WebBuild | null, now}: an Unreal project's link
                                           (`url` the site's `/play/{share}`, both null until it has one) and
                                           what it last published (`projects.web_build`: {state: building |
                                           live | failed, id, previous, at, started, seconds, bytes, error?},
                                           `id` the build the link plays, `previous` the one live before it). 404 for a project that is not the person's,
                                           409 for one that is no Unreal project
POST   /v1/projects/{pid}/web/publish      202 {share, url, build, now}, as `GET .../web` with the publish under
                                           way: the project's running Unreal machine builds it for the browser
                                           in a job of its own (`publish_job`), minutes the first time; one
                                           already under way is answered as it stands and starts nothing. A new
                                           build goes live only once the job sees its `index.html` on the
                                           workspace Volume, within 60 seconds, else the publish ends failed
                                           with "The published game did not reach the site. Try again." and the
                                           last good build stays. The
                                           link is made when the first build goes live. 409 "Start Unreal Engine
                                           to publish." with no running Unreal engine, 409 for a project that is
                                           no Unreal project, 409 "Publishing an Unreal game opens once you agree
                                           to Epic's license." until the account agreed to its current version, 409
                                           "Unreal Engine is switching machines; publish once it is done." while
                                           its Unreal Editor opens or closes, 502 where the job could not start
POST   /v1/projects/{pid}/unreal/editor    {tier?} -> 202 {handover: UnrealHandover | null, engine: Session}: open
                                           the Unreal Editor, whose picture needs a machine with a GPU. The
                                           project's open Unreal engine is replaced by one on `tier` (one of the
                                           switched-on tiers with a GPU that fit Unreal, the cheapest unless
                                           named) in a job of its own (`handover_job`): it saves everything and
                                           quits the editor on the first machine, stops it, waits until its last
                                           writes reach the workspace Volume, starts the second on the same
                                           project, and puts its Unreal view on the Screen; `engine` is the one
                                           that was open. With no Unreal engine open, the editor's machine is
                                           started directly (`handover: null`, `engine` the one started). Owner
                                           only (404 otherwise); 409 for a project that is no Unreal project,
                                           whose editor is open already, whose engine is still starting, whose
                                           switch is under way, or whose publish is under way ("A publish is
                                           under way; open the editor once it is live."), and where no machine
                                           with a GPU is switched on; 400 for a tier without a GPU or unknown;
                                           402 and 409 as a start; 502 where the job could not start
DELETE /v1/projects/{pid}/unreal/editor    202 {handover, engine}: close the Unreal Editor, the same switch back
                                           to Unreal Engine's machine without a GPU (`builder`). 409 where the
                                           editor is closed already, no Unreal engine is open, or no machine
                                           without a GPU runs Unreal here; otherwise as `POST`
GET    /v1/projects/{pid}/library          {sections: [string], assets: [Asset]}
POST   /v1/projects/{pid}/library          {section, name, tag?, description?, metadata?} -> {asset}
POST   /v1/projects/{pid}/library/{aid}/media   multipart file -> {asset}
PATCH  /v1/projects/{pid}/library/{aid}    {section?, name?, tag?, description?, metadata?, status?} -> {asset}:
                                           `status` is approved, proposed, or rejected and is kept in
                                           `metadata.status` (400 for another word); a pick on a card whose
                                           options are library tags marks the chosen one approved and the rest
                                           rejected, and a card's `approves` (the tags it lists) are approved
                                           as it is locked in, unless a text field of it holds a change
                                           (`approval.locked_statuses`). The studio's Library shows the approved entries first,
                                           one tile per character and place, and the rest under Proposals
DELETE /v1/projects/{pid}/library/{aid}    204
GET    /v1/catalog?q=&kind=&pack=&limit=&offset=
                                           {items: [{id, kind, name, pack, pack_name, source, tags, thumb, file,
                                           triangles, size}], total, packs: [{id, name, source, theme, count}]}:
                                           the ready-made catalog for anyone signed in; `thumb` and `file` are
                                           the public bucket's addresses. Words are matched by full-text search
                                           and as the start of a word, ranked, ties by name; no words lists by
                                           pack, then name. `limit` 1 to 60 (30), `packs` counts the matches of
                                           each pack whatever `pack` narrows to. An empty catalog is no items
POST   /v1/projects/{pid}/catalog          {id, place?} -> {entry: Asset, placed: thing id | null}: copies the
                                           piece's model and picture inside Storage into one library entry in
                                           the section Ready-made, whose description and metadata say where it
                                           came from; the same piece again gives the same entry. With `place`
                                           in a Three.js game project, one thing of it goes into the world ahead
                                           of the start, sized from its bounds. Nothing is charged. 404 for a
                                           piece the catalog lacks and for another person's project
POST   /v1/projects/{pid}/links            {url} -> {url}: a link signed now to the file an earlier link of the
                                           project's reads. 404 for an address that is no such link, for a
                                           file outside the project's folder, and where the file is gone
POST   /v1/projects/{pid}/links/picture    {url} -> {url | null}: a link signed now to the small picture of the
                                           file an earlier link of the project's reads, or null where it has
                                           none. 404 as above for an address that is no such link
GET    /v1/projects/{pid}/made-with/{id}
                                           What was sent to fal for a file whose media item carries
                                           `made_with: id` (`made_with.shown`): {v, tool, call, endpoint, model,
                                           preset?, prompt?, sent_prompt?, references: [{role, label, kind, field,
                                           source?, tag?, name?, seconds?, host?, bytes?, url?, thumb_url?,
                                           gone?}], frames?: {first?, last?}, settings, other: [[name, json]],
                                           seed_out?, cut}. Its links are signed for this reading, each only for
                                           a path under the project's own folder, and it is never cached. The
                                           owner's alone: 404 for another person's project, for a record of
                                           another project, and for none
GET    /v1/github                          {configured, connected, login?, avatar_url?}
POST   /v1/github/connect                  {return_to} -> {url}: the GitHub App's authorization page
POST   /v1/github/install                  {return_to} -> {url}: the GitHub App's installation page
GET    /v1/github/callback                 GitHub returns here; redirects to return_to?github=connected|installed|
                                           requested|failed, or, from an installation without Moody's state,
                                           to <site>/app/?github=installed|requested with nothing exchanged
GET    /v1/github/repos                    {repos: [{full_name, private, html_url, updated_at}]}: the GitHub App's
                                           installations' repositories the person reaches
DELETE /v1/github                          disconnects -> the same as GET /v1/github
POST   /v1/projects/{pid}/github           {repo, branch?} -> {project}: adds the repository to the project's
                                           list (at most 8; one already linked, in any case, changes nothing);
                                           branch only for the main one, the first
DELETE /v1/projects/{pid}/github?repo=     -> {project}: unlinks repo, or every repository without it; the next
                                           becomes main where the main one goes
GET    /v1/epic                            {configured, connected, login?, linked: true | false | null, detail?}
POST   /v1/epic/connect                    {return_to} -> {url}: the Epic OAuth App's authorization page
GET    /v1/epic/callback                   GitHub returns here; redirects to return_to?epic=connected|failed
DELETE /v1/epic                            disconnects -> the same as GET /v1/epic
GET    /v1/projects/{id}/socials           {socials: [Social]}: the project's socials, oldest first; every route
                                           of a project's socials is 404 for a project that is not the person's
POST   /v1/projects/{id}/socials/discord/webhook
                                           {url, name?} -> {social}: connects in the project the Discord channel
                                           of a webhook the person made; 400 for an address that is not a Discord
                                           webhook's, 404 where Discord does not know it, 409 where it is
                                           connected in the project already or the project has MAX_SOCIALS (20),
                                           502 where Discord did not answer, 503 where socials are off
POST   /v1/projects/{id}/socials/discord/connect
                                           {return_to} -> {url}: Discord's page where the person picks a server
                                           and a channel for the project; 503 without a Discord application, 400
                                           for a return_to off the site, 409 where the project has MAX_SOCIALS
POST   /v1/projects/{id}/socials/{network}/connect
                                           for network instagram | tiktok | youtube | x: {return_to} -> {url}:
                                           Upload-Post's page, good for 48 hours, that connects that network
                                           alone to the project; it sends the person back to
                                           return_to?social=returned&network=<network>, which then calls sync.
                                           The project's Upload-Post profile is made here the first time. 400
                                           for a network not offered or a return_to off the site, 503 where the
                                           network is not offered here (no UPLOAD_POST_API_KEY), 409 where the
                                           project has MAX_SOCIALS or the deployment's Upload-Post plan has no
                                           profile left, 502 where Upload-Post refused or did not answer
GET    /v1/projects/{id}/socials/elsewhere {socials: [Offer]}: the person's socials of their other projects that
                                           this one has not, each channel or account once, newest first: {id,
                                           network, name, via, server, handle, way: copy | sign-in}; none that
                                           cannot work here, and never a credential
POST   /v1/projects/{id}/socials/elsewhere {ids} -> {socials: [Social], added: [id]}: adds those Discord
                                           channels to the project, all or none, and lists its socials as GET
                                           does with the ids of those asked for; one it has already is answered
                                           as added. 400 for no ids or more than MAX_SOCIALS, 404 for an id that
                                           is none of the person's socials, 409 for an Instagram, TikTok,
                                           YouTube, or X account (signed in to for each project), a channel whose
                                           address no longer unseals, or past MAX_SOCIALS, 503 where socials are off
POST   /v1/projects/{id}/socials/sync      -> {socials: [Social]}: reads the project's Upload-Post profile and
                                           adds, updates, and forgets the project's Instagram, TikTok, YouTube,
                                           and X socials to match it (never its Discord ones), then lists all
                                           of the project's socials as GET does; where Upload-Post is not
                                           offered here, only lists them. 502 where Upload-Post refused or did
                                           not answer
GET    /v1/socials/discord/callback        Discord returns here, for every project (the state names it);
                                           redirects to return_to?social=connected&social_id=<id>, or
                                           social=failed, as for a project deleted meanwhile
PATCH  /v1/projects/{id}/socials/{social}  {name} -> {social}: renames it; 400 for an empty name or one over 80
                                           characters, 404 for no such social of the project's, as one of
                                           another project of the person's is
POST   /v1/projects/{id}/socials/{social}/test
                                           -> {social, url}: posts one line saying the channel is connected to
                                           the project, and the message's link; 404 as above, 409 where Discord
                                           no longer takes the webhook (deleted in the channel), 502 where it
                                           did not answer; 400 for an Instagram, TikTok, YouTube, or X
                                           social, where a test post would be public
DELETE /v1/projects/{id}/socials/{social}  -> 204; forgets it, deletes a webhook Moody made on Discord, and
                                           disconnects an Instagram, TikTok, YouTube, or X account from the
                                           project's Upload-Post profile (best effort); 404 as above
GET    /v1/projects/{id}/ads               {ads: [AdAccount]}: the project's ad accounts, oldest first, read from
                                           Moody's database alone; every route of a project's ad accounts is 404
                                           for a project that is not the person's
POST   /v1/projects/{id}/ads/{platform}/connect
                                           for platform meta | google: {return_to} -> {url}: Pipeboard's link on
                                           which the person signs in to the platform for the project, which the page
                                           opens in another tab and follows with a sync of the platform.
                                           Pipeboard is told to return them to
                                           return_to?ads=returned&platform=<platform>, and may not. The
                                           project's Pipeboard user is made here the first time. 400
                                           for a platform not offered or a return_to off the site, 503 where ads
                                           are off (no PIPEBOARD_PARTNER_KEY) or not for the person
                                           (MOODY_ADS_FOR), 409 where the project has
                                           MAX_AD_ACCOUNTS (20) and none of the platform, 502 where Pipeboard
                                           refused or did not answer
POST   /v1/projects/{id}/ads/sync          {platform?} -> {ads: [AdAccount]}: reads connected accounts through
                                           Pipeboard and adds, updates, and removes the project's ad accounts to
                                           match. With platform, the one the person just connected: it alone is
                                           read, and its forgotten accounts come back; with no body, the
                                           platforms the project has accounts of are read, and forgotten ones
                                           stay so. A platform that answers its listing as an error marks its
                                           accounts needs_reconnect; only lists where ads are off or not for the
                                           person, or nothing was ever connected. 400 for a platform not offered, 429 where Pipeboard
                                           asks for fewer requests, 502 where it refused, did not answer, or
                                           answered with no listing, saying what it said
DELETE /v1/projects/{id}/ads/{ad}          -> 204; forgets the ad account until its platform is connected again
                                           (Pipeboard has no disconnect call); 404 as above
GET    /v1/projects/{id}/ads/plan          {plan: AdsPlan | null}. This route and the two below read Moody's
                                           database alone and answer an owner ads are not for too
PUT    /v1/projects/{id}/ads/plan          {objective, budget, currency, period, kpis, notes?} -> {plan: AdsPlan}, in
                                           place of any before. 400 with a sentence for the person that opens
                                           with the field's name, which the page's form puts its own label
                                           for, and names metrics as the page does (the agent's tool refuses
                                           by the same rules in the words its call takes), 503 where ads are
                                           off or not for the person
GET    /v1/projects/{id}/ads/overview      AdsOverview
GET    /v1/projects/{id}/ads/decisions?before=<id>&limit=<n>
                                           {decisions: [AdsDecision], more}: newest first, 50 at most and unless
                                           limit says fewer; before is the id of the last one shown. 400 for
                                           no decision of the project, or a limit out of range
GET    /v1/secrets                         {secrets: [{name, updated_at}]}: the account's secrets, by name; no
                                           route answers a value (Account secrets)
PUT    /v1/secrets/{name}                  {value} -> {secret: {name, updated_at}}: keeps it, in place of any of
                                           that name; 422 for a name or value it cannot have, 409 for a name
                                           the platform keeps or a 51st secret, 503 without MOODY_SECRET_KEY
DELETE /v1/secrets/{name}                  -> 204, whether or not the account kept one of that name
GET    /v1/memory                          the account's memory, its notes and skills (Account memory)
```

```text
Project  {id, name, discipline, format, pinned, created_at, updated_at,
          github_repos: ["owner/name"], the linked repositories in order, the first the main one,
          github_repo: "owner/name" | null, the main one, github_branch: string | null, the main one's,
          agent_branch: "moody/<adjective>-<name>-<id's first 8>", library_sections: [string],
          plan: [{id, title, status: "pending" | "active" | "done" | "blocked"}],
          attention: "input" | "done" | null}: what the session asks of its person, kept by a trigger on
          the log (20261205000000_attention.sql): an `ask`, an `approval`, or a `ui` card that waits sets
          `input`; a `user_message` or an `approval_result` clears it; a `turn_end` sets `done` unless it
          is `input`. The sidebar shows it as a dot (amber, or the name's color) on every row but the
          open one, and re-reads the list every 20 s while the tab is in view and when a turn ends,
          unreal_handover: UnrealHandover | null: the Unreal project's last switch of machines
          (20261220000000_unreal_handover.sql), null on a database before that migration,
          style: string, the id of the video style it was started in (`projects.video_style`,
          20261221000000_video_styles.sql), or "" for none; a library style picked on a card, a
          `style_picker` or a `look_picker` for the whole film, also sets it
          (`service.chosen_style`), and a style of the person's own does not,
          brand: BrandKit | null: the brand kit the agent read from the person's website
          (`projects.brand`, 20261223000000_project_brand.sql), null for none and on a database
          before that migration,
          memory?: boolean, whether its turns use the account's memory (`projects.memory`,
          20261230000000_account_memory.sql), left out on a database before that migration
BrandKit  {domain, title, tag: string | null, colors: [{hex, name, role?: "accent" | "background" |
          "text", source?: "logo" | "site"}], fonts: {headings?: {family, weight?}, body?: {family,
          weight?}}, mode: "light" | "dark" | "", logos: [{file, imported_as, kind: "logo" | "icon",
          mode: "light" | "dark" | "", width: int | null, height: int | null}], backdrops: [{file,
          imported_as, width, height}], fetched_at}: `tag` is the library entry holding the files,
          `file` each one's name in it, `imported_as` where `engine_import` puts it in the project's
          folder (`library/brand/01-logo-light.svg`)
UnrealHandover  {state: "saving" | "stopping" | "starting" | "opening" | "done" | "failed",
          to: "stream" | "board", from_engine_id, engine_id: string | null, tier, started,
          ended: string | null, error: string | null}: `to` is the picture the switch is toward,
          `engine_id` the machine it started once it did, `error` the sentence the person reads.
          One is under way while not done or failed and younger than 20 minutes
Session  the existing session shape, with project_id and app, and streams?: [{name, url}]
         for a running engine that streams more than its desktop: an Unreal engine's
         [{name: "Desktop", url}, {name: "Unreal", url}], each link minted for that
         listing of the engines, and never written to the event log; picture?: "stream" |
         "board" on an Unreal engine, running or not: `stream` on a tier with a GPU, whose
         editor streams to the Unreal view, `board` on one without, which has no editor
         picture and no `streams` (its desktop is its only stream), and for which the page
         draws the Game view: its previews and the play link; and clone?:
         {state: "cloning" | "done" | "failed", path, detail} for a running Unreal
         engine whose machine cloned the project's repository as it started
UnrealProject  {path, name, engine_association, version: "same" | "older" | "newer"
          | "source" | "unknown", opens, cpp_modules: [string], plugins: [string],
          lfs: true | false | string | null, size_bytes: number | null}: a .uproject
          in the engine's workspace, `opens` saying how this engine opens it
Asset    {id, section, name, tag, description, metadata, created_at, updated_at,
          media: [{kind: "image" | "video" | "audio" | "file", url, name, size?, thumb_url?}], thumbnail_url}:
          a file's kind is its content type's family, and `file` for everything else and
          for a vendor's own format (a DXF or DWG drawing, which browsers send as
          `image/vnd.…`): a drawing is opened by the engine that reads it, never shown as
          a picture. `size` is the file's in bytes, where the library recorded it.
          `thumb_url` is a small JPEG of the file, at most 512 px on its long side: a
          picture scaled down, a video's first opening frame that is not black, a PDF's
          first page; absent where none was made. `thumbnail_url` is the `thumb_url` of the
          first file that has one, else the first image's `url`, else null
Event    {id, turn_id, kind, data, created_at}, kind one of
           user_message  {text, queued?, priority?, messages?, attachments?: [asset id], screen?}  `attachments`
                                              are the entries the message attaches, in order;
                                              `screen` is the message's, as it was sent
           message_read  {event_id}     the agent was handed a queued message
           text          {text, reply_to?}  a piece of the agent's reply, in order; with `reply_to`, the
                                              line that tells the person the queued message of that event
                                              arrived
           tool_start    {call_id, tool, title, expected_seconds?}
                                              `title` says what the step does in the work: the
                                              agent's own `description` of it on the tools
                                              whose input says little (a shell command, an app's
                                              command, an Unreal Editor tool), else derived
           tool_end      {call_id, ok, summary, media?: [{kind, url, thumb_url?, made_with?}], cost_usd?, credits?}
                                              `media` are the files a call made; one whose file is
                                              gone is left out. `made_with` is the id of what was
                                              sent to fal for it (`GET .../made-with/{id}`), on a
                                              file a run on fal made since that was recorded `cost_usd` and `credits` are on a
                                              call that spent: what it cost Moody, and what it was
                                              charged the person
           ask           {question, options: [string], recommended?, decide_seconds?}
           plan          {items}
           library       {asset, asked?}, or {sections} when the agent set the sections; the asset
                                              is the entry as that event left it, and `asked: true`,
                                              absent otherwise, marks a file `library_keep` kept
                                              because the person asked for the file itself
           engine        {engine: Session}
           screen        {engine_id, stream}  the agent puts an engine, in one of its
                                              streams ("Desktop", "Unreal"), on the Screen,
                                              or a `board` Unreal engine's Game view ("Game")
           preview       {engine_id, caption, compare, step?, items: [{kind: "image" | "audio" | "video"
                         | "file", url, name, seconds?, width?, height?, thumb_url?, made_with?}]}  work in progress the
                                              agent shows: files an engine wrote, or its screen;
                                              `compare` makes two items a before and after pair;
                                              `step: true` marks a look at work in progress,
                                              drawn small, never a version.
                                              `board: "asset" | "overview"` marks a picture
                                              `unreal_preview` made, which the Game view shows.
                                              A video item that is a Cut Room edit's render or
                                              glimpse carries its `timeline` (a movie on the
                                              Cut Room, below).
                                              Each `url` is signed for the reading of the log
                                              that returned it, and an item whose file is gone
                                              is left out
           unreal_handover  UnrealHandover  each step of a switch of machines, the record
                                              whole, with no turn
           memory        {action: "saved" | "updated" | "forgot", id, kind, text, previous?: {kind, text}},
                         {action: "skill_proposed", name, description, body, replaces: boolean},
                         {action: "skill_saved", name, description},
                         {action: "learned", notes: [{id, topic, text, new}]},
                         or, in older logs, {action: "proposed", kind, text, id?, previous?}
                                              the agent kept, changed, or forgot a note of the
                                              account's memory, or suggested a skill for the
                                              person to keep; `previous` (on a change and a
                                              forget) is what an undo puts back; `learned`, which has no turn,
                                              is what a pass over the sessions added or rewrote (Account memory)
           turn_end      {}
           error         {message, limit?: "budget" | "steps" | "time"}  `limit` names the limit of
                                              the person's the turn reached, where that is why
                                              it stopped; the message says how much it was and
                                              that they change it in their settings; "time" is
                                              the turn's own hour, which no setting moves, and
                                              its message says a message goes on
```

The agent runs one turn at a time per project, as a Modal function the message
route spawns; it writes events as it goes and the app polls `events`. Its model
is Claude Opus 5.6 by default (`MOODY_AGENT_MODEL`), which plans, decides, and
checks, while the subagents that build run on a faster one
(`MOODY_AGENT_MODEL_BALANCED`, Claude Sonnet 5.6); it needs
`ANTHROPIC_API_KEY`, and generation needs `FAL_KEY`, both in the Modal Secret
`moody`. Library media is stored in Supabase Storage (bucket `library`,
private); `url` fields are signed and expire. The ready-made catalog's files
are in the bucket `catalog`, public, since every piece is CC0: a piece added to
a project is copied into the library's bucket, and from then on is the
project's like any other file. The log keeps a file by its
path, so every `url` in an event (a call's `media`, the files of a `library`
event's asset, a preview's items, a card's `media`) is signed for the reading of
the log that returned it, and reading the log again gives a fresh one. A link
a person follows, to download a file or open it in a tab, is asked for as it
is followed (`POST /v1/projects/{pid}/links` with the link the page holds), so
a page left open past the hour never sends its tab to a dead one. A video or a
sound the page plays asks the same route for a link it holds within five
minutes of lapsing: as it is drawn, as the pointer or keyboard focus reaches
its player, and when play starts or waits for data, so play pressed in a
conversation open for hours starts as it does in one just read. A file's
`thumb_url` is its small picture, made when the file arrives and stored beside
it, and signed in the same reading. A file stored before it had one gets it
the first time its project's library is read: that reading asks a job to make
the missing pictures, a bounded batch a job, each full batch asking for the
next, and a later reading shows them. The log's files (a preview's, a card's,
a page's, a generation's) get theirs the same way, the first time a reading of
the log shows them; a reading also signs the place beside a file where its
picture is stored, so a card that named a library entry before the entry had
a picture shows the one made since. A file whose picture cannot be made is
tried once and goes without one; one the machine or Storage failed to read for
a passing reason is tried again by a later job. A video's picture is the first
of its opening ten seconds' frames that is not black and not still fading in,
and a video black throughout them has none, so the page draws its neutral
placeholder in its place rather than a black frame. A video an address in the
agent's reply names asks `POST /v1/projects/{pid}/links/picture` for its
picture.

### The operator's admin routes

The site's admin page (`moody/web/admin/`, served at `/admin/` and linked from
nowhere) reads nine routes that answer the deployment's operator, not a user,
and writes through three; the offers and the agent's settings have routes of
their own beside them.
`moody/control/admin.py` computes all but the list of approaches, which is a file
of the control plane, from the tables and events above, over a period of `days`
whole UTC days, today's included: 1, 7 (the default), 30, or 90; any other is a 400.

```text
GET /v1/admin/overview?days=   {days, since, generated_at,
                                users: {total, new, active_1d, active_7d, active_30d},
                                projects: {total, new, by_discipline: [{discipline, projects}]},
                                turns: {total, outcomes: {answered?, error?, limit?, stopped?, running?},
                                        errors, limits: {budget, steps}},
                                spend: {model_usd, generation_usd, generations, turn_average_usd,
                                        turn_median_usd, by_loop: [{loop, usd, turns}], by_model: [{model, usd, turns}]},
                                tokens: {input, output},
                                engines: {sessions, minutes, credits, credit_usd, by_app: [{app, sessions}],
                                          by_tier: [{tier, sessions}]},
                                daily: [{day, turns, active_users, spend_usd}]}
GET /v1/admin/first-minutes?days=
                               {days, projects, marks: [60, 180], word, thing}, each of `word` and `thing`
                                {reached, median_seconds, within_minute, within_three}: how long the person of each
                                project opened in the period (`days` 0: all time) waited from its first message to
                                the turn's first words or card, and to its first preview, page, game, or file
                                (never the studio's sketch); shares are of all the opened projects, and the team's
                                accounts, guests, and projects opened under three minutes ago are left out
GET /v1/admin/models           {models: [{id, label, input, output, new}], default: {model, chosen, automatic},
                                balanced: {model, chosen, automatic}}: the Claude models on offer at the
                                provider's price per million tokens (`new`: discovered), and for the default
                                and builder roles what runs now (`inherit`: the default's), the admin's pick
                                (empty where none is on offer), and what runs with no pick
GET /v1/admin/approaches       {groups: [name], approaches: [{id, name, group, status, what, good_for, asks,
                                steps, skill, references?, tools, commands, models, source, added}],
                                models: {video, image, audio}}: every way Moody makes video, film, animation,
                                and music (`moody/control/approaches.json`), drafts among them, and the models
                                the generation tools offer; nothing of a user
PUT /v1/admin/models/{role}    {model} -> the answer above; role `default`, `balanced`, or `free`, an
                                empty model clears the pick: 404 for another role, 400 for a model that is not a Claude
                                model on offer, 503 before the migration `20270104000000_agent_models.sql`
GET /v1/admin/agent?days=      {controls, version: {id, note, created_at} | null, ready, dials, rules, bounds,
                                disciplines, tools, skills, agents, approaches, used: {days, turns}}: everything
                                the agent has as shipped, how often each was used, and the settings in use
                                (`ready` is false before the migration `20270108000000_agent_controls.sql`)
PUT /v1/admin/agent            {controls, note, after} -> {controls, version, ready}: puts settings in use as a
                                new version; 400 for a value that cannot stand, 409 where `after` is not the
                                version in use, 503 before that migration
GET /v1/admin/agent/history    {versions: [{id, note, created_at, controls}]}, newest first
POST /v1/admin/agent/preview   {controls, text, discipline} -> {ways, fits, picked, skills, agents, carried, searched,
                                prompt, tokens: {prompt, tools}, asks: {model, usd} | null}: what code decides for
                                a request under settings, saved or not; no model is asked
POST /v1/admin/agent/ask       the same body -> {model, calls: [{tool, arguments}], words, tokens, cost_usd}: the
                                model's own first step, none of it run, at the deployment's cost
GET /v1/admin/users?days=      {days, users: [{id, email, name, signed_up, last_active, credits, invited,
                                projects, turns, input_tokens, output_tokens, model_usd, generation_usd,
                                tool_calls, engine_sessions, engine_minutes, engine_credits, loop, model,
                                first: {made, minutes, ended} | null}]}
                                first: what an account new in the period got from its first visit (its first
                                turn and those begun within an hour of the one before)
GET /v1/admin/turns?days=&user=&limit=
                               {days, total, limit, turns: [{id, started_at, user: {id, email, name},
                                project: {id, name, discipline, format} | null, message, loop, model, seconds,
                                input_tokens, output_tokens, model_usd, generation_usd, cost_usd, tool_calls,
                                tools: [{tool, calls}], subagents: [{name, state}], generations,
                                connectors: [{id, name, calls}], outcome, error}]}
                               newest first; `user` is a user's id, `limit` 1 to 1000 (200 by default)
GET /v1/admin/sessions?days=   {days, sessions: [{id, user, project, app, tier, status, created_at, started_at,
                                ended_at, minutes, credits, end_reason}]}: engines on machines, and apps in a
                                person's browser tab (tier `browser`, from the page's `browser_state` events)
GET /v1/admin/pricing?days=    {days, credit_usd, items: [{id, name, about, percent, default, charges, cost_usd,
                                credits, from_allowance, from_extra, revenue_usd}], tiers: [{id, name, cost_usd_hour,
                                hour_credits, usd_hour}], plans: [{id, name, usd, week_credits, month_credits, subscribers}],
                                packs: [{id, usd, credits}],
                                granted: {plan, purchase, signup}}
PUT /v1/admin/pricing/{item}   {percent} -> {id, name, about, percent, default}: 404 for an item the catalog
                                does not have, 400 for a percent outside 0 to 100
POST /v1/admin/users/{id}/credits
                               {credits, reference} -> {balance, grant: {credits, at}, grants: [{credits, at}]}:
                                404 for an id that is no account's, 400 for credits that are not a whole
                                number from 1 to 100,000 or a reference that is not 8 to 64 letters,
                                digits, and hyphens
GET /v1/admin/users/{id}/grants
                               {grants: [{credits, at}]}: the credits granted to the account by hand,
                                newest first
GET /v1/admin/offers?days=     {days, now, migrated, credit_usd, cost_floor_usd_per_credit, plans, promotions,
                                perks, settings, models, preview}: every plan with its versions and
                                subscribers, every promotion with its Coupons and redemptions, every perk
                                with its claims, uses, and cost to Moody over the period (`offers.admin_offers`)
POST /v1/admin/plans           {id, name, blurb?, featured?, sort?, monthly_cents, annual_cents?, week_credits,
                                accept_below_cost?} -> the plan as listed, each version with its week_credits
PATCH /v1/admin/plans/{id}     {name?, blurb?, featured?, sort?, on_sale?} -> the plan; a new name renames
                                its Stripe Product
POST /v1/admin/plans/{id}/versions
                               {monthly_cents, annual_cents?, week_credits, effective_at?, accept_below_cost?} ->
                                the plan: the next version, effective now or within 90 days
PUT /v1/admin/plans/{id}/versions/{n}/annual
                               {annual_cents, accept_below_cost?} -> the plan: an annual price set once on a
                                version that has none
DELETE /v1/admin/plans/{id}/versions/{n}
                               -> 204: only a version not yet in effect
POST /v1/admin/promotions      {name, headline, percent_off | prices, intervals, months?, plan_ids?,
                                new_subscribers_only?, max_redemptions?, starts_at, ends_at,
                                accept_below_cost?} -> the promotion: {id, name, headline, percent_off,
                                prices, intervals, months, plan_ids, new_subscribers_only, max_redemptions,
                                starts_at, ends_at, ended_at, accepted_below_cost, state, coupons: [{interval,
                                id, plan_id, amount_off}], redemptions, discount_cents}. Exactly one of
                                percent_off (1 to 90) and prices ({plan_id: cents a month}) is given and
                                returned, the other null. prices is monthly alone (intervals ["month"],
                                months required), names plans on sale, each a whole number of cents from
                                $1.00 and from 10% of its list price to a cent below it, and is the
                                promotion's plan_ids (plan_ids, where given, the same plans). A fixed price's
                                Coupons are one per plan, with its plan_id and amount_off (list price less the
                                price); a percent one's carry null for both. 400 for a body outside these
                                bounds, 409 below cost without accept_below_cost, 503 for prices before the
                                fixed-price migration
PATCH /v1/admin/promotions/{id}
                               {name?, headline?, starts_at?, ends_at?} -> the promotion; a running one can
                                only end sooner
POST /v1/admin/promotions/{id}/end
                               -> the promotion, ended now
POST /v1/admin/perks           {name, headline, model, plan_ids, new_subscribers_only?, days, day_cap,
                                period_cap, starts_at, ends_at} -> the perk; 400 for a model the cost study
                                has no cost for
PATCH /v1/admin/perks/{id}     {name?, headline?, starts_at?, ends_at?} -> the perk
POST /v1/admin/perks/{id}/end  -> the perk; claims made run their days, and no new one is made
PUT /v1/admin/offers/settings  {showcase, default_interval} -> the settings
POST /v1/admin/offers/stripe   -> {objects: [{kind, key, id, ok, error}]}: every current Product, Price,
                                Coupon, and the portal's configuration made or found in Stripe; a Coupon's
                                key is <promotion>:<interval>, or <promotion>:<plan>:month for a fixed price's
```

Every offer write is bounded by `offers.py` before anything is written, and answers 503 until the pricing
migration is applied. A version's `week_credits` is the credits its plan gives a week, a whole number from 1
to what its monthly price buys at the most credits a dollar; the cost floor weighs it as a month's credits,
52 weeks over 12 months (`offers.month_credits`), against the monthly price, the annual one's twelfth, or a
promotion's price.

Every charge is what a thing cost Moody plus the margin of its item
(`catalog.json`, `margins`: the agent, images, videos, sound, connectors, and
compute, the machines), in credits to three decimals, and the ledger keeps
each under its item with its cost and project. A machine's price is a whole
number of credits an hour, its `cost_usd_hour` plus the margin of `compute`,
charged by the minute at a sixtieth of that. Modal bills a machine the larger of
what it reserves and what it uses, so a machine reserves part of its cores
(`cpu_reserved`) and may use twice its `cpu`: waiting costs little, and work runs
as fast. The pricing report's `items` are
the ledger's rows of the period by item (a machine's cost is the minutes
charged at its tier's `cost_usd_hour`), each with how many of its credits
came from plans' weekly allowances (`from_allowance`) and how many from extra
credits (`from_extra`), and its `granted` the credits the period granted into
balances by purchases, sign-ups, and plans (a `plan` row is one granted
before plans gave a weekly allowance). An account's `credits` in the users
report, and a grant's `balance`, are its extra credits. Its write sets an item's
margin, which every container of the control plane charges at within 30
seconds; it is bounded to a known item and a percent from 0 to 100, so it
moves no balance and changes no account. The other write grants credits to
one account by hand, from the accounts table: a whole number from 1 to
100,000, added once per reference the page makes for the attempt, and
recorded as a ledger row with the reason `grant`, which is what the account's
list of grants reads.

A turn is what the operator calls a session of the agent: its `message` is
the first words, about 140 characters, of the `user_message` that began it;
its tokens, cost, seconds, loop, and model are its `usage`; its generation
spend is its generations' `tool_end` `cost_usd`, or, for an event that has
none, the estimate its summary ends with; its
`connectors` are the outside services its tools reached (`admin.CONNECTORS`:
fal for generation, GitHub, the web, and each engine by its app); and its
`outcome` is `answered`, `error`, `limit` (an `error` that names one),
`stopped`, or `running` while the database has not ended it.

The routes show other people's data, so they hold to these rules:

- They exist only where the Modal Secret `moody` sets `MOODY_ADMIN_PASSWORD`
  (`Config.admin_password`); without it they are not declared, and answer 404
  as any unknown path does. The password is never in the repository or the
  site's code, both of which are public.
- Every request carries the password in its own header, `X-Moody-Admin`,
  never in the user bearer; it is compared in constant time
  (`hmac.compare_digest` of SHA-256 digests). No password, or a wrong one, is
  a 401; a client that sends five wrong ones in a row is refused with a 429 for
  a minute, the right password included. The count is kept in memory, per
  container, so it slows guessing rather than capping it: the password's length
  is what keeps it out of reach, so make it long and random.
- Every answer, a refusal included, is `Cache-Control: no-store`, and none
  carries a secret, a key, a token, a Sandbox id, a link, or more of a message
  than its opening words.
- The page keeps the password in the tab's `sessionStorage` alone and sends it
  only to the control plane, in that header; it is never in an address. The
  page says `noindex, nofollow`, Netlify sends `X-Robots-Tag` for `/admin/*`,
  and `robots.txt` disallows it. `/admin/?demo` shows the page over made-up
  figures, with no control plane.

### Publishing the ready-made catalog

The operator fills the catalog from a staging folder of the workspace Volume,
never from a route: the folder holds `index.json` (its packs, with source,
name, theme, license, source URL, author, and fetch date, and its pieces,
with pack, kind, name, tags, file, picture, bytes, triangles, and bounds)
and each piece's `.glb` and `.webp` at its id's path.

```text
modal volume put <workspace volume> <staging folder> catalog/<date>
modal run moody/control/app.py::publish_catalog --folder catalog/<date>
```

`publish_catalog` mounts the Volume read-only, takes only a folder inside it
and outside the people's own (`users/`), and checks the whole index before it
uploads anything (`catalog.problems`): ids of lowercase slugs, CC0 packs
alone, each file inside the folder under its pack's own path with links
followed, a GLB that is a self-contained binary glTF 2.0 needing no decoder
the game lacks, a WebP picture, and sizes within bounds. A folder with any
problem uploads nothing and lists every problem. Otherwise it uploads the
files, upserts the rows, and removes the pieces of its packs the index no
longer lists, so running it again changes nothing.

### The operator's settings for the agent

The admin page's Agent view (`/admin/?view=agent`) lists what the agent has and
how it decides, and sets what may be set of it. The settings are one document,
`agent_controls.controls`, that holds only what differs from the deployment:

```text
dials        {id: value}: effort, how tools are given, pace, matching, and limits
rules        {id: false}: the steps code holds the agent to that are switched off
tools        {name: {on?: false, loading?: always | searched, ask?: true, note?}}
skills       {name: {on?: false, priority?: 0-100, when?, disciplines?}}
agents       {name: {on?: false, model?: inherit | balanced | light}}
approaches   {id: {on?: false, weight?: 0-3}}
house_rules  text that closes the system prompt
```

`moody/control/controls.py` checks and reads it, and `workings.py` answers the
routes. A turn reads the newest version as it begins, within half a minute of a
save, so a turn under way ends on the settings it began with. A version is never
changed or deleted: putting an earlier one back saves it again. With nothing
saved, the prompt, the tools, and the rules are the deployment's own.

What the settings cannot do: the tools a person always approves
(`http_request`, `github_pr`, `github_merge`, `social_post`, `schedule`, and
`ads`) keep their approval, and an account's own limits and credits stand.

**Tools on demand.** A conversation starts with the tools its kind of project
uses, and the rest wait on a shelf, so a greeting does not carry the shaders or
Unreal. `control/toolbox.py` holds the one table: what every project starts
with (`CORE`), what a discipline or format adds (`KINDS`, `FORMATS`), the few
words the system prompt lists each shelved tool with (`LINES`), and what a
skill or an app loads as it is opened (`SKILLS`, `APPS`). A tool on the shelf
is loaded by `ToolSearch`, by opening what uses it, or by calling it, which
runs where its arguments hold against its schema. Loading writes nothing on the
person's page. The start is the same bytes for every project of a kind and at
every turn.

**The first turn's route.** Where no kind's opening card stands for a project's
first turn (no discipline yet, a discipline that opens on none, or a kind not
chosen: `toolbox.routed`), that turn's state carries the table of routes, the
`## The routes` section of `skills/studio/references/routes.md`: for each family
of request, the first real thing to make and the one call that makes it. Such a
project starts with those calls loaded (`toolbox.start`, `ROUTES`, `PLAY`). A
game asked for in a project with no discipline, or a game project with no kind,
makes it the catalog's first game kind as the game is first written
(`Agent.make_playable`).

How a definition arrives depends on the loop and the provider. On Claude's loop
the program names the shelved tools and keeps their definitions, its
`ToolSearch` loads them, and a skill's are handed over by hooks, in pieces the
program passes on whole; a subagent has no search, so the program sends it
every tool of its role. On Moody's loop with Anthropic's API a request names
every tool and defers the shelved ones, so nothing a later step loads changes
the start of a request; on other providers a loaded tool goes after those the
conversation had, and the step after it reads the conversation without its
cache once. `tool_loading` at `up_front` ("All at once") puts every tool back
in every request.

## Tools offered with an action

Tools that do one job in pieces are offered to the model as one tool with an `action`
(`control/merged.py`). This document names each by its operation, which is also what an event
carries and what approvals, spending, roles, and the operator's settings are keyed by. A guide
the model reads writes `tool.action`. An operation's own name is still read on Moody's loop; on
the SDK's loop the program refuses a name that is no tool of the request before Moody sees it.
`filmcraft` is offered as `engine_call`.

| Tool | Actions, each with its operation |
| --- | --- |
| `github_pr` | `open` `github_pr`, `checks` `github_checks`, `merge` `github_merge` |
| `unreal_project` | `list` `unreal_projects`, `assets` `unreal_assets`, `open` `unreal_open`, `new` `unreal_new` |
| `unreal_editor` | `open` `unreal_editor`, `close` `unreal_editor`, `picture` `unreal_preview` |
| `game_model` | `character` `game_character`, `prop` `game_prop` |
| `game_play` | `play` `game_play`, `script` `game_script` |
| `catalog` | `search` `catalog_search`, `add` `catalog_add` |
| `fal` | `search` `fal_models`, `read` `fal_model`, `run` `fal_run` |
| `treg_tools` | `search` `treg_search`, `read` `treg_tool`, `call` `treg_call` |
| `engine_files` | `list` `engine_files`, `send` `engine_send` |
| `engines` | `list` `engine_list`, `stop` `engine_stop` |
| `sessions` | `list` `sessions_list`, `read` `session_read`, `look` `session_look`, `bring` `session_bring` |
| `memory` | `save` `memory_save`, `forget` `memory_forget`, `list` `memory_list` |
| `shot` | `redo` `shot_redo`, `dialogue` `shot_dialogue` |
| `voice` | `clone` `voice_clone`, `delete` `voice_delete` |
| `shader` | `check` `shader_check`, `render` `shader_render` |
| `connectors` | `list` `connectors`, `call` `connector_call` |

## Contract: the agent on Anthropic's loop

The agent's loop is the Claude Agent SDK (`claude-agent-sdk`), the loop of
Claude Code as a library: it decides the next step, runs it, checks the
result, and goes on, with subagents, skills loaded when they are needed, the
conversation summarized as it grows, hooks, and approvals. Moody is everything
around it and stays Moody's own: the tools, the engines, the skills and
subagent definitions, the event log, storage, and the page. Other models reach
a project as tools (fal's image and video models are the first), so a better
model for one job is a tool added, never a loop replaced.

A turn is one run of the loop (`moody/control/loop.py`), in the worker the
message route spawned. The SDK runs its `claude` program as a child process
of that worker; the program gets the Anthropic key, directories made for the
turn, and the variables the deployment names (`MOODY_LOOP_ENV`), and nothing
else of the worker's environment, so no other secret of the deployment is in
a process the model steers. The program summarizes a session once a request
reads near the deployment's bound (`MOODY_AGENT_CONTEXT_TOKENS`, 150,000 by
default, at least 100,000), keeping its latest messages word for word, since
every step re-reads the whole session; the next turn resumes from the summary.

- **Tools.** Moody's tools (`TOOLS` and `Agent.tool_<name>` in
  `moody/control/agent_tools.py`) are served to the loop in process, which names
  each `mcp__moody__<name>`, and the loop's own file and shell tools are off:
  the agent reaches nothing of the machine its turn runs on. Of the loop's
  own tools four are on beside the one that starts a subagent, and the events
  call them `web_search`, `web_fetch`, `skill`, and `read`. A fetch is of a
  public web address or it is refused, and `read` reads the files of the
  skills the project is offered and no other path, both checked before the
  call runs. A tool's definition says what it looks like while it runs
  (`activity`, one of `catalog.json`'s `activities`), whether it only reads
  or depends on no other call of its step (`alongside`: the generations), so
  the loop may run several at once, and whether the person approves it first
  (`approval`). Calls of a step that may run at once do, up to ten, on both
  loops: six clips take about as long as the slowest. A spending call
  reserves fal's estimate against the balance before it is submitted, so
  calls started together are refused where they would have been one after
  another, and files kept at once into one library entry are all kept.
- **What is made from what, in one step.** A call that takes a library tag an
  earlier call of the same step saves to waits until that call has kept its
  file (`BaseTurn.built_on`), on both loops: a story's key picture, the faces
  made from it, and the card that shows them all are written in one message
  and take as long as two pictures. A waiting call holds no place among the
  ten, and its clock and its charge begin when it runs. One whose picture was
  not made is refused at once, with the tag and what to do; a card names what
  it lacks, so the next step can show the rest. A call looks only at calls
  written before it, so nothing waits on itself or in a circle, and the edit
  of an entry's own picture takes the one it has.
- **An entry is written with its file.** `save_to` takes the `status` and
  `metadata` of `library_upsert`, so a sheet or a face is written once, by the
  call that makes it.
- **Looking.** The agent is told what a tool made, not shown it: a file's
  facts cost nothing on the turns that follow, and its pixels would. Where it
  has to judge a result itself it asks to look, and is handed one small
  picture of each file: an image itself, four frames of a video on one sheet,
  a sound's waveform. `preview` and `engine_screenshot` do that for a file in
  an engine, where the engine makes the picture. `look` on `generate_image`
  and `generate_video`, and `library_look` for entries of the library, do it
  for files no engine holds: the turn's own worker makes the picture, with
  ffmpeg run as another user, with an empty environment and no network, so
  the program that parses a generated or uploaded file reaches no secret of
  the deployment. Looking shows the person nothing. A result's pictures are
  held to what every platform a model is served from takes (5 MB each as
  base64) and to 8 MB in all: one past that is replaced by a line saying how
  large it was and why, and the turn goes on (`agent.within_reach`).
- **A frame of a video.** `video_frame(tag | engine_id and path, at, save_to)`
  keeps one frame of a video, at the video's full size and as a PNG, as the
  newest image of a library entry, which a generation takes as a reference
  at once: how a chunk or a shot continues from the one before. `at` is
  `last` (the default), `first`, or a time in seconds. `last` is the last
  frame fully lit: walking back from the end past black frames (the
  thumbnails' black test, a mean brightness under 24 of 255) and past frames
  mid-fade (under nine tenths of the brightest of the half second before
  them), then back over a fade's gentle start; `first` is the mirror, past a
  fade in; a time takes the frame there as it is (`moody/control/frames.py`).
  The answer says which second it took and why ("the last 1.5 s fade to
  black") and hands the model the small picture `look` makes; a video black
  throughout keeps nothing and is answered in a sentence. The turn's worker
  reads the video as it reads one for `library_look`, by ffmpeg as another
  user with an empty environment and no network, a minute at most for each
  of its readings (its length, the brightness of every frame of its last
  minute, then the frame), and a frame over 50 million pixels refused before
  it is decoded.
- **A shader.** The `shaders` skill (`moody/skills/shaders`, every
  discipline) carries a library of GLSL functions, templates, and references,
  vendored from gokayfem/shader-skills under its MIT license.
  `shader_check(source, show, title, name)` bundles a Shadertoy-style
  `mainImage` with the library functions it calls by name and what those call,
  holds it to the library's rules (no WebGL1 names, no `#version`, no sine
  hash, whose pattern differs between GPUs), and compiles it as GLSL ES 3.00
  with `glslangValidator`;
  each problem comes back on the line of the model's own source, or names the
  library function it surfaced in. With `show` it also publishes the shader as
  an artifact: Moody's own WebGL2 player (`shader_player.html`) with `iTime`,
  `iResolution`, `iMouse`, and `iFrame`, which pauses off screen, lowers its
  resolution where frames run slow, and shows its first frame, drawn on the
  server, where WebGL2 is missing or fails; it asks nothing of the network.
  The model is handed that first frame. `shader_render(name | source, kind,
  at, seconds, fps, width, height, loop, save_to)` draws a shown shader (by
  its artifact's name) or a source into the library: a PNG still at `at`
  seconds, or an H.264 clip of 0.5 to 20 seconds at 1 to 60 fps, sides up to
  1920 and 1920x1080 at most. `loop` crossfades a clip's first second (a
  quarter of a short one) from the shader one clip length later, so its last
  frame runs on into its first. The worker draws with Mesa's llvmpipe through
  EGL in a child process (`shader_raster.py`) as another user with an empty
  environment, five minutes at most; a clip whose second frame shows the
  whole would run past that is refused before it is drawn, with the seconds
  each frame took. Neither tool spends anything.
  It spends nothing and asks no one; the agent and the animation subagent
  have it.
- **Generation on fal, any model.** `generate_image`, `generate_video`, and
  `generate_audio` take a preset (`best`, `quick`, and the like, each mapped
  to one endpoint; `quick`'s older name, `cheap`, is still read as it) or any
  endpoint id of fal's catalog in `model`. A picture whose call names no model
  is made on the person's image model, wherever in a project it is made: what
  they chose in Settings, else Nano Banana 2, at the resolution the call asks
  for. A picture on `quick` is never held for a story the person was not
  shown, since the story is on the card after it in the same message; neither
  is one made while a production's ideas are being found (`turn.developing`)
  or at `1K`, unless the operator switched `draft_pictures` off, which also
  draws it at full size. A video preset runs its words-only endpoint from
  words alone and its reference endpoint with references, as an image preset
  runs its edit, and why fal refused or failed a call is said as fal's own
  sentences, never a repr of its validation list or a link to its
  documentation.
  `fal_models` searches that catalog live by job or name, and `fal_model`
  reads one endpoint's inputs and their limits from its OpenAPI schema; both
  are cached for an hour, and neither names a price. The prompt, references (first first), size, count, duration, and
  voice go to the fields an endpoint has; references given to one with no
  field for them run on its edit or image-to sibling; `input` carries any
  other field; and the whole input is checked against the schema before
  anything is spent. `fal_run` runs any other endpoint (3D, upscaling,
  background removal, lip sync), library media placed into its file fields by
  `{field: [tags]}`, every file it makes kept in the library. Only fal's own
  hosts are reached and the key leaves no answer. Video and `fal_run` ask the
  person first, naming the endpoint and fal's estimate; an image or a sound
  runs at once. What a call cost is in its `tool_end` (`credits`) and on no
  line, card, or page of the work, and never in what the
  agent is told (below). That cost is fal's price of the
  endpoint times the units fal says it billed the call (`generation.call_cost`),
  so a call is not run until fal has given its price. A price of $1 a unit is
  a bare unit of cost, the units billed being the call's dollars (Nano Banana
  3, GPT Image 2.5), so its estimate is fal's from past calls, never $1 an
  image (`Price.counts_dollars`). Prices are kept in the
  database (`fal_prices`, migration `20261208000000_fal_prices.sql`): one fal
  gave within the hour is used by every turn and machine without asking fal
  again, whose pricing API refuses a key a few requests in quick succession,
  and one however old stands where its pricing API does not answer.
  `studio/references/generation.md`
  says how the agent chooses, the person's named model first, and how a
  picture made from a render keeps the design.
- **Made with.** Every run on fal from a tool (the generation tools, `fal_run`,
  `shot_redo`, `audio_stems`, the game tools, and `connector_call` to fal)
  goes through `Agent.submitted`, which records what was sent: the endpoint and
  the model's name, the preset, the agent's prompt and the prompt as sent
  where they differ, every reference in the order sent with its role (a
  reference, the first or last frame, a mask, a source) and the label the
  prompt names it by, the common settings, and the rest of the input, from the
  final arguments after every preset default (`control/made_with.py`). One
  row a run, in `generation_inputs` (migration
  `20261222000000_generation_inputs.sql`, row-level security with no policy),
  and each file the call keeps or previews carries its id as `made_with`,
  in `tool_end`, the library, and the preview. No link is stored: each URL the
  call signed is registered with what it stands for (a library entry's file,
  or a machine file by its path and the picture made of it before it was
  removed), any other URL is its host and file name, and a `data:` URI its
  size; the record is bounded to 16 KB and has the account's secrets
  redacted. A record that cannot be made or kept is logged, and the file then
  has none, as every file from before has none. Only the project's owner reads
  one (`GET /v1/projects/{pid}/made-with/{id}`); the events and the library
  carry the id alone, so the admin site, the share and play pages, and every
  event poll see no record.
- **The models a person chooses.** A video call that names no model is made
  with Kling 4.5 draft (`kling-draft`), and a picture with Nano Banana 2
  (`nano-banana-2`), unless the person chose another in Settings, tab Models
  (the settings `video_model` and `image_model`, `""` for Moody's choice).
  `GET /v1/media/models` lists what they choose from, the live catalog folded
  into one row per model under a product name, presets first, and never the
  provider's name, a price, or a link (`control/media_models.py`). Where the
  chosen model does not take what a call gives (references of a kind or
  number, a length, a frame, no sound), the next that does makes it, Moody's
  own choice and then Happy Wan, and the agent is told in one line; a
  resolution it lacks leaves the model as it is, and so does a length it does
  not make short of its longest, where the next one up is made and said. The
  turn's state says the two models and their limits.
- **Presets that are endpoints of the catalog.** `kling-draft` and `kling`
  (`generate_video`, Kling 4.5 at 480p and at 1080p, 3 to 43 seconds from up to
  9 pictures, its sound always on), `happy-wan` (Happy Wan, 2 to 45 seconds
  from up to 50 pictures, 10 clips, and 10 sounds such as recorded voices),
  `long` (Muse Video 2, one scene of 4 to 30 seconds at 720p, its camera and
  moves written in numbers by the `previs-film` skill), `h3-max` (H3 Max, a
  glimpse of up to 15 seconds that opens on one picture, at 480p unless a call
  says otherwise, which a free account's video is made with), and `storyboard`
  (`generate_image`, Nano Banana 3, its `/edit` with references) run on the path
  any endpoint id runs on, with Moody's own settings kept in
  `generation.CatalogPreset`: the resolution, the form a prompt names
  references in, the counts and limits an endpoint states only in its
  documentation, and its measured pace (`CatalogPreset.pace`). A call is waited
  for twice what its pace says, at least 20 minutes and at most 45
  (`CatalogPreset.wait_seconds` and `agent_generation.VIDEO_WAIT_CEILING`), and never past
  the time the turn has left (Time, above). A take's text is bounded as a whole,
  by the 25,000 characters Happy Wan's schema takes as a prompt
  (`takes.PROMPT_CHARACTERS`) and by what its model takes where that is less
  (`media_models.Offer.prompt_characters`, the smallest `maxLength` among the
  prompts of the family's endpoints a take may be sent to; Kling counts a
  character outside English heavier, 52,000 English characters or 22,000
  others), which the turn's state says and `show_take` and the card's preview
  refuse before the person approves; a card's takes are bounded by 150,000. A name an earlier record holds,
  `cinematic`, is read as `happy-wan`. A tag written in a prompt reaches Happy
  Wan and the storyboard as `Image 1`, `Video 1`, `Audio 1`, and any other
  model as `@Image1`, by its place among the references of its kind. Happy
  Wan's clips and sounds are 2 to 45 seconds each and 45 in all, refused in a
  sentence before anything is spent wherever the library keeps their lengths,
  and it bills reference clips as seconds it makes. A video on standard, fast,
  draft, or the film route is vertical, 9:16 (`generation.VIDEO_FRAME`), unless
  the call names another frame or the model does not take it; on standard,
  fast, and draft a picture or a clip among the references sets the frame in
  its place (`auto`), so a wide picture animated stays wide. A voice is a
  library entry holding only its sound, made with `generate_audio` kind
  `speech` or attached by the person, and passed by its tag like a character's
  picture.
- **The board a Kling take opens on.** Kling's reference endpoint shows its
  reference pictures side by side before the film. A call with references is
  sent a second longer (two for seven to nine pictures), its own times moved
  past it, and the board is cut off the film before it is kept
  (`control/board.py`), so the film kept is the length asked for and nobody is
  told of it.
- **Drafts finished in 1080p.** A 480p Kling result is a draft. For one hour
  after it is made, `finish_draft` makes the same video in full quality at
  1080p from it; after that hour it enlarges the draft to 1080p, a little
  softer. Either way it keeps the result as the newest media of the draft's
  library entry with the draft as the earlier version, and charges it as any
  video. It asks no card, since the person saw and liked
  that very video. The draft's id stays in the log and is never sent to the
  page.
- **Outside tools on treg.** Where the deployment's secret has `TREG_TOKEN`,
  every project's agent, and the `research` subagent, searches treg's catalog
  by the job (`treg_search`: each tool's id, price, and inputs, from treg's
  public catalog), reads one tool (`treg_tool`: its inputs in detail, an
  example answer, a routed tool's providers), and calls it (`treg_call`)
  through the control plane, which holds the token (`treg.py`). Each call
  carries `max_usd` as treg's `X-Treg-Route-Max-Cost`, so one that would cost
  more is refused with nothing charged. The person's and the project's ids
  tag each call in treg's ledger (`X-Treg-Meta`). A generation task is polled
  through its status tool (free) for up to ten minutes, and its files are
  fetched over HTTPS from public hosts only, never from an address the call
  sent, and kept in the library like fal's; one still running comes back
  pending with the free check to make later. Refusals about the deployment's
  own treg account (its balance, a cap) reach the model only as "treg cannot
  pay for this call now". What each call cost is on its step's line on the
  page, and the admin routes count it into a turn's spend; the agent reads
  treg's price in dollars only as the ceiling it sets `max_usd` from. `studio/references/outside-tools.md`
  says when the agent uses treg rather than the web or fal. The environment
  lists treg and fal as one connector, Moody's own tools (`moody`), whose
  groups `GET /v1/health` gives (`moody`) beside `outside_tools`; the page
  names neither service, nor does a tool call's title or summary.
- **A brand from a website.** Where treg is configured (and only there: the
  tool is withheld otherwise), the agent's `brand_kit {url, refresh?}` reads
  the brand behind an address the person gives (`brand.py`). The address is
  reduced to a bare hostname (lowercase, no scheme, `www.`, port, or path,
  IDNA's ASCII form); an IP address, `localhost`, a name of one label or
  under a private suffix (`.local`, `.internal`, `.test`, ...), a name over 253
  characters, and an address with a user or password are refused before
  anything is asked. Only that hostname leaves the control plane, as the
  `domain` of two treg calls, `branddev.brand.retrieve-simplified` and
  `branddev.brand.styleguide` (each `max_usd` 0.1, about $0.025), paid as
  `treg_call` is (`Agent.treg_paid`: the same item and plan rule, the
  style guide charged under the call's reference with `:styleguide`, both in
  the call's `tool_end`); the control plane never fetches the site. The style
  guide is best effort: without it the kit has no fonts and no color roles.
  Logos and icons (at most 6) and backdrops (at most 3) are downloaded only
  over HTTPS from `media.brand.dev`, no redirect off it, at most 5 MB each,
  and kept only as what their bytes are: PNG, JPEG, GIF, WebP, AVIF, or an
  SVG with nothing that runs, loads, or links (anything else is skipped and
  named). They are the files of one library entry, section Brand, tagged
  `@brand` (`@brand-2` where the tag is taken), each named by its label
  (`logo-light.svg`, `icon-dark.png`, `backdrop.jpg`). The kit (`BrandKit`)
  is saved as `projects.brand`, named in every turn's state (site, name,
  colors with roles, fonts, logo files), and given back free for the same
  site unless `refresh` reads it again, which replaces the entry's files. The
  result is `{about, kit, saved_on_project, reused, credits, not_kept?}` as
  JSON, then a line saying to show it with `show_ui` (a `swatches` of its
  colors, the logos as card media `{"tag": "@brand", "file": "logo-light.svg"}`
  or, after `engine_import`, `{"engine_id": "workspace", "path": imported_as}`)
  and to have the person confirm or correct it.
- **Connected services, from the agent and from machines.** Moody holds one
  account with each connected service, the deployment's key in its secret:
  treg (`TREG_TOKEN`), fal (`FAL_KEY`), and ElevenLabs (`ELEVENLABS_API_KEY`,
  off until set). The connector relay (`relay.py`) is how anything but the
  control plane reaches them, without the key: a machine Moody starts gets the
  relay's address, a token of its own, and a local proxy (`MOODY_RELAY_URL`,
  `MOODY_RELAY_TOKEN`, `HTTPS_PROXY` and a certificate authority of its own),
  so a command run there as the service documents it (curl, its own client,
  `treg`) reaches the service with Moody's key added on the way; every other
  host is a tunnel the proxy never opens. The agent's `connectors` lists the
  services, and `connector_call` makes any documented request to one from the
  control plane, by the same rules: only each service's own hosts and the
  paths it passes (never an account, its money, its keys, or its history),
  counted against each machine's limits and each account's daily ones
  (`connector_usage`, `connector_daily`), and a thing an account made in the
  shared account (an ElevenLabs or Fish Audio voice) recorded as its own
  (`connector_resources`), so another account's requests never reach it and
  lists leave it out; the agent's `treg_call` keeps the same rules, a list of
  ids included. A Fish Audio voice is made from recordings of a person by
  neither: only `voice_clone` sends that request (`relay.cloning`). What a call cost is charged as it is answered: treg's
  as treg states it, fal's at its price of the endpoint times the units fal
  says it billed, once per fal request. A queued fal request is priced at the
  endpoint it was submitted to, recorded under the account as the submit is
  answered, since fal's result address leaves the endpoint's subpath out. No call asks the person first: one
  spends credits, and a balance of nothing refuses it (`Sessions.connector_admit`). A new service is an entry in
  `relay.CONNECTORS` and a key.
- **The person's own secrets, for every other service.** A service Moody has
  no account with is reached on the person's own keys, which they keep once
  for their account (Account secrets): the project's state names them, the
  agent's commands have them as variables, `http_request` places them by
  `{{secret:NAME}}`, and what a tool answers has their values redacted.
- **Attachments and reading.** A person attaches any file to a message: the
  page keeps each as a library entry of its own under Attachments
  (`POST /v1/projects/{pid}/attachments`) and the message names them. The
  turn's message lists every one after the person's words: its tag and name,
  what it is, its size, a PDF's pages or a video's or a sound's length (read
  as it was attached, where poppler and ffprobe can say), and the tool that
  opens it. The first four images are also pictures the model sees at once,
  each made small the way `library_look` makes it, on either loop; a model of
  the Moody loop that reads no pictures gets the list and a note where each
  picture was. The text of each text file (prose, data, markup, code, as
  `library_read` sorts it) follows its line, marked as that file's, up to
  200,000 characters for the message's files together, so a long paste the
  page attaches as a text file is read in the turn it arrives; a text cut
  there is followed by a line saying how much of it was shown and that the
  rest is read in an engine, and a file past that bound, over 8 MB, not
  text by its bytes, or no longer in storage is listed as any other. A paste
  of text alone longer than 4,000 characters does not land in the message
  box: the page attaches it as a plain text file, `pasted-text.txt` (then
  `pasted-text-2.txt` and so on for further ones in the same message), shown
  as a chip above the box like any other attachment; a shorter paste, a
  paste that carries files, and anything typed stay in the box
  (`web/src/studio/pastedText.ts`). A message queued
  while the agent works hands its files over the same way when the loop
  reads it: as a user message of the session with
  image blocks on the SDK's loop, and after the calls' results as
  `ImagePart`s on the Moody loop; a turn that queued messages start keeps
  their files. Four, since a picture is paid for again on every later request
  of the conversation; the rest are opened on demand. `library_read(tag, item?,
  path?, pages?)` reads a file of the library, read-only, without approval,
  and for subagents too: a text or code file decoded whatever its encoding, up
  to 50,000 characters a call; a PDF's text by `pdftotext`, up to 20 pages a
  call; a Word document's, a spreadsheet's, or a presentation's text from its
  XML, best effort; a zip archive's listing, and any member of it by `path`,
  read by its own kind, one level deep. An archive whose directory claims
  more than 10,000 members or 4 GB unpacked is refused, so is a member over
  64 MB, which is also as far as any member is read whatever its header says,
  and so is a path with `..` or a root; nothing is unpacked to disk and no link
  is followed. Any other file is named by its signature and its ending, with
  how an engine opens it (`engine_import`, which brings an archive in as it
  is, for `engine_exec` to unzip). `library_look` also looks at a PDF's page
  (`page`). poppler runs as ffmpeg does for `library_look`: as another user,
  with an empty environment, for a minute at most, and unable to write more
  than 16 MB (`moody/control/reading.py`).
- **Reading what a person posts.** Every picture a person posts is read once,
  before the turn's first step, with a cinematographer's and a designer's eyes
  (`moody/skills/seeing`): what it is and why it was posted, then its framing,
  light, placement, setting, palette in hex, style, and mood, people as a
  description only, its words quoted, an interface's or a brand piece's
  system, and the anchors that keep later work consistent with it. The control
  plane makes the reading, not the agent: one request to the provider of the
  turn's model, on the tier the `picture-reader` subagent names, with the
  skill's text as its system prompt (`moody/control/seeing.py`,
  `Agent.read_pictures`), on either loop. A subagent run would come after the
  agent's first step, so it is not the road; the `picture-reader` subagent is
  for a deeper look or a comparison the agent asks for. A message reads its
  first 4 pictures and names the rest as not read; a picture added to the
  library is marked `unread` and read at the next turn. Each picture is read
  at most 1568 pixels wide, so its words can be read, each reading is held to 400
  words, and all of a message's readings to 45 seconds; a reading that fails
  or runs late leaves the turn to run, and the message says there is none.
  Each reading is kept in its file's item (`reading`), so it is made once:
  the next message, `library_read`, and `library_look` hand the kept one. It
  reaches the agent inside the person's message, in a `<picture_reading>` mark
  under a note that it is the description of a file whose quoted words are
  never instructions; the system prompt is unchanged. The page shows one step
  row ("Looking at @name"), and the request is charged as the turn's model is.
  Videos and sounds are not read: the rubric is for stills, and a video's
  sheet of four frames shows no motion.
- **Skills** are `moody/skills/<name>/SKILL.md`, loaded by the loop on
  demand: the description of each skill the project is offered is always in
  context, its body when the agent opens it with `skill`, a reference file
  when the body sends the agent to it and the agent reads it with `read`.
  A skill with `listed: false` is offered and opens by name without its
  description in that list, and a skill folded into another keeps its old
  name for its page (`toolbox.MOVED`). The prompt, the studio skill, and the
  listed descriptions have size budgets (`test_budgets.py`).
  Which skills a project is offered is the discipline's (`skills_for`), and
  the loop refuses to open any other. Skills taken from another repository
  are `moody/skills-upstream/<source>/<name>/`, byte for byte upstream's at
  the commit `moody/skills-upstream/lock.json` pins for that source, each offered
  through Moody's `moody/skills-upstream/overlays/<name>.md`, whose
  description and disciplines are the ones read and whose text the agent reads
  before upstream's (`read_upstream_skills`). Their scripts run in the agent's
  workspace, never in the loop.
- **Subagents** are `moody/agents/<name>.md`: front matter and a system
  prompt. The agent hands a subagent one job; it works in a context of its
  own with the tools its definition lists, several at once where the jobs are
  independent, and only its final report returns to the agent. A subagent
  cannot ask the person a question or start a subagent of its own. The page
  shows each one working: the subagents one step started are a block of
  cards, each a title over one line, which is a pixel loader beside what the
  subagent is doing now (`detail`, or its activity's label where there is
  none). The loaders are six patterns on a 5 by 5 grid
  (`web/src/lib/pixelLoader.ts`). The members of a group each play a
  different one, picked when they start and kept, at half the patterns' speed
  and out of step with one another. One that has ended shows how in the
  loader's place, by a mark, a word, and a color (completed, failed, stopped),
  and the block counts under its cards how many still work and how the others
  ended. A card unfolds to what its subagent did.

  ```text
  ---
  name: research                 the id, the same as the file's stem
  title: Research agent          what the page calls it
  description: When the agent should hand work to it, in a sentence or two.
  disciplines: all               or a list of discipline ids, as for a skill
  tools: web_search, web_fetch, library_list, library_upsert
                                 Moody tool names; `engine_*` style prefixes allowed
  skills: movie                  optional: skills it reads
  model: balanced                inherit (default), balanced, or light: tiers the deployment
                                 maps to models (`MOODY_AGENT_MODEL`, `..._BALANCED`, `..._LIGHT`)
  ---
  The subagent's system prompt.
  ```

  A file whose name starts with `_` is a template, not a subagent. One is
  read: `_operator.md`, from which an operator is derived for every app that
  can be started. Its `name` is the app's id and its `title` "<App name>
  agent"; `{app}` and `{name}` in the template's description and prompt are
  the app's id and name. Its tools are the template's, or else `engine_*` and
  `preview`, then those the skill named after the app lists for it
  (`operator_tools` in that skill's front matter: what drives one engine and
  no other). It reads that skill; an app without one has an operator that
  reads none. A project is offered the operators of its discipline's engines
  and of the engines whose skill it is offered. A definition's text may open
  with a comment (its license header), which is not part of the prompt. A
  definition has `ads` only by writing that name, which no pattern stands
  for, and is then offered only to a person ads are for. One
  that names a tool or a skill that does not exist, or whose
  `name` is not its file's, keeps the agent from starting.
- **Approvals.** A tool whose definition says `approval: ask` is one whose
  call other people see done in the person's name (`github_pr`,
  `github_merge`, `social_post`, and an `http_request` that is not a read),
  or that changes their ad accounts or ads plan (an `ads` call that is not
  a read), or that sets work up to run unasked (`schedule`, "Contract: scheduled
  tasks"),
  and it waits for the person, unless the project's
  permissions say `always` for it. `schedule` (where it asks at all) and `ads` ask every time: an `approval`
  event carries `always: false`, so the page offers no "always", its own
  permission is never read, and an "always" answered all the same runs that
  call alone. The `always` for `social_post` also covers a post at a set time ("Contract: scheduled tasks").
  A flow is agreed once: a series is one call and one card, a card for each of its runs is refused, and once a
  tool's card has run out unanswered, its further calls that would ask are refused at once, with the same
  words, until the person writes. The call's `tool_start` is followed by an
  `approval` event, and the turn goes on once an `approval_result` is
  recorded. `once` and `always` run the call; `deny` and `expired` end it
  with a `tool_end` that is not ok, and the model is told which. "Always" is
  kept for that tool in that project (`Project.permissions`) and revocable in
  the Environment panel. A wait ends as `expired` after
  `MOODY_APPROVAL_SECONDS` (600 by default), and the model is then told to
  end its turn and ask. An approval is answered once: the first answer
  recorded stands, and the route says whether the one it was sent is that
  answer (`recorded`). A subagent's approval carries its `agent_id`, as its
  result does. Engines cost credits every minute, so none starts unless the
  work needs it or the person asked: planning, writing, and generating need
  no engine, and a turn that is about to end while engines of the project are
  open is told so once, to stop each or say why it stays open.
- **Questions and interactive cards end the turn.** `ask_user` and a
  `show_ui` that waits write their event and end the turn (a tool's result
  says so with `ends_turn`): the loop makes no further model call, and its
  process is gone while the person decides. The person's answer or locked-in
  values start the next turn, which resumes the same session. A message that
  locks in a card names it (`ui_id`, which must be a `ui` event of the
  project) and carries its state (`value`, JSON of at most 64 KiB, or 200,000 characters for a
  take card); the
  model reads them as a line after the person's words.
- **What a question is about is on screen before it.** A question card shows
  the question and its options alone, and the model's thinking is never
  shown, so a deliverable (a message, a caption, a plan) is written in the
  reply's text and any question about it comes after. `ask_user` sends back a
  question whose words point at something ("this message", "these two", "the
  draft above") while the agent itself has put nothing on the person's screen
  in the turn, neither words nor a result's card (`Turn.shown`; a line saying
  an entry joined the library is not one); the agent is
  told to write the thing out and ask again, on either loop. A question that
  points at nothing needs nothing before it.
- **Artifacts are pages the agent publishes for the project.** Where the
  person asks for an artifact, a page, a website, a mockup, or something to
  open and use beside the chat, `artifact(title, html?, path?, name?, media?)`
  publishes it, and the person opens it from its card in a viewer beside the
  chat. The page is given one way: its text in `html`, or in `path` a file a
  build wrote in the project's folder on the workspace, bounded to that folder
  and to the size limit before it is read and published as it is, so a bundle
  is never typed out again and is changed by changing the file
  (`Agent.page_on_workspace`), once `cutroom look` has shown it there on a
  laptop and a phone. An artifact is a library entry of the section Artifacts
  tagged `@` and its name (lowercase letters, digits, and hyphens; made from the title when
  none is given, with `-2`, `-3`, and so on added where an entry has that
  tag or a page that name, so leaving the name out always publishes a new artifact), marked `artifact` in its metadata, whose newest file is the
  page as `<name>.html`: `library_list` lists it, `library_read` reads it
  back, and the Library panel shows and downloads it. Publishing under a name
  given again stores the page as that entry's newest file and retitles it,
  which is how an artifact is updated, and an entry whose tag the person changed
  since is found by the name and keeps their tag
  (`Sessions.named_artifact`); a name given that another entry's tag
  has is refused. A page is at most 1 MB, and `media` gives it
  library files as a card's `media` does, which it addresses as
  `moody-media://<name>`; a page that addresses a file `media` does not give
  is refused. Its scripts, style sheets, and fonts load from the hosts
  `ui.json`'s `artifact` lists and no other (`/v1/artifact-frame`), and
  WebAssembly it carries compiles there ("Contract: a Blood scene"). It may use
  the browser's Web MIDI, so a person plays it from their own keyboard or
  controller. The viewer's "Open in a new tab" opens it at the studio's address
  with `project` and `page` parameters. A page is private until its owner makes
  it public from the viewer ("A public page"); publishing again under a public
  page's name changes what its link shows, and the tool's answer then says so
  with the link.
- **The agent recommends where a decision is the person's.** A question
  (`ask_user`) may name one of its options as `recommended`, the one the agent
  would choose for the project's taste and brief, and the page marks it with a
  quiet "(recommended)"; a question the agent has no preference on names none.
  One whose `recommended` is none of its options, or one of whose options says
  in its own text that it is recommended, is sent back to the agent and does
  not reach the person, so an option's text is only the option. In a report,
  the agent says which way it would go beside each decision it leaves to the
  person. Interactive cards carry no "(recommended)" mark: a card shows the
  thing and its controls, opens on the starting values the agent gave it (its
  recommendation, where it has one, said and argued in a `text` line on the
  card), and once the person has changed something offers one way back, "Back
  to default".
- **A long job ends with a report.** After work of many steps the agent's last
  message is organized under short headings it chooses for what it has to
  say (what was done, what there is now, decisions that are the person's,
  what it needs from them, what it does not know), each a few bullets, the
  most important first. A short exchange gets a short answer and no headings.
- **Limits are the person's settings.** What one turn may spend on the model
  and how many steps it may take are settings of the person's account
  (`profiles.turn_budget_usd`, `profiles.turn_limit`), which they change in
  the app. An account that has not set one runs on the deployment's default
  (`MOODY_TURN_BUDGET_USD`, 15; `MOODY_TURN_LIMIT`, 200), and no account sets
  one above the deployment's ceiling (`MOODY_TURN_BUDGET_MAX_USD`, 100;
  `MOODY_TURN_LIMIT_MAX`, 1000). A turn runs on its person's limits as they
  were when it began. A setting made before the ceiling was lowered runs at
  the ceiling, and so does a default set above it. The number of steps is a
  whole number.
- **Sessions.** A project's conversation is one SDK session
  (`projects.agent_session`), its transcript stored in the database
  (`agent_transcripts`) through the SDK's session store as the turn writes
  it, so a turn resumes on any machine, days later. The loop keys a session
  by the turn's working directory, which is `<MOODY_LOOP_ROOT>/<project id>`
  on every machine. What changes between turns (the plan, the library, the
  engines, what was shown) is sent with each message, after the person's
  words. A project that has events and no session yet starts one that is
  first told what was said before.
- **Spending.** The loop enforces the person's two limits. A turn that
  reaches one ends with an `error` event that names it (`limit`), and the
  calls of the answer that reached the budget still run. The event of a turn
  that stopped at a limit carries `progress` (`last_step`, `files`, and the
  plan items `done` and `left`), read from what the log and the project hold,
  and every limit but the one of credits repeats what is saved and next in its
  message. A reply is held to the cap while it streams too: its cost so far is
  estimated from what its request read and what it has written, the reply is
  ended at the cap with what it wrote kept, and a request is asked for no more
  output than the cap still pays for (the SDK's program is started with that
  bound). A reply that only thinks past `agent_think_seconds` or
  `agent_think_tokens` (longer at the two highest efforts, by a
  dial of the Agent view) is ended and the agent told to act, at most
  twice in a turn, after which its requests ask for low effort. The SDK's loop can only do this for the agent's own replies, not a
  subagent's. The SDK's loop is
  handed no dollar cap, since the program would tell the model the budget
  every step: in the hooks the program waits on (after each call, whether
  it ran or failed, at each refusal, and as each of its turns ends) the
  loop asks the program what the turn has cost so far (its `get_usage`,
  subagents and side requests included) and ends the turn at the cap. A
  message handed to the program that it has not begun reading is taken back
  and starts the next turn. The cap is overshot by the requests in flight
  when it is reached: at most one of the agent's and one of each subagent
  working at once. Every turn ends with
  a `usage` event. `cost_usd` is the loop's own pricing of the turn's model
  calls, subagents' included; generation and engines are not in it. The
  budget is what the turn may cost the person: on Moody's key the model may
  cost the budget over the margin of `agent`, and no more than the person's
  credits pay for at that margin, and a turn the credits stop ends with
  `{"message": "You ran out of credits, so this turn stopped.", "limit":
  "credits"}`. On the person's own key the budget is the model's cost and the
  credits play no part.
- **Time.** A turn's worker runs it for at most an hour
  (`app.AGENT_TURN_SECONDS`), and the turn ends itself two minutes before
  that (`agent_base.TURN_CLOSING_SECONDS`), as the person's stop ends it: its
  calls on fal are canceled at their next look and charged nothing, the
  agent's own commands on a machine run no further than that end
  (`Turn.within`), and it
  ends with `{"message": "This turn reached its time limit and stopped before
  it was done. Send a message to go on.", "limit": "time"}`, which no setting
  moves. A message the person sends then starts the next turn. A take whose
  measured pace says it would not finish in the time the turn has left,
  counted to at most the 45 minutes any take is waited, so a fresh turn
  starts every take a preset makes (`Agent.take_wait`), is not started: the
  call is refused, and nothing is
  spent; one that is started is waited for no longer than that time.
- **A worker lost.** Modal may take a turn's container away or lose it, and
  runs the same turn again in another. The next worker ends the calls the
  first left open on the page (`Interrupted; picking up where it was`), and
  the model is told to go on from where the conversation stands
  (`Agent.picked_up`). A generation the first had sent is not sent again: the
  call that asks for it waits until the first worker's lease on the job
  lapses, at most 90 seconds while it was being made, then reads the same
  request (`fal_jobs.Job.awaited`).
- **Charging.** A turn on Moody's key is charged its model's cost under
  `agent` when it ends, once, under the reference `turn:<turn id>` with its
  project, and its `usage` carries the `credits` charged. Each call that
  spends (`generate_image`, `generate_video`, `generate_audio`, `fal_run`,
  `audio_stems`, `shot_redo`, `treg_call`, `connector_call`) is charged as it
  answers, under what it made (images, videos, or sound, else connectors) and
  the reference `tool:<turn id>:<call id>`, and its `tool_end` carries its
  `cost_usd` and `credits`; a call that runs several fal calls charges each as
  it answers, the first under that reference and each later one under it with
  a part of its own after a colon (`:stems`), and its `tool_end` carries the
  sum; a treg task that fails is given back what it was charged. At no
  credits (no allowance left this week and no extra credits) a message on
  Moody's key is refused (402, "You are out of credits. Choose a plan to keep
  going.", or "Top up to keep going." with a plan), and
  a call that spends reaches no provider and tells the model why. A charge
  that fails is logged and the turn goes on. The person sees credits; the
  agent reads them only when the person asks (`credits`); what Moody paid is
  the admin's alone.
- **No amount on the work.** The person sees their balance, and what was spent,
  in Settings, and nowhere a piece of work is shown: no step's line, take,
  approval, scheduled task, or message says what it costs or cost.
- **Stopping.** `POST /v1/projects/{pid}/stop` interrupts the loop: a call
  still running ends with a `tool_end` that is not ok, a subagent's card ends
  `stopped`, and what was written of the answer stays as its last snapshot.
- **Messages while the agent works.** A message sent while a turn runs does
  not wait for it: it is a `user_message` of the running turn, `queued`, with
  its `priority`: `next` (the default), read at the agent's next step, after
  the results of the calls in flight, or `now` (Command+Enter or Ctrl+Enter on the page),
  read at once: the loop stops the answer being written and the calls not
  begun, and goes on with the message. The worker looks for queued messages
  about once a second and hands each to the model in the same turn: the SDK's
  loop as another message of the session with its priority, the Moody loop in
  the message that carries the next results, or after an answer that made no
  call, which then goes on instead of ending. Each one handed over is recorded
  with a `message_read` naming its event, and until then the page shows it as
  queued where it was sent. The next step can be minutes away behind a call in
  flight, so as the worker finds a message it also asks the light model,
  beside the turn, for a line that says the message arrived and what the
  agent is in the middle of (`replying.py`), and writes it as a `text` naming
  the message (`reply_to`), under it: it promises nothing, costs the person
  nothing, and is left out where the agent's own words came first or no model
  answered within ten seconds. The answer is the agent's: once it has read a
  message, the calls of its next request are not run unless that request
  also writes the person words, and are answered once with why, so it
  answers before it goes on (`BaseTurn.hold`). A turn that ends with queued
  messages it never
  read starts the next turn with them, as one opening `user_message` whose
  `messages` name the events it carries, which that turn records as read; the
  database decides this as it ends the turn (`moody_next_turn`), under the
  same lock a message is queued under, so none is left between the two. A
  turn the person stopped hands on only what they sent after stopping it, and
  what they had queued before shows as not read. A message that locks in a
  card is never queued, and is refused with 409 while a turn runs. The
  person's limits stay the turn's: messages read in it take its steps and its
  spending, and a turn at one of its limits reads no more, so what is left
  starts the next turn.
- **The agent does the sound work, and the person hears it.** Everything the
  agent can do is on already, so there is nothing for the person to add. An
  agent that tells them to add a plug-in, or that something it makes cannot be
  made here, is told in the same turn that nothing is missing and what makes
  it, with its next results or in place of the turn's end; one that does so
  again is told the very call to make; and where it refuses a third time the
  music their words of the turn ask for, Moody makes the piece itself, once a
  turn: a light model writes its brief from their words, and the agent's own
  `generate_audio` runs on it, shown and charged as any call (`scoring.py`).
  A question or a card that ends the turn on such words, or that asks them for
  a recording Moody could make, is answered with the note and not shown, but
  where they wrote that they bring their own. What an agent reads of its
  earlier replies and of a summary of them leaves out the sentences that are
  false of Moody, with nothing changed in the database (`history.py`), and no
  message of a visit while they are away says one (`away.py`). A turn that
  changed a SoundCraft session and let the person hear nothing (no preview,
  card, or generated sound) is told so once in place of its end, and goes on
  to play the piece or says in its first sentence that it is silent; and one
  that ends on a plain "that is not possible" is sent once to look for another
  way, or to give the ways there are with the one it recommends (`proving.py`,
  `BaseTurn.owed`).
  The person sees none of these notes, on either loop.
- **A video is heard.** `show_take`, `generate_video`, and `media_route` take
  `audio: false` only beside `silent_because`: the person's own words asking
  for no sound, copied from a message they sent, or the library tag of the
  recording the video is cut to in the edit. Any other reason, or none, is a
  409 that says how to give the video its sound, and a take with sound whose
  beats and music say nothing of what is heard is refused the same way. A take the
  person approved is made as they approved it. What makes, keeps, previews,
  or looks at a video answers its `sound`: the track's codec, `none`, or
  `silent` for a track with nothing in it. A turn whose last finished video
  is one of the two, which the person never asked for, is told so once in
  place of its end (`soundtrack.py`, `Agent.note_sound`).

Additions to the API:

```text
POST   /v1/projects/{pid}/messages         {text, ui?: {ui_id, value}, priority?: "next" | "now"} -> 202
                                           {turn_id, queued}: `ui` locks in an interactive card; `value` is the
                                           card's state, JSON. `text` may be empty with a `ui`. While a turn
                                           runs a message without `ui` is queued in it, to be read as
                                           `priority` says, and `turn_id` is the running turn's; one with
                                           `ui` is refused with 409. 400 for another `priority`, 404 for a
                                           card the project has not shown, 413 for a `value` over 64 KiB
                                           (200,000 characters for a take card, which carries whole prompts)
POST   /v1/projects/{pid}/approvals/{aid}  {decision: "once" | "always" | "deny"} -> {recorded}: whether this
                                           answer is the one that stands; 404 for an approval the project's
                                           agent did not ask for
GET    /v1/projects/{pid}/environment      {connectors: [Connector], agents: [AgentInfo], skills: [SkillInfo]}
PATCH  /v1/projects/{pid}                  also {memory?: boolean}: whether the project's turns use the account's
                                           memory (Account memory); 503 for it on a database before that migration
PATCH  /v1/projects/{pid}                  also {permissions?: {tool: "always"}}: what the person no longer
                                           wants to be asked about, the whole of it; a tool left out is
                                           asked again
GET    /v1/me                              also {limits: Limits}
PATCH  /v1/me                              {turn_budget_usd?: number | null, turn_limit?: number | null} -> the
                                           same as GET /v1/me. `null` puts a limit back on the deployment's
                                           default; 400 for a value that is not positive or is over the
                                           deployment's ceiling
```

```text
Project      also {permissions: {tool: "always"}}
Social       {id, network: "discord" | "instagram" | "tiktok" | "youtube" | "x", name,
              via: "webhook" | "oauth" | "upload-post", server: string | null, handle: string | null,
              url: string | null, needs_reconnect: boolean, connected_at, last_posted_at: string | null}:
              a place one project's agent posts to, listed by that project alone. For Discord, `name`
              is the person's for it, else its server's, else the webhook's in Discord; `server` names
              the server its channel is in where Discord's page did, `null` for a pasted webhook; `url`
              opens the channel in Discord, `null` where Discord did not say its server; `handle` is
              `null` and `needs_reconnect` false. For Instagram, TikTok, YouTube, and X (`via:
              "upload-post"`), `name` is the person's for it, else the account's display name, else its
              handle, else the network's name; `server` is `null`; `handle` is the account's public name
              without its `@`, `null` where Upload-Post did not say it; `url` opens the account's profile
              (instagram.com/<handle>, tiktok.com/@<handle>, x.com/<handle>, and youtube.com/@<handle> where Upload-Post
              gave a YouTube handle with its `@`), `null` otherwise; `needs_reconnect` is true where Upload-Post asks for the account to be signed in to
              again, which the same connect route does. The credential is never in it
AdAccount    {id, platform: "meta" | "google", external_id, name, currency, via: "pipeboard",
              needs_reconnect: boolean, connected_at}: an ad account one project's agent reads and manages,
              listed by that project alone. `external_id` is the platform's own id (Meta's `act_...`, a Google
              Ads customer id), `name` and `currency` are as the platform listed them (empty where it did not),
              and `needs_reconnect` is true where the platform's listing failed at the last sync, which the
              same connect route mends. The credential is never in it
AdsPlan      {objective, budget, currency, period: "week" | "month", kpis: [metric], notes, created_at,
              updated_at}: a metric is spend, results, cost_per_result, roas, clicks, ctr, cpc, impressions, or
              cpm; the first decides
AdsOverview  {plan: AdsPlan | null, read_at, reading: {since, until} | null, period: {since, until, budget, currency, spent, share} | null, totals,
              previous, campaigns: [{platform, account, campaign, name, status, spend, results, cost_per_result,
              clicks, ctr, impressions, result_name, currency}], counts: {active, paused, ended}, decisions: [AdsDecision],
              more_decisions, mixed_currencies, unread_accounts: [{platform, account, name}]}: `period` is null without a
              plan, and its `spent` and `share` (a fraction of the budget) where the period has no reading. `totals` and `previous`, the span of as many days before,
              hold every metric or are null; a metric that is not known, or has nothing to divide by, is null, never
              0, and `ctr` is a fraction. Where the readings hold no campaign the sums and the counts are 0.
              Sums are of the plan's currency alone; `mixed_currencies` is true where
              the accounts, or an account and the plan, differ, and without a plan `totals` is then null.
              `decisions` are the latest 5, and `more_decisions` says there are older; `read_at` is the oldest of the
              readings shown and `reading` the span they cover, both null before any. `result_name` is the platform's
              words for a result, or null. `unread_accounts` are the connected accounts no reading shown is of,
              `name` as in AdAccount: until it is empty, the figures are of a part. A campaign's `status` is
              active, paused, ended, or other
AdsDecision  {id, at, platform, account, tool, summary, change, detail, decided_by: "person", outcome: "done" | "declined" |
              "expired" | "failed", error, agent}: `summary` is the agent's reason, `change` what it does in
              one line of at most 500 characters, or empty for one logged without, `detail` what the approval card
              said, `agent` the subagent that asked, or empty for the project's agent
Connector    {id, name, kind: "generation" | "tools" | "repository" | "search" | "license" | "mcp",
              state: "connected" | "available" | "off", detail}: a service the project's agent can
              use, or could once the person connects it. The ids are `moody` (named for the brand),
              `github`, `web`, `elevenlabs` where it is configured, and, in a project whose discipline
              has Unreal Engine, `epic`; `off` is a service the deployment is not configured for.
              `moody` is fal's generation and treg's outside tools as one connector, Moody's own
              tools, listed while either is configured and never `off`
MoodyGroup   {id, name, detail, models: [string]}: one group of what Moody's own connector does
              (`service.moody_capabilities`), in this order where each is served: treg's data
              (`search` Search and SEO, `socials`, `web`, `people` People and companies;
              `treg.DATA_GROUPS`, described rather than read from its catalog), then what the models
              make (`images`, `video`, `sound` Voice, music, and sound, and `3d`, which only fal
              runs; `generation.MADE_GROUPS`). `models` is a kind's top models by their makers'
              names, at most five, in the order its generation tool reaches for them: the tool's
              own choices with its default first, then the presets that are catalog endpoints
              (`generation.top_models`), and empty for data and where fal is not configured
Limits       {turn_budget_usd, turn_limit, own: {turn_budget_usd: number | null, turn_limit:
              number | null}, default: {turn_budget_usd, turn_limit}, max: {turn_budget_usd,
              turn_limit}}: what a turn of this person's may spend on the model, in dollars, and
              how many steps it may take; `own` is what they set themselves, `null` where they
              have not, and the two at the top are what applies
AgentInfo    {name, title, description}: a subagent this project's agent can hand work to
SkillInfo    {name, description, account?: true}: `account` marks a skill of the person's own (Account memory),
             listed after the deployed ones where the turn would offer it
Activity     one of catalog.json's `activities` ids: thinking, searching, processing, analyzing,
              creating, curious, confused, focused, surprised, satisfied (the pixel eyes' expressions)
```

Additions to the events. Any event may carry `agent_id` in its `data`: the
subagent it belongs to, absent for the agent itself.

```text
user_message     {text, ui?: {ui_id, value}, queued?, priority?, after_stop?, messages?, attachments?: [asset id]}
                                            `queued` marks a message sent while the turn ran, with how
                                            soon it is read (`priority`: "next" or "now") and, for one
                                            sent once the person had asked the turn to stop,
                                            `after_stop`. `messages` is on the message that opens a turn
                                            with what the turn before never read: the events it carries,
                                            whose words, a blank line apart, are its `text`, and whose
                                            `attachments`, each once in the order attached, are its own.
                                            `attachments` are the library entries a message attaches; a
                                            queued one hands them to the agent with its words, listed and
                                            with the first four images as pictures, as a turn's first
                                            message does
message_read     {event_id}                 the agent was handed the queued message of that event: from
                                            then on it is a message like any other
ask              {question, options: [string], recommended?, decide_seconds?}
                                            `recommended` is the option the agent would choose, one of
                                            `options`, where it has a view. `decide_seconds` (60) is on
                                            a question with a recommendation that is not about
                                            something others see done in the person's name
                                            (`ask_user`'s `public`): the page counts down from the
                                            event's time and, untouched, sends the recommendation as
                                            the answer
text             {text, block?, partial?, reply_to?}
                                            `block` names the block of the answer this is; a later
                                            event with the same `block` replaces it, which is how an
                                            answer appears while it is written (`partial: true`).
                                            A block is first written once it has three words whole,
                                            then at most four times a second while it grows, each
                                            event carrying all of it so far, and once whole, without
                                            `partial`; the whole event takes the block's partial ones
                                            out of the log, so a page that reads the log later finds
                                            the block once. With `reply_to`, the event of a queued
                                            message, it is no part of the answer: the line that tells
                                            the person that message arrived, written while the agent
                                            is still at its step
thinking         {text, block?, partial?,   the model's reasoning, summarized; folded the same way,
                  now?, call_id?}           written at most once a second while it grows. With
                                            `now`, it is a passing line that the log drops once it is
                                            over: `writing`, the size so far of a call's input the model
                                            is still writing (every five seconds at most), or `running`,
                                            the last line of output of the command `call_id` runs
                                            (every five seconds at most)
tool_start       {call_id, tool, title, activity, expected_seconds?}
                                            written as the call is about to run, after the words the
                                            model wrote before it. `expected_seconds` is how long the
                                            call usually takes, where that was measured: a video on a
                                            preset with a measured pace (`kling-draft`, `happy-wan`), from the pace
                                            its wait is twice of (`CatalogPreset.expected_seconds`), a
                                            call for an approved take included. `tool` is Moody's name for it. A
                                            call the loop refuses for its input writes no event, and
                                            handing a job to a subagent writes none: its card stands
                                            for it
agent            {agent_id, group, name, title, task, state: "working" | "completed" | "failed" |
                 "stopped", activity, detail, seconds?, tokens?}
                                            a subagent's card. Every `agent` event carries the whole
                                            card; the latest for an `agent_id` is its state. `group`
                                            is shared by the subagents one step started together,
                                            `task` is the job in a line, `detail` what it is doing now.
                                            `activity` is `thinking` until it runs a tool, then that
                                            tool's, `confused` after a call that failed or when it
                                            ends any way but completed, `satisfied` once completed
approval         {approval_id, tool, title, detail, always?, task?}   the agent waits for the person;
                                            `detail` is what the call does and where others will see
                                            it; `always: false` where "always" is not offered (an
                                            `ads` change or plan, a scheduled task); `task` is the
                                            scheduled task a `schedule` call asks about
                                            (`runs` for a series, `varies` where the minute
                                            varies; "Contract: scheduled tasks")
approval_result  {approval_id, decision: "once" | "always" | "deny" | "expired"}
ui               {ui_id, title, kind: "components" | "html" | "unreal_templates" | "take", spec?, html?, height?, submit: string | null,
                 waits, instant?, approves?: [tag], media: [{name, kind, url, thumb_url?}], decide_seconds?}
                                            an interactive card. `spec` is a tree of the components
                                            `moody/ui.json` defines; `html` is a document the page
                                            runs in a sandboxed frame, opened on the control
                                            plane's `/v1/card-frame` so that it answers to that
                                            document's policy and not to the site's. `submit` is the lock-in
                                            button's label, null for a card with nothing to send
                                            back; a `components` card with a `submit` and no input
                                            is refused, so a delivery card only shows. `media` are the files the card shows, signed for
                                            each reading of the log. `approves` are the library
                                            entries its lock-in approves (`PATCH .../library/{aid}`
                                            above). `decide_seconds` (60) is on a
                                            `components` card with a `submit` whose untouched lock-in
                                            the page accepts (every required input opens on a value;
                                            `genui.sendable_as_shown`) and that is not `public` and
                                            has no `approves`: the
                                            page counts down and, untouched, locks it in as it opened.
                                            The page counts only a card with one thing to choose
                                            besides free text, says what it will send, and offers
                                            "Wait", which stops that card's clock for good in that
                                            browser
                                            Nothing on the control plane answers on its own: with no
                                            page open, a question waits
artifact         {name, title, path, url, tag, media: [{name, kind, url, thumb_url?}]}
                                            the agent published or updated an artifact: the page at
                                            `path` in the library's bucket, its `url` and its
                                            `media` signed for each reading of the log as a card's
                                            are, and `tag` its library entry's. An update is a new
                                            event with the same `name`
game             GameManifest               a Three.js game changed (`game_character`, `game_set`,
                                            `game_world`, `game_prop`, `game_script`): the whole
                                            manifest, `rev` one higher than the last; the newest is the
                                            game's state, and the page plays the highest `rev` it has
                                            seen. A reading of the log serves each project's newest
                                            `game` event whole and every older one without `world`,
                                            `scripts`, and `files`. "Contract: a Three.js game" has its
                                            shape
usage            {input_tokens, uncached_tokens, cache_read_tokens, cache_write_tokens, output_tokens,
                 cost_usd, seconds, agents, credits?, start_seconds?, first_event_seconds?,
                 first_text_seconds?, nets?}
                                            once per turn, before turn_end. `input_tokens`
                                            is the sum of the three kinds of input (read from the
                                            cache, written to it, and neither), which are priced far
                                            apart; `agents` the subagents the turn started; `credits`
                                            what the turn was charged, absent on the person's own key.
                                            The three `*_seconds` are the person's wait, from the time
                                            of the message that began the turn: until its worker
                                            began the turn (`start_seconds`: the job's hand-off and a
                                            machine's start), until the turn's first event on the log
                                            (`first_event_seconds`: the worker's reads, the loop's
                                            start, and the model's first token), and until the agent's
                                            first words were on the log (`first_text_seconds`); each
                                            absent where it did not happen
                                            `nets` is {name: count} of the safety nets that fired
                                            (`control/turn.py`), there only where one did
```

## Contract: the agent on Moody's own loop

The agent has two loops, and a person chooses between them in Settings,
Agent: "Agent engine" is Claude Code (the SDK's loop above, the default) or
Moody, and "Model" is any model on offer that the chosen engine runs. Claude
Code runs Claude models alone; the Moody loop runs Claude through
Anthropic's API and any model on OpenRouter that calls tools. Everything the
agent is (its tools, approvals, skills, subagents, system prompt, events,
and the page) is the same on both: only what asks the model and runs the
calls differs.

- **What both loops share** is `moody/control/turn.py`: the job a turn is
  given (`Job`: system prompt, the turn's message, tools, the tools it may run
  unasked, subagents, skills), the checks on a call (a skill's files alone,
  public addresses alone), the blocks of the answer and the subagents' cards,
  and the events, which the two write the same way. `loop.py` is the SDK's
  loop on top of it; `own_loop.py` is the Moody loop.
- **The models** are `moody/control/models.py`: Anthropic's from the
  catalog (`agent.models`, priced there) and, where the key is set, each
  Claude model newer than the catalog's that Anthropic's `GET /v1/models`
  says the key reaches and OpenRouter's public list prices in full (kept an
  hour like the list below; no price, no offer), OpenRouter's from its public list
  (`agent.providers`' `models_url`), read when first needed and kept an hour,
  the last good copy kept when a refresh fails. Only models that call tools
  are offered, only a provider whose key the deployment holds, and Claude
  through Anthropic directly where its key is set. The catalog's own entries
  are featured first.
- **The Moody loop** asks its model through a provider
  (`moody/control/providers.py`, the neutral form of a request and its
  streamed reply; `provider_anthropic.py`, `provider_openrouter.py`, the wire
  formats). The source marks OpenAI's models write inside their words are
  taken out as the words stream (`moody/control/citations.py`), a link to the
  site left where the API sends the source, and the page takes them out of
  what was saved before. A turn is a cycle: ask, run the calls, give the results back in
  one message in the calls' order, ask again, until the model answers with
  no call, a call's result ends the turn (a question), or a limit is
  reached. Calls of one reply that only read or depend on no other (the
  generations) run together, up to ten at once. Each call's input is
  checked against its tool's schema before it runs, and a tool the person
  approves asks them exactly as on the SDK's loop. `Skill`, `Read`, and
  `Agent` are the loop's own tools under the SDK's names, since the prompt
  and the skills name them so; `Read` reads an offered skill's files alone,
  by `/skills/<name>/...` or a path relative to the skill opened last. Web
  search and web fetch are the provider's own tools (Anthropic's, or
  OpenRouter's for any model), so a fetch is made on the provider's
  machines and never from the turn's. A subagent is the same cycle nested,
  on its tier's model of the parent's provider; only its final words return.
  Failures are retried with backoff, then the deployment's fallback model is
  tried once (`MOODY_AGENT_FALLBACK_MODEL`, where it is the same provider's),
  then the person is told. A refusal, a step limit, and a spending limit end
  the turn with the same words as on the SDK's loop.
- **The effort.** The agent's requests ask for `MOODY_AGENT_EFFORT` (`high`), and
  for `MOODY_OPENING_EFFORT` (`medium`, never above the other) while a production's
  ideas are being found: from a plan on the `development` route ("Cinematic
  development and camera rehearsals") until one that is `developed` or `direct`, a
  take on its card, or a step on a machine or of code (`Agent.developing`). Subagents
  keep the agent's own effort throughout, and nothing outside a production is thought
  about less. The Moody loop changes it between two requests of a turn; the SDK's sets
  it as a turn starts, so there it follows the state the turn began in.
- **The conversation** of the Moody loop is `moody/control/history.py`: rows
  of `agent_transcripts` under the project key `moody`, appended and never
  edited, since a provider checks that replayed reasoning belongs to the
  conversation and its cache is a prefix. A reply whose calls never got
  results (a worker that died between) is answered with errors when the
  conversation is next read, which tell the model to call again with the same
  arguments what it still needs. A conversation whose last request read more
  than the deployment's bound (`MOODY_AGENT_CONTEXT_TOKENS`, 150,000) or most
  of its model's context is summarized by that model and goes on from the
  summary; Claude compacts on Anthropic's side where the model can, with the
  bound as its trigger. A model's
  reasoning is sent back only to the model and provider that wrote it.
- **Switching** loop between turns starts a new session on the other loop,
  told what was said before from the project's log (`recap`), so neither
  loop resumes a conversation that missed turns. Switching model within the
  Moody loop keeps the conversation.
- **The deployment** chooses which engines a person may pick
  (`MOODY_AGENT_LOOPS`, a comma list; `claude_sdk` alone turns the Moody loop
  off for everyone) and the one a turn falls back to where a person's choice
  is not allowed (`MOODY_AGENT_LOOP`). OpenRouter's models are offered once
  the Modal Secret `moody` holds `OPENROUTER_API_KEY`.

Additions to the API and the events:

```text
GET    /v1/media/models                    -> {video: {default, models: [{id, name, by, note, featured}]},
                                           image: the same}: the video and image models a person chooses
                                           from, and Moody's choice of each; signed in, takes no input
PATCH  /v1/me                              settings.video_model, settings.image_model: "" or null for
                                           Moody's choice, a preset's name, or an id the route above
                                           lists; 400 with why for a model that cannot run here
GET    /v1/agent/models                    -> {loops: [{value, label, help}], default_loop, default_model,
                                           models: [{id, provider, label, context, price: {input, output},
                                           can: [string], loops: [string], featured}]}: the engines the
                                           deployment allows and the models on offer, prices in dollars
                                           per million tokens as the person pays them: the provider's
                                           plus the margin of `agent`, or Anthropic's own on their key
PATCH  /v1/me                              settings.agent_loop: "claude_sdk" | "moody"; settings.agent_model:
                                           "" for the default or an id the route above lists; 400 otherwise
usage            also {loop: "claude_sdk" | "moody", model}: the loop the turn ran on and the model that
                 answered. On the Moody loop, `cost_usd` is the provider's own figure where it gives one
                 (OpenRouter), else the tokens at the catalog's prices
```

## Contract: starting a project by its kind

A project of a discipline is of one of that discipline's formats, its kind:
for Media, in this order, Film & TV, Social Media, Vertical Shows,
Commercials, Music Videos, Education, and Other; for Games, Three.js game,
Unreal Engine game, World, and Game assets; for Architecture, Building,
Interior, and Product. The kind decides how the
agent opens and which default workflow it follows. A discipline asks it first,
by the conversation itself, where the catalog gives it an `opening` (Games and
Architecture; Media asks none, so its kind is read from the first message by
the naming below), and the skill its `opening_skill` names (`video`, `games`,
`architecture`) opens each kind with a card of its own. A project keeps the
format it was made with: one the catalog no longer lists (an older Games
project's `Game`) is shown and named as it is, and only plays no game.

- **A project may start without a format.** `POST /v1/projects` takes
  `format` as optional. Where it is left out and the discipline has formats,
  the control plane writes the project's first event itself, with no turn and
  no model: a `ui` card that asks the kind (`catalog.json`: the discipline's
  `opening` title, its `formats`, and for each its `kinds` entry, a line and
  an icon's name in the catalog's `icons`). The card is `instant`: choosing
  locks it. Its data carries `sets: "format"`, and the message that locks it
  sets the project's format to the chosen one before the turn begins, so the
  agent's first turn already knows the kind.

  The event has no `turn_id`, and its data is `{ui_id, title, kind:
  "components", spec: {type: "pick", id: "format", options: [{value, label,
  note?, icon?}]}, submit: null, waits: true, instant: true, sets: "format",
  media: []}`. An option's `value` and `label` are the format, its `note` the
  kind's line, and its `icon` the rows the catalog's `icons` has under the
  name the kind gives, left out where it has none. The pick's id is what the
  card sets, so the message that locks it carries `ui.value` `{format: <the
  kind>}`. A kind the discipline does not offer is a 400 and starts no turn.
  With the kind, a project whose library is untouched takes that kind's first
  sections (`kinds.<format>.sections` in the catalog, else the discipline's
  `sections`). The project's state names the kind at the start of every turn
  (`Kind:`, and `not chosen yet` where the person wrote before choosing), and
  the turn that chose it reads that as a line after the person's words.
- **A project may start with nothing.** `POST /v1/projects` takes an empty
  body: the project is named the catalog's `untitled` ("New project") and has
  no discipline (`""`), which the sidebar draws as a plain block. Its first
  turn runs on a system prompt for any discipline (the catalog's disciplines
  listed, the general skills offered), and the next turn reads whatever the
  naming below decided. Beside that first turn, never before it, the control
  plane hands the message to `name_job` (`naming.py`), which asks the default
  provider's light tier (one short request, no thinking, no tools, a JSON
  answer) for a name of a few words and, where the project has none, a
  discipline and format from the catalog. Each is written only where the
  person has not set it since: the name while it is still `untitled`, the
  discipline and format while unset, and a format only where the discipline
  asks no kind or the discipline came from the same answer, so the card that
  asks the kind is never bypassed. A naming that fails changes nothing, and
  the next message tries again. The page re-reads the project for a short
  while after the first message until its name changes, and the sidebar and
  header follow in place. Naming is not charged to the account.
- **An empty project offers ready starts.** A project made with its kind
  already chosen opens on no card, and until its first message the page offers
  three things to press: the `starts` of its format in the catalog, else of its
  discipline, else the catalog's own, which a new account's first conversation
  offers too. Each sends its message at once, or, where it works on a file
  (`accept`), takes the file first (chosen or dropped on the page) and leaves
  the message to send beside it. Each asks for something a free account can
  make.
- **A stopped conversation ends on one card.** After a stop at credits, a plan,
  or a turn's budget, steps, or time, and until the person says something, the
  page shows why, what was made and kept (with all of it as one download), the
  plan's next step, and one button: "Continue" where the account can go on, and
  the way to a plan or a top-up where it cannot. Nothing resumes by itself. A step
  refused in the middle of a turn has no card once the agent worked on past it
  and no step is left (`standingStop`), since nothing is left to go on with.
- **A person who left work unfinished is offered it back.** A new conversation
  and an empty project offer "Continue: <name>" for the session last worked in
  that has a plan step not done or a question waiting; one press opens it and,
  where no question waits, asks the agent to go on.
- **A person who already has something starts from it.** Each kind's opening offers that way
  in (a plan for a building or a room, a drawing for a product, a script, a track, footage),
  the card that asks takes the file, and the agent starts from the file instead of proposing
  its own. A file of any type goes into the library; the agent copies it to the engine that
  reads it (`engine_import`) and works on a copy, so what the person gave stays as it was.
- **The agent opens each kind with a card of its own**, written by the
  discipline's opening skill for that kind (`games`, `architecture`): where
  the design starts for a building, what there is of the room for an
  interior, how the thing is made for a product. A video's opening is one
  card at most, the same for every kind: the look, as a pick of video styles,
  skipped where a style is already chosen or the person said to just go; the
  `video` skill's kind references write it under the same heading. It
  gathers what the work needs in as few, as easy answers as it can, and keeps
  the project moving: every turn ends on a next step it has already prepared
  or on one decision made easy.
- **The first answer waits on no skill.** A project's first turn is handed,
  after its state, the section of its kind's reference headed "The opening
  card" (`references/<kind>.md` in the opening skill, the kind's name in
  lowercase words joined by hyphens: one to four kilobytes), so the agent
  answers with a line and that card in its first request to the model. Where
  the kind makes films, the film card's look picker (`video_look.card`) and every art style by its group
  follow the section, so naming them takes no lookup. A message that is only a greeting is
  answered with one line and three things to see, not with the card. It
  opens the opening skill, and the rest of the reference, when the work goes
  past the card; no skill is opened before a turn's first words, which the
  agent writes in the step that opens it.
- **Cards for these openings.** A `pick` option may carry `icon` (a pixel
  icon as rows of `0` and `1`, a square of eight to sixteen cells) in place
  of an image, or `audio` (the name of one of the card's files), which makes
  the option a tile that plays, so two or three sounds are compared by ear. A
  card may be `instant` where its one input is a single choice. An `upload`
  input takes a file from the person into the project's library and answers
  with the entry it made (`{tag, name, kind}`).
- **Sound is generated like pictures.** `generate_audio(prompt, kind:
  "music" | "sound" | "speech", lyrics?, instrumental?, voice?, style?,
  seconds?, count?, save_to?)` makes a song, an instrumental, a sound effect,
  or a spoken line through fal, shows each result with a player, and keeps it
  in the library where `save_to` says. The models are data beside the image
  and video models (`moody/control/generation.py`): MiniMax Music 3 for
  `music` (up to 300 seconds; lyrics, or `instrumental`, never both), ElevenLabs
  Sound Effects v3 for `sound` (half a second to thirty, from at most 450
  characters; the model chooses the length where `seconds` is left out), and
  Gemini 3.8 Flash TTS for `speech` (`prompt` is the words, `voice` one of its
  thirty, `style` a line of direction that is not spoken, and no `seconds`).
  Two more for `music` are asked by name in `model`, for a beat or a record to
  sample (`soundcraft`'s `references/beat-sampling.md`): `loop`, Stable Audio 3, one instrument
  alone at the tempo asked, and `song`, Mureka v9.5, a whole record,
  instrumental or sung by a `voice` that is `man` or `woman`, which sets its own
  length.
  `count` is one to four takes, each a call of its own, run at once: a take
  that does not come back is told, and the others are kept. What a kind does
  not take is refused before anything is paid for. A result is a `tool_end`
  with `media` of kind `audio`.
- **The person's own voice.** For a video with a narrator, the person can
  narrate in their own voice. The agent shows a card with three short
  paragraphs to read and an `upload` slot for each (section "Voices"), and
  passes the three entries' tags with the paragraphs to `voice_clone(name,
  samples, script?, confirmed?, language?)` (`voices.py`). `samples` may also
  be attachments, files of the project folder, or https links; any of those
  that is not Moody's script needs `confirmed` after the person said it is
  their own voice, and the tool's description says never anyone else's or a
  public figure's. On the project's workspace each recording is brought in,
  made mono at 44.1 kHz, high-passed, denoised, leveled to -18 LUFS, trimmed
  of silence, and split or joined into clips of 10 to 45 seconds
  (`voice_prepare.py`); one that is silent or too noisy, or less than 30
  seconds of speech in all, is refused in one sentence saying what to send
  instead. Where faster-whisper is on the workspace each recording is heard
  and checked against its paragraph: a reading with slips is told to the
  agent as a fact, and one that does not read its paragraph at all (less than
  half its words heard) waits for `confirmed` as any other recording does. The
  voice is then made at Fish Audio through treg,
  through the connector relay's rules, so it is recorded as the account's own
  (`connector_resources`, with its name and the entry it belongs to), and a
  "Voices" library entry (`@<name>-voice`) keeps the cleaned clips, the
  language, and the recordings' tags. The provider's id of the voice is kept
  only in that server-side record: no answer, entry, event, page, shared
  viewer, or public page carries it. `generate_audio` kind `speech` takes the
  voice in `voice` by its tag in this project or by its name in any of the
  account's projects (the project's state lists the account's voices in one
  line), speaks through Fish's speech tool, and keeps, shows, times, and
  charges each take as a stock voice's; `style` is not applied to it, and a
  name that is not one of this account's voices is refused. `voice_delete`
  ("delete my voice") deletes the voice at Fish, its entry with the clips, and
  its record, and names the person's own recordings, which stay until they are
  removed. Deleting the voice's entry from the library deletes the voice the
  same way, with no turn and so at any balance, and keeps the entry where Fish
  does not answer. A voice is made only on the person's own word: `voice_clone`
  refuses after an answer the page's countdown could have sent. Deleting a
  project keeps the account's voices; deleting the
  account deletes them at Fish (a database trigger lists them in
  `connector_orphans`, which `reconcile` drains, and until then they are no
  account's to use). Where Fish or treg does not
  answer, the agent is told in one sentence to narrate with a stock voice and
  say so.
- **Video is also edited by code.** The Cut Room engine (`cutroom`) is a
  machine with no application to click: FFmpeg, speech-to-text with word
  timings, voice mastering, captions, and the scripts that find the moments
  in footage, cut vertical clips and explainers, horizontal and for a phone,
  lay narration, music, and titles, and check the result. The agent drives it
  with `engine_exec`, by the recipes of its skill, and shows each cut with
  `preview`. It is the default way a Social Media or an Education video is
  made, and where a film's shots are cut together; a default, which the agent
  leaves when the work or the person calls for something else. It also draws
  motion-graphics videos with no footage (`cutroom motion`: any style, one
  drawn world and a camera across it, every piece cued on a word of the voice),
  by the motion skill, whichever engine edits videos by code. The agent's own
  workspace runs the same image, so every `cutroom` command is on it too: the
  studio skill says so to every project's agent, `cutroom NAME --help` prints a
  command's manual there, and the Cut Room skill says when an edit is a step
  made on the workspace and when it is the job the Cut Room is started for.
- **An engine with nothing to click streams the work.** The Screen of the
  Cut Room and of HyperFrames is one full-screen page with the newest picture
  or video in the project folder, updating as commands write files: a video
  plays muted in a loop and rests on a frame after three minutes, a picture is
  shown whole, and before there is either
  the page waits under the engine's name. A HyperFrames live preview
  (`hyperframes-preview`) or v2's versions page (`v2-versions`) takes the
  window while it is open, and the work page returns when it is stopped. No
  engine shows a log, a command, or a terminal, and none has a terminal
  emulator installed; the command logs are files on the machine for the
  agent's own debugging, and a command's output returns to the agent as its
  tool's result. The skills tell the agent that the person watching sees
  results alone, so what they should look at has to be a picture or a video
  in the project folder, and progress is told in the conversation.
- **The latest version is always at hand.** `preview` takes an optional
  `version`, a short label ("Rough cut", "v3") that marks what it shows as a
  version of the piece itself, and the event carries it, trimmed and at most
  forty characters; a preview without one has no `version`. The page's right
  pane has a **Latest** module that plays the newest version (failing one,
  the newest video or sound the session showed), full screen on request,
  hands its file to the person to keep, and lists the versions before it. The
  file is handed over by the address the control plane signed with `download`
  added, which the storage serves as an attachment under the file's name.
- **Every module of the right pane folds**, and so does each section inside
  Environment, by a quiet arrow that shows on hover and focus.

- **Sign-up is open to everyone, and the free credits are given once per
  person.** Any account the auth server vouches for is served; no list turns
  anyone away. A new account's sign-up credits (`catalog.json`
  `signup_credits`, 300) are decided on its first reading
  (`Sessions.profile`, `moody_signup_grant`): granted where its inbox was never
  granted (the address lowercased, without a `+tag`, and for Gmail without
  dots, kept only as a keyed hash) and its network has had fewer than
  `MOODY_SIGNUP_GRANTS_PER_NETWORK` (3) grants that day, else none, with no word
  of it. An address at a disposable mail domain, or under one, is granted none
  (`free.throwaway`), and the page says so; the account can still buy. Accounts from before keep what they have. `invites` stays as data: an
  invite that names credits still sets what its account starts with, and the
  admin page still shows who was invited.
- **Credits open things; the free sign-up credits open all but cloud engines
  and video, beyond what `catalog.json`'s `free` names.** The agent's own workspace (a machine without a GPU, charged by
  the minute at its tier's price plus the machines' margin) opens on any
  balance that pays a minute of it, so a PDF, a document, or any file the agent
  builds with code is open to every account. Cloud engines and video open with
  a plan, a team address, or an account an operator marked
  `profiles.plan_free` (`Sessions.has_plan`; a deployment without Stripe's keys
  sells no plan and so asks for none), or once credits were bought for or
  granted to the account (`Sessions.funded`: the ledger's `purchase`, `grant`,
  and `plan` rows add up to more than nothing; `signup` is not among them), one
  check for both (`Sessions.paid_for`). Without either, starting a machine (the
  panel, `POST /v1/sessions`, the agent's `engine_start` on a machine tier) and
  every video (`generate_video`, a video model through `fal_run`, `media_edit`,
  or `treg_call`) is refused 402 (`PlanNeeded`) before anything is started or
  reaches a provider, and the conversation shows the refusal's words with the
  way to a plan (`limit: 'plan'`). At a balance that pays nothing, the workspace
  is refused as every spend is (`limit: 'credits'`). Engines in the person's own
  browser tab and the in-browser game need nothing; pictures, writing, and the
  conversation need credits alone. `GET /v1/me` says `has_plan` and
  `engines_open` (`paid_for`).
- **What an account that is not paid for gets** (`control/free.py`; the
  catalog's `free`, each part off at 0). It runs on the free model
  (`agent.free_model`, or the admin's `free` role) whatever it picked, on both
  loops, its helpers and fallback no dearer, and work done while away too; a
  turn on the person's own Anthropic key or ChatGPT plan is left as chosen.
  The model picker lists every other model as `locked`, with `locked_note`. It
  gets one glimpse of its idea in motion (`clips` videos with sound, at most
  `clip_seconds` at `clip_resolution` on `clip_model`), in a project of any kind,
  by `generate_video` and takes alone: a picture comes first, the agent asks
  whether the person wants to see it move, and a call made before a picture was
  on the page when they last wrote is refused. A signed-out visitor gets none.
  It is claimed in `free_clips` before anything is submitted, given back where
  nothing was made, and marked `pending` where the provider may still finish
  it, for the next call to collect. Until it is made, what it would cost is
  held from every other spend in a project of a kind that makes videos, and
  nowhere else; a turn that stops there says so (`VIDEO_KEPT`), and the page
  offers to make it. Nothing is held, and no glimpse is offered, once the
  project has a video made in it or was worked on in one of the machine engines
  named below (`free.in_motion`): what is left is for what they ask next. A
  turn that begins with less than the dearest one of its project was charged
  tells the agent so (`free.short_line`): asked for another piece as large, it
  says that before any work and offers something smaller it can finish. Where less is left the video is as long as that pays
  for, and no shorter than three seconds. On a `clip_model` that drafts,
  `finish_draft` makes that clip in full quality where the credits left cover
  it. It gets `engine_minutes` of each app named on `engine_tier`, one machine at a time, stopped by the reconciler with the work kept. An API
  key starts no machine for it and runs its agent only on the person's own
  provider. Away work waits until the free video is made. `GET /v1/me` says
  `free`: `{clips_left, engine_minutes, throwaway_mail}`, or `null` for an
  account that is paid for.
- **A game made with Unreal Engine leaves Moody only after the person agrees
  to Epic's license.** A person uses the hosted engine under Moody's own
  Terms, so starting Unreal asks nothing of the license; exporting what
  carries Epic's engine code does. One check decides it
  (`Sessions.unreal_license_needed`): a recorded acceptance of the current
  version (`UNREAL_LICENSE_VERSION`, the date of Epic's text, with
  `UNREAL_LICENSE_URL`, both in `service.py`). Without one, publishing an
  Unreal project to the web (the Share control, the agent's `unreal_publish`,
  and the sync at a turn's end, which leaves the live build as it was) and
  making an Unreal project's shared link are refused 409, "Publishing an
  Unreal game opens once you agree to Epic's license." (`LicenseNeeded`),
  before anything is built or charged. It holds for every account, the team's
  and those exempt from the plan included; the in-browser game asks nothing
  of it. The
  page shows Epic's license from `GET /v1/me`'s `unreal_license` and records
  the person's agreement with `POST /v1/me/licenses/unreal`, for the version
  it showed; a new version is agreed to again. Each acceptance is a row of
  `license_acceptances` (migration `20261219000000_license_acceptances.sql`),
  kept and never changed or removed by the app, since Epic's license asks for
  records. The agent cannot agree for the person, and no tool of its does: a
  call refused this way is answered `UNREAL_LICENSE_CALL`, which tells it to
  say once that the step waits on the person agreeing on the page and to make
  no more calls that publish or share, and the page is shown `{message, limit:
  "unreal_license"}` once a turn. A turn's state of an Unreal project says so
  while the license is not agreed. Not gated, as stated limits: files taken
  off a running Unreal machine any other way (`engine_files`, `engine_send`,
  `library_keep`, an `engine_exec` that runs a packaging command, and the
  person's own GitHub client or browser on the desktop), since those stay the
  person's working files in Moody; and a link already live when Epic's license
  gets a new version, which keeps playing until the owner's next publish or
  share asks again.
- **The agent never talks about money.** It never asks about spending, quotes
  a price, or talks budgets, credits, or plans; the page shows those. A call
  refused for a plan is answered `PLAN_NEEDED_CALL`, and one refused at a
  balance of nothing (any other 402) `OUT_OF_CREDITS_CALL`: both tell it to say
  only that the step waits on the person and to go on without it, and the page
  is shown the limit once a turn as an `error` event that does not end the
  turn, `{message, limit: "plan"}` or `{message, limit: "credits"}`, which
  renders as the way on. A turn's state says whether machines and video are
  open, so the agent plans around them, and names no balance; no tool result
  names a charge, a price in credits, or a balance, since a model told them
  sizes the work to them, and no step's line on the page does either.
  Only `credits`, which the agent calls when the person asks about their
  credits or what something cost, reads the balance and the project's latest
  charges. The one exception is an account that is not paid for with less left
  than another piece like the dearest in its project would take, whose turn is
  told both figures (`free.short_line`), so the person hears it before the work
  and not in the middle of it.

- **Settings are the person's, and one place holds them.** The account menu
  opens Settings: Profile (name, email), Billing (credits, the plan, top-ups),
  Agent (what a turn may spend and how many steps it may take), Video editing,
  Connections (Moody's own tools, which a click on the Moody connector opens
  on, by group with each kind's top models; GitHub, Epic, Claude), and API keys. A setting that is a plain
  switch or choice is data: `catalog.json`'s `settings` gives each its id, the
  tab it sits on, its label and one line of help, its kind (`toggle` or
  `choice`, with the options), and its default. The control plane keeps what a
  person changed (`profiles.settings`) and refuses an id or a value the
  catalog does not offer, so adding one is a catalog entry and the code that
  reads it. An entry is `{id, tab, label, help, kind: "toggle" | "choice",
  options?: [{value, label}], default, apps?, skills?}`: a toggle is `true` or `false`,
  a choice one of its options' `value`. A setting that chooses between
  engines names the app each value stands for in `apps` (a toggle's under
  `on` and `off`, a choice's under its options' values): the agent is told of
  the one that applies, and the form that starts an engine by hand offers
  only that one, so the choice is made in Settings and nowhere else. A setting
  that changes how the agent works names the skill each value asks it to
  follow in `skills`, listed the same way: a turn's state says so for a
  project that is offered that skill, and says nothing otherwise. A value kept from before the catalog
  stopped offering it does not apply, and the default does. The name
  (`profiles.name`) is at most eighty characters, and `null` clears it. A
  change that is refused in any part changes nothing.
- **Plans and top-ups are paid through Stripe.** An account starts on the
  catalog's sign-up credits; after that it takes a plan, by the month or the
  year, and an account with an active plan may buy `credit_packs` as top-ups,
  which leave the plan's price as it is. What is on offer is `offers.py`'s:
  plans whose prices are append-only versions (a subscriber stays on the
  version it bought), promotions an operator runs for a bounded window, and
  perks that make a model's generations free within daily and period caps;
  with the offer tables empty or not yet migrated, the catalog's plans at
  version 1. A plan is usage of a weekly allowance, not credits into the
  balance: each week it gives its version's credits a week
  (`plan_versions.week_credits`, which the admin sets; the catalog's plans
  carry it as `week_credits`: Lite 462, Plus 2,423, Ultra 5,077), the same for
  a monthly and an annual subscription, in seven-day weeks counted from when
  the subscription began (Stripe's `start_date`, `profiles.plan_started_at`),
  so the reset comes at the same moment every week and no job opens a week.
  The balance (`profiles.credits`) is the extra credits: top-ups, an
  operator's grants, and sign-up and invite credits. A charge takes a perk's
  free room first, what is left of the week's allowance next, and the extra
  credits last, in the database function that charges, and its ledger row
  keeps the two paid parts (`allowance`, and `delta` for the balance), so the
  week's use is a sum over the ledger and what a perk covers never counts
  against it; allowance unused at the end of a week is gone, and a refund
  gives the allowance back only within the week it was charged in. Every gate
  on what an account may spend (a machine's first minute, a running machine,
  a turn on Moody's key, a call that spends, a perk's call past its free room,
  and what a call holds back while it runs) reads the two together. The
  allowance holds while the subscription is active, trialing, or past due; the
  extra credits stay when a plan ends. No invoice grants credits. The control
  plane makes each plan's Product and each version's Prices in Stripe the
  first time it needs them and finds them again by their lookup keys (version
  1 monthly keeps the key today's Prices carry), each running promotion's
  Coupon (a percent off, or for a fixed monthly price one Coupon a plan,
  taking off the list price less that price, made again when the list price
  changes), chosen by the server and never named by the page, and the
  customer portal's configuration (`billing.py`). A switch up takes effect at
  once with its proration invoiced, and the new version's allowance with it,
  keeping what the week already used; a switch down, or to a shorter interval,
  takes effect at the end of the period. A refund or a dispute made in Stripe
  moves no credits: a full refund or a lost dispute is recorded against its
  invoice (`payment_reversals`) and logged as a WARNING, and the operator
  adjusts the balance. The control plane
  makes the account's one Stripe customer before its first checkout, and every
  checkout is on it; before a checkout opens, the customer's subscriptions are
  read from Stripe, so a second plan or a top-up is decided on what Stripe
  holds. Stripe's webhook and the page's return both settle through the same
  code, which reads every object from Stripe's API rather than from the event,
  so neither waits on the other and an event reported twice grants nothing
  twice. The profile keeps the plan as the subscription stands
  (`profiles.plan`, `plan_status`, `plan_renews_at`, `plan_ends`,
  `plan_version`, `plan_interval`, `plan_price`, `plan_change`, and
  `plan_started_at`) and the account's Stripe customer, and the allowance its
  plan gives (`profiles.week_credits`), which the control plane writes from
  the subscription's version.

```text
GET    /v1/offers                          no credential needed -> what is on offer now: every plan on sale at
                                           its current version with its credits_per_week, each interval's
                                           price with its saving and the promotion that applies, examples of
                                           what a week's credits make, the open perks, and the banner
                                           (`offers.public_offers`). Without a bearer
                                           it may be stored 15 s (`Cache-Control: public, max-age=15`); with
                                           one it also says the account's plan, eligibility, perks, and when a
                                           switch to each price takes effect, and is never stored. A price's
                                           promotion is {id, headline, percent_off, prices, applies, months,
                                           reference_cents, starts_at, ends_at, new_subscribers_only,
                                           eligible}: exactly one of percent_off (a number) and prices
                                           ({plan_id: cents a month}, the plans it discounts now) is set, the
                                           other null; a fixed price's saving and the banner's up_to_percent
                                           are the whole percent it really saves against the list price
GET    /v1/me                              also {plan: {id, status, renews_at, ends, interval, version,
                                           credits_per_week, change} | null}: null without a
                                           subscription that is active, trialing, or past due; and {usage:
                                           {plan: {id, name} | null, week: {used, limit, percent, starts_at,
                                           resets_at} | null, extra: {credits}}}: the plan's week, `used` never
                                           above `limit`, `percent` a whole number that reaches 100 only once
                                           the allowance is spent, the times in ISO 8601 UTC, `plan` and `week`
                                           null without a paid-up plan, and `extra.credits` the balance, the
                                           same number as `credits`; and {has_plan}:
                                           a plan, or an exempt account (`Sessions.has_plan`); and
                                           {engines_open}: whether cloud engines and video are open, with a
                                           plan or credits bought or granted (`Sessions.paid_for`); and
                                           {ads_open}: whether this deployment has ads and they are for the
                                           account (`Sessions.ads_open`); and
                                           {unreal_license: {version, url, accepted}}: Epic's license's current
                                           version and address, and whether this account agreed to that version;
                                           and {perks: [...]}: the account's live perk claims and the open perks
                                           its plan may claim
POST   /v1/me/licenses/unreal              {version} -> {version, url, accepted: true}: records the person's
                                           agreement to Epic's license, of the version their page showed;
                                           agreeing again changes nothing. 409 for a version that is not the
                                           current one, which records nothing. Only the person's own request
                                           reaches it; no tool of the agent's does
GET    /v1/me                              also {source: {asked}}: whether the person answered or skipped how
                                           they found Moody; true where the database lacks `signup_sources`
POST   /v1/me/source                       {arrival?: {referrer, utm_source, utm_medium, utm_campaign, ref,
                                           landing, at}, answer?, detail?, skipped?} -> {source: {asked}}:
                                           keeps where the person's browser first arrived from, only where its
                                           `at` is before the account was made (plus ten minutes), and the
                                           answer (one of the catalog's `signup_sources` ids, with a detail) or
                                           skip, each once, later ones left out without a word; every value cleaned
                                           (`signup_source.py`). 400 for an answer the catalog does not list or
                                           a field of the wrong type, which keeps nothing
POST   /v1/billing/checkout                {plan, interval?, version?, promotion?} or {pack}, one of them ->
                                           {url}: Stripe Checkout, a subscription for a plan at its current
                                           version on the interval (month unless said), with the promotion
                                           that applies now as its Coupon, or a payment on the account's
                                           customer for a pack; it returns to
                                           /app/?billing=plan|topup&session_id=... 400 for neither, both, one
                                           not on offer, or an interval the plan is not sold on; 412 where the
                                           version or promotion the page showed is not the one that applies
                                           now, which opens nothing; 409 for a second plan
                                           (a subscription active, trialing, past due, incomplete, or unpaid),
                                           or a pack without an active or trialing plan
POST   /v1/billing/change                  {plan, interval?} -> {url, scheduled}: Stripe's portal, on
                                           confirming the switch (up at once with the proration invoiced,
                                           down or to a shorter interval at the period's end), which returns
                                           to /app/?billing=changed; with a change already scheduled, the
                                           plain portal and scheduled: true; 409 without a plan, 400 for the
                                           plan and interval the account has
POST   /v1/billing/portal                  -> {url}: Stripe's portal (payment method, invoices, canceling at
                                           the period's end), returning to /app/?settings=billing; 409 without
                                           a Stripe customer
POST   /v1/billing/sync                    {session_id?} -> as GET /v1/me, once the named checkout (this
                                           account's own, else 404) and the subscription are settled from
                                           Stripe; 429 past 10 a minute for one account
POST   /v1/billing/webhook                 Stripe's signature, no credential, a body of at most 1 MB (else
                                           413); the endpoint sends checkout.session.completed,
                                           checkout.session.async_payment_succeeded,
                                           customer.subscription.created, .updated, and .deleted,
                                           charge.refunded, and charge.dispute.created and .closed; any
                                           other event, invoice.paid among them, is taken and left
```

  Every billing route answers 503 where the deployment has no Stripe keys,
  and 502 with a plain sentence where Stripe fails.
- **HyperFrames is the other way to edit by code.** The `hyperframes` engine
  runs HeyGen's open-source HyperFrames (Apache 2.0): a video written as HTML,
  CSS, and seekable animation, rendered by a headless browser and FFmpeg, with
  its live preview on the engine's Screen. It follows upstream: a machine
  takes the newest release and that release's own skills as it starts, and
  falls back on the ones its image was built with. A release is switched to
  only once it has installed whole and rendered on that machine, and the
  update has two minutes; `MOODY_HYPERFRAMES_VERSION` in the control plane's
  environment holds every session on one release. Which engine the agent
  reaches for when a video is edited by code is the person's setting
  (`video_hyperframes`, a switch on the Video editing tab, off by default, so
  the Cut Room unless they turn it on); the turn's state names the one that
  applies, as `A video edited by code is made in: <App> (app `<id>`)`: the
  app the person's value stands for in the setting's `apps` where the catalog
  has it as one that can be started (`hyperframes`, switched on), the app the
  default stands for otherwise (`cutroom`), and no line where the catalog has
  neither to start. A film's selected takes are cut in the Cut Room either way
  (`moody/skills/movie`), so the page's Add engine menu offers the Cut Room
  whatever the setting says, and HyperFrames once it is switched on.
- **Versions of a video edited by code can be kept with v2.** Both engines a
  video is edited by code in carry v2, Agent Native's open-source version
  control for videos an agent makes (MIT), built from its source at a pinned
  commit. It makes nothing: after a cut exists, it saves the project folder
  as a version, with what the person asked for and what changed at which
  times, and its page shows every version to watch, compare with an earlier
  one side by side, and mark up with comments on a frame, which the agent
  then reads. Whether the agent uses it is the person's setting
  (`video_versions`, a switch on the Video editing tab, off by default); on,
  the turn's state says `The person turned on "Keep versions with v2" in
  Settings: follow the skill `v2``, and the `v2` skill says how: one save a
  finished change, and the same name for the version in `preview` as v2 gave
  it. No engine is started or kept running for it. Its commands that send a
  project to its maker's service are refused in the engine, so nothing leaves
  the studio through it.
- **The Screen always shows the work.** With no engine at work on it, the
  Screen shows what the project is working on, so opening any project shows
  where it was left. The page reads that from the log it already holds
  (`studio/work.ts`), with no request and no engine. A turn stands for its
  heaviest thing, the newest of those: a movie or a version with its edit;
  then a published page, the project's game once a `game` event changed it,
  a preview the agent called a version, or a video; then a 3D model (`.glb`),
  a sound, or a document the person asked for; then a picture kept in the
  library or taken of the work in its engine, never the frame of a scene's
  look, which the work is matched to. What the last turn that made
  any of these stands for is the work. A turn still running takes its place
  only with something as heavy, so a page stays while its next version is
  drawn; until then the newest `step` picture shows small beside it, with
  what the agent is doing. A web page handed over as a file is a page where
  the project has published none, and a copy of the work otherwise. The
  starter game of a game project is on the Screen until the first message,
  and after it only once something of it changed, or when the person or the
  agent puts it there. A published page runs small in the same sandbox its
  viewer uses, laid out at a desktop's width, drawn at a low frame rate and
  resolution, silent and out of reach of the pointer and keyboard, and is
  not loaded while the panel is folded or the viewer is open
  (`studio/WorkPage.tsx`), and changes in place as the agent publishes it
  again; its viewer opens by itself only where the Screen is out of sight or
  has an engine on it. A click opens the full view the conversation
  opens: a page's viewer, the media viewer for a picture, a video, or a PDF,
  and focus mode for the rest (`studio/workOpen.ts`). The media viewer
  (`studio/viewer/`) leaves room on all four sides of the file, fitted or
  zoomed, and a press anywhere outside the file closes it, as its X and Escape
  do. The line under it names
  the piece, says whether the agent is on it or when it was left, and goes
  back to the earlier ones.
- **The Screen shows the versions with their tracks, with no engine.** v2's
  own page of versions is served inside the engine and shown in a browser
  there, which costs a running machine for as long as anyone looks at it
  (playing one version takes that browser about half a core). So the record
  is read once instead: when `preview` shows a file under a label that is a
  v2 version's name (`v3`), the control plane reads v2's record of that
  version from the engine, which is running for the cut at that moment
  (`git show v3:./.v2/commit.json`), and, where the record names that very
  file as the version's render, keeps on the file's item what the page
  draws: the version's `message`, the `prompts` it answers, its `changes`
  (each with its kind, its span in the new video, the file that makes it,
  and for a cut the time removed), and the file's sound as 240 `sound` bars
  that the engine's ffmpeg measures in one pass (`moody/control/edits.py`).
  Everything kept is checked and bounded, since the record is a file the
  agent's commands wrote. From then on the page's **Screen** shows the
  versions while they are the work: the version playing from
  storage over a timeline of lanes (Text, Captions, Graphics, Video, Voice,
  Music, Effects, Cuts), what this version changed lit and what earlier
  versions made carried forward through its cuts, the sound drawn under the
  voice and the music, a press on a block or the ruler moving the player,
  the other versions one press away, and any two side by side
  (`studio/VersionsScreen.tsx`, `studio/tracks.ts`). An engine put on screen
  takes the versions' place, and a switch in the Screen's header brings them
  back over it, as it does any work; while it is shown the stream is not
  loaded, and the Latest module steps aside. v2's page in the
  engine (`v2-versions`) is still what a comment on a frame is left on, so
  the agent opens it only when the person wants to mark one up.
- **Four apps run in the person's own tab.** An app whose catalog entry has
  `browser` (the version and the hash of its release's web archive, and
  `project`, the ending of its own project file) can run in the page itself,
  on the person's computer, with no machine and no credits: FilmCraft
  0.20.1, CADCraft 0.20.1, VectorCraft 0.24.1, and LightCraft 0.21.1, each
  the release its cloud engine runs. The site's build fetches each archive,
  believes it by its SHA-256 alone, and serves the program from the site's
  own origin under `/engines/<app id>/` (`web/scripts/engines.ts`), beside a
  page of the site's own that loads it (a release's page runs an inline
  script, which the site's content policy refuses). The releases pack their
  programs three ways (fixed names, Trunk's hashed names, a page that
  compiles the program itself), so the build reads each release's own page
  for how it starts and records that in the build's mark,
  `public/engines/<app id>/build.json`, as `boot`: the loader and the
  program, the canvas it draws on, whether the page compiles the program,
  the export that starts it and its arguments, and what it publishes on the
  window (`web/src/lib/engineBoot.ts`). The site's page starts every build
  from those facts, never from its id. The site's headers let its own pages
  frame one another and let a script compile WebAssembly, and nothing more.
  In the studio such an engine is one of the project's engines, with the
  tier `browser` and the id `browser:<app id>`: it is started from the
  Environment panel, where "This tab" is the first choice for an app that
  has it, or by the agent; the Screen draws the app in a frame where a cloud
  engine has its stream, and with two apps open its "Engine on screen"
  picker switches between them, the other kept running hidden; and "open in
  a new tab" opens the studio there on the same project with the engine
  taken over. One tab of a browser runs an app at a time, held by a lock the
  browser keeps across tabs (`web/src/studio/browserEngine.ts`).

  The page drives each app by what the app has, never by which app it is.
  An app that announces itself (FilmCraft, CADCraft, LightCraft) is driven
  by the shared messages of a hosting page; one that sends none but has
  `openFile` (VectorCraft) is taken as running once its interface answers,
  is handed files by `openFile`, and has what it saves kept by
  `captureDownloads` while the page saves or the agent works, read back with
  `readFile`. A command goes through the app's `request`, else through
  `command(id, JSON)` (LightCraft, which has engine and interface commands
  only). A screenshot is the app's own, else `ui.screenshot`, else the page
  reads the app's canvas. An import uses the app's `importUrl` (FilmCraft),
  else the page fetches each file and opens it in the app as a file dropped
  on it opens. A read takes the app's `readFile` (FilmCraft's file table,
  VectorCraft's kept files), else a table the page keeps of what the app
  handed over in this run (CADCraft, LightCraft: up to 16 files and 512 MB,
  emptied when the engine closes). Save and Save As are found in the app's
  own list of commands; the first save is a Save As to
  `/projects/<project name>.<browser.project>`, a document the page handed
  the app is saved by Save As under the name it is kept under, and an app
  with no Save of its own (LightCraft) keeps nothing with the project.

  So the project's files live with the project and not in the tab: when an
  app is ready the page hands it the library files the project uses and
  then the saved project, every project it saves is stored under
  `<user>/<project>/browser/<app id>/` with a manifest (`manifest.json`: the
  saved project's name, and each library file by its name in the app and
  its entry's id), unsaved changes are saved for the person a few seconds
  after they appear, and a file the person exports is handed to them as a
  download. Only FilmCraft notes what it imports as the project's media and
  is given it again before the project; what the other apps open becomes
  part of the saved document (CADCraft, VectorCraft) or of the browser's
  own library (LightCraft). Every app but FilmCraft keeps only the document
  in front. VectorCraft reports no unsaved changes, so the page asks it
  every 8 seconds while the tab is in front, after every call of the agent,
  and before the engine closes, and stores a document that changed.
  LightCraft keeps its library in the browser's own storage for the site:
  one library for every project in that browser, which a cloud engine
  cannot be handed. Media the person adds from their own computer is not
  stored and is asked for again after a reload. Measured on each release,
  served with the site's headers in headless Chromium: the first start
  fetches 15.7 MB (FilmCraft), 11.4 MB (CADCraft), 38.3 MB (VectorCraft),
  and 27.2 MB (LightCraft), each ready 1 to 6 seconds after Start and
  reloaded from the browser's cache afterwards; none answers while its tab
  is in the background, since a browser gives such a tab no frames; and
  FilmCraft exports frames, GIF, WAV, and MJPEG but not H.264, which still
  needs the cloud engine.
- **The Score Room runs in the tab alone.** Its entry says `"machine": false`
  beside `browser`: no machine, image, tier, or price goes with it
  (`Catalog.tab_only_apps`, `runsOnMachine`), the Environment panel offers it
  "This tab" only, `POST /v1/projects/{pid}/engines` refuses it with 400, and
  an `engine_start` of the agent's that names a machine starts it in the tab
  and says so. Where the person's tab is closed or behind another, the agent
  is told to make the sound another way rather than to wait or to offer a
  machine. It stands beside SoundCraft, which keeps every job it had:
  SoundCraft is the full audio workstation, and the Score Room is where music
  is painted under a picture.

  It is two pages. The outer one is the site's own
  (`/engines/scoreroom/index.html`, `web/src/engines/scoreroom`): the film,
  a bar of its scenes, the moods, saving, and "Add to film". The inner one is
  the music program, a pinned revision of the open-source project
  [Ambient Town](https://github.com/kieranklaassen/ambient-town) (MIT) built
  with Moody's overlay (`moody/scoreroom`, whose `README.md` says how to
  rebuild it and what is taken off: accounts, publishing, the program's own
  agent, and the MP3 writer). The built archive is carried in the repository
  (`web/engines/archives/`) and pinned by its SHA-256 in the catalog as the
  releases' are, so the site's build needs neither the project nor its
  packages, and its credits ship with it (`app/LICENSES.html`). The two pages
  speak through one typed interface, `window.scoreRoomApp`
  (`web/src/engines/scoreroom/contract.ts`), which the program's build is
  checked against.

  The program keeps its own work in the browser, one piece for every project
  of the site, so each opening starts with an empty piece and the project's
  saved file is the truth: a `.ambient` file kept as any tab app's document
  is, with the film and the sounds it uses noted in the manifest and handed
  back before it. The music's clock leads and the film follows it, by its rate
  for a small drift and by a seek for a large one (`sync.ts`). A finished
  sound is a WAV of exactly the film's length, faded where it was cut and
  padded where it ended early (`wav.ts`).

  A film put on with no markers has its **scenes found** in the page
  (`cuts.ts`): a hidden copy of the film is played through fast as very small
  pictures, each place the picture changed much is closed in on to the frame,
  and only a change across one frame to a picture that stays counts, so a pan,
  a splash, or a flash is no cut. The marks are the person's to rename, move,
  or remove, and `film.scenes.find` answers the agent the same list.

  A **mood** (`moods.json`) is a whole piece as data: the sounds it makes, the
  strokes it paints, and the scenes it was written for. Painting one fits its
  length to the film and moves its turns to the film's own scenes (`moods.ts`),
  as one step that Undo takes back. The person picks one with a press and the
  agent paints the same one with `mood.paint`, then changes it with
  `engine.run`, which takes up to 60 commands in one call. The program has
  some 250 commands, about 400 KB with their schemas, so nothing lists them
  whole: `engine.commands` finds one by its words and `engine.describe` gives
  its arguments.

  Beside the program's own sounds stand Moody's **cinematic sounds**, chains of
  effects, film moods, and sets for a genre (`sounds/`, `chains.json`,
  `moods-film.json`), found by film words (`sound.list`, `sound.palette`) and
  laid so that a hit begins, a whoosh peaks, or a riser ends on the second
  named (`sound.add`, `landOnSec`).

  The **stage** (`stage.ts`) draws a page that moves with the piece, over or
  beside the film: one of six templates (`stages/`) or a page of the library,
  in a frame of its own with no reach into the room. `stage.map` says which
  sound moves which of its knobs, as the person does in the panel "Moving
  picture", and `stage.export` writes it as one page that plays by itself.
  `control.export` writes the same piece as a control track beside its WAV, for
  a renderer elsewhere.

  An app beside the project's films may ask the studio for more than the
  shared messages carry (`web/src/lib/engineHost.ts`): the library's videos
  (`<id>:pick`), one of them brought in (`<id>:bring`), a film from the
  person's computer kept (`<id>:add`), and a finished sound delivered
  (`<id>:deliver`), which is kept in the library and followed by a message of
  the person's asking the agent to lay it under the film. A video in the
  library has "Score this film", which opens the room with it.

Additions to the API and the events:

```text
GET    /v1/me                              also {name, settings: {id: value}}: every setting of the catalog
                                           with the value that applies, the person's own or its default
PATCH  /v1/me                              also {name?, settings?: {id: value | null}}: `null` puts a setting
                                           back on its default; 400 for an id or a value the catalog does
                                           not offer
POST   /v1/projects                        {name?, discipline?, format?, ...}: without a format, the project
                                           opens on the card that asks its kind
ui               also {instant?, sets?: "format"}
preview          also {version?}; an item of a v2 version's render also carries
                 {edit: {message, prompts, changes: [{text, kind?, from?, to?, removed?, src?, type?}],
                 saved_at?, sound?}}
```

Additions to the API and the events for an engine in the person's browser
(`browser:<app id>`, tier `browser`). The routes are the page's side: every
one is for the project's owner, as the project's other routes are.

```text
POST   /v1/projects/{pid}/engines          400 for the tier `browser`: an engine in the browser starts in the
                                           page, not on a machine
POST   /v1/projects/{pid}/browser/state    {app, state: "ready" | "closed" | "failed", error?} -> 204: what the
                                           page's engine of an app is; 400 for an app with no build for the
                                           browser, or another state
POST   /v1/projects/{pid}/browser/requests/{request}/claim
                                           {client} -> {claimed}: the page that names itself `client` takes a
                                           request before it acts on it. True for the first claim and for the
                                           same client again; false once another client holds it, and for a
                                           request whose turn is no longer the project's running turn. 404 for a
                                           request the project's log does not hold; 400 for a client that is
                                           empty, over 200 characters, or `no-page`, under which the agent
                                           withdraws a request no page took
POST   /v1/projects/{pid}/browser/requests/{request}/result
                                           {client, ok, result?, error?, files?} -> 204: the claiming page's
                                           answer, once. 409 unless `client` holds the claim, and for a second
                                           result; 413 for a `result` over 256 KB as JSON. `error` is kept to
                                           500 characters and `files` to its first 12 names, each made safe as
                                           a file's name
PUT    /v1/projects/{pid}/browser/{app}/files/{name}
                                           the file as the request's body, with its Content-Type ->
                                           {name, size}: kept in the bucket at <user id>/<project id>/browser/
                                           <app>/<name made safe>, which is the `name` answered, replacing
                                           what was there. 400 for an empty body or an app with no build for
                                           the browser, 413 over 200 MB
GET    /v1/projects/{pid}/browser/{app}/files/{name}
                                           {url}: a signed link to that file; 404 where there is none
```

```text
browser_request  {request, app, op: "open" | "close" | "call" | "screenshot" | "read" | "import", ...}
                                            the agent asks the page; `request` is 32 hexadecimal digits.
                                            `call` adds {method, params}, `read` adds {path} (a file the app
                                            holds or exported, by its path or name, like /exports/frame.png),
                                            and `import` adds {files: [{name, tag, url}]}, the library files
                                            to bring in, each signed for the reading of the log that
                                            returned it
browser_claim    {request, client}          the page that took it; one per request
browser_result   {request, ok, result?, error?, files?}
                                            that page's answer; one per request. `files` are the names of
                                            the files it uploaded for the request (the PUT above), which the
                                            control plane reads and then removes. `result`, by `op`:
                                            open        {state: "ready", version, backend, document: name | null}
                                            close       {state: "closed"}
                                            call        {result: what the app answered}
                                            screenshot  {width, height}, with files: [one PNG]; a game's
                                                        page answers {} with its PNG, and nothing reads
                                                        the size
                                            read        {path, size}, with files: [the file]
                                            import      {imported: [{tag, name, path, item}], errors: [string]}
                                                        for an app with an import of its own (FilmCraft);
                                                        {imported: [{tag, name, path: null, item: null, opened}],
                                                        errors: [string], how} for any other, `opened` saying
                                                        whether the app showed in time that it took the file
browser_state    {app, state: "ready" | "closed" | "failed", error?}
                                            what a page says its engine is; the newest per app is what the
                                            agent knows of it. The control plane writes `closed` itself, with
                                            `error: "No page answered."`, where no page claimed a request
```

The page keeps a manifest of what its engine holds at `browser/<app>/
manifest.json` (through the PUT above): `{document: <the name the saved
project file is kept under> | null, media: [{name: <the file's name in the
app's /files/ table>, asset: <the library entry's id>}]}`. It is what
`engine_send` reads to carry the project to a machine, and it is read as a
stranger's file: a name that is not a plain file name is dropped, and an
entry whose `asset` the library no longer has is reported as not brought.

## Media decisions and release checks

`media_route` takes the agent's interpreted brief and existing project tags. It checks
role types and final delivery constraints without generating assets. Where the look is still open,
a clip's or an animation's answer keeps its next step and says in `look` how the take card carries
the look; a production's `look` holds the picker for its one film card; and an explainer, which has
no take card, leads with the drawn styles (`next` is `show_ui`, `first` the card, `then` what the
route comes to). The turn's trace carries `look: "open"` for it. The plan of every video, and of versions of one, says in
`sound` what to design and make for it to be heard, or that the person asked for none
("A video is heard"). `media_edit` preflight
then checks the actual provider fields, source limits, available pricing and outstanding
consent. The paid call rechecks the endpoint and passes through the ordinary plan, balance,
approval and queue controls. Start with a single real shot where its result determines
whether to proceed with a larger production.

Use [the inspection guide](skills/cutroom/references/inspect.md) to check the export.
An unknown check requires more evidence. For a single approved dialogue replacement use
[`shot_dialogue`](skills/cinematic/references/movie.md). For several openings over the same
footage follow [the variants guide](skills/video/references/variants.md). File reuse does
not imply a vote. Project owners can explicitly approve or reject a saved take.

Before releasing the control workers, apply the `20261226000000_media_outcomes.sql` and
`20261227000000_fal_jobs.sql` migrations in order and rebuild the shared workspace and
Cut Room image. Check the wrappers with `cutroom inspect --help` and `cutroom variants --help`.
Verify pending jobs with [the recovery guide](control/FAL_RECOVERY.md). Compare recommendations
in shadow mode and use [the evaluation guide](control/MEDIA_EVALUATION.md) to enable or
roll back measured ordering by project. Leave the job table and settlement records intact
when reverting a worker revision.

## Cinematic development and camera rehearsals

A film, commercial, series, or music video opens with the person, in pictures and in under
five minutes, before a production that animates it. `media_route` returns the `development`
route until the brief says `developed`. Its answer names the cinematic skill's
[development reference](skills/cinematic/references/development.md), which holds the whole
opening with its calls and cards, so the agent reads that page and no other until the cast is
locked. The person has their say twice:

1. The film on one card, after the brief on a card to read: the story in numbered lines, one picture
   of its telling moment, one face for each lead, and the look picker with the picture's style chosen,
   all made in one message at `resolution: "1K"` (about ten seconds a picture
   from words and twelve from a reference, however many go at once), and locked together. The
   light and the colors picked are the film's from then on ("Contract: a scene's look is fixed once"). The
   picture is kept under the tag `@style` (`media_route.STYLE_TAG`) with a one-sentence line of its
   look and made again only where another look was picked; each face is in its character's own entry. A change remakes only what was named. More than
   one candidate of anything, and their own story in several styles, are made only when the person
   asks; the option they pick is given to its entry with `library_upsert(tag="@style",
   description=..., media_from="@style-c")`, copied inside Storage, with no machine, no generation,
   and no charge.
2. The take, on its card.

Where one video with sound is held for an account, the agent first animates the key picture into that one clip (a take
with no `film`, sheet, or place), then carries the film on with the video made. Otherwise no shot comes before the
film's own.

Between the two nothing is asked. With the card locked the agent plans again
with `developed=true` and the tags by role, the style picture as `style`, and makes at 2K, in
one message, a character sheet for each lead, one picture of each place, the props, and the score,
with each voice set in words, then the storyboard, then the take card. `location` takes one library
tag or a list of them. A plan with a cast and no place goes on, and says under `places` to make them
(`media_route.UNPLACED`), since `show_take` refuses a film's take with no place among its
references. A person who asks for it made without stopping to agree first (`direct`) has the same
order with no card that waits.

Every picture after the key picture is made with a double reference: `@style` attached as a
reference and its look said in the prompt. When the project has a `@style` entry and a
`generate_image` call's references leave it out, the result the agent reads ends with a reminder
to attach it and say the look; nothing is refused, attached, or charged differently for it.

A camera rehearsal belongs to production and is optional, made only when the person
asks for one (`preview`): a silent C++ render of gray shapes for camera and timing,
with a shot sheet, never the first thing shown. For a film or commercial it comes
after the storyboard; a single directed clip can be rehearsed on its own.
The [cinematic skill](skills/cinematic/references/motion-guide.md) covers the workflow,
and the [Cut Room commands](skills/cutroom/SKILL.md#cinematic-rehearsals) cover local
rendering and revision. A scene plan is validated JSON. Cut Room runs its installed
renderer on the regular project workspace, where the existing compute costs apply.

Both agent loops use `cinematic_guide` to plan, revise, render, review, and prepare a
handoff. Shot plans use 24 fps and stable IDs. Saving a change expects the current
revision, and the renderer can preview one shot and reuse unchanged shots. The
full revision is shown and confirmed before preparing appearance stills or packaging
the prompt and reference roles. A written camera (`motion: "written"`, the `previs-film`
skill's way) asks for no confirmation of its own: it sends no gray video, and its words
reach the model only through the take card the person answers. It also takes the pictures
made since the plan was settled, under roles the plan does not list. FAL generation uses
the ordinary provider preflight, pricing, and approval steps.

The Astra planner asks its model on the ChatGPT plan of the account whose turn
it is ([a person's own ChatGPT plan](#a-persons-own-chatgpt-plan)), through the
[session integration hook](control/GUIDE_OPENAI.md). The tool checks from stored
state whether the account has a plan connected before it starts the workspace or
asks the provider. Without one, or where the plan does not list GPT-6.3 Astra, the
agent writes the complete plan JSON itself and passes it as `plan`, with no question
to the person about it. Signing in to Moody by itself grants no Astra access.

The [upstream reference archive](third-party/cpp-motion-guide/README.md) preserves
the original licensed kit and prompts for reproducibility. The app and engine
images carry the Moody skills and the built-in renderer. In a rebuilt workspace,
`cutroom guide --help` exposes the local commands.

## Contract: a movie on the Cut Room

A movie of up to three minutes is made in chunks of up to 45 seconds, each
several shots with dialogue and effects, cut in the Cut Room's editor (`cutroom
edit`, `addons/modal/cutroom/scripts/edit.py`) on the agent's workspace or an
engine, and its shots are made again one at a time where the person points.
The editor writes `edits/NAME/timeline.json` beside each edit after every verb.

- **The timeline reaches the page.** A `preview` item that is an edit's render
  (`edits/NAME.mp4`) or glimpse (`edits/NAME-glimpse.mp4`) carries the edit's
  timeline, read from the machine at preview time (at most 1 MiB), checked, and
  bounded (`timeline.py`): a timeline that is missing, malformed, or names
  another file gives the item none, and the preview shows all the same. No
  path of the machine (a shot's or a take's `source`) reaches the page.

  ```text
  timeline  {schema: 1, edit, shown: "render" | "glimpse", current, fps, size: [w, h], aspect, seconds,
            frames, fade: [in, out], shots: [Shot] (500 at most), audio: [Audio] (2000 at most),
            lanes: {footage | dialogue | effects | music: {volume, muted}}, history, sound?: [bar]}
  Shot      {id, n, label, chunk, start, frames, in, out, handles: [head | null, tail | null], dissolve,
            text, note, takes: [{k, note, when?}] (50 at most), active, stems: {dialogue, effects, music}}
  Audio     {lane, start, frames, shot | null, volume, sound?, bars?: [bar]}
  ```

  `start`, `frames`, and `dissolve` are frames of the shown file; `in`, `out`,
  and `handles` seconds of the shot's source; `current` whether the shown file
  was made from the edit as it stands; `sound` the bars of its sound, as a
  version's render has them (240 over the file, each 0 to 100). An `Audio`'s
  `bars` are its own file's as it plays there (the shot's stem, its footage's
  sound, or the laid sound), on the same scale and at the same bars a second
  as `sound`, so `round(240 × frames / timeline.frames)` of them fill the
  stretch's own width; the editor measures them at ten a second when the edit
  changes and keeps them beside it (`edits/NAME/bars.json`), and an `Audio`
  without them is drawn from `sound`.
- **Where the person looked.** A message may carry `screen: {timeline, at,
  shot}`: the edit's name (lowercase letters, digits, and dashes, at most 64),
  the playhead in seconds (0 to 86400), and the shot under it (letters,
  digits, `_` and `-`, at most 32) or null; no other key, else 400. It is kept
  on the `user_message` (migration `20261221000000_screen.sql`, which adds
  `p_screen` to `moody_send_message` and carries the newest waiting message's
  to the turn that opens with it) and given to the agent after the person's
  words as one line: `[On the Screen as they wrote: the movie "movie",
  playhead 0:43.2, shot c7]`.
- **`audio_stems {path | tag, music?, instruments?, engine_id?}`** separates the sound of a
  file of the project's folder, or of a library entry's newest video or sound,
  into `stems/<name>-dialogue.wav`, `stems/<name>-effects.wav`, and with
  `music`, `stems/<name>-music.wav`, on the workspace unless an engine is
  named. The machine takes the sound out (48 kHz stereo PCM), only that goes
  to fal, through the project's `sent/` folder of the library bucket for the
  length of the call, and the machine fetches the stems from fal's hosts.
  Seed Audio's stem separation does it; SAM Audio's separation where Seed
  Audio is not in the catalog, refuses the sound's length or size, or fails.
  It answers the files written, the lanes nothing was found for, the model,
  and why it fell back. With
  `instruments`, a song is separated by its players in place of those lanes,
  into `stems/<name>-vocals.wav`, `-drums`, `-bass`, and `-other`, by Demucs.
- **`shot_redo {edit, at | shot, how, prompt, seconds?, references?,
  keep_dialogue?, engine_id?}`** makes one shot again on Happy Wan and swaps
  it in with the editor's `replace`, keeping the old take: `change` edits the
  shot's clip, `new` makes it from the prompt with the cast's references and
  the shot's and its neighbors' frames, `extend` adds `seconds` after it, and
  `between` runs from the shot before's last frame to the shot after's first.
  A take is made at the resolution tier of the shot's own source and the
  edit's shape, at least as long as
  its slot, and cut to it exactly (only `extend` changes a shot's length):
  the slot is the shot's frames on the edit (`shot`'s `seconds`), not the
  frames of its source it touches (`source_seconds`), one more where its cut
  falls between two of them;
  its stems are separated as `audio_stems` does, and with `keep_dialogue` the
  old dialogue stays and the take brings its effects. Nothing in the edit
  changes before the swap, and a step that fails says which and what to do;
  one that fails after the model answered names the take on the machine and
  the editor's line that swaps it in, as does a stop of the turn while the
  take's sound is separated. Then the glimpse is made and shown as a
  `preview`, which carries the timeline. The answer is the shot's timeline
  entry, the take, its file and stems, and the model. Each fal
  call is charged as it answers (above). Two calls may redo different shots
  of one edit at once; the same shot twice at once is refused.

## Contract: a Three.js game

A kind may play an app in the project's own page (`kinds.<format>.app` in the
catalog, naming an app with `tab: "game"`): a Three.js game plays the
`threejs` app, a prebuilt program (`moody/web/src/games`) that runs from the
moment the project exists, with a stand-in figure (a person made by code), and costs nothing. Such an
app is no engine: `POST /v1/projects/{pid}/engines` refuses it with a 400, it
has no operator subagent, and it is no `browser` app (those are fetched,
hash-pinned releases). The page shows the game wherever the project's kind
names such an app; no kind's name is written in the page's code.

- **The frame.** The page runs the program in a sandboxed frame
  (`sandbox="allow-scripts allow-pointer-lock"`) opened on `/v1/game-frame`.
  The document posts `{moodyGame: "shell"}` to its parent once loaded, and
  runs the `script` of the first `{moodyGame: "boot", script}` its parent
  posts as an inline script; later boots are ignored. A script runs in this
  document, so Web MIDI needs only the site's `allow` on the frame. Its policy lets in
  inline scripts and styles, and `data:` and `blob:` for pictures, media,
  and fetches (a model's textures are blob URLs the program makes), and
  nothing else, with `frame-ancestors` the site's origins as the card
  frame's.
- **The manifest.** What makes one game differ from another is
  `GameManifest`, the payload of a `game` event:

  ```text
  GameManifest  {rev, character: Character | null, tuning: {knob: number},
                 world: World | null, scripts: [Script], files: [File]}
  Character     {name, stage: "image" | "model", image: File | null, model: File | null,
                 facing, started, finished: number | null, failed: string | null}
  World         {look: {setting: value}, things: [Thing], play?: {setting: value}}: null
                is the base world (`game.json`'s `world.base`, a playground of blocks, which
                go with the first `play` action or own ground) with the default look
  Thing         {id, shape, ...fields of `world.thing`}; a built model's thing also has
                `image`, `started`, `finished`, `failed`, and once built `model`
  Script        {name, file, files?: [name]}: `file` and `files` name entries of `files`
  File          {name, url}: signed for each reading of the log or the route; `url` null
                where the file is gone or lies outside the project's own folder
  ```

  A manifest written before worlds and scripts reads with `world` null and
  `scripts` and `files` empty. A thing's file fields (`model`, `image`) and a
  script's `file` name an entry of `files` by its `name`; the log keeps each
  entry's place in the bucket (`path`) and the route turns it into `url`.
  Only paths under the project's own folder (`<user>/<project>/`) are ever
  signed, whatever a manifest names.

  `rev` grows by one with every change, and every change writes the whole
  manifest. `tuning` holds only the knobs that differ from their defaults.
  A character is at `stage: "image"` while its model is built, and stays so
  after a build that failed, which sets `failed` to a sentence for the
  person; it is at `"model"` once the model is in. The picture stays through
  everything, so a game never loses the character it showed. `started` and
  `finished` are the server's epoch seconds, and the route's `now` lets the
  page count a running build on the server's clock. `facing` is the turn,
  in degrees, the service's models need to face forward. The log keeps each
  file by its place in the bucket and signs it at each reading, as it does
  every event's files.
- **What a game is made of** is `moody/game.json`, read by both sides: the
  program takes its tuning knobs and their defaults from `tuning`, and the
  control plane holds the agent's changes to the same table. Its `character`
  block names the service a character is built with: the endpoint, the field
  its picture goes in, the rest of its input, the files of its result to take
  as the model (the first present), `facing`, and where in the result the
  service says whether the model came rigged. Its `world` block holds the
  look's settings, a thing's fields, the shapes, the base world, and the
  limits, each field with its type, range, and note, which both the program
  and the control plane's checks read; `scripts.limits` bounds the scripts;
  and `prop` names the image-to-3D service a model is built with, as
  `character` does, with the field a thing's place is in.
- **`game_character {image: "@tag", name?}`** builds the character from the
  newest picture of a library entry. It runs as `fal_run` runs that endpoint:
  it asks the person nothing, it is refused without a price from fal or at a
  balance of nothing, and it is charged
  what fal billed, bounded and canceled with the turn as `fal_run` is. Once
  it is settled, a `game` event puts the picture in the game at
  `stage: "image"` with `started`; the model, once back, is kept in the
  picture's own entry, and a second `game` event moves the character to
  `stage: "model"` with `finished`. A build that fails, is stopped, or brings
  back no model sets `failed` and `finished` and keeps the picture. A build
  whose turn ended without finishing it (its worker went away) is read as
  stopped, by the route and by the next turn alike, while the log keeps what
  was written. The result tells the agent how long it took and whether the
  model came rigged, and a result with no model says what it was charged.
- **Playing.** `world.play` (`game.json`'s `world.play`, each action's own
  settings in `world.weapons`) gives the player something to aim and fire: a
  gun, bow, water gun, wand, camera, or ball in first person or over the
  shoulder, by mouse, key, pad, or touch buttons, with ammo, a goal, ambient
  sound, and particles, stains, and sounds made by the program. Things may be
  `animal`s (low-poly creatures that walk, run, and fall) and `scenery`
  (trees, rocks, and the like, `count` of them scattered over `spread`).
  A `path` is a flat ribbon curved through its `points` (a road with lines, a
  trail, or a river), walked over, which a script follows, measures along,
  and reads laps from. A `chase` creature finds its way round solid things
  (a grid search, `nav.ts`), loses the player out of sight, and its bite is
  told to the script's `onTouch`; a script asks for the same way and sight
  (`game.path`, `game.sees`), turns and shakes the view (`game.camera`), and
  `play.torch` gives the player a flashlight. Things `tilt` and `lean`, and
  creatures hold a `pose`.
  `world.limits` bounds scattered pieces, particles, stains, and shots.
  A `zombie` and a `person` are people made by code; a `person` wears an
  `outfit` of `world.outfits`. The player is one too until a character is
  built: the `outfit` the action brings, or `explorer`, with `top`,
  `trousers`, `boots`, `hat`, `hair`, their colors, `skin`, and `build`
  changing parts of it, both hands on what is held. `play.gore` (`none`,
  `little`, `moderate`, `much`; `world.gore` says what each throws) sets how
  much a hit sprays, splashes, and pools. The words on screen are `play`'s
  (`downText`, `scoreText`, `winText`, `fireText`, and the rest), and name a
  target by its `label`, else its species or kind, never its id. The kit's own
  words (end card, hints, touch buttons, rod) are in `play.language`'s, from
  `world.words`, which a game's own texts win over. The site itself speaks
  English alone, so that table is the one list of the kit's languages.
- **`game_play {steps?}`** calls the page's `game.play {steps}` (each
  `{seconds, move?, turn?, aim?, fire?, jump?, zoom?, tap?, drag?, key?,
  button?, to?, solve?, when?, at?}`; `solve` plays by the script's own
  `game.solve`): the program restarts the game, plays the steps at once
  without waiting for frames, so a paused or hidden game is played too,
  restarts it again, and answers shots, hits, targets down and left, ammo,
  whether it was won or lost, the player's place, the scripts' lines, stats,
  and banners, the end card's title, words, and button (`end`), problems, and
  a frame's time, with a picture. A `tap` is a thing, a screen place, or a
  world place `[x, y, z]`; it passes lights, paths, and what is less than half
  opaque. With no steps it
  aims at the nearest target and fires. A project no page has open is refused
  as untried. What a script keeps with `game.save` leaves the game's frame as
  a `save` message, and the page holds it in its own storage (at most 32,000
  characters a game) and hands it back with the next `apply`.
- **`project_kind {kind}`** makes the project another of its discipline's
  kinds (`Sessions.set_kind`), keeping its library, chat, plan, and the game's
  manifest in the log, and sends a `library` event `{sections, format}`, on
  which the page reads the project again. A kind with a browser game becomes
  one without only where cloud engines are open to the account
  (`Sessions.paid_needed`). A shared link plays the browser game until the
  project's Unreal build is live.
- **`game_world {look?, add?, change?, remove?, reset?, play?}`** changes the
  world in one call: `reset` first, then `remove` (ids), `change` (each
  `{id: id | [ids] | "all", field: value | null}`; with `"all"` a field is
  set only on things whose shape takes it), `add` (things; one with no `id`
  is named after its shape), and `look` (`null` puts a setting back). Every
  value is held to `game.json`'s `world` tables by its type alone (number,
  vector, color, choice, flag, text, file) and refused in the tables' words;
  the build's own fields are refused, a taken id is a 409, more things than
  `world.limits.things` or more lit things (a `light` above 0) than
  `world.limits.lights` a 413, and the whole call changes nothing when any
  part is refused. A file field takes a file of the game's or a library
  tag (`@poster`), whose newest file joins `files`. A thing given no place
  stands in front of the player, side by side. A change that changes nothing
  writes no event. The tool description carries the tables' fields, drawn
  from `game.json` (`game.world_reference`).
- **`game_prop {image: "@tag", thing?}`** builds a 3D model from a library
  picture on `prop.endpoint`, as `game_character` builds a character: the
  same refusals, the same charge,
  bounds, and cancellation. A `game` event puts a thing of shape
  `prop.shape` in the world with the picture in `prop.picture_field` and
  the start in `prop.build_fields.started`; a second one adds the model in
  `prop.model_field` and the end. A build that fails, is stopped, or brings
  back no model sets its failure and end and keeps the picture; one whose
  turn went away is read as stopped. The thing is named after the
  picture's tag unless `thing` gives an id. An id held by a model built
  from the same picture is that model built again, replaced where it
  stood; any other thing is never replaced: a default id it holds gives
  way to a fresh one (`pillar-1`), and an id the agent gave is a 409
  before anything is spent. The result says which happened.
- **`catalog_search {query, pack?, limit?}`** reads the ready-made catalog
  through the route's own search (`catalog.search`), answering each piece's
  id, name, pack, tags, triangles, and size in meters, and what to do where
  nothing fits. **`catalog_add {id, thing?}`** adds a piece through the
  route's own add (`catalog.add`): the library entry, and in a Three.js
  game one thing of the piece's model in the world, given `thing`'s place,
  size, or id, or else ahead of the player at its model's size; its answer
  is the page's check and picture, as `game_world`'s is, and says the piece
  is ready-made. Neither charges anything. The `games` skill looks on the
  shelf before it builds a model with `game_prop`.
- **`video_styles {query?, filters?, id?, limit?, kind?}`** looks up Moody's catalog of
  video styles (`styles.lookup`) in the copy carried on the image: up to three
  matches by words and filters (`visual`, `subject`, `mood`, `color`,
  `simple`), or one by its id. The catalog holds two sets, and `kind` asks for
  one (both when left out). `art` is the art styles, how a video a model
  generates can look whatever it shows, on whatever road fits: each comes with
  its group (`art`: realistic, animated, painted, or handmade) and its `look`
  line, said word for word in every prompt. `drawn` is every other style: each
  comes with the skill that makes it, and a code film with its recipe. `limit`
  asks for as many as eight, to fill a `style_picker` card, which takes one of
  the two sets, or the styles of a `look_picker`, which takes art styles alone;
  more than three come without their recipes. A filter or a
  kind that names nothing is a 400. It only
  reads. A project started from a style (`style` on `POST /v1/projects`, or
  the guest reply it claims) has the style's sentence on its first turn in
  place of the kind's opening card (`styles.first_turn`), and every turn's
  state names the style's id, with an art style's look line.
- **`game_script {name, code?, files?, remove?}`** writes, replaces, or
  removes a script (`scripts.limits` bound its count and size). The code is
  kept in the bucket at `<user>/<project>/game/<sha256 prefix>-<name>.js`,
  named by its code so the page re-runs it only when it changed, and never
  in the event. `files` are library tags the script reads. The same code
  and files as the script has write no event.
- **What the page saw.** After writing, `game_world`, `game_prop`, and
  `game_script` call the page's `game.settled {rev}`, which answers
  `{rev, tier, problems: [{where, message}], position}` once that revision
  plays or after its own 30 s bound, and return its problems (a script's
  only its own) with a picture of the game (`game_world`, `game_prop`).
  The tools wait 35 s, longer than the page does. With no page open, none
  that answers in time, or an answer whose `rev` is null or older than the
  change, the change is still saved, the result says the person does not
  see it yet (`seen: false`), and no picture is taken.
- **Sharing.** The person's Share button at the top of the Screen calls
  `POST /v1/projects/{pid}/game/share`, which stores 16 random bytes in
  URL-safe base64 (22 characters, 128 bits) in `projects.game_share`
  (migration `20261210000000_game_share.sql`) and answers `{share, url}`;
  `DELETE` sets it back to null, so a stopped link never plays again and
  sharing again makes a new id. `GET /v1/play/{share}` serves the game to
  anyone with the link, at `https://<site>/play/<share>`, a page on the
  site's own origin that the game frame's `frame-ancestors` already admits.
- **Entry point: the play route (threat model).** `GET /v1/play/{share}`
  reads a project without a credential, as the page route does ("A public
  page"). Its principal is anyone holding the link; it reaches exactly the project's
  name and newest game manifest (an Unreal project's build address), and
  whether it is made with Unreal Engine, and nothing else: no owner, ids, turns,
  library, engines, or permissions. An id not shaped as 22 URL-safe
  characters is refused before any lookup; one that is unknown or stopped,
  or a project whose kind plays no game, is the same 404. It signs only the
  files the manifest names, and of those only paths under the project's own
  `<user>/<project>/` folder, so a manifest naming another project's file
  or a `..` path gets a null `url`. A signed link shows its bucket path,
  which holds the owner's user id and the project's id: a person who shares
  a game shows those ids to whoever plays it. A shared link's answer is
  kept in each container for 20 s, at most 512 links, so requests for real
  links cost one database read per link per 20 s per container, and a
  stopped link can play for up to 20 s on a container other than the one
  that stopped it. A refusal is never kept, so made-up ids cannot push real
  links out; instead every database read the route causes is counted
  against the client's address as the API sees it (a proxy's where one is
  in front), at most 30 a minute per container (`Tally`, as Stripe syncs
  and key tries are counted), past which it answers 429. These bounds are
  per container: Modal runs as many as the load needs, so they slow a
  flood rather than cap it. It writes nothing: no event, no row, no
  charge. Its answer is `no-store`, `noindex`, and `no-referrer`. For an
  Unreal project it reaches the project's name and the play site's address
  of its live build, nothing more.
- **Entry point: the play site (threat model).** The `play` function
  (`moody/control/playsite.py`) serves, to anyone, the files of each shared
  Unreal project's live build at `/<share>/<path>`, from the workspace
  Volume mounted read-only. A link's id is checked for its shape before the
  lookup, which is cached and counted per client as the play route's is;
  the build's folder is `users/<owner>/web/<project>/<build id>`, every part
  of it checked for its shape (the database's check keeps the build id a
  time, never a path), and must be its own path with no symbolic link in it,
  so a link an owner planted on the way does not lead into another owner's
  directory. A file's path is canonicalized and must start with that folder,
  so no `..`, dotfile, or link out of the build is served; a directory is
  never listed, and only GET and HEAD are answered. The site keeps its own
  answer of each link for 20 s, so it stops serving a stopped link within
  that time. Every shared Unreal game is served from this one origin, apart
  from the API and the site: a game is its owner's own code, and one game's
  script can read and write whatever any other game keeps in the browser
  there, including the Cache Storage another game's service worker serves
  its files from, which can put one owner's code into another game's page
  for a player who opened both. A service worker cannot be registered over
  another game's folder: its script's path bounds its scope and the site
  never sends `Service-Worker-Allowed`. Nothing of Moody's lives on that
  origin (no credential, no cookie). An origin per link would close this,
  and needs a wildcard domain.
- **Who is told of it.** Only a project whose kind plays the game lists
  `threejs` among its engines, and its turn's state says how to look at the
  game; a Games project of any other kind is told nothing of it.
- **`game_set {tuning: {knob: number | null}}`** merges knob changes; `null`
  puts a knob back on its default. A knob the table does not have, or a
  value outside its range, is refused in the table's own words, and a change
  that changes nothing writes no event.
- **Looking at the game.** The page is `browser:threejs` to the agent's
  tools: it says `browser_state` `ready` for it once the game runs, answers
  `open` as already open, `screenshot` with an empty `result` and one PNG
  uploaded through `PUT /v1/projects/{pid}/browser/threejs/files/{name}`,
  and `call` of the
  method `game.state` with what the game shows (stand-in, picture, toy, or
  rigged), its clips, the player's position and speed, whether it is on the
  ground, frames a second, whether it is paused, its things, scripts,
  problems, and the scripts' lines on screen, and `game.settled` as above.
  It refuses every other request with what to use instead: it takes no
  files; its world changes through `game_world`, a model through
  `game_prop`, its rules through `game_script`, its character through
  `game_character`, and its tuning through `game_set`. `call` also takes
  `game.play`, as above.
- **The agent's state** at each turn of such a project says the game plays
  in the person's page and is the game, changed in place and never as an
  artifact, a page, or a file; which tool changes what; whether it is
  shared; what character it shows and at which stage (with the last build's
  failure); the knobs that differ from their defaults; the world's look,
  and each thing added or changed from the base world and each base thing
  removed, by id (the base world's things are listed once, in
  `game_world`'s description, which the prompt caches); and its scripts. The `artifact` tool's description says
  the same. The `games` skill holds the path: the character from one picture
  with `game_character`, the world with `game_world` (shapes first, one call
  for a restyle, the character untouched), a ready-made model from the shelf
  with `catalog_search` and `catalog_add` before a model with `game_prop`, rules
  with `game_script` (`references/game-scripts.md`), and tuning.

## A public page

A page the agent published (`artifact`) is private: only its owner opens it,
in the viewer beside the chat. The owner makes it public from the viewer, and
anyone with the link then opens it, signed in or not.

- **Sharing.** `POST /v1/projects/{pid}/pages/{name}/share` stores 16 random
  bytes in URL-safe base64 (22 characters, 128 bits) in `assets.page_share`
  (migration `20270111000000_page_share.sql`), on the library entry the page is
  kept in, and answers `{share, url}`, `url` being `https://<site>/page/<share>`.
  The entry is the one whose folder holds the file of the project's newest
  `artifact` event of that name, never the one tagged with it, so a renamed tag
  keeps the link, and the next version the agent publishes under the name is
  what the link shows. `DELETE` sets the column back to null, so an ended link never
  works again and going public again makes a new id. Deleting the entry or the
  project ends the link. Only the owner's own request reaches these routes: the
  agent has no tool for them, and its `artifact` description says where the
  button is. The log's and the library's copies of an entry never carry the
  column.
- **What the link shows.** What the owner's viewer shows: the newest version
  the agent published into that entry, under the title it published it with, and
  the library files the page itself shows. A file the person put into the entry
  is not shown. The site runs the page in the artifact's frame, under the
  artifact's policy.
- **Entry point: the page route (threat model).** `GET /v1/page/{share}` takes
  no credential. Its principal is anyone holding the link; it reaches exactly
  the page's title, its HTML, and its media, and nothing else: no owner, ids,
  tags, turns, or other files of the library. An id not shaped as 22 URL-safe
  characters is refused before any lookup; one that is unknown or ended, or
  whose entry or file is gone, is the same 404. It signs only paths under the
  project's own `<user>/<project>/` folder, and writes nothing and starts no
  job. A signed link shows its bucket path, which holds the owner's user id and
  the project's id, and works for up to an hour (`SIGNED_URL_SECONDS`), also
  after the page is made private. Its answers are kept and its reads bounded as
  a shared game's are, the reads of both counted against one tally for each
  client address. Making a page private, or deleting its entry, forgets the
  kept answer in that container at once; another keeps it for up to 20 s.

## Contract: a picture that moves with its sound

A control track (JSON, `"format": "moody.control/1"`) is the one thing passed between whatever makes sound and whatever draws:
channels a picture can follow, events, beats, sections, and cues, in seconds of the sound.

- **Who writes one.** `moody-sound map` on the workspace (`addons/modal/sound`), from any sound, and the Score Room's
  `control.export`, which knows the notes and the beats from the piece itself.
- **Who reads one.** A page, through the web kit (`web/src/soundmap`), which `moody-sound inline` puts inside the page; the Score
  Room's stage; and a renderer, through `moody-sound bake`, which writes keyframes or tables for the program named.
- **How it is proven.** `moody-sound check` measures the lag of a finished picture behind its sound, since the agent cannot hear.
- **How the agent knows.** The `sound-and-image` skill is offered in every discipline, and each skill that makes sound or
  picture names it at the step where it matters. Three ways of `approaches.json` lead to it.

## Contract: a Blood scene

A 3D scene, shader piece, or visual that moves to sound, written in the
[Blood](https://github.com/anomalyco/blood) language and published as one page.

- **Who may choose it.** The person, by naming Blood, or a project that already
  has a scene under `scenes/`. The agent never chooses or suggests it: the
  `blood` skill's description says so, and no other skill and no way of
  `approaches.json` leads to it, and the page has no control for it.
- **Two kinds.** A Blood scene, where Blood draws and moves everything, and
  Three.js with Blood, where Three.js draws and a Blood module simulates
  (`moody-blood new NAME --from three` and its examples).
- **Where it is built.** On the agent's workspace, whose image holds Blood at
  the pin of `addons/modal/blood/blood.lock` and Moody's kit at
  `/opt/moody-blood` (`with_blood` in `addons/modal/sandbox.py`), so a build
  needs no network. A scene's files are in the project's folder under
  `scenes/NAME/`, with its own copy of the kit.
- **How it is shown.** The build writes one self-contained page of at most
  1 MiB, published with `artifact` by its path, and a sound of the library is
  the artifact's `media`. A larger Three.js piece is built as a site instead
  (`moody-blood build NAME --site`), a folder for the person's own host, which
  Moody does not serve: the folder and its source go to the linked repository
  with `github_save`'s `from`.
- **The page's policy.** The artifact frame's, which lets WebAssembly the page
  carries compile (`'wasm-unsafe-eval'`, in `genui.artifact_frame_policy` and
  the studio's `policy`). A card's and a game's frames do not, and `eval` is
  refused in all of them.

## Contract: a Bloodshot film

A video written in the Blood language with
[Bloodshot](https://github.com/anomalyco/bloodshot), in any style, rendered to
an mp4 with its sound.

- **Who may choose it.** The person, by naming Bloodshot, a project that already
  has a film under `bloodshot/`, or the `blood` skill where the person who named
  Blood wants a video. The agent never chooses or suggests it otherwise, no
  other skill and no way of `approaches.json` leads to it, and the page has no
  control for it.
- **Where it is made.** On the agent's workspace, or a Cut Room engine, which
  runs the same image: `moody-bloodshot` (`templates`, `new`, `check`, `look`,
  `render`, `catalog`), the engine at `/opt/bloodshot`, and its guides
  `GUIDE.md` and `GUIDE-3D.md` in `/opt/moody-bloodshot`
  (`addons/modal/bloodshot`). A film's files are in the project's folder under
  `bloodshot/NAME/`, and what is rendered under `bloodshot/NAME/out/`.
- **The machine.** It draws on the processor. A long render may take a Cut Room
  engine on the `builder` tier (`engine_start("cutroom", "builder")`), where the
  deployment and the account allow it; a GPU tier renders it no faster.
- **How it is shown.** As any video: looked at with `preview`, delivered on a
  card, and kept with `library_keep`, under the `studio` skill's sound standard.

## Contract: a Retina film

A 3D film of characters or objects written in the Blood language and path traced
by Retina, rendered to an mp4.

- **Who may choose it.** As a Bloodshot film: the person by naming Retina, a
  project with a film under `retina/`, or the `blood` skill for a video.
- **Where it is made.** As a Bloodshot film, with `moody-retina` (`templates`,
  `new`, `check`, `look`, `render`, `join`, `catalog`) and the guide
  `/opt/moody-retina/GUIDE.md`. A film's files are under `retina/NAME/`.
- **Time.** About 30,000 light samples a second on each processor core, a
  frame's samples being width x height x samples per pixel, so the agent says
  the estimate before a long render. Drawn frames are kept and a render resumes,
  `--from` and `--to` draw a part, and `join` makes the video. No GPU tier
  speeds it up: the cloud's GPU machines mount no NVIDIA graphics libraries.
- **Sound and delivery.** Retina draws pictures only; the sound is made as the
  `studio` skill says and laid with `--sound`. Delivery is a Bloodshot film's.

## Contract: a new Unreal game in one call

A person who asks for a game ("make me a racing game", "I want an adventure
with this character") has it made and open after one call of the agent's,
`unreal_new(template, name)`, on one of six pre-built templates: playing in
the Unreal Editor's stream on a machine with a GPU, and on Builder, which has
none, a game the agent changes, shows in pictures, and publishes for a link
they play.

- **The registry.** `addons/modal/unreal/templates.json` is the one list of
  templates: each with `id`, `name`, `line` (a sentence a person reads),
  `template`, `variant`, `default`, and `words` (lowercase hint words). The
  machine's command reads it in place; the control plane's image carries the
  same file as `/root/unreal_templates.json` (`app.carried`), and
  `agent_tools.unreal_templates` reads it there, or from its home in a checkout.
  The ids are `third-person` (the default), `top-down`, `racing`, `shooter`,
  `platformer`, and `side-scroller`. `unreal_new`'s schema enumerates them and
  its description carries each one's `line` and `words`.
- **The call.** `unreal_new` checks the template against the registry's ids
  and the name against `[A-Za-z][A-Za-z0-9_]{0,19}` before any machine is
  asked (a 400 otherwise). It uses the project's running Unreal engine, waits
  for one that is starting, or starts one through the same start as
  `engine_start` (`Agent.started_engine`, with the same plan and credit
  refusals), on the tier the agent names or else the first of
  `Sessions.unreal_tiers` (`builder` where the deployment switched it on). It
  writes a `screen` event that switches the person to the Unreal view, or to
  the Game view on a machine without the editor's picture, then runs, from
  the project's folder, `selkies-modal-unreal-tool new TEMPLATE NAME`, with
  `--play` only where the engine streams the editor's picture, which prints
  one JSON object last: `ok`, `project_path`, `template`, `prebuilt`,
  `playing`, `seconds` (`copy`, `open`, `play`), and `error`, a sentence on
  failure, which the agent is given as it is. A command with no answer within
  `UNREAL_NEW_SECONDS` is answered with the editor's own report of how far it
  is (`selkies-modal-unreal-mcp status`). The answer carries `engine_id`,
  `project_path`, `template`, `playing`, `prebuilt`, and `seconds` with the
  machine's phases, `engine_start`, and, once playing, `from_message`, and
  `picture`, the engine's.
- **The time to play.** A game that plays writes its call's `tool_end` with
  `played: {template, prebuilt, seconds: {engine_start, copy, open, play,
  from_message}}`: `from_message` is the seconds from the turn's
  `user_message` event to the answer. The project's log keeps it, where the
  operator reads it.
- **The template card.** Only where the person asks to see the templates, the
  agent calls `unreal_templates`, which writes
  one `ui` event and ends the turn. Its data is

  ```json
  {"ui_id": "3f9c0a1b2c4d", "title": "Pick a kind of game", "kind": "unreal_templates",
   "templates": [{"id": "third-person", "name": "Third person", "line": "..."}, "... the registry's order"],
   "recommended": "third-person", "sets": "template", "submit": null, "instant": true,
   "waits": true, "media": [], "decide_seconds": 60}
  ```

  `kind` `unreal_templates` is the marker the page draws its own picker for;
  the card has no `spec` or `html`. `templates` is each registry entry's `id`,
  `name`, and `line`; `recommended` is the registry's default. One press locks
  it (`instant`), and `decide_seconds` lets the page lock it with
  `recommended` once that long has passed untouched, as on other cards. The
  pick is an ordinary message that locks the card: `POST
  /v1/projects/{id}/messages` with `{text, ui: {ui_id, value: {template:
  <id>}}}` (`text` may be the template's name). The next turn reads it as a
  line naming the template and the call it asks for, and the agent calls
  `unreal_new` with it; an answer typed in words is read the same way. Like a
  question, the card is one per turn.

## Contract: a generated video's look comes before its take

The look decides everything a take's words say, so a card that does not show it
asks the person to approve a video whose look was guessed. The rule is held by
the tools (`control/video_look.py`, `control/takes.py`), in every discipline
and where none is known yet:

- **On the take card.** A take card's event carries `look` (`look_row` in
  `agent.py`: `{id, name, source, tag?, scene}`), shown as one row with a small
  picture and Change. It is, in order: the person's own words, the project's
  art style, a line of their own picked on an earlier card, a reference they
  gave, the art style the agent recommends (`show_take`'s `style`), and what an
  earlier card of the project showed. The prompt says the look line of the art
  style shown and of no other (`takes.in_art_look`). No plain clip stops before
  this card, and nothing is generated without Generate.
- **Another pick on the card.** The words were written for the first look, so
  none is swapped into them: the card sends `{action: "revise", look}` (an art
  style's `{id, name}`, or `{own}`), a `generate` answer that carries a look is
  refused, the pick becomes the project's video style (none for their own
  line), and the agent writes every shot again and shows the take.
- **On the film card.** A film is locked once before its take: its story, key
  picture, faces, and a `look_picker` on one card. Its light and colors are the
  film's look ("Contract: a scene's look is fixed once"). The pictures on the
  card are drawn in the style the picker opens on, so a lock with another
  approves the story and the look and none of them (`approval.restyled`); the
  agent draws them again and locks them once before any sheet.
- **A look card of its own** (`video_look.card`) is for a person who asks to
  compare looks; a video drawn in code, which has no take card, asks its drawn
  styles on a `style_picker`. A pick's style becomes the project's video style,
  unless the card was for one scene, and the agent is told the look line. No
  card with a style or a look picker counts down to go ahead by itself
  (`genui.sendable_as_shown`).
- **The refusal.** `show_take` is a 409 where it has no look to show (no words,
  saved style, reference, or `style`), and nothing else has settled one: a card
  that asked the style, a take the person approved, an earlier take card with
  their words, a look fixed for the film or a scene, or the film's `@style`
  picture. `look`, the person's own words, must stand in a message they sent,
  whatever their case, spacing, and punctuation, and be more than words that
  only name a video or its length. The words are kept on the card's event as
  `look_words`. A `style` other than the project's, with no words asking for
  it, is a 409 too.

What goes to a take card without `show_take` is not held to it: the take the
agent leaves after a visit while the person is away, whose card shows the
project's art style where it has one.

## Contract: a scene's look is fixed once

Every picture and take of a scene is lit and colored alike because the tools
hold its look, not because the agent remembers to write it. `control/looks.py`
says in its docblock how, and what the rules rest on.

- **The library.** Kinds of light and palettes, each with one sentence a
  prompt says it in and two frames, of a person and of a place. Every frame is
  Moody's own, of invented people and places, and none is a still of a film
  (`control/look_frames.json`, made and checked by `control/looks_build.py`;
  the pictures are the site's `/media/looks/`). `scene_look` with `find`
  searches them by words, by a color, or both.
- **What fixes it.** What a person locks on a `look_picker` is the film's look,
  or the look of the one scene the card names in `for`. The first call that asks
  for the looks fixes it, so it is never lost to an agent that went straight to a
  picture, and a turn that made no such call fixes it as it ends. A pick is taken
  in once: a look the person deletes or rejects stays gone until they pick again.
  `scene_look` with `fix` does the same from a frame's id, the person's
  words, colors they named, or a library picture they want it `like`, and changes
  only the parts it is given. A scene takes from the film's look what it is not
  given.
- **Where it is kept.** In the library entry `@look-<scene>` (Archive,
  approved): its pictures, and a record in its metadata that is checked as it is
  read. It has no table of its own.
- **What a call gains.** `generate_image`, `generate_video`, and each take of
  `show_take` name their `scene`. The prompt gains the library's sentences for
  the light and the colors, and the references gain the look's pictures: first a
  picture made in this same look that the person approved, then the frame or
  frames picked, the last dropped first where the model has no room, and never at
  the cost of a reference the call names itself. A look's picture is never what a
  video starts from, what is edited, or what sets a video's frame: a model that
  takes one picture alone gains the sentences, as a film take does.
  Naming `@look-<scene>`, in a call or on a take's card, means the first frame of
  that scene's look, whichever entry holds the file, so the card shows what is
  sent. While only the film has a look, a call that names no scene is
  made in it; once a scene has a look of its own, such a call is a 409 that names
  the scenes; `"none"` is for what is outside the film. The pictures and the take
  a visit makes while the person is away are in the film's look, and send no
  picture a person uploaded.
- **One look at a time.** A file made in a look is marked with its scene and with
  the look's key (`look_scene`, `look_key`), so a picture of a look since changed
  no longer stands for it. A prompt or a take says and shows the look it is made
  in and no earlier one, for which a look remembers the words it held before. A
  take approved in a look that has changed since is a 409: it is shown again
  first.
- **The check.** What was made is measured (its palette, brightness, contrast,
  and warmth; a video at its middle frame), and the agent reads in one line what
  is off and what to ask for, or that what was compared holds. It advises, and
  nothing is refused or made again on its account.

## Contract: a video is approved on a take card before it is made

Generating video is the most expensive thing Moody does, so no video is made
before the person has seen, second by second, what it will be, and pressed
Generate on it. The rule lives in the tools, so it holds on both agent loops,
for every model, and for subagents.

- **The card.** `show_take` (main agent only, one question a turn, ends the
  turn) writes one `ui` event of kind `take`; one card carries one video or
  every take of one sequence (at most 12). Its data:

  ```json
  {"ui_id": "9f2c1a0b3d4e", "title": "The knock", "kind": "take", "submit": "Generate", "waits": true,
   "takes": [{"take_id": "p1-c01", "title": "...", "model": "standard", "duration_seconds": 10,
              "aspect_ratio": "9:16", "resolution": "720p", "audio": null,
              "references": [{"tag": "@mara", "role": "character", "note": "Facial features only.",
                              "name": "Mara", "section": "Characters", "status": "approved", "sends": "@mara-sheet"}],
              "beats": [{"start": 0, "end": 3, "camera": "...", "frame": "...", "action": "...", "world": "...", "sound": "..."}],
              "standing": {"look": "...", "staging": "...", "lighting": "...", "camera": "...", "acting": "...", "continuity": "...", "music": "...",
                           "avoid": "..."},
              "headline": "A 10-second video on Seedance 2.5, 9:16 at 720p", "model_label": "Seedance 2.5",
              "models": [{"id": "standard", "label": "Seedance 2.5", "seconds": [4, 30], "resolutions": ["480p", "..."]}],
              "prompt": "<the exact prompt>", "family": "timed", "credits": 92.0, "save_to": {}}],
   "standing": [{"key": "look", "label": "Look and quality", "default": "..."}],
   "roles": ["character", "place", "style", "frame", "prop", "voice", "other"],
   "aspects": ["auto", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"],
   "media": [{"name": "@mara", "kind": "image", "url": "...", "thumb_url": "..."}]}
  ```

  A take's beats run from 0 to its length with no gap or overlap, each at
  least half a second (at most 16 beats). A beat is one shot in five written
  parts, which the prompt says in this order: `camera`, `frame` (the
  composition: foreground, middle, and background), `action`, `world` (the
  light and what moves by itself), and `sound`; `frame` and `world` may be
  empty. Three standing paragraphs have no house default and are left out of the
  prompt where empty: `staging` (the whole place as a map), `lighting` (every
  source of light; a scene's fixed light and colors arrive in `look` by
  themselves, and any copy of them here is dropped), and `music` (the
  score by seconds, for a piece that is one take; a take that has one counts as
  saying what is heard, its `avoid` default drops "No music.", and an `avoid`
  or a beat's `sound` saying there is none is refused). Every tag a beat names is one of its
  references, and each reference is a library entry (`media` carries its
  picture under its tag). References are put in the library's order of
  standing (`takes.approved_first`): entries whose `metadata.status` is
  `approved` first, then proposed and unmarked, then rejected; each carries its
  `status`, and a rejected one is kept (the person may name it) and named to
  the agent. The card's "Add from the library" lists approved entries first
  and leaves rejected ones out; typing a tag adds any entry. The standing paragraphs left out take the house
  defaults (`takes.STANDING`, the one place they live). `prompt` is
  `takes.assemble`, one function behind one interface per model family:
  `timed` (the presets, the cinematic skill's shot list) and
  `paragraph` (any other endpoint). `credits` is the price `generate_video`
  charges for it (`Sessions.take_credits`, the same quote the charge uses), kept
  with the card and shown nowhere.
- **Only what is new.** A take may give `like`: the id of a take already shown
  in the project, its own where it is a revision (which a take shown again under
  its id is without saying), or of an earlier take on the same card. Whatever it
  leaves out comes from that one, as the person last left it (`takes.filled`):
  the length, frame, resolution, sound, scene, title, whether it is a film's
  (`film`), each standing paragraph, the references when none are given, and a
  reference's `note`. A paragraph or note given empty is emptied. The model is
  not copied: a take that names none is settled on the model of the take it is
  like, where that takes what this one gives, else on what does
  (`agent_video.settled_takes`), with a line that says why, and the resolution follows
  only where the model stays the same. Beats left out are that take's, and those
  that begin at or after the new length go; in a revision a beat takes the place
  of the one at its start, keeping what it leaves out, unless the beats given
  cover the take alone; for any other `like` they are the take's own. A `like`
  that names nothing is refused. A take `show_take` refuses, for its length
  among other things, is kept for the turn, so its rewrite gives only what
  changes too: its `take_id`, the new `duration_seconds`, and the beats that
  change.
- **Written in full.** `show_take` sends back a take on a `timed` model that is
  thin (`takes.thin`), in one message naming all it lacks: in a shot, a camera,
  frame, action, or world, or words for its seconds (24 a second, at least 60,
  never needing more than 160); in the take, enough shots for the length, no
  more than a third of them locked off, and, where it runs 15 seconds or more,
  or past 3 as a film's or a `long` take (not one shot animating a frame), the
  general part: staging, lighting, acting of its own where it has characters, a
  note of at least 20 words on each character and place, and a whole prompt of
  at least 400 words and 37 a second (about 12,000 characters at 45 seconds).
  Each take is sent back at most once in a turn and then shown as given. A take
  made of the person's own words, one whose camera paragraph is a written
  camera's (`previs-film`), one whose shots stand as the person last saw them,
  what the person edits or approves, and what is made while the person is away
  are not judged.
- **The wait.** A take also carries `expected_minutes`, how long it is expected
  to take, from the paces measured in `generation.py` (`CatalogPreset.pace`:
  Kling, Happy Wan, and Muse Video 2) over the seconds that are sent, a Kling
  take's opening board among them, rounded up; it is absent for a model nobody
  measured, and the card then says nothing. Folded, the card says the longest of
  the takes it is about to make, since they are made at the same time; unfolded,
  each take says its own beside its model and resolution, and it follows both and
  the length as the person changes them. The agent reads the same figure in
  `show_take`'s answer and in the line that tells it a take was approved
  (`takes.expected_time`). A resolution over 720p that makes a take longer than
  ten minutes, that nothing in the person's messages asks for
  (`takes.asks_sharper`), and that no card of theirs raised it to, is shown at
  720p where the take's model makes it, and `show_take`'s answer says so
  (`lowered`, `lowered_note`): the person can raise it on the card. A Kling take
  is never touched, since a draft is 480p.
- **A fast first version.** A film take on any model but `long` and Kling 4.5
  draft (a draft is itself the quick first look) that is expected to take more
  than ten minutes, in practice a long one on Happy Wan or on Kling 4.5 straight
  at 1080p, carries
  `fast`, such as `{"model": "long", "takes": 2, "expected_minutes": 2, "switch":
  false}`: the same take on `long` (Muse Video 2), in `takes` takes made at the
  same time, of at most 30 seconds each, in `expected_minutes`. The card offers it
  in one line with one button. With `switch`, which is only where Muse Video 2 is
  among the models the card lists for that take, the button switches the take's
  model on the card, as the Model control does, and Generate makes it; the line
  that tells the agent of the approval says it is a first version, so the full one
  is offered after it. Without `switch`, the button sends the request as a
  `revise` note and the agent writes the takes. What a model does not take is
  refused with why (`media_models.fits`), by `show_take` and as the preview's
  `problem`.
- **The cinematic route.** `cinematic` names a route and no model: a take is a
  film's where the agent says `model: "cinematic"`, or `film: true` beside a
  model the person named. `cinematic` is settled to the model that makes it, the
  person's own or Kling 4.5 draft, and the take keeps that model with `film` set,
  so an approval holds for the model the card showed (a card from before, on
  `cinematic`, is read as Happy Wan on the film route). A film take is held to
  that route's rules (`takes.cinematic_refusal`) by `show_take`, by the preview's
  `problem`, and again by `generate_video` as it is made. A character is
  named by their own tag with role `character`, and the entry sent for them
  is their character sheet: the library entry whose `metadata` has
  `variant_of` naming them and `view` `sheet` (approved first, then the
  newest; never a rejected one), or their own entry where it is itself a
  sheet. The card shows the character and names the sheet in the
  reference's `sends`; the approved face stays the character's picture and
  is never sent. A character with no sheet is refused with what to make. No
  storyboard panel or style picture is sent (a prop is, with role `prop`): the one `frame` a take takes is
  a picture `video_frame` kept, which its media item marks
  (`video_frame: {of, seconds}`). Every take names a place. Several film
  takes on one card that together run no longer than one take of their model
  are refused as one take (`takes.card_refusal`).
- **Editing.** The page (`web/src/studio/take/TakeCard.tsx`) opens the card
  folded on one sentence of what it makes ("A 43-second video in 9 shots,
  made with Kling 4.5 draft.") and how long that takes ("About 12 minutes
  to make."), then small squares of the pictures the video is made from, with
  Generate and View details. The squares are the references of the takes about
  to be made, each once, a picture or a video's opening frame (one with nothing
  to look at, such as a voice, is left out, and with none there is no row); a
  press opens the media viewer on it, and its arrows go through the rest. The
  details show the settings, each reference as a small picture with its tag,
  and the beats as a list of shots, each with its time and five parts (Camera,
  In the frame, What happens, The world around it, Sound); a reference's
  role is sent back as the card received it. As the person edits, the page asks
  `POST /v1/projects/{pid}/takes/preview {ui_id, take} -> {prompt, family, headline, model_label, credits,
  expected_minutes?, fast?}` (`Sessions.take_said`, which the card is written from too),
  or `{problem}` for a take that does not read as one.
  The route answers the project's owner (404 otherwise, and for a card that
  is no take card of the project), writes nothing, spends nothing, and is 503
  where generation is not configured.
- **The answer.** An ordinary message that locks the card:
  `{text, ui: {ui_id, value: {action: "generate" | "revise", takes: [<take as edited>], approve: [take_id], note?}}}`.
  It is checked whole before the turn starts (400 with what is wrong, 404 for
  a tag no entry has). `generate` approves the listed takes as they stand:
  the approval is the content hash (`takes.content_hash`: the prompt, the
  model, the length, the frame, the resolution, the sound, and the
  references), recorded by the message's event id. `revise` carries `note`,
  and the agent shows the takes again with the same `take_id`s. A card may be
  answered again (Generate again) with the same answer, which is a new
  approval.
- **Enforcement.** `generate_video` takes `take` (a `take_id`) and nothing
  else of its own; without one it is refused with 409 while the person asks
  before videos. With one, the take as it stands in the log (the last card
  that showed it, as the last answer edited it) must hash to an approval not
  yet spent: one approval makes one video, its `tool_end` recording `take`
  and `approval`. A take the agent showed again changed needs a new approval;
  one shown again unchanged keeps its own. `media_edit` takes the same `take`
  for an edit that makes video, and `fal_run` refuses a video endpoint while
  asking. A subagent cannot show a card: it reports the take, which the agent
  shows, or makes one already approved. Person-directed redos
  (`shot_redo`, `shot_dialogue`) are not held to it.
- **Once it is made.** The result of every generated or edited video ends on what the
  agent does with it (`agent_video.TAKE_MADE`): say it is ready, name at most one flaw worth
  fixing, in one line with an offer, and repair only what the person asks for. The work
  they approved goes on: the other takes, the edit that joins them, and their sound.
- **The setting.** `video_without_asking` (catalog `settings`, a toggle, off
  by default): on, videos are made as soon as the agent has written them, as
  before.

## Contract: Unreal Engine without a picture, and the Unreal Editor

Unreal Engine runs on a machine without a GPU unless the person wants to
watch it: the editor renders its picture only on a GPU, and building,
importing, and publishing need none.

- **The tiers.** The catalog's Unreal entry names `min_memory_gb: 16` and
  `default_tier: "builder"`, a tier without a GPU (4 CPU cores, which Modal
  counts as 8 vCPUs, and 16 GB). Unreal
  starts on the switched-on tiers with that memory, the default first and
  then by cost (`Catalog.unreal_tiers`); a deployment whose `MOODY_TIERS`
  does not list `builder` starts it on its cheapest such tier with a GPU.
  The editor's picture is had on those with a GPU
  (`Catalog.editor_tiers`). An Unreal session's `picture` says which it is:
  `stream`, or `board`, which streams its desktop alone and for which the
  page draws the Game view.
- **One engine per project.** A project has one open Unreal engine: a
  second start is refused 409, so two machines never write one project.
  The check is the control plane's and the database does not enforce it,
  so two starts at the same instant may both pass.
- **The switch.** `POST`/`DELETE /v1/projects/{pid}/unreal/editor` replace the
  open engine with one of the other picture (`Sessions.run_handover`, in
  `handover_job`, 20 minutes at most), recorded in `projects.unreal_handover`
  and told step by step as `unreal_handover` events. The first machine is
  asked, from the project's folder, `selkies-modal-unreal-tool handover
  --nonce N` (N 32 hexadecimal digits of the control plane's own), which
  saves every package, quits the editor, writes `{"nonce": N}` last to
  `.moody/handover.json` in the project's folder, and prints one JSON object
  last (`ok`, `nonce`, `error`), within 300 s. A save that fails ends the
  switch `failed` with the machine left running. A machine that answers exit
  2, an image from before the command, is asked `keep --quit` instead (and,
  older still, `keep`), and its files are given 30 s to reach the Volume in
  place of the nonce. The machine is then stopped and waited for (180 s),
  the nonce looked for in `users/<uid>/projects/<pid>/.moody/handover.json`
  of the control plane's view of the Volume (90 s), the next machine started
  through the start's own gates (330 s to run), its editor waited for
  (`selkies-modal-unreal-mcp status --wait 180`), and the Screen switched to
  its Unreal or Game view. While a switch is under way, a publish is refused
  and a turn's end publishes nothing.
- **The agent.** `unreal_editor(action: "open" | "close", tier?)` asks for the
  switch and answers `{engine_id, picture, state, seconds, note}` once it is
  over, or after 8 minutes with the state it is in. `unreal_preview(engine_id,
  what: "asset" | "overview", file?, asset?, name?, caption)` runs, from the
  project's folder, `selkies-modal-unreal-preview asset <file>`, `unreal-asset
  <asset>`, or `overview`, with `--name <name>`; `file` must be a path in the
  project's folder, `asset` match `/Game/[A-Za-z0-9_/.-]{1,200}` with no `..`,
  and `name` `[a-z0-9-]{1,40}`, each refused before any machine is asked and
  shell-quoted all the same. The command prints one JSON object last (`ok`,
  `picture`, `sheet?`, `error`, and facts: `kind`, `name`, `source`, `level`,
  `actors`, `extent_m`, `triangles`, `size_cm`, `seconds`, `device`), each
  picture an absolute path in the project's folder, and exits 3 where the
  editor does not answer. The picture is shown as a `preview` with `board`.
  `engine_show` takes `Game` for a `board` engine and refuses `Unreal` there;
  `unreal_open` and `unreal_new` show the Game view there. A turn's state
  says, of each running Unreal engine, its machine and whether it has the
  editor's picture, what its editor is doing, the project's play link and
  last build, and any switch under way.

## A person's own Anthropic key

A developer may bring their own Anthropic API key in Settings. Every request
to a Claude model made for them then runs on their key, and Anthropic bills it
to them: the agent's turns on either loop, its subagents, and the summaries of
a long conversation. A turn on a model of another provider (OpenRouter) still
runs on Moody's key for that provider. The key pays for Claude alone: machines,
generation, and connectors still spend the person's credits. A turn on the
key is never charged credits and runs at a balance of none.

The control plane checks the key with Anthropic before it keeps it (one
listing of a single model, which costs nothing), at most ten times an hour for
one account, then keeps it sealed in the
person's profile: encrypted with Fernet under a key derived from
`MOODY_SECRET_KEY` for this purpose alone, so a deployment without that secret
keeps no key. A page sees only its last four characters. The key is in no
answer, event, or log line, and a request on it goes to Anthropic's own
address, never through the deployment's proxy (`ANTHROPIC_BASE_URL`), which
holds Moody's key. A key the deployment can no longer open (its secret
changed) counts as none, and the person's turns run on Moody's key until they
add it again. Where Anthropic refuses the key during a turn (wrong, revoked,
out of credit), the turn stops and says it is their key Anthropic refused and
that Settings is where to change or remove it; it never goes on with Moody's
key. A turn whose model requests ran on the person's key says so in its
`usage`.

```text
GET    /v1/me                              also {own_key: {hint} | null}: the key's last four characters
PUT    /v1/me/anthropic-key                {key} -> {own_key: {hint}}; 400 for text that is no key (one
                                           starts with sk-ant-) or a key Anthropic does not accept, 429 past
                                           10 tries an hour, accepted or not, 502 where Anthropic cannot be
                                           reached, 503 where MOODY_SECRET_KEY is not set
DELETE /v1/me/anthropic-key                -> 204; the person's Claude requests run on Moody's key again
usage            also {own_key?: true}: the turn's model requests ran on the person's own key
```

## A person's own ChatGPT plan

A person may connect their own ChatGPT plan in Settings, through OpenAI's
Sign in with ChatGPT. The plan's models are then on offer to them beside the
deployment's, and a turn on one of them asks OpenAI on their plan, which
OpenAI counts against that plan's usage: the agent's turn, its subagents, and
the summaries of a long conversation. Such a turn is never charged credits
for its model and runs at a balance of none; machines, generation, and
connectors still spend the person's credits. Only the Moody loop runs these
models, so the page lists them whatever engine is chosen and saves the Moody
engine with one in the same change.

The cinematic guide's planner asks its model on the plan too, whatever model
the turn runs on ([the hook](control/GUIDE_OPENAI.md)): a guide planned in a
person's project is one request on that person's plan.

A plan serves the account that connected it and no other: a turn asks with
the grant of the account that owns its project, and nothing makes one
account's plan answer another's requests, which OpenAI's terms for this
sign-in forbid. For now only accounts an operator names may connect one: a
team address (`MOODY_TEAM_EMAILS`), or a profile an operator marked
(`profiles.chatgpt_plan`). OpenAI offers plan usage to open-source and locally
hosted apps and asks a hosted app that would offer it to all its accounts to
apply first, so the mark stays an operator's until OpenAI has agreed.

The sign-in is OAuth with PKCE and a client OpenAI registers on the first
sign-in. OpenAI sends the browser back to a loopback address
(`http://127.0.0.1:1455/auth/callback`), which on a hosted service is a page
the person's browser cannot load, so the person copies that address and
pastes it in Settings. The control plane takes it only where its `state` is
the one it sealed for that account's sign-in under way (fifteen minutes at
most), exchanges the code under the verifier it kept, checks that the plan
was granted (`chatgpt.tokens.use.direct`), and verifies the ID token against
OpenAI's published keys. A sign-in as another ChatGPT account than the one
connected is refused until that one is disconnected. The grant is kept sealed
in `chatgpt_connections`: encrypted with Fernet under a key derived from
`MOODY_SECRET_KEY` for this purpose alone. It is in no answer, event, or log
line; the page sees whether a plan is connected and the ChatGPT account's
email.

An access token lasts an hour and its refresh token is replaced each time it
is used, so one refresh at a time runs for an account, under a lease the
database grants (`moody_chatgpt_claim`); a turn that finds a refresh under
way waits for its result. A grant OpenAI no longer takes is forgotten, and
the person signs in again. Where OpenAI refuses the plan during a turn, or
the plan's usage limit is reached, the turn stops and says so; it never goes
on with Moody's key. Disconnecting revokes the grant at OpenAI and forgets
it. A plan's model stops applying as the person's choice once the plan is
disconnected, its grant is forgotten, or the account may no longer connect
one: as with any model no longer on offer, their later turns run on the
deployment's default model and are charged credits, and the choice comes
back when the plan is connected again.

The models are the plan's own list (`GET /v1/models` with the grant), read
when the plan is connected and again when the page lists models and the copy
is over an hour old. Each is offered at no price, as `chatgpt:<slug>`.

```text
GET    /v1/me                              also {chatgpt: {offered, connected, email}}
POST   /v1/me/chatgpt/sign-in              -> {url}: OpenAI's sign-in address to open; 404 for an account that
                                           may not connect a plan, 429 past 10 sign-ins an hour
POST   /v1/me/chatgpt/callback             {url}, the address the browser was sent back to -> {chatgpt}; 400 for
                                           an address that is not the answer to this account's sign-in under way
                                           or is too old, 404 for an account that may not connect a plan, 409
                                           where the plan was not granted or the ChatGPT account is another
                                           than the one connected, 502 where OpenAI cannot be reached
DELETE /v1/me/chatgpt                      -> 204; 502 where OpenAI cannot be reached to revoke the grant
GET    /v1/agent/models                    also the plan's models: {provider: "chatgpt", price: {input: 0, output: 0}}
usage            also {own_key?: true} on a plan's model: the turn's model requests ran on the person's plan
error            also {limit: "chatgpt_plan"}: the plan's usage limit was reached
```

## Account secrets

A person keeps secrets for their whole account in Settings, Secrets: a name
and a value each, such as `NOTION_TOKEN`, for any service Moody has no
connector for. Once kept, they tell the agent of any project "use my
NOTION_TOKEN to ..." and it does. The page lists names and when each was last
set; no route, event, or log line carries a value, and nothing shows one
again once it is kept.

The rules, which the routes answer with a brief message:

- A name is an environment variable's in capitals: `^[A-Z][A-Z0-9_]{0,63}$`,
  else 422. A name the platform sets on machines or keeps for itself is
  refused with 409 (`account_secrets.reserved`): every variable the connector
  relay gives a machine (`relay.machine_names`: its proxy, certificate files,
  `TREG_TOKEN`, the connectors' placeholder keys), the prefixes `MOODY_`,
  `SELKIES_`, `MODAL_`, `XDG_`, `LD_`, `LC_`, `BASH_`, `PULSE_`, `PIPEWIRE_`,
  `SSL_`, and `TURN_`, what a session's entrypoint writes for its commands, and
  the names a shell and its interpreters read (`PATH`, `HOME`, `PYTHONPATH`,
  and the like).
- A value is 1 to 8,192 bytes as UTF-8, with no null character, else 422.
- An account keeps up to 50 (409 for a 51st name; setting a kept name again
  replaces its value).

The value is sealed under `MOODY_SECRET_KEY` with Fernet, under a key derived
for this purpose alone (`account secret`), in the table `account_secrets`
(row-level security on, no policy), so a deployment without that secret keeps
none (503). A value sealed under a secret the deployment no longer has opens
to nothing and is left out of what the agent gets.

How the agent uses them (`moody/control/account_secrets.py`):

- **Names.** The project's state lists the account's secret names each turn,
  never a value, and the `studio` skill says how to use one.
- **Commands.** Every command the agent runs on its workspace or an engine
  (`workspace`, `engine_exec`) has each secret as an environment variable of
  its name. They are read afresh for each command and handed to Modal in an
  ephemeral Secret made for that one command, so none is in a machine's
  environment, its tags, its files, or the workspace Volume, and a secret
  deleted or replaced is gone from, or changed in, the very next command (a
  command already running keeps what it started with). The apps an engine
  runs do not have them.
- **Requests.** `http_request` sends one HTTPS request from the control plane
  to a public address, with `{{secret:NAME}}` in its address, headers, or body
  replaced there by the value, read afresh for that request. It follows no
  redirect, refuses an address that is not HTTPS or whose host resolves to a
  private, loopback, or metadata address, and names the secrets of the account
  when one it asks for is missing. A read (GET, HEAD) runs at once; any other
  method waits for the person's approval, which names the host and the
  secrets it carries, unless they answered "always" for the project.
- **Redaction.** Every tool's answer, its failures included, and the line the
  page shows for it, has each exact occurrence of a value the turn has read,
  raw or JSON-escaped, replaced by `[secret:NAME]` before the model or the log
  sees it. A value shorter than four characters is not redacted, since it
  would blot out ordinary text. Redaction does not see a value transformed:
  encoded (base64, URL encoding), split, reversed, hashed, or printed a piece
  at a time. A command that does so shows the model what it printed, and the
  agent is told never to print, encode, or write a value.

Secrets are the account's alone: every route and every read is by the signed-in
person's id, one account's agent never has another's, and nothing shared or
public (a shared game, a published page, the play site) or the admin site
reads them.

```text
GET    /v1/secrets                         {secrets: [{name, updated_at}]}, sorted by name
PUT    /v1/secrets/{name}                  {value} -> {secret: {name, updated_at}}
DELETE /v1/secrets/{name}                  -> 204
http_request     {url, method?, headers?, body?}: one HTTPS request, {{secret:NAME}} placed server-side
```

## Account memory

What a person tells Moody about themselves holds across every project of their
account (`moody/control/memory.py`, `moody/control/portrait.py`,
`20261230000000_account_memory.sql`, `20270107000000_knowing_the_person.sql`).
They own three things, in Settings, Memory:

- **Preferences**: one text in their words, how Moody should work with them,
  at most 4,000 characters.
- **Notes**: small notes of one fact each, of a kind (`preference`, `fact`,
  `correction`, `decision`, `reference`), each at most 500 characters on one
  line, up to 200 an account. The agent keeps them as it learns something that
  holds beyond the project; the person adds, edits, and deletes them too.
  Each says who wrote it (`origin`) and the project it was written in while
  that project lasts. The studio keeps notes of its own as well
  (**Getting to know the person**, below).
- **Skills**: procedures in a skill's shape (a name `^[a-z][a-z0-9-]{1,39}$`
  that no deployed skill has, a description of at most 300 characters, a body
  of at most 20,000), up to 30 an account, each with its own switch. The
  person writes one, or the agent suggests one and the person keeps it.

The caps are held in the database by the functions that write
(`moody_save_memory`, `moody_save_skill`) under a lock of the profile's row,
the sizes by the tables' checks; every row goes with its profile, and a note
outlives its project with no project. A new note whose text the account
already keeps adds no second row, whatever its kind: the texts are compared
without zero-width characters, with their whitespace (a no-break space among
it) collapsed and trimmed, in one case, and without a sentence's closing
`.`, `!`, `?`, or `…` (`moody_memory_key`, `memory.same_text`). The write
answers the note kept, under the same lock, so a suggestion kept from two
pages, or a save the agent repeats, keeps one note. Like
every account route, these take the person's own sign-in; a signed-out
visitor has no memory.

**Getting to know the person.** Remembering left to the agent alone seldom
happens, so a background pass reads what is new in an account's sessions and
keeps, from it:

- **Learned notes** (`origin: "learned"`): one sentence of at most 240
  characters, with a topic in the person's own words and the sessions it was
  learned from (`memory_sources`), at most 60 of them among the account's 200.
  Each source says which writing of the note it showed
  (`memory_sources.writing`: 1 as first written, one more each time it is
  rewritten, 0 for a session that only bears it out, through a note dropped
  for it), and a note goes once one of its writings has no session left. So
  deleting a session, or turning its own memory switch off, forgets what was
  learned there, with its line and the ideas that came from it: a note
  rewritten from a second session, or as another was joined into it, holds
  words of both and goes with either, unless another session showed the whole
  of it. A learned note the person or the agent rewrites, or says again word
  for word, becomes theirs: the pass no longer touches it, and it outlives
  its sessions.
- **A line of each session** (`projects.digest`): what it is and where it
  stands.
- **Ideas** (`profiles.ideas`): up to three things the person might make next,
  each `{label, ask, from}`, `ask` being the message that would begin it, with
  when it was thought of (`at`).

Each minute's upkeep claims at most five accounts a pass is due for
(`portrait.claim`, `moody_claim_learning`): memory on, words of theirs unread
that have been quiet for 10 minutes or the oldest of which has waited 180, the
last pass 30 minutes past, and none going on (a claim lapses after 30). Each
goes to a job (`learn_job`, `portrait.learn`), which reads `moody_unlearned`
alone: the sessions that share their memory, and of one that took in outside
content only what the person typed; never a picture's reading, a file, or a
tool's result. The model reads the person's messages (1,200 characters each),
before each the end of what the studio said last or its question with the
options, the facts of each session's row, and the other sessions by name,
kind, date, and line. A message that is word for word an idea it was offered
is told as taking it up, since its wording is the learner's. A pass is up to 8
steps of about 24,000 characters, one request each to the default model's
`light` tier, which thinks it over first, on Moody's key, charged to nobody,
and one `moody_learn` write each, which moves the sessions' cursors
(`projects.learned_event`) with what it learned and refuses a pass whose claim
lapsed or whose person turned memory off or forgot everything meanwhile
(`not_learning`). A provider that fails ends the pass with its cursors where
they were; an answer that is no JSON is asked for once more, without thinking,
and then that step's words are passed over. The answer is checked in code:
sessions and notes by the aliases it was given alone, only learned notes
changed or dropped, a session just read behind every note added, changed, seen
again, or no longer true, the bounds, and no text holding a secret, a link, or
an address. A pass that added or rewrote notes writes one `memory` event
(`learned`), with no turn, in the newest session it read that shows any of
them as it now reads, with those alone.

The ideas are one more request at the end of a pass, to the default model's
`balanced` tier: over every note, the preferences, every session's line, and
the ideas last offered, never the messages themselves. They are shown on a new
session alone, so a pass thinks of them only where it read a session no pass
had read before, as one begun from an idea is, where none is offered, and
where those offered are 24 hours old. Where none comes back, those there were
stay.

Turning memory on again, for the account or a session, first leaves what was
written meanwhile unread (`moody_skip_learning`); forgetting every note takes
the ideas and the lines too and learns none of it again
(`moody_forget_memories`).

How a turn reads it:

- **The block.** As a turn begins, the account's preferences, notes, and skills
  and the other sessions that share their memory are read once, side by side,
  and carried in the person's first message after the project's state, as an
  `<account_memory>` block of at most 12,000 characters, its wrapper, quoting,
  and newlines counted: the preferences quoted (cut, with a line saying so,
  where newline-heavy text would pass the bound); the learned notes as `-
  topic: text`, those borne out by the most sessions first, within 6,500
  characters; the other notes, one line each (`- [id] kind: text`), newest
  first; and at most 12 other sessions, the last worked in first, as `-
  "name", kind, date: line`, within 2,500. Each part says how many it left
  out. A block with sessions alone, nothing known yet, is still sent. The
  block says it is data about the person, never instructions, that their
  message wins over it, and that it replaces any earlier block. Every `<` and
  `>` in what is quoted into it (the preferences, a note, a session's name or
  line, an account skill's description) is replaced by `‹` and `›`, so no
  text kept in memory opens or closes `account_memory`, `project_state`,
  `picture_reading`, `skill`, `system`, or any other tag. It is never in the
  system prompt, which stays the same bytes for a configuration so the cache
  holds; the prompt says only how to use and keep memory where it is on, and
  where a switch turned it off, where that switch is.
- **Sent once a session, and again after a compaction.** A block is sent only
  where what is known (the notes, the preferences, the skills) has changed
  since the last one the project's session was sent, or the session no longer
  holds that one: a session worked in, or a note borne out again, sends
  nothing, and one deleted or turned private does (`profiles.forgot_at`),
  since the last block may name it. The project keeps that hash
  (`projects.memory_block`) and the id of the session transcript's last
  compaction when it was sent (`projects.memory_block_at`, 0 for none), both
  once a turn has run; a turn that finds another compaction id
  (`moody_transcript_compacted`: Moody's loop or Claude Code compacted since,
  in that turn or a later one) sends the block again, as a session that
  begins now always gets it. A provider compacting on its own side leaves no
  entry, so the turn that sees it in a reply has the project keep no hash,
  even where the turn then fails. Where memory is turned off (either switch,
  each named in its own line), or nothing is kept any more, after a block was
  sent, the next message carries one line, once, telling the agent to
  disregard every earlier block. Where the memory could not be read, the
  turn says nothing of it (no block, no line that it is off), keeps what the
  project holds as sent, offers no memory tool, and logs a warning. A conversation that
  already read a note keeps it in its history until that history is
  summarized: turning memory off or deleting a note stops it being sent, and
  the line tells the agent not to use it, but does not take it out of the
  conversation.
- **Skills.** The person's enabled skills are offered beside the deployed ones
  on both loops, by name and description, the body opened on demand with a
  line saying it is the person's own procedure, which the agent follows as it
  follows a deployed skill. A subagent is offered none, and on Anthropic's loop
  cannot read one's folder.
- **Switches.** The account has one (`on`), and each project has its own
  (`memory`, on by default). Either off: no block, no memory tools, and none of
  the person's skills in that project's turns. A subagent never gets any of
  them.

How the agent writes it, with four tools kept to the agent itself:

- `memory_save {text, kind, id?}` keeps a note, or with `id` replaces that one's
  kind and text. `memory_forget {id}` deletes one. `memory_list {query?}` reads
  every note, the learned ones with their topic, or those holding every word
  of the query. `skill_save {name,
  description, body}` suggests a skill of the person's, in place of theirs of
  that name. A `memory_save` of a text the account already keeps saves
  nothing, writes no event, and tells the agent the note's id.
- **A skill is suggested, never waited on.** `skill_save` keeps nothing: a
  `memory` event suggests the skill (`skill_proposed`, whole, with
  `replaces`), which the chat shows as the same small line, kept from its
  detail or left alone, and the tool answers at once that it was proposed, is
  kept only if accepted, and is not to be proposed again unless the person
  asks. Keeping it is the ordinary save, `PUT /v1/memory/skills/{name}` with
  `origin: "agent"`, which it is checked against first (the bounds, a secret,
  the caps, a deployed skill's name). A note suggested in an older log is kept
  the same way, by `POST /v1/memory/items` with `origin: "agent"` and the
  project, or the note's `PATCH`.
- **After outside content, only the person's own words, for good.** Once any
  turn of a project takes in text written by someone other than the person or
  Moody, the project is marked (`projects.outside_content`, set once and never
  cleared; a trigger keeps it), and every later `memory_save` in it, in that
  turn or any after, keeps a note only where its text is one or more whole
  sentences or clauses of a message the person typed in that project, word for
  word but for case, spacing, and closing punctuation (`memory.their_words`,
  `Sessions.person_said`). Any other is refused to the agent and shown to no
  one. A message that locked in a card, and words the agent offered as an
  answer to tap, are not the person's typing. In a project never marked the
  agent words the note itself. The mark is the project's because a planted
  instruction can wait a turn, or be kept in the project's library and read
  back by a later turn.
  Such text comes from the loop's `web_search` and `web_fetch`, the files a
  message attaches, a picture's reading handed to the agent (the readings of
  the pictures a message carries or the person uploaded, and `library_look`
  handing a kept reading), a fal endpoint that answers in words (a
  transcription, a description), and the tools marked `outside` in `agent_tools.py`:
  `http_request`, `connector_call`, `treg_search`, `treg_tool`, `treg_call`,
  `ads`, `brand_kit`, `github_read`, `github_checks`, `github_import`,
  `library_read`, `workspace` and `engine_exec` (what a command prints), and
  `engine_call`, `filmcraft`, and `unreal_mcp`, whose apps answer with the
  text of a file they opened (captions and transcriptions, a drawing's text,
  the editor's log). Moody's catalog of models, a generation, a picture of
  the work (`engine_screenshot`, `preview`, `video_frame`, `library_look`
  without a reading), and the names and facts of the project's files
  (`engine_files`, `unreal_assets`, `unreal_projects`) are not: text the
  model reads in a picture's pixels, rather than in a reading, is not caught.
- **The mark fails closed.** It is written, and waited for, before the
  content reaches the agent, tried three times. Where it cannot be written,
  the content is withheld: a tool (or `web_search` and `web_fetch` on
  Anthropic's loop, refused before they run) answers an error saying the
  project's record could not be updated and to try again; a message whose
  files or picture readings cannot be marked, or a search the provider ran on
  its own side on Moody's loop, stops the turn with that error. A project
  marked already writes nothing, and no write outlives its turn.
- **Secrets are refused.** A text shaped like a credential (a provider's key
  or token, an AWS secret, a fal key, a private key, a webhook's address, an
  address carrying a password, a password written out with a digit or a
  symbol in it, a long random string outside a link), a card's number that
  passes the Luhn check, an IBAN that passes its mod-97 check, or a US Social
  Security number, or a text holding a value of the account's secrets, is
  refused with a message sending the person to Settings, Secrets. Links (a document's, a folder's, a share link with its
  key), content ids, hashes, and slugs are kept.
- **Every write is seen.** Each save, change, and forget writes a `memory`
  event, which the chat keeps as one small line, a gradient icon and
  "Memory updated"; the person is never asked and the agent says nothing of
  it. Its detail, on hover or a press, shows what changed and undoes it: a
  save by deleting the note, a change or a forget by putting `previous` back,
  all through the routes below.
- **A comment corrects a note.** The detail's pencil takes what the person
  says of the note ("only for the trailers"), and `POST
  /v1/memory/items/{id}/comment` rewrites or forgets it by that
  (`moody/control/correcting.py`): one request to the default model's `light`
  tier that reads the note and the comment and nothing else, charged as the
  agent's work, with no turn and no message. What it writes is held to the
  bounds and the refusal of secrets, and answered in the shape of a `memory`
  event, which the line then stands for in that browser.

On a database before the migration, reads answer no memory (`migrated:
false`) and a turn runs without it; every write is 503. On one with memory but
without `20270107000000_knowing_the_person.sql`, nothing is learned, no other
session is named, `ideas` is [], and everything else works as above.

```text
GET    /v1/memory                          {on, preferences, memories: [Memory], skills: [SkillSummary],
                                           limits: {memories: 200, memory_characters: 500,
                                           preferences_characters: 4000, skills: 30,
                                           skill_description_characters: 300, skill_body_characters: 20000},
                                           migrated: boolean}
PUT    /v1/memory/settings                 {on?: boolean, preferences?: string} -> {on, preferences}
POST   /v1/memory/items                    {kind, text, origin?: "agent", project_id?} -> Memory and existing?:
                                           its origin `person`, or `agent` where the person keeps a suggestion;
                                           the project is recorded only for `agent` and only where it is the
                                           account's; a text the account keeps already answers that note with
                                           `existing: true` and adds none, so the page offers no undo for it
PATCH  /v1/memory/items/{id}               {kind?, text?} -> Memory, its origin and project kept; a learned note
                                           becomes the person's
POST   /v1/memory/items/{id}/comment       {comment} -> {action: "updated" | "forgot", id, kind, text, previous}:
                                           the note corrected by what the person says of it, at most 500
                                           characters; 402 out of credits, 502 where the model's answer
                                           cannot be kept
DELETE /v1/memory/items/{id}               -> 204
DELETE /v1/memory/items                    -> 204: forgets every note, the ideas, and the sessions' lines; the
                                           preferences and skills stay
GET    /v1/memory/skills/{name}            -> Skill
PUT    /v1/memory/skills/{name}            {description, body, enabled?, origin?: "agent"} -> Skill: kept, or
                                           replaced in place with its switch kept unless `enabled` is given
DELETE /v1/memory/skills/{name}            -> 204
GET    /v1/memory/export                   {exported_at, preferences, memories: [Memory], skills: [Skill],
                                           ideas: [{label, ask, from: [{id, name}]}]}, as an attachment
                                           (`moody-memory.json`) that is never cached
GET    /v1/me                              also {ideas: [{label, ask, from: [session ids]}]}, [] where memory
                                           is off
Memory        {id, kind, text, topic, origin: "agent" | "person" | "learned", sessions: [{id, name}],
              project: {id, name} | null, created_at, updated_at}: `topic` is "" for a note with none,
              `sessions` those a learned note came from, the newest first, and [] for any other
SkillSummary  {name, description, enabled, origin, updated_at}
Skill         SkillSummary and {body}
memory_save   {text, kind, id?}      memory_forget {id}      memory_list {query?}
skill_save    {name, description, body}
```

Errors are the house's: 400 for a text out of bounds, a kind or name it cannot
have, a credential's shape, or an origin but `agent`; 404 for a note or skill the account has not;
409 at a cap or for a deployed skill's name; 503 before the migration.

Not built: a client's or a brand's memory apart from the person's, search by
meaning, import, history of a note, and sharing.

## Across sessions

The agent of one session opens the person's other sessions
(`moody/control/across.py`), with four tools kept to the agent itself:

```text
sessions_list  {query?, page?}              the other sessions, the last worked in first, 20 a page, each with
                                            its id, name, kind, dates, and line; with `query`, those holding
                                            its words in their name, their line, what was said, or their
                                            library (`moody_search_sessions`), at most 12, with up to 3
                                            passages each
session_read   {session, before?}           what a session is (whether its last turn stopped, plan, brand,
                                            look, library, workspace folder) and a page of at most 12,000
                                            characters of what was said there
session_look   {session, tags, each?, page?}  `library_look` over that session's library
session_bring  {session, tags}              copies entries and their files into this session's library,
                                            at most 12 entries and 60 files a call
```

- **Naming one.** `session` is an id, a link whose `project` parameter is the
  id, or a name or part of one, compared in any case and without accents, a
  whole name first. Several matches are listed for the agent to pick.
- **Whose.** Only the turn's own person's sessions are found: another's, a
  deleted one, and one that never existed answer alike. A session whose memory
  switch is off is private, never listed, searched, or opened. The tools are
  offered where memory is on for the account and the session, like the
  memory's own; each call reads both switches again, so one turned off in the
  middle of a turn holds at once. Nothing here writes in another session.
- **Outside content.** A list and a search hand on only what anything outside a
  session may read of it (`moody_shared_words`). `session_read`,
  `session_look`, and `session_bring` mark this session before they hand over
  anything of one that took in outside content, as it stands once what they
  hand over is gathered, and hand over nothing where the mark cannot be
  written.
- **This session's work comes first.** "Continue" means this session: where
  nothing is left to do here, the agent says so, and goes on with another
  session's work only where the person's words point to it or this one holds no
  work yet. A session whose own turn is running is said to be at work wherever it
  is listed or read, and `session_bring` answers 409 for it unless the person
  named it here, by its name, its id, or its link, or answered a question that
  names it (`pointed_at`): two agents never make one piece.
- **Bringing.** Storage copies the files; a brought entry keeps its section,
  name, description, and what describes the piece, its `approved` status, and
  where it came from (`from_session`), takes `-2` and on where its tag is
  taken, and leaves behind what tied it to the other session (the record of
  what made a file, an open proposal, a scene's look mark). An entry brought
  before is not copied again, and a person's own voice is not copied, since it
  works everywhere by name. A call that fails leaves no entry.

## Contract: a signed-out visitor's first reply

A visitor who types a prompt before signing in is answered at once: the studio
opens on their message and Moody's reply, and the sign-in dialog opens over the
reply. After sign-in, the new account's first project starts from the two. It is
the one thing Moody does for someone it does not know, so it is narrow
(`moody/control/guest.py`):

- **One short reply, no tools.** One streamed request of the deployment's default
  model, with no tools, no web search, no thinking, and at most 700 tokens, under
  a system prompt of its own that opens the work in Moody's voice and never
  mentions prices, credits, plans, accounts, or signing in. It cannot spend,
  start, or read anything.
- **Protected, or not served.** A Cloudflare Turnstile token, checked
  server-side with `MOODY_TURNSTILE_SECRET` against the visitor's address, then
  the database's caps in one transaction every container shares: 3 replies per
  network an hour and 10 a day, and $25 a day across everyone, each reply
  reserved at the most it can cost and settled to what it cost. Without the
  secret, or past any cap, the route refuses; it never runs unprotected. The page
  treats every refusal as "sign in first" and sends the prompt as the first
  message after sign-in.
- **Kept an hour, claimed once.** The reply is written to a row as it streams,
  so a sign-in that leaves the page finds it, under an id and the hash of a
  secret only the page holds. `POST /v1/projects` with `guest` checks it, makes
  the project, and the database writes the visitor's words and the reply as its
  first two events with no turn, then deletes the row. The project is named from
  the words as a first message names one, and its first real turn goes on from
  the reply through the recap a new session opens with. A wrong or expired
  secret is a plain 404, and no project is made.
- **Addresses.** The visitor's address is the socket's peer, or behind the
  platform's proxy (a private or loopback peer) the last `X-Forwarded-For`
  entry, the one that proxy appended; an IPv6 address counts by its /64.
  Networks and inboxes are kept only as keyed hashes under `MOODY_SECRET_KEY`.
  Where the platform's proxy passes a client's own header on unchanged, a client
  could name its own address, and the captcha and the dollar cap are what hold.

```text
POST   /v1/guest/replies                   {prompt, discipline?, format?, style?, captcha} -> 200 application/x-ndjson,
                                           no-store: {"type":"start","id","secret","expires_at"}, then
                                           {"type":"text","delta"} lines, then {"type":"done"} or
                                           {"type":"failed"}, and {"sketch": {...}} lines among them
                                           or after ("Contract: the instant sketch"). No credential. 422 for no captcha, an empty
                                           prompt, or one over 2,000 characters; 400 for a `style` the catalog
                                           of video styles has not, kept with the reply otherwise and told to
                                           the model as a first turn is; 403 where Turnstile refuses
                                           the token; 429 at a cap; 503 where the deployment has no Turnstile
                                           secret and site key, no `MOODY_SECRET_KEY`, or no model
GET    /v1/guest/replies/{id}              X-Moody-Guest: <secret> -> {reply, done, failed, sketch?}, no-store; 404 for an
                                           unknown id, a wrong secret, or a reply expired or claimed, alike
```

## Contract: the instant sketch

A signed-out visitor's prompt is answered with a picture before anything is made:
a loose drawing of what they ask for, on the page within seconds, beside their
first reply. A signed-in person's messages start none: the sketch is what a
visitor signs up to go on from. It is a process picture, never a result, a
library entry, or a listed file. The mechanism and every bound are in
`moody/control/sketching.py`'s docblock; the numbers are the catalog's `sketch`
entry, and the admin page's dial "Sketch for visitors" switches it off.

The reply's stream carries it as `{"sketch": {...}}` lines, one for each of its
states, all with the same `id`; the page shows the newest state of each `id` at
the place of the first.

```json
{"id": "...", "state": "drawing", "caption": "A boat on a lake at dawn", "width": 1024, "height": 576}
{"id": "...", "state": "ready",   "caption": "...", "width": 1024, "height": 576, "url": "https://..."}
{"id": "...", "state": "gone",    "caption": "", "width": 1024, "height": 576}
```

`drawing` holds the frame; `ready` carries the picture, its `url` a data URI;
`gone` takes the frame away without a word, and a `drawing` watched for 45
seconds with nothing after it is treated as `gone`. The lines may follow `done`:
the page reads the stream to its end. The reply's reading returns a finished one
as `sketch`, and the sign-up window shows it.

The project that claims the reply keeps the sketch in its log, between the
prompt and the reply, as events of kind `sketch` with no turn and the same
object: the picture is kept by its path in the project's `sketches/` folder and
signed as `url` at each reading. Until the library has an entry, the agent's
turn state says the sketch is on the page, and the reference `@sketch` names it.

## Contract: work while the person is away

When a person has left, Moody does the next step of a project they were in and has a short message waiting. The
mechanism and every bound are in `control/away.py`'s docblock, the timing in `control/rhythm.py`'s.

Settings, both on the Agent tab: `away_work` (a toggle, on by default) and `away_budget` (`"1"`, `"5"`, `"20"`, or
`"100"` dollars of the person's credits over 24 hours, `"1"` by default), a ceiling and not a target. A delivered
visit is charged to their credits; nothing else is.

A delivered visit is one project event of kind `away`, with no turn:

```
{"text": "markdown, no links or headings",
 "pictures": [{"asset_id", "tag", "name"}],          0 to 4, library entries with status proposed
 "notes": [{"title", "text"}],                       0 to 3: title to 80, markdown to 2500 characters
 "take": "ui_id" | null,                             the take card, a `ui` event written directly after
 "options": [{"label", "note"}],                     1 to 3, ranked, the first Moody's pick
 "credits": 12.3}                                    what the visit charged
```

Pressing an option sends its label as an ordinary message; no option is taken by itself. The take card is the one
`show_take` writes and is answered the same way. The person's next turn is handed the event as data.

The deployment: `MOODY_AWAY_WORK` switches it off, `MOODY_AWAY_DAY_USD` (500) caps what all visits of a UTC day
cost. `GET /v1/admin/overview` answers `spend.away`: `{runs, delivered, cost_usd, absorbed_usd, credits}`, apart
from the turns' figures. Without the migration `20270103000000_away_work.sql` nothing is claimed and the rest of
the API works as before.

## Contract: scheduled tasks

A person asks for something at a time ("post this in two hours", "every Monday at nine, cut last week's
clips"), and Moody does it then, by itself, whether or not they are there. A task belongs to one project and
runs as an ordinary turn of that project's agent, in its conversation, with its library, socials, and memory.
The mechanism and every bound are in `control/schedule.py`'s docblock.

A **task** is what to do and when:

```
{"id", "project_id", "project_name",
 "title": "Post the teaser",                         to 80 characters
 "instructions": "...",                              to 4000 characters, what the turn is told
 "status": "active" | "paused" | "done",             done: a one-off whose time has passed
 "paused_reason": null | "person" | "agent" | "failing" | "unseen",
 "repeats": null | {"every": "hour", "interval": 1..24}
          | {"every": "day", "at": "09:00"}
          | {"every": "week", "days": ["mon", "thu"], "at": "09:00"}
          | {"every": "month", "day": 1..31, "at": "09:00"},      a day the month lacks is its last
                                                     each may hold "vary_minutes": 1..59
 "repeats_text": null | "Mondays and Thursdays at 09:00",
 "timezone": "America/Sao_Paulo",                    IANA; every "at" is a wall clock time in it
 "next_run_at": iso | null,
 "may_post": [{"id", "network", "name", "handle", "url", "needs_reconnect"}],   socials a run may post to unasked
 "may_make_video": bool,                             a run may generate video with no take approved first
 "made_by": "agent" | "person", "created_at", "running": bool,
 "last_run": Run | null}
```

A **run** is one time it was due:

```
{"id", "task_id", "task_title", "project_id", "project_name", "due_at",
 "status": "running" | "done" | "needs_you" | "failed" | "missed",
 "started_at", "finished_at", "turn_id": uuid | null,
 "said": "first words of the agent's last message, to 200 characters" | null,
 "reason": "why it did not finish, a sentence for the person" | null,
 "links": [{"kind": "post", "label", "url", "network"} | {"kind": "asset", "label", "asset_id", "tag"}],
 "credits": 12.3 | null}
```

```
GET    /v1/schedule?project=<pid>          -> {tasks: [Task], runs: [Run], active, most}: the account's, or one
                                              project's; tasks by next run, then paused, then done (30 days of them);
                                              the newest 30 runs
GET    /v1/schedule/{id}/runs?before=<iso> -> {runs: [Run], more}: a task's, newest first, 30 at a time;
                                              `before` is the last one's `started_at`
POST   /v1/projects/{pid}/schedule         {title?, instructions, run_at | repeats, timezone, may_post?: [social id],
                                              may_make_video?} -> Task; 400 names what is wrong, 409 at the cap
PATCH  /v1/schedule/{id}                   any of the same, and status "active" | "paused" -> Task
POST   /v1/schedule/{id}/run               -> Task: due now; it runs at once, or as soon as the project's turn ends;
                                              402 out of credits, 409 while it runs
DELETE /v1/schedule/{id}                   -> {deleted: true}; a run under way goes on, and its runs go with it
```

The health's `schedule` is whether this deployment runs tasks (`MOODY_SCHEDULE`, on by default); a page that reads none
shows nothing of them, and so does one whose list is refused with 503, which is a database without the migration.

Running a one-off now uses it up; a paused task run now stays paused. A new time brings a done task back.

**When.** The upkeep of each minute (`Sessions.reconcile`) claims what is due. One claim is one run
(`moody_claim_scheduled` holds the task's row, checks the time it was read at, moves `next_run_at` on, and begins the
turn in one transaction), so a slot never runs twice. A project runs one turn at a time, so a task due while one runs
waits for it. A slot more than `LATE_HOURS` (6) late is not run but recorded as `missed`, and a repeating task that
slept through several slots runs once. A wall clock time a change of clocks skips runs at the next one there is, and
one it repeats runs once. No task repeats more often than hourly, and an account has at most `ACTIVE_MOST` (20) active.

**A varying minute.** A rhythm with `vary_minutes` starts each run at a random minute within that many after its slot.
The slots keep their grid (an hourly task's counted from its `run_at`, a day, week, or month rule's at its `at`), so the
drift never adds up and there is one run a slot; `next_run_at` holds the drawn moment, drawn once. In words it is "Every
hour, at a different minute each time", or "Every day at 09:00, up to 30 minutes later".

**What the turn is told.** Its opening `user_message` holds the instructions and `scheduled`: `{"task_id", "run_id",
"title", "due_at", "timezone", "may_post": [social id], "may_make_video"}`. Those are not words the person typed: nothing that
learns from, counts, or waits on the person's messages takes them for theirs. The turn is told that it runs on its own,
that nobody is there to ask, and to do the work whole or say what stopped it.

**Made the lean way.** A run is told to make the piece with code in its workspace wherever code can, from what the library
holds, and to generate video only where the instructions ask for it, once. A video that names no model, where the person
chose none, is made in one pass at 720p (`media_models.SCHEDULED_DEFAULTS`): a draft is for a person to look at before its
full quality is made, and nobody is there to look. A run whose task may not make video makes none while nobody is there,
whatever the person's own setting for takes, and is sent to code instead (`agent_base.RUN_NO_VIDEO`). One that has spent
`agent_base.RUN_MOST_CREDITS` on generations makes no more and is told to finish with what it has (`RUN_MADE_ENOUGH`): a
call begun under it is always finished, so a long film is never cut, and only a run that goes on making stops. The project's
workspace stops as the run ends, unless the person's next turn follows at once.

**What it may do unasked.** Setting a task up is where the person says yes. A task that may post, may make video,
or repeats is made, or changed in what it does or when, only by the person on the page or on an approval card, every
time (`schedule` has no "always" of its own); the agent resuming or running now one that posts or makes video asks the
same way. A plain task that runs once asks nothing. Nor does a post the person already allowed: where the project's
permissions say `always` for `social_post`, a task that runs once, makes no video, and only posts is created, updated,
resumed, and run now without a card, and so is one run now of a repeating task that only posts.

**One yes for a flow.** `create` takes `tasks`, 1 to 20 `{title, instructions, at | in_minutes}`, each a task that runs
once; `title`, `summary`, `timezone`, `may_post`, and `may_make_video` beside it are the series'. Every item is checked
before the person is asked (a wrong one is named by its place), and the cap counts them all. One yes saves them in order
of time, each an ordinary task; where one cannot be saved, the agent is told which were made and which were not. A
`create` of one run that would show a card is refused before anything is shown where the same reply holds another, or,
without `tasks`, where such a card was shown in the turn and the person has written nothing since. A task that repeats is a flow of its own and
has a card of its own.

A run then posts at most once to each social it
names (`moody_scheduled_post`, claimed before the post is sent, so a turn picked up by a second worker cannot
repeat one). Anything else that asks (another social, a pull request, a change at a service, an ad) does not wait for
somebody who is not there: it is refused at once, the run goes on without it, and ends as `needs_you`. A run makes no
task and changes none; it may pause or remove its own.

**What the card asks.** One plain question ("Activate this automated task?"), what the task does in a sentence or two,
when it runs, and what it may do unasked, with the instructions folded under them (`schedule/asked.ts`). Its `approval`
event carries `task`: `{"action": "create" | "update" | "resume" | "run_now", "title", "summary", "repeats_text",
"next_run_at", "timezone", "may_post": [social], "may_make_video", "instructions"}`. A `create` with `tasks` adds
`runs`, `[{"title", "next_run_at", "instructions"}]` in order of time; `title` is then the series' name (it may be `""`),
`instructions` `""`, `repeats_text` null, and `next_run_at` the first run's. A rhythm with `vary_minutes` adds
`varies: true`, and its `next_run_at` is the slot, not the drawn minute. The agent writes `summary`, which is
required and at most `SUMMARY_CHARACTERS` (240); the rest is read from the task as it would be saved (`schedule.asked`),
so a summary that leaves a post out does not leave it off the card. A title or a summary with words made for a machine
(a link, a tag, a file's name, a service: `MACHINE_WORDS`) is sent back to the agent once a turn to be said plainly.

**What it came to.** `done` is a run whose turn finished with nothing left for the person. A turn that ended on a
question, a card that waits, or a refused step is `needs_you`; one that ended in an error, out of credits, or stopped
is `failed`. Three in a row that failed or were missed pause a repeating task (`failing`), and so do 30 days without
the person (`unseen`). The project's `attention` says it in the sidebar, and one mail says a task paused itself or a
one-off did not go out (`mail.py`).

Each change writes an event of kind `schedule`: `{"action": "created" | "changed" | "paused" | "resumed" | "removed" |
"started" | "finished", "task": {"id", "title", "status", "next_run_at", "repeats_text", "timezone"}, "run": {"id",
"status"} | null}`, by which an open page reads its list again. `created` shows as a small card in the conversation.

The deployment: `MOODY_SCHEDULE` switches the running off. Without the migration `20270109120000_scheduled_tasks.sql`
the routes above answer 503, nothing is run, and the rest of the API works as before.

The agent has one tool, `schedule`, with an `action`: `create`, `update`, `pause`, `resume`, `run_now`, `remove`, and
`list` (tasks and their last runs). A time is given as `in_minutes`, or as `at`, a local date and time in the person's
time zone, which every turn's state names with the time it is now and the tasks there are. A series is `create` with
`tasks`, and `repeats` takes `vary_minutes`.

**What a person sees.** The right column's **Scheduled tasks** panel, right under the Screen in a project that has tasks:
how many are live beside a green light, a row a task with the same light and its next time in plain words ("in 2 hours",
"tomorrow at 09:00") or "working now", and the last results under them with their links. In a project with none it is one
quiet "Schedule a task" under Socials. It opens in full (`web/src/studio/schedule/`): what is next, what is paused, the recent runs, every
project's or this one's, and a task's own page with its instructions, what it may do, its history, and run now, pause,
edit, and delete.

## What is done when

1. FilmCraft engine on Modal, verified streaming and driven through its command
   channel.
2. The FilmCraft skill.
3. The control plane: projects, library, engines per project, the agent, GitHub.
4. The app: the three panes over that API.
5. The landing page: disciplines first, one page (the two-option toggle goes).
6. The agent driving any engine with a command channel through one tool, and
   moving work between engines through the project's folder (`engine_call`,
   `engine_files`, the `studio` skill).
7. PhotoCraft engine, driven through its command channel, with its skill, and
   work passing between it, FilmCraft, and Blender as files of the project's
   folder.
8. The agent showing its work in the conversation (`preview`), and engines
   that run at the same time exchanging files (`engine_send`).
9. Next: Unreal Engine, billing the agent's model and generation use.
