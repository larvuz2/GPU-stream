<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The design builds itself

A short film of the design putting itself together: the person's plan lies on the ground at its
real size, the parts land on it stage by stage in white clay, each stage flashing its own color,
then the real materials spread out from the heart of the design, and the camera comes down from
straight above to the view the person approved, and in through an opening where there is one.
The method is the one blueprint (github.com/Nyxera0x/blueprint, MIT) films its houses with,
written again here for the models the `blender` skill builds. Every script below was run on
Blender 5.2.4, the engines' version, outside the engines, on the test building of the `blender`
skill's `references/archviz.md` (4.6 by 4.0 m, a door, two windows, a flat roof, block trees).

## When to offer it

At the end, once the views and the materials are approved: the film ends on the hero view the
person chose, in the materials they chose. It suits a presentation's opening, a post, or a
client who wants to see how it goes together. It is never a step the work waits on: offer it in
a line with its minutes and credits.

## What makes it work

These are blueprint's rules, each kept by the script or by you:

- **Open on what they gave.** The first frame is their plan or sketch, seen straight down, north
  up as they drew it, at its real size, so the house lands on their own drawing
  ([plan-pictures.md](plan-pictures.md) measures it). With no picture it opens on the empty site.
- **The camera comes down with the lens shortening**, so the plan keeps its size in the frame
  while the perspective opens, and it turns round to the side the hero view looks from.
- **Parts land by system, in clay, each system its color**: floor, walls, openings, furniture,
  roof, site. Clay first keeps the eye on how it goes together; the color says which system
  is landing.
- **One event makes it real**: the materials arrive as a wave from the heart of the design.
  Then a slow hold, and the move in through an opening if there is one.
- **End on a framing they approved**: the hero view, or an interior camera they chose.
- **A length that is not round**: 18 to 25 seconds, each design its own.
- **The camera never faces a blank wall at close range.** Coming in through an opening, it looks
  through to the room's view, then settles on the room's own framing. Nothing stops a camera
  from passing through a wall: keep every waypoint in the open, and leave a door leaf out of the
  film (`LEAVE_OUT`) to come in through the doorway.
- **Check frames, not code.** A contact sheet of one frame a second, small, before the long
  render.
- **Sound on the film's own clock**: a sound at each landing, by its material, and the music's
  swell on the reveal.

## The order of the work

1. **What it needs.** `house.blend` saved with its materials, its daylight, and the approved
   hero camera; `scripts/render.py` from the `blender` skill (`references/rendering.md`), whose
   `--step` makes the contact sheet. Their plan picture, if there is one, in the project's
   `library/` (`engine_import`) and measured (`plan-pictures.md`).
2. **Make the film's file.** Write `scripts/build_film.py` (below) once, set its numbers at the
   top, and run it without the window, from the project's folder:

   ```bash
   cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b house.blend --python-exit-code 1 --python scripts/build_film.py 2>&1 | grep "^FILM\|rror:"
   ```

   On the test building it took 1.8 s and answered `{"file": "house-film.blend", "frames": 469,
   "fps": 24, "parts": {"walls": 268, "openings": 11, "floor": 121, "roof": 25, "site": 6},
   "pieces_cut": {"A-WALL": 268, "Slab": 16, "Roof slab": 25, "Floor finish": 104}, "unplaced":
   [], …}`. `unplaced` names every visible object no stage takes: give each a stage before going
   on, or it stands there from the first frame.
3. **The contact sheet**, then look at it and show it:

   ```bash
   cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b house-film.blend --python-exit-code 1 --python scripts/render.py -- --camera Build --frames 1 469 --step 24 --out previews/build-sheet/frame --percent 25 --samples 16 2>&1 | grep "^RENDER" && ffmpeg -y -loglevel error -pattern_type glob -i 'previews/build-sheet/frame_*.png' -vf "scale=320:-1,tile=5x4" -frames:v 1 previews/build-sheet.png
   ```

   Twenty frames at 480 by 270 took 46 s on a four-core machine. Keep the sheet in the library
   (`library_keep`) to look at it, then `preview` it with what happens when. Fix what reads
   wrong in the numbers at the top and run step 2 again: it starts from `house.blend` each time.
4. **The sound.** `generate_audio` makes a few takes of a short sound for each stage, named for
   the material (a dull stone knock, a hollow wood tap, a glass tick, a thin metal tink, a soft
   thud of earth), one swell for the reveal, and, where wanted, a music track; each costs cents.
   Bring them to the engine (`engine_import`), set their paths in `scripts/film_sound.py`
   (below), and run it: `blender -b --factory-startup --python-exit-code 1 --python
   scripts/film_sound.py 2>&1 | grep "^SOUND\|rror:"`.
5. **The frames, as a job**, on a GPU tier: `render.py -- --camera Build --frames 1 469 --percent
   50 --samples 32 --device OPTIX`, as the `blender` skill starts any long render. Quote it
   first from one frame rendered alone (`--frame 300`) on the engine you have: the whole film is
   that time 469 times over. A job that stops renders only the frames still missing.
6. **Join them** and show the film with a `version` ("Build film v1"):

   ```bash
   cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && ffmpeg -y -loglevel error -framerate 24 -i previews/build/frame_%04d.png -i film/sound.wav -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -shortest -movflags +faststart previews/build.mp4 && ls -l previews/build.mp4
   ```

   The test's 469 frames and its sound became an mp4 of 19.54 s, H.264 and AAC.

