<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Hand-offs

Work moves between engines as files in `handoff/<from app id>-to-<to app id>/` of the project's
folder. The rule that decides whether a file arrives is the studio skill's: an engine sees the
folder as it was when it started, so export, then either `engine_files(action="send", from_engine_id, path,
to_engine_id)` to a receiver that is already running or start the receiver, and confirm with
`engine_files(receiving_engine_id, "handoff/…")` before anything opens the file. Each route
below says what was run and what was not.

## CADCraft to Blender: a plan becomes walls, a part becomes a solid

The recipes are the `cadcraft` skill's: open that skill and read its `references/handoff.md`.
In short, CADCraft's `export` writes the DXF into `handoff/cadcraft-to-blender/`, and a script
run through the bridge reads it with `ezdxf` (which it installs into Blender's own modules on
first use) and makes one mesh per layer, in meters, at the plan's coordinates, extruding closed
outlines by a height you give per layer.

Run again on Blender 5.2.4 for this skill, as that file gives them:

- **"CADCraft to Blender: the recipe"**: a 4600 by 4000 mm room came in as walls of 4.6 by 4.0
  by 2.7 m, the import itself in 0.14 s. What to do with the walls next is archviz.md.
- **"A flat part to a 3D-print file"**: a 120 by 80 by 3 mm bracket with five holes became 2080
  triangles with no non-manifold edge, 25,659.7 mm³, and an STL of 104 kB. objects.md puts it on
  a backdrop.
- **The wait**: the first of these on each new engine took 42 to 44 s, nearly all of it loading
  `ezdxf` from the workspace; the next took a second.

## Blender to CADCraft: an outline to draw over

A model does not go back into a drawing, but a cut through it does: the closed outlines where a
horizontal plane meets the named objects, as polylines in millimeters, one layer per object.

