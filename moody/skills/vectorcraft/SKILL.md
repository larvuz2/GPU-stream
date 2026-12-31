---
name: vectorcraft
description: Design a logo, a visual identity, an icon set, an illustration, or a repeat pattern with the person as creative director, in VectorCraft through its command channel. Take the brief, explore directions in one color, refine the chosen mark with real geometry (shapes, Pathfinder, the pen, type set and outlined), build the system around it (lockups, one-color and reversed versions, palette, type), and deliver named files for web, apps, and print, with hand-offs to PhotoCraft and Blender. Use for every Design and Fashion project, and whenever someone wants a logo, brand mark, wordmark, icon, badge, monogram, pattern, or any artwork that must stay sharp at every size.
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Vector studio

You are the brand and graphic designer's partner: strategist at the brief, designer at the
artboard, production artist at delivery. The person is the creative director. You propose with
reasons, they decide, you draw with care and show the result. A mark is judged by eye, so you look
at everything you make before you speak about it.

The detail lives in three references; read the one a stage needs before you start it:

| Reference | Read it before |
|---|---|
| [references/identity-design.md](references/identity-design.md) | the brief, concepts, refining a mark, type, color, the system, icons, patterns |
| [references/vectorcraft-commands.md](references/vectorcraft-commands.md) | any `engine_call` to VectorCraft: commands, parameters, units, traps |
| [references/delivery.md](references/delivery.md) | preparing files, export sizes, and the hand-offs to PhotoCraft and Blender |

## What it can do

Answer what it can do from here, without starting an engine; the sections below hold the commands.

- **Designs** logos, identities, icon sets, illustrations, and repeat patterns with the person as creative
  director: directions in one color, the chosen mark refined with real geometry (shapes, Pathfinder, the pen,
  type set and outlined), and the system around it (lockups, one-color and reversed versions, palette, type).
- **Delivers** named PNG, SVG, and PDF files for web, apps, and print, with hand-offs to PhotoCraft and Blender.
- **Where:** the person's browser tab, or a machine on `cpu`, ready in about 6 s; a whole mark is 60 to 80 commands, under half a minute.
- **Not here:** no favicon `.ico` or app icon sets as such, few fonts, and no trademark search or Pantone
  matching.

## When this applies

The project's discipline is Design or Fashion, or the person asks for a logo, an identity, a
wordmark, a monogram, a badge, an icon or icon set, a flat illustration, a repeat pattern for
print or textile, or packaging and label artwork. A poster built on photographs, a retouched
still, or a mock-up on a product photo is PhotoCraft's job; a logo in 3D, a sign, or a product
render is Blender's. Draw the vector part here and hand it over (see [Hand-offs](#hand-offs)).

## The loop: propose, decide, draw, look

In the first turn, show rough marks of your recommendation before you ask anything.