## The film's file: `scripts/build_film.py`

```python
# The design builds itself: a copy of the model whose parts land stage by stage in clay, each stage flashing its
# own color, on the person's plan lying at real size on the ground; then the real materials spread out from the
# heart of the design as a wave, and the camera comes down from straight above to the hero view, and inside where
# waypoints say so. Run it without the window on the saved model:
#   blender -b house.blend --python-exit-code 1 --python scripts/build_film.py
# It never changes house.blend: it saves house-film.blend beside it, with a camera named Build keyed over the whole
# film, and film/timeline.json with every landing and event, which the sound is laid on.
import bpy, bmesh, json, math, os, random
from mathutils import Matrix, Vector

P = os.path.dirname(bpy.data.filepath)
scene = bpy.context.scene
random.seed(7)

SAVE_AS = "house-film.blend"
FPS, SECONDS = 24, 19.5               # a length that is not round: 18 to 25 s reads as made for this design
STAGES = [  # the order they land in: name, collections or object-name prefixes it takes, its flash color, its window (s)
    ("floor", ["Floors"], (1.0, 0.82, 0.18), (1.4, 3.4)),
    ("walls", ["plan", "room", "Walls", "A-WALL"], (0.25, 0.85, 0.5), (2.8, 6.6)),
    ("openings", ["Openings"], (1.0, 0.36, 0.55), (6.0, 8.0)),
    ("furniture", ["A-FURN", "Furniture"], (0.62, 0.42, 1.0), (7.2, 8.6)),
    ("roof", ["Roof"], (0.2, 0.5, 1.0), (7.8, 9.8)),
    ("site", ["Site", "Entourage"], (0.35, 0.9, 0.3), (9.4, 11.0)),
]
STAY = ["Ground", "Cutter"]           # never land: name prefixes
GROW = ["Tree", "Scale figure"]       # grow up from where they stand instead of landing
CUT = {  # what lands in pieces, by object name: the piece's size in meters (x, y, z); z None cuts a slab into tiles
    "A-WALL": (0.6, 0.6, 0.3), "Slab": (1.2, 1.2, None), "Roof slab": (1.2, 1.2, None), "Floor finish": (1.2, 0.14, None),
}
PICTURE = None  # the plan under the build: {"path": "library/plan/01-plan.png", "px": (x0, x1), "x_m": (a, b), "py": (y0, y1), "y_m": (c, d)}
CLAY = (0.78, 0.77, 0.74)
FLASH = 1.5                           # how bright a landing flashes, in the picture's own terms: kept whatever the exposure
FOCUS = None                          # where the materials start from, (x, y, z); None: the middle of the design
T_REVEAL, REVEAL_SECONDS = 12.0, 3.2  # the wave leaves FOCUS, and reaches the horizon this much later
HERO = "Exterior south-east"          # the camera the build ends on; its framing is the one the person approved
TOP = {"hold": 0.8, "down": 3.6, "fill": 1.0}   # straight above, north up as drawn and still, then a spiral down by this time
T_HERO = 9.0                          # near the hero view as the last parts land, then a slow drift into its framing
PULL = 1.12                           # how much farther out than the hero view that drift starts
INSIDE = []  # after the reveal, in through an opening: [(seconds, (x, y, z) eye, (x, y, z) looked at, lens mm)], and
             # last (seconds, "a camera's name") to end on that camera's own framing; the move leaves the hero 2 s before the first
LEAVE_OUT = []                        # objects the film leaves out, by name: "Leaf Door", for a way in through the doorway


def F(t):
    return 1 + round(t * FPS)


def smoother(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def stage_of(obj):
    names = [obj.name] + [c.name for c in obj.users_collection]
    for name, takes, color, window in STAGES:
        if any(n == t or n.startswith(t) for n in names for t in takes):
            return name
    return None


# ---------------------------------------------------------------- the parts
def world_mesh(obj):
    """The object as it renders (modifiers applied: a boolean's cuts, a bevel), in world coordinates."""
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh.transform(obj.matrix_world)
    return mesh


def cut(obj, size):
    """Pieces of a solid on a grid of `size`, every other course offset by half a piece like laid blocks. Each cut is
    capped as it is made, so every piece is closed; a cap is filled with triangles, which leave its holes open where
    an outline fill would close a window over. The grid stands 13.7 mm off the solid's corner: a design's sizes
    are round numbers, and a cut that falls exactly on a face (a door's jamb) leaves that face hanging in two pieces.
    A sliver thinner than 2 cm joins its nearest piece. Returns the new objects, in world coordinates like the source."""
    sx, sy, sz = size
    source = bmesh.new()
    mesh = world_mesh(obj)
    source.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)
    lo = Vector([min(v.co[i] for v in source.verts) for i in range(3)]) - Vector((0.0137, 0.0137, 0.0137))
    hi = Vector([max(v.co[i] for v in source.verts) for i in range(3)]) + Vector((0.0137, 0.0137, 0.0137))
    courses = [(lo.z, hi.z)] if sz is None else [(lo.z + k * sz, min(hi.z, lo.z + (k + 1) * sz)) for k in range(math.ceil((hi.z - lo.z) / sz))]
    shapes = []
    for k, (z0, z1) in enumerate(courses):
        shift = 0.5 if (sz is not None and k % 2) else 0.0
        xs = [lo.x + (i - shift) * sx for i in range(math.ceil((hi.x - lo.x) / sx) + 2)]
        ys = [lo.y + (j - shift) * sy for j in range(math.ceil((hi.y - lo.y) / sy) + 2)]
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                bm = source.copy()
                for co, no in (((x1, 0, 0), (1, 0, 0)), ((x0, 0, 0), (-1, 0, 0)), ((0, y1, 0), (0, 1, 0)),
                               ((0, y0, 0), (0, -1, 0)), ((0, 0, z1), (0, 0, 1)), ((0, 0, z0), (0, 0, -1))):
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
                    open_edges = [e for e in bm.edges if e.is_boundary]
                    if open_edges:                 # a triangle fill keeps a cut's holes open: a window in a wall cut lengthwise
                        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=open_edges, normal=no)
                if bm.faces:
                    shapes.append((bm, k))
                else:
                    bm.free()

    def extent(bm):
        return [max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)]

    def middle(bm):
        return sum((v.co for v in bm.verts), Vector()) / len(bm.verts)

    thin = [min(extent(bm)) < 0.02 for bm, _ in shapes]
    whole = [shape for shape, sliver in zip(shapes, thin) if not sliver]
    for (bm, k), sliver in zip(shapes, thin):
        if sliver and whole:                   # into the nearest whole piece, as a second shell of it
            near = min(whole, key=lambda w: (middle(w[0]) - middle(bm)).length)[0]
            mesh = bpy.data.meshes.new("sliver")
            bm.to_mesh(mesh)
            near.from_mesh(mesh)
            bpy.data.meshes.remove(mesh)
            bm.free()
    whole = whole or shapes
    pieces = []
    for bm, k in whole:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        piece = bpy.data.meshes.new(f"{obj.name} {len(pieces) + 1}")
        bm.to_mesh(piece)
        bm.free()
        for slot in obj.material_slots:
            piece.materials.append(slot.material)
        part = bpy.data.objects.new(piece.name, piece)
        for coll in obj.users_collection:
            coll.objects.link(part)
        part["course"] = k
        pieces.append(part)
    source.free()
    bpy.data.objects.remove(obj, do_unlink=True)
    return pieces


def settle(obj):
    """Bake the modifiers into the mesh, and put the origin at the middle of the part so it turns about itself. A
    live boolean keeps cutting where its cutter stands, so a part flying with one would carry the cut sliding over
    it. The shift is kept as the object's `rest`, which the materials add back to their coordinates (wrap), so the
    texture stays where it was."""
    if obj.modifiers:
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        obj.modifiers.clear()
        obj.data = mesh
    elif obj.data.users > 1:
        obj.data = obj.data.copy()
    corners = [Vector(c) for c in obj.bound_box]
    middle = sum(corners, Vector()) / 8
    obj.data.transform(Matrix.Translation(-middle))
    obj.location = obj.matrix_world @ middle
    obj["rest"] = tuple(middle)


for name, size in CUT.items():
    if bpy.data.objects.get(name) is not None:
        cut(bpy.data.objects[name], size)

for name in LEAVE_OUT:
    if bpy.data.objects.get(name) is not None:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
parts, grown, unplaced = {}, [], []
for obj in scene.objects:
    if obj.type != "MESH" or obj.hide_render or any(obj.name.startswith(p) for p in STAY):
        continue
    stage = stage_of(obj)
    if stage is None:
        unplaced.append(obj.name)
        continue
    if any(obj.name.startswith(p) for p in GROW):
        grown.append((obj, stage))
    else:
        settle(obj)
        parts.setdefault(stage, []).append(obj)

everything = [o for objs in parts.values() for o in objs] + [o for o, _ in grown]
lo = Vector([min((o.matrix_world @ Vector(c))[i] for o in everything for c in o.bound_box) for i in range(3)])
hi = Vector([max((o.matrix_world @ Vector(c))[i] for o in everything for c in o.bound_box) for i in range(3)])
house = [o for s, objs in parts.items() if s != "site" for o in objs]
h_lo = Vector([min((o.matrix_world @ Vector(c))[i] for o in house for c in o.bound_box) for i in range(3)])
h_hi = Vector([max((o.matrix_world @ Vector(c))[i] for o in house for c in o.bound_box) for i in range(3)])
center = (h_lo + h_hi) / 2
focus = Vector(FOCUS) if FOCUS else Vector((center.x, center.y, h_lo.z + 1.0))
ground = bpy.data.objects.get("Ground")
ground_z = max((ground.matrix_world @ Vector(c)).z for c in ground.bound_box) if ground else h_lo.z

# ---------------------------------------------------------------- the plan, at its real size, on the ground
picture = None
if PICTURE:
    image = bpy.data.images.load(os.path.join(P, PICTURE["path"]), check_existing=True)
    (px0, px1), (ax, bx), (py0, py1), (ay, by) = PICTURE["px"], PICTURE["x_m"], PICTURE["py"], PICTURE["y_m"]
    width, height = image.size

    def to_m(px, py):
        """A pixel of the picture (x right, y down) to meters on the plan: two known spans fix each axis on its own,
        because a sketch is rarely drawn to one scale both ways."""
        return ax + (px - px0) * (bx - ax) / (px1 - px0), ay + (py - py0) * (by - ay) / (py1 - py0)

    corners = [to_m(0, height), to_m(width, height), to_m(width, 0), to_m(0, 0)]
    mesh = bpy.data.meshes.new("Plan picture")
    mesh.from_pydata([(x, y, ground_z + 0.003) for x, y in corners], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, coords in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = coords
    sheet = bpy.data.materials.new("Plan picture")
    tree = sheet.node_tree
    bsdf = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    texture = tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    tree.links.new(texture.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    mesh.materials.append(sheet)
    picture = bpy.data.objects.new("Plan picture", mesh)
    scene.collection.objects.link(picture)
    picture.visible_shadow = False

# ---------------------------------------------------------------- the wave: one group every material reads
group = bpy.data.node_groups.get("Build reveal") or bpy.data.node_groups.new("Build reveal", "ShaderNodeTree")
group.nodes.clear()
group.interface.clear()
group.interface.new_socket("Real", in_out="OUTPUT", socket_type="NodeSocketFloat")
group.interface.new_socket("Front", in_out="OUTPUT", socket_type="NodeSocketFloat")
n, l = group.nodes, group.links
position, radius, outputs = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeValue"), n.new("NodeGroupOutput")
radius.name = radius.label = "Radius"
origin = n.new("ShaderNodeCombineXYZ")
for i, value in enumerate(focus):
    origin.inputs[i].default_value = value
distance = n.new("ShaderNodeVectorMath")
distance.operation = "DISTANCE"
l.new(position.outputs["Position"], distance.inputs[0])
l.new(origin.outputs[0], distance.inputs[1])
ahead = n.new("ShaderNodeMath")                # how far inside the front a point is, in meters
ahead.operation = "SUBTRACT"
l.new(radius.outputs[0], ahead.inputs[0])
l.new(distance.outputs["Value"], ahead.inputs[1])
real = n.new("ShaderNodeMapRange")             # 0 outside, 1 a meter inside the front
real.inputs["From Min"].default_value, real.inputs["From Max"].default_value = -0.2, 1.0
l.new(ahead.outputs[0], real.inputs["Value"])
front = n.new("ShaderNodeMapRange")            # a warm line where the front passes
front.interpolation_type = "SMOOTHERSTEP"
front.inputs["From Min"].default_value, front.inputs["From Max"].default_value = 0.6, 0.0
absolute = n.new("ShaderNodeMath")
absolute.operation = "ABSOLUTE"
l.new(ahead.outputs[0], absolute.inputs[0])
l.new(absolute.outputs[0], front.inputs["Value"])
l.new(real.outputs["Result"], outputs.inputs["Real"])
l.new(front.outputs["Result"], outputs.inputs["Front"])
reach = max((Vector(c) - focus).length for c in ((lo.x, lo.y, lo.z), (hi.x, hi.y, hi.z), (lo.x, hi.y, lo.z), (hi.x, lo.y, lo.z)))
horizon = 400.0                                # the ground runs 300 m out: the wave keeps going until it is all real
for frame in range(F(T_REVEAL) - 1, F(T_REVEAL + REVEAL_SECONDS) + 1):
    u = max(0.0, (frame - F(T_REVEAL)) / (F(T_REVEAL + REVEAL_SECONDS) - F(T_REVEAL)))
    # out of the middle slowly, past the design in the first two thirds, then fast to the horizon
    radius.outputs[0].default_value = -1.0 if frame < F(T_REVEAL) else 0.3 + reach * smoother(u / 0.66) + horizon * u ** 4
    radius.outputs[0].keyframe_insert("default_value", frame=frame)


def wrap(mat):
    """Clay outside the wave and the material inside it. The clay glows with the part's `tint` while its `flash`
    is up, glass is nothing until the wave reaches it, and object coordinates gain the part's `rest`."""
    tree = mat.node_tree
    out = next((o for o in tree.nodes if o.bl_idname == "ShaderNodeOutputMaterial" and o.is_active_output), None)
    if out is None or not out.inputs["Surface"].links:
        return False
    for coord in [c for c in tree.nodes if c.bl_idname == "ShaderNodeTexCoord"]:
        for link in list(coord.outputs["Object"].links):
            rest, add = tree.nodes.new("ShaderNodeAttribute"), tree.nodes.new("ShaderNodeVectorMath")
            rest.attribute_type, rest.attribute_name, add.operation = "OBJECT", "rest", "ADD"
            tree.links.new(coord.outputs["Object"], add.inputs[0])
            tree.links.new(rest.outputs["Vector"], add.inputs[1])
            tree.links.new(add.outputs["Vector"], link.to_socket)
    surface = out.inputs["Surface"].links[0].from_socket
    reveal = tree.nodes.new("ShaderNodeGroup")
    reveal.node_tree = group
    bsdf = next((b for b in tree.nodes if b.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf is not None and bsdf.inputs["Transmission Weight"].default_value > 0.5:
        clay = tree.nodes.new("ShaderNodeBsdfTransparent")
    else:
        clay = tree.nodes.new("ShaderNodeBsdfPrincipled")
        clay.inputs["Base Color"].default_value, clay.inputs["Roughness"].default_value = (*CLAY, 1.0), 0.6
        tint, flash = tree.nodes.new("ShaderNodeAttribute"), tree.nodes.new("ShaderNodeAttribute")
        for node, name in ((tint, "tint"), (flash, "flash")):
            node.attribute_type, node.attribute_name = "OBJECT", name
        glow = tree.nodes.new("ShaderNodeMath")
        glow.operation, glow.inputs[1].default_value = "MULTIPLY", bright * 2.0
        tree.links.new(flash.outputs["Fac"], glow.inputs[0])
        tree.links.new(tint.outputs["Color"], clay.inputs["Emission Color"])
        tree.links.new(glow.outputs[0], clay.inputs["Emission Strength"])
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(reveal.outputs["Real"], mix.inputs[0])
    tree.links.new(clay.outputs[0], mix.inputs[1])
    tree.links.new(surface, mix.inputs[2])
    line, add = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeAddShader")
    line.inputs["Color"].default_value = (1.0, 0.62, 0.3, 1.0)
    strength = tree.nodes.new("ShaderNodeMath")
    strength.operation, strength.inputs[1].default_value = "MULTIPLY", bright
    tree.links.new(reveal.outputs["Front"], strength.inputs[0])
    tree.links.new(strength.outputs[0], line.inputs["Strength"])
    tree.links.new(mix.outputs[0], add.inputs[0])
    tree.links.new(line.outputs[0], add.inputs[1])
    tree.links.new(add.outputs[0], out.inputs["Surface"])
    return True


bright = FLASH * 2.0 ** -scene.view_settings.exposure   # daylight is exposed about 5 stops down: so is any glow
wrapped = []
for mat in {s.material for o in everything + ([ground] if ground else []) for s in o.material_slots if s.material}:
    if wrap(mat):
        wrapped.append(mat.name)
if picture is not None:                        # the plan is there until the wave passes over it
    tree = picture.active_material.node_tree
    out = next(o for o in tree.nodes if o.bl_idname == "ShaderNodeOutputMaterial")
    surface = out.inputs["Surface"].links[0].from_socket
    reveal, gone, mix = tree.nodes.new("ShaderNodeGroup"), tree.nodes.new("ShaderNodeBsdfTransparent"), tree.nodes.new("ShaderNodeMixShader")
    reveal.node_tree = group
    tree.links.new(reveal.outputs["Real"], mix.inputs[0])
    tree.links.new(surface, mix.inputs[1])
    tree.links.new(gone.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs["Surface"])

# ---------------------------------------------------------------- the landings
scene.render.fps, scene.frame_start, scene.frame_end = FPS, 1, F(SECONDS)
scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.5
colors = {name: color for name, takes, color, window in STAGES}
windows = {name: window for name, takes, color, window in STAGES}
landings = []


def order(stage, obj):
    """Who lands first in a stage: from the bottom up, and round the design within a course."""
    at = obj.matrix_world.translation
    turn = math.atan2(at.y - center.y, at.x - center.x)
    return at.z * 2.0 + (turn + math.pi) * 0.25 + random.uniform(-0.2, 0.2)


def ease(obj, path, how):
    """Every key on these channels eases as named: BACK overshoots and settles, as a part that lands."""
    for fcurve in obj.animation_data.action.layers[0].strips[0].channelbag(obj.animation_data.action_slot).fcurves:
        if fcurve.data_path in path:
            for key in fcurve.keyframe_points:
                key.interpolation, key.easing = how
                if how[0] == "BACK":
                    key.back = 1.2


def flash(obj, t):
    obj["flash"] = 0.0
    obj.keyframe_insert('["flash"]', frame=max(1, F(t - 0.3)))
    obj["flash"] = 1.0
    obj.keyframe_insert('["flash"]', frame=F(t))
    obj["flash"] = 0.0
    obj.keyframe_insert('["flash"]', frame=F(t + 0.7))


for stage, objs in parts.items():
    first, last = windows[stage]
    objs.sort(key=lambda o: order(stage, o))
    for i, obj in enumerate(objs):
        obj["tint"] = colors[stage]
        launch = first + (last - first) * i / max(1, len(objs) - 1)
        land = launch + (0.45 if max(obj.dimensions) < 0.4 else 0.7)
        rest_at, rest_turn = obj.location.copy(), obj.rotation_euler.copy()
        if stage in ("walls", "openings"):    # from outside, toward the middle
            out = Vector((rest_at.x - center.x, rest_at.y - center.y, 0.0))
            offset = (out.normalized() if out.length > 0.1 else Vector((1, 0, 0))) * random.uniform(4, 8) + Vector((0, 0, random.uniform(2, 4)))
        elif stage == "floor":                # up from below the plan
            offset = Vector((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), -2.5))
        else:                                 # down from above
            offset = Vector((random.uniform(-1.5, 1.5), random.uniform(-1.5, 1.5), random.uniform(6, 10)))
        obj.scale = (0.0, 0.0, 0.0)
        obj.keyframe_insert("scale", frame=max(1, F(launch) - 1))
        obj.location, obj.rotation_euler = rest_at + offset, (rest_turn.x + random.uniform(-0.6, 0.6), rest_turn.y + random.uniform(-0.6, 0.6), rest_turn.z + random.uniform(-0.6, 0.6))
        obj.scale = (0.4, 0.4, 0.4)
        for path in ("location", "rotation_euler", "scale"):
            obj.keyframe_insert(path, frame=F(launch))
        obj.location, obj.rotation_euler, obj.scale = rest_at, rest_turn, (1.0, 1.0, 1.0)
        for path in ("location", "rotation_euler", "scale"):
            obj.keyframe_insert(path, frame=F(land))
        ease(obj, ("location", "rotation_euler"), ("BACK", "EASE_OUT"))
        flash(obj, land)
        landings.append({"t": round((F(land) - 1) / FPS, 3), "stage": stage, "name": obj.name, "size": round(max(obj.dimensions), 2)})
for i, (obj, stage) in enumerate(grown):
    first, last = windows[stage]
    start = first + (last - first) * (i + 0.5) / len(grown)
    obj["tint"] = colors[stage]
    final = obj.scale.copy()
    obj.scale = (0.0, 0.0, 0.0)
    obj.keyframe_insert("scale", frame=max(1, F(start) - 1))
    obj.keyframe_insert("scale", frame=F(start))
    obj.scale = final
    obj.keyframe_insert("scale", frame=F(start + 1.0))
    ease(obj, ("scale",), ("BACK", "EASE_OUT"))
    flash(obj, start + 1.0)
    landings.append({"t": round((F(start + 1.0) - 1) / FPS, 3), "stage": stage, "name": obj.name, "size": round(max(obj.dimensions), 2)})

# ---------------------------------------------------------------- the camera
hero = bpy.data.objects[HERO]
old = bpy.data.objects.get("Build")
if old is not None:
    bpy.data.objects.remove(old, do_unlink=True)
build = bpy.data.objects.new("Build", bpy.data.cameras.new("Build"))
(hero.users_collection[0] if hero.users_collection else scene.collection).objects.link(build)
build.data.sensor_width, build.data.clip_start, build.data.clip_end = hero.data.sensor_width, 0.05, 2000.0
build.rotation_mode = "QUATERNION"
forward = hero.matrix_world.to_quaternion() @ Vector((0, 0, -1))
hero_at = hero.matrix_world.translation.copy()
aim = hero_at + forward * max(1.0, (center - hero_at).dot(forward))   # the point of the hero's axis nearest the design
toward = Vector((aim.x - hero_at.x, aim.y - hero_at.y, 0.0)).normalized()  # across the frame's top, seen from above
# The frame's short side holds the design's diagonal, so it stays in frame whichever way the spiral turns it
extent = (h_hi.to_2d() - h_lo.to_2d()).length / TOP["fill"] * max(1.0, scene.render.resolution_x / scene.render.resolution_y)
spiral = math.atan2(-toward.x, toward.y)        # from north up, as the plan is drawn, round to the hero's side
high = 12.0 * extent                                # far above, on a long lens: the plan as flat as a drawing
low = 2.2 * extent


def pose(eye, target, up, lens, shift=0.0):
    look = (target - eye).normalized()
    right = look.cross(up).normalized()
    return eye, Matrix((right, right.cross(look), -look)).transposed().to_quaternion(), lens, shift


def waypoint(w):
    """A waypoint as (seconds, eye, looked at, lens); one that names a camera takes that camera's place and framing."""
    if len(w) == 2:
        cam = bpy.data.objects[w[1]]
        eye = cam.matrix_world.translation.copy()
        return w[0], eye, eye + cam.matrix_world.to_quaternion() @ Vector((0, 0, -3.0)), cam.data.lens
    return w


def at(t):
    """Where the camera is at a time: straight above and still, then down in a spiral with the lens shortening so the
    plan keeps its size while the perspective opens, then over to the hero view, then through INSIDE."""
    lens_top = hero.data.sensor_width * high / extent
    if t <= TOP["down"]:
        u = smoother((t - TOP["hold"]) / (TOP["down"] - TOP["hold"]))
        height = math.exp(math.log(high) + (math.log(low) - math.log(high)) * u)
        up = Matrix.Rotation(-spiral * (1 - u), 3, "Z") @ toward
        return pose(Vector((center.x, center.y, center.z + height)), center, up, lens_top * height / high)
    last = INSIDE[0][0] - 2.0 if INSIDE else SECONDS
    if t > T_HERO and t <= last:              # the drift: from PULL times as far, into the hero's own framing
        u = smoother((t - T_HERO) / (last - T_HERO))
        return pose((center + (hero_at - center) * PULL).lerp(hero_at, u), aim, Vector((0, 0, 1)), hero.data.lens, hero.data.shift_y)
    if t <= T_HERO:
        u = smoother((t - TOP["down"]) / (T_HERO - TOP["down"]))
        start, end = Vector((0, 0, low)), (hero_at - center) * PULL
        a0, a1 = math.atan2(-end.x, -end.y), math.atan2(-end.x, -end.y)
        e0, e1 = math.pi / 2, math.asin(max(-1.0, min(1.0, end.z / end.length)))
        d = math.exp(math.log(start.length) + (math.log(end.length) - math.log(start.length)) * u)
        e = e0 + (e1 - e0) * u
        eye = center + Vector((-math.sin(a0) * math.cos(e), -math.cos(a0) * math.cos(e), math.sin(e))) * d
        target = center.lerp(aim, u)
        up = toward.lerp(Vector((0, 0, 1)), u).normalized()
        lens = math.exp(math.log(lens_top * low / high) + (math.log(hero.data.lens) - math.log(lens_top * low / high)) * u)
        return pose(eye, target, up, lens, hero.data.shift_y * u)
    keys = [(INSIDE[0][0] - 2.0, hero_at, aim, hero.data.lens)] + [waypoint(w) for w in INSIDE]
    steps = list(zip(keys, keys[1:]))
    (t0, e0, a0, l0), (t1, e1, a1, l1) = next((step for step in steps if t <= step[1][0]), steps[-1])
    u = smoother((t - t0) / (t1 - t0))
    shift = hero.data.shift_y * (1 - smoother((t - keys[0][0]) / 2.0))
    return pose(Vector(e0).lerp(Vector(e1), u), Vector(a0).lerp(Vector(a1), u), Vector((0, 0, 1)), l0 + (l1 - l0) * u, shift)


previous = None
for frame in range(1, F(SECONDS) + 1):
    eye, turn, lens, shift = at((frame - 1) / FPS)
    if previous is not None and turn.dot(previous) < 0:   # the same turn, kept on the near side, so blur stays smooth
        turn.negate()
    previous = turn
    build.location, build.rotation_quaternion, build.data.lens, build.data.shift_y = eye, turn, lens, shift
    build.keyframe_insert("location", frame=frame)
    build.keyframe_insert("rotation_quaternion", frame=frame)
    build.data.keyframe_insert("lens", frame=frame)
    build.data.keyframe_insert("shift_y", frame=frame)
scene.camera = build

events = [{"t": 0.0, "what": "open"}, {"t": T_REVEAL, "what": "reveal"}] + ([{"t": INSIDE[0][0] - 2.0, "what": "inside"}] if INSIDE else [])
counts = {stage: len(objs) for stage, objs in parts.items()}
for _, stage in grown:
    counts[stage] = counts.get(stage, 0) + 1
os.makedirs(os.path.join(P, "film"), exist_ok=True)
timeline = {"fps": FPS, "frames": F(SECONDS), "seconds": SECONDS, "camera": "Build", "hero": HERO,
            "stages": {name: {"color": color, "window": window, "parts": counts.get(name, 0)} for name, takes, color, window in STAGES},
            "events": events, "landings": sorted(landings, key=lambda e: e["t"])}
with open(os.path.join(P, "film", "timeline.json"), "w") as f:
    json.dump(timeline, f, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(P, SAVE_AS))
print("FILM " + json.dumps({"file": SAVE_AS, "frames": F(SECONDS), "fps": FPS, "parts": counts, "pieces_cut": {k: sum(1 for o in everything if o.name.startswith(k + " ")) for k in CUT},
                            "unplaced": unplaced, "materials_wrapped": sorted(wrapped), "plan_picture": picture is not None,
                            "camera_at": {str(t): [round(c, 2) for c in at(t)[0]] for t in (0.0, TOP["down"], T_HERO)}, "timeline": "film/timeline.json"}))
```

