# Selkies on Modal

Run Blender on a cloud GPU and work in it from a browser: a
[Modal](https://modal.com) Sandbox runs the Selkies
[base container](../../docs/components/base-image.md) with Blender layered on
it, and one command hands back the link.

```bash
addons/modal/selkies-modal up
```

```text
selkies-modal: image im-... ready after 1 s
selkies-modal: blender is sb-... on T4; waiting for Selkies
selkies-modal: Selkies listens after 4 s; the session ends after 10 min unused, or 8 h in all
https://....w.modal.host/<the session's path>/#token=...
```

The first `up` or `build` builds the image, which takes a few minutes; Modal
keeps it, and a session then starts in seconds.

`selkies-modal` installs the Modal client it is written against into a virtual
environment of its own the first time it runs, so it needs only Python 3. The
client finds its token the way it does anywhere: `MODAL_TOKEN_ID` and
`MODAL_TOKEN_SECRET`, or the file `addons/modal/selkies-modal modal token new`
writes after you approve it in a browser.

| Command | What it does |
| --- | --- |
| `up` | Starts the session, or returns the one already running under that name, and prints its link |
| `url` | Prints a new link to a running session, or with `--view unreal` to an Unreal session's Unreal view |
| `exec -- <command>` | Runs a command in the session's environment: on its display, with its GPU |
| `blender` | Runs the Python on standard input inside the session's Blender, the one the page shows |
| `filmcraft` | Sends the JSON requests on standard input, one per line, to a FilmCraft session's control channel and prints each reply |
| `soundcraft` | Sends the JSON requests on standard input, one per line, to a SoundCraft session's control channel and prints each reply |
| `cadcraft` | Sends the JSON requests on standard input, one per line, to a CADCraft session's control channel and prints each reply |
| `vectorcraft` | Sends the JSON requests on standard input, one per line, to a VectorCraft session's control channel and prints each reply |
| `lightcraft` | Sends the JSON requests on standard input, one per line, to a LightCraft session's control channel and prints each reply |
| `ls` | Lists the running sessions |
| `down` | Stops a session, with the scene Blender has open kept for the next one, and CADCraft's unsaved drawings saved |
| `drive-login` | Opens Google's sign-in on a Nuke session's screen and keeps the Drive access it grants as a Modal Secret, which `up --secret` hands to a session as rclone's `gdrive:` |
| `build` | Builds the image without starting a session |
| `unreal-templates` | Builds the store of pre-built game templates for the Unreal image's editor on a GPU machine, then the Unreal image with it (A new project from a template, under Unreal) |

Every command but `ls`, `build`, and `unreal-templates` takes `--name` (`blender` unless given), so
several sessions run side by side under names of their own.

```bash
echo 'bpy.ops.mesh.primitive_monkey_add()' | addons/modal/selkies-modal blender
```

The code runs as if from the 3D viewport, so operators work as they do there,
and what it prints comes back; an exception comes back as its traceback with a
status of 1.

## The link

The link carries two credentials, and a session takes both:

- The path, a random one made for the session: its server answers under that
  path and serves nothing outside it, so the Sandbox's address alone reaches
  nothing.
- `#token=`, in the fragment, is the Selkies session token of
  [secure mode](../../docs/secure-mode.md). A browser sends a fragment to no
  server, and the client presents the token on the stream's socket.

The address is a tunnel Modal opens to the session's port. Both credentials
are in the link itself and neither is a cookie, so a page of another site can
show the session in a frame, where that site is one the session allows
(`SELKIES_FRAME_ANCESTORS`). Modal's own gate, a connect token its proxy
answers with a `SameSite=Lax` cookie, cannot be framed: a browser sends such a
cookie for no document another site frames, so the page arrives and everything
it then asks for is refused. A session started without the tunnel, and the
Unreal view, are still reached that way, in a tab of their own.

Whoever holds the link controls the session, so share it as you would a
password. Neither credential is stored outside the Sandbox: `url` reads both
back out of it, which takes the Modal credentials that started it.

## What a session costs

Modal bills a Sandbox by the second for as long as it runs, so the session
stops itself rather than wait to be stopped:

- **Unused for ten minutes** (`--idle-minutes`), it ends. Use is keyboard or
  pointer input from any page, or a command run through `exec`, for as long as
  that command runs. An open tab nobody touches is not use, and neither is a
  link nobody opened. `--idle-minutes 0` turns this off, for a render left to
  run with the page closed.
- **After eight hours** (`--lifetime-hours`, 24 at most) it ends whatever it is
  doing, with status 75, so a service can start it again. Modal's own timeout
  is ten minutes later, as a backstop: it kills a Sandbox outright.
- **Every end keeps the work.** Before any of these ends, and before `down`,
  each application keeps its work in the project folder
  (`selkies-modal-keep`, `keep.sh` says what each one keeps), and the next
  session of the same application on the same project opens it as it was: the
  Unreal Editor on the project and level it was on, Blender on its scene, Nuke
  on its script, and the Craft applications on their documents.
- **What the session measured** of its own clock is in
  `/tmp/selkies-modal/clock` at every check (how long it has been unused, when
  it stops for that, how long it has to live), which a launcher reads without
  that counting as use (`session_clock`), to warn a person in time.
- **`up` twice** returns the session that is running instead of starting a
  second.

`--gpu` picks the GPU (`T4` unless given; `L4` and `A10` are the next steps
up, and any type Modal lists works). Modal starts a GPU only for an account
with a payment method. `--gpu none` runs the session without one, rendering
and encoding in software. `--cpu` and `--memory` are what the session
reserves, 2 cores and 4096 MiB unless given, and it uses more as Blender needs
it.

## treg on every machine

Every session image has `treg` (`relay/treg.py`), Moody's own client of treg's
catalog, which takes the commands and flags of treg's CLI (`treg call TOOL
--upload NAME=@FILE -H 'K: V' --data @body.json`, `treg catalog search`, plain
`treg`), so instructions written for treg run on a machine as they are. It
reaches the control plane's connector relay (`moody/control/relay.py`) at
`TREG_URL` with the machine's own token in `TREG_TOKEN`, both of which the
control plane starts a machine with; the relay sends each call on with Moody's
key, so no key is on the machine, and it caps a call at $0.25 and a machine at
$5. A session started with `up` has neither variable, and `treg` says so.
treg's own CLI is not installed: its licence keeps it out of a service sold to
others without its maker's written leave.

Checked on 2026-12-01 through relay.py's own forwarding against treg and Fish
Audio: a line spoken with `-H 'model: s2.1-pro'` came back as WAV ($0.0017), a
private voice was made from that line with `--upload voices=@line.wav` and a
text (`state` `trained`, free), a line was spoken with it ($0.0008, 3.6 s),
and the voice was deleted (`-p id=...`; asked again, Fish answers 404).

## A pasted link on every machine

Every session image has `selkies-modal-download URL [--to FOLDER]` (`download.py`),
which downloads the file a link points at and prints a line of JSON for each
file as it is kept (`path`, `bytes`, `type`), never replacing a file and
skipping one already downloaded. A Google Drive link is read for the id it
names, in each form a share of a file hands out (`/file/d/ID/view`,
`open?id=ID`, `uc?id=ID`), and the file is asked of Drive's download address,
through the confirmation Drive answers a large file with; a folder link
downloads each file the folder lists and names the folders and Google
documents in it. A file Drive does not hand over, and a link to a Google
document, which has no file, are refused with a line saying so. `download.py`'s
docblock has the details.

## Connected services from any program

A machine the control plane starts with its relay has every program's HTTPS
pointed at the machine's own proxy, `selkies-modal-proxy` (`relay/proxy.py`)
on `127.0.0.1:3129`. So `curl https://api.elevenlabs.io/...`, fal's Python
client, or a pasted script reaches a connected service as it would in a Claude
Code session, with no key on the machine. The control plane sets
`MOODY_RELAY_URL`, `MOODY_RELAY_TOKEN`, `MOODY_CONNECTOR_HOSTS` (`{host:
connector}`), the proxy variables, and the certificate variables; a session
started with `up` has none of them, and runs no proxy.

- **A connected host.** Its TLS is terminated with a certificate of the
  machine's own. Each request goes to `{MOODY_RELAY_URL}/{connector}{path}`
  with `X-Moody-Relay-Token` and `X-Moody-Host`, and the relay adds Moody's
  key.
- **Every other host.** A blind tunnel, never decrypted.
- **Plain `http://`.** Forwarded as it is.

The proxy fails closed. When the relay cannot be reached, a connected host's
request is answered 502 with why, and is never sent anywhere else. Its log,
`/tmp/selkies-modal/proxy.log`, names each request's method, host, path,
status, and sizes, and never a header value, a query, or a body.

session.sh makes the certificates first of all, as root (`selkies-modal-proxy
ca`), in `/tmp/selkies-modal/ca`:

- a CA name-constrained to the connected hosts;
- one leaf for them all;
- `bundle.pem`, the system's CAs and that CA, which `SSL_CERT_FILE`,
  `REQUESTS_CA_BUNDLE`, and `CURL_CA_BUNDLE` name (`NODE_EXTRA_CA_CERTS` names
  `ca.pem`).

The CA is added to the system's store and to Firefox's policy
(`Certificates`, in the Nuke and Unreal images), and its key is thrown away
once the leaf is signed. The bundle is written even where no CA can be made, as the
system's own CAs. The proxy then runs as the session's user before anything
of the session starts, and session.sh starts it again within a second whenever
it ends.

Checked on 2026-12-01 in a sandbox, against a stand-in relay that forwards
with that sandbox's own egress:

- `curl https://treg.to/catalog/search?q=voice` through the proxy answered 200
  with treg's 13 voice tools;
- Python's `requests` read a tool's catalog entry through it;
- with 100 programs at once, 300 relayed requests went through in 1.7 s;
- a blind tunnel carried 200 MB at about 1 GB/s;
- a killed proxy was listening again 0.7 s later.

## Files

`/home/ubuntu/workspace` is the Modal Volume `selkies-workspace`, which
outlives every Sandbox: Blender starts in it, and what is saved there is there
in the next session. A file the page uploads lands there too, and the page's
file list and downloads are of it. The rest of the filesystem is the image's
and is gone when the session ends.

Blender's own state is in the workspace too: its preferences, add-ons, and
extensions under `.blender`, and its auto-saves in the project folder's
`.blender/autosave`, which File > Recover > Auto Save lists. A session that
ends with Blender open, by the idle timeout, its lifetime, or `down`, has
Blender quit first and keeps the scene it had open; the next session's Blender
on the same project opens that scene again as Blender's own recovery does, an
unsaved scene still unsaved and a saved file under its own path with the
changes that were not saved. A Sandbox that is killed outright, from Modal's
dashboard or by a crash, keeps only the last auto-save.

### Between two running sessions

A session sees the Volume as it was when its Sandbox started. What it writes
is on the Volume within seconds (1.5 to 5 s, with or without a `sync`), and a
session started after that has it, but a session already running never sees
it: Modal cannot reload a Volume under an application that holds files open
on it (`Sandbox.reload_volumes` answers that open files prevent it), and a
session's application always does. `send` carries a file or a folder from one
running session into the other instead:

```bash
addons/modal/selkies-modal send --name score --to cut /home/ubuntu/workspace/projects/trailer/handoff/mix.wav
```

The bytes pass through the machine that runs the command, 8 MiB in hand at a
time, from a command of the sending session to a command of the receiving one
(`send_file` in `sandbox.py`); the file appears under its name only once all
of it arrived, as the session's user's, and a folder goes as a tar stream. A
second path names where it goes in the receiving session when that is not the
same path. Between two CPU sessions, from a machine outside Modal: 1 MB in
1.7 s, 100 MB in 5.6 s, 1 GB in 42.7 s (24 MB/s), each with the same SHA-256 on
both sides. What the receiving session got is in its own mount, so it reaches
the Volume from there too. A FilmCraft session running since before a
SoundCraft session bounced a WAV imported it once `send` had brought it.

## Moody's Blender tools

`selkies-modal-blender-tool` runs a script (`run`), converts a model
(`convert`), or runs one of seven tools on a saved `.blend` of the
project (`blender/blender_tool.py`, its side inside Blender
`blender/moody_blender.py`), and prints what it made as one line of JSON; one
that refuses (no such camera, a file that is not a `.blend`, a clip whose
first frame is after its last) says why in a sentence and ends with status
1. Each runs in a Blender with no window, on the file as it was last saved,
so the Blender on the page stays free and the file is never written.
Everything goes under `renders/` in the project folder. The Blender image,
the Unreal desktop, which carries Blender too, and the Cut Room's image, which
is the agent's workspace, all have it (`with_blender_tools`): no window, no
display, and no GPU are needed.

A tool makes a **glimpse** unless told `--final`: the same picture at 640
pixels on its long side (480 for a clip, 320 for a frame of a sheet), with at
most 16 samples and the denoiser on, and nothing else of the look changed. The
full render is the same command with `--final`: the file's own size, and its
samples up to 128 unless `--samples` says more. A glimpse reports
`final_render_minutes`, so the person can be asked whether the full render is
worth its time before any of it is spent.

| Tool | What it does | T4 machine | Machine with no GPU |
|---|---|---|---|
| `render FILE` | The frame the file was saved on, or `--frame N`, as a glimpse; `--final` in full | 6.5 to 6.8 s; in full 10.2 to 10.6 s, a close view through glass 13.7 to 14.1 s | 5.6 to 7.1 s; in full 25 to 28 s, the close view 40 s |
| `render FILE --from F --to L`, `--animation` | A clip; its glimpse refines within `--within` seconds (90 unless given): a few frames across the range, then the frames between, so a heavy scene gives a flipbook of evenly spaced frames (`every`) in the time a light one gives every frame | 12 frames in 5.9 s; 48 frames of a rigid-body simulation in 10.4 s; 12 frames in full, at 1920 x 1080, in 76.7 s | 12 frames in 7.3 s; the 48 frames in 19.3 s; the 12 in full in 294 s |
| `turntable FILE TARGET...` | The named objects or collections turning once in front of the file's own camera and lights; nothing is keyed into the file | 96 frames in 15.9 s; 6 frames in full in 40.8 s | 96 frames in 38.0 s; 6 in full in 140 s on one start of the machine and 215 s on another |
| `orbit FILE [--target NAME]...` | A camera the tool brings, circling what was named, or everything, fitted to its bounds | 96 frames round everything in 12.6 s | 27.6 s |
| `cameras FILE` | A glimpse from every camera of the file, on one labeled sheet | two cameras in 4.6 s | 3.4 s |
| `sheet FILE` | `--count` frames (12 unless given) evenly spaced over the scene's range, on one sheet | 12 frames in 5.8 s | 5.2 s |
| `looks FILE` | One glimpse under several view settings, side by side: the frame is rendered once into OpenEXR and each look is a save of it | four looks in 4.6 s | 3.8 s |
| `health FILE` | What would spoil a render or an export, and what makes a render slow, as `renders/<file>-health.md` | 3.2 s | 2.3 s |

Measured on 2026-12-03 with `selkies-modal`'s own sessions, a `T4` (Tesla T4,
15 GiB) and one with no GPU, both reporting 18 cores, on a file of a few objects, one
of glass, on a floor under a sky (1920 x 1080, 128 samples, Cycles) and on a
48-frame file of falling boxes (1280 x 720). The times are the tool's own
`render_seconds`: Blender starting, the file loading, the render, and its
pictures being written; the first glimpse after a machine starts took 9.6 s
on the T4. The glimpses of a clip, a turntable, and an orbit were measured on
both machines before a glimpse timed a frame of the full render, which adds
the 1.4 to 2.0 s that frame took on the T4 and the 2.3 to 3.8 s it took
without a GPU: with it, a glimpse of 12 of the falling boxes' frames took
7.8 s on the T4 and 9.2 s without a GPU. Cycles rendered
on `OPTIX: Tesla T4` with the GPU 98 to 99% busy in the full renders. EEVEE
draws in software on these machines (`OPENGL: llvmpipe`), on the T4 as
elsewhere: its glimpse of the same still took 20.3 s on the T4 and 15.4 s
without a GPU, so Cycles is the engine the tools render with, whatever engine
the file names, unless told `--engine BLENDER_EEVEE`; `health` notes a file
that names another.

