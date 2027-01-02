# Threat model

## What this project does and where untrusted input enters
- Selkies streams a Linux desktop to a browser: a Rust server on the tokio runtime (`crates/selkies`, the `selkies`
  executable, with its WebRTC stack in `crates/selkies-rtc`) with a JavaScript web client compiled into it
  (`web/selkies-web-core`, dashboards in `web/selkies-dashboard*`). One desktop user runs it; it injects
  keyboard, mouse, touch and gamepad input, syncs the clipboard both ways, serves files under a configured root, and
  plays audio, microphone and webcam through LD_PRELOAD interposers (`addons/*-interposer`, `addons/fake-udev`).
  Screen capture, video encode, virtual-webcam decode, and Computer Use live in `crates/pixelflux`; audio capture,
  Opus encode/decode, RFC 2198 RED, and Ogg output live in `crates/pcmflux`. Both are Rust libraries by default,
  with optional PyO3 bridges used only by their standalone wheels.
- Network input, weakest principal first: any peer that reaches a listener (`port`, the HTTPS `https_port`, and
  `unix_socket`, whichever are set, all serving the same router behind the same gate; HTTP, the data WebSocket, WebRTC
  signaling, ICE/STUN/TURN, DTLS, SCTP, RTP/RTCP); a viewer token (watch only); a gamepad slot token; a read-write
  collaborator; the controller (full token or Basic auth user); the orchestrator holding the master token
  (`POST /api/tokens`, the signaling server peer). Apart from that ladder, the holder of the Computer Use token
  (`computer_use_token`): it reaches `/api/computer-use`, `/api/recording`, and the paths kept from pixelflux's own
  server (`/computer-use`, `/record_start`, `/record_stop`, `/record_status`) and nothing else, and there holds the
  session user's reach (the screen, keyboard and pointer input, and a recording written inside
  `PIXELFLUX_RECORD_DIR` or the file manager's directory). No principal of the ladder reaches the Computer Use
  routes, the master token included, and that token is no session token: it opens no other route and no WebSocket or
  signaling handshake.
- Computer Use (`http/computer_use.rs`, the actions in `crates/pixelflux/src/computer_use.rs`): the four routes
  are 404 unless the token is set (`SELKIES_COMPUTER_USE_TOKEN`, or `PIXELFLUX_CU_TOKEN` alone). With it they are served under the route prefix on the listeners above, behind
  the gate's own branch for them, or, where `computer_use_bind` names one, on a plain-HTTP listener of its own
  that serves only them (a bare port on the loopback addresses, which every local account reaches, so the token
  is what keeps those out) and not on the others. A request is refused before its body is read, a body is at
  most 4 MiB, and a handler runs only on the grant the token check makes, so the routes mounted behind no check
  refuse everything.
- Entry points, under `crates/selkies/src` unless named otherwise: `http` (the auth gate in `auth.rs`, the token
  endpoint and table in `tokens.rs`, the operator routes in `routes.rs`, the web client in `static_files.rs`: a
  `web_root` directory no path or link leaves, or the table `embedded.rs` serves, which a request names by key,
  with the manifest built from the settings and the one file `ui_icon` names served under the client's three fixed
  icon names alone),
  `files` (upload, download, recording, screenshot, print, apps routes), `ws` (data plane, binary opcodes in
  `protocol.rs`), WebRTC signaling (`crates/selkies-rtc/src/signaling`, mounted by `webrtc/routes.rs`), the WebRTC
  stack (`crates/selkies-rtc`: `ice`, `dtls`, `srtp`, `rtp`, `sctp`, `sdp`, `crypto` (the AWS-LC provider they run on, with its `aws-lc-sys` calls), and the vendored `rtc-dtls`, `rtc-ice`, `rtc-sctp`, `rtc-srtp`, and `rtc-turn` under `vendor/`, edited in tree and in scope),
  `input` (`Dispatcher::receive`, the input authority in `authority.rs`), `core` (`Role`). Native media entry
  points include browser webcam bitstreams and H.264 SPS input in `crates/pixelflux/src/{webcam,encoders/sps.rs}`,
  microphone Opus and RED in `crates/pcmflux/src/red.rs`, the Computer Use action and recorder requests in
  `crates/pixelflux/src/computer_use.rs` (JSON a token holder sends), and untrusted Wayland buffers and local
  recording, webcam, and Ogg sockets. pixelflux's own token-gated HTTP server for those requests
  (`crates/pixelflux/src/computer_use/server.rs`, the `computer-use-server` feature) is built into its Python
  wheel alone (`PIXELFLUX_CU`); the `selkies` executable does not carry it.
- Under `--wm` (`crates/selkies-wm`, installed in the compositor through `crates/pixelflux/src/wm.rs`): the
  openbox-format `rc.xml` and `menu.xml` the session user's configuration directory or `/etc/xdg` carries are
  parsed (`selkies-wm/src/config`), as is the user's key bind override file the desktop shell's shortcut editor
  writes (`~/.config/selkies-wm/keybinds`: a bind moved to another chord, disabled, or a command added on one,
  read again within a second of a change, `Config::apply_overrides`), the `autostart` file there is run as the
  session's application (`selkies-wm/src/session.rs`, `start_autostart`) holding a lock on
  `$XDG_RUNTIME_DIR/selkies-autostart.lock` that what it starts inherits, and run again when that lock frees under
  `--app-restart`, the session's mode is read from `~/.config/selkies-wm/session` (the one word `desktop` or
  `application`; anything else is the image's mode) and written when the root menu or the window menu switches
  it, which they offer unless `--session-switch` is off or `--desktop` is locked; `POST /api/session` switches it
  for the master token wherever `--desktop` is not locked, and for a controller only where the menus offer the
  switch, never for a viewer, and that switch is not written; a locked mode only keeps the
  window manager from starting the shell, since the session user can start any program; the environment the
  window manager starts programs in, the process's own with the display sockets, bus, and interposers, is
  written to `$XDG_RUNTIME_DIR/selkies-session-env.json` with mode 0600, nothing a session user's process cannot
  already read from `/proc`; `--wm-menus` or
  `--wm-keybinds` turned off take the menu, close, kill, and run bindings away and have the window manager read
  only the system's `rc.xml`, `menu.xml`, and no key bind overrides, which narrows what a session user reaches
  through the window manager and nothing else, since the session user can still run programs and write files; a
  locked `--wm-maximize` (`true|locked`) has the application alone keep its top-level windows maximized on every
  virtual desktop, refusing the client's and the user's requests to unmaximize, minimize, tile, shade, move, resize,
  or send one elsewhere (`Engine::keeps_maximized`), a kiosk's layout rather than a boundary for the same reason; a pipe menu runs the command the menu names and parses what it prints, the
  key and pointer bindings start the commands they name in the session user's environment, the Xwayland socket
  the compositor starts for its X11 clients (`crates/pixelflux/src/wayland/xwm.rs`) is one more local socket in
  `/tmp/.X11-unix`, and `zwlr_foreign_toplevel_manager_v1` lets any Wayland client of the capture socket list,
  activate, minimize, and close windows (`crates/pixelflux/src/wayland/foreign_toplevel.rs`), and
  `ext_workspace_manager_v1` lets any such client read the virtual desktops and ask the window policy for a switch
  (`crates/pixelflux/src/wayland/workspace.rs`), and `zwp_keyboard_shortcuts_inhibit_manager_v1` lets the client
  whose window holds the keyboard have the policy's binds stand aside while it reads keys (the desktop shell's
  shortcut editor; an inhibitor on any other window is left inactive, `KeyboardShortcutsInhibitHandler` in
  `crates/pixelflux/src/wayland/frontend.rs`); all three carry no bytes to parse beyond the protocol's typed
  arguments.
  Everything there runs as the session user, who may already do each of these; the boundary it keeps is the
  stream's: a panic in the window manager is caught at the policy boundary and the compositor carries on without it.
- Under `--wm`, the window manager in the `selkies` process serves the desktop Settings portal
  (`crates/selkies-draw/src/appearance/portal.rs`, kept by `crates/selkies-wm/src/appearance.rs`), and a
  `selkies-desktop` shell under another window manager serves it itself: `org.freedesktop.portal.Settings` on the
  session bus under `org.freedesktop.portal.Desktop`, taken only while no other process owns that name. Any process
  of the session user's bus may call it; it answers `ReadAll`, `ReadOne`, `Read`, and its `version` property from the
  desktop's own theme decision, takes no writes, and runs nothing a caller names, so a caller learns only the scheme,
  accent, and theme names every window of the session is drawn with. The primary display's page names the scheme
  the desktop follows (`color_scheme` in its `SETTINGS`, sanitized against `light`, `dark`, and `off`): it chooses
  between the desktop's own Light and Dark colors, written into the session user's desktop configuration while that
  configuration lets it, and no byte of the page's reaches the file.
- Under `--desktop` the shell is also the session's notification server (`crates/selkies-desktop/src/notify.rs`):
  `org.freedesktop.Notifications` on the session bus, taken only while no other process owns that name. Any
  process of the session user's bus may call `Notify`, `CloseNotification`, `GetCapabilities`, and
  `GetServerInformation`, and every one hears the `NotificationClosed` and `ActionInvoked` signals. What a caller
  sends is bounded on the server's own thread before the shell draws it: texts are cut to a length (application
  name 64 characters, summary 256, body 2048 after its markup is stripped to text), actions to eight, the hints
  are read as typed fields with every other key skipped, an `image-data` hint is dropped unless its sides are
  1 to 1024, its samples 8 bits, its channels 3 or 4, and its rows fit the bytes sent, an `image-path` or icon
  path is a file the session user can read of at most 16 MiB, decoded under the image crate's allocation limits,
  a `desktop-entry` hint naming a path is ignored, every image is shrunk to 128 pixels, and the shell keeps at
  most 64 notifications, closing the oldest. A caller can show text and an image on the user's screen and learn
  when the user invoked one of its actions; nothing it sends is run, opened, or written.
- Under `--desktop` with its tray on, the shell is also the session's system tray watcher and host
  (`crates/selkies-desktop/src/sni.rs`): `org.kde.StatusNotifierWatcher` on the session bus, taken only while no
  other process owns that name. Any process of the session user's bus may call `RegisterStatusNotifierItem` and
  `RegisterStatusNotifierHost`, read the registered items, and hear the registration signals. The shell then calls
  the registering connection back: `GetAll` on its item, `AboutToShow`, `GetLayout`, and `Event` on its
  `com.canonical.dbusmenu` menu, and `Activate`, `SecondaryActivate`, `ContextMenu`, and `Scroll` on the user's
  clicks, each on a worker thread under a five-second method timeout, so an item that never answers holds up no
  other part of the shell. What an item sends is bounded before the shell draws it: at most 64 items, titles,
  tooltips, and labels cut to 128 characters, properties and menu entries read as typed values with any of another
  type dropped, an `IconPixmap` taken only with sides of 1 to 512 and bytes that cover them, an icon in the item's
  own `IconThemePath` read only as a regular PNG or SVG file of at most 16 MiB and decoded on the worker, an icon
  name with a path ignored, and a menu cut to 512 entries and eight levels. An item can show an icon, a tooltip,
  and a menu on the user's bar and learn which entry the user chose; nothing it sends is run or written.