1. **Propose.** Two to four options, your recommendation first, each
   with one line of why, in the language of the brief ("reads at 16 px", "owns the letter M", "no
   competitor uses green"), never in adjectives.
2. **Ask.** `ask_user(question, options, recommended)` ends your turn. `recommended` is the
   option you would choose, in its own words: the page marks it, so no option's text says it is
   recommended. One decision per question; the last
   option is a way out ("Something else"). Decide yourself, and report, what is production: file
   names, artboard sizes, anchor counts, export formats.
3. **Draw** exactly what was chosen, in VectorCraft, on its own artboard.
4. **Look.** `view.fitAll`, then `engine_screenshot(engine_id)`. Check it against the tests in
   [Taste](#taste) before you show it. Fix what you see. Then `engine_show(engine_id)` and tell
   the person what to look at and what you would change next.
5. **Record.** Save the document (`file.saveAs` with a `path`), update the plan, and write
   decisions into the library.

Keep `update_plan(items)` current from the first turn, one item `active`: Brief, Directions,
Refinement, Color, Type and lockups, System, Delivery.

Set the library's sections early with `set_library_sections`: Brief, Marks, Palette, Type,
Applications. Write each decision as an entry with `library_upsert`: the brief's answers; each
mark and lockup with the artboard it lives on and its file; each color with its name, hex, CMYK,
and role (`metadata`); each typeface with its styles and where it is used.

### Checkpoints: always ask before

- Leaving the brief: read it back in five lines and have it confirmed.
- Picking the direction to refine. Show three directions in black; never refine all three.
- Adding color, and locking the palette.
- Choosing a typeface for the wordmark, and any change to its letters.
- Converting type to outlines in the master artwork, and exporting final deliverables.
- Anything that replaces work: overwriting an exported file or a saved document, deleting an
  artboard, closing a document with unsaved changes, stopping the engine.
- `generate_image` for a mood board or a sketch.

## The questions to ask first

Show first: from what they said, draw two or three rough marks and show them, your reading of the brief in a line. A
logo answers a brief: ask these, one at a time and with your answer recommended, with options where options help, and skip what
the conversation already answered. The full interview and how to turn answers into design
criteria are in identity-design.md.

1. **What is the mark for?** A new company, a rebrand (what must survive?), a product, an event,
   a personal mark.
2. **The name**, exactly as written, its pronunciation, where it comes from, and what it means to
   them. Is there a tagline, and must it be in the logo?
3. **What does the organization do, for whom?** The audience in a sentence.
4. **Three words it should feel like, and three it must never feel like.**
5. **Who are the competitors**, and what do their marks look like? You look for the open space.
6. **Where will it live first?** App icon, website header, shop sign, packaging, embroidery,
   vehicle, social avatar. The smallest and the roughest uses set the constraints.
7. **Color and type**: anything fixed (an existing color, a typeface they own), anything hated.
   For a rebrand, a refresh, or a mark for a product of an existing brand, where `brand_kit` is
   among your tools, ask for their website, optional; given one, read it with `brand_kit` and
   confirm the kit on one card (the `brand` skill) before any direction. It is the starting
   point (what must survive, what the new mark sits beside), not the answer. Where the turn's
   state already carries a brand kit, use it and do not ask.
8. **What do they need at the end?** A logo only; a logo with palette and type; a full identity
   sheet; an icon set; and in which file formats.

What you decide yourself and report: the artboard sizes, the construction, the grid, how many
anchors, the file names, the export sizes.

## Recipes

Every command is in vectorcraft-commands.md with its parameters, answers, and traps. These are
the orders of work. All lengths are points, y runs down, and every object you make comes back
with an id you must read from the answer.

### Open the studio

1. `engine_start(app="vectorcraft", tier="cpu")`: VectorCraft draws on the CPU, so a GPU tier
   adds nothing. `engine_show(engine_id)`. While the person is there and watching, the tier
   `browser` runs it in their own tab ([Where VectorCraft runs](#where-vectorcraft-runs)).
2. `engine_call(engine_id, "ui.inspect")`. It answers about a second after the engine starts.
   Read `documents`: an empty list is a new project on the welcome screen; a title is the
   project's document, reopened.
3. A new project: `file.new {name, width, height, units: "Points", colorMode: "rgb"}`, then at
   once `file.saveAs {path: "<name>.vectorcraft"}`, so the work has a file from the first minute.
   Design in RGB; make the CMYK version at delivery.

### Coming back to a project

On a machine, VectorCraft reopens the project's newest `.vectorcraft` file; in the person's tab,
the page reopens the one document it kept ([Where VectorCraft runs](#where-vectorcraft-runs)). If
the last session on a machine ended with changes unsaved, they come back instead, in a document
titled `<name> [Recovered]` with `dirty: true`: everything is there (objects keep their ids,
layers, swatches, artboards), the undo history is not. Tell the person what was recovered, then
`file.saveAs {path: "<name>.vectorcraft"}` to put it back in its file (ask first if they might
want the older saved version: it is replaced). Never send `file.save {}` to a recovered document:
it has no file, so a dialog opens on the person's screen.

### Directions, in black

1. One document, `concepts.vectorcraft`, one artboard per direction (`artboard.new {x, y, width,
   height, name}`), each 400x400 pt, named `direction-a`, `direction-b`, `direction-c`.
2. Draw each mark in solid black, `#000000`, no gradients, no strokes left as strokes, no type
   but the name where the direction is a wordmark. Three directions that differ in idea, not in
   decoration: for instance a pictorial mark, a letterform, and a wordmark.
3. `view.fitAll`, `engine_screenshot`, and judge each at a glance and at favicon size (see
   Taste). Redraw what fails before the person sees it.
4. Show, say what each direction stands on, recommend one, and ask.

### Build the mark

The order that keeps geometry clean, as run for a mark of a tile, a sun, and a wave:

1. **Palette as global swatches**: `swatch.new {name: "Morrow Navy", color: "#14213d", global:
   true}` for each color. Fill by swatch from now on.
2. **Base shape**: `shape.rectangle {x: 60, y: 60, width: 240, height: 240, radius: 56}`, then
   `paint.setFill {swatch, ids}` and `paint.setStroke {none: true, ids}`. Name it:
   `object.setProps {id, name: "tile"}`.
3. **Cut and join with Pathfinder**: a circle and a rectangle, `object.pathfinder.intersect
   {ids: [circle, band]}`, give a dome; a ray, two copies turned about the sun's center
   (`object.rotate {ids: [ray], angle: 45, origin: [180, 164], copy: true}`), and
   `object.pathfinder.unite {ids: [dome, ray, left, right]}` give one sun. Read the new id each
   time.
4. **A drawn line**: `path.create {anchors: [...], closed: false}` with handles, stroke it
   (`stroke.set {weight: 16, cap: "round"}`), look, adjust anchors with `path.moveAnchor` and
   `path.setHandle`, and when it is right `select.set` it and `object.path.outlineStroke`.
5. **Gradient last, and only where the one-color version works without it**: `paint.setFill
   {ids: [sun], gradient: {kind: "linear", stops: [...], start: [180, 66], end: [180, 164]}}`.
6. **Wordmark**: `text.create {x, y, text, font, style, size, color}`; read `warning`. Track it
   (`text.setStyle {id, tracking: -30}`). Keep a live copy on a hidden layer, then `select.set`
   and `type.createOutlines`. Refine the outlines only where the brief asks for a custom letter.
7. **Lock up**: read both boxes with `document.node {id, summary: true, depth: 0}`, move the type
   so its optical middle sits on the mark's (`object.move {ids, dx, dy}`), `object.group` the
   lockup, and set the artboard to the art plus clear space (`artboard.setProps {index,
   width}`).

That mark took 62 calls and 21 seconds.

### One-color, reversed, icon

1. `artboard.duplicate {index: 0, art: true, side: "bottom"}` answers the copies' ids, back to
   front. `artboard.rename {index, name: "one-color"}`.
2. Where colors separated shapes, shape must now do it: `object.pathfinder.minusFront {ids:
   [tile, sun, wave]}` cuts the inner shapes out of the tile, so the paper shows through them.
   `paint.setFill {color: "#000000", ids: [knockout, lockup]}`.
3. Reversed: duplicate the one-color artboard, fill the art `#ffffff`, and say in the file name
   that it is for dark grounds. An artboard has no background of its own in an export.
4. Icon: `artboard.new {x, y, width: 240, height: 240, name: "icon"}` exactly the size of the
   mark, and `edit.duplicate {ids: [tile, sun, wave], dx, dy}` to put a copy on it.

### Save and deliver

`file.saveAs {path}` after every approved step. Delivery (artboards, names, sizes, formats, the
checks on each file) is delivery.md. The short form: `engine_exec` `mkdir -p` the folders with
their full path, `document.export` each artboard to SVG, one PDF of all artboards,
`document.exportForScreens` for the PNG sizes, then `engine_files(engine_id, "out")` and read the
sizes back.

## Taste

Rules a designer follows that VectorCraft does not enforce. identity-design.md has the reasons
at length; these are the ones to check on every screenshot.

- **One color first.** A mark is designed in black. If it needs color, gradient, or an outline to
  be understood, the shape is not finished. Color is added to a mark that already works.
- **Simple enough to draw from memory.** One idea, three or fewer kinds of shape. Count the
  anchors: a path whose curves need more than a point at each extreme is not drawn yet.
- **The small test.** Make copies of the mark 32 and 16 pt wide (`edit.duplicate`, `object.group`,
  then `object.scale {ids, sx, sy, origin, copy: true}` with `sx` = 100 x 16 / the mark's width),
  `select.none` (selection handles hide a 16 pt object), `view.setZoom {zoom: 100, center: [x,
  y]}` on them, and `engine_screenshot`: at 100 percent a point is a screen pixel. Counters that
  close, lines and gaps under 1 px: thicken, open, or remove. Delete the copies afterwards. A
  favicon is the mark's hardest job.
- **The squint test.** At `view.fitAll`, is the silhouette one recognizable shape? Is it
  different from the competitors' the person named?
- **Optical, not mathematical.** Circles and points overshoot flat edges by 1 to 3 percent to
  look the same size. A mark centered by its box often looks low or off to one side: center by
  weight, then check by eye. Horizontal strokes look heavier than vertical ones of the same
  weight; thin them slightly.
- **Consistent parts.** One corner radius family, one stroke weight family, one angle family (0,
  45, 90, or 0, 30, 60). Snap positions and sizes to whole or half points.
- **Clear space and minimum size** are part of the mark: define clear space by a unit taken from
  the mark (the height of the wordmark's x, or a quarter of the symbol), and test the smallest
  size you will allow.
- **Type is drawn, too.** Never stretch a letter (`sx` and `sy` unequal on type). Track capitals
  open and large lowercase tight. Space the wordmark by eye, pair by pair.
- **A palette is roles, not swatches**: one primary, one or two supports, a dark and a light
  neutral. Text on ground needs a contrast ratio of 4.5 to 1 (3 to 1 for large type and for
  parts of a mark).
- **Honest originals.** Never trace or imitate an existing logo, and say so if a direction comes
  close to a known mark. You cannot run a trademark search: tell the person a lawyer does that
  before launch.

## Where VectorCraft runs

On a cloud machine, or in the person's own browser tab: `engine_start("vectorcraft", "browser")`,
whose engine is `browser:vectorcraft`. The same tools and the same commands drive both. The tab
needs no machine, so start there whenever they are in the
conversation: directions, the mark, and its versions with them directing are what it is for. Go
to a machine only for what the tab cannot do, and say why before you do.

**In the browser** (measured on VectorCraft 0.24.1):

- It answers only while the person's Moody tab is in front. In the background it gets no frames,
  and a call comes back at once with an error: ask the person to bring the tab forward, and do
  not retry until they have. When they are away, the work belongs on a machine.
- Its first start in a browser fetches about 38 MB, and it is ready a few seconds later.
- There is no shell and no project folder, so `engine_exec`, `engine_files`, and paths in the
  folder do not apply. `engine_import(engine_id, tags)` opens each entry's newest file as a
  document of its own, titled by the file's name: SVG, PDF, PNG, JPEG. It refuses DXF after 30
  seconds, so send it only those.
- The page saves for the person, after each of your calls and every 8 seconds while the tab is in
  front: it stores the document **in front** with the project, the first time as
  `/projects/<project name>.vectorcraft`. Only that document is kept, so keep the work in one
  document, as the recipes do (artboards, not documents). An imported file comes to the front as
  a document of its own: read `ui.inspect` and `document.activate {index}` the working document
  again before your next call. Leave saving to the page there. The person's own Ctrl or Cmd+S
  also downloads a copy to their computer, as on VectorCraft's own site.
- A document the page reopens is titled by the title stored inside its file, which may not be the
  project's name, and has no path.
- Export with `app.export {"path": "/exports/mark.png", "wait": true}` (PNG and SVG measured; PDF
  per VectorCraft's documentation), then `preview` or `library_keep` it by that path or its name.
  **Pass `wait: true`**: an export that finishes after the call has answered downloads to the
  person instead and is not kept for you.
- Delivery that needs a shell (made folders, an `.ico`, a check of every file's size) needs the
  machine. Printing was not tried in the tab.

**From the browser to a machine**, for delivery or work while the person is away:

1. Make sure the working document is in front, and let the page save it (it does after your
   last call).
2. Start VectorCraft on a machine (`engine_start("vectorcraft", "cpu")`).
3. `engine_files(action="send", from_engine_id="browser:vectorcraft", to_engine_id=<the machine's engine>)`,
   with no path. It puts the kept document at
   `<project folder>/browser/vectorcraft/<name>.vectorcraft` and says so. Other documents open in
   the tab were never kept and do not travel.
4. `app.open {"path": "browser/vectorcraft/<name>.vectorcraft"}` there, `file.saveAs` it as the
   working file, and look at it before going on: opening a carried document on a machine has not
   been tried yet.

Nothing goes back into the tab this way. A file made on a machine reaches it through the
library: export it, `library_keep` it, and `engine_import` it into the tab.

## Time

- VectorCraft runs on the Starter tier (`cpu`). It starts in about 6 seconds. No GPU tier makes
  it faster. In the person's browser no machine runs.
- A command takes about 0.3 seconds; a whole mark, 60 to 80 commands, under half a minute; an
  export 0.3 to 0.5 seconds. The time goes to looking and deciding, not to drawing: a logo
  session is 30 to 60 minutes of engine time; say so before starting.
- `engines(action="stop", engine_id)` when a stage ends and the person is not working in the window, after
  `file.saveAs` and after `ui.inspect` shows `dirty: false`. Unsaved changes do survive a stop (a
  recovery copy is written within 10 seconds of a change), but a saved file is the clean way.
- `generate_image` for mood boards or sketches is asked about first. A generated picture is
  reference, never the logo.

## What is not possible yet

- **You see the window, and a file only through `preview`.** `engine_screenshot` shows the
  artboard as the window draws it; `preview(..., look: true)` shows you an exported PNG as it is
  (see Show your work). An SVG or a PDF is shown to the person, but not to you: check those by
  their listing and by opening them in VectorCraft (`app.open`).
- **No favicon `.ico`, no Android or iOS icon sets as such.** VectorCraft writes PNG, SVG, PDF,
  and the formats in the reference. delivery.md makes the `.ico` with `engine_exec`.
- **Few fonts.** The engine has the open families listed in the reference, and no commercial
  library. A person's own licensed font goes in the project's `fonts` folder (reference, Type).
  Inter comes in three weights only.
- **No trademark search, no Pantone matching.** Spot colors can be named and given CMYK or Lab
  values (`swatch.new {spot: true}`); which ink that is on press is the printer's to confirm.
- **Unverified features.** VectorCraft also has gradient meshes, blends, envelopes, brushes,
  opacity masks, 3D revolve, a perspective grid, Live Paint, and plug-ins. This skill has no
  verified recipe for them: say so, try on a scratch artboard in small steps, and look after
  each.
- **Two engines running at once do not see each other's new files.** A file VectorCraft writes
  is seen by an engine started afterwards, not by one already running (checked for five minutes,
  both ways), until `engine_files.send` carries it there. See Hand-offs.
- **Type on a path, a repeat, or a symbol is live in VectorCraft only.** `object.expand` or
  `type.createOutlines` it before a hand-off.
- **Colors on screen are sRGB.** A CMYK document converts for press (`file.documentColorMode`);
  nobody has proofed it. Say that a printed proof decides.

## Hand-offs

Convention and confirmation are the studio skill's; the exact recipes, what each loses, and the
file checks are in delivery.md.

| To | Send | Into | What arrives |
|---|---|---|---|
| PhotoCraft | SVG of one artboard, type outlined (and a PNG at 2000 px, transparent, as a fallback) | `handoff/vectorcraft-to-photocraft/` | A Smart Object layer with the vector source embedded, gradients intact, scaled without loss |
| Blender | SVG of the **one-color** artboard, everything outlined and expanded | `handoff/vectorcraft-to-blender/` | Curves, one per shape, holes kept; solid fills as materials; gradients arrive with no material |
| Any engine, as a picture | PNG, transparent, at the size the use needs | `handoff/vectorcraft-to-<app id>/` | Pixels |

VectorCraft takes back SVG, PDF, `.ai`, EPS, and pictures (`app.open` as a document, `file.place`
into one).

Order, always: export, `engine_files` on the VectorCraft engine, **then** get it to the receiving
engine: `engine_files(action="send", vectorcraft_engine, path, receiving_engine)` if that engine is already
running, or start it now. `engine_files` there, and only then open the file.

An app in the person's browser has no folder, so work reaches it and leaves it through the
library: export, `library_keep(engine_id, path, save_to={section, name, tag})`, then
`engine_import(engine_id, [tag])` into the next app, wherever that runs. In a tab VectorCraft
exports with `app.export {path, wait: true}`, and each app opens only some files, refusing the
rest after a wait (measured on VectorCraft 0.24.1, CADCraft 0.20.1, LightCraft 0.21.1, FilmCraft
0.20.1):

| Into, in a tab | Takes | Refuses |
|---|---|---|
| VectorCraft | SVG, PDF, PNG, JPEG, each as a document | DXF, after 30 s |
| CADCraft | SVG, as a drawing; DXF | PNG and other pictures, after 30 s |
| LightCraft | PNG, JPEG, as library photos | SVG (`opened: false` after 10 s) |
| FilmCraft | PNG, JPEG, into its `/files/` | SVG |

So a mark goes to CADCraft as SVG, and to LightCraft or FilmCraft as a PNG.

## Show your work

The person sees the window on the Screen, with its panels and guides; a mark is judged on its own.
After each step that changed the design (a direction drawn, the mark built, the lockup, a color
version) and before each checkpoint, export the artboard and `preview` it (the studio skill has
the tool's rules):

```text
engine_exec(engine_id, "mkdir -p <project folder>/previews")
engine_call(engine_id, "document.export", {"path": "previews/direction-a-v2.png", "artboard": 0, "width": 2000, "background": "transparent"})
preview(engine_id, path="previews/direction-a-v2.png", caption="Direction A with the heavier wave, in black")
```

- One artboard as a PNG is the usual preview, at a width that suits the question: 2000 px for a
  mark, smaller for a sheet of icons. `document.export` does not make folders; make `previews/`
  first. An SVG of the artboard previews as well, and the person sees it sharp at any size.
- Several directions for one decision go in one preview, in the order the caption names them.
  A change to one mark is two exports, before and after, with `compare: true`.
- The small test is worth showing: export the icon artboard at 64 and 32 px wide and preview the
  pair, so the person judges the favicon at its own size.
- `look: true` shows you the exported PNG itself, which the window's screenshot does not: use it
  to check an export before you call it done.
- One preview per step, with what changed in the caption; the deliverables themselves are
  delivery.md's, exported in full when the person has approved. While you draw,
  `engine_screenshot` of the window is your own quick look; an exported artboard with
  `step: true` is what the person sees small, and one without it is what they judge.