- **The estimate.** A Cycles glimpse ends with a frame of the full render
  (its size, its denoiser, its file format) cut short after a second of
  sampling (`timed_frame`). A frame in full is taken to be that one plus the
  samples it did not get to, each at the time the ones it took did; Blender
  starting and the scene being built are counted once, however many frames
  (`final_seconds`). Against the full render it predicted, the estimate was
  0.98 to 1.24 times the measured time over seven stills, clips, and a
  turntable on the T4, and 0.97 to 1.36 times over six without a GPU. It is
  high where a picture is largely empty background, which adaptive sampling
  finishes early and the estimate does not model, and on the first run after
  a machine starts. A seventh case without a GPU came out low, 0.70: six
  frames of a turntable in full took 215 s where another start of the same
  machine had rendered them in 140 s. A session reserves 2 cores and uses
  more as it finds them, so a full render on the processor can run past its
  estimate. Scaling the glimpse's own time by pixels and samples was
  twice too high on the T4, since a picture of 640 pixels keeps neither a GPU
  nor 18 cores busy, and timing only the first four samples at full size was
  1.3 to 1.7 times too high there, since a GPU takes its first samples in
  small, slow batches. EEVEE reports no samples, so its glimpse is scaled
  whole.
- **Simulations.** A file with a simulation that is not baked (rigid bodies,
  cloth, soft bodies, particles, a fluid domain with nothing baked or one
  that keeps its cache as it plays, a simulation zone) is stepped from the
  simulation's first frame before the frame asked for is rendered, since a
  Blender that jumps to a frame shows such a simulation at its start. The
  report says so (`simulation`); `health` advises baking before a long full
  render.
- **Cameras.** A camera named with `--camera`, each camera of `cameras`, and
  the orbit's own hold where the file's timeline markers name cameras, which
  would otherwise take the render back at the first frame change. With none
  named, the markers switch cameras as the file means them to, and the
  report's `camera` lists each one used.
- **Sound.** A clip that has every frame carries the sound of the file's
  sound strips, mixed down for the clip's range (`sound`); a flipbook leaves
  frames out, so it has none.
- **A stopped full render.** A full clip keeps its frames in
  `renders/<name>-final/`, and the same command on the same file renders only
  the frames that are not there. A frame is written under another name and
  moved onto its own once whole, so a render stopped while it writes leaves
  no half-written frame for the next start to take as done. A still keeps no
  frames, so a full still of the same name leaves the clip's where they are.
- **Names.** `--name` is made a file name (lowercase, hyphens), so nothing a
  tool writes leaves `renders/`; each camera's picture of `cameras` is
  numbered, since two names can read alike as file names.
- **Checks on what was made.** A still, and each look of `looks`, reports its
  `brightness`, and a still or a clip a `warning` where it is all but black;
  a clip names in `odd_frames` each frame unlike both its neighbors where
  those two are alike: one further from both than 1.25 times their distance
  apart, where steady motion measured 0.24 to 0.76 and three small objects
  missing for a frame 1.75.
- **What a render shows.** `health`'s counts and an orbit with no `--target`
  take only the objects a render shows: not those hidden from renders, nor
  those in a collection that is hidden from them or left out of the view
  layer. With no target the orbit is fitted to all of those, a large floor
  included: on the test file that put the camera 154 m away. Name the
  subject. An empty that instances a collection counts by what the
  collection holds, where the instance puts it, for `turntable` and `orbit`.

### Scripts and conversions

```bash
selkies-modal-blender-tool run SCRIPT [--file IN.blend] [--save OUT.blend] [--within SECONDS] [--glimpse]
selkies-modal-blender-tool convert IN OUT... [--cameras] [--lights] [--glimpse]
```

`run` executes a Python script on an empty scene or on `--file` and saves the
scene (`blender/script_kit.py`). Every `bpy.ops` call updates the scene's
dependency graph, at a cost that grows with the scene, so the operators scripts
call once per object (mesh primitives, lights, cameras, empties, shading,
`transform_apply`, deselect, `modifier_add`) are done through the data API
instead, with the same result (`blender/fast_ops.py`; `test_fast_ops.py` runs a
script both ways and compares the scenes). A script of 4,200 objects had made
3,300 of them after 18 minutes with the operators, and ran to its end in 8 to
12 s without them. The script's own render is held,
what it saves or exports goes into the project folder, a line of progress comes
every few seconds, and at `--within` (60 s unless given) it is stopped, the
scene is saved, and the report names the slowest operator. `--slow` runs it
with the operators as they are.

`convert` reads and writes `.blend`, GLB, glTF, FBX, OBJ, STL, and USD
(`blender/convert_kit.py`), adds a `.blend` where none was asked for, and reads
every file it wrote back to report what each holds. A GLB or glTF leaves the scene's
cameras and lights out unless `--cameras` or `--lights` asks. `--glimpse`, on either,
adds a picture: a still, or, where something moves, a clip of at least 32
frames with a sheet of four of them, both from one Blender
(`first_look`, `merge_still`: meshes that never move are rendered as one,
which made a frame of 4,200 objects several times quicker). A camera is fitted
where the file has none, and light is lent (`blender/light_kit.py`) to a file
with only the new file's gray world and at most one sun or point lamp: a
daylight sky for a place, a studio for one object, the exposure checked on a
thumbnail. `light FILE` writes it into a copy. `angles FILE` shows a model
from three sides.

On 2 processors with no GPU (`taskset -c 0,1`, 2026-12-26) a 640-pixel glimpse
with Cycles took 5 s on a scene of 200 objects and 7 s on one of 4,400, in
1.3 GB of memory; `--engine BLENDER_WORKBENCH` took 1 and 2 s, and EEVEE 16 s.
A glimpse on the processor stops sampling at 15 s whatever the scene.

`--good` on `render`, `turntable`, and `orbit` is the clip to deliver: up to
960 pixels, its real length at the file's rate, in about two minutes, some
frames rendered and the ones between made from their depth and motion
(`blender/between.py`). `cut_off` says what a camera leaves out and `--whole`
widens the lens to hold it (`blender/framing.py`). A full clip run outside a
job and expected to take over 3 minutes stops and names the job command.

A full render that could outlast a command's wait is run as a session job,
`selkies-modal-job start render -- selkies-modal-blender-tool render FILE
--final`, which the session counts as use while it runs.

A script run with `run` imports the asset kit (`import asset_kit as k`,
`blender/asset_kit.py`, materials in `blender/material_kit.py`): verbs for
building any object (rounded boxes, lathes, tubes, lofts, cushions, limbs,
scattered leaves, cuts, mirrors, text) and `finish`, which sizes it in meters,
stands it on the floor, names it, lights it, checks that nothing floats, and
saves a `.blend` and a `.glb`; the run's answer reports its size, parts,
triangles, and what floats and how far.

`selkies-modal-pose-tool pose FILE POSE...` poses a humanoid or a four-legged
model from words: named poses (`blender/poses.json`) or a table of body parts
(`blender/body_pose.py`), on rigs of any naming, giving a model without one a
skeleton (`blender/auto_rig.py`), which reads it as it renders and keeps its
separate hard parts rigid. Skirts, capes, long hair, and beards hang loose by
their own rules (`blender/drape.py`), and `--seat` and `--hold` set the figure
on a thing and put things in its hands (`blender/props.py`). A kit script names its figure's joints
(`asset_kit.joints`), which `finish` keeps on the model; without them they are
read from its parts, or a one-piece figure's outline (`blender/figure_parts.py`).
Each pose is checked in words, a part that came away, stretched, or stands far
off said first,
and drawn from two sides, a kit model in its materials; several make a sheet,
and `--loop` a keyed loop.

`selkies-modal-pose-tool` also poses a rigged character like a reference picture
(`blender/pose_tool.py`, its side inside Blender `blender/pose_kit.py`, the
arithmetic `blender/pose_math.py`): the poses the files already hold, the rig
in words, a gridded reference to read joints from, the reference's camera, a
solve from the marked joints with a turntable frame or a depth picture for
what one camera cannot show, a comparison sheet, and the transparent render.
It reads `.blend`, `.glb`, `.gltf`, and `.fbx`, never writes the file it
reads, and puts everything under `renders/pose/`.

## Nuke

`--app nuke` starts a session for Foundry's Nuke instead. Foundry hands Nuke
out behind a login and a license its user accepts, so the image does not carry
it; the session installs it into the workspace once, at the user's word:

```bash
addons/modal/selkies-modal up --app nuke --name nuke --workspace team/nuke --gpu T4 --memory 16384
```

1. A workspace with no Nuke opens Firefox on Foundry's download page, with
   instructions on top. The user signs in and downloads Nuke for Linux (the
   `.tgz`), which saves into the workspace's `Downloads`; or they upload that
   file through the page's Files panel. A transfer still arriving counts as
   use, so the idle timeout does not end the session in the middle of it.
2. Once it has arrived, a window asks whether to install it, naming Foundry's
   license. Only on "Accept and install" does Foundry's installer run, into
   the workspace (`.apps/nuke`); the archive is then removed.
3. Every later session on that workspace opens Nuke directly. Nuke's settings
   (`~/.nuke`) and Foundry's sign-in (`~/.local/share/Foundry`,
   `~/FoundryLicensing`) are kept in the workspace too, and a script that was
   never saved is auto-saved there (`.nuke-autosave`).

A Nuke session is a desktop: a taskbar keeps Nuke, Firefox, and the setup's
windows in reach however they are minimized, and Nuke is in the start menu to
open again once closed.

Once a workspace has Nuke, `up` copies it into the session image (`/opt/nuke`)
and the session opens that copy: from the Volume, Nuke 17.1 took over seven
minutes to open on a new machine, and from the image 19 s. The copy is made
once per Nuke version, which took 50 minutes for its 15 GB, and later starts
reuse it.

Without its window, `nuke-run` runs Nuke with the interactive license, which a
login license for one person carries where it has no render license, and
`selkies-modal-job` runs a long command in the background, counting as use of
the session while it runs (`moody/hermes/gpu-studio/SKILL.md` has the
commands).

`--workspace` keeps a session's files in one directory of the Volume, so a
team's Nuke and its scripts are apart from everything else there.

## FilmCraft

`--app filmcraft` starts a session for
[FilmCraft](https://github.com/storytold/filmcraft), the open-source video
editor, which an agent can drive through its command channel while a person
works in the same window:

```bash
addons/modal/selkies-modal up --app filmcraft --name film --gpu none --env SELKIES_MODAL_PROJECT=projects/trailer
```

The image installs the Debian package of FilmCraft's GitHub release, checked
against the hash the release's `SHA256SUMS.txt` lists (`FILMCRAFT_VERSION` and
`FILMCRAFT_SHA256` in `sandbox.py`; updating is a bump of both). FilmCraft
opens maximized, on a project of the session's project folder:

- The folder is `SELKIES_MODAL_PROJECT`, a path relative to the workspace,
  else `projects/default`. FilmCraft opens the newest `.fcproj` there, and in
  a folder with none creates `project.fcproj`, so Save, auto-save, and the
  agent's `file.save` all write where the next session looks. Media and
  exports go in the same folder, where every engine of the project reads them.
- Unsaved changes outlive the session. FilmCraft journals them within about a
  second of each edit into `.filmcraft` in the project folder (its data folder:
  preferences, logs, recovery), and the next session's FilmCraft restores them,
  still unsaved. The folder is the project's own, so one project's changes are
  never restored into another.

### Its command channel