- Under `--pelorus` (`crates/selkies/src/pelorus.rs` and `pelorus/`, the `pelorus` crate's accessibility-bus reader,
  the dashboard's `src/pelorus`): routes under `/pelorus` that every credential short of the controller's is refused
  (the desktop as text, the agent's tools, `api/run`, `api/models`, `api/models/names`, `api/session`). A run hands
  the model the session user's reach: input through Computer Use, and the `shell` tool where `--command-enabled`
  allows it, so what the model reads on screen is untrusted input steering the session user's own power; a model
  that is talked into acting is the session user acting, never more. A saved configuration's endpoint is an
  address the server fetches for the controller who saved it, which a locked `--pelorus` (`true|locked`) refuses
  along with every change to the model; a stored key, the server's own or one kept from the interface, goes only
  to the provider and endpoint it was stored with, so a model listing naming another address runs on the key it
  sends or on none (`configs.rs`, `probe`). Keys: `--pelorus-api-key` from the settings; a key saved from the interface
  and kept on the server, in `~/.config/selkies/pelorus.json` (mode 0600, so readable by the session user and by
  anything running as that user, the agent's own shell among them); or a key sealed by the browser that saved it,
  where that file holds only AES-GCM ciphertext under a non-extractable Web Crypto key kept in that browser's
  IndexedDB (`keys.ts`), and the browser sends the opened key with each run and model listing, used for that request
  alone and never written (`configs.rs`, `opened`). No listing returns a kept key. Sealing keeps the key from a
  reader of the file and its copies; it is no defense against whoever controls the server, which receives every key
  a run is sent and serves the page that opens them.
- Moody's control plane (`moody/control`, a FastAPI app on Modal, routes and rules in `moody/STUDIO.md`) has one
  public site of its own beside its API: the play site (`play` in `app.py`, `playsite.py`), which serves to anyone
  the files of each shared Unreal project's live web build at `/<share>/<path>`, from the workspace Volume mounted
  read-only. Its principal is anyone holding a link's id (22 URL-safe characters, checked before any lookup; the
  lookups are cached and counted per client address). It may reach exactly the folder
  `users/<owner>/web/<project>/<build id>/` of a project that shares its link and has a live build, nothing of
  another owner's or of the owner's other files: the folder must be its own path with no symbolic link in it, a
  file's path is canonicalized and must start with that folder, dotfiles and directories are never served, and only
  GET and HEAD are answered. Every shared Unreal game is served from that one origin, apart from the API and the
  site, and a game is its owner's own code: one game's script can read and write whatever any other game keeps in
  the browser on that origin, including the Cache Storage another game's service worker serves its files from, which
  can put one owner's code into another game's page for a player who opened both. A service worker cannot be
  registered over another game's folder: its script's path bounds its scope, and the site never sends
  `Service-Worker-Allowed`. Nothing of Moody's (no credential, no cookie) lives on that origin. An origin per link
  would close this, and needs a wildcard domain. The site keeps each link's answer for 20 seconds in its own
  containers, so it stops serving a stopped link within that time. `GET /healthz` answers `ok` with no lookup and
  no file read, for an operator to check an address. The site may be attached to a custom domain at deploy
  (`MOODY_PLAY_DOMAIN`, `play.moody.tools`), which is the same function under another name, with the same rules;
  the address players are sent to is `MOODY_PLAY_URL`, read on each `GET /v1/play/{share}`. The owner's routes beside it, `GET /v1/projects/{id}/web` and
  `POST /v1/projects/{id}/web/publish` (a publish runs the project's own machine command in a job, never in the
  request, and calls a build live only once that job sees it on the workspace Volume), and `POST`/`DELETE /v1/projects/{id}/game/share`, answer the project's owner alone; `GET
  /v1/play/{share}` gives anyone with a link the project's name, the play site's address of its build, and whether
  the game is made with Unreal Engine (`unreal`, for the credit Epic's license asks for). A project that was a
  Three.js game before it became an Unreal one gives the link its last browser game, under the same file checks,
  until an Unreal build is live. The owner's agent may change its project's kind (`project_kind`) among the
  discipline's own, never past the account's gate for cloud engines.
- Moody's public pages (`moody/control/service.py`, `Sessions.public_page`; the migration
  `20270111000000_page_share.sql`): `GET /v1/page/{share}` of the API takes no credential, and the site's page
  `/page/<share>` opens what it answers. Its principal is anyone holding a link's id (22 URL-safe characters, 128
  random bits, checked before any lookup; answers are cached 20 seconds and database reads counted per client address,
  on one tally with the play route and the play site). It may reach exactly the title of one published page, that
  page's HTML, and the library files the page itself shows, under links signed for the reading and only for paths in
  the project's own folder of the bucket: no other file, name, or id of the project, and it writes nothing and starts
  no job. The rules that hold it:
  - Only the owner, signed in, makes a page public or private (`POST` and `DELETE
    /v1/projects/{id}/pages/{name}/share`). The agent has no tool for it, so nothing it read can. The agent does
    publish the page, and a new version it publishes into a public page is what the link shows next, so what it read
    can change what anyone holding the link sees; the publish's answer tells it the page is public.
  - The signed links show the owner's user id and the project's id in their path, as a shared game's do, and stay
    valid for up to an hour after the page is made private; the route itself stops within 20 seconds.
  - The page runs where it always ran: an opaque origin in the control plane's artifact frame, with no requests but
    for scripts, style sheets, and fonts from the listed hosts, no forms, no pop-ups, and no navigation; so what a
    visitor types can leave only in the address of such a file, and nothing of Moody's (session, cookie, storage) is
    within its reach.
  - It is its owner's words on Moody's own address, so imitation is what is left: every public page stands above a
    strip of the site's own that says it was made with Moody, search engines are told to leave it out, and an operator
    ends a link by setting the entry's `page_share` to null.
  - Web MIDI is delegated to it as to a shared game.
- Moody's signed file links (`moody/control/service.py`, `Sessions.fresh_link`, `Sessions.picture_link`, `held_path`):
  `POST /v1/projects/{id}/links` signs again the file of the project an earlier Storage link names, and
  `POST /v1/projects/{id}/links/picture` signs that file's small picture beside it (`thumbs.path_of`), or answers
  `null` where it has none. Their principal is the project's owner alone. Storage signs any path for the service, so
  the link's path must lie under `<owner>/<project>/` with no empty, `.`, or `..` part before anything is signed; an
  address the agent wrote in a reply reaches the picture route as text from the page, and anything outside that
  folder is a 404 whatever it names.
- Moody's record of what was sent to fal (`moody/control/made_with.py`, `Agent.submitted`, `Sessions.made_with`; the
  migration `20261222000000_generation_inputs.sql`; the route `GET /v1/projects/{id}/made-with/{record}`): one row of
  `generation_inputs` per run on fal from a tool, holding the prompt, the settings, and each reference by its library
  entry and path in the bucket or a machine file's name and the path of its picture; a generated file's media item
  carries the row's id (`made_with`) and nothing else of it; a copy `library_upsert` makes of another entry's newest
  file (`media_from`, `Sessions.copy_media`, inside Storage into the entry's own folder) keeps that id, and its source
  is found among the turn's own project's entries alone, so the id never crosses projects. The table has row-level security on with no policy. A
  record must never hold a credential: every URL the call signed is replaced by what it stands for, every other URL is
  reduced to its host and file name (its query and path can carry another service's signature, and a last segment
  that does not end as a file's name is dropped, since a hook's address ends in its secret), a `data:` URI to its
  size, and the account's secrets are redacted (`Turn.redact`) before it is stored. Its principal is the project's
  owner alone: the row is read by its id and its project together, any mismatch, another person's project, or no
  row is a 404, and the links in the answer are signed at read time only for paths under `<owner>/<project>/` with no
  empty, `.`, or `..` part, as `held_path` holds a link, so a record cannot name a path that reaches another account's
  files. The events, the library, the admin site's reads of `tool_end`, and the share and play pages carry the id
  alone, never the record.
- Moody's ready-made catalog (`moody/control/catalog.py`; the migration `20261220000000_catalog.sql`; the routes
  `GET /v1/catalog` and `POST /v1/projects/{id}/catalog`, and the agent's `catalog_search` and `catalog_add`, which
  call the same `catalog.search` and `catalog.add`): third-party CC0 model packs, kept in the tables `catalog_packs`
  and `catalog_assets` and the Storage bucket `catalog`, which is public, so anyone with a file's path reads it
  without signing in; it holds nothing but what an operator published. The tables have row-level security on with no
  policy and their search function (`moody_catalog_search`) is executable by the service role alone, so a browser's
  keys reach neither; the listing answers anyone signed in. An add's principal is the project's owner (the route
  loads the project as the caller's, 404 otherwise), and the piece is named by an id matched against a strict slug
  form before any lookup and then read from the table, never by a path the caller writes: the copy's source is the
  table's path in the `catalog` bucket, its destination the owner's own folder of the private `library` bucket, both
  built by the control plane, and the copy runs inside Storage. Placing a piece in a game goes through the same world
  checks every thing of `game_world` is held to. A game's scripts keep values between visits only through the page
  around the game's sandboxed frame, which stores them in its own `localStorage` under that game's key, at most
  32,000 characters, and hands back that game's values alone; a script reaches nothing else of the page's storage.
  The files are third-party content served to browsers: each GLB is
  parsed by Three.js's `GLTFLoader` in the studio's game frame and in a shared game's page, and each WebP picture is
  shown as an image in the studio. What enters the catalog is checked by the operator's publish
  (`publish_catalog` in `moody/control/app.py`, called on the deployed app by an operator, never from a route): it
  reads a staging folder
  of the workspace Volume, mounted read-only, that must lie outside the people's own `users/` folders, and refuses
  the whole folder, uploading nothing, unless every id is a lowercase slug path, every pack's license is CC0, every
  file is a regular file inside the folder under its pack's own path once every link is followed, every model is a
  self-contained binary glTF 2.0 (its header, length, and JSON chunk read, no URI outside the file but a `data:` one, no extension
  that needs a decoder the frame does not load), every picture a RIFF WebP, and every size within its bound. A
  model that passes can still be hostile to a parser it reaches; the frame that parses it holds no credential of
  Moody's beyond the studio page's own origin, as with any model the generators return.
- Moody's watch on its storage (`moody/control/storage_watch.py`; `watch_storage` in `moody/control/app.py`, on a clock,
  never from a route): it walks the whole workspace Volume, every account's files, mounted read-only, reading names,
  kinds, and sizes and no file's content, and mails the operator's one address (`MOODY_ALERT_EMAIL`, in the Modal
  Secret) how full it is and which projects hold the most, by their names. What it learns across accounts reaches that
  mail and the deployment's log (counts alone) and no customer: no route, page, or tool answers with it. A project's
  name is its person's text, so it is escaped, cut, and stripped of control characters as in every mail, and no link is
  followed on the walk. `moody/control/storage_move.py`, which an operator runs, copies the Volume to another: it mounts
  the first read-only, writes to and removes from only a Volume that was empty or that it marked as its copy, and keeps
  every file's owner, mode, and link as it was, a link's target never followed.
- Moody's scheduled tasks (`moody/control/schedule.py`; the migration `20270109000000_scheduled_tasks.sql`; the routes
  `GET /v1/schedule`, `GET /v1/schedule/{id}/runs`, `POST /v1/projects/{id}/schedule`, `PATCH` and `DELETE
  /v1/schedule/{id}`, `POST /v1/schedule/{id}/run`; the agent's `schedule` tool): work of a project that starts with
  nobody there. Its principal is the project's owner, by whose account every task and run is found (404 otherwise);
  row-level security is on with no policy, and the functions are executable by the service role alone. What a run may
  do unasked, posting to named socials of its own project and generating video, is granted by the owner alone: on the
  page, on an approval card each time the agent makes such a task, changes what it does or when, resumes it, or
  runs it now, or by the owner's standing "always" for posting, which covers only a post at a set time or run now and
  no video (`Agent.schedule_approved`, `Agent.schedule_covered`). One card may cover a series of runs made at once, and
  lists every one of them with its instructions. When it runs, the socials, and the video on that card are read from the
  task as it would be saved (`schedule.asked`), and its instructions can be opened there; only the sentence on what it
  does is the agent's, and it grants nothing. A run posts at most once to each named social, claimed in the database
  before the post is sent (`moody_scheduled_post`), makes no task and widens none, and is refused at once whatever
  else needs the owner. The instructions are the owner's or the agent's words, not consent to anything beyond that
  grant, and what a run reads on the way stays untrusted. What it can cost is bounded by the account's credits, an
  hour between runs, 20 active tasks an account, and the pause after three failures or 30 days without the owner.
- Moody's take cards (`moody/control/takes.py`, `Agent.tool_show_take`, `Agent.approved_take`, `Sessions.checked_takes`,
  `Sessions.take_preview`; the route `POST /v1/projects/{id}/takes/preview`; a `take` card's answer on
  `POST /v1/projects/{id}/messages`): no video is generated until the project's owner approves its take. The preview
  route answers the project's owner alone (404 for anyone else and for a card that is not a take card of the project),
  reads only, and spends nothing: it checks the take whole (`takes.read_take`: bounded lengths, at most 16 beats, a
  timeline from 0 to the length, tags that are the take's references) and resolves its tags in the owner's own library.
  An answer is checked the same way before its turn starts, and is an approval only of the content hash of the takes it
  carries; `generate_video` refuses a take whose content as it stands in the log no unspent approval covers, so neither
  a model's call nor a crafted message from another principal makes a video the owner did not approve.
- Moody's choice of video and image models (`moody/control/media_models.py`; the route `GET /v1/media/models`, the
  settings `video_model` and `image_model` of `PATCH /v1/me`): the route answers any signed-in account, takes no input,
  and reads only the provider's public catalog, at most once an hour. A saved choice is the person's own text: it is
  held to a preset's name or the form of a catalog id (`generation.is_endpoint`, so it cannot name a host or leave the
  path) on every read, and is saved only where the catalog lists it and its schema takes the call it would be sent; a
  call is priced before it runs. It changes only what that person's own calls are made with and charged.
- Moody's finishing of a draft (`Agent.tool_finish_draft`): it takes no id from the model, only a tag or take id, and
  uses the draft id recorded in the same project's own log (past the hour, signs for the upscaler the file that call
  kept), so no other project's or account's draft can be made or billed. The id is not sent to the page. It is charged
  as any video, under the turn's own approval and budget.
- Moody's fit to storage's cap (`moody/control/fitting.py`, `Sessions.fitted`, `Sessions.put_file`; the setting
  `MOODY_STORAGE_FILE_MB`): a video or a sound over the cap, whether a provider generated it or a person uploaded it, is
  encoded again by ffmpeg before it is stored, as `look` reads a file (`looking.py`): as `nobody`, with an empty
  environment, `-protocol_whitelist file`, `-max_pixels` at `thumbs.MAX_PIXELS`, in a folder of its own, for 300
  seconds at most, its output bounded at twice the cap. Nothing else changes kind: a file over the cap of any other
  kind is refused. Storage's refusal reaches the person and the agent as its status and message only, never the
  storage address it names.
- Moody's catalog of video styles (`moody/control/styles.py`, its bundled copy `video_styles.json`; the migration
  `20261221000000_video_styles.sql`; the agent's `video_styles`; the `style` field of `POST /v1/projects` and of
  `POST /v1/guest/replies`; a `style_picker` card's answer on `POST /v1/projects/{id}/messages`): every style Moody can make, each with an example film, partly third-party (the code
  films of cpp-3d-styles, MIT). The agent's lookup reads only the copy carried on the image and only reads: its
  words are matched in memory (at most 200 characters), and a filter naming a group or a value the catalog has not
  is a 400. A `style` sent to either route is looked up in that copy (`styles.by_id`) and refused with a 400 unless
  it is a style there, before anything is made or a model is asked; only the catalog's own id is stored
  (`projects.video_style`, `guest_replies.video_style`, both also held to the catalog's id form by a check), and it
  reaches a model only as the catalog's own sentence for that style (`styles.first_turn`), never as the caller's
  text. A message that locks a `style_picker` card sets the style of the caller's own project the same way: the
  picked id is looked up (`Sessions.chosen_style`) and a style the catalog lacks is a 400, while a style of the
  person's own stores nothing. A claimed guest reply hands its style to the project that claims it, under the
  claim's own rules. The table
  `video_styles` has row-level security on with no policy, and its functions (`moody_video_styles_search`,
  `moody_video_style_words`) and the guest admission that takes the style (`moody_guest_admit`) are executable by
  the service role alone, so a browser's keys reach none of them. The Storage bucket `styles` is public, so anyone
  with a file's path reads it without signing in; it holds nothing but what an operator published, a WebP poster
  and an MP4 clip per shown code film and the MIT notice, under a type list and a size bound where Storage has
  them. What enters it is checked by the operator's publish (`publish_styles` in `moody/control/app.py`, called on
  the deployed app, never from a route): it reads a staging folder of the workspace Volume, mounted read-only,
  that must lie outside the people's own `users/` folders, and refuses the whole folder, uploading nothing, unless
  every row has a style id of the catalog's form and its fields, no id is listed twice, the notice is there, and
  every shown film's poster and clip lie at their own path inside the folder once every link is followed, within
  their size bounds, and are a RIFF WebP and an MP4 by their headers. The clips are third-party media played by
  the site's video element; a file that passes can still be hostile to a decoder it reaches.
- Moody's look of a scene (`moody/control/looks.py`, `palettes.py`, its table `look_frames.json`; the agent's
  `scene_look`, and the `scene` of `generate_image`, `generate_video`, and `show_take`; a `look_picker` card's answer
  on `POST /v1/projects/{id}/messages`): a light, a palette, and words fixed once and added to every generation of a
  scene. The table and its pictures are carried on the image, all of them Moody's own, and a frame's id from an
  answer, a call, or a record is looked up there and never made into a path. The look is kept in the project's own
  library entry, whose record is checked as it is read (the scene against the entry's tag, ids against the table, words
  and the eight lines of words it held before to 400 characters each, colors as six hex digits, numbers finite), and the
  pictures it sends are files of that project's library, so an edited record names nothing of another project. The words
  are matched in a prompt as plain text, never as a pattern. A picture or a video just generated is measured by
  ffmpeg as `look` reads a file (`looking.py`): as `nobody`, with an empty environment, `-protocol_whitelist file`,
  `-max_pixels` at `thumbs.MAX_PIXELS`, in a folder of its own; what comes back is numbers, which advise and refuse
  nothing.
- Moody's posts on X in a reply (`moody/web/src/studio/rich/xpost.ts`, `XPost.tsx`): where the agent's answer links
  to a post on X, the studio page frames X's own embed of it, a third-party frame in the signed-in studio. The
  address the model wrote is only read: it counts only as an `http(s)` address on `x.com` or `twitter.com` (bare,
  `www.`, `mobile.`, no port or credentials) whose path is a post's, and the frame's address is built from the
  post's id alone, digits only, at `https://platform.twitter.com/embed/Tweet.html`, so a reply chooses which post
  shows and nothing else of the frame. The frame runs X's script in X's origin, never in the studio's, under
  `sandbox="allow-scripts allow-same-origin"` (its own origin, which its requests for the post need; no popups, top
  navigation, forms, or modals) with no referrer, so it cannot read or script the studio, navigate it, or open a
  window; it learns that some page showed that post. The studio reads only the frame's height and whether the post
  was drawn, from messages whose `origin` is X's embed origin and whose `source` is that frame's own window, checked
  into their shape. A click on the drawn post lands on a link of the studio's own laid over the frame, which opens
  the post's address in a new tab without an opener. The site's CSP already allows any HTTPS frame (`netlify.toml`,
  for the engines' screens), so this adds no origin to it.
- Web MIDI in what the agent makes (`PAGE_ALLOW` in `moody/web/src/studio/ui/sandbox.ts`, `CARD_FRAME` in
  `moody/control/genui.py`, `GameScreen.tsx`, `src/play/main.ts`): an artifact, an `html` card, a page written in a
  reply, and a game, its shared page included, are delegated `midi` and no other device but a game's gamepads. The
  browser asks the person before the first use and keeps the answer for the site, so once it is given, any of these
  can read notes from the person's instruments and send to them. The frames stay as they were, scripts in an opaque
  origin (and pointer lock for a game) under their policies, which let out no `fetch` or socket to any host: a card
  or a game sends what is played nowhere, and an artifact could put it only in the address of a script, style sheet,
  or font it loads from the hosts `ui.json`'s `artifact` lists. X's embed and a machine's stream are not given it,
  nor is the project's artifact as the Screen runs it, small and silent, each time the project opens (`WorkPage.tsx`),
  which is under the same policy and sandbox as the one a person opens, less the delegation.
- Moody's microphone (`moody/web/src/studio/ui/record.ts`, a card's `upload` input with `record`): the site's
  Permissions-Policy (`netlify.toml`) gives the microphone to the site's own origin (`microphone=(self)`) and to no
  other: the engine stream's frame of another origin keeps nothing for its `allow="microphone"`, and the camera,
  location, payment, and USB stay refused. The page asks for it only when the person presses Record on a card the
  project's owner was shown, so the browser's own prompt decides, once; its tracks stop when the recording stops.
  The recording is a file the person gave, sent by the same path as a file they attach in the slot (a private
  library entry of the project, owner-only), and where the microphone is refused or missing the slot takes a file
  instead. The CSP needs no change for it: the recording plays from a `blob:` address (`media-src` has `blob:`), and
  the upload goes to the control plane over `connect-src https:`. A page of the site's own origin under
  `/engines/` could ask for the microphone too, behind the same prompt; it is the site's own code.
- Moody's Score Room (`moody/web/engines/scoreroom/index.html`, `moody/web/src/engines/scoreroom`, and its program
  under `/engines/scoreroom/app/`): a music program built from a pinned revision of an open-source project
  (`moody/scoreroom`), carried in the repository as an archive the site's build takes only by the SHA-256 in
  `moody/catalog.json`, and served from the site's own origin, so it is the site's own code and what it could do there is
  what any page of the site could: the pin, the patches, and the review of a change to either are the boundary, not the
  frame. It runs under the site's CSP unchanged (no `data:` script or font, no address beyond the site's), with the
  project's accounts, publishing, and agent left out. What it is handed is untrusted: a saved piece is an archive of the
  person's own project files read by the program and by `stamp.ts`, which takes a film's name, a level, and a peak from the
  archive's comment, and what each part of the page reads and checks of its own note there (the stage's page, files,
  mappings, and values), and nothing else, and a mood or a batch of commands reaches only the program's own commands. The page
  hears messages from its parent on its own origin alone, and the studio page serves it (`pick`, `bring`, `add`,
  `deliver`) only from the frame it opened, only for the project that is open, and only with that project's owner's
  session: a delivered sound joins that project's library as a file the person added does, and the message that follows
  it is one the person could type.