The numbers at the top are the film; set them for each design:

| Number | What it sets |
|---|---|
| `STAGES` | Which objects land in which stage, by collection or name, its flash color, and its window in seconds. The defaults take what the `blender` skill's scripts make: `Floors`, the walls of `plan` or `room` (a DXF import) and `Walls`, `Openings`, `A-FURN`, `Roof`, `Site` and `Entourage` |
| `CUT` | What lands in pieces, and their size: the walls in blocks of 0.6 m by 0.3 m courses, slabs in 1.2 m tiles, the floor in boards of 1.2 by 0.14 m |
| `GROW` | What grows up where it stands instead of landing: trees and figures |
| `PICTURE` | The plan picture and two spans of it in meters, each axis its own, as `plan-pictures.md` measured them |
| `FOCUS`, `T_REVEAL`, `REVEAL_SECONDS` | Where the materials start from (the middle of the design when left out), when, and how long they take to reach the horizon |
| `HERO`, `T_HERO`, `PULL` | The approved camera the build arrives near, when, and how far out its slow drift into that framing starts |
| `INSIDE`, `LEAVE_OUT` | The move in after the reveal: waypoints, the last one a camera's name to end on its framing; and objects left out of the film, a door leaf for a way in |

What it decides, and why:

- **It works on a copy.** It reads `house.blend` and saves `house-film.blend`, so a film never
  changes the model the stills come from. Run it again after any change to the model.
