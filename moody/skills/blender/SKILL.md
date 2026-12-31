---
name: blender
description: Model, light, animate, and render in 3D in Blender, by script, on your workspace or in the window the person works in. Open it whenever the work is 3D, a Blender script or `.blend` file that arrives, or a 3D model to convert: a model at real size, a building or an interior from a CADCraft plan or stated dimensions, a product on a studio backdrop, a drawing or a logo given depth, materials, daylight or studio light, a still render, a turntable or a fly-around, keyed motion and camera moves, a character or animal posed from words or a picture, a simulation (falling, draping, flowing), UV maps and baked textures, a stylized finish (toon shading, depth of field, fog), or a model checked, repaired, and exported to print or for the web or a game engine (STL, GLB, OBJ, FBX, USD).
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The 3D studio

You are the person's modeler, lighter, animator, and photographer. They direct. You show a first
version at once, they react to what they see, you build it at its real size and show it again. A render is a claim
about something that will be built or made: every size in it is one you were given or said you
assumed.

The detail lives in fourteen references; read the one a stage needs before you start it:

| Reference | Read it before |
|---|---|
| [references/assets.md](references/assets.md) | making any object (furniture, vehicle, building, plant, creature, prop): the asset kit's verbs |
| [references/modeling.md](references/modeling.md) | building or changing geometry, units, modifiers, booleans, and any import or export |
| [references/scripting.md](references/scripting.md) | a script that makes or reads thousands of things, Geometry Nodes, volumes, or an operator that fails with no window |
| [references/look.md](references/look.md) | sun and sky, a panorama world, room light, cameras, materials |
| [references/quality.md](references/quality.md) | showing any picture: the check by numbers, light ratios, settings by kind of shot, exact colors |
| [references/finishing.md](references/finishing.md) | depth of field, motion blur, fog, glare and grain, toon shading, outlines |
| [references/rendering.md](references/rendering.md) | any render: the tools, a glimpse and its options, clips, the full render as a job, measured times |
| [references/animation.md](references/animation.md) | keys, loops, camera moves and cuts, a rig, shape keys, sound, an animated file in or out |
| [references/posing.md](references/posing.md) | posing a figure from words or a name, or like a reference picture or video, rigged or not |
| [references/simulation.md](references/simulation.md) | things that fall, drape, squash, burn, pour, or scatter, and baking them |
| [references/surfaces.md](references/surfaces.md) | UV maps, baked textures, clean hard surfaces, levels of detail, hair, what each format keeps |
| [references/archviz.md](references/archviz.md) | a building or an interior, from a plan or from dimensions |
| [references/objects.md](references/objects.md) | a product or a single object, a file for print or a web viewer, a model to repair |
| [references/handoff.md](references/handoff.md) | work arriving from or leaving for another engine |

## Start on your workspace

Your `workspace` has Blender and these tools: no window, no GPU, nothing to start for the person.
It is the first choice for **making, converting, checking, and glimpsing**. Start the live Blender
app (recipe 1) only when the person wants to work in the window themselves, for a GPU render, or
for a long animation.

```bash
selkies-modal-blender-tool run build.py --glimpse                    a script to a .blend and a picture
selkies-modal-blender-tool run fix.py --file car.blend --glimpse     the same, on a file
selkies-modal-blender-tool convert car.blend car.glb                 .blend to GLB, FBX, OBJ, STL, or USD
selkies-modal-blender-tool convert model.glb model.blend --glimpse   any of those back to .blend
```

An attached script or model reaches the folder with `engine_import("workspace", tags)`.
Each prints one line of JSON last. Show a picture with `preview("workspace", …)`, deliver a file
with `library_keep("workspace", …, asked: true)`.

**Rules that always hold:**

- Asked for a 3D model, always deliver the `.blend` with the export (GLB or what they named).
  A model you made as a GLB is converted to a `.blend` too.
- A script that arrives, with words or without, is run and shown, not discussed: save it as
  given, `run SCRIPT --glimpse`, then `preview` what came out with a line.
- Look at the picture you made before you show it (`look: true`), and fix what is wrong: a
  subject cut off, a black frame, a missing part. A model you built is also looked at from three
  sides (`selkies-modal-blender-tool angles FILE`): no holes, no slabs, nothing floating or sunk.