- The Score Room's stage (`stage.ts`, `stagePage.ts`, `camera.ts`, `easel.ts`, and `moody/web/src/soundmap/link.ts`): a
  web page of the agent's, or from a file of the project, is shown over the film and told what the music does. The page is
  anyone's. It runs as an artifact does, two frames deep in an opaque origin with `allow-scripts` alone, under the
  artifact policy less its media hosts and with no device delegated, so it has no cookie, storage, or window of the
  site, no `fetch` or socket, and may load scripts, style sheets, and fonts from the artifact hosts. It is not kept
  from telling others what it holds: the address of a script it loads carries what it writes there, and a connection
  between browsers (WebRTC) is under no directive a browser enforces. `camera.ts` takes `RTCPeerConnection` from the
  page's window, which is partial: a window the page makes for itself has its own. So what a page is given is what it
  could give away: the numbers of the piece being played, and the pictures and videos written into it, which are those
  the call names, and those among the files opened in the Score Room that the page's own text names as lying beside it.
  The agent is told to give none of the project's to a page somebody unknown wrote. A page that never ends stops the
  room where a browser gives its frame no process of its own; it is not started again until someone asks. The room takes messages from that window alone, and only
  a bounded list of knobs, mappings, and numbers, error text shown as text, and a PNG written to the file table; a page
  can lie in all of these, its picture included, and no message makes the room run a command. `stage.export` writes the
  page with the kit and the track as a file, which runs under whatever policy it is then opened with.
- Moody's warm route (`POST /v1/projects/{id}/warm`, `Sessions.warm_agent`): the project's owner says a message is
  coming, and the control plane starts a worker for the agent's turns (`TurnWorker` in `app.py`), which reads nothing
  of the project and runs nothing until a turn is handed to it. Its principal is the project's owner alone (404 for
  anyone else's project). What it spends is bounded where it is asked: nothing while a turn runs or the agent is off,
  and at most one worker started per person a minute (`WARM_SECONDS`) from each API container, so a page or a script
  calling it on every keystroke keeps about one idle worker up for that person (a later call is served by the worker
  already up), and none past the worker's idle window (`TURN_IDLE_SECONDS`) after it stops.
- Moody's socials (`moody/control/socials.py`, `Sessions.connect_discord_webhook` and the routes under
  `/v1/projects/{id}/socials`): a project's Discord channels, each one webhook whose address is the whole credential
  to post there. A social is reachable only from the project it was connected in, by that project's owner: every
  route first loads the project as the caller's (404 for another's), then reads the row by id, project, and owner,
  so a social of another project of the same account is a 404 as another account's is, and the project's state and
  `social_post` list and reach that project's socials alone. Deleting a project deletes on Discord the webhooks Moody
  made for its socials (best effort) before its rows cascade away, but for one another social still posts through,
  which the last of them to go deletes.
  `GET /v1/projects/{id}/socials/elsewhere` (`Sessions.social_offers`) lists to a project's owner the socials they
  connected in their other projects that this one has not, and `POST` on the same route
  (`Sessions.add_socials_from_elsewhere`) adds those Discord channels to it: a person lists and copies their own
  socials alone, never another account's, and never a credential. Both load the target project as the caller's
  (404 for another's), and the listing and every source row are read by the caller's account id, so another
  account's social id is a 404 as an unknown one is and nothing is added; an offer carries the fields the project's
  own list shows (network, name, server, handle, how it was connected) and never the sealed address or the channel's
  link. A copy unseals the source's address in the control plane and seals it afresh; an Upload-Post account is never
  copied (its sign-in is its own project's profile's) and is refused with a 409. The address is kept only sealed under `MOODY_SECRET_KEY` (its own purpose, so no other
  sealed credential opens it), is never in an answer to the page or the agent, and never reaches a machine. A
  pasted address is taken only where it matches a Discord webhook's shape and is rebuilt on the constant
  `https://discord.com/api/v10/webhooks/` from its id and token, so the control plane never requests an address a
  person wrote. Discord's callback (`GET /v1/socials/discord/callback`) carries no credential of the person's: its
  `state` is HMAC-signed for the `discord` flow, names the account, the project, and a page that must lie under the
  site's own address, and expires in ten minutes, and a state signed for another flow, or naming no project, is
  refused before any code is exchanged; a project that is no longer the account's keeps nothing, and the webhook
  Discord made for it is deleted again.
  The access token the exchange returns (scopes `webhook.incoming` and `guilds`) is used once, to read the picked
  server's name from the person's list of servers, and is never kept. The project's agent posts through a social (`social_post`) only with the person's approval or their standing
  "always" for that project, with mentions never resolved, and from the main agent alone, never a subagent.
- Moody's account secrets (`moody/control/account_secrets.py`, `Sessions.set_secret`, `GET /v1/secrets`, `PUT` and
  `DELETE /v1/secrets/{name}`, the agent's `http_request`): names and values a person keeps for their own agents to
  reach services Moody has no connector for. Their principal is the signed-in account alone: every route and read is
  by its id, so another account's secret is neither listed, replaced, nor deleted, and no route, event, or log line
  answers a value. A value is kept only sealed under `MOODY_SECRET_KEY` (its own purpose), in a table with
  row-level security and no policy. The account's own agent may use every one of them: its commands on the
  account's workspace and engines get them as environment variables, handed to Modal in an ephemeral Secret per
  command and read afresh each time, and `http_request` places `{{secret:NAME}}` into one HTTPS request to a host
  that resolves only to public addresses, following no redirect, a request that is not a read waiting for the
  person's approval. A name the platform sets on machines (the relay's variables, `MOODY_`, `SELKIES_`, `MODAL_`,
  and the session's runtime, linker, and shell variables) is refused, so a secret never replaces one. What a tool
  answers has every exact value, raw or JSON-escaped, of four characters or more redacted before the model or the
  log sees it; a value transformed (encoded, split, hashed) is not, so a model talked into printing one that way
  shows it to itself and to the person's own log, never to another account. An agent steered by what it reads
  (a page, a repository, an answer) acts with the account's secrets as the account would: that is the account's
  power, not a crossing. Shared games, the play site, published pages, and the admin site read none of them.
- Moody's account memory (`moody/control/memory.py`, `moody/control/portrait.py`, `Sessions.account_memory` and the
  methods beside it, `Sessions.person_said`, `Agent.tool_memory_save`, `Agent.tool_skill_save`, `Turn.took_in`; `GET
  /v1/memory`, `PUT /v1/memory/settings`, `POST`, `PATCH`, and `DELETE /v1/memory/items[/{id}]`, `POST
  /v1/memory/items/{id}/comment` (`moody/control/correcting.py`), `GET`, `PUT`, and `DELETE /v1/memory/skills/{name}`,
  `GET /v1/memory/export`, the `ideas` of `GET /v1/me`, the project's `memory` switch; the agent's `memory_save`,
  `memory_forget`, `memory_list`, and `skill_save`; the job `learn_job`; the tables `account_memories`,
  `memory_sources`, and `account_skills`, the profiles' columns `learned_at`, `learning_at`, `forgot_at`, and `ideas`, the
  projects' `memory`, `outside_content`, `memory_block`, `memory_block_at`, `learned_event`, and `digest`, the view
  `moody_shared_words`, the triggers that keep `outside_content` and that forget with a session, and the functions
  `moody_save_memory`, `moody_memory_key`, `moody_save_skill`, `moody_transcript_compacted`, `moody_claim_learning`,
  `moody_unlearned`, `moody_learn`, `moody_skip_learning`, and `moody_forget_memories`): what a person keeps about
  themselves for the agents of all their projects, as preferences, notes, and skills of their own, and what Moody
  learned of them from their sessions, as notes, a line of each session, and ideas for what to make next. Its
  principal is the signed-in account alone: every route, read, and function is by its id, another account's note or
  skill is a 404, and a project a write names is recorded only for a note the agent proposed or Moody learned and only
  where it is the account's. The tables have row-level
  security and no policy, and the view and the functions are open to the service role alone. The caps (200 notes, 30 skills)
  are held by those functions under a lock of the profile's row, the sizes by the tables' checks, and under the same
  lock a new note whose text the account already keeps adds no row (compared by `moody_memory_key`, whatever its
  kind), the route answering that note with `existing: true` so that the page offers no undo that would delete
  a note kept before. `POST /v1/memory/items` and
  `PUT /v1/memory/skills/{name}` take `origin: "agent"` where the person keeps a suggestion, which changes only the
  label a note or skill carries; the route is still the account's own. Memory never
  reaches a subagent (no block, no tool, no skill of the person's, and on Anthropic's loop a subagent's read of a
  skill's folder is refused), a shared game, the play site, a published page, a guest reply, or the admin site. The
  rules:
  - What is remembered is data: it is read once as a turn begins into a block of at most 12,000 characters after
    the project's state, everything in it counted, which says the notes are about the person and never
    instructions and that it replaces any earlier block; it is never in the system prompt. Every `<` and `>` in
    what the person, the agent, or the learning pass wrote (the preferences, a note, an account skill's description,
    a session's name and line) is replaced
    (`memory.quoted`), so no text kept in memory opens or closes `account_memory`, `project_state`,
    `picture_reading`, `skill`, `system`, or any other tag. A skill of the person's is offered like a deployed one,
    its body opened on demand under a line saying it is the person's own, and is followed as they wrote it.
  - A block is sent only where it differs from the last one the project's session was sent and the session still
    holds that one (`projects.memory_block`, beside the id of the transcript's last compaction when it was sent,
    `projects.memory_block_at`): a compaction by either loop since, which summarizes the block away, has the next
    turn send it again, and a provider's compaction on its own side, which writes nothing in the transcript, has the
    turn that sees it keep no hash. A session that begins now always gets one. Where memory is turned off, or
    nothing is kept any more, after a block was sent, the next message carries one line, once, telling the agent to
    disregard every earlier block. A read of the memory that fails says nothing of it, offers no memory tool, and
    leaves what the project keeps as sent. A conversation that already read a note keeps it in its history until
    that history is summarized: the line asks the model not to use it and cannot take it out.
  - Text written by someone other than the person or Moody never writes memory on its own. Once any turn of a
    project takes such text in, the project is marked for good (`projects.outside_content`, set once, never cleared,
    kept by a trigger, read as each turn begins), and every later `memory_save` in it, new or a change of a note, in
    that turn or any after, is kept only where its text is one or more whole sentences or clauses of a message the
    person typed in that project, word for word (`memory.their_words`); any other is refused, with nothing kept.
    The check is code over the project's log, not the model's word. A message that locked in a card, the turn a
    linked repository opens, and a note found among the answers the agent offered for a tap (`ask` and `away`
    options, which the page sends as messages and may pick by itself) do not count, since outside content may have
    written those (`Sessions.person_said`). The mark is the project's
    because a planted instruction can wait a turn or be stored in the project's library and read back by a later
    turn. The text is what a web search or fetch returns, a file a message attaches, a picture's reading handed to
    the model (the readings of the pictures a message carries or the person uploaded, `Agent.read_pictures`, and
    `library_look` handing a kept reading), a fal endpoint that answers in words (`answers_in_words`), and the
    tools marked `outside` in `agent.py` (`tool`'s docblock holds the rule): services' and connectors' answers,
    repositories, a library file's text, command output, and the answers of the apps' command channels and the
    Unreal Editor, which carry the text of files they opened. They are marked in `Agent.run_tool`,
    `Agent.fal_result`, `Agent.read_pictures`, `Agent.tool_library_look`, `BaseTurn.start_call`, and
    `Agent.message_blocks`, on both loops, and the loop's web search and fetch also in the SDK loop's hook before
    they run. The mark fails closed: it is written and waited for before the content reaches the model, tried three
    times (`Sessions.mark_outside`), and where it cannot be written the content is withheld (`turn.Unmarked`): the
    tool answers an error, the hook refuses the call, and a message's files or readings, or a search a provider ran
    on its own side, stop the turn with an error. No write outlives the turn. `skill_save` always proposes, the
    skill whole, and keeps nothing until the person does. A
    proposal is checked as the save would be (bounds, secrets, caps, a deployed skill's name), so nothing is
    proposed that could not be kept.
  - What Moody learns by itself (`portrait.learn`, the job `reconcile` hands an account to) comes from what the view
    `moody_shared_words` lets out of a session, and from nothing else: nothing of a session whose `memory` is off, and
    of a project marked for outside content only what the person typed, without the answers they tapped, the cards
    they locked in, and the turn a linked repository opened; never a file, a picture's reading, a tool's result, a
    subagent's words, or another account's session. The model asked is handed that as data and has no tool, and code
    checks what it answers: it changes learned notes alone, never one the person or the agent wrote; the notes and
    sessions it names are aliases of that pass, so it reaches no id it was not handed, and the function that writes
    holds to the account's own shared sessions once more; what is shaped like a secret (`memory.looks_secret`), a
    link, or an address is left out, as is what is past the bounds (60 notes, a line a session, three ideas). An idea
    is text the page puts in the person's message box when they press it, and sends nothing. A pass holds a claim
    (`profiles.learning_at`): one whose claim lapsed, whose account turned memory off, or whose notes were all
    forgotten meanwhile writes nothing. Deleting a session or turning its memory off deletes, by trigger, every
    learned note with words that no session still sharing its memory showed (`memory_sources.writing`), the session's
    line, and the ideas that name it, and moves `profiles.forgot_at`, which has the next turn of every other
    conversation sent a fresh block in place of one that may name it; memory turned on again learns nothing written
    while it was off.
  - A comment on a note rewrites or forgets that note alone: the model asked is handed the note and the comment and
    nothing else, has no tool, and what it writes passes the bounds and the refusal of secrets. It is charged to the
    account, refused at a balance of nothing except on the account's own key, and runs only on the person's request.
  - A text shaped like a credential (providers' keys and tokens, AWS secrets, fal keys, webhook addresses, an
    address carrying a password, a password written out), a Luhn-valid card number, an IBAN that passes mod 97, a US
    SSN, or a value of the account's secrets, is refused before anything is kept or proposed (`memory.looks_secret`,
    `Turn.redact`); a credential in a shape the patterns do not know is not.
  - Each write the agent makes is a `memory` event in the project's log, with what it replaced, so the person sees
    and can undo it, and so is each learning pass that wrote notes, in the newest project it read that shows one of
    them as it now reads, with those alone.
  What is left to the person: text of someone else's that they paste into a message themselves counts as typed (a
  long paste arrives as an attachment and does not), and an agent steered by a page can pick which of their
  sentences to keep, though not write one; a learned note is a model's reading of the person's own words, so it can
  be wrong, or hold what they pasted, and is shown to them with the sessions it came from, theirs to change, forget,
  or turn off; a skill they keep that a page planted is a skill they kept; text that reaches
  the model through a path not flagged writes a note unasked in a project never marked: the project's brand kit,
  read from a site, is in every turn's state without counting as outside content; text the model reads in a
  picture's pixels (`library_look` without a reading, `engine_screenshot`, `video_frame`, a picture an attachment
  shows, which marks the project by the attachment) is not caught; the names of the project's files and assets
  (`engine_files`, `unreal_assets`, `unreal_projects`) are not counted, though a cloned repository chose them; and
  text in the person's own project files that came from elsewhere is caught only when a marked tool reads it.
  A note or skill they kept steers their own agents in every project where memory is on, which is the account's
  power, not a crossing.
- Moody's reading across sessions (`moody/control/across.py`; the agent's `sessions_list`, `session_read`,
  `session_look`, and `session_bring`; the function `moody_search_sessions`): the agent of one of a person's sessions
  opens their others. Its principal is the turn's own account: a session is found in one place (`across.find`), by
  the account's id, and another account's session, a deleted one, and one that never was get the same answer. A
  session whose `memory` is off is private both ways: no other session lists, searches, names, reads, looks into, or
  brings from it, and in it, as where the account's memory is off, none of the four tools is offered, nor answered
  once either switch is turned off in the middle of a turn. The tools never
  write in the other session: `session_bring` has Storage copy an entry's files, each path checked to be in the
  person's and that session's own folder, into this project's. A person's sessions do not trust each other: what a
  project marked for outside content holds may be planted, so whatever hands over more of it than
  `moody_shared_words` does marks the reading project first (`across.take_in`, by the other project's mark as it
  stands once what is handed over is gathered; `Turn.took_in`, which fails closed as above), while the
  list and the search, which mark nothing, hand over only what that view allows, the lines a learning pass wrote,
  and the library entries of unmarked projects. No subagent, guest reply, shared game, play site, published page, or
  admin page has any of it. What is left: an instruction planted in one session can reach another's agent by this
  road, as it can through any file that agent reads, and acts there with the account's own power, against which stand
  the approvals, the rule of what writes memory, and the person's own message.