```python
# Blender back to CADCraft: the footprint of objects, cut at a height, as closed polylines in a DXF in
# millimeters, one layer per object. It needs ezdxf in Blender's modules, which the CADCraft hand-off's import
# script installs. Run without the window:
#   blender -b house.blend --python-exit-code 1 --python scripts/outline_dxf.py -- 1.2 A-WALL "Roof slab"
import json, os, sys
import bpy, bmesh
from mathutils import Vector

mods = bpy.utils.user_resource("SCRIPTS", path="modules", create=True)
if mods not in sys.path:
    sys.path.append(mods)
import ezdxf
from ezdxf import units

arguments = sys.argv[sys.argv.index("--") + 1:]
height, names = float(arguments[0]), arguments[1:]
folder = os.path.join(os.path.dirname(bpy.data.filepath), "handoff", "blender-to-cadcraft")
os.makedirs(folder, exist_ok=True)
doc = ezdxf.new("R2018")
doc.units = units.MM
space, report = doc.modelspace(), {}
for name in names:
    obj = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_object(obj, bpy.context.evaluated_depsgraph_get())
    bmesh.ops.transform(bm, matrix=obj.matrix_world, verts=bm.verts)
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, height)), plane_no=Vector((0, 0, 1)))
    edges = [g for g in cut["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    layer = "B-" + name.upper().replace(" ", "-")
    doc.layers.add(layer)
    loops, left = [], set(edges)
    while left:                                        # walk the cut's edges into closed loops
        edge = left.pop()
        loop, end = [edge.verts[0], edge.verts[1]], edge.verts[1]
        while end != loop[0]:
            step = next((e for e in end.link_edges if e in left), None)
            if step is None:
                break
            left.discard(step)
            end = step.other_vert(end)
            loop.append(end)
        loops.append(loop[:-1] if loop[-1] == loop[0] else loop)
    for loop in loops:
        # A mesh holds single-precision numbers: rounded to a thousandth of a millimeter, 4600 is 4600 again
        space.add_lwpolyline([(round(v.co.x * 1000, 3), round(v.co.y * 1000, 3)) for v in loop], close=True, dxfattribs={"layer": layer})
    report[layer] = {"loops": len(loops), "points": [len(loop) for loop in loops]}
    bm.free()
out = os.path.join(folder, os.path.splitext(os.path.basename(bpy.data.filepath))[0] + "-outline.dxf")
doc.saveas(out)
print("OUTLINE " + json.dumps({"file": os.path.relpath(out, os.path.dirname(bpy.data.filepath)), "bytes": os.path.getsize(out), "cut_at_m": height, "layers": report}))
```

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b house.blend --python-exit-code 1 --python scripts/outline_dxf.py -- 1.2 A-WALL 2>&1 | grep "^OUTLINE\|rror:"
```

It printed `OUTLINE {"file": "handoff/blender-to-cadcraft/house-outline.dxf", "bytes": 16100,
"cut_at_m": 1.2, "layers": {"B-A-WALL": {"loops": 3, "points": [8, 6, 6]}}}`. Carried to a
running CADCraft engine (`engine_files.send`, 2 s) and opened there with `open {"path":
"handoff/blender-to-cadcraft/house-outline-v2.dxf"}`, it was three closed polylines on layer
`B-A-WALL`, in millimeters (`INSUNITS` 4), within 0 to 4600 by 0 to 4000, whose areas (`shapes`)
were 1,180,000, 780,000, and 500,000 mm²: the walls at 1.2 m with the door and both windows open.

- The cut height has to pass through the object: a roof slab at 2.7 m gives no outline at 1.2.
- It needs `ezdxf`, so the CADCraft import has to have run once in this workspace.
- Layers are named `B-` and the object's name. In CADCraft, move the outlines to the drawing's
  own layers or trace over them; nothing of the model's heights, materials, or sills comes along.

## VectorCraft to Blender: a mark given depth

The `vectorcraft` skill's `references/delivery.md` has the recipe ("To Blender: the mark in
3D"): the one-color SVG arrives as curves through `bpy.ops.import_curve.svg`, is scaled to a real
size, extruded, and converted to a mesh. modeling.md has what an SVG import gives. It was not
run again for this skill.

## PhotoCraft to Blender, and the library: pictures as textures

The `photocraft` skill has the export of a flat PNG at a texture's size into
`handoff/photocraft-to-blender/`. In Blender it becomes a material (look.md's `pictured`, at a
size in meters) or a picture on a plane (modeling.md). Pictures from the library arrive the same
way: `engine_import(engine_id, ["@tag"])` copies them to `library/<tag>/`.

## Blender to PhotoCraft: a render to retouch, a picture for a board

Render the approved view in full, in the depth the next step needs, as a job (3 minutes at full
size on `cpu`; `--name` keeps it apart from the 8-bit final). Where the hand-off is known before the
person says yes to the glimpse, make this the one full render and show it as the final.

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; selkies-modal-job start still-png16 -- selkies-modal-blender-tool render "$P/house.blend" --camera "Exterior south-east" --final --format png16 --hide "Scale figure" --name exterior-v1
```