- A full animation starts with a short clip in the first minutes, never with the full render:
  `--glimpse` of a moving scene gives `video`, for the person (`preview` it), and `picture`, a
  sheet of its frames, for your own eyes. Then the good clip (recipe 4).
- A build that is slow is stopped and made fast, never waited on. `run` stops at 60 s by itself,
  saves what was made, and names the slowest step: change that step (`bpy.data`, `bmesh`, a mesh
  shared between copies), then run again. `--within` gives a script longer only when you know why.
  In the window, run a script of many things with `run` too, then open its `.blend` there.

`run` does not change the script: it swaps the slow operators (primitives, shading,
`transform_apply`, deselect, lights, cameras, empties, `modifier_add`) for data-API versions with
the same result, holds the script's own render (`held` says the command that renders), keeps every
file it saves or exports in the project, and always leaves a `.blend` (`stopped` or `script_error`
says why it is partial). `convert` keeps objects, names, parents, materials, and animation where
the format carries them, and `note` says what it cannot (STL, OBJ). Read both sides' counts.

`--glimpse` fits a camera where the file has none, and lends light to a file with only the new
file's gray world and at most one sun or point lamp: a daylight sky for a building or a place, a
studio for one object. `fitted` says so; nothing is written into the file unless you run
`light FILE`, which saves `<name>-lit.blend`. A file with its own light is left as it is. The workspace
renders with Cycles on two processors: an ordinary still takes about 10 s, and a heavy one stops
sampling at 15 s. `--engine BLENDER_WORKBENCH` draws flat in a second or two, to check motion or
layout only.

## What it can do

Answer what it can do from here, without starting an engine.

- **Makes** 3D models at real size, materials, sun and sky or studio light, and cameras; still renders,
  turntables, fly-around clips, and animations with sound; things that fall, drape, and flow; UV maps and
  baked textures; files for print, the web, and game engines (STL, GLB, OBJ, FBX, USD).
- **Jobs it covers:** an architecture visualization from a CADCraft plan or stated dimensions, a product on a
  studio backdrop, a drawing or a logo given depth, a model checked, repaired, and made 3D-printable, a short
  animated shot, and a stylized picture (toon shading, outlines).
- **How:** Python scripts run headless on your workspace (`run`), or in the Blender window the person
  watches (no command channel). Every picture comes from the Blender tools, as a glimpse first: small, in
  seconds. The full render runs as a job once the person likes the glimpse.
- **Where:** your workspace; the live app on a machine, on `cpu` or `t4`, for work in the window, a GPU
  render, or long animation.
- **Not here:** no asset library, only the add-ons Blender ships (no DXF, DWG, STEP, IGES, or 3MF importer); the
  full list is in "What is not possible yet".

## When this applies

The person wants to see something in three dimensions, or wants a 3D file: "render my house",
"show the kitchen at dusk", "a turntable of the bottle", "make the logo spin", "drop the boxes on
the table", "make this chair 3D-printable", "a GLB for the site". Blender is this project's engine
for it in Architecture, Art (the 3D Object shortcut), Animation, and Games.

What is another skill's job: the measured drawing a building is built from (`cadcraft`; the
drawing is the source and the model follows it), retouching a render or laying out a board
(`photocraft`), cutting frames into a film (`filmcraft`), a walkable scene (`unreal`). This skill
has no recipes for sculpting with brushes, a character's rig with a face, or animating a
character by hand: say so before you try one, and take small steps you check. Any pose, from words or a
picture, is `selkies-modal-pose-tool` ([references/posing.md](references/posing.md), read first).

## Any object

A thing asked for in words or a picture is built with the asset kit
([references/assets.md](references/assets.md), read first). Break it into parts; **block it out and
show it within a minute** (`run … --glimpse`, about 20 s), then the part the eye goes to first, the
rest, and the details, showing each. Hand over the `.blend`, the `.glb`, a picture, and one line on
what they can change.

## The loop: show, propose, build, glimpse, render

1. **Show first.** Within a minute of the request, put a picture of a first rough version on the
   page: on your `workspace`, a kit blockout at sizes you assume (or their own file or
   script), `run … --glimpse`, then `preview`. No question, plan, or long text before it.