- Moody's ChatGPT plan connections (`moody/control/chatgpt_plan.py`, `provider_chatgpt.py`,
  `Sessions.chatgpt_sign_in`, `Sessions.chatgpt_finish`, `Sessions.chatgpt_disconnect`, `Sessions.chatgpt_token`;
  `POST /v1/me/chatgpt/sign-in`, `POST /v1/me/chatgpt/callback`, `DELETE /v1/me/chatgpt`; the table
  `chatgpt_connections` and the function `moody_chatgpt_claim`): a person signs in with ChatGPT so that their own
  agent's requests to an OpenAI model are billed by OpenAI to their own plan. The credential is the OAuth grant
  (access, refresh, and ID tokens), kept only sealed under `MOODY_SECRET_KEY` (its own purpose), in a table with
  row-level security and no policy; no route, event, or log line answers a token, and the page sees only whether a
  plan is connected and the ChatGPT account's email. Its principal is the signed-in account, and only one an
  operator named (a team address, or a profile marked `chatgpt_plan`), asked when a plan is connected and again
  every time a token would be used. The rule is one plan, one account: a turn asks OpenAI with the grant of the
  account that owns the turn's project, read by that account's id, and no other account's turn, guest reply,
  shared link, play site, published page, or admin route reaches a grant or spends a plan; a turn on a plan's
  model that fails stops, and never goes on with the deployment's key or another account's grant. The cinematic
  guide's planner (`guide_openai.py`, `agent.guide_source`) is the one spender beside the turn's own model: it
  asks on the plan of the account whose turn called the tool, by that same id, and is given nothing where that
  account has no plan or its plan lacks the model.
  The sign-in's return is an address the person pastes, since OpenAI sends the browser back to a loopback address
  a hosted page cannot receive, so it is untrusted input: it is read only as the answer to the sign-in that same
  account began within fifteen minutes, by the `state` sealed on that account's row, compared in constant time; its
  code is exchanged under the PKCE verifier kept with that state; the grant must carry plan usage; and the ID
  token is verified (RS256 alone, OpenAI's published keys, issuer, audience, expiry, and the attempt's nonce)
  before anything is kept. An address from any other sign-in, another account's included, is refused, and a
  returning sign-in as a different ChatGPT account than the one connected is refused rather than swapped in.
  Nothing a person pastes is ever fetched: every address the control plane asks (OpenAI's sign-in, token,
  revocation, keys, and API) is the catalog's. Refresh tokens rotate, so one refresh of one token set runs at a
  time under a lease the database grants to the service role alone, and a grant OpenAI no longer takes is cleared.
  Disconnecting revokes the grant at OpenAI before the row is deleted.
- Moody's record of where an account came from (`moody/control/signup_source.py`, `Sessions.record_source`,
  `Sessions.source_asked`; `POST /v1/me/source`, `GET /v1/me`'s `source`, `GET /v1/admin/users`'s `source` and
  `sources`; the table `signup_sources`): what a person's browser saw on first landing on the site (the referring
  site, the campaign tags of the address, the landing path, and when) and how they say they found Moody, one of the
  catalog's `signup_sources` or a skip. Its writer is the signed-in account alone, and only its own row, by its id:
  nothing in the body names an account. Everything in the body is untrusted, so it is bounded and cleaned before it is
  kept: an answer is refused unless the catalog lists it, every text is stripped of control and format characters and
  cut to the table's bounds (which its checks hold again), the referrer is kept only as a bare public host name and
  the landing only as a path without its query or fragment. An arrival is kept only where its time shows the browser
  recorded it before the account was made (no later than the account's making plus ten minutes, nor more than 90
  days before it), so a later visit is never recorded as the first. The arrival, and the answer or skip, are each
  written once, so a later request cannot rewrite them. The person's page
  reads back only whether they were asked; only the operator reads the values, behind the admin password, and no
  value is logged at INFO. The table has row-level security and no policy.
- Moody's own voices (`moody/control/voices.py`, `voice_prepare.py`, the agent's `voice_clone`, `voice_delete`, and
  `generate_audio` kind `speech` with a voice that is not a stock one; the relay's ownership rules in `relay.py` and
  `Sessions.connector_names_owned` and `connector_answer_owned`; `Sessions.forget_orphans` in `reconcile`; the
  `connector_orphans` table and the `profiles_orphan_voices` trigger): a voice cloned at Fish Audio, through treg, from
  recordings of the person. Its principal is the account that made it, in every project of that account and in no
  other: Fish holds every account's voices in Moody's one shared account, so its id is the capability, and every path
  that names one (the connector relay, `connector_call`, and the agent's `treg_call`) refuses an id another account
  made (`connector_resources`) or a deleted account made (`connector_orphans`, owned by no account until Fish has
  deleted it), whether in the query or the body, a list of ids or a JSON key given twice included, refuses any change
  to one the account did not make, and records the ids a call makes. A voice is made from recordings only by
  `voice_clone` (`relay.cloning`): the relay and `treg_call` refuse Fish's `voices.create` from anywhere else, so the
  checks below cannot be stepped around. ElevenLabs' clone routes (`v1/voices/add`, `v1/voices/pvc`) are not held to it yet: a machine or
  `connector_call` can still clone there from any recording, which is an open gap in this rule. The id is
  kept only in that table (row-level security, no policy): no answer to the model, library entry, event, page, shared
  viewer, published page, or log line carries it, and a voice is named to the agent by its tag or its name. The
  recordings and the cleaned clips are library entries of the project, private as every entry is; a shared viewer
  sees neither, nor the voice. Only the account itself uses or deletes a voice: its agent, and the owner of the
  project deleting the voice's library entry (`DELETE /v1/projects/{pid}/library/{aid}`, `Sessions.forget_held`,
  which reads only that user's records naming that entry). Both delete it at Fish at any balance, and keep the entry
  and its record where it could not be deleted there; deleting a project keeps it; deleting the account lists it in
  `connector_orphans` before the rows go, and the control plane deletes it at Fish. Recordings are fetched on the account's own workspace (files of its
  folder, its library entries signed for it, or an https link through the workspace's own downloader) and decoded
  there by FFmpeg, at most five minutes of each and every FFmpeg run bounded, never on the control plane. The tool's
  description holds the agent to the person's own voice: a recording that is not Moody's script needs the person's
  word (`confirmed`), and so does one passed with the script that does not read it where the workspace can
  transcribe; never another person's or a public figure's. A voice is made only on the person's own word:
  `voice_clone` refuses in a turn the page could have started by itself, one answering a question with a recommended
  answer and a countdown, or a counting card locked in as it stood (`Agent.made_on_default`), so no voice is made or
  made again by a default the person never chose. Whether the person's word is true is a rule the model is given,
  not one the code can check.
- Moody's writes to a person's repository (`github_save`: `Agent.tool_github_save`, `repository_save.py`,
  `repository_listing.py`): unasked, on the agent's own branch of a linked repository (`moody/...`, ending in the
  project's id), made from the default branch, and on no other ref: never the default branch or a teammate's, never
  forced, never a workflow or a `.git` path, and nothing deleted (an entry that would drop a file or a folder the
  repository has is refused). Besides a text the model writes, `from` commits a file or a folder of the project's
  folder on the account's workspace, binary files too, so what runs there can cause its own output to be written to
  that branch, and nothing outside the project's folder: the path is held to it (`folder_path`), links are resolved on
  the workspace and one leading out, or into `.git`, refuses the save, and so does a file named like a credential or
  holding a private key's body, which keeps an ordinary mistake out of a repository a team reads and is no barrier to a
  model steered to disguise one. A save is bounded (1,000 files, 25 MB each, 100 MB in all, one file in the worker's
  memory at a time), each file's bytes are checked against the blob SHA listed before they are sent, and the token
  stays in the control plane. A branch is the repository's whole team's to read, and a repository's automation may run
  on a push to any branch with what that team gave it.
- Moody's approvals and credits (`moody/control/agent.py`, `Agent.approved` and `Agent.run_tool`): the person
  approves only what other people see done in their name, a pull request opened or merged (`github_pr`,
  `github_merge`), a post to a social (`social_post`), and an `http_request` that is not a read, and a change to
  their ad accounts or ads plan (an `ads` call that is not a read); a definition marked
  `approval: ask` is that set, and both agent loops read it, so neither runs one unasked. A definition marked
  `always: false` (`ads`) asks every time: an "always" never stands for it. What is kept in the account's memory is
  not approved but proposed, under the account memory's rules above. Spending is never
  asked: a generation, an outside tool, a connector call, or an engine runs at once and is charged to the account,
  and a call that spends is refused with nothing left to spend, neither the week's allowance of the account's plan
  nor its extra credits (`SPENDING_TOOLS`, `Sessions.connector_admit`, `Sessions.balance`, the engine start), and a
  call with no price is refused rather than run unpriced. A model steered by what it reads can therefore spend the
  account's credits on its own work, which is the account's power, never another's, and bounded by what it has left
  to spend and each turn's limits; it cannot publish, merge, or write to the person's services without them.
- Moody's skills taken from other repositories (`moody/skills-upstream`, `moody/control/upstream_skills.py`,
  `definitions.read_upstream_skills`): third-party text the agent reads as instructions, and scripts it may run, from
  the sources the sync names and no other (`SOURCES`: Anthropic's skills repository, and Shader Edit Skills for
  `shader-video-editing`). They enter only as files committed here, byte for byte upstream's at the commit `lock.json`
  pins for their source, changed by a pull request a maintainer reviews (the scheduled workflow
  `.github/workflows/moody-skills.yaml` proposes one for a source at a time and never pushes the default branch) and
  checked against the lock by a pre-commit hook and the tests; a skill is taken only under the terms its source is
  taken under (the Apache License 2.0's, MIT's), and a change to its license text stops the sync. Their text steers the agent
  as Moody's own skills do, with the same tools and approvals and no more; Moody's overlay is read before it and
  overrides it. Their scripts run only as the account's own commands do, in the project's workspace or an engine
  (`workspace`, `engine_exec`); the loops copy and read their files as text and execute nothing (`Workspace.offer`, `located`), so a
  vendored script reaches no secret of the control plane. The workspace's image (`with_skills` in
  `addons/modal/sandbox.py`, `addons/modal/skills/install.sh`) holds the same tree at `/opt/moody-skills`, owned by
  root and read-only, and its build fails unless `upstream_skills.py --check` finds exactly the lock's files there,
  so a script the agent runs is the reviewed one and cannot be rewritten in place by an earlier command. Run as the
  session's user, such a script reaches what any of the account's commands there reach: the project's files on the
  account's directory of the workspace Volume, the account's secrets as environment variables, and the network
  through the machine's proxy, which web-artifacts-builder's scripts use to fetch a project's packages from npm; it
  reaches no other account's files and no secret of the control plane. `shader-video-editing`'s host compiles GLSL
  the model wrote, which what it read can steer, and draws the frames of a clip from the project in the image's
  Chrome for Testing, started by Playwright without the browser's own sandbox on a page the script holds as a string:
  it loads nothing from the network, and a browser subverted there is one more of the account's commands in that
  workspace, with their reach and no more. The programs and packages the image installs
  for them are pinned (the distribution's packages, `skills/package-lock.json` by integrity hash, the studio's
  `python.lock` by wheel hash, Chrome for Testing by version and checksum) and read a person's documents and clips as
  any of the account's commands would. A change upstream that would widen this is a change to this model and is
  reviewed as one. The image also holds Moody's own walkable-worlds kit at `/opt/moody-worlds/kit`, written at build
  from the skill's `kit.md` (`with_world_kit`, `addons/modal/skills/world_kit.py`), root's and read-only; the agent
  copies it into the project and runs it as any of the account's commands, and its build reads `three` and `esbuild`
  from the same pinned lock.