Every menu item, button, and drag in FilmCraft is one of its 700-odd commands,
which its control channel runs exactly as the window does
([FilmCraft's protocol](https://github.com/storytold/filmcraft/blob/main/docs/control-protocol.md)).
The channel listens on the Sandbox's loopback only (port 9876), and FilmCraft
refuses any request without the session's own token, which `up` makes with the
session's other two and nothing outside the Sandbox holds. Requests therefore
go from inside the Sandbox: `filmcraft` sends JSON requests, one per line, and
prints each reply.

```bash
addons/modal/selkies-modal filmcraft --name film <<'EOF'
{"method": "engine.execute", "params": {"command": "file.import", "params": {"paths": ["/home/ubuntu/workspace/projects/trailer/media/shot01.mp4"]}}}
{"method": "engine.execute", "params": {"command": "file.newSequenceFromClip", "params": {"items": [1]}}}
{"method": "engine.execute", "params": {"command": "file.exportMedia", "params": {"path": "/home/ubuntu/workspace/projects/trailer/exports/cut1.mp4", "format": "h264", "hardwareEncoding": "auto"}}}
{"method": "engine.execute", "params": {"command": "jobs.list"}}
EOF
```

```text
{"id":null,"ok":true,"result":{"errors":[],"items":[1]}}
{"id":null,"ok":true,"result":{"clips":[6,7],"sequence":4}}
{"id":null,"ok":true,"result":{"cancel":"jobs.cancel","job":1,"path":"...","poll":"jobs.list","warnings":[]}}
...
```

A refused request comes back as `{"ok": false, "error": "..."}` with
FilmCraft's reason, and the status is then 1. The first request waits for
FilmCraft to be ready (`--wait`, 60 s unless given). From Python, the control
plane's way in, `filmcraft_call(sandbox, method, params, timeout)` sends one
request and returns its result, raising `RuntimeError` with FilmCraft's
message. FilmCraft answers a request within 60 s or gives up on it, so an
export is started without `wait` and followed with `jobs.list` until its job
is `finished`; `engine.commands` lists every command with its parameters.

### Graphics and speed

A Sandbox has no `/dev/dri`, so nothing presents into the session's display
through a GPU: the window draws through Mesa's Vulkan in software (lavapipe)
on every machine (`WGPU_BACKEND=vulkan`), and FilmCraft composites the
monitors on the CPU. NVIDIA's Vulkan cannot present into the display (wgpu
reports an error asking it and moves on to lavapipe; `vulkaninfo` crashes on
the NVIDIA driver Modal mounts), and OpenGL is Mesa's software rasterizer on
both. What a GPU machine adds is NVDEC to decode, NVENC to export H.264 when
the export asks for `hardwareEncoding: "auto"` (`perf.stats` counts the frames
it encoded under `export.hardware`), and the export renderer, which reaches the GPU
through Vulkan without a display; with a blur on every clip it loaded the T4
but was no faster than the CPU, the encoder being the slow part. Measured on
16 s and 64 s of 1080p30 H.264 media, from inside the Sandbox:

| | `--gpu none` | `--gpu T4` |
| --- | --- | --- |
| `up` until Selkies listens | 4 to 6 s | 10 to 13 s |
| A request that needs a UI frame (`ui.inspect`) | 20 ms | 28 ms |
| Seek to the new picture in the Program monitor, median (slowest of 10) | 68 ms (259 ms) | 107 ms (233 ms) |
| 6 s of playback at the monitor's 1/2 resolution | 181 frames, none dropped | 170 frames, none dropped |
| Export of 64 s to H.264 MP4 | 22.9 s, FilmCraft's software encoder | 16.9 s with NVENC; 34.6 s with the software encoder |

Editing is as responsive without a GPU as with one, so `--gpu none` serves
cutting, and a T4 pays for itself on long exports.

## PhotoCraft

`--app photocraft` starts a session for
[PhotoCraft](https://github.com/storytold/photocraft), the same team's photo
editor, installed the same way from its release (`PHOTOCRAFT_VERSION`,
`PHOTOCRAFT_SHA256`) and opened in the same project folder, so it reads and
writes the files a FilmCraft session of that project does:

```bash
addons/modal/selkies-modal up --app photocraft --name poster --gpu none --env SELKIES_MODAL_PROJECT=projects/trailer
```

### Coming back to the work

PhotoCraft has no project file that names its open documents, so a session
comes back to the last one's work by PhotoCraft's own two means
(`photocraft/autostart`):

- **Saved work.** PhotoCraft opens on the document at the top of the project
  folder that was saved last (`.pcraft`, `.psd`, or `.psb`).
- **Unsaved changes.** PhotoCraft's settings and the recovery copies it keeps
  of changed documents are in `.photocraft` in the project folder. A project's
  first session sets the recovery interval to one minute, the shortest
  PhotoCraft takes, where its own default is ten. PhotoCraft looks at that
  clock only as it draws a frame, and a window nobody touches draws none, so
  the session asks it for the list of open documents every 20 s, which has it
  draw one. At the next start PhotoCraft reopens each copy, changed and under
  the name and path it had, beside the saved document unless the copy is of
  that same file.

Stopped and started on a 7200 by 10800 pixel poster with eleven layers, a
session had the saved poster and an untitled document with unsaved changes
open again 8 s after Selkies listened. What `down` can lose is what changed in
the minute and a half before it; the idle timeout is longer than that, so a
session it ends loses nothing. A recovery copy is a folder of one small file
per tile (1,800 for that poster), which the Volume fetches on first read: the
session reads them together before PhotoCraft starts (4 s), where PhotoCraft
reading them one after another took three minutes.

### Driving it

PhotoCraft's control channel answers JSON requests, the same commands its
interface runs (1,009 of them in 0.23.1, `docs/control-protocol.md` in
PhotoCraft). It listens on the Sandbox's loopback only (port 7878), and serves
a connection only once it has authenticated. `photocraft` sends JSON requests,
one per line, from inside the Sandbox, and prints each reply; for each it
answers PhotoCraft's challenge, an HMAC over two nonces keyed with the
session's own token, which `up` makes with the session's others, so the token
never crosses the socket (`photocraft/control.sh`).

```bash
addons/modal/selkies-modal exec --name poster -- mkdir -p /home/ubuntu/workspace/projects/trailer/exports
addons/modal/selkies-modal photocraft --name poster <<'EOF'
{"method": "engine.execute", "params": {"command": "file.new", "params": {"width": 7200, "height": 10800, "resolution": 300, "name": "Poster", "background": "#0b0d1a"}}}
{"method": "app.open", "params": {"path": "handoff/filmcraft-to-photocraft/poster-frame-shot01.png"}}
{"method": "engine.execute", "params": {"command": "layer.copyToDocument", "params": {"document": 0, "center": true, "name": "Key art"}}}
{"method": "engine.execute", "params": {"command": "file.close", "params": {"document": 1}}}
{"method": "engine.execute", "params": {"command": "type.create", "params": {"x": 3600, "y": 8350, "text": "THE LONG DUSK", "align": "center", "font": "URW Gothic", "fontStyle": "Demi", "size": 132, "color": "#f6efe4"}}}
{"method": "app.save", "params": {"path": "exports/poster.psd"}}
EOF
```

```text
{"id":null,"ok":true,"result":{"document":0}}
{"id":null,"ok":true,"result":{"name":"poster-frame-shot01.png","path":"handoff/filmcraft-to-photocraft/poster-frame-shot01.png","warnings":[]}}
{"id":null,"ok":true,"result":{"document":0,"layers":[6],"offset":[2640,4860]}}
{"id":null,"ok":true,"result":null}
{"id":null,"ok":true,"result":{"bounds":[1538,7936,5654,8359],"layer":7}}
{"id":null,"ok":true,"result":{"path":"exports/poster.psd","warnings":[]}}
```

The image opens as a document of its own, so its layer is copied into the
poster and it is closed again. A refused request comes back as `{"ok": false, "error": "..."}` with
PhotoCraft's reason, and the status is then 1; the first request waits for
PhotoCraft to listen (`--wait`, 60 s unless given). From Python, the control
plane's way in, `photocraft_call(sandbox, method, params, timeout)` sends one
request and returns its result, raising `RuntimeError` with PhotoCraft's
message, as `filmcraft_call` does. What the channel reads and writes is the
project folder alone, through `app.open` and `app.save` with paths relative to
it; PhotoCraft refuses its own file commands there (`file.placeEmbedded`,
`file.saveACopy`), paths outside the folder, and a folder that does not exist
yet. PhotoCraft gives up on a reply after 60 s without undoing what it
started, so a long filter is started with `"wait": false` and followed with
`jobs.list`. `photocraft-cli`, in the image beside it, is the same engine
without a window (`photocraft-cli commands --json --filter blur`,
`photocraft-cli convert in.tif out.webp`).

### Graphics and speed

A Sandbox has no `/dev/dri`, so nothing presents into the session's display
through a GPU, a T4's included: the window is Mesa's software rasterizer, and
PhotoCraft then composites every document on the CPU whatever rendering mode
it is in (`render path: all documents: CPU (softwareAdapter)` in its log). A
project's first session therefore sets PhotoCraft's CPU compatibility mode,
which is that same path without the notice its automatic mode puts over the
window at every start. The five combinations of rendering mode (`cpu`,
`auto`, `gpu`) and window backend (OpenGL, or Vulkan with `WGPU_BACKEND`) ran
the same work within the spread between machines, and a T4 was no faster.
Measured from inside the Sandbox on the poster above, 7200 by 10800 pixels at
300 ppi with eleven layers:

| | 2 cores, 4 at most (Moody's `cpu` tier) | 18 cores |
| --- | --- | --- |
| A request that reads or sets a value (`layer.list`, `layer.setProps`) | 0.1 s | 0.1 s |
| Opening the saved poster (27 MB) | 1.9 s | 1.3 s |
| Free Transform of a 13056 by 7344 smart object | 7.4 s | 3.6 to 4.4 s |
| Gaussian Blur, radius 12, on a full-canvas layer | 2.0 s | 1.1 s |
| Unsharp Mask on a full-canvas layer | 3.0 s | 1.7 to 2.0 s |
| A brush stroke's frame: canvas, whole interface | 14 ms, 27 ms | 7 to 12 ms, 16 to 24 ms |
| Save as PNG, as layered PSD | 3.0 s, 5.7 s | 1.4 to 1.6 s, 3.1 to 3.4 s |

The whole poster (a film frame as a masked smart object, two adjustment
layers, a grain layer, four type layers, and PSD, PNG, JPEG, and `.pcraft`
saves) took 67 s as 34 calls of `photocraft_call` on the smaller machine, each
call costing 0.3 s to reach the Sandbox. More cores make the heavy steps
faster and a GPU does not, so `--gpu none` is the machine for PhotoCraft.

### Between sessions

A session sees the project folder as it was when the session started: a file
another session writes afterwards does not appear in it, and Modal cannot
reload the Volume under a running session while its application holds files
open there (`Sandbox.reload_volumes` answers that open files prevent it). A
file is on the Volume about 5 s after it was written (one of 368 MB as soon
as one of a few bytes), and a session started 4 s after an export did not
have it, while one started a minute later did. So work moves between two
applications by exporting in one and either carrying the file into the other
while it runs (`send`, under Files) or waiting until the file has reached the
Volume and starting the other: a frame FilmCraft exported
(`file.exportFrame`) opened as a poster's key art in a PhotoCraft session
started after it, and that poster, saved as a 2048 by 3072 PNG, loaded as a
texture in a Blender session started after that.

## CADCraft

`--app cadcraft` starts a session for
[CADCraft](https://github.com/storytold/cadcraft), the same team's open-source
2D drafting application (layers, dimensions, hatches, blocks, paper-space
sheets, constraints; DXF and DWG), which an agent drives through its command
channel while a person drafts in the same window:

```bash
addons/modal/selkies-modal up --app cadcraft --name plan --gpu none --env SELKIES_MODAL_PROJECT=projects/house
```

The image installs the Debian package of CADCraft's GitHub release, checked
against the hash the release's `SHA256SUMS.txt` lists (`CADCRAFT_VERSION` and
`CADCRAFT_SHA256` in `sandbox.py`; updating is a bump of both), as FilmCraft's
is. CADCraft opens maximized, on a drawing of the session's project folder
([`cadcraft/autostart`](cadcraft/autostart)):

- It opens the newest `.dxf` or `.dwg` in the folder, and in a folder with
  none a new `drawing.dxf`, metric (millimeters, the ISO-25 dimension style),
  so Save and the agent's `app.save` write where the next session looks.
  CADCraft also keeps an empty `Drawing1` tab beside it.
- Its settings folder (preferences, logs, plotters, autosaves) is `.cadcraft`
  in the project folder, so one project's autosaves are never offered in
  another.
- Work outlives the session. A session that ends by its idle timeout or
  `down` first saves every drawing with unsaved changes
  ([`cadcraft/keep.sh`](cadcraft/keep.sh), which `session.sh` runs): a drawing
  with a file is saved to it, the file as it was kept beside it as
  `<name>.bak`, and one never saved goes into the folder under its title
  (`Drawing2.dxf`). A session cut off with no chance to (the Sandbox's
  lifetime, a crash) leaves CADCraft's autosave, which the next session
  offers in its Drawing Recovery window and the `drawingrecovery` command
  lists; each start sets the autosave interval to one minute (`SAVETIME`),
  CADCraft's shortest. Measured: two drawings with unsaved changes, `down`
  (5 s), `up`, and both were there, the one that had been in front open; a
  circle drawn 75 s before the Sandbox was terminated outright came back from
  the autosave. CADCraft's window closes with the display at the end of a
  session, which it records as a crash report of under 1 kB in
  `.cadcraft/crash-reports`.

The control channel is CADCraft's JSON lines on the Sandbox's loopback (port
9878; [its protocol](https://github.com/storytold/cadcraft/blob/main/docs/control-protocol.md)).
CADCraft makes the channel's token itself each time it starts and writes it to
a file only the session's user reads, so the launcher holds none: the client
in the session ([`cadcraft/control.sh`](cadcraft/control.sh)) reads it for
each request.

```bash
addons/modal/selkies-modal cadcraft --name plan <<'EOF'
{"method": "engine.execute", "params": {"command": "rectang", "params": {"p1": [0, 0], "p2": [4600, 4000]}}}
{"method": "engine.execute", "params": {"command": "export", "params": {"path": "exports/plan.pdf"}}}
{"method": "drawing.inspect", "params": {"entities": false}}
EOF
```

Each reply is CADCraft's own line, `{"ok": true, "result": ...}` or `{"ok":
false, "error": ...}`, and the status is 1 when one was refused. From Python,
`cadcraft_call(sandbox, method, params, timeout)` sends one request and
returns its result, raising `RuntimeError` with CADCraft's message; the
control plane's `engine_call` finds it by that name. `engine.execute` runs any
of the 517 commands `engine.commands` lists, without opening a dialog.

It writes DXF, DWG, PDF, SVG, and PNG, and has no 3D: `export` refuses STL,
STEP, IGES, OBJ, and glTF. A drawing goes to Blender as its DXF, read there
with `ezdxf` (`moody/skills/cadcraft/references/handoff.md` has the recipe: a
4600 × 4000 mm room's walls arrived 4.6 × 4.0 × 2.7 m).

Two sessions on one workspace do not see each other's new files while both
run: a Sandbox sees the Volume as it was when it started (a file written 13 s
before a start was there, one written 1 s before was not, one written after
never appeared, and `reload_volumes` is refused while the session has files
open). A hand-off is therefore export, then `send` the file to the session
that reads it, or start that session after the export.

### Graphics and speed

The window draws through Mesa's Vulkan in software (`WGPU_BACKEND=vulkan`,
lavapipe), as FilmCraft's does, and a drawing is light work for it. Measured
with `--gpu none` on the default two reserved cores; a GPU session was not
measured, a Sandbox having no render node for it to draw through:

| | |
| --- | --- |
| `up` until Selkies listens, image cached | 4 to 7 s; CADCraft answers 0.4 to 0.7 s later |
| The image, built once | 71 s |
| A request through `cadcraft_call` | 0.29 s median, the Sandbox's exec around a request that takes 28 ms from inside |
| A frame of a dimensioned room plan (362 primitives) | 1.4 ms; 206 frames for 200 zooms |
| `ui.screenshot`; `ui.render` at 2400 × 1600 | 0.26 s; 0.49 s |
| A dimensioned plan, its A3 sheet, a part drawing, and 12 exports | 129 requests, 38 s |
| CADCraft idle | 1.3 % of a core, 486 MB |
| `cadcraft-cli perf`, 200,000 objects | display list 83 ms, DXF write 0.9 s, read 1.5 s |

## VectorCraft

`--app vectorcraft` starts a session for
[VectorCraft](https://github.com/storytold/vectorcraft), the same team's vector
illustration application, for logos, identities, icons, and patterns, which an
agent drives through its command channel while a person works in the same
window:

```bash
addons/modal/selkies-modal up --app vectorcraft --name mark --gpu none --env SELKIES_MODAL_PROJECT=projects/brand
```

The image installs the Debian package of VectorCraft's GitHub release, checked
against the hash the release's `SHA256SUMS.txt` lists (`VECTORCRAFT_VERSION` and
`VECTORCRAFT_SHA256` in `sandbox.py`; updating is a bump of both, and a run of
the VectorCraft skill's recipes, `moody/skills/vectorcraft`). VectorCraft opens
in the session's project folder, the one every engine of the project shares:

- Its data folder (preferences, logs, recovery copies, the fonts folder a
  project names) is `.vectorcraft` in the project folder, so it stays with the
  project and outlives the Sandbox.
- A start opens the newest `.vectorcraft` document of the folder. A folder with
  none starts on the welcome screen: a document's size and color mode are a
  design decision, not a default. VectorCraft answers its channel a second or
  more before that document is open, so requests are held until it is
  (`vectorcraft/control.sh`), and the first answer already lists what the
  project has.
- Unsaved changes outlive the session. VectorCraft keeps recovery copies of
  modified documents, by itself every two minutes; the session asks it for one
  every 10 s (`vectorcraft/resume.sh`), since nothing that ends a Sandbox quits
  the application. The next start restores them as modified documents named
  `<name> [Recovered]`, which stand in for the saved file they came from and
  have no file of their own until saved to one (`file.saveAs` with a `path`).
  Measured: an object added and left unsaved was in a recovery copy 4 s later,
  and was there, with the document's artboards, layers, and swatches, after
  `down` (4 s) and `up` (8 s) on the same workspace and project folder.

### Its command channel

Every menu item and tool of VectorCraft is one of its 1,430 commands, which its
control channel runs as the window does
([VectorCraft's protocol](https://github.com/storytold/vectorcraft/blob/main/docs/control-protocol.md)).
The channel listens on the Sandbox's loopback only (port 7979) and reads and
writes the project folder alone: a path outside it is refused, and a relative
path is read against it. `vectorcraft` sends JSON requests from inside the
Sandbox, one per line, and prints each reply:

```bash
addons/modal/selkies-modal vectorcraft --name mark <<'EOF'
{"method": "engine.execute", "params": {"command": "file.new", "params": {"name": "mark", "width": 512, "height": 512}}}
{"method": "engine.execute", "params": {"command": "shape.ellipse", "params": {"x": 96, "y": 96, "width": 320, "height": 320}}}
{"method": "engine.execute", "params": {"command": "paint.setFill", "params": {"color": "#14213d", "ids": [2]}}}
{"method": "engine.execute", "params": {"command": "file.saveAs", "params": {"path": "mark.vectorcraft"}}}
{"method": "engine.execute", "params": {"command": "document.export", "params": {"path": "mark.svg", "artboard": 0}}}
{"method": "engine.execute", "params": {"command": "document.export", "params": {"path": "/tmp/mark.svg"}}}
## LightCraft

`--app lightcraft` starts a session for
[LightCraft](https://github.com/storytold/lightcraft), the same team's
non-destructive photo developer, installed the same way from its release
(`LIGHTCRAFT_VERSION`, `LIGHTCRAFT_SHA256`) and opened on the same project
folder, so it develops the photographs a PhotoCraft session retouches and a
FilmCraft session cuts in:

```bash
addons/modal/selkies-modal up --app lightcraft --name lab --gpu none --env SELKIES_MODAL_PROJECT=projects/shoot
```

LightCraft never changes a photograph: an edit is a record in its library, and
the library is in the project folder, so a person's work is there in the next
session with nothing to save.

- `lightcraft-library` holds the catalog (every photo's develop settings,
  history, versions, masks, ratings, and albums), the user's develop presets
  and saved export presets, and the preview cache. LightCraft appends each
  change to the catalog's journal and syncs it before it answers, so a session
  that ends by the idle timeout or `down` loses nothing. A new library starts
  empty, without LightCraft's demo photos.
- `.lightcraft` is its settings folder: the interface's state, the lens
  database once it is downloaded (LightCraft offers it at a project's first
  start), and the logs.
- Photos are imported in place, from wherever they are in the project folder,
  and stay there for the project's other engines.

One LightCraft session per project folder at a time: a library's lock file
does not reach from one Sandbox to another, so a second session opens the same
library and the two overwrite each other's catalog.

### Its command channel

Every menu item, slider, and brush stroke in LightCraft is one of its 600-odd
commands, which its control channel runs as the window does
([LightCraft's protocol](https://github.com/storytold/lightcraft/blob/main/docs/control-protocol.md)).
`lightcraft` sends JSON requests, one per line, and prints each reply:

```bash
addons/modal/selkies-modal lightcraft --name lab <<'EOF'
{"method": "engine.execute", "params": {"command": "library.import", "params": {"paths": ["/home/ubuntu/workspace/projects/shoot/photos"], "mode": "add"}}}
{"method": "engine.execute", "params": {"command": "develop.set", "params": {"values": {"light.exposure": 0.15, "light.highlights": -55}, "ids": [1]}}}
{"method": "engine.execute", "params": {"command": "app.export", "params": {"ids": [1], "dir": "/home/ubuntu/workspace/projects/shoot/exports/web", "format": "jpeg", "longEdge": 2048, "colorSpace": "srgb"}}}
EOF
```

```text
{"id":null,"ok":true,"result":{"index":0,"previewMode":"default"}}
{"id":null,"ok":true,"result":{"id":2}}
{"id":null,"ok":true,"result":{"objects":1}}
{"id":null,"ok":true,"result":{"background":true,"format":"vectorcraft","path":"mark.vectorcraft","status":"Saving mark.vectorcraft…","warnings":[]}}
{"id":null,"ok":true,"result":{"bytes":346,"format":"svg","path":"mark.svg","warnings":[]}}
{"error":"automation path rejected: outside the write root .../projects/brand: /tmp/mark.svg","id":null,"ok":false}
```

A refused request comes back as `{"ok": false, "error": "..."}` with
VectorCraft's reason, and the status is then 1. The first request waits for
VectorCraft to listen (`--wait`, 60 s unless given), which it does about a
second after Selkies. From Python, the control plane's way in,
`vectorcraft_call(sandbox, method, params, timeout)` sends one request and
returns its result, raising `RuntimeError` with VectorCraft's message; it is
what Moody's `engine_call` reaches for a VectorCraft engine. Lengths are points,
from the top left corner of the first artboard, with y down.

The release pinned here, 0.24.1, has no sign-in on its channel (its protocol
says so: "the port has no authentication"), so what guards it is where it
listens: the loopback of a Sandbox that is one person's. VectorCraft's main
branch signs each connection in with a token (an `auth` request first), and the
session is ready for the release that brings it: `up` makes
`VECTORCRAFT_CONTROL_TOKEN` with the session's other tokens, and the client
(`vectorcraft/control.sh`) sends the sign-in on every connection, which 0.24.1
answers as an unknown method and the client skips.

### Graphics and speed

No graphics variable is set. VectorCraft rasterizes its canvas on the CPU and
only composites the window through wgpu, and it lists the adapters that can
present into the display itself: on a T4 its log lists the Tesla T4 as
"can't show the window" and it draws on `llvmpipe (Vulkan, Cpu)`, the adapter
it also takes with no GPU. A GPU adds nothing to it, so `--gpu none`
is the machine. Measured on Moody's Starter shape (2 cores reserved, 4 at
most, 4 GiB), on a three-artboard identity document of 99 objects:

| | `--gpu none` |
| --- | --- |
| `up` until Selkies listens, then until VectorCraft answers | 4 to 5 s, then 1 s |
| One command through `vectorcraft_call`, median of 77 | 0.31 s, nearly all of it Modal's round trip |
| A request from inside the Sandbox (`ui.inspect`, which waits for a frame) | 108 ms with the client's start; the frame itself 2 ms |
| The canvas redrawn while an object is dragged (62 pointer events) | 2.6 ms a frame |
| The whole document at 2880x1800 (`vectorcraft-cli bench`) | 14 ms a frame |
| Export: SVG, a three-page PDF, a 2000 px PNG, seven icon files | 0.3 s, 0.3 s, 0.5 s, 0.5 s |
{"id":null,"ok":true,"result":{"duplicates":[],"failed":[],"imported":[1,2,3,4,5,6,7,8,9],"scanned":9,"sidecars":5}}
{"id":null,"ok":true,"result":null}
{"id":null,"ok":true,"result":{"files":[{"bytes":1455492,"height":1363,"path":"...","sidecars":[],"width":2048}]}}
```

A refused request comes back as `{"ok": false, "error": "..."}` with
LightCraft's reason, and the status is then 1. From Python,
`lightcraft_call(sandbox, method, params, timeout)` sends one request and
returns its result, raising `RuntimeError` with LightCraft's message.
`engine.commands` lists every command with its parameters. LightCraft answers
a request within 60 s or gives up on it, so a long export is started with
`background: true` and followed in `ui.inspect`'s `export`.

LightCraft's channel takes no token, unlike FilmCraft's and PhotoCraft's: it
listens on the Sandbox's loopback (port 7980), which nothing outside the
Sandbox reaches, and any process inside it can send it commands. LightCraft
listens a few seconds before its window draws its first frame and refuses what
arrives in between; the client sends such a request again until `--wait` is
over (60 s unless given).

The control channel has no command that returns a histogram, so the image
carries a reader for rendered files: `selkies-modal-histogram <picture>
[--region x0,y0,x1,y1]` prints a JPEG's, PNG's, or TIFF's size, pixel format,
embedded color profile, tonal percentiles, clipping, and channel means as
JSON, which is how an agent measures an edit (`ui.render` writes the picture)
and checks an export.

### Graphics and speed

A Sandbox has no `/dev/dri`, so LightCraft's window draws through Mesa's Vulkan
in software on every machine (`WGPU_BACKEND=vulkan`, as FilmCraft's does).
Without a GPU LightCraft finds only that software adapter and develops on the
CPU, which is its own choice ("the CPU pipeline is faster"); with one, its
develop pipeline runs on the GPU through Vulkan and the pictures come back to
the software window as pixels. OpenGL was tried for the window
(`LIGHTCRAFT_GPU_BACKEND=gl`): on the machine without a GPU its frames were no
quicker than the spread between runs, and on a T4 LightCraft's kernels fail to
build on NVIDIA's OpenGL. Measured from inside the Sandbox, on machines shaped
as a service starts them (the CPU request and twice it as the limit), with
raws of 24 to 33 megapixels:

| | 2 CPU, 4 GiB, no GPU | 4 CPU, 16 GiB, T4 |
| --- | --- | --- |
| `up` until the first request is answered | 6 s | not measured |
| A request that needs a frame (`ui.inspect`), median | 38 to 43 ms | 31 ms |
| A slider change until the finished picture in the window, median | 330 to 380 ms | 170 to 190 ms |
| Stepping to another photo until its finished picture, median | 1.3 to 1.4 s | 0.6 to 0.7 s |
| Export of one 33-megapixel raw: JPEG at 2048 px, JPEG at full size, 16-bit TIFF at full size | 2.3 to 2.6 s, 5.0 to 5.2 s, 7.0 to 7.3 s | 2.4 s, 3.0 s, 7.5 s |
| Export of 9 photos to JPEG at 2048 px | 11.6 to 12.9 s | 11.2 to 11.5 s |

The machine without a GPU serves developing and exporting; a T4 with its four
cores makes the sliders about twice as quick and all but the full-size JPEG
export no faster. The same four cores on a machine without a GPU were quicker
than either (a slider in 115 ms, the batch in 4.8 s).

## Unreal

`--app unreal` starts the machine an Unreal engine works on: the Unreal Editor
installed, Blender beside it, and a desktop that asks for no sign-in
([`moody/UNREAL.md`](../../moody/UNREAL.md)).

```bash
addons/modal/selkies-modal up --app unreal --name ue --gpu L4 --env SELKIES_MODAL_PROJECT=projects/capyverse
```

`up` prints the Unreal view's link beside the desktop's; `url --view unreal`
prints a new one.

### The editor, installed

The editor is Epic's precompiled Linux download (5.9), unpacked
into `UNREAL_ROOT` as the image's lowest layer above the base
(`editor_layer`, `unreal/unpack.sh`, without debug symbols), so each session
starts with it in seconds from Modal's image cache, as a machine of its own.
The download is made once, by an operator with an Epic account:

1. Start an Unreal session with no editor yet. Firefox opens on Epic's sign-in
   page and goes on to Epic's Linux download page; download the Linux build.
   Firefox saves it into the workspace's `Downloads`, which is
   `users/<user id>/Downloads/` on the Volume for a Moody session. In a session
   that already has an editor, for a newer build, open Firefox from the start
   menu and go to Epic's Linux download page (`https://www.unrealengine.com/linux`).
2. Keep it for every session and build the image with it:

   ```bash
   addons/modal/selkies-modal unreal-editor users/<user id>/Downloads/Linux_Unreal_Engine_5.9.0.zip
   ```

   It copies the file within the Volume to `shared/unreal/` and builds the
   Unreal image; the newest download there is the one installed, by its
   version, a release above every preview of that version
   (`unreal_editor_archive`). Deploy the
   control plane after it, which picks the image up at its next container.

Until a download is kept, the image is the desktop alone, and
`selkies-modal-unreal-open` says the editor is not installed. The editor of a
person's own Epic link (`unreal_image(registry_secret, version)`) is still
there for an app of status `byol`, which the catalog does not offer now.

### The desktop

1. A session whose image has the editor opens on the desktop, with no sign-in
   asked: Firefox is in the start menu for a person who wants to sign in to
   their own Epic account. A session with no editor yet opens Firefox, full
   screen, at Epic's sign-in page, for the operator's download. Firefox's own
   welcome (its terms, which the session does not accept on anyone's behalf)
   and, at times, Cloudflare's check that a person is there come first. Firefox's
   profile is the session's own: Firefox refuses one kept on the workspace
   Volume ("Your Firefox profile cannot be loaded"), so the sign-in is not kept
   between sessions.
2. A session given a GitHub repository clones it in the background, with a
   progress line (below). The GitHub client is in the quick launch: its Sign
   in opens GitHub in Firefox and comes back to the client by itself (Firefox
   hands GitHub's `x-github-desktop-auth` link to it without asking).
3. The client's File › Clone repository offers the clone folder: the project folder
   (`SELKIES_MODAL_PROJECT`) when the session has one, else `projects` in the
   workspace. Git LFS is installed for every repository, so the assets arrive
   with the clone.

The sign-in, the client's settings and list of repositories, and Git's name
and address are kept in the workspace (`SELKIES_MODAL_PERSIST`), so later
sessions open on the repository with nobody signing in again. The sign-in is in
GNOME's keyring, which has no login to unlock it here and is unlocked with a
fixed password: it is as private as the workspace and no more
(`unreal/github.sh`).

The client is [Desktop Plus](https://github.com/desktop-plus/desktop-plus),
a fork of GitHub Desktop that follows it release by release (3.6 now, the
version a studio runs on Windows) and publishes Linux packages
(`DESKTOP_PLUS_VERSION` and `DESKTOP_PLUS_SHA256` in `sandbox.py`). The older
Linux fork, shiftkey/desktop, installs and opens here too, but its last release
is 3.4.13 of February 2025, with the Electron of then holding the team's token
and open sign-in failures on Ubuntu (`unreal/install.sh`). Four things in its
bundled code are changed for the session (`unreal/desktop-plus.py`): its clone
dialog offers the session's folder, a repository named on its command line is
added without its Add dialog, it asks to initialize Git LFS only for a
repository whose hooks do not run LFS yet, and a session given a repository
opens on it rather than on the client's welcome. Each change is found by the
shape of the code it changes, which the build checks for, so a new version
that is not that shape fails the build rather than doing something else.

Firefox, Blender, and the client are on the desktop and in the quick launch
beside the start button. Blender is the blender app's, started in the project
folder with the Send to Unreal add-on enabled (the sidebar's Unreal tab;
[`unreal/send_to_unreal.py`](unreal/send_to_unreal.py)), and the launcher's
`blender` verb runs Python in it as in a Blender session.

### The team's repository, cloned at start

A project linked to a GitHub repository needs none of the steps above: the
control plane starts its session with the repository and a token for it in a
Modal Secret of that start, and the session clones it by itself.

```python
start_session(..., application="unreal", secrets=[modal.Secret.from_dict({
    "MOODY_GIT_REPO": "studio/capyverse", "MOODY_GIT_BRANCH": "main",
    "MOODY_GIT_TOKEN": token,  # a GitHub App user token for that repository, 8 hours
    "MOODY_GIT_NAME": "Dev Eloper", "MOODY_GIT_EMAIL": "dev@example.com",
})])
```

- **The clone.** As the desktop comes up, `selkies-modal-unreal-clone`
  ([`unreal/clone.py`](unreal/clone.py)) clones the branch into the clone folder
  (`<project folder>/<name>`) in the background, Git LFS's files included, with
  a progress line over Firefox. A folder that already holds the clone, from
  an earlier session on the workspace, is fetched, and fast-forwarded only when
  it is on that branch with no tracked file changed: local changes, local
  commits, and another branch are left as they are, and the status says so
  ("has local changes, not updated"). The commits carry `MOODY_GIT_NAME` and
  `MOODY_GIT_EMAIL`. The clone counts as use of the session while it runs.
- **The client.** The clone is in the project folder, where the agent finds
  its project (`unreal_projects`). The client opens a clone it is handed
  (`selkies-modal-unreal-github --cli-open=<path>`) added to its list with no
  question and no "Initialize Git LFS" (Git LFS is installed system-wide and
  the clone has its hooks), and with no welcome to sign in through. Where the
  clone fails, a line says why.
- **How far it is.** `clone_status(sandbox)` returns
  `{"state": "cloning" | "done" | "failed", "path": ..., "detail": ...}`,
  `detail` being one line: Git's progress, then Git LFS's ("fetching the Git LFS
  files: 49 of 109"), then what happened ("cloned studio/capyverse at main
  (13622e3); 109 Git LFS files fetched", "has local changes, not updated
  (origin/main fetched)", or GitHub's refusal in words). `path` is null until
  the clone starts. Asking does not count as use of the session.
- **The token.** It is in no remote URL, `.git/config`, log, or status, and no
  file of the workspace keeps it. The session's Git reaches it through a
  credential helper that reads it from the environment
  ([`unreal/git-credential.sh`](unreal/git-credential.sh)), given to the
  clone's commands alone with every other helper cleared, and asked only when
  GitHub refuses without it, so a public repository is cloned without sending
  it. The client cannot use such a helper: it runs every Git with the helpers
  cleared and its own in their place, and its own answers github.com only from
  an account signed in to the client. So the client is given the token as an
  `Authorization` header for that repository's address alone, in its
  environment (`http.<url>.extraHeader` through `GIT_CONFIG_COUNT`;
  [`unreal/github.sh`](unreal/github.sh)), and fetches and pushes with it. The
  header goes with every request, so once the token expires, after eight hours,
  GitHub refuses that repository to the client for the rest of the session, a
  sign-in included; a session lives eight hours unless started for longer.
  The base image copies the whole session environment, the token with the
  session's own tokens, into `/tmp/runtime-ubuntu` (`container-env`,
  `selkies-session-env.json`), which goes with the Sandbox.

### Finding the project

`selkies-modal-unreal-projects` describes every `.uproject` in the workspace,
wherever the developer cloned it, as JSON; from Python,
`unreal_projects(sandbox)` returns the list for the control plane:

```json
[{
  "path": "/home/ubuntu/workspace/projects/UEProject_Elementus/ProjectElementus.uproject",
  "name": "ProjectElementus",
  "engine_association": "5.4", "engine_version": "5.4",
  "modules": [{"name": "ProjectElementus", "type": "Runtime", "loading_phase": "Default"}],
  "plugins": [
    {"name": "Swinging", "in_repository": true, "source_in_repository": true, "path": "Plugins/GameFeatures/CustomAbilities/Swinging/Swinging.uplugin", "marketplace": false},
    {"name": "FSR", "in_repository": false, "source_in_repository": false, "path": null, "marketplace": false}
  ],
  "repository": {
    "root": "/home/ubuntu/workspace/projects/UEProject_Elementus", "branch": "main",
    "remote": "https://github.com/lucoiso/UEProject_Elementus.git",
    "submodules": [{"path": "Plugins/UEElementusModules", "checked_out": false}],
    "lfs": {"uses_lfs": true, "files": 109, "fetched": 109, "not_fetched": 0}
  },
  "size_bytes": 247793152, "size": "247.8 MB"
}]
```

(Abridged: the project enables thirteen plugins.)

It takes the `.uproject` files from the workspace's listing of project files
(below), and stores each description in that listing's file under a
fingerprint read without Git (the `.uproject`, its `Plugins` folder, the
repository's `HEAD`, `index`, and `config`, each submodule's index, and the
last `selkies-modal-unreal-tool fetch`), so a description is computed once per
change rather than once per ask; `--quick` starts the full description in
the background where it is not stored yet, and so does the clone once it is
done. `unreal/projects.py` documents every field and what the fingerprint does
not see, and `pytest addons/modal/unreal` tests it.

### Every app's project files

`selkies-modal-projects [--app APP] [FOLDER]`, on every session, lists the
files each app opens (`.uproject`, `.blend`, `.nk`, `.fcproj`, `.pcraft`,
`.psd`, `.psb`, `.scraft`, `.vectorcraft`, `.dxf`, `.dwg`) anywhere in the
workspace, as JSON entries with `app`, `path`, `name`, `folder`, `modified`,
and `size_bytes`; from Python, `projects(sandbox, app=None)`. One walk finds
them, skipping hidden folders and the ones Unreal regenerates (`Intermediate`,
`Saved`, `DerivedDataCache`, `Binaries`, `node_modules`) and never entering an
Unreal project, and runs on every ask (0.15 s on a fresh machine for a
workspace holding a 12,000-file repository and 6,000 loose files). The list is kept in the workspace at
`.moody/projects.json`, rewritten only when it changed; the walk, not the file,
decides which paths exist. [`project_index.py`](project_index.py) documents it,
and `pytest addons/modal` tests it.

### The Unreal view

The session's second page is its own port, 8090 (`UNREAL_VIEW_PORT`), reached
as the desktop is: through Modal's tunnel and the session's secret path
(`unreal_view_link(sandbox)`), so it works in a page's frame, where Modal's
connect-token cookie is never sent. Three s6 services of the session serve it:

- `unreal-view`, a gateway (`unreal/view/gateway.py`) that answers under the
  secret path alone, forwarding to the signalling server with the path taken
  off, its WebSocket included, and serving a page saying Unreal is not open
  yet until that server answers; the page reloads into the player by itself.
- `unreal-player`, Epic's signalling server (Wilbur) and player page from the
  Pixel Streaming infrastructure (`PIXEL_STREAMING_RELEASE`, built into the
  image by `unreal/player/install.sh`), with the editor's Pixel Streaming 2 on
  loopback 8888 and the page on loopback 8091. It waits for the relay's
  public address, which `unreal_view_link` writes into the session, and hands
  the page credentials for it.
- `unreal-relay`, the TURN relay (`webrtc/turnserver.sh`) on `TURN_PORT`, which
  an Unreal session exposes as raw TCP: Modal carries no UDP, so the page
  forces relay-only and its media goes down that TCP connection.

Checked on a T4 with 5.9 Preview 2 and Epic's blank template, with nothing
done by hand in the session:

- The first open, with an empty shader cache, streamed in about four minutes.
- On a fresh machine, the second open (the cache kept in the workspace) streamed
  about three minutes after `selkies-modal-unreal-open`; most of that is the
  machine reading the editor out of the image.
- Firefox in a second Sandbox showed the whole editor through the view's link
  and the relay, read off its stats panel: 1920x1080 H.264 at 48 fps, no frame
  dropped, no packet lost, network round trip 288 ms, jitter buffer 379 ms.
  Both Sandboxes' regions were Modal's choice. The transport test measured
  15-17 ms round trips in one region, so where a session runs, against where
  its person is, is what to pin next.

### Opening a project

`selkies-modal-unreal-open PATH.uproject` opens a project in the editor, off
screen, streaming itself with Pixel Streaming 2's editor streaming, with Unreal
MCP and the Remote Control API on loopback, and the project's C++ built first
where it has any. It runs as the session job `unreal-editor`, which counts as
use of the session only while the editor starts (until its Remote Control
answers) or compiles shaders: an open, idle editor does not keep a session, or
one with an editor would run until its lifetime ended whoever used it. The
person in the Unreal view counts instead, while the player's stream is open
(`unreal/view/gateway.py`), and the player disconnects a viewer who has not
touched it for ten minutes (`UNREAL_VIEW_SETTINGS` in `sandbox.py`); the
agent's commands and jobs such as a render count as before. Where the image
has no editor it opens nothing and says, with status 3, that the editor is not
installed in this machine yet and what the user does to get it; a project
saved by a newer Unreal (5), and an editor that ends as it starts (1) are
refused the same way, and `--mode editor` on a machine without a GPU (4). The engine sizes its shader
compilers from the cores the machine shows, which on Modal is the CPU limit;
Moody's control plane gives an Unreal machine its tier's cores plus 16 as its
limit (`BUILD_CORES` in `moody/control/launcher.py`), billed only while used,
and the editor leaves a fifth of them to itself and the stream. A Studio (T4)
machine so runs 16 compilers where it would run 5, and builds the same slice of
a cold shader cache in 48 s rather than 120 s. `unreal/open.sh` has the command
line and where each flag comes from.

### On a machine with no GPU

`selkies-modal-unreal-open` opens a project in the editor where the machine
has a GPU and in Unreal Engine with no picture where it has none
(`--mode auto`, the default; `--mode editor` or `--mode headless` force one,
and the editor without a GPU is refused with status 4). The second is a
daemon, `UnrealEditor-Cmd PROJECT -run=McpDaemon -nullrhi`, the commandlet of
Moody's engine plugin, `UnrealHeadlessMCP` ([`unreal/plugin`](unreal/plugin),
adapted from ue5-headless-mcp under its MIT license). It loads the level
(`-Map=`, else the project's `EditorStartupMap`, else its `GameDefaultMap`,
else a new one, named in `headless_status`), loads every actor of a World
Partition level, and serves the same Unreal MCP on the same port as the
editor, Epic's toolsets with the plugin's beside them: `headless_status`,
`headless_inspect_scene` (with each actor's `bounds` and the `level`),
`headless_apply_scene`, `headless_import_asset`, `headless_upsert_actor`,
`headless_delete_actor`, `headless_set_game_mode`, `headless_save_map`,
`headless_save_all`, and `headless_shutdown`, which ends it with status 0. A
file a tool reads must lie in the session's workspace once every link in it
is resolved, and a package it writes under `/Game/`
(`HeadlessConfinement.h`). The streamed editor loads the plugin too, so the
agent has the same tools on either machine.

It runs as the same job, `unreal-editor`, records the same project, and is
kept and reopened the same way (`selkies-modal-keep`), so a project moves
between a machine with a GPU and one without on its level, with nothing lost
(`selkies-modal-unreal-tool handover`). `selkies-modal-unreal-mcp status` says
which runs (`mode`: `headless` or `editor`; `picture`: `none` or `stream`)
and whether Python can be run in it (`python`). Python reaches the daemon
through Epic's Python toolset over MCP, since a commandlet serves no Remote
Control (`unreal/editor.py`), so `python`, `import`, `health`, `fetch`, `keep`
and a web publish work on it; the tools that look through the editor's
picture (`catalog`, `turntable`, `anim-sheet`, `shot`, `flythrough`, `still`,
`looks`, `playtest`) answer `{"ok": false, "needs": "editor", ...}` with
status 6.

The image builds the plugin with the editor's `RunUAT.sh BuildPlugin` into
`/opt/unreal/Engine/Plugins/Moody` (`headless_plugin_layer`).

Measured on 2026-12-11 on a machine of 4 cores (20 as its limit) and 16 GB,
5.9.0-61469031, each template copied from the store:

| | |
| --- | --- |
| Open until the daemon answers, each of the six templates, twice | 24.0 to 25.4 s |
| Its memory once open | 3.8 to 4.0 GB |
| What it serves | 126 toolsets and the plugin's ten tools, each level's every actor (44 to 153) |
| `keep --quit` | 3.2 s, status 0 |
| Open again at once | 62 s: Epic's listener cannot bind its port for 60 s after it closed (TIME_WAIT), which `open.sh` waits for |
| Web publish of the Third Person template, first, after one actor changed, unchanged with `--if-changed` | 236 s, 80 s, 0.7 s |
| Its peak, all processes' memory summed, during the first publish | 14.5 GB; 2,689 CPU-seconds, 1,865 of them above 4 cores |
| `BuildPlugin` of the plugin on that machine | 218 to 259 s, 2.1 GB at most |
| Remote Control under the commandlet, `-RCWebControlEnable` given | does not answer |

### Pictures without the editor

`selkies-modal-unreal-preview` makes the pictures that stand in for the
editor's where the machine has none, beside Unreal Engine rather than in it
(`unreal/preview.py` has the flags and the JSON it prints last):

```bash
selkies-modal-unreal-preview asset library/dragon/dragon.glb --name red-dragon [--views]
selkies-modal-unreal-preview unreal-asset /Game/Imported/Watchtower
selkies-modal-unreal-preview overview [--render]
```

- `asset` renders a `.glb`, `.gltf`, `.fbx`, `.obj`, or `.blend` of the
  project folder on its own in the session's Blender, Cycles on the CPU with
  four threads, in a studio light with a camera fitted to its bounds
  (`unreal/preview_blender.py`); `--views` adds a sheet of four views.
- `unreal-asset` has Unreal Engine export a `/Game/` mesh to glTF through its
  Python and renders it the same way; its materials are plain colors, since
  baking them needs a picture, unless the file it was imported from is still
  in the project folder, which is then rendered instead.
- `overview` draws the open level from above from `headless_inspect_scene`'s
  actors and bounds, with Pillow (`unreal/preview_overview.py`); `--render`
  exports the level to glTF and renders it as a model from a high corner,
  ending with status 4 where Unreal's glTF exporter is not enabled.

Pictures go under `renders/previews/` in the project folder, listed newest
first in `renders/previews/index.json`. A file must resolve inside the project
folder and a `/Game/` path match a fixed pattern; status 3 says Unreal Engine
is not answering. Moody's agent runs it through `unreal_preview`. Measured on
a CPU session: a small prop in 11 to 13 s at 1.4 GB, a two-million-triangle
mesh in 28 to 36 s at 2.4 GB, the map in under a second, and the level as a
model in 15 to 16 s; the asset export and the level's model were run through a
stand-in for the session's Unreal Python.

### A new project from a template

```bash
selkies-modal-unreal-tool new racing Speedway --play
```

makes `Speedway/Speedway.uproject` in the session's project folder from one
of six game templates, opens it in the editor, and with `--play` starts Play
In Editor in the streamed viewport, so the person in the Unreal view drives
the car at once while the agent keeps the editor, and its Unreal MCP, for
editing. It prints one line of JSON: `ok`, `project_path`, `template`,
`prebuilt`, `playing`, `seconds` (`copy`, `open`, `play`), and `error`, a
plain sentence, where it failed (status 1). A name Unreal does not take for a
project (a letter, then letters, digits, and underscores, 20 at most) and a
folder that exists are refused before anything is made.

The templates are listed once, in `unreal/templates.json`, which the control
plane and the studio read too: each with an `id` that does not change, a
name and a line in Moody's words, Epic's template folder, its variant, and
the words that suggest it.

| `id` | Epic's template | Variant |
| --- | --- | --- |
| `third-person` (the default) | `TP_ThirdPersonBP` | none |
| `top-down` | `TP_TopDownBP` | none |
| `racing` | `TP_VehicleAdvBP` | `Timetrial` |
| `shooter` | `TP_FirstPersonBP` | `ArenaShooter` (its pack is `Variant_Shooter`) |
| `platformer` | `TP_ThirdPersonBP` | `Platforming` |
| `side-scroller` | `TP_ThirdPersonBP` | `SideScroller` |

A variant exists only as content packs Epic's New Project wizard adds to the
Blueprint template, so `unreal/templates.py` assembles one as the wizard does
to the files, without its window: the template copied without what its
`TemplateDefs.ini` ignores, its name replaced by the project's in its config,
a `ProjectID` of its own, and each shared pack's files (its
`FeaturePack/manifest.json`) copied under `Content/<pack's folder>/`, a World
Partition level's actors and objects under `Content/__ExternalActors__/` and
`Content/__ExternalObjects__/` beside it. A variant's project opens and plays
on the variant's level.

**The store.** `addons/modal/selkies-modal unreal-templates` builds each
template once on a GPU machine (`unreal/templates_store.py`): assembled,
opened in the editor, played, left until its shader compilers are idle,
saved, and closed, then kept with the derived data cache it compiled under
`shared/unreal/templates/<version>-<changelist>/` on the Volume. It then
builds the Unreal image, which copies the store into `/opt/unreal-templates`
as a layer above the editor's (`templates_layer`). `new` copies the store's
project for the running engine, with the editor's own folders
(`Intermediate`, `Saved` without its logs), and `selkies-modal-unreal-open`
reads the store's cache as a read-only shared layer of the editor's cache,
so nothing the store compiled is compiled again. Where the image has no store
for its engine (a new engine, before `unreal-templates` has run for it), `new`
assembles from Epic's templates and says so in a `note`. Run
`unreal-templates` after `unreal-editor`, then deploy the control plane.

Measured on a T4 machine (`--cpu 8 --memory 32768`). Each row is one run of
`selkies-modal-unreal-tool new <template> <name> --play` with the workspace's
own cache moved aside, so only the store's cache could serve it. The seconds
are the command's own `seconds`: `copy` until the project folder is written,
`open` until the editor's Remote Control answers, and `play` until the
player's controller possesses the pawn. Shaders are the count the editor's log
reported compiling.

| Template | Source | copy s | open s | play s | Shaders compiled |
| --- | --- | --- | --- | --- | --- |
| third-person | assembled (no store), first open on a fresh machine | 0.7 | 101.2 | (see below) | 334 |
| third-person | assembled (no store), machine already warm | 1.0 | 65.4 | 0.4 | 334 |
| third-person | store in the image, first open on a fresh machine | 2.4 | 56.8 | 0.7 | 0 |
| third-person | store | 1.3 | 47.2 | 0.4 | 0 |
| top-down | store | 1.3 | 49.0 | 0.4 | 0 |
| racing | store | 0.9 | 51.3 | 0.7 | 0 |
| shooter | store | 1.5 | 49.7 | 0.6 | 0 |
| platformer | store | 1.4 | 53.3 | 0.4 | 0 |
| side-scroller | store | 1.3 | 44.6 | 0.6 | 0 |

The first-open row was taken by a script on a machine started minutes
earlier. That script's play check failed, so its play figure is not used. The
editor's log shows Play In Editor starting about 5 s after "Total Editor
Startup", which was 84.1 s. Of each open, about 12 to 15 s is the editor
looking for platform SDKs and devices at start, and up to 17 s passes before
its first log line on a fresh machine. A machine reaches a listening Selkies
in 30 s of `up`'s 47 s. The store for six templates is 1.6 GB, and its whole
cache is 32 MB. Each stored project is larger than an assembled one (about
260 MB against about 130 MB) because it keeps its `Intermediate` folder and
its cooked shader maps.

Two ways to play were measured. Play In Editor answered within a second of
being asked. Launching the same project as a game (`-game`) with Pixel
Streaming loaded its map 25.4 s after launch, and the streamer joined
signaling about 5 s after that. A game is a second process beside the editor
the agent edits in, and an edit reaches it only after a relaunch, so `--play`
is Play In Editor.

### Rendering a sequence

Two commands run in the editor that has the project open, through its Remote
Control API on loopback (`unreal/editor.py`, the channel the Blender bridge
uses):

```bash
selkies-modal-unreal-python /tmp/make_shot.py
```

```bash
selkies-modal-unreal-render /Game/Moody/Sequences/SEQ_Arrival
```

The first runs a Python file in the editor (Unreal's Python API), which is how
the agent assembles a Level Sequence from the project's characters,
animations, and cameras. The second renders a Level Sequence in that editor:

- A glimpse (the default) is captured in the editor's own world
  (`unreal/sequence_capture.py`): Sequencer is set to each frame, and a scene
  capture photographs it from the sequence's camera, 960x540, so no game runs
  and a project whose Blueprints do not compile on this machine is glimpsed all
  the same.
- `--final` (1920x1080, eight temporal samples, cinematic quality) and a still
  go through the Movie Render Queue (`unreal/sequence_render.py`), which plays
  the level. Play In Editor's question about Blueprints that failed to compile
  is answered "play anyway" before it is asked, and those Blueprints are named
  in the report; a render that another dialog stops is reported within 45 s.

Either is made into an MP4 at `renders/<sequence>-glimpse.mp4` (or `-final`)
in the project folder. A glimpse also prints how many minutes the final render
would take, from its own frames' time and the ratio measured below. A final
render runs as a session job.

On a T4 (4 cores, 16 GB) with the Third Person template's mannequin jogging on
the stage for 96 frames at 24 fps (2026-12-01): the glimpse took 21 s, 0.179 s
a frame (writing each frame's PNG is 0.088 s of it); the final render took 91 s,
0.856 s a frame, 4.8 times a glimpse frame, plus about 9 s before its first
frame and for encoding, with a Blueprint that does not compile loaded. The
glimpse estimated 2 minutes for it.

### Moody's Unreal tools

`selkies-modal-unreal-tool` runs one of eleven tools on the project open in the
editor (`unreal/unreal_tool.py`, its editor side `unreal/moody_unreal.py`), and
prints what it made as one line of JSON; everything it writes is under
`renders/` in the project folder, and everything it makes in the project under
`/Game/Moody`, never in the team's own folders.

| Tool | What it does | Measured on a T4, Third Person template (2026-12-01) |
|---|---|---|
| `catalog` | A picture of every character and prop (a scene capture in the editor, lit by a key light beside the camera), two labeled contact sheets, the levels by name | 2 characters and 13 props in 7.2 s |
| `turntable ASSET` | A mesh turning once on a floor above the level, as a glimpse | 21.8 s |
| `anim-sheet SKELETAL_MESH` | Up to 16 of its animations side by side, one of each kind before a second, as a glimpse | 9 animations in 17.1 s |
| `shot CHARACTER --move M` | A character with an animation and a camera move (`push_in`, `orbit`, `dolly`, `over_shoulder`, `wide`, `static`), on a floor above the level or on the ground at the player start, as a glimpse | 18 to 22 s each |
| `flythrough` | A camera half round the open level, as a glimpse | 35 s for 8 s of flight |
| `still SEQUENCE` | One frame at 3840x2160, eight spatial samples, cinematic quality | 15 s |
| `looks SEQUENCE` | One frame under each of four moods (an unbound post-process volume in a copy of the sequence), side by side | 13 s for four |
| `import FILE...` | Files as assets under `/Game/Moody/Imported`: pictures, sounds (WebP made PNG and MP3 made WAV first), video as a File Media Source, 3D | 4 files in 1.2 s |
| `playtest` | The open level played in the editor, the player walking and turning by itself, filmed from its camera, with the frame rate, how far the player got, the errors and warnings logged while it played, and a verdict; `--at X,Y,Z` and `--console CMD` make a scenario to run again after a fix | 10 s of play, 53 pictures, 36 fps; 8 s from a start beside the player start, 42.6 m walked |
| `health` | `renders/health.md`: assets by kind, broken references, missing meshes and plugins, the heaviest assets, errors in the log | 5.2 s |
| `fetch ASSET --branch B [--look] [--seconds S]` | That asset of another branch, and every package it references, read from the branch without a checkout (LFS objects fetched for those files alone, `git fetch` and `git lfs fetch` with the session's credential helper, a failed fetch an error), written into the project at their paths there, and loaded (`unreal/fetch.py`). A map brings its World Partition actors (`__ExternalActors__`, `__ExternalObjects__`). `--look` leaves out packages whose own asset is a Blueprint, a sound, or an animation sequence and lists them (`left_out`); each round is a line on standard error; it stops cleanly after `--seconds` (600 unless given), keeping what it wrote and naming what it had left (`not_fetched_yet`) | tested on local repositories with LFS (`unreal/test_fetch.py`); `--look`'s reading of a package's class is tested on bytes laid out as Unreal 5.1 and later write it, not measured on a real project's assets |

The times above were measured with a Blueprint that does not compile loaded in
the editor (its parent class deleted), as a team's often is on a machine
without one of their plugins: every tool ran, the still and the playtest naming
it. A character stands with the lowest point of its geometry on its floor, or
on the level's static ground below the player start: a skeletal mesh's actor
bounds are padded below its feet, and a player start stands at the middle of
the player's capsule, often over a character placed in the level.

Every sequence a tool builds holds only spawnables, so the level is left as it
was; the turntable, the animation sheet, and a shot "at the stage" are filmed
100,000 units above the level, lit by the level's own sun. In 5.9 a spawnable
is made from an actor class whose template is given the mesh (one made from
the mesh asset is silently not made). The playtest places a scene capture in
the level before it plays, for Play In Editor to copy into the play world, and
removes it after the play world is gone; its pictures come out dark (a scene
capture adapts no exposure, and in 5.9 took none of the exposure settings
tried), so the command lifts them by one gamma curve chosen from their median
brightness.

`selkies-modal-unreal-render SEQUENCE --from F --to L` renders those frames
alone, both included, in the sequence's own numbering: a shot changed in part
is seen again in seconds (24 frames of a glimpse in 2.5 to 6.8 s on a T4). A
render whose sampled frames are all black says so in its report (`warning`),
which is what a level with no light gives.

### What the editor is doing

`selkies-modal-unreal-mcp status` prints, as one line of JSON, how far the
editor is (`unreal/readiness.py`), and what its own log says it is doing,
without asking it: an editor building textures, meshes and their distance
fields, or shaders for content just brought in takes no call on its game
thread for minutes, and a call that times out cannot tell that from a dialog
or a crash. `activity` is `not_open`, `opening`, `idle`, `busy` (with
`building`, the plain names of what it builds, and `log_categories`, the lines
of each log category in the log's last minute), `silent` (not answering, its
log still for two minutes: a long call running in it, a dialog, or a hang,
which the log cannot tell apart; an editor stuck before its start reads so
too), or `crashed` (`fatal`, the line that says why; `editor` then reads
`ended`, so nothing waits for it, though a running editor that answers is
never read as crashed); `log_seconds` is how long since the log grew, and
`detail` says it all in one sentence. A call to the editor that it has not
finished within 240 s (`selkies-modal-unreal-python`,
`selkies-modal-unreal-render`, the tools) says so, that it must not be sent
again since the editor may still run it, and that sentence, so the agent has
an answer before its 300 s limit on one command. The log categories that count
as a build are whole names (`BUILDS`), and a crash is read from the engine's
own lines alone (`CRASH`); `readiness.py`'s docblock says what was measured,
on which editor, and what is not.

`selkies-modal-job stop unreal-editor` ends the editor's process group: it
asks with SIGTERM, kills what is left after 10 s, and returns once it is gone.
A `selkies-modal-job wait` that times out prints how long the job has run and
the last lines of its log beside its status.

### Unreal MCP

The editor also serves Epic's Unreal MCP on loopback
(`http://127.0.0.1:8000/mcp`, started by `unreal/open.sh`), which
`selkies-modal-unreal-mcp` (`unreal/mcp.py`) reaches for the agent, as the
control plane's `unreal_mcp` tool:

```bash
selkies-modal-unreal-mcp toolsets --match sequence keys
selkies-modal-unreal-mcp describe EditorToolset.ActorToolset
selkies-modal-unreal-mcp tools EditorToolset.ActorToolset.GetActorTransform
selkies-modal-unreal-mcp call EditorToolset.LevelToolset.FindActors '{"filter": {"name": "Door"}}'
```

Checked on 2026-12-01 on a T4 with 5.9 Preview 2 and the Third Person template:

- The server answers `initialize` with an `Mcp-Session-Id`, and lists four tools
  (`list_toolsets`, `describe_toolsets`, `describe_tools`, `call_tool`) behind
  which are 126 toolsets, the editor's own and every enabled plugin's (`Toolsets`
  under the engine's experimental plugins), without any project setting.
- Read by MCP: an asset found by name (`AssetToolset.FindAssets`), an actor's
  descriptor with its bounds and level (`LevelToolset.FindActors`), a
  sequence's bindings and length, its camera's transform channels and keys, the
  project's levels, the player start's bounds.
- Changed by MCP and shown by Moody's tools: five of a shot's camera keys moved
  250 cm (`MovieSceneSectionExtensions.SetDoubleKeyValue`), the sequence saved
  (`AssetToolset.SaveAsset`), and the frames rendered again with `--from` and
  `--to`; the framing changed as the keys said, a mean difference of 12.4 of 255
  between the two frames. A level loaded by MCP (`LevelToolset.LoadLevel`) is
  the one the next render plays in.
- A picture a tool returns (`SceneCaptureToolset.SceneCaptureToolset.CaptureActiveEditorView`) is
  written under `renders/mcp/` and named; its bytes never reach the output.

### Measured

On 2026-11-24, with the image cached unless said otherwise:

| | |
| --- | --- |
| First build of the desktop (`build --app unreal`) | 195 s |
| Rebuild after a change to its files | 25 s for a late file, 121 s for the Firefox policy, the earliest |
| `up --app unreal --gpu none` until Selkies listens | 4 s |
| `up --gpu T4` | 7 s from the container's start; Modal took 280 s more to find a T4 |
| `down` | 6 to 8 s |
| Clone of a UE 5.4 sample with `git`, LFS content left out | 7.4 s, 228 MB |
| `git lfs pull` of its 109 LFS files | 3.4 s, 187 MB |
| `unreal_projects`, two projects | 1.3 to 1.6 s; 19.5 s on a new machine, which reads the clones from the Volume for the first time |
| `unreal_image`'s recipe with a public image in place of Epic's | 199 s; 77 s after a script change, the engine layer taken from the cache |
| Clone at start of the UE sample (228 MB, then 109 LFS files of 187 MB) into an empty workspace, no GPU | `done` 12 to 22 s after Selkies listened (git 8 to 16 s, LFS 3 to 4 s); the client open on it 0.7 s after |
| A later start with the clone one commit behind, clean | fetched and fast-forwarded in 2.2 s |
| A later start with local changes | `done`, not updated, in 0.7 s; 150 s before the clone set `core.checkStat=minimal`, Git then reading the whole clone from the Volume on a new machine (`unreal/clone.py`) |
| A repository that does not exist | `failed` 0.7 s after the clone started |
| Rebuild after a change to the client's package script, or to the bundle changes | 220 s, or 95 to 130 s |

## SoundCraft

`--app soundcraft` starts a session for
[SoundCraft](https://github.com/storytold/soundcraft), the same team's digital
audio workstation, installed the same way from its release
(`SOUNDCRAFT_VERSION`, `SOUNDCRAFT_SHA256`). It needs no GPU:

```bash
addons/modal/selkies-modal up --app soundcraft --name song --gpu none --env SELKIES_MODAL_PROJECT=projects/trailer
```

- SoundCraft opens the newest `.scraft` session in the project folder, and in a
  folder with none a new `project.scraft`, which SoundCraft's command-line tool
  writes before the window opens. A session keeps the audio it imports in
  `Audio Files` beside its file and its earlier saves in `Backups`.
- Unsaved changes outlive the session. SoundCraft autosaves them within seconds
  of each edit into `.soundcraft` in the project folder (its settings folder:
  preferences, presets, logs, autosaves), and offers them at the next start in
  a "Recover Unsaved Work" question it has no flag to answer. The session's
  autostart answers it, pressing Recover through the control channel once the
  window has its size, so the next session opens with the changes, unsaved, as
  FilmCraft's does. Checked across `down` and `up` with the files dated three
  days back: a track, a fader, and a marker made without saving were there, the
  session marked changed. Where the press does not land, the question stays on
  screen for the person.
- Its own instruments are synths and a sampler of one sample. A score for real
  ones is played by the Cut Room's `cutroom score`, which also writes the
  commands that build its session here ("A score played by recorded
  instruments").
- Sound reaches the page. SoundCraft plays to the default ALSA device, which
  the base container's PipeWire carries to the sink Selkies captures. Checked
  with a stand-in page on the session's WebSocket: no audio frames while the
  transport is stopped, 500 Opus frames in 5 s while it plays, and the sink's
  monitor at the loudness of the bounce of the same session (-27.9 LUFS). A
  bounce renders offline and needs no sound device at all.

### Its command channel

Every menu item and button in SoundCraft is one of its 483 commands, and the
running application takes them as JSON on a control channel
([SoundCraft's protocol](https://github.com/storytold/soundcraft/blob/main/docs/control-protocol.md)).
The channel listens on the Sandbox's loopback only (port 7801). SoundCraft's
channel has no token, unlike FilmCraft's and PhotoCraft's: it answers whatever
reaches that address, which is every process of the Sandbox and nothing
outside it. `soundcraft` sends JSON requests, one per line, from inside the
Sandbox:

```bash
addons/modal/selkies-modal soundcraft --name song <<'EOF'
{"method": "engine.execute", "params": {"command": "track.new", "params": {"kind": "instrument", "name": "Keys", "instrument": "subtractive_synth"}}}
{"method": "engine.execute", "params": {"command": "file.bounce_mix", "params": {"path": "mix.wav"}}}
{"method": "session.inspect"}
EOF
```

Each reply is printed on a line of its own; a refusal carries SoundCraft's
reason, and the status is then 1. The first request waits for SoundCraft to
listen (`--wait`, 60 s unless given). From Python,
`soundcraft_call(sandbox, method, params, timeout)` sends one request and
returns its result, raising `RuntimeError` with SoundCraft's message.
SoundCraft answers a request within 90 s or gives up on it, and a bounce
renders within its request.

### Measured

On Sandboxes without a GPU, with the 2 CPUs and 4 GiB `up` reserves:

| | |
| --- | --- |
| `up`, image cached | 7-34 s to the link; Selkies listens 4-6 s after the Sandbox starts |
| First `session.inspect` after `up` | 0.6 s |
| One command through `soundcraft_call` | 0.24 s |
| 170 notes as one `soundcraft` run | 4.6 s |
| Bounce of a 26 s mix (3 instruments, an audio track, 8 inserts, a reverb return) to 24-bit WAV | 1.1 s |
| Bounce of the same session looped to 3 min 49 s | 8.0 s; its four stems 31 s |

The 26 s export measured stereo, 48 kHz, 24-bit, 25.86 s, -14.2 LUFS
integrated and -0.7 dBFS true peak with ffmpeg's EBU R 128 meter, against the
-14.17 LUFS SoundCraft reported for it.

### Several engines of one project

Engines of one project mount the same directory of the Volume, and each sees it
as it was when its Sandbox started. A FilmCraft session started beside a
running SoundCraft one listed the master and stems SoundCraft had written
minutes before. Files written after that do not cross between two running
Sandboxes, in either direction (not after a minute), and
`Sandbox.reload_volumes()` is refused while an application holds files open in
the folder, which each does. A session that is stopped and started again sees
them: 13 s after a write in the running SoundCraft session, a restarted
FilmCraft session listed the file and imported the WAV. Without a restart,
`send` carries the file across (Files, "Between two running sessions").

## The studio's Python

Every session image carries one Python environment at `/opt/studio/venv`,
first on PATH, so `python3` and `pip` in any session are it
(`with_studio_python`). `studio/python.in` ranks what it holds by how often a
project's work needs it: video and pictures (NumPy, OpenCV, Pillow, MoviePy),
words (faster-whisper, edge-tts, deep-translator), fetching (requests, yt-dlp),
sound (Pedalboard, pyloudnorm, librosa), deliverables (Matplotlib, CairoSVG,
ReportLab, pypdf, python-pptx, python-docx, openpyxl, pandas, and what the
skills taken from upstream run on: pdfplumber, pypdfium2, pdf2image,
pytesseract, markitdown, and defusedxml for PDFs and documents, and Playwright,
which drives the image's Chrome for the shader video skill), and drawings and
3D (ezdxf, Shapely, trimesh, scikit-image). `studio/python.lock` pins
every wheel by hash for the base image's Python, and the build fails unless
each package imports (`studio/install.sh verify`). PyTorch and what runs on it
are left out for their size; a session adds any package with `pip install`
for as long as it runs. An application's own Python (Blender's, the Cut Room's
scripts' environment) is untouched.

## Cut Room

`--app cutroom` starts a session with no application to click: a machine for
editing video by code. Its image holds FFmpeg (the base image's, with libass,
Rubber Band, and x264, each checked when the image is built), a Python
environment locked wheel by wheel (`cutroom/python.lock`: faster-whisper,
NumPy, OpenCV, Pedalboard, Pillow, yt-dlp), the Inter and Archivo Black fonts,
two Whisper speech models and a face detector already downloaded, and the
scripts of `cutroom/scripts`, each run as `cutroom NAME` from any directory:

```bash
addons/modal/selkies-modal up --app cutroom --name cuts --gpu none --env SELKIES_MODAL_PROJECT=projects/clips
addons/modal/selkies-modal exec --name cuts -- cutroom
addons/modal/selkies-modal exec --name cuts -- cutroom sheet footage/clip.mp4
addons/modal/selkies-modal exec --name cuts -- cutroom moments footage/clip.mp4
addons/modal/selkies-modal exec --name cuts -- cutroom cut jobs/clip-1a2b3c4d --pick 1 --hook "TEXT"
```

A script runs in the session's project folder, so the paths it takes are
relative to that folder and what it writes is where the project's other
engines look. `cutroom` alone lists the scripts, `cutroom NAME --help` prints
one's parameters, and `cutroom versions` prints what the image holds, each
part with where it came from and its checksum. The session's screen is the
work page (The work page, below); what each command printed is in the session's
log, a file no screen shows. The scripts read footage (contact sheets, scene cuts, a transcript with
word times, the moments worth cutting), cut vertical clips and explainers,
horizontal or for a phone, with captions, titles, voices, and music, keep an edit of several
clips that takes an editor's notes one command each (`cutroom edit`), master a
voice, mute swearing, check a finished cut, and fit one to a size
(`moody/skills/cutroom` has every command as it was run); and they measure,
assemble, composite, and compare footage frame for frame (`offsets`, `splice`,
`composite`, `same`, and `lag`, the method of the studio skill's
`references/footage.md`).

`cutroom study` measures the style of one to five reference videos (cuts, shot lengths, camera
moves, palette, and light) into `style.md`, `style.json`, and a contact sheet, for the
`previs-film` skill; a ten-minute 720p file takes about a minute on four cores.

`cutroom motion` draws a motion-graphics video in code (the `motionkit`
package of the scripts): one world in a ready-made style or one made for the project, a camera across
it, and every piece cued on a word of the voice (`moody/skills/motion` has the
recipe). What it draws with is a layer of its own over v2 and under the
scripts (`with_motion_assets`, `cutroom/motion-assets.sh`), each part checked
against its SHA-256 and listed by `cutroom versions`: five font families from
google/fonts at the commit Archivo Black is taken at, Lucide's 2,404 line
icons, and Natural Earth's map layers, which the map style's own converter
turns into the 10 MB of arrays and names it reads as the image is built,
leaving the 88 MB of GeoJSON out of the image. Together they add about 13 MB.

A cut is made small and quick first, beside where the full render goes
(`<name>-glimpse.mp4`): `cut --glimpse` and `explainer --glimpse` at half
size, from the quickest encoder, with no listening for swears, and `edit NAME
glimpse` at 640 on the long side with each clip's number in a corner, which
also prints, as one JSON line, how long the full render would take on that
machine, measured there. An edit renders in pieces and keeps each one, so a
note makes again only the clips it changed: on four cores, a first glimpse of
nine 1080p clips took 5 to 7 s and its full render 20 s, and after one note 2
to 4 s and 3 to 5 s. A glimpse piece carries its clip's number, so a note
that moves the numbers makes the glimpse pieces after it again (6 s for
eleven clips), while the full render keeps its own.

The scripts are adapted from
[gtavi-claudecode](https://github.com/larvuz2/gtavi-claudecode) (MIT), whose
notice each adapted file carries. They call no paid service: a narration is
laid from sound files that already exist. A vertical cut and its check take
about seven and four times the clip's length on four cores, the most Moody's
`cpu` tier gives, most of it two speech models listening for swear words, so a
long one is started with `selkies-modal-job`.
`pytest addons/modal/cutroom` runs the tests of the scripts' own logic.

### A beat cut from a record

`cutroom chop` takes a recording apart the way a sampling producer does, and
`cutroom score` plays the pieces: a track with `pads` plays the slices or drum
hits `chop` wrote, with pitch, filters, and saturation of its own. `cutroom chop
--help` is the manual.

```bash
cutroom chop read records/soul.wav                     # tempo, downbeat, key, loudness, and the best windows
cutroom chop slice records/soul.wav --from 135.8 --bars 2 --out chops/a    # 16 pads, pads.json, pads.png
cutroom chop hits records/drums.wav --out chops/kit    # single kick, snare, hat, and clap
cutroom chop loop records/keys.wav --bars 4 --bpm 84 --out loops/intro.wav
cutroom chop voice stems/verse-vocals.wav --song records/verse.wav --bpm 84 --at 5 --out voice/verse.wav
```

### A score played by recorded instruments

SoundCraft has a drum synth, a subtractive synth, and a sampler of one sample,
so a piano or a string section has to come from somewhere else. `cutroom
score` is that: a score written as one short JSON file, played by recordings
of real instruments, and written out as parts, a mix, and a SoundCraft session
to go on with. `cutroom score --help` is the whole format, with a complete
example in it, and `cutroom score --instruments` what there is to play it.

```bash
cutroom score --instruments strings       # what a word finds, with its range and its license
cutroom score night.json --check          # everything that is wrong with a score at once, and where held notes rub
cutroom score night.json                  # play it, into music/<title>/
cutroom score night.json --from 38s --to 50s
selkies-modal-soundcraft < music/night/soundcraft.jsonl
```

It writes `mix.wav` (48 kHz, 24-bit, at the loudness asked for and under
-1 dBTP) and `mix.mp3`; `stems/`, a file for each part or group of parts and
one for what each reverb or delay gives back, all as long as the mix, whose
sum is the mix but for its limiter; a MIDI file; `score.json`, the score with
every note as it was played, which plays again to the same sample;
`credits.md`; and `soundcraft.jsonl`, the commands that build the session: a
track for each part, an aux track with SoundCraft's own reverb or delay for
each space, sends, tempo, meters, and markers. A part that comes out silent is
an error, with nothing written and a status of 1.

The player is the Cut Room's own (`scorekit`, beside the script), written on
the NumPy and Pedalboard already in its environment: nothing more to install or
to pin, notes placed to the sample, and pitch moved by whole Fourier
transforms, which adds no noise of its own. The reverbs, the delay, and five
synthesized parts (a warm pad, a sub bass, a soft pulse, tape noise, and a
riser) are its own as well.

**The instruments** are a layer of their own over the motion assets
(`with_score_instruments`). `cutroom/instruments.lock` pins 1,327 files by
commit and SHA-256; `cutroom/score-assets.sh` downloads and checks them, and
`scorekit/convert.py` trims each recording, measures its pitch and its
loudness, loops the held ones, and stores it as FLAC. What stays is 558 MB of
the 1.8 GB downloaded, each source's license beside it:

| Recordings | Plays | License |
| --- | --- | --- |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE), Versilian Studios | felt and upright piano, string sections, solo violin, double bass bowed and plucked, woodwinds, brass, big drums | CC0 |
| [Versilian Community Sample Library](https://github.com/sgossner/VCSL) | harp, glockenspiel, vibraphone struck and bowed, marimba, tubular bells, timpani, percussion, the felt piano's keys and pedal | CC0 |
| [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano), Alexander Holm | grand piano | CC BY 3.0, credit required |
| [jRhodes3d](https://github.com/sfzinstruments/jlearman.jRhodes3d), Jeff Learman | electric piano | CC BY 4.0 for the recordings; music made with them is free of it |
| [bigcat cello](https://github.com/sfzinstruments/karoryfer-bigcat.cello) and [Growlybass](https://github.com/sfzinstruments/karoryfer.growlybass), Karoryfer | solo cello, electric bass | CC0 |
| FreePats' [Spanish guitar](https://github.com/freepats/spanish-classical-guitar) and [clean electric guitar](https://github.com/freepats/electric-guitar-FSBS-clean) | nylon and electric guitar | CC0 |
| [MuldjordKit](https://github.com/freepats/muldjordkit), Lars Muldjord for DrumGizmo | drum kit | CC BY 4.0, credit required |
| [MS Basic](https://github.com/musescore/MuseScore), MuseScore's General MIDI sound font | everything else, choir and celesta among it | MIT |

Where a license asks for a credit, `credits.md` opens with the line to publish,
and the credits of sounds brought in with `cutroom sounds` are carried into it.
No felt piano is recorded on terms that let it be here: `felt piano` is the
upright, darkened and softened as felt does it, with that piano's own keys and
pedal under it. Seven of the font's programs are left out, since it does not
say whose recordings they are.

Measured on two cores, but for the first row:

| What | Measured |
| --- | --- |
| Downloading, checking, and converting the instruments, on four cores | 1 min 50 s and 2 min 8 s, in two runs |
| A 60 s score of eight parts, all files written | 12 s, 0.85 GB of memory at its most |
| The same score at 5 min | 62 s, 2.8 GB |
| Pitch of single notes, every third semitone of each instrument at two velocities | pianos, harp, guitars, woodwinds, brass, glockenspiel, vibraphone, and the held string sections but the violas: all within 10 cents of equal temperament |
| Loudness from one velocity to a harder one | never falls by more than 1.6 dB, and on the felt, upright, and grand piano never falls |
| A 30 s piece's SoundCraft session, bounced, against its `mix.wav` | -15.9 against -16.0 LUFS, and within 0.9 dB in every second until the last one fades out |

The violas, the solo violin and cello, the electric bass, and the marimba are
within 10 cents in 88 to 97% of their notes, vibrato included; a plucked
double bass glides as it is plucked, and is within 10 cents in 79%. A
section's tremolo, plucked, and short notes are read less surely, and are
within 10 cents in 60 to 96% by the same measure.

### Proof that a sound is heard, and sounds from public libraries

`cutroom look` opens a web page as the studio opens a published one, on a
laptop's screen and on a phone's, before and after each `--click`, and lays the
pictures side by side, with the page's errors, what it was refused, and what
runs off the phone's side, so a page is seen before the person sees it.

`cutroom listen` proves that a file or a web page is heard, since the agent
cannot hear: loudness, faults with their times, tempo and key as estimates,
what lands on each cue (`--cues`), and a waveform over a spectrogram
(`--picture`). `--page` opens a page in Chrome as the studio does, presses its
button (`--click`), and records what it sends out, its library files named with
`--media NAME=FILE`. Its cues are counted from where the page's own sound
begins, which a browser starts a moment after the press; `--zero press` counts
them from the press. Silence is an error, with its cause where it shows. A
page's recording matched the file it played within 0.2 LU, and a sound of 30
minutes took 41 s and 543 MB of memory. A browser's own speech cannot be
recorded.

`cutroom sounds "rain window"` searches Openverse, Wikimedia Commons, the
Internet Archive, and NASA, with no key, for recordings under CC0, public
domain, or CC BY, and `cutroom sounds get ID` checks one, writes it to
`sounds/` as a 48 kHz, 24-bit WAV beside its original, and adds its credit to
`credits.md`. Licenses are as the uploader declared them. The libraries limit
what one address may ask: Openverse about ten searches a day, Commons a few
requests a minute; one over its limit is named in a line and the others still
answer.

### Sound that a picture follows: `moody-sound`

`addons/modal/sound` is the package behind `moody-sound`, on the workspace's
image and the Cut Room's at `/opt/moody-sound` (`with_sound`). It measures a
sound into a **control track**, one JSON file of levels, bands, hits, tempo,
sections, and cues over time, which everything that draws can read:

| Command | What it does |
|---|---|
| `cinema` | Makes a film's sounds, such as braams, hits, risers, drones, and logo sounds, each landed on its second, and lays them along a film (`lay`), with their credits |
| `map`, `bake`, `check` | Measures a sound; writes the measures frame by frame for a renderer; measures how late a finished picture is against its sound |
| `react`, `apply`, `maps` | Makes footage move with a sound; runs one mapping on a picture or a sound; looks the mappings and looks up |
| `film` | Films a page frame by frame, over a film wherever the page paints no ground, with its sound |
| `inline` | Puts the web kit (`moody/web/src/soundmap`) and a control track inside a page that asks the network for nothing |
| `libraries`, `instruments` | Says what each library is for and what its license asks; searches every patch and preset by what it was measured to sound like |
| `play`, `plugin`, `stretch`, `grain` | Plays an instrument, runs a sound through an effect, slows a sound down, or takes it into grains |

The instruments and effects are programs of their own, each at its pin in
`sound/sound.lock` with its license in `/opt/sound/licenses`
(`with_sound_libraries`). `/opt/sound/SOURCES.md`, and `moody-sound libraries
NAME`, say where the source of the very binary is, with the patch and the
recipe (`sound/granade.patch`, `sound/build.sh`) of the one that is changed.
SoundCraft's image carries the same ones but for Cardinal (`with_plugins`), and
`moody-sound play --soundcraft` writes the requests that make a part's track
there. Most of the pictures on Cardinal's panels may not be used for money or
changed, so the workspace has it with those blanked or deleted
(`sound/cardinal_art.py`, which reads Cardinal's own list of licenses) and
plays it without a window; the build fails where one is left. Recordings
whose license asks for a credit are named as they are played, with the line to
show, which is kept in `credits.md` and `credits.json` beside the sound, as
`cutroom sounds` keeps its own. The tests that need the libraries
(`sound/test_libraries_played.py`, `sound/test_cinema_made.py`) run as the
workspace's image is built, and fail it. The agent's guide to all of it is the
`sound-and-image` skill (`moody/skills/sound-and-image`), whose demonstration
pages are on the image at `/opt/moody-sound/experiments`.

## Skills taken from upstream

The agent's own workspace runs the Cut Room's image, so that image carries the
skills Moody takes from other repositories (`moody/skills-upstream`,
`moody/skills/README.md`) and what their recipes call, in one layer of its own
over the score's instruments (`with_skills`, `skills/install.sh`):

- **Their files**, at `/opt/moody-skills/<name>`, where the overlays tell the
  agent to run them: copied from every source's folder under
  `moody/skills-upstream`, owned by root and read-only, executable where
  upstream's are. The build runs
  `upstream_skills.py --check` on that copy against `lock.json`, so an image
  holds exactly the tree the control plane reads the skills' text from. A
  script writes into the project's folder, never beside itself.
- **Programs:** LibreOffice's Writer, Calc, and Impress without their windows
  (`soffice`; MPL-2.0) with the Carlito and Caladea faces (OFL-1.1,
  Apache-2.0), Poppler's `pdftoppm`, `pdftotext`, and `pdfimages`
  (GPL-2.0-or-later, already in the base image), qpdf (Apache-2.0), Tesseract
  with its English model (Apache-2.0), and ImageMagick (`magick`, the
  ImageMagick License), from the distribution. Pandoc and pdftk are not
  installed, and the docx and pdf overlays say what to use instead. FFmpeg is
  the base image's (a GPL-3.0-or-later build, with `libavcodec-extra`); no
  second one is added.
- **Node.js packages**, at `/opt/moody-skills-node`, on `NODE_PATH`, exactly
  as `skills/package-lock.json` pins them: pptxgenjs, docx, react, react-dom,
  react-icons, sharp, pdf-lib, pnpm (linked into `/usr/local/bin`), and the
  walkable-worlds kit's three and esbuild (with esbuild's binary for the
  platform), on HyperFrames' Node.js. MIT, but sharp (Apache-2.0, with libvips under
  LGPL-3.0-or-later as a shared library) and JSZip (MIT or GPL-3.0-or-later,
  taken as MIT). web-artifacts-builder's scripts fetch a project's own
  packages from npm as they run, through the machine's proxy.
- **Python packages**: the studio's (above), which every image carries.
- **The shader video skill's renderer** is one of those packages, Playwright,
  driving the image's own Chrome for Testing (HyperFrames' pin, at
  `/opt/hyperframes/chrome/chrome`) with WebGL2 on its software rasterizer, so
  no browser is downloaded. Neither pin is the skill's, so the layer above
  the studio's Python renders a six-frame clip through the skill's host as
  the session's user, the way its overlay tells the agent to, and the build
  fails unless every frame is drawn (`with_skills_proven`,
  `skills/install.sh render`).

The layer adds about 1 GB to the image, most of it LibreOffice (about
490 MB with what it needs beyond the base image) and the Node.js packages
(264 MB, 85 MB of it react-icons). Its last step converts a document with the
docx skill's own LibreOffice wrapper as the session's user, draws the PDF with
`pdftoppm`, and loads every Node.js package from outside its folder; each
part's version is listed by `cutroom versions`.

Moody's own walkable-worlds skill has a kit of ten files a world starts as a
copy of, and the image holds them at `/opt/moody-worlds/kit`, read-only, in a
layer above the shader renderer's proof (`with_world_kit`). Their one source is
the skill's reference page `kit.md`: the build writes the files out of it with
`skills/world_kit.py`, the extractor the control plane's tests read it with,
then copies the kit into a scratch project as the session's user, runs its
route test, builds its page with three and esbuild from `NODE_PATH`, and plays
the page with the kit's browser check in the image's Chrome for Testing, and
fails unless every step passes (`skills/install.sh kit` and `walk`). A change
to `kit.md` rebuilds those layers alone.

The `blood` skill's scenes are written in [Blood](https://github.com/anomalyco/blood) (MIT, Copyright (c) 2026
Anomaly), which the image holds above that kit (`with_blood`): the Linux release `blood/blood.lock` pins by version
and SHA-256, unpacked read-only into `/opt/blood` with its standard library, its license, and its third-party
notices beside it, and `blood` on PATH; Clang and LLD (Apache-2.0 with LLVM exceptions) from the distribution, whose
`wasm-ld` it links with; and Moody's kit, `blood/` as it stands, at `/opt/moody-blood`, with `moody-blood` on PATH.
A scene that Three.js draws builds with the three and esbuild already on `NODE_PATH`. The build fails unless the
session's user, with an empty cache and no registry to reach, makes a scene of each kind from its template and builds
it (`blood/install.sh prove`). Blood is built for x86-64-v3 (Haswell or newer). A change under `blood/` rebuilds the
kit's layer and that proof alone; a new pin also downloads the toolchain.

Bloodshot ([anomalyco/bloodshot](https://github.com/anomalyco/bloodshot), MIT, Copyright (c) 2026 Anomaly), a film
studio written in Blood that renders videos with sound, sits above Blood (`with_bloodshot`), in the folder
`bloodshot/`, whose `README.md` holds the pins and the measurements. The image holds upstream's commit read-only at
`/opt/bloodshot/engine`, with the Blood 0.0.23 compiler upstream pins beside it rather than on PATH, wgpu-native and
FFmpeg 8 under `/opt/bloodshot/native`, where no other program finds them, and Moody's part at
`/opt/moody-bloodshot`, with `moody-bloodshot` on PATH. A film is `bloodshot/NAME/` in the project; `check`, `look`,
and `render` compile it in a working tree under `~/.cache/moody-bloodshot` and need no network. A first compile takes
about a minute on 4 cores, and a path-traced 3D film minutes to hours, which `render` estimates before it starts. The
build fails unless the session's user can make a film from a template, check it, and render its draft
(`bloodshot/install.sh prove`). A change under `bloodshot/` rebuilds the kit's layer and that proof alone.

Retina ([BenGFly/retina](https://github.com/BenGFly/retina), MIT with Apache-2.0 and BSD-3-Clause parts), a path
tracer written in Blood for 3D films, sits above Bloodshot (`with_retina`), in the folder `retina/`, whose
`GUIDE.md` is what the agent reads to write a film. It uses the Blood 0.0.23 compiler Bloodshot's engine brought
rather than a second copy. `retina/retina.lock` pins upstream's commit, Intel Open Image Denoise 2.5.1, and the
Vulkan SDK 1.4.370.0 whose glslang, spirv-opt, and spirv-val compile the 18 shaders as the image is built, each by
URL and SHA-256. The image holds upstream's source with `retina/cpu.patch` applied, the shaders, the denoiser's
core, CPU, and TBB libraries, the licenses, and the two Blood packages the engine depends on under `/opt/retina`
(about 65 MB), and Moody's part at `/opt/moody-retina`, with `moody-retina` on PATH. The patch lets the renderer and
the denoiser run on the processor through Mesa's lavapipe, which needs `VK_KHR_ray_query` (the build fails without
it), and fixes a crash on a hidden object beside a bending mesh. A film is `retina/NAME/` in the project; frames are
kept by a digest of the film, the engine, and the settings, so a stopped render resumes and `--from`/`--to` splits a
film across machines. About 30,000 light samples a second a core: a 1280x720 frame at 16 samples is 2 minutes on 4
cores. A film's first build takes about a minute on 4 cores and a rebuild after an edit seconds; Blood keys its
cache by the source tree's path and file identity, so the image holds no warm one. A GPU tier is no faster: Modal
mounts no graphics libraries, so the engine traces on the processor. The build fails unless the session's user can
make a film from the `product` and `room` templates, check them, and render one (`retina/install.sh prove`); the
`characters` template's check takes over a minute on 4 cores, so `retina/test_retina.py` holds it instead. A change under `retina/`
rebuilds the kit's layer and that proof alone; a new pin or patch also the engine.

A sync of upstream changes this layer, so it is built again like any change
here: `addons/modal/selkies-modal modal deploy moody/control/app.py`, which
carries the tree and its checker to the launcher, then
`addons/modal/selkies-modal build --app cutroom`, or the next workspace waits
for the build. The sync's pull request lists every program and package a
skill's recipes call that changed; a test in
`moody/control/test_upstream_skills.py` fails, with its name, on one the image
does not install and the skill's overlay does not name as missing. To change
a Node.js package, edit `skills/package.json` and run `npm install
--package-lock-only` in that folder; to change a Python one, `studio/python.in`
as above.

## HyperFrames

`--app hyperframes` starts another session with no application to click:
[HyperFrames](https://github.com/heygen-com/hyperframes) (HeyGen's, Apache
2.0), in which a video is written as HTML, CSS, and animation, a headless
browser is stepped through its frames, and FFmpeg encodes them. Its image
holds Node.js and Chrome for Testing by version and checksum, the Cut Room's
fonts, the base image's FFmpeg, and the `hyperframes` command line with the
skills its release ships:

```bash
addons/modal/selkies-modal up --app hyperframes --name frames --gpu none --env SELKIES_MODAL_PROJECT=projects/film
addons/modal/selkies-modal exec --name frames -- hyperframes-release status
addons/modal/selkies-modal exec --name frames -- ls /opt/hyperframes/skills
addons/modal/selkies-modal exec --name frames -- bash -c 'cd "$(selkies-modal-project)" && hyperframes init film --non-interactive'
addons/modal/selkies-modal exec --name frames -- bash -c 'cd "$(selkies-modal-project)" && hyperframes-preview film'
addons/modal/selkies-modal exec --name frames -- bash -c 'cd "$(selkies-modal-project)" && hyperframes render film --quiet -o renders/film.mp4'
```

The command line is the one part of any image here that is not pinned. It
follows its upstream: an image is built with the newest release of the npm
package, and a session takes the newest again as it starts, with that
release's skills, so what upstream adds is there the same day. The risk is a
release nobody here has run, and three things bound it
(`hyperframes/release.sh`): a release is switched to only after it installed
whole and rendered half a second of its own starting project on that machine;
the update has 120 seconds, of which the registry has 15 to answer, and a
session that cannot have the newest runs the release its image was built
with; and `MOODY_HYPERFRAMES_VERSION` in the environment of whoever defines
the image (a version, or `built`) holds every session on one release.
`hyperframes-release status` prints which release runs and why.

`hyperframes-preview DIR` puts a project's live preview, the command line's
own studio, on the session's screen in one browser window, and
`hyperframes-preview --stop` takes it off again; until then, and after, the
screen is the work page (below). Chrome keeps its own sandbox in a Modal Sandbox, so neither
browser is started with a flag that turns it off, and a render captures with
the software renderer on a machine without a GPU. A render of type and motion
took a little over its own length on two cores, and one with a 720p clip as a
layer about twice that. The command line reports its use to its makers unless
told not to; a session tells it not to (`HYPERFRAMES_NO_TELEMETRY`), and
neither its update check nor its skills installer runs, since the release and
its skills are the session's to settle (`moody/skills/hyperframes` has the
commands as they were run).

## The work page

The Cut Room and HyperFrames have no application, so their screen is a page the
session serves to itself: the newest finished picture or video in the project
folder, whole on a dark background with its file's name under a corner, a video
muted and looping for three minutes and then paused on a frame until it is
clicked, so a screen nobody watches stops costing the machine its decode, and,
while there is none, the engine's name with one line.
No log, command, or path is on it, and neither image holds a terminal emulator.
`selkies-modal-work` (`work/work.py`), which each engine's autostart runs,
serves it on port 3020 of the Sandbox's loopback to requests named for this
machine only, and hands out only the files it lists, with byte ranges. A file
is listed once it is unchanged across two looks and whole by its own format, so
a render or a download still being written is not shown, and a re-render keeps
the version on the screen until the new one is whole. The page passes over a
file the browser cannot decode (ProRes, or H.265 without a GPU) for the one
before it. Hidden folders and the ones tools regenerate are not looked into.

The page is the home of the session's one browser window
(`selkies-modal-kiosk --home`): the preview and the versions page go over it,
their `--stop` brings it back, and a browser that crashed or was closed from
the screen is started on it again within about two seconds. Looks are two
seconds apart, and further apart where one is slow. On a local disk a look at
20,000 files, 3,000 of them media, took 30 to 50 ms of one core, and a new
file was on the screen within about five seconds of its writer closing it.

## v2

The Cut Room and HyperFrames sessions both carry
[v2](https://github.com/agentnativeinc/v2) (Agent Native's, MIT), which keeps
the versions of a video an agent makes and shows them on a page. `v2 save`
records the project folder as a numbered version, the text through Git and
the media in a store inside the folder (`.v2/objects`), so the versions are
on the workspace Volume with the project. The page plays any version, sets
two side by side, and takes comments at a moment of the video, which
`v2 comments` then lists for the agent:

```bash
addons/modal/selkies-modal exec --name cuts -- bash -c 'cd "$(selkies-modal-project)" && v2 init'
addons/modal/selkies-modal exec --name cuts -- bash -c 'cd "$(selkies-modal-project)" && v2 save -m "first cut" --prompt "cut the talk to a minute" --change "video out/final.mp4: the first cut"'
addons/modal/selkies-modal exec --name cuts -- bash -c 'cd "$(selkies-modal-project)" && v2 log'
addons/modal/selkies-modal exec --name cuts -- bash -c 'cd "$(selkies-modal-project)" && v2-versions .'
addons/modal/selkies-modal exec --name cuts -- bash -c 'cd "$(selkies-modal-project)" && v2 comments'
addons/modal/selkies-modal exec --name cuts -- v2-versions --stop
```

`v2-versions DIR` serves the page on the Sandbox's loopback, on port 3010
unless a second argument names another, and shows it over the work page in the
session's one browser window, Chrome for Testing with no browser chrome;
`v2-versions --stop` ends the server and puts the work page back. The page lists
the versions and comments as they were when it loaded, so after a save
`v2-versions DIR` is run again to show the new one. v2 answers on loopback
only and refuses a request named for another host, so the page is reached
from the session's own browser and from nowhere else. A HyperFrames
session has two pages for that window, the preview and the versions, and it
shows whichever was started last: both commands show their page through
`selkies-modal-kiosk` (`hyperframes/kiosk.sh`), which ends the browser that
was showing before it starts the next, and each command's `--stop` takes only
its own page off the window.

The program is built into the image from its source at one commit
(`V2_COMMIT`), with Go and Node.js at pinned versions and checksums and
nothing of the build left in the layer (`v2/install.sh`); nothing is taken
from its maker's site, and two builds of the commit are the same file, byte
for byte. `v2` in a session is that program behind a wrapper (`v2/run.sh`)
that refuses the commands which work with v2.video (`login`, `logout`,
`push`, `publish`, `unpublish`, `clone`, and `update`) with status 2 and a
line saying why: a project's files stay in its workspace. The build carries
no version, which keeps the program from asking that site for newer
releases. Two things of upstream's are left as they are: the notes `v2 init`
writes into a project's `AGENTS.md` still describe the refused commands, and
the page asks Google Fonts for its typeface.

Measured on sessions without a GPU, with no page connected to the stream.
Building the program adds 22 to 28 s and 12 MB to an image; the Cut Room's
also takes Chrome for Testing, 413 MB with 30 MB of libraries, in 37 s. A
save of a 15 MB render takes 0.2 s on the Volume, and `v2-versions` returns
in under a second. With the page idle on the screen Chrome uses about 1% of a
core and v2 none. Playing a 1280x720 version at 30 frames a second takes
Chrome 46% of a core, decoding and drawing in software, and v2 still none.
The browser and the server add about 250 MB to the Sandbox's memory when the
page opens and about 400 MB once a version has played; the server's share is
27 MB.

## The session

The image is the base container by digest with three additions: Blender's
release archive from blender.org, checked against the hash blender.org
publishes, `xprintidle` to read the display's idle counter, and this
directory's scripts. `BASE_IMAGE`, `BLENDER_VERSION`, and `BLENDER_SHA256` at
the top of `sandbox.py` choose what it is built from,
and each craft app's `<APP>_VERSION` and `<APP>_SHA256` do for its image, and a
change to any of them builds a new
image on the next `up` or `build`.

The Selkies window manager runs Blender as the session's application,
maximized, and starts it again if it is quit. Every other
[setting](../../docs/settings.md) is the server's own and passes through
`--env`:

```bash
addons/modal/selkies-modal up --gpu L4 --env SELKIES_DESKTOP=true --env SELKIES_ENCODER=av1enc
```

`SELKIES_DESKTOP=true` starts the session on the desktop shell, with Blender in
a window of it. The transport is WebSockets, the one Modal's proxy carries;
WebRTC needs a UDP path that proxy does not offer, so Selkies' own WebRTC is
not offered here. A WebRTC stream an application sends, such as the Unreal
Editor's ([`moody/UNREAL.md`](../../moody/UNREAL.md)), leaves through a TURN
relay instead.

## A WebRTC stream

Modal's HTTPS proxy carries HTTP and WebSockets, not the UDP that WebRTC media
travels on, but a Sandbox can also expose raw TCP ports to the internet. A
session's WebRTC stream takes one of them to a TURN relay inside the Sandbox:
the browser is told to use that relay alone, over TCP, and the relay hands the
media on over UDP to the sender's host candidates, which are the Sandbox's own
addresses.

```text
browser --TCP--> r123.modal.host:41234 --(Modal)--> coturn, TCP 3478 --UDP--> the sender, in the same Sandbox
```

From Python, the launcher's interface for a service:

```python
image = with_turn(session_image("blender")).build(app)
sandbox = start_session(app, "unreal", ..., image=image, tcp_ports=(TURN_PORT,))
host, port = tcp_address(sandbox, TURN_PORT)
```

- `start_session(tcp_ports=...)` has Modal expose those ports as raw TCP
  (`unencrypted_ports`), and `tcp_address` returns the public host and port
  Modal gave one of them, which exist only once the Sandbox has started. From
  the command line, `up --tcp-port 3478` does the same and prints the address.
  Such a port takes connections from any address, with no connect token and no
  TLS, so what listens on it authenticates by itself.
- `with_turn(image)` adds the relay's configuration and two commands to a
  session image; coturn itself is the base image's. Nothing starts the relay on
  its own: the application whose stream needs it runs
  `selkies-modal-turnserver`, which listens on TCP port 3478
  (`SELKIES_MODAL_TURN_PORT`) and relays on UDP ports 49152 to 49183.
- `selkies-modal-turn-credentials HOST:PORT [--ttl SECONDS]`, run in the
  Sandbox, prints the entry of `RTCConfiguration.iceServers` a page uses:
  `turn:HOST:PORT?transport=tcp`, with a user name and password of the TURN
  REST scheme, minted from the session's secret (`SELKIES_MODAL_TURN_SECRET`,
  which `start_session` makes for every session and nothing outside the
  Sandbox keeps). The credential is valid for a day unless `--ttl` says
  otherwise, and has to outlast the page's connection, since the relay checks
  it again on every refresh.

The page sets `iceTransportPolicy: "relay"`; the sender needs no ICE server at
all. The relay is not open to other hosts: it takes no UDP and no TLS, relays
to the Sandbox's own IPv4 addresses and to nothing else (a peer outside is
refused with 403), and allows 8 allocations to a user name and 32 in all
(`webrtc/turnserver.conf`, `webrtc/turnserver.sh`).

Measured on 2026-11-24: a WebRTC sender in a CPU Sandbox (aiortc, a moving
1280x720 test pattern in VP8 at 30 fps, signalled over a connect token) beside
the relay, and headless Chromium 136 and Firefox 137 in a second Sandbox,
relay-only over the relay's TCP port. Every run connected on a relay candidate
over TCP paired with the sender's host candidate.

| | Browser in the Sandbox's region (us-east) | Browser across the continent (us-west) |
| --- | --- | --- |
| ICE connected, from the offer | 0.18 to 0.24 s | 0.49 to 0.54 s |
| First frame shown, from the offer | 0.33 to 0.39 s (Firefox 0.73 s) | 1.2 to 1.4 s |
| Frames received and decoded | 30.0 of 30 a second, none dropped | 30.0 of 30 a second, none dropped |
| Round trip of the candidate pair (Chromium), median | 15 to 17 ms | 66 to 97 ms |
| A frame's creation to the browser's frame callback, median | 61 to 72 ms (Firefox 44 ms) | 87 to 122 ms, ±38 ms of clock offset |
| Rates carried | 2.9, 6.0, and 12.0 Mbps | the same |

Nothing was lost up to 6 Mbps; at 12 Mbps 0.3 to 0.5% of packets were lost,
recovered by retransmission and in one run by a single key frame, with no frame
dropped. The loss is not at the
sender's sockets, whose UDP counters show no drop; where it happens between the
relay and the browser is not yet known. A browser that itself runs in a Sandbox,
as a test's does, needs Modal's VM runtime (`runtime="vm"`) for Chromium:
under gVisor, Chromium's list of network interfaces comes out empty (a netlink
socket bound to address-change groups fails with `EOPNOTSUPP`), so it gathers
no candidate at all, while Firefox works there.