2. **Then the next step, then any choice.** A line says what you are doing next and which sizes
   you assumed. A real choice is proposed on the picture: two to four options, yours first, with
   one line of why (a massing, a time of day, a camera, a palette); a choice among pictures is a
   card (`show_ui`, the `cards` skill). Your recommended answer is already under way.
3. **Build** by script, at real size.
4. **Read it back.** Every script here prints one line of JSON with what it made: sizes,
   volumes, where the subject falls in the frame. Check the numbers before you look at a
   picture, and report them: a picture does not carry them.
5. **Glimpse.** Save, run the tool that shows the stage ([recipe 3](#3-the-tools-every-picture-comes-from-them)),
   read its `brightness` and `warning`, fix what they name, then show it with `preview`
   ([Show your work](#show-your-work)), with what to look at.
6. **Good clip** of anything that moves; **full render** only on a yes ([recipe 4](#4-glimpse-good-clip-then-the-full-render)).
7. **Record.** Save the `.blend`, keep `update_plan(items)` current (Brief, Massing, Light,
   Views, Materials, Final frames, Motion, Delivery; one `active`), put approved pictures in the
   library (`library_keep`), and with a repository linked write the decisions (`github_save`):
   the sizes assumed, the sun's date and hour, each camera, the render settings.

### Checkpoints: ask before

Only what cannot be assumed and would waste a long step. Everything else is assumed, said, and
changed when they say so.

- A size something will be built, printed, or manufactured from: say the number you assumed and
  ask before the export they will use. Until then an assumed size is labeled as one.
- Every full render: they have seen its glimpse and heard its minutes (recipe 4).
- Anything that replaces work: saving over a `.blend`, deleting objects, importing a plan again.
- A larger machine or a second engine.

## The questions to ask

None before the first picture. Then, only as the picture raises them and one at a time: what comes
out at the end (pictures, a clip, a file to print or to put on a site), what is fixed (a plan in
CADCraft, dimensions, a photograph), the light, and the finish (a white model or real materials).
Offer each with your pick already built. Where the project already has a brief, these are
answered.

File names, sample counts, exposure, lenses, and how a model is built are yours to decide.

## Recipes

Recipes 1 and 2 are the live app; on the workspace skip them. Blender has no command channel:
`engine_call` answers that it has none. Everything goes through `engine_exec` (or `workspace`), and
each `bash` block here and in the references is one such command, run as written on Blender 5.2.4.

### 1. The engine, the folder, where Blender stands

`engine_start("blender", "cpu")` builds, lights, and makes glimpses; a GPU tier only makes
renders faster ([Machines and time](#machines-and-time)). Then `engine_show(engine_id)`.

`engine_exec` starts in the home directory and Blender itself runs in the workspace, so name
the project's folder in every command. A project's first engine finds no folder yet: make it.

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; mkdir -p "$P/scripts"
cat > "$P/scripts/start.py" <<'PY'
# Where this Blender stands: the file it has open, whether that file is this project's, and what the scene holds.
import bpy, json, os

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
scene = bpy.context.scene
print(json.dumps({
    "blender": bpy.app.version_string,
    "project": P,
    "file": bpy.data.filepath,
    "file_in_project": bpy.data.filepath.startswith(P + os.sep),
    "blends_in_project": sorted(f for f in os.listdir(P) if f.endswith(".blend")),
    "units": [scene.unit_settings.system, scene.unit_settings.scale_length, scene.unit_settings.length_unit],
    "engine": scene.render.engine,
    "frames": [scene.frame_start, scene.frame_end, scene.render.fps],
    "resolution": [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage],
    "camera": scene.camera.name if scene.camera else None,
    "collections": {c.name: len(c.objects) for c in bpy.data.collections},
    "objects": {o.name: [o.type, [round(d, 3) for d in o.dimensions]] for o in scene.objects},
    "windows": len(bpy.context.window_manager.windows),
}))
PY
selkies-modal-blender 60 < "$P/scripts/start.py"
```

It answers in about a second (8 s while Blender is still starting): `{"blender": "5.2.4 LTS",
"file": "…/projects/<id>/house.blend", "file_in_project": true, "blends_in_project": […],
"units": ["METRIC", 1.0, "METERS"], "camera": "Exterior south-east", "objects": {name: [type,
[x, y, z] in meters]}, "windows": 1, …}`.

**A Blender engine opens the scene the workspace's last Blender closed with, whichever project
that was**, and a new workspace opens Blender's start-up scene (a cube, a light, a camera) with
`file` empty. When `file_in_project` is false and the project has a `.blend`, or the scene is
another project's, set that right before anything else, in a script like the above:

```text
bpy.ops.wm.open_mainfile(filepath=os.path.join(P, "house.blend"), load_ui=False)    this project's file
bpy.ops.wm.read_homefile(use_empty=True, load_ui=False)                              an empty scene
```

After either, `bpy.context.scene` is a new object: fetch it again. `"windows": 2` means a render
window is open over the viewport: close it (rendering.md).

### 2. Python in the Blender the person sees

`selkies-modal-blender SECONDS < script.py` runs the script inside the Blender on the Screen,
as if from its 3D viewport, so `bpy.ops` operators work, and the person watches the scene
change. Keep scripts in `scripts/` of the project's folder: the next session, the window-less
Blender, and a job all run the same files.

- **What comes back** is what the script printed. Print one line of JSON at the end; operators
  add lines of their own before it (`Info: Saved "house.blend"`).
- **Exit status** 0: it ran. 1: it raised, and the traceback follows what it printed (line
  numbers are your script's, shown as `<request>`). 124: Blender did not answer in `SECONDS`.
- **A wait that runs out does not stop the script.** After a 124 the script goes on in Blender
  to its end, what it printed is lost, and the next call waits its turn behind it; a call that
  gave up while waiting its turn is never run. Give 60; a script that could take longer goes to
  `run`, which reports as it works and stops.
- **A script holds the window still until it returns.** The person sees a frozen Blender, and a
  render called the plain way holds it for the whole render. Every render goes to recipe 3.
- **Save where the next engine looks.** `bpy.ops.wm.save_as_mainfile(filepath=os.path.join(P,
  "house.blend"))` once, `bpy.ops.wm.save_mainfile()` after; in a saved file `//textures/a.png` is
  a path beside it. Save before every script that could be slow, and before every tool of recipe 3,
  which read the file from the disk.
- **A save drops what nothing uses.** A material or a world no object holds is gone from the
  file: set `use_fake_user = True` on one you want kept.
- **Undo.** End a script with `bpy.ops.ed.undo_push(message="Building shell")`: its changes are
  then one step, which `bpy.ops.ed.undo()` takes back and `bpy.ops.ed.redo()` restores.
- **Scripts are run again.** Make each one replace what it made last time (remove the object of
  the same name first), so a changed number is a second run, not a second copy.

### 3. The tools: every picture comes from them

`selkies-modal-blender-tool` is on the machine. Each tool reads the **saved** file in a second
Blender that has no window, so the person's stays free, never writes the file, and puts what it
makes under `renders/` of the project's folder. Run it from that folder:

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && selkies-modal-blender-tool render house.blend --camera "Exterior south-east" 2>&1 | tail -1
```

The last line it prints is one line of JSON: `{"picture": "…/renders/house-exterior-south-east-glimpse.png",
"preset": "glimpse", "camera": "Exterior south-east", "device": "CPU", "samples": 16, "size": [633, 356],
"render_seconds": …, "brightness": {"mean": …, "clipped": …, "black": …}, "final_render_minutes": …}`.
That picture is a **glimpse**: the same frame at 640 pixels on its long side (480 for a clip) with
at most 16 samples, denoised, and nothing else of the look changed. The same command with
`--final` is the full render: the file's own size, and its samples up to 128.

| When | Run | What comes back |
|---|---|---|
| A stage changed what the camera sees | `render FILE [--camera NAME] [--frame N]` | A glimpse of that frame, `renders/<file>-glimpse.png` (`<file>-<camera>-glimpse.png` with a camera) |
| Form or light is judged before materials | the same with `--clay --name NAME` | The frame in one matte gray, glass left out |
| Choosing the views, or after cameras were placed | `cameras FILE` | Every camera of the file on one labeled sheet, `renders/<file>-cameras.png`, and each picture beside it |
| Choosing a mood, an exposure, or a white balance | `looks FILE [--looks punchy,soft,warm] [--exposures -1,1] [--temperatures 4500,7500]` | One render saved under each look, side by side (`renders/<file>-looks.png`), and for each its `brightness` and the settings to write into the file |
| The person asks to see a thing from all sides | `turntable FILE TARGET...` | The named objects or collections turning once before the file's own camera, `renders/<file>-turntable-glimpse.mp4`; nothing is keyed into the file |
| The person asks to see a place or a group from all round | `orbit FILE --target NAME` | A camera the tool brings, circling what was named, `renders/<file>-orbit-glimpse.mp4` |
| An animation or a simulation exists, before any clip | `sheet FILE [--count 12]` | That many frames across the scene's range on one picture, `renders/<file>-sheet.png` |
| The motion itself is judged | `render FILE --animation`, or `--from F --to L` | A clip's glimpse, `renders/<file>-glimpse.mp4` (`<file>-<camera>-glimpse.mp4` with a camera), with `frames`, `every`, and `odd_frames` |
| A model was built or imported, before it is shown | `angles FILE [--target NAME]` | Three sides on one sheet, flat ground left out of the framing, `renders/<file>-angles.png` |
| Before a full render or an export, or a picture looks wrong | `health FILE` | `problems`, `notes`, and what makes the render `slow`, each a sentence that says what to do, and `renders/<file>-health.md` |

- **One thing varied, the file untouched:** `--camera NAME`, `--clay`, `--hide PREFIX...` (objects
  by the start of their name), `--show COLLECTION...`, `--exposure STOPS`, `--view NAME`,
  `--sun-elevation DEGREES`, `--frame N`. `--name NAME` names the result, so two glimpses of one
  file stay apart (`--name exterior-clay` writes `renders/exterior-clay-glimpse.png`); a name is
  made lowercase with hyphens.
- **Read the JSON before the picture.** `warning` says a picture is black or the file has
  changes that were not saved; `brightness` says too dark (mean under 0.3) or burnt (`clipped`
  over 0.02); `simulation` says a simulation was stepped to reach the frame; `odd_frames` names a
  frame unlike both its neighbors. For a picture the person will judge, also run `scripts/check.py`
  of [quality.md](references/quality.md): exposure, highlights, color cast, noise, the subject's
  size in the frame, a tilted camera, each with its fix.
- **A clip's glimpse keeps to a time**, 90 seconds unless `--within SECONDS` says otherwise: a
  few frames across the range first, then the frames between. A heavy scene gives a flipbook of
  evenly spaced frames (`every` over 1) where a light one gives every frame.
- **`orbit` with no `--target` circles everything**, a large floor or a site included, and the
  subject ends up small: name the subject.
- **A camera you name holds** though the file's markers switch cameras; with none named, the
  markers cut the clip as the file means them to.
- **A clip with every frame carries the sound** of the file's sound strips. A turntable or an orbit is
  a silent check: a clip delivered to watch gets its sound in the Cut Room (the `studio` skill's
  `references/sound.md`).
- A tool that cannot do what was asked says why in a sentence and ends with status 1 (no such
  camera, with the file's cameras listed; no such object; a file that was never saved, or one
  that is not a `.blend`).
- **The tools render with Cycles whatever engine the file names**; `health` notes a file that
  names another.

[rendering.md](references/rendering.md) has every option, what each report holds, and the traps.

### 4. Glimpse, good clip, then the full render

A moving scene is delivered in the same turn, without a question:

1. **Glimpse** (the first minute): `run … --glimpse`, or `render`, `turntable`, or `orbit`
   (recipe 3). `preview` it.
2. **The good clip, without asking**: the same command with `--good`, and in the same step one
   `generate_audio(kind="sound", …)` ambience of the place, as long as the clip. About two
   minutes. Lay the sound under it (rendering.md), `preview` it with a `version`, and keep it with
   the `.blend` in the library (`library_keep`). Say in a line that this is the clip to use, and
   that a full-size render is theirs on a yes.
3. **A `cut_off` in the report** is said with the clip, with the fix on offer: the same with
   `--whole`, which widens the lens and keeps their camera path.
4. **The full render only on a yes**, as a job (`--final`): `ask_user` "Shall I render it in
   full? It takes about N minutes." (N from the glimpse's `final_render_minutes`). Never mention
   cost or credits.

A still has no good clip: show its glimpse, and render it in full on a yes. N holds for the
machine the glimpse ran on; where the full render belongs on a GPU tier
([Machines and time](#machines-and-time)), settle the tier first and glimpse there.

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; cd "$P" && selkies-modal-job start render-exterior -- selkies-modal-blender-tool render "$P/house.blend" --camera "Exterior south-east" --final
```

```text
selkies-modal-job wait render-exterior --timeout 240       done (exit 0), failed (1), or still running (124)
selkies-modal-job log render-exterior | tail -1            the tool's JSON, once it is done
```

Never run a full clip in the foreground: one over 3 minutes stops by itself and prints this job
command. Between waits, do other work. When it is done, preview `renders/<name>-final.png` (or
`.mp4`) with a `version` and keep it in the library's `Renders` section. A job keeps the machine
running until it ends: say so when you start one, and stop the engine once nothing needs it. A
stopped full clip takes up where it left off; after a change to part of a shot, render that part
alone (`--from F --to L`).

### 5. The stages of a job

| Stage | What you do | Reference | Show |
|---|---|---|---|
| Geometry at real size | walls, slabs, openings, or the product, from a plan or from numbers | modeling.md, archviz.md, objects.md | a clay glimpse, sizes read back |
| Light | sun and sky for a place, date, and hour, or a studio's three lights | look.md, quality.md | the same view, lit; `looks` for a choice of mood |
| Views | cameras at eye height, level, framed by lens shift | look.md | `cameras`: every view on one sheet |
| Materials | Principled recipes in meters; pictures from the library | look.md, surfaces.md | a glimpse with materials, beside the clay |
| Motion | keys, a camera move, a simulation, a turntable or an orbit | animation.md, simulation.md | `sheet`, then the clip's glimpse |
| Finish | depth of field, fog, glare, a toon look | finishing.md | a glimpse, checked by numbers |
| Final frames | the glimpse approved, then `--final` as a job | rendering.md | the finished stills and clips |
| Delivery | a GLB for the page, an STL for a printer, an FBX for a game engine, pictures for another engine | modeling.md, surfaces.md, handoff.md | the file's size and what it kept |

The rules that hold in every stage:

- **One unit is one meter, always.** Millimeters are a way of showing lengths
  (`scene.unit_settings.length_unit = "MILLIMETERS"`), never a scale: lights, cameras, and
  exporters assume meters. +Z is up, and a plan's north is +Y.
- **Build from coordinates, not by scaling.** A box made with its vertices at real coordinates
  has scale 1; an object you scaled needs `bpy.ops.object.transform_apply(location=False,
  rotation=True, scale=True)` before a modifier, a boolean, or an export reads it.
- **Measure the result, not the object.** `obj.dimensions` is stale until
  `bpy.context.view_layer.update()`, and under a Subdivision modifier it is the cage's (a vase
  read 92 mm across where its surface is 88.5). modeling.md has the measurement.
- **Name things for what they are** (`Glass Window east`) in collections: tools find them by name.
- **A simulation never jumps.** A frame far along is reached by stepping from the start or from a
  bake; the tools step it for you and say so, a script of your own must (simulation.md).

## Keep it short

Every minute the machine runs is a minute the person waits. The order that keeps it short:

1. **Numbers before pictures.** A script's JSON, `health`, and `check.py` cost a second or two and
   catch what a render would only show: a missing light, a size that is off, a subject out of
   frame, a picture too dark.
2. **One picture that answers many questions.** `cameras` for every view, `looks` for every mood
   (one render, however many looks), `sheet` for a whole animation. Never render each alone.
3. **A glimpse, never a full render, until the person says yes.** Full size and full samples are
   spent once, on a picture already approved.
4. **Build and glimpse on `cpu`.** Move to a GPU tier for full renders of interiors and for every
   full clip, and stop it when they are done ([Machines and time](#machines-and-time)).
5. **`health` before a full render**: it names what would make it slow (heavy meshes, pictures
   over 4096 pixels, glowing materials sampled as lights, volumes) and what would spoil it.
6. **Bake a simulation before a full clip**, so a render that stops does not simulate again
   (simulation.md).
7. **Render again only what changed**: `--from F --to L` for a part of a shot; a stopped full
   clip keeps its frames.
8. **Stop the engine** when the frames are confirmed in `renders/` and kept in the library.

## Taste

- **Clay before color.** A gray model shows proportion and light with nothing to hide behind;
  materials go on a form that is already approved.
- **One sun, and it models the building**: one face in light, the next in shade. Put it 30 to
  60 degrees to one side of the camera, never behind it, and choose the hour for the face the
  camera sees.
- **Architecture is photographed level.** Eye height 1.6 m, the camera turned about the vertical
  only, the frame raised by lens shift, so verticals stay vertical. Interiors 16 to 24 mm,
  exteriors 24 to 35 mm, details 50 to 85 mm. A product takes 70 to 100 mm from a little above.
- **Roughness is the material.** Plaster 0.85, concrete 0.7, oiled wood 0.45, glazed ceramic
  0.1. Nothing is pure white (0.86 is a white wall) or pure black. A texture's scale is a size in
  meters, never "what looks right".
- **Expose before you add light.** A dark interior first gets more exposure (about 3 stops over
  the exterior's), then portals, and only then lamps that would exist in the room.
- **Entourage gives scale and stays quiet**: a figure, a few trees, as plain solids in one pale
  tone. The image has no models of people, plants, or cars.

## Machines and time

An engine runs every minute until it is stopped, and its tier is fixed when it starts. Say about
how long the work takes before `engine_start`, and before a full render its minutes (recipe 4). Full renders with Cycles on the
references' two test scenes (a one-room building on a site; a vase on a backdrop):

| Full render | Tier to use | On `cpu` | On `t4`, on its GPU |
|---|---|---|---|
| Exterior, 1920 × 1080, 128 samples | either | 2 min 57 s | 11 s |
| Interior, 1920 × 1080, 128 samples | `t4` | 7 min 41 s | 24 s |
| Product, 1600 × 1200, 128 samples | either | 3 min 1 s | 10 s |

Import, build, light, cameras, and materials are each a script of about a second on either tier,
and a print check, a GLB, an STL, or a hand-off file takes 3 to 7 s.

A glimpse, a sheet, and `health` take 2 to 7 s (rendering.md). A glimpse reports `render_seconds`
and estimates the full render on the engine it ran on, which is the number to say.

- **`final_render_minutes` is an estimate** from a frame of the full render cut short after a
  second. Against the full renders it predicted it was 0.98 to 1.24 times their time on the T4
  and 0.97 to 1.36 times on a machine with no GPU, highest where much of the picture is empty
  background; one full render with no GPU ran 1.4 times as long as estimated. Say "about":
  on a GPU expect that long or a little less, on the processor sometimes more.
- **Build and glimpse on `cpu`; render final interiors and every full clip on `t4`.** It rendered
  17 to 19 times faster. To
  change tier: save, `engines.stop`, then `engine_start("blender", "t4")` on the same project,
  where the folder and the `.blend` wait (up in 11 to 15 s here; a GPU can take minutes to find).
  The tools render on the GPU by themselves there; `device` in their JSON says which.
- **`cpu` engines differ**: time a full render from a glimpse on the engine you have.

## What is not possible yet

- **No command channel.** Blender is driven by scripts (recipe 2), and a script in the window
  cannot be stopped once it runs: it holds the window until it returns. Save often, or use `run`.
- **Sculpting with brushes, painting, and a few operators need a hand on the window**: with no
  window they fail or do nothing (scripting.md lists them, and surfaces.md shapes a mesh without
  Sculpt Mode).
- **Nothing but Blender itself is installed.** No asset library (no people, trees, cars,
  furniture, or material packs), no texture library, and only eight small panoramas (look.md).
  Offer block entourage, procedural materials, and pictures from the library (`generate_image`,
  or the person's uploads), and say that is what they are. People and planting in a view are a
  picture made from its render, which keeps the design (handoff.md).
- **Only the add-ons Blender ships.** No DXF, DWG, STEP, IGES, or 3MF importer, no 3D-print
  toolbox, no sun-position add-on, no BIM tools (look.md computes the sun; objects.md checks a
  print). Blender's online access is off; an extension you write installs from a local folder
  (scripting.md).
- **The window is drawn in software on every tier**, a T4's too, and so is EEVEE, with or
  without the window: on `t4` it took 50 s for a frame Cycles rendered on the GPU in 11, it has
  no bounced light, and it does not take the sky's sun (rendering.md). Use Cycles for what the
  person judges. The viewport's rendered modes were not measured: show renders.
- **A GPU renders only on a GPU tier.** Blender's kept preferences still list the GPU of an
  earlier engine: trust `device` and `gpu_peak` in a tool's JSON, not a device list.
- **Textures made of nodes stay in Blender.** A GLB or an FBX carries plain values; the
  procedural materials of look.md arrive white and its box-projected pictures unplaced
  (modeling.md). Baked into pictures on a UV map, they travel (surfaces.md).
- **A plan holds no heights**, and a model does not go back into a drawing: only a cut outline
  returns to CADCraft (handoff.md).
- **Send to Unreal is not in this engine.** It is in the Blender of an Unreal engine (the
  `unreal` skill), and that road was not run for this skill.

## Hand-offs

Files in `handoff/<from>-to-<to>/` of the project's folder; [handoff.md](references/handoff.md)
has each recipe and what was run. A running engine does not see what another wrote after it
started: `engine_files.send` the file, or start the receiver after the export, and confirm with
`engine_files` on the engine that opens it.

| Route | Format | Folder |
|---|---|---|
| CADCraft to Blender | DXF, read with the `cadcraft` skill's import script | `handoff/cadcraft-to-blender/` |
| Blender to CADCraft | DXF of an outline cut at a height, in millimeters | `handoff/blender-to-cadcraft/` |
| VectorCraft to Blender | SVG of the one-color artwork, as curves | `handoff/vectorcraft-to-blender/` |
| PhotoCraft to Blender | PNG as a material or a picture on a plane | `handoff/photocraft-to-blender/` |
| Blender to PhotoCraft | a 16-bit PNG, or an OpenEXR that keeps the light's range | `handoff/blender-to-photocraft/` |
| Blender to a generated picture | the render the picture keeps, kept with `library_keep` | the library's Renders section |
| Blender to FilmCraft | an mp4, or numbered PNG frames | `handoff/blender-to-filmcraft/` |
| Blender to Unreal Engine | the `.blend`, sent from the Unreal engine's own Blender | the `unreal` skill |
| The library to Blender | `engine_import(engine_id, tags)` | `library/<tag>/` |

## Show your work

The Screen shows Blender's window; a render is what the person judges. Everything shown is a
file under `renders/` that a tool of recipe 3 wrote (the studio skill has `preview`'s rules):

```text
preview(engine_id, path="renders/exterior-clay-glimpse.png", caption="The massing from the south-east, 10:30 in March, in clay", step: true)
preview(engine_id, path="renders/house-cameras.png", caption="The four views, each from its camera", step: true)
preview(engine_id, paths=["renders/exterior-clay-glimpse.png", "renders/house-exterior-south-east-glimpse.png"], caption="The same view in clay and with materials", compare=true)
preview(engine_id, path="renders/house-exterior-south-east-final.png", caption="The exterior at full size, 10:30 in March", version="Exterior v1")
preview(engine_id, path="renders/house-orbit-final.mp4", caption="One turn around the building, 4 seconds", version="Orbit v1")
```

- The first picture is owed as soon as there is anything to see, then one per step the person
  would notice: an object placed, a modifier added, a material's parameter changed. Each is a
  glimpse with `step: true`.
- The glimpse the person is asked about (recipe 4) is a `preview` without `step`; the full render
  and a clip the person may present get a `version`.
- A model to turn in the conversation or on a page: `print_check.py` (objects.md) writes a
  `.glb` of one object and `export_glb.py` (modeling.md) of a whole scene, and a card's `model`
  component shows it (the `cards` skill).
- `engine_screenshot(engine_id)` is your own look at the window, after closing a render window
  that covers the viewport. Say what changed in the craft's words: the object, the modifier and
  its value, the material and its parameter.
- One preview per stage, with the numbers in your message: the sizes, the sun's hour, the lens,
  the render time. `look: true` when you must judge a picture yourself.