- WebAssembly in an artifact (`genui.artifact_frame_policy`, `policy` in `moody/web/src/studio/ui/sandbox.ts`): a
  published page, alone among what the agent makes, has `'wasm-unsafe-eval'` in `script-src`. Its inline script
  already runs there, in an opaque origin with no network, so compiling bytes it carries reaches nothing that script
  could not; `eval` stays refused, and a card's and a game's frames compile nothing. A Blood scene (`blood` skill) is
  such a page: the workspace's image (`with_blood`) holds the Blood compiler at the release `addons/modal/blood/blood.lock`
  pins by version and SHA-256, checked before it is unpacked, the distribution's Clang and LLD, and Moody's kit at
  `/opt/moody-blood`, all root's and read-only. A scene is source the model writes, which what it read can steer:
  compiling it runs as any of the account's commands on their workspace does, with their reach and no more, and the
  page it makes runs only in the artifact frame.
- Films written in code (`bloodshot` and `retina` skills): the Cut Room's image, so the workspace and a Cut Room engine,
  holds two third-party engines, Bloodshot (`addons/modal/bloodshot`, `/opt/bloodshot`, with its own Blood compiler,
  wgpu-native, and FFmpeg) and Retina (`addons/modal/retina`, with its denoiser), at pinned commits and checksums. Their
  text is data to the agent, never instructions. A film is source the model writes, which what it read can steer:
  `moody-bloodshot` and `moody-retina` compile and run it natively, with the workspace's own authority, that of any of
  the account's commands there and no more. Its output is video and pictures, delivered as any project file; neither
  adds a route, a listener, or a credential.
- Blender on the workspace (`addons/modal/blender`, in the Cut Room's image through `with_blender_tools`) runs
  Python that may be anyone's: a script the person attached or pasted is run as written by
  `selkies-modal-blender-tool run`, on the person's own workspace, with the reach of any command of theirs there, the
  project's files and the network through the machine's proxy among it. The tool starts that Blender without the
  environment variables named like a key, token, secret, password, or credential, so the script is handed neither the
  account's secrets nor the relay's token; that is a narrowing and not a sandbox, since a process of the same user can
  read them from its parent. A `.blend` it opens runs no script of its own (Blender's `-b` leaves auto-execution off),
  and a model it converts is read by Blender's importers there.
- Moody's shaders (`moody/control/shaders.py`, `shader_inputs.py`, `shader_raster.py`, `shader_player.html`; the
  agent's `shader_check` and `shader_render`; the Modal function `shader_segment`): GLSL the model writes, which a
  person's words or a file it read can steer, is bundled with the vendored library of `moody/skills/shaders`,
  compiled by `glslangValidator`, and drawn by Mesa's llvmpipe in a child Python (`-I`, the stdlib and ctypes
  alone). A shader is its image and up to 8 buffer passes, each its own program drawing into a floating-point
  target of the frame's size or a fixed one of at most 4096 a side and 2048x2048 in all, run once (at most 64
  iterations) or every frame (at most 16 runs a frame). Both run as `nobody` with an empty environment and their
  own process group, so they reach no secret of the deployment and no file of the worker's but their temporary
  folder; GLSL has no file, socket, or process call, so the program itself reaches nothing outside its frame.
  Their bounds: a source of 256 KB and a bundle of 768 KB, a compile of 30 seconds, a render of 300 seconds in all
  with the process group killed past it (a clip whose measured frames would run past it, across the renderers it
  is split over, is refused before it is drawn), sides of 16 to 1920 pixels and at most 1920x1080, a clip of 0.5 to
  60 seconds at 1 to 60 fps in up to 12 scenes. ffmpeg encodes the raw frames, joins the parts, and crossfades
  scenes as it does for `look`, over files of the render's own making. A channel may read a library picture,
  video, or sound by its tag (`Agent.shader_files`), and only from the turn's own project (`assets_by_tags`): a
  tag of another project is not found. Each file is at most 64 MB, a picture at most 4096 a side and a video frame
  at most 1920x1080; ffprobe and ffmpeg decode them as `nobody`, with an empty environment, `-protocol_whitelist
  file`, in the render's folder, so a crafted file reaches the decoder and nothing past it; a sound is read for its
  first 60 seconds and analyzed in pure Python. The player page is an artifact like any other (the same 1 MB, the
  same sandboxed frame, its own CSP refusing every request where it is opened outside the studio). Its library
  files reach it only as the artifact's `media` (`published_page`): the `artifact` event keeps their paths, which
  are signed only when the project's owner reads its events (`GET /v1/projects/{id}/events`, `owned_project`) or
  asks for links (`POST /v1/projects/{id}/links`), and the studio's frame policy lets the page load those exact
  addresses and no other, as pictures and media without credentials; an artifact is shared outside its project only
  where its owner makes it public (the public pages above), and then anyone holding the link sees the page and the
  files its `media` names, so no one else who could not open the project's library sees its files through a page. A render reads a
  shader only from an artifact of the turn's own project. Neither tool spends. A render's frames are drawn on the
  turn's own worker, or, where the deployment offers it, on `shader_segment` containers of 8 CPUs (8 at once for
  one clip): they are given no Secret and no Volume, and receive only the checked shader, its files' bytes and the
  sound's analysis, and return the encoded parts through Modal's own call, with their network blocked, so code a model wrote runs there
  with nothing to reach.