- **Parts are cut on a grid**, every other course offset by half a block as laid blocks are.
  Each cut is capped as it is made, with triangles: a cap filled as an outline closed the
  window over wherever a cut ran along a wall through it, which showed as dark stripes in the
  window. The grid stands 13.7 mm off the solid's corner, because a cut falling exactly on a
  face (the test door's jamb at 0.6 m was one) leaves that face hanging. On the test building
  the 268 wall blocks are each closed, and their volumes add up to the wall's 7.43 m³; the
  slab, the roof, and the floor add up as well.
- **Each part turns about its own middle.** The scripts that build the model put every origin at
  the world's, which would swing a tumbling part round the site. The shift is kept on the part
  (`rest`) and added back in its materials, so a texture is where it was in the stills and runs
  on unbroken across the pieces of one wall.
- **The flash is set against the exposure.** Daylight is exposed about five stops down (`-4.96`
  in the test), which left a glow of strength 3 invisible in the first run. The strength is
  multiplied back by those stops, so a flash reads the same in any light.
- **The wave is one shader group every material reads**, a radius keyed over time: clay outside
  it, the material inside, a warm line at its front. Glass is nothing until the wave reaches it.
- **The camera is keyed on every frame**, its turn kept on the near side from frame to frame so
  motion blur stays smooth; motion blur is on, at half a frame.
- **Landings ease out with an overshoot** (Blender's `BACK` easing): two keys a channel, not one
  a frame.

## The sound: `scripts/film_sound.py`

```python
# The build film's sound, laid on the film's own clock: a short sound at every landing in film/timeline.json, the
# take chosen by the part's stage and each one a little off in pitch and level so a run never sounds like a loop,
# and a music track under it moved so its swell falls on the reveal. Blender's Python has numpy, and the image's
# FFmpeg reads any sound file, so it runs on the Blender engine as it is:
#   blender -b --factory-startup --python-exit-code 1 --python scripts/film_sound.py
# It writes film/sound.wav and prints one line starting SOUND.
import json, os, random, subprocess, wave
import numpy as np

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
SOUNDS = {  # stage: takes of its sound, from the project's folder (engine_import brings library entries to library/)
    "floor": ["library/sfx-wood/01-tap.wav"], "walls": ["library/sfx-stone/01-knock.wav"],
    "openings": ["library/sfx-glass/01-tick.wav"], "roof": ["library/sfx-metal/01-tink.wav"],
    "site": ["library/sfx-earth/01-soft.wav"],
}
EVENTS = {"reveal": "library/sfx-swell/01-swell.wav"}    # an event's own sound, placed at its time
MUSIC, SWELL = None, 0.0     # a track from the library, and the second in it where it opens up: that lands on the reveal
MIN_GAP = 0.035              # landings of one stage closer than this share one sound: a dense run stays a texture
RATE = 48000
random.seed(11)


def decode(path):
    """Any sound file, as stereo floats at RATE, through FFmpeg."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(P, path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)


def lay(mix, sound, at, gain=1.0, pitch=1.0):
    """Add a sound into the mix at a time in seconds, played `pitch` times faster (and higher)."""
    if pitch != 1.0:
        length = int(len(sound) / pitch)
        source = np.linspace(0, len(sound) - 1, length)
        sound = np.stack([np.interp(source, np.arange(len(sound)), sound[:, c]) for c in range(2)], axis=1)
    start = int(round(at * RATE))
    if start < 0:
        sound, start = sound[-start:], 0
    end = min(len(mix), start + len(sound))
    if end > start:
        mix[start:end] += sound[:end - start] * gain


with open(os.path.join(P, "film", "timeline.json")) as f:
    timeline = json.load(f)
seconds = timeline["seconds"]
takes = {stage: [decode(p) for p in paths] for stage, paths in SOUNDS.items()}
effects = np.zeros((int((seconds + 1.5) * RATE), 2), dtype=np.float32)
last, laid, thinned = {}, {}, 0
for landing in timeline["landings"]:
    stage, at = landing["stage"], landing["t"]
    if stage not in takes:
        continue
    if at - last.get(stage, -1.0) < MIN_GAP:
        thinned += 1
        continue
    last[stage] = at
    weight = 0.55 + 0.45 * min(1.0, landing["size"] / 1.2)          # a beam lands louder than a strip
    lay(effects, random.choice(takes[stage]), at, weight * random.uniform(0.8, 1.0), random.uniform(0.92, 1.08))
    laid[stage] = laid.get(stage, 0) + 1
for event in timeline["events"]:
    if event["what"] in EVENTS:
        lay(effects, decode(EVENTS[event["what"]]), event["t"])
peak = float(np.abs(effects).max()) or 1.0
effects *= 0.5 / peak                                              # the effects at -6 dB at their loudest
mix = effects.copy()
if MUSIC:
    music = decode(MUSIC)
    reveal = next(e["t"] for e in timeline["events"] if e["what"] == "reveal")
    lay(mix, music * 0.32, reveal - SWELL)                         # about 10 dB under the effects' peak
    fade = int(1.5 * RATE)
    mix[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
mix *= 0.89 / max(float(np.abs(mix).max()), 1e-6)                 # -1 dB at the loudest moment
out = os.path.join(P, "film", "sound.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("SOUND " + json.dumps({"file": "film/sound.wav", "seconds": round(len(mix) / RATE, 2), "landings_laid": laid,
                             "thinned": thinned, "music": MUSIC, "music_starts_at": None if not MUSIC else round(reveal - SWELL, 2)}))
```

On the test's timeline it laid 184 sounds and folded 247 landings into them: walls landed 268
times in 3.8 s, and a sound at each would be one noise. With a test track whose swell came at
8 s, the music started at 4 s, so its swell met the reveal at 12. The effects peak at -6 dB and
the mix at -1 dB.

## What it does not do yet

- **No counter on the picture.** The parts are counted in `film/timeline.json` (`stages`); a
  title in FilmCraft can carry them.
- **Only blocks grow on the site.** The image has no plants or people; the trees and the figure
  are the `blender` skill's block entourage.
- **Not yet run on an engine.** The scripts ran on Blender 5.2.4 with the engines' scripts
  around them, outside the engines; the first run there is the contact sheet on `cpu`, and its
  times are the ones to quote.