Once `selkies-modal-job wait still-png16 --timeout 240` says it is done, copy it into the
hand-off folder:

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && mkdir -p handoff/blender-to-photocraft && cp renders/exterior-v1-final.png handoff/blender-to-photocraft/exterior-v1.png && ls -l handoff/blender-to-photocraft
```

- **`--format png16`** for retouching and for a board: 1920 by 1080, 16 bits a channel, 7.6 MB.
  In a PhotoCraft engine started afterwards, `app.open {"path":
  "handoff/blender-to-photocraft/exterior-v1.png"}` opened it as a 16-bit RGB document
  (`document.inspect` → `"depth": 16`) that looks as the render does.
- **`--format exr`** (`renders/exterior-v1-final.exr`) keeps the light itself, unexposed: it
  opened as a 32-bit document (`"depth": 32`) that is white on screen, because a sunlit wall
  is 18 times over white until the scene's exposure is applied. Send it only when the person wants to expose and grade it
  there, say which exposure the scene used (-4.96 here), and know that applying it in
  PhotoCraft was not run for this skill.
- A plain `--format png` (8 bits) is for the conversation. For anything that will be pushed in
  an editor, send 16 bits.

## Blender to a generated picture: the render it has to keep

A mood picture, the hour and the life of a place, people and planting on a view: the person asks
for a picture made from a render, and the picture has to keep the design the render shows. The
generation, its prompt, the check, and the side-by-side are the `studio` skill's
`references/generation.md` ("A picture of something being designed"). This is Blender's side,
and it adds no command:

- **Use the renders that exist.** Keep each view the person named, as rendered with its
  materials, as a library entry, since references are tags:
  `library_keep(engine_id, path="renders/house-exterior-south-east-final.png", save_to={"section":
  "Renders", "name": "Exterior south-east, with materials", "tag": "@render-exterior"})`. A new
  render to help the model (a closer view, another angle, a frame without the figure) is shown
  as a glimpse, offered with its `final_render_minutes`, and waits for a yes.
- **Read what the prompt states from the scene, not from memory**, while the engine runs: the
  camera's eye height and lens from the answer of look.md's light and camera script (`cameras`:
  `eye_m`, `lens_mm`); each door and window from the shell script's `PLAN_OPENINGS` and
  `CUT_OPENINGS` (archviz.md: footprint, sill, head), or with its dimensions from
  `scripts/start.py`'s `objects` (`Leaf Door`, `Glass Window north`); the materials by the
  palette's names. With the engine stopped, take them from where they were recorded (the
  decisions saved, the drawing) rather than start it to read them.
- **Generating needs no engine.** Once the renders are kept and the numbers read, stop it as the
  studio skill says, unless the person is still working in it. The side-by-side is a card of the
  two entries; `preview` with `compare: true` only while the engine still runs, after
  `engine_import` brings the picture into its folder.

## Blender to FilmCraft: a clip or frames for a cut

Hand over the full render (a glimpse may be a flipbook at 480 px): the orbit's `--final` job
(archviz.md) leaves `renders/house-orbit-final.mp4` and every frame in `renders/house-orbit-final/`.
Copy the mp4, and frames where they are wanted (here the first 29), into the hand-off folder:

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && mkdir -p handoff/blender-to-filmcraft/house-orbit-v1 && cp renders/house-orbit-final.mp4 handoff/blender-to-filmcraft/house-orbit-v1.mp4 && cp renders/house-orbit-final/frame_00[0-2]*.png handoff/blender-to-filmcraft/house-orbit-v1/ && ls handoff/blender-to-filmcraft/house-orbit-v1 | wc -l && ls -l handoff/blender-to-filmcraft
```

In a FilmCraft engine started afterwards, with full paths:

```text
file.import {"paths": ["<project folder>/handoff/blender-to-filmcraft/house-orbit-v1.mp4"]}
  → {"errors": [], "items": [1]}                         a Movie of 4.0 s (1016064000000 ticks)
file.import {"paths": ["<project folder>/handoff/blender-to-filmcraft/house-orbit-v1/frame_0001.png"], "imageSequence": true}
  → {"errors": [], "imageSequences": [{"frames": 29, "item": 2, "missing": []}], "items": [2]}
```

- **Send the mp4** for a cut: it carries its 24 frames a second.
- **Frames arrive at FilmCraft's own rate, not yours**: the 29 frames came in as an Image
  Sequence 0.968 s long, which is 29.97 a second. Use frames only where each one will be
  graded, and set the rate in FilmCraft (the `filmcraft` skill) before you cut with them.
- Name the first frame of the range; `missing` lists gaps in the numbering.

## Blender to Unreal Engine

The road is in the `unreal` skill. An Unreal engine has its own Blender on its desktop, on the
same project folder, with a Send to Unreal panel (the 3D viewport's sidebar, tab Unreal) that
this engine's Blender does not have. So a model built here travels as its `.blend`, saved in the
project's folder: start the Unreal engine afterwards, open the file in that machine's Blender
(the same bridge: `engine_exec(unreal_id, "selkies-modal-blender 280 < …")`), and send it from
there. Before it leaves:

- Apply scale and join what should be one object (modeling.md); name objects as the level
  should have them.
- Give materials plain values, or bake them (surfaces.md): node textures arrive white.
- A GLB written here (`export_glb.py`, modeling.md) is the same kind of file the panel sends:
  meters and +Y up, which Unreal converts to its centimeters and +Z up, so a 4.6 m wall should
  arrive 460 units long.

Nothing of this route was run for this skill: no Unreal engine was started. The `cadcraft`
skill's hand-off says how far the panel itself was tested. Measure the mesh in the editor before
you say it arrived.

## A model for the conversation and the page

A GLB in the project's folder is shown turning in a card: the `cards` skill's `model`
component, with the file named in the card's `media`. `print_check.py` (objects.md) writes one
for a single object, `export_glb.py` (modeling.md) for a whole scene. The files were written and
read back in Blender; the card itself was not shown in a page for this skill.