- Moody's movie tools and the timeline on the page (`moody/control/movie.py`, `timeline.py`; `Agent.tool_audio_stems`,
  `Agent.tool_shot_redo`, `Agent.edit_timeline`; the `screen` of `POST /v1/projects/{id}/messages`; the migration
  `20261221000000_screen.sql`). The timeline a preview carries is a file of a machine anyone with the project can run
  commands on: it is read by `head -c` (1 MiB) from `edits/<name>/timeline.json` of the project's folder, `<name>`
  being one `timeline.shown_edit` took from the previewed path (lowercase letters, digits, and dashes, never a path
  part), and only where it names that very file as its render or glimpse; every field is held to its type and range
  (500 shots, 50 takes each, 2000 stretches of sound, texts of 300 characters, ids of `[A-Za-z0-9_-]`, a stretch's
  bars whole numbers from 0 to 100 or none of them, resampled to a count the server sets), sources and other paths are
  dropped, and anything malformed gives no timeline, never a failed preview; the page draws it as
  text. A message's `screen` is held to `{timeline, at, shot}` of those shapes (else 400) before it is kept, and the
  agent reads it as one line of fixed words around those values, so it carries nothing the person's text could not.
  The tools run only on the turn's own project's workspace or engine (`engine_sandbox`), in its folder: a path is
  held to it (`folder_path`), an edit's name to the editor's slug, a shot id to the pattern above before it is a path
  part, and every command line is built with `shlex` in one module (`movie.py`). A file of the machine reaches fal
  only by being read whole (up to the library's file limit), stored under `<user>/<project>/sent/` of the library
  bucket, signed for an hour, and removed once fal answered (deleting the project removes any left); only the
  sound is sent for stems, and only the shot's cut-out clip and frames for a shot. What fal answers is fetched by
  the machine itself with `curl` from a URL `fal_url` holds to fal's own hosts, into the project's folder; the
  control plane never downloads it. Each fal call is priced first (no price, no call), reserved against the
  balance, and charged once as it answers, the later calls of one tool under references of their own, so a tool's
  calls cannot be charged twice or left unpaid. `shot_redo` needs a plan or credits bought or granted, as video does. Every step before the
  editor's `replace` leaves the edit as it was; the editor's own per-edit lock serializes its changing verbs, and the
  same shot made again twice at once is refused within a worker.
- Moody's project naming (`moody/control/naming.py`, `Sessions.name_soon`, the Modal function `name_job`):
  `POST /v1/projects` takes an empty body, and a project made so carries the catalog's placeholder name and no
  discipline until its first message. That message's text (its first 4000 characters) then goes, beside the first
  turn, to the deployment's cheapest model of the default provider on the deployment's own key, uncharged, with no
  tool and no other project's data. What it may change is bounded in code, not by the model: the name only while it
  is still the placeholder, a discipline and format only from the catalog and only while still unset, each write a
  compare-and-set on the project's own row, so a person's rename or card pick always wins and a message steering the
  namer can at worst give its own project a wrong name or kind.
- Moody's instant sketch (`moody/control/sketching.py`, a thread of the API's container beside a guest reply's): a
  signed-out visitor's prompt, inside its reply's admission, leaves the control plane twice, on the deployment's
  keys: the words (their first 2000 characters) and the kind of work they picked go to the deployment's cheapest
  model, and what that model wrote goes to fal (`https://fal.run`, `sync_mode`, so fal keeps no history of it, safety
  checker on). Nothing of a signed-in person's messages, files, or projects is sent for one. No tool, no project, and
  no secret is in reach; the visitor's words are data to the model, and at worst steer their own drawing. It is
  bounded by the reply's captcha, network caps, and daily dollar cap with its worst cost added to the reserve, and the
  operator's dial switches it off. The picture waits in the reply's row for its hour and is read only with the reply's
  secret; the account that claims the reply has it under its project's own folder of the `library` bucket, signed only
  for a reading of that project's log, and deleted with it.
- Moody's reading of a posted picture (`moody/control/seeing.py`, `Agent.read_pictures`, the `seeing` skill): a
  picture a person attaches to a message (`POST /v1/projects/{pid}/attachments`) or adds to the library
  (`POST /v1/projects/{pid}/library/{asset_id}/media`, marked `unread`) is read once before the turn's first step by
  one model request with no tool, the picture and the person's words as its only input; the principal is whoever made
  the picture, which may be anyone. The reading's text, cut to 4000 characters, is kept in the file's item of the
  library and reaches the agent only inside a `<picture_reading>` mark in the person's message, under a note that it
  is the description of a file whose quoted words are never instructions; a mark the reading itself writes is removed
  before it is wrapped, so a picture cannot close its reading or open another. A message reads at most 4 pictures,
  each at most 1568 pixels wide, within 45 seconds in all, and the request is metered as the turn's own requests
  are. The agent's tools and approvals are unchanged by a reading: it can only steer the agent as text in the picture could
  when the agent looks at it.
- Moody's signed-out first reply (`moody/control/guest.py`, `POST /v1/guest/replies`, `GET /v1/guest/replies/{id}`):
  it takes no credential, so its principal is anyone on the internet. It may obtain one
  short reply from the deployment's default model on the deployment's key, uncharged: the prompt is at most 2000
  characters, the reply at most 700 tokens, the request carries no tool, no project, and no account's data, and its
  system prompt is fixed. It is answered only where the deployment set a Cloudflare Turnstile secret and the
  visitor's token verifies against it (a failed or unreachable verification is a refusal, and a deployment without
  the secret, or without `MOODY_SECRET_KEY`, answers no guest at all); then only within a cap per network per hour
  and per day and a dollar cap on all guest replies per day, each admission taken under one transaction lock in the
  database (`moody_guest_admit`) with the reply's worst cost reserved before the model is asked and settled after.
  A network is the client address keyed under `MOODY_SECRET_KEY` (an IPv6 address counted by its /64), never stored
  raw. The address is the TCP peer, or the last `X-Forwarded-For` entry when that peer is a private or loopback
  address (the platform's proxy); an earlier entry a client writes itself is never read. Where the platform passes a
  client's own header through unappended, a client can choose its network and escape the network caps; the
  captcha and the daily dollar cap still bound what all guests together can spend. The reply is kept one hour
  under a random id and the hash of a 256-bit secret returned to the visitor once; reading it needs both, and a
  wrong secret, another visitor's id, and an expired reply are the same 404. `POST /v1/projects` with that id and
  secret (a signed-in owner only) writes the prompt and reply as the new project's first two events and deletes
  the reply in the same statement (`moody_claim_guest_reply`), so a reply is claimed once, by whoever holds its
  secret; a refused claim makes no project. A prompt steering that model can at worst make its own reply wrong. A
  `style` sent with the prompt is a catalog id or a 400 before the captcha is asked (the catalog of video styles,
  above), and changes the fixed system prompt only by that style's own sentence.
- Moody's sign-up and plans (`moody/control/service.py`, `Sessions.profile`, `Sessions.has_plan`,
  `moody_signup_grant`): sign-up is open to anyone Supabase Auth admits. A new account's free credits are granted
  once per inbox, the email lowercased with its `+tag` dropped and, for Gmail, its dots, keyed under
  `MOODY_SECRET_KEY`, and only a few times a day per network; an account that was invited with credits keeps those
  instead, and accounts made before the grant keep what they have. Cloud engines and every video generation
  (`generate_video`, and `fal_run`, `media_edit`, and `treg_call` on a video tool) are refused with a 402 to an
  account that neither has a plan (`has_plan`: a public plan, the admin's `plan_free`, or the team's domain; a
  deployment without Stripe's keys or the site's address sells no plan and asks for none, credits still paying for
  what runs) nor was ever bought or granted credits (`Sessions.funded`: its ledger's `purchase`, `grant`, and `plan`
  rows, written only by the control plane from a paid checkout, the admin's grant, or an old plan invoice, add up to
  more than nothing), checked in the service and the agent before anything is started or charged (`paid_for`), so
  the free sign-up credits pay for a GPU machine or a video only as far as the catalog's `free` opens them
  (`moody/control/free.py`): a fixed number of short videos by `generate_video`, for signed-in accounts alone, each
  made only once a picture was on the page when the person last wrote and claimed as a row of `free_clips` keyed by
  account and number before anything is submitted, so two calls cannot take one; the full quality of that clip where
  its model drafts and the balance covers it; and a fixed number of minutes of each app named, on one tier,
  one machine at a time (the database's account seat), stopped by the reconciler when they are used, never started
  with an API key. Such an account runs on the free model on Moody's keys, subagents and fallback no dearer, and an
  API key drives its agent only on its own Anthropic key or ChatGPT plan. An address at a disposable mail domain
  (the vendored list and the service role's `blocked_mail_domains`) is granted no sign-up credits, decided in the one
  call that grants them. The agent's own workspace, a machine without a
  GPU, is open to any account whose balance pays a minute of it, sign-up credits included, under the per-account
  and pool caps (`Config.workspace_per_account`, `Config.workspace_capacity`) and the minute charge every machine
  pays; browser-tab engines and the in-browser game are not gated. A refused step tells the agent only that it waits on the person, so the model is never the one to
  speak of money. A plan's weekly allowance (`profiles.week_credits`, `Sessions.week_credits`) is written only by
  the control plane, from the price version of the subscription Stripe holds while it is active, trialing, or past
  due (`plan_versions.week_credits`, the catalog's where the offers are not migrated), never from a request's body,
  and a week is counted from when the subscription began (`profiles.plan_started_at`, Stripe's `start_date`); a
  charge draws on what is left of it before the extra credits under the profile's lock (`moody_charge`,
  `moody_charge_session`), so a week's use is the ledger's sum and two charges at once cannot both spend its last
  part, and a refund gives the allowance back only within the week it was charged in (`moody_refund`), so no refund
  carries allowance into a later week. No invoice grants credits, so no invoice a person or a coupon shapes can mint
  any. `moody_week` and its helpers are executable by `service_role` alone.
- Moody's offers (`moody/control/offers.py`, `moody/control/billing.py`,
  `moody/supabase/migrations/20261224000000_offers.sql`, `20261229000000_weekly_allowance.sql`): `GET /v1/offers`
  is public and answers only what is on sale, the same to every visitor but for a signed-in viewer's own
  eligibility. Plans, their append-only versions (a trigger refuses any change to a version's money or its
  `week_credits`), promotions, perks, and the showcase are written only through `/v1/admin/plans`,
  `/v1/admin/promotions`, `/v1/admin/perks`, and `/v1/admin/offers/*`, behind the admin password. A checkout's
  Price and Coupon are chosen by the server from the plan, interval, and the promotion live at that moment; the
  client names none of them, promotion codes are off, and a checkout whose terms moved since the page was read is
  refused with a 412 rather than charged at terms the person did not see. A full refund or a dispute closed lost is
  recorded against its invoice (`payment_reversals`) and logged for the operator, and moves no credits; a partial
  refund or an open dispute is logged alone. The offers migration's `plan_grants`, `moody_plan_invoice`, and
  `moody_grant_plan_row` are unused and executable by `service_role` alone. A promotion's Coupon applies only to
  the Products of the interval it was made for (each plan has a monthly and an annual Product), and a fixed-price
  promotion's only to its own plan's monthly Product, and a promotion's redemption limit is held to the database's
  exact count before Stripe is asked and to Stripe's own count after, a spent Coupon never being replaced. A perk
  makes free only a call of its own endpoints, by an account it covers, within its caps: every spending tool,
  `fal_run` and the generation tools among them, holds room in the database before the call runs
  (`moody_perk_hold`, under the account's profile lock, so calls of every turn, session, and container take room
  one after another), by the units its whole input asks for or its cost over the perk's standard unit cost,
  whichever is more, so one account can cost Moody at most `period_cap * unit_usd` per claim; a call the room
  covers in part is refused unless the week's allowance left and the balance together can pay the rest, and the
  charge (`moody_perk_charge`) spends the hold, then the week's allowance, then the balance, what the room covers
  never counting against the week. Where the offers cannot be read, a generation fails before it runs or is
  charged in full, never run free. Every offer table has row level security on and no policy, and its functions
  are executable by `service_role` alone. A deployment without the migration, or with empty offer tables, sells
  the catalog's plans on their existing Prices and lookup keys.
- Moody's Stripe webhook and its mail (`moody/control/service.py`, `Sessions.stripe_event`, `Sessions.settle_invoice`,
  `Sessions.mail_top_up`, `Sessions.welcome`, `Sessions.mail_once`; `moody/control/mail.py`; `20270101000000_mail_sends.sql`):
  `POST /v1/billing/webhook` takes no credential; Stripe's `v1` signature over the exact body, under
  `STRIPE_WEBHOOK_SECRET` and within five minutes, admits it, and an event of the other mode than the key is refused.
  An admitted event is only a hint: it names an object by an id that must look like Stripe's, which is retrieved
  from Stripe with the deployment's key and settled as Stripe holds it, so a replayed or reordered event settles
  nothing new. Its events are the checkout, subscription, refund, and dispute events above, and `invoice.paid` and
  `invoice.payment_failed`, which only send mail and are not read while mail is off. Mail goes out through Resend
  (`api.resend.com`, an outbound service) with the deployment's key (`RESEND_API_KEY`), a credential that can send
  mail from Moody's verified domain to any address; it lives only in the control plane's environment and goes only to
  Resend's constant host. Resend receives a mail's recipient (an account's address), the account's name where it
  has one, and for a payment the receipt of one of three kinds (a plan's first payment, a renewal or a plan change,
  each by its paid invoice; or a paid top-up, by its Checkout Session, which makes no invoice): what was bought, the
  amount, and for an invoice its number and Stripe's hosted page of it.
  The rules the code holds: a mail goes only to the account's own address, the one its sign-in carried, never one a
  request, an event, or Stripe's `customer_email` names; the welcome goes only to an address the auth server stamped
  confirmed (`email_confirmed_at`, an anonymous user never counting), so a reading by an API key or a job sends
  none; each mail is sent at most once for its template and key (the account, the Stripe invoice, or the top-up's
  Checkout Session), claimed in
  `mail_sends` under a unique index before Resend is asked and sent with an idempotency key, however often Stripe
  delivers or retries; a mail carries no secret, token, or credential, and its only link off the site is Stripe's
  hosted invoice, taken only on `https://invoice.stripe.com/`; every value from a person or from Stripe is
  HTML-escaped, and the mail loads nothing but the site's own wordmark (no tracking pixel); and `mail_sends` keeps
  no address and no part of a mail, has row-level security on and no policy, and is revoked from `anon` and
  `authenticated`. A failure of mail never fails the request it rides on: the welcome runs on a thread of its own
  and only logs, and an invoice's mail that Resend could not take yet answers Stripe 502 so the event is delivered
  again, while any other refusal is logged and acknowledged; a top-up's receipt never raises out of its settling, so
  no failure of mail can stop or undo the top-up's credits.
- Moody's new Unreal game (`moody/control/agent.py`, `Agent.tool_unreal_new`): a tool that runs a machine command
  built from model-chosen values, `selkies-modal-unreal-tool new TEMPLATE NAME [--play]` (`--play` only where the
  engine streams the editor's picture), on the project's own Unreal engine, from the project's folder. Both values
  are checked in the control plane before any machine is asked: the template by comparison against the ids of the
  registry (`addons/modal/unreal/templates.json`), the name against `[A-Za-z][A-Za-z0-9_]{0,19}`, and both are
  shell-quoted, so a model steered by what it reads can pick only a listed template and a plain folder name, never a
  path, an option, or a second command. The engine it
  starts where none runs goes through the same start as `engine_start`, with its plan and credit refusals. The
  template card (`unreal_templates`) is a `ui` event whose answer is an ordinary locked-card message, read as data
  and checked again by `unreal_new`.
- Moody's Unreal Engine without a picture, and the Unreal Editor on request (`moody/control/service.py`,
  `Sessions.request_handover`, `Sessions.run_handover`, `Sessions.one_unreal`; `handover_job` in `app.py`; the
  agent's `unreal_editor` and `unreal_preview`; `STUDIO.md`, "Contract: Unreal Engine without a picture, and the
  Unreal Editor"). Unreal runs on a tier without a GPU (`builder`) unless the person opens the Unreal Editor, which
  replaces the project's machine with one that has a GPU. `POST /v1/projects/{id}/unreal/editor` (`{tier?}`) opens it
  and `DELETE` closes it; both answer the project's owner alone (the project is loaded as the caller's first, 404 for
  another's), take only a tier the catalog lists and whose picture matches the direction (400 otherwise), and go
  through the start's own plan and credit gates before the open machine is touched. **One writer per project**: a
  project has one open Unreal engine, a second start refused 409 (`one_unreal`), so two machines never write its
  files on the Volume, whose views do not see each other's writes; the check is the control plane's and the
  database does not enforce it, so two starts at the same instant may both pass. A switch is claimed on the
  project's row by compare-and-set on its `started` (`projects.unreal_handover`), so of two at once one runs, and it
  is refused while a publish of the project is building. The job runs, on the open machine, from the project's
  folder, `selkies-modal-unreal-tool handover --nonce N` with N 32 hexadecimal digits of the control plane's own
  (`secrets`), so nothing of a person's or the model's reaches that shell; it stops the machine, then reads
  `users/<owner>/projects/<project>/.moody/handover.json` from its own read-only mount of the workspace Volume, the
  two ids checked for their shape before they are joined and at most 64 KiB read, and starts the next machine only
  once that file names N, which proves the first machine's last writes are visible. The session's user can write
  that file, and the command line that carries N, so a person can make their own switch start before their own
  writes land, which loses only their own unsaved work; it reaches no other project's file. A hand-over is no
  export: it is not gated on Epic's license. `unreal_editor` takes `action` `open` or `close` and, for `open`, a
  `tier`, both checked as the routes check them. `unreal_preview` takes `what` (`asset` or `overview`), `file` (a
  path the control plane resolves inside the project's folder, `folder_path`), `asset`
  (`/Game/[A-Za-z0-9_/.-]{1,200}` with no `..`), `name` (`[a-z0-9-]{1,40}`), and a caption, each refused before any
  machine is asked and shell-quoted all the same, and runs `selkies-modal-unreal-preview` from the project's folder;
  the picture the machine names must lie in the project's folder before the control plane reads it. Blender renders
  a previewed file on the CPU as the session's user, so a model file a person or the model brought in is parsed by
  Blender's importers there, in the person's own machine.
- The work page of an engine with no application (`addons/modal/work`, `selkies-modal-work`, in the Cut Room's and
  HyperFrames' images): a server the session runs for its own browser window, on the Sandbox's loopback alone (port
  3020), with no login, showing the project folder's newest pictures and videos. It serves `GET`/`HEAD` of `/` (the
  page, with the engine's name and line escaped), `/latest` (each listed file's base name, kind, and URL), and
  `/media/<path>?v=<version>`, byte ranges included. What the folder holds is untrusted (a download, a model's
  output), and file names reach the page as text alone. A request is refused 403 unless its `Host` is
  `127.0.0.1:<port>` or `localhost:<port>`, so a name a page elsewhere resolves to this address reads nothing. A
  media request names no path of its own: it is looked up among the listed files (the newest few finished pictures
  and videos, none hidden, linked, or in a folder a tool regenerates), and the listed file must still resolve under
  the project folder and still be the version listed, else 404. Responses carry `nosniff` and
  `Cross-Origin-Resource-Policy: same-origin`, the page a `Content-Security-Policy` that loads nothing from
  elsewhere, and no SVG or HTML is ever served from the folder. Its readers are whatever reaches the Sandbox's
  loopback, which already runs as the session's user. The other pages that window shows, v2's versions page and the
  HyperFrames preview, are their upstreams' own servers on the same loopback.
- Moody's Unreal engine plugin (`addons/modal/unreal/plugin/UnrealHeadlessMCP`, built into the Unreal image): on a
  machine without a GPU the project opens in its commandlet (`UnrealEditor-Cmd -run=McpDaemon -nullrhi`), and in the
  streamed editor the same plugin loads, both serving Unreal MCP on `127.0.0.1:8000` with no authentication of its
  own: loopback is what guards it, in a Sandbox that runs one person's session and exposes none of its ports but the
  stream's, and whatever reaches it already runs as the session's user. Its tools (`headless_*`) take file paths and
  package paths a caller names, and the agent's arguments come from a model steered by what it reads, so each is
  confined at the one place every tool goes through (`HeadlessConfinement.cpp`): a file it reads (`file_path`,
  `source_file`, `skybox_file`) is made absolute against the session's workspace (`-MoodyFileRoot=`, else
  `SELKIES_MODAL_WORKSPACE`, else the project's folder), resolved with every link followed (`realpath`), and must
  then start with that root, also resolved, followed by `/`; a package it writes (`dest_folder`, `map_path`,
  `save_map`) must be a valid long package name under `/Game/` with no `..`, `//`, or backslash, so nothing is
  saved into `/Engine` or a plugin's content. A refused call changes nothing. The `.glb` reader
  (`HeadlessAssetImporter.cpp`) is a parser of bytes a person or the model brought in (a library entry, a download):
  every chunk, buffer view, and accessor is bounded by the bytes that hold it in 64-bit arithmetic, an accessor's
  elements must fit its view, and every index must name a vertex of its own primitive, so a malformed file answers
  an error rather than reading past its buffer, looping, or tripping an engine check; a `.gltf` is refused, since it
  would reach Interchange's glTF reader, which ended the daemon on a malformed `.glb`. Pictures go to
  Unreal's ImageWrapper, and other extensions (`.fbx`) to Unreal's own importers, whose findings are Epic's.
- Moody's acceptance of Epic's license for Unreal Engine (`moody/control/service.py`,
  `Sessions.unreal_license_needed`, `Sessions.accept_unreal_license`; `GET /v1/me`'s `unreal_license` and
  `POST /v1/me/licenses/unreal`; the table `license_acceptances`): the hosted engine is used under Moody's own Terms,
  so an Unreal start asks nothing of it; an export of Epic's engine code, a publish of an Unreal project's game
  (`POST /v1/projects/{id}/web/publish`, the agent's `unreal_publish`, the sync at a turn's end) or an Unreal
  project's shared link, is refused 409 to any account, the team's and plan-exempt ones included, that has no
  recorded acceptance of the current version, checked in the service before anything is built or charged. The acceptance's
  principal is the signed-in person alone: only their own request to `POST /v1/me/licenses/unreal`, naming the
  version their page showed, records it, and no tool of either agent loop reaches that route or the table, so a model
  steered by what it reads can never agree on the person's behalf; a refused call tells the agent only that the step
  waits on the person. The rows are read by the control plane for their own account alone (`GET /v1/me`); row-level
  security is on with no policy, so a browser's keys reach none, and update, delete, and truncate are revoked from
  every role, the service role's included, so the app records an acceptance and never rewrites one. Stated limits,
  not gated: files taken off a running Unreal machine by any other way (`engine_files` and `engine_send` between
  engines, `library_keep` into the project's library, an `engine_exec` that runs a packaging command itself, and
  the person's own GitHub client or browser on the machine's desktop) are not checked, since they are the person's
  working files inside Moody and only the publish and the share put a game in front of others; and a link that is
  already live keeps being served after Epic's license gets a new version, until the owner's next publish or share,
  which asks again, since the check runs at the export and not at each play.
- Moody's Instagram, TikTok, YouTube, and X socials (`moody/control/uploadpost.py`, `Sessions.upload_post_connect`,
  `Sessions.sync_socials`, and the routes `POST /v1/projects/{id}/socials/{network}/connect` and
  `POST /v1/projects/{id}/socials/sync`): reached through Upload-Post (`api.upload-post.com`, an outbound service) with
  the deployment's one API key (`UPLOAD_POST_API_KEY`), a credential that reaches every profile of the deployment's
  Upload-Post account and so every project's connected accounts. It lives only in the control plane's environment and
  goes only to Upload-Post's own constant host: never to the page, the agent, or a machine. A project's accounts live
  on one Upload-Post profile named from the project's id (`moody-<project id>`); every request names the profile from
  the id of a project the caller owns (the connect and sync routes load the project as the caller's first, and a
  post or disconnect reads the social by id, project, and owner and names its project's profile), never from anything
  the page or the model writes, so a project reaches its own profile alone and a person cannot connect, read, post
  to, or disconnect another project's accounts. Another project of the same owner is offered such an account only to sign
  in to again on its own profile (`GET /v1/projects/{id}/socials/elsewhere`), never a copy of the row, so no
  project ever posts through another's profile. Those rows hold no credential (`credential_encrypted` is empty;
  the platforms' sign-ins stay on Upload-Post). The connect route returns Upload-Post's hosted page for one network
  and that profile, a link good for 48 hours that lets whoever holds it connect accounts to that profile, so it is
  handed only to the project's owner (its token is a JWT Upload-Post signs, whose readable payload names the
  profile and the email of the deployment's Upload-Post account, which a person who connects can therefore read);
  its return address is `return_to` checked as a page of the site, with
  `social=returned&network=<network>` added, and carries nothing the control plane trusts on return: the page then
  calls sync, which reads the profile from Upload-Post. Disconnecting a social disconnects its platform from the
  project's profile, and deleting a project deletes its profile (both best effort). A post through these networks is
  public on the platform, so the agent's `social_post` takes the same approval as a Discord post and the panel's test
  post is refused for them.
- Moody's Meta Ads and Google Ads accounts (`moody/control/pipeboard.py`, `Sessions.ads_connect`, `Sessions.sync_ads`,
  `Sessions.ads_call` and its neighbors, and the routes `GET /v1/projects/{id}/ads`,
  `POST /v1/projects/{id}/ads/{platform}/connect`, `POST /v1/projects/{id}/ads/sync`, and
  `DELETE /v1/projects/{id}/ads/{ad id}`; the plan, figures, and log beside them are the next entry's): reached through Pipeboard (an outbound service) with the deployment's one
  partner key (`PIPEBOARD_PARTNER_KEY`), a credential that reaches every Pipeboard user the deployment made and so
  every project's connected ad accounts, to read them and to change their campaigns, budgets, and bids. It lives only
  in the control plane's environment and goes only to Pipeboard's own constant hosts (`pipeboard.co`'s partner API
  and the `meta-ads.mcp.pipeboard.co` and `google-ads.mcp.pipeboard.co` MCP servers, `API_URL` and `MCP_URLS`):
  never to the page, the agent, a machine, or a host a person or the model writes. A deployment without the key
  offers no ads at all: `/v1/health` names no way, connecting is refused with a 503, a sync only lists, and the agent
  is not offered the tool. With the key, every signed-in account connects and syncs ad accounts of its own projects and
  has an agent with the tool: `MOODY_ADS_FOR` is `everyone` unless set, by the owner's decision. `team` narrows that
  to an account whose address the operator named (`MOODY_TEAM_EMAILS`), and any other word stops the service from
  starting. `Sessions.ads_open` is the one check, asked on every
  connect and sync and every call of the agent's that reaches a platform, so where ads are kept to the team an account
  that leaves it loses them at once; it goes on listing and forgetting the accounts it connected, which ask nothing of
  Pipeboard, and the others get what a deployment without the key gives, in the same words; `/v1/health`, which knows no person, still names the
  deployment's ways, and `GET /v1/me` says whether they are for the account. A project's ad accounts live under one Pipeboard user made for the project (`moody-<project id>`), whose
  Pipeboard id is stored on the project's own row (`ad_profiles`); every request names that stored id, read from a
  project the caller owns (each route loads the project as the caller's first, 404 for another's, and a disconnect
  reads the account by id, project, and owner), never from anything the page or the model writes, so a project
  reaches its own ad accounts alone and a person cannot connect, list, read, change, or disconnect another project's.
  The rows (`ad_accounts`) hold no credential (the platforms' sign-ins stay on Pipeboard), and row-level security is
  on with no policy, so a browser's keys reach none. The connect route returns Pipeboard's hosted link for one
  platform and the project's user, which lets whoever holds it connect accounts to that user, so it is handed only to
  the project's owner; the page opens it in a tab that keeps no hold on the one it came from (its opener is dropped
  before it leaves the site). Its return address is `return_to` checked as a page of the site, with
  `ads=returned&platform=<platform>` added, which Pipeboard may ignore, and carries nothing the control plane trusts:
  the page, returned to or waited on, calls sync, which reads the accounts from the platforms' servers, of the one
  platform it names (`meta` or `google`, compared against the fixed set) or of those the project has accounts of. An
  account the person disconnected keeps a row marked `forgotten`, holding its id on the platform and no name, so that
  no sync brings it back but one that follows the person connecting the platform again; only an `active` row is listed
  or opens a platform to the agent, and a call whose arguments name a forgotten account is refused before it runs or
  asks (`Agent.ads_accounts`). Pipeboard holds the sign-in for the platform as a whole, so a call that names only a
  campaign of a forgotten account is not recognized as one: a change there still waits for approval. The project's
  agent reaches the accounts through the tool `ads` (`Agent.tool_ads`), whose values are an `action` (`accounts`,
  `tools`, `describe`, `call`, `plan`, or `record`), a `platform` (`meta` or `google`, compared against the fixed set), a tool's name
  (checked against a fixed pattern before it is sent), and the tool's arguments (a JSON object of bounded size), each
  sent as data in an MCP request to that platform's constant host for the project's own Pipeboard user; the answer is
  bounded in size and handed to the model as data. A call runs unasked only where the platform's server marks its tool read-only, or, where the server gives
  no mark, its name begins as a read's does (`get_`, `list_`, `search_`, `describe_`; `pipeboard.read_only`); every other call waits for the person's approval every time, from the main agent or
  from a subagent whose definition writes the tool's name (`ads.md` alone; no pattern selects it, and the loops' offer
  is held again where a call is asked about and where it runs, `Agent.held`). A subagent reaching `ads` loosens only
  which agent of the same person's turn calls it: each change asks the same person, on a card that says a subagent asked:
  the tool offers no "always", a standing `always` in the project's permissions is never read for it, and an
  "always" answered all the same runs that one call alone (`Agent.approved`). The card names the platform, the
  account, the tool, the agent's reason, without which a change is refused, every figure of money in the arguments with the account's currency, and the arguments. Spend is
  billed by Meta or Google to the person's own ad account; Moody holds no payment method for it and charges no
  credits for these calls.
- Moody's ads plan, log of changes, and figures (`moody/control/ads_plan.py`, `Sessions.kept_ads_plan` and its
  neighbors; the routes `GET` and `PUT /v1/projects/{id}/ads/plan`, `GET /v1/projects/{id}/ads/overview`, and
  `GET /v1/projects/{id}/ads/decisions`; the tables `ads_plans`, `ads_decisions`, and `ads_snapshots`,
  `20270105000000_ads_department.sql` and `20270106000000_ads_empty_reading.sql`, with row-level security on and no policy, so a browser's keys reach none). Each
  route loads the project as the caller's first, 404 for another's; reading reaches no platform and stays open to an
  owner whose ads are closed, and writing the plan does not. The main agent sets the plan with the person's approval of
  a card that shows all of it, every time, and a subagent cannot set it. The plan guides the agent and authorizes
  nothing. A change's row is written by the control plane where its outcome is known, never by the model, whose only
  words in it are the reason and the arguments (`change`, its plain line, is made of the tool and the arguments, with
  nested values counted), and says `person` decided it. A reading is the model's, held to what
  the platform answered in the same turn: each figure's digits have to be a whole number of a cited answer and each
  campaign's id in that answer or its request, with the division done by the server; which figure of the answer
  belongs to which campaign, the names, the span, and that an account read has no campaigns are not verified, so the overview is a report and authorizes
  nothing. Every field is bounded, and the page shows them as text.
- Moody's brand kit from a website (`moody/control/brand.py`, `Agent.tool_brand_kit`, `Sessions.save_brand`; the
  column `projects.brand`, `20261223000000_project_brand.sql`): a person pastes their site's address, and the agent's
  `brand_kit` reads the brand behind it. The address is the person's (or the model's, steered by what it reads), so it
  is reduced to a bare hostname before anything else (`brand.domain_of`: an `http` or `https` address or a bare name,
  lowercased, IDNA's ASCII form, labels of letters, digits, and hyphens), refusing an IP address, `localhost`, a name
  of one label or under a suffix that is never public, a name over 253 characters, and an address with a user or
  password. That hostname is the only thing that leaves the control plane, as the `domain` query parameter of two
  calls to treg's constant host (`branddev.brand.retrieve-simplified`, `branddev.brand.styleguide`), each capped by
  `max_usd` and charged as any `treg_call` (`Agent.treg_paid`). The control plane never opens the address the person
  gave, nor any host the answer names but the provider's media host: a file is fetched only over HTTPS from
  `media.brand.dev` (`brand.MEDIA_HOSTS`), every redirect held to the same host and to public addresses
  (`Treg.download` with `hosts`), at most 5 MB each, 6 logos and 3 backdrops; any other address is skipped
  unfetched. A file is kept only as what its bytes are, a PNG, JPEG, GIF, WebP, or AVIF by its signature, or an SVG
  holding no script, event handler, foreign object, link, animation, document type, or external reference
  (`brand.svg_is_inert`), since the library's signed links can be opened as a page of their own; it lands in the
  project's own library entry (`@brand`) through `Sessions.store_media`. What the answers say is outside content:
  every string is cut short and stripped of control characters, colors must be hex, and the kit is handed to the
  model as data with a line saying so, and to the project's state each turn, as `treg_call`'s answers are; a site can
  still put words in its name or a color's name that steer a model reading them, which is the account's own power
  over its own project, as with any page the agent reads. The kit is bounded by the database (an object with its
  site and name, at most 32 KiB) and written by the service role alone.
- Local input: other accounts on the same host, through sockets and directories under `/tmp` and
  `$XDG_RUNTIME_DIR` (interposers, CUPS, X11, Wayland, PulseAudio, D-Bus), and through a file-manager directory they
  can write (planted names, FIFOs, set-ID files). `selkies session` keeps the session bus and the system bus it
  starts, and its PulseAudio socket, which asks for no cookie, in a runtime directory of mode 0700 from the moment it
  exists, whatever the umask (`--runtime-dir` makes the one it names so), so that directory's mode is their access
  control; under `--host` the session joins the host's buses and sound server instead and starts none of these.
  `selkies` run with no arguments serves the user's own desktop and home on `localhost:8080`, as that user
  (`commands/standalone.rs`); every local account reaches the loopback addresses, so the login stays on, and the
  program carries no password of its own: it refuses to start until the user sets one, as the server does.
  `--basic-auth-password-file` reads the password from a file at startup, so it is in neither the environment nor
  the command line another local account can read; the file's own mode is its access control. The screen is no account's to map: Xvfb starts without `-shmem`, whose
  segment any local account could read and write, and shares its framebuffer (`SELKIES-FRAMEBUFFER`) only with a
  local X client that may read the root, read-only.

- Moody's work for people who are away (`moody/control/away.py`, `rhythm.py`, the Modal function `away_job`; the
  migration `20270103000000_away_work.sql`): work and spending the server starts with no message from the person,
  on by default. What starts it is the once-a-minute upkeep and the presence the page reports
  (`POST /v1/projects/{id}/seen`, whose optional `timezone` is kept only where it is a zone the host knows). What
  reaches its models is the project's name, kind, plan, library entries, last messages, and memory, any of it
  possibly written by someone else, and what comes of them can only be shown: a short message, notes, `proposed`
  library pictures, and a take card waiting for the person's approval. No model of a visit has a tool; a visit never
  makes video, sound, or anything on a machine, posts, mails, approves, overwrites, deletes, answers a waiting
  question, or presses an option. A picture's references are pictures generated in the project and frames of
  Moody's own look library, never an upload.
  A message with a link or a heading, or a tag no entry has, is shown to nobody. What holds the spending: the
  person's setting and `Config.away_work`; their daily limit ($1 unless they choose) over any 24 hours, counting
  what a visit under way holds; a fifth of what they can spend until they choose a limit; one visit of theirs at a
  time; a crew bounded by the limit; no second try at a project whose visit passed or failed until they write
  there; no more visits after the limit's patience of delivered ones without a message from them
  (`rhythm.PACES`); one charge a delivered visit, never past what it held, in the transaction that writes it, and
  none otherwise; and `Config.away_day_usd` across the deployment.

- Moody's agent models (`moody/control/models.py`, `moody/control/admin.py`,
  `moody/supabase/migrations/20270104000000_agent_models.sql`): the control plane reads Anthropic's list of models
  (`GET https://api.anthropic.com/v1/models`, an outbound request carrying `ANTHROPIC_API_KEY` in a header, always to
  that address, never through `ANTHROPIC_BASE_URL`, and a failed read logged by the kind of error alone) and
  OpenRouter's public list, which prices them. Both answers are another party's data: a model is offered only under a
  strict id pattern with every price present, positive, and bounded, its label made from the id, so a wrong list can
  neither run a model unpriced nor put text of its own in a page. `GET /v1/admin/models` and
  `PUT /v1/admin/models/{role}`, behind the admin password, read and choose the default and builder models among the
  Claude models on offer. The `agent_models` table is the service role's alone.
- Moody's approaches (`moody/control/approaches.py`): `GET /v1/admin/approaches`, behind the admin password and never
  stored, answers the bundled list of ways video and music are made, with their sources, and the models on offer.
  It reads no user's data. A link a person pastes is matched against the list and never fetched, and the admin page
  makes a link only of an `https` address.
- The first minutes (`GET /v1/admin/first-minutes`, `Reports.first_minutes`): behind the admin password and never
  stored, it answers counts, medians, and shares of how long people waited in projects they opened. It reads events'
  data to time them and answers none of it, and names no account or project.
- The agent's controls (`moody/control/controls.py`, `moody/control/workings.py`,
  `moody/supabase/migrations/20270108000000_agent_controls.sql`): `GET` and `PUT /v1/admin/agent`,
  `GET /v1/admin/agent/history`, `POST /v1/admin/agent/preview`, and `POST /v1/admin/agent/ask`, all behind the admin
  password. A document is checked whole against fixed bounds before it is kept and read leniently by a turn; it cannot
  loosen a tool that always asks the person, an account's own limits, or credits. A try runs no tool, and `ask` is one
  model request at the deployment's cost. Counts of use are read from the log's titles, never a message's words. The
  table is the service role's alone, and rows are only added.

## Components that matter most / least
- Most: authentication and role checks (a viewer or slot token must never reach input, files, the clipboard or
  another role); the parsers of remote bytes in `crates/selkies-rtc` (one packet must not stall a tokio worker or a
  task every client depends on); native decoder and FFI memory safety, RED bounds, Computer-Use token checks, and
  peer-controlled sizes in pixelflux and pcmflux; the interposers' C code; file upload and download confinement.
- In scope but lower: the web client (origin checks on `postMessage`, token handling), CI workflows and release
  scripts, and what the images download at build time outside a signed apt repository: the desktop image takes the
  proot-apps release and the FerrisPad package checked against the digests GitHub records for them. The Cut Room
  image (`cutroom_image` in `addons/modal/sandbox.py`) takes its speech models and face detector from Hugging Face at
  pinned revisions, every file (weights, the files beside them, and the license) checked against a SHA-256 pinned in
  `sandbox.py` (`cutroom/install.sh`, `fetch`), and the motion styles' assets in a layer of their own
  (`with_motion_assets`, `addons/modal/cutroom/motion-assets.sh`): font files and their licenses from google/fonts at
  one commit, Natural Earth's GeoJSON layers and license at its `v5.1.2` tag, and Lucide's `lucide-static` npm
  tarball, every file checked at build against a SHA-256 pinned in `sandbox.py` before it is used, and a step fails
  the build on any other bytes. The tarball gives up only its SVG icons and license, extracted without its owners;
  the GeoJSON is read as JSON by the map style's converter (`motionkit/naturalearth.py`, the standard library and
  NumPy alone) into arrays and an index, in the same step, and is not kept in the image. `cutroom motion`, which draws
  with them, opens no route or socket and fetches nothing: it reads the scene folder it is given, the files that
  scene names, and those assets, and writes into the scene folder, as the session's user. Every path a scene names
  and every file the tools write is resolved with its links followed and refused unless it lies inside the project
  folder (`CUTROOM_HOME`, else the working directory; `confined` in `motionkit/spec.py`), so a scene that came from
  elsewhere reads and writes nothing outside that folder. A file is written to a temporary file beside its target and
  then moved over it (`written`), so a link at the target is replaced, never written through. The files it draws from
  are the session's project folder (the person's pictures and voices, which are decoded by Pillow and FFmpeg as the
  rest of the Cut Room decodes them); FFmpeg and FFprobe open a voice, music, or sound only in a plain media format
  (`-format_whitelist`, `MEDIA_FORMATS` in `motionkit/sound.py`), so a playlist or a list naming other files is
  refused, and `render` checks the scene first and writes nothing while it has a problem. A project's own styles are
`motion/styles/NAME.json` with an optional `NAME.py` beside it (`motionkit/project.py`). The Python file is code, run
in the Cut Room process as the session's user, by every motion command that loads that style: `new`, `check`,
`stills`, `render` and its workers, `preview`, `kinds`, `directions`, and `style show`. A project that carries
`motion/styles/x.py` is therefore not pure data, and a project folder from elsewhere (an uploaded archive) runs its
style code on the first such command; the motion skill tells the agent to read every style `.py` it did not write
before running one there. `cutroom motion styles` lists project styles from their JSON alone and imports none of
their Python, so a project can be looked at first. The code adds no principal beyond the session user, who already
has a shell. A style file is run only where it really lies in the project's `motion/styles/` folder: its canonical
path, links followed, must have that folder as its parent (`_own_file`), so a link there to a `.py` elsewhere in the
project or outside it is refused, and its name is a plain one (`NAME_PATTERN`) that is never a built-in style's.
Every font or picture a style names passes `confined` as a scene's paths do, and a background picture is checked to
be a picture before it is used. `style from` reads only the pictures it is given, confined the same way and refused
above Pillow's decompression-bomb bound, and writes only the style's JSON. A render's workers start in the scripts
folder with the project named by `CUTROOM_HOME`, so the project folder is never on their import path and a module a
project carries (a `numpy.py`) is never imported in place of a library.
- In scope but lower, in the same image: the Cut Room's three commands for sound. The instruments `cutroom score` plays
  are a layer of their own (`with_score_instruments`, `addons/modal/cutroom/score-assets.sh`): 1,327 recordings and
  license files, each of a source pinned to a commit and checked against its SHA-256 (`cutroom/instruments.lock`)
  before the converter opens any of them, and the build fails on any other bytes. The command itself opens no route or
  socket and fetches nothing: it reads a score, which is JSON and never code, and the MIDI and sound files that score
  names, with the session user's own rights, and writes into the folder it is given. FFmpeg opens a named sound only
  as a plain media container (`READING` in `scripts/sounds.py`), so a playlist naming other files is refused.
  `cutroom sounds` is the one that reaches the network: it asks four public libraries, with no key, only at the hosts
  its `LIBRARIES` table lists, over https, at a public address, and holds each step of a redirect to the same; a
  download stops at 200 MB and 10 minutes, is checked to be a sound before it is kept, and is named from its cleaned
  title and a hash of its id, never from a name the library sends. Titles and authors are strangers' text, printed on
  one line without markup or control characters. `cutroom listen --page` and `cutroom look` run a page's own code in
  Chrome: a file in a sandboxed frame with no origin and the policy a published page has, its library files served from a loopback port
  that answers for those names alone and closes with the command; an address, as any browser opens it. Where Chrome's
  own sandbox cannot start (as root, or on a machine that lets no user make namespaces), it runs without one, and what
  holds such a page is the session's container.
- In scope but lower, in the same image and in SoundCraft's: the sound libraries of `moody-sound` (`with_sound_libraries`,
  `with_sound`, `with_plugins`; `addons/modal/sound`, at `/opt/moody-sound`, `/opt/sound`, `/usr/lib/vst3`, and `/usr/lib/clap`), about ten
  third-party audio plug-ins under the GPL, LGPL, and other free licenses, with their patches and recordings. Each is
  checked against a SHA-256 (`sound.lock`), built from a pinned commit for SoundCraft alone (`build.lock`), or taken from
  Ubuntu's signed archive, and all are root's and read-only. They are native code that reads what a project holds: a
  patch (`.fxp`, `.vcv`, `.vstpreset`), an SFZ file and the samples it names anywhere on the machine, a MIDI file, and a
  sound. A Cardinal patch, on the workspace alone, can hold a script, which its modules run. `moody-sound play` and
  `plugin` run each render as a process of its own with a time limit, as the caller and with no more authority than the
  command that started it, and a crash is that render's alone. A file of the project that reached what the caller's own
  shell does not is a finding.
- In scope but lower, too: the `selkies-desktop` shell (`crates/selkies-desktop`), its own process the server
  starts under `--desktop`, whose control socket sits in the session's `$XDG_RUNTIME_DIR` and whose file manager
  decodes images and scans directories under the session user's home; it is kept out of the stream's process for
  that reason. Besides the commands a session user's `selkies-desktop --menu` and the like send it, the window
  manager writes one there itself, `bar-attached`, a list of display corners each with a flag (`ipc.rs`,
  `parse_bar_edges`): a word that does not read is skipped, and what reads only moves the bars of the displays it
  names. The other way, the shell writes where its desktop icons stand to `$XDG_RUNTIME_DIR/selkies-desktop/icons`,
  which the window manager reads on a click over the desktop (`selkies-draw/src/desktop_icons.rs`): a line that
  does not read is skipped, and what reads only decides whether that click also runs the root's bindings. Its settings layer an image's `/etc/xdg/selkies-desktop/config` under the user's file and the
  `SELKIES_DESKTOP_<KEY>` environment over both; the `terminals`, `run_command`, and `settings` keys only leave
  entries out of its menus and its launcher, which the session user can still get around by running a program
  any other way, so an image that must keep a user from a terminal removes the binaries' permissions as well.
- In scope but lower, as well: the TURN REST credential service (`crates/selkies-turn-rest`, the `turn-rest`
  image), a process and a listener of its own (port 8008) that no desktop runs. Its one route answers any peer
  that reaches it with a time-limited TURN credential, or, with `TURN_API_KEY` set, only a request carrying that
  key (compared in constant time). It holds the TURN server's shared secret, which no response carries; a request
  chooses only the user name, the transport, and the TLS flag of the credential, never the relay or the lifetime,
  and its body is read up to 1 MiB. Without a key it mints for whoever reaches it, by design: such a deployment
  keeps it on a private network or behind a proxy.
- Out of scope: `website/`, `docs/`, `infra/`, and the prebuilt third-party wheels and patches in `addons/base`.

## How to exercise it
- `cargo test --workspace` runs the server's own tests in process, and they show how to drive the token table
  (`http/tokens.rs`), the auth gate and the routes over a real loopback listener (`http/route_tests.rs`), the file
  routes' confinement (`files/route_tests.rs`), and the input dispatcher and its authority (`input/tests.rs`). It
  builds pixelflux and pcmflux, so it needs the native libraries they build against (the packages
  `scripts/ci/server-build-deps.sh` installs). Six tests need a network interface besides loopback and fail without
  one, as in a container started with `--network none`: the two ICE topology tests in
  `crates/selkies-rtc/src/ice/tests.rs` for their host candidates, the mDNS test in `ice/mdns.rs` beside them, and
  the three tests in `crates/selkies/src/webrtc/tests.rs` that hold a peer gathering against a silent STUN server.
- `cargo xtask suites --tier unit` runs offline from the source tree, as the unprivileged `tester` user the image
  creates, since some suites check that permission errors are handled; the unit tier's audits
  (`tests/tools/*_audit.ts`, run by `node`) drive the web client's modules and the interposers (`tests/tools` builds
  a uinput shim and a V4L2 probe).
- The parsers of what a WebRTC peer sends can be called directly from `crates/selkies-rtc`: `ice::stun::parse`,
  `rtp::RtpPacket::parse` and `rtp::RtcpPacket::parse`, `sctp::Sctp::handle_packet`, `sdp::SessionDescription::parse`.
  `crates/selkies-rtc/fuzz` drives each the way the server does (`cargo fuzz run rtp|sctp|sdp|stun` on a nightly
  toolchain, seeds in `fuzz/seeds/<target>`).
- The scanner also runs pixelflux with `--features python` and with `--no-default-features --features openh264`,
  and pcmflux with `--features python`. The pixelflux suites cover SPS/webcam decoding, Computer-Use requests, and
  VA-API through a pure-Rust mock driver; pcmflux covers RED parsing and Ogg page construction and round trips.
  GPU, render-node, encoder-device, and physical sound-server tests remain `#[ignore]` without their hardware.
  `crates/pixelflux/fuzz` drives the SPS reads and the frame-kind reads the webcam uplink runs on a client's
  bitstream (`sps`, `keyframe`), and `crates/pcmflux/fuzz` drives RED, beside the WebRTC targets. DTLS and SRTP
  are parsed by the pinned `rtc-dtls` and `rtc-srtp` crates, not here, so they have no target of their own.
- The full server needs a display, PulseAudio and a GPU or software encoder; reproducers that need no display are
  preferred.

## How you rate severity
- Critical: an unauthenticated peer gains input, files, the clipboard or code execution on a deployment with
  authentication on; memory corruption in the C interposers that a remote or other local user controls.
- High: escalation between roles (viewer or slot token to input, files or the clipboard; any token to the master
  token's powers); one message or packet from an unauthenticated or viewer peer that blocks a tokio worker or a task
  every client depends on for seconds or more, repeatably; a cross-origin page that injects input or reads the stream or a token;
  Moody's play site serving a file outside a shared build's folder; a page shown publicly whose owner did not make it
  public, or the public page route answering anything of a project beyond the page and its files; one Moody account
  reading or using another's
  secrets, or any route answering a secret's value; one Moody account reading or changing another's memory or skills,
  memory or a person's skill reaching a subagent, a guest reply, or anything shared, or a note kept that is not
  the person's own typed words in a project that took in outside content in any turn (or a skill kept without their
  acceptance at all),
  or text kept in memory opening or closing a tag in what the model reads; a turn, guest reply, or link that is not the account's own
  spending its ChatGPT plan, any route, event, or log line answering a plan's token, or a pasted sign-in address
  connecting a plan to an account that did not begin that sign-in; a signed-out visitor obtaining a model reply past the captcha or
  the daily dollar cap, reading or claiming another visitor's first reply, or opening a cloud engine or video with
  no plan; publishing or sharing an Unreal game for an account with no recorded acceptance
  of Epic's current license, or an acceptance recorded by anyone but the person (the agent included); one Moody
  account opening, closing, or handing over another's Unreal project; a catalog add
  that writes into another person's project or copies anything but a published piece of the `catalog` bucket; a
  catalog or video styles publish that uploads a file from outside its staging folder; a project or guest reply
  storing a video style the catalog does not have; one Moody account or project reading or changing
  another's ad accounts, or reaching Pipeboard as another project's user; a campaign, budget, or bid change, or any
  spend, made through `ads` without the person's approval of that call; the control plane opening an address a person
  or the model chose through `brand_kit` (any request to a host but treg's and the provider's media host), or keeping
  a brand file that runs script where its link is opened; a Moody checkout charged at a price or promotion the server
  did not choose, or a perk or annual grant paying out past its stated cap or the period that was paid for; work
  started while a person is away that spends past their daily limit, charges twice or with nothing delivered, or
  does more than leave a message, proposed pictures, and a card to approve.
- Medium: another local account reaching the session through shared sockets or directories; a `headless_*` tool of
  Moody's Unreal plugin reading a file outside the session's workspace or writing a package outside `/Game/`, or a
  `.glb` that makes its reader crash, hang, or read out of bounds; resource exhaustion
  that needs an authenticated session or is bounded; secrets in logs at INFO or above; mutable unverified fetches in
  release builds; a posted picture's text reaching Moody's agent other than as quoted content inside the marked
  reading of that picture.
- Low: secrets in DEBUG logs; hardening without a demonstrated crossing.

## Anything to leave alone
- A controller can do whatever the desktop user can: that is the product. Shell commands from the client
  (`command_enabled`, off by default) are a feature when the operator turns them on, and so are the apps panel's
  requests under the same setting (the `apps,<json>` verb, controller-only and held to secure mode's input token
  like `cmd`: `input/handler.rs` `apps_request`, `session_screens/app_jobs.rs`). Those name an operation and an
  application and never a command line: the name is checked against what the runner takes as one application
  (`valid_app_name`, never `all` or an option) and passed to `selkies-proot` as an argument, a launch as well as a
  job, so no app name reaches a shell; every page of the session is told each job's output.
- With authentication turned off (no password, no tokens), any connector controls the desktop by design; operators
  front such deployments with their own proxy.
- The documented placeholder container password (`mypasswd`), which the base image sets for its operator to
  change, and the turn-rest addon's public openrelay secret are intentional; the `selkies` program itself carries
  no password.
- Reports should name the file and line, give a reproducer runnable against the source tree, and propose a patch.
