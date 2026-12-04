<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Finishing and stylized looks

What to add once a picture is approved in form and light (bloom, a vignette, grain, focus, motion
blur, fog, caustics), and the looks that are not photographic (toon shading, outlines, drawn shapes).
Every line was run on Blender 5.2.4 with no window, on a 4-core machine with no GPU, at 320 by 180
pixels and at most 8 samples; nothing was run in the Blender on the Screen or on a GPU.

Lighting by numbers, view transforms and exact colors, render cost levers, and the self-check are
in quality.md; camera moves are in animation.md.

**Finish last, and lightly.** A finish a viewer can name ("that's a vignette") is too strong: halve it.

## The compositor is a node group, and the saved file carries it

The compositor is a `CompositorNodeTree` node group assigned to `scene.compositing_node_group`,
ending in a Group Output with an `Image` socket (there is no Composite node and no
`scene.node_tree`); it runs in a render with no window. Glare's, Lens Distortion's, and Denoise's
options are **input sockets** (`node.inputs["Type"].default_value = "Bloom"`), not properties.
Vignette, Film Grain, and Chromatic Aberration are node groups that ship inside Blender
(`datafiles/assets/nodes/compositing_nodes_essentials.blend`) and load with no network.

```python
# scripts/finish.py: a light finish built as the scene's compositor; run it on the open file and it saves.
import bpy, json, os

AMOUNTS = {"bloom": 0.2, "aberration": 0.0, "vignette": 0.4, "grain": 0.15}   # 0 leaves that step out
scene = bpy.context.scene


def shipped(name):
    """A compositor node group that ships with Blender, appended once (no network)."""
    if name not in bpy.data.node_groups:
        library = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "assets", "nodes",
                               "compositing_nodes_essentials.blend")
        with bpy.data.libraries.load(library) as (_, into):
            into.node_groups = [name]
    return bpy.data.node_groups[name]


if "Finish" in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups["Finish"])
tree = bpy.data.node_groups.new("Finish", "CompositorNodeTree")
tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
nodes, link = tree.nodes, tree.links.new
image = nodes.new("CompositorNodeRLayers").outputs["Image"]


def then(kind, settings, into="Image"):
    """Add a node (a node type, or the name of a shipped group), feed it the picture so far, set its inputs."""
    global image
    node = nodes.new(kind if kind.startswith("Compositor") else "CompositorNodeGroup")
    if node.bl_idname == "CompositorNodeGroup":
        node.node_tree = shipped(kind)
    link(image, node.inputs[into])
    for socket, value in settings.items():
        node.inputs[socket].default_value = value
    image = node.outputs[0]


if AMOUNTS["bloom"]:
    then("CompositorNodeGlare", {"Type": "Bloom", "Threshold": 1.0, "Strength": AMOUNTS["bloom"]})
if AMOUNTS["aberration"]:
    then("Chromatic Aberration", {"Factor": AMOUNTS["aberration"]})
if AMOUNTS["vignette"]:
    then("Vignette", {"Factor": AMOUNTS["vignette"]})
if AMOUNTS["grain"]:
    then("Film Grain", {"Factor": AMOUNTS["grain"], "Animated": scene.frame_end > scene.frame_start}, "Input")
link(image, nodes.new("NodeGroupOutput").inputs["Image"])
scene.compositing_node_group = tree
scene.render.use_compositing = True
if bpy.data.filepath:
    bpy.ops.wm.save_mainfile()
print(json.dumps({"compositor": tree.name, "steps": [n.node_tree.name if n.bl_idname == "CompositorNodeGroup" else n.name
                  for n in tree.nodes], "saved": bpy.data.filepath}))
```

It prints `{"compositor": "Finish", "steps": ["Render Layers", "Glare", "Vignette", "Film Grain",
"Group Output"], "saved": ".../scene.blend"}`; a second run replaces the group and appends nothing
twice. Film Grain's picture input is `Input`, not `Image`. What each amount did to a product on a
gray backdrop with a small bright lamp in frame (AgX; plain mean 0.573, corners 0.611):

| Step | Amount | What moved |
|---|---|---|
| Bloom (Threshold 1) | 0.1 / 0.3 / 1.0 | glow around the lamp +6 / +13 / +27 %; mean +0.3 / +0.8 / +2.1 % |
| Vignette | 0.3 / 0.5 / 1.0 | corners -11 / -23 / -99 %; center unchanged |
| Film Grain | 0.15 / 0.3 / 1.0 | fine detail on a flat wall +23 / +64 / +290 %; mean within 0.2 % |
| Chromatic Aberration | 0.05 / 0.2 | nothing measurable at this size: leave it out unless asked for |
| The script's amounts | 0.2, 0.4, 0.15 | mean -6 %, corners -17 %, brightest 1 % -2 %, center +0.7 % |

- **Bloom** acts only above `Threshold` (1.0 is brighter than white). **Vignette's Factor is not
  linear**: 0.4 to 0.5 darkens the corners by a fifth, 1.0 blacks them.
- **Grain goes last.** `Animated` changes it every frame (a frame-to-frame difference of 0.0039,
  against 0 when off); still grain on a clip reads as dirt on the lens, so the script animates it
  when the scene has more than one frame. `Preset`, `Film Gauge`, and `Style` are menus
  (`"35 mm Portra 400"`, `"35 mm"`, `"Cinematic Soft"`; a wrong name raises a TypeError listing them).
- **The finish does not depend on the picture's size.** At 160, 320, and 640 pixels wide one group
  (bloom 0.1, vignette 0.3) darkened the corners by 11.4 % and raised the glow by 6 to 7 % at each
  size, so a glimpse shows the full render's finish. It added no measurable render time.
- **`scene.render.use_compositing = False` skips the group**: check it when a finish is missing.

**The toolbox runs the file's compositor.** A glimpse, a `--final` render, and `looks` of a file
saved with this group all came out with the finish (mean 0.540, corners 0.509, as rendered in
Blender itself): the finish is part of the saved file, and the next glimpse shows it.

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; selkies-modal-blender-tool render "$P/scene.blend"
```

**Leave out a File Output node.** It writes on every render, even one that saves nothing, and a
still always writes the same name (`pass_.exr`, overwritten by the next), so every glimpse would
write it. For a linear master, render with `--format exr`. A compositor Denoise node adds nothing
either: the toolbox denoises every glimpse with Cycles' own denoiser.

## Depth of field and motion blur

Focus on the subject, and work the f-stop out from how much of it must stay sharp: the f-stop
that keeps `DEPTH` meters within about one pixel of blur is `lens² × DEPTH / (2 × pixel ×
distance²)`, in meters, with `pixel` the sensor width over the **final** width in pixels:

```python
# scripts/focus.py: focus on the subject, and the widest f-stop that keeps DEPTH meters of it sharp at the final size.
import bpy, json
from mathutils import Vector

SUBJECT, DEPTH = "Head", 1.1          # the object to focus on; meters front to back that must stay sharp
scene, cam = bpy.context.scene, bpy.context.scene.camera
bpy.context.view_layer.update()      # matrix_world is stale for anything moved earlier in the same script
subject = bpy.data.objects[SUBJECT]
axis = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
distance = (subject.matrix_world.translation - cam.matrix_world.translation).dot(axis)
pixel = cam.data.sensor_width / 1000 / scene.render.resolution_x   # one pixel of the final picture on the sensor, m
lens = cam.data.lens / 1000
cam.data.dof.use_dof, cam.data.dof.focus_object = True, subject
cam.data.dof.aperture_fstop = max(0.5, lens * lens * DEPTH / (2 * pixel * distance * distance))
print(json.dumps({"focus_m": round(distance, 2), "fstop": round(cam.data.dof.aperture_fstop, 2)}))
```

On the product scene (50 mm, 320 pixels wide) it printed `{"focus_m": 3.95, "fstop": 0.78}`; a
steel ball at the near end of that depth kept 98 % of its fine detail, 87 % at a quarter of the
f-stop. At 1920 pixels wide the same depth needs six times the f-stop (about f/4.7). Without the
`view_layer.update()` line, a camera placed earlier in the same script keeps its old
`matrix_world`: the script printed -0.45 m and f/60. A smaller f-stop than the script's softens
what lies in front of and behind the subject; look.md has defaults for products and buildings.
It cost 7 % more render time at f/2.8 (best of five renders back to back in one process), and
glimpses keep it, so the person judges the real blur. **Motion blur**:

```text
scene.render.use_motion_blur = True        a moving object or camera blurs along its path
scene.render.motion_blur_shutter = 0.5     the share of a frame the shutter is open: 0.5 is film's look
```

It cost 18 % more render time with one object moving, 17 % with both on, measured with the focus
renders. Glimpses keep it; look at a clip with `sheet`, then a clip glimpse.

## Fog and haze

**Density from visibility.** For fog in which a dark object fades to 2 % contrast at `V` meters,
give a Principled Volume a density of `3.912 / V`. Checked with glowing cards in a black world at
`V` = 40 m: the light that came through at a quarter, a half, and all of `V` was 0.389, 0.150, and
0.0216, against 0.376, 0.141, and 0.020 from the formula.

```python
# scripts/haze.py: a box of fog over the ground, as thick as a stated visibility; replaced on a second run.
import bpy, bmesh, json

VISIBILITY = 60.0                      # meters at which a dark object fades to 2 % contrast
LOW, HIGH = (-60, -5, -0.01), (60, 120, 4.0)   # the box: 1 cm under the floor, a little over the tallest thing
if "Haze" in bpy.data.objects:
    bpy.data.meshes.remove(bpy.data.objects["Haze"].data)
mesh = bpy.data.meshes.new("Haze")
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=[h - l for l, h in zip(LOW, HIGH)], verts=bm.verts)
bmesh.ops.translate(bm, vec=[(h + l) / 2 for l, h in zip(LOW, HIGH)], verts=bm.verts)
bm.to_mesh(mesh)
bm.free()
box = bpy.data.objects.new("Haze", mesh)
bpy.context.scene.collection.objects.link(box)
fog = bpy.data.materials.get("Haze") or bpy.data.materials.new("Haze")
nodes = fog.node_tree.nodes
for node in [n for n in nodes if n.bl_idname != "ShaderNodeOutputMaterial"]:
    nodes.remove(node)
volume = nodes.new("ShaderNodeVolumePrincipled")
volume.inputs["Density"].default_value = 3.912 / VISIBILITY
fog.node_tree.links.new(volume.outputs[0], nodes["Material Output"].inputs["Volume"])
mesh.materials.append(fog)
print(json.dumps({"haze": box.name, "density": round(3.912 / VISIBILITY, 4), "size_m": [round(d, 2) for d in box.dimensions]}))
```

It prints `{"haze": "Haze", "density": 0.0652, "size_m": [120.0, 125.0, 4.01]}`.

- **Keep the box low.** Sunlight crosses all of it: on a street of posts under a sun, 60 m
  visibility in a box 25 m tall took the mean from 0.47 to 0.11, nearly black; 4 m tall gave 0.41.
- **Never let a volume's face lie on a surface.** A box whose bottom sat exactly on a floor plane,
  seen from above, turned the floor grainy and dark (0.511, against 0.683 with the box 1 cm lower
  or higher), with no error. A view along the ground hid it: sink the box 1 cm always.
- **Cost**: 2.2 times the render time without fog. Judge fog on the denoised glimpse.

**The Mist pass is the cheap alternative** (0.97 and 1.05 times the time without fog, in two runs):
it mixes the picture toward one flat color by distance, in the compositor.

```python
# scripts/mist.py: flat haze from the Mist pass, mixed toward one color in the compositor; replaced on a second run.
import bpy, json

VISIBILITY, HAZE = 60.0, (0.5, 0.52, 0.55, 1.0)      # meters to full haze; the haze's color
scene = bpy.context.scene
scene.view_layers[0].use_pass_mist = True
mist = scene.world.mist_settings
mist.start, mist.depth, mist.falloff = 0.0, VISIBILITY, "LINEAR"
if "Mist" in bpy.data.node_groups:
    bpy.data.node_groups.remove(bpy.data.node_groups["Mist"])
tree = bpy.data.node_groups.new("Mist", "CompositorNodeTree")
tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
layers, mix, out = (tree.nodes.new(kind) for kind in ("CompositorNodeRLayers", "ShaderNodeMix", "NodeGroupOutput"))
mix.data_type = "RGBA"
mix.inputs["B"].default_value = HAZE
tree.links.new(layers.outputs["Mist"], mix.inputs["Factor"])
tree.links.new(layers.outputs["Image"], mix.inputs["A"])
tree.links.new(mix.outputs["Result"], out.inputs["Image"])
scene.compositing_node_group = tree
print(json.dumps({"compositor": tree.name, "mist_depth_m": VISIBILITY}))
```

It looks different: the street got brighter (mean 0.60 against 0.47), shadows stayed crisp, and
the sky and far posts went to the flat haze color. Nothing scatters the sun: no shafts, no glow
around lamps. Use Mist for a flat, distant haze and the box when light should show in the air. A
scene runs one compositor group, so this one takes the finish's place; to have both, build the Mix
into finish.py's chain (not run here).

## Caustics through glass

Path tracing makes the light a glass ball focuses onto a floor a cloud of grain; MNEE makes it
clean at small size, with three flags:

```text
lamp.data.cycles.is_caustics_light = True        the light that makes the caustic
glass.cycles.is_caustics_caster = True           the refracting object
floor.cycles.is_caustics_receiver = True         the surface the light lands on
```

Under a 0.5 m glass ball 1 m over a floor and a point light 4 m up (160 by 160 pixels, 8 samples,
no denoiser, exposure -2), the floor under the ball read:

| | Under the ball | Its grain (spread) | Time |
|---|---|---|---|
| `scene.cycles.caustics_refractive` and `_reflective` off | 0.011, a black shadow | | 0.16 s |
| Path traced (the default) | 0.599 | 0.202, speckle | 0.13 s |
| MNEE, all three flags | 1.0, a bright focused spot | 0.0, clean | 0.31 s |

- **All three flags or nothing.** With any one left off, the floor read exactly as path traced,
  with no warning.
- A point light of radius 0, 0.05, or 0.25 m and a sun all gave a clean spot.
- Water with two surfaces, or glass in water, was not rendered: glimpse it before promising it.

## Toon shading in Cycles

**Shader to RGB gives no lighting in Cycles.** A Diffuse BSDF through it handed on 1.0 everywhere,
so a ramp after it shows one color, with no error. Compute the shading term in the shader: a
constant ramp on how much a surface faces the key light, or the camera, into an Emission.

```python
# scripts/toon.py: two flat tones on the subject: light and shade from the key light, or a dark band at its edge.
import bpy, json

SUBJECT, KEY, MODE = "Head", "Key", "key"        # MODE "key": light and shade; "rim": a band at the silhouette
LIT, SHADE, EDGE = (0.9, 0.45, 0.3, 1), (0.35, 0.12, 0.1, 1), 0.2   # EDGE: where SHADE turns to LIT (0.35 for rim)
subject, key = bpy.data.objects[SUBJECT], bpy.data.objects[KEY]
material = bpy.data.materials.get("Toon") or bpy.data.materials.new("Toon")
nodes, link = material.node_tree.nodes, material.node_tree.links.new
for node in [n for n in nodes if n.bl_idname != "ShaderNodeOutputMaterial"]:
    nodes.remove(node)
if MODE == "key":                                # the normal dotted with the direction to the key light
    factor = nodes.new("ShaderNodeVectorMath")
    factor.operation = "DOT_PRODUCT"
    factor.inputs[1].default_value = (key.location - subject.matrix_world.translation).normalized()
    link(nodes.new("ShaderNodeNewGeometry").outputs["Normal"], factor.inputs[0])
else:                                            # 1 where the surface faces the camera, 0 at the silhouette
    factor = nodes.new("ShaderNodeMath")
    factor.operation, factor.inputs[0].default_value = "SUBTRACT", 1.0
    link(nodes.new("ShaderNodeLayerWeight").outputs["Facing"], factor.inputs[1])
ramp, emit = nodes.new("ShaderNodeValToRGB"), nodes.new("ShaderNodeEmission")
ramp.color_ramp.interpolation = "CONSTANT"
ramp.color_ramp.elements[0].color = SHADE
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = EDGE, LIT
link(factor.outputs["Value"], ramp.inputs["Fac"])     # a Vector Math node's first output is a vector
link(ramp.outputs["Color"], emit.inputs["Color"])
link(emit.outputs[0], nodes["Material Output"].inputs["Surface"])
subject.data.materials[0] = material
print(json.dumps({"material": material.name, "mode": MODE, "on": SUBJECT}))
```

It prints `{"material": "Toon", "mode": "key", "on": "Head"}`; a second run rebuilds the one material.
On a head under two area lights (Standard view, no denoiser):

| Recipe | What came out |
|---|---|
| Diffuse, Shader to RGB, ramp | one flat color: luma 0.744 to 0.751 over the whole head |
| `MODE = "key"` | 74 % lit, 15 % shade, the rest the antialiased edge between |
| `MODE = "rim"`, `EDGE = 0.35` | 82 % lit, a dark band at the silhouette |
| Toon BSDF (Size 0.5, Smooth 0) | not flat: 15 of 20 brightness steps hold 2 % of the head each, grainy |

- **Link a Vector Math result by name.** Its first output is `Vector`; the dot product is in
  `Value`. Linked from `outputs[0]`, the whole head came out `LIT`, with no error.
- **The key direction is baked in** when the script runs: run it again after the light moves. An
  emission ignores the scene's lights, so the colors come out as `LIT` and `SHADE` (exactly so
  under the Standard view; quality.md).
- **More tones**: one ramp stop each, `ramp.color_ramp.elements.new(0.6).color = (...)`.
- **The Toon BSDF** is lit by the scene's real lights, so under soft area lights it gave a
  gradation, not bands:

```text
toon = nodes.new("ShaderNodeBsdfToon")             into the Material Output's Surface, as any shader
toon.inputs["Size"].default_value = 0.5            how far the lit side reaches
toon.inputs["Smooth"].default_value = 0.0          0 keeps the terminator a hard edge
```

## Outlines

Two ways to ink a render, both drawing with no window; lines were counted as the share of pixels
darker than the plain render by more than 0.15.

```python
# scripts/outlines.py: ink lines two ways, Freestyle over the render and Line Art as a Grease Pencil object.
import bpy, json

scene = bpy.context.scene
scene.render.use_freestyle = True
settings = scene.view_layers[0].freestyle_settings
lines = settings.linesets[0] if len(settings.linesets) else settings.linesets.new("Outline")
lines.linestyle = lines.linestyle or bpy.data.linestyles.new("Ink")   # a new file's line set has none: no lines
lines.linestyle.thickness, lines.linestyle.color = 1.5, (0.05, 0.03, 0.02)   # pixels of the picture

RADIUS = 0.02                       # meters: at least one pixel's width at the subject at the glimpse's size
if "Line Art" not in bpy.data.objects:
    ink = bpy.data.materials.new("Ink")
    bpy.data.materials.create_gpencil_data(ink)
    ink.grease_pencil.color = (0.05, 0.03, 0.02, 1)
    drawing = bpy.data.grease_pencils.new("Line Art")
    drawing.layers.new("Ink")
    drawing.materials.append(ink)
    art = bpy.data.objects.new("Line Art", drawing)
    scene.collection.objects.link(art)
    modifier = art.modifiers.new("Line Art", "LINEART")
    modifier.source_type, modifier.target_layer, modifier.target_material = "SCENE", "Ink", ink
bpy.data.objects["Line Art"].modifiers["Line Art"].radius = RADIUS
print(json.dumps({"freestyle": lines.linestyle.name, "line_art_radius_m": RADIUS}))
```

Both together inked 4 % of the product picture; use one of them.

**Freestyle** draws over the render. A new file's view layer already has a line set, `LineSet`,
with **no line style**: with only that, `use_freestyle` drew nothing and printed `Error: strokes
set empty` without failing the render. With a line style it inked 2 %. `thickness` is in pixels:
with `line_thickness_mode` at `ABSOLUTE` (the default) the lines kept their width in a half-size
render (1.7 %); at `RELATIVE` they shrank with it and nearly vanished (0.06 %). Keep `ABSOLUTE`,
and judge the weight on a `--final` render, where the same pixels are a thinner share of the frame.

**Line Art** writes strokes into a Grease Pencil object with a `radius` in **meters** at the
subject. One pixel there spans `distance × sensor_width / (lens × width in pixels)`: 0.009 m for
the head 4 m from a 50 mm lens at 320 pixels. Radius 0.004 m drew nothing (42 strokes made, no
pixel inked), 0.01 m inked 1.3 %, 0.02 m 3.4 %; at half the size, 0.01 m vanished. Size it from
the glimpse's width (640 on the long side): what shows there shows in the full render.

## Grease Pencil shapes from Python

Flat drawn shapes (a sign, a 2D character, a diagram in the scene) are Grease Pencil v3 strokes:
points with a position and a radius in meters, and a material that holds the line and the fill.

```python
# scripts/card.py: a flat, filled, outlined circle drawn in Grease Pencil; replaced on a second run.
import bpy, json, math

FILL, LINE, RADIUS = (0.9, 0.5, 0.1, 1.0), (0.02, 0.02, 0.1, 1.0), 1.2     # colors; the circle's radius, m
if "Card" in bpy.data.objects:
    bpy.data.grease_pencils.remove(bpy.data.objects["Card"].data)
drawing_data = bpy.data.grease_pencils.new("Card")
card = bpy.data.objects.new("Card", drawing_data)
bpy.context.scene.collection.objects.link(card)
paint = bpy.data.materials.get("Card paint") or bpy.data.materials.new("Card paint")
if paint.grease_pencil is None:
    bpy.data.materials.create_gpencil_data(paint)
paint.grease_pencil.color = LINE
paint.grease_pencil.show_fill, paint.grease_pencil.fill_color = True, FILL
drawing_data.materials.append(paint)
layer = drawing_data.layers.new("Shapes")
layer.use_lights = False                          # on by default, and then the scene's light shades the flat color
drawing = layer.frames.new(bpy.context.scene.frame_current).drawing
drawing.add_strokes([48])
stroke = drawing.strokes[0]
for i, point in enumerate(stroke.points):
    angle = 2 * math.pi * i / 48
    point.position, point.radius = (RADIUS * math.cos(angle), 0.0, RADIUS * math.sin(angle)), 0.03   # X-Z plane
stroke.cyclic, stroke.fill_id = True, 1          # fill_id 0 draws the outline only
print(json.dumps({"card": card.name, "points": len(stroke.points)}))
```

It prints `{"card": "Card", "points": 48}`, and a second run leaves one card.

**`layer.use_lights = False` keeps a flat color flat**: with it off the fill came out exactly the
color given (0.957, 0.737, 0.349 on screen, Standard view); with the default on, (0.235, 0.173,
0.063), shaded by the scene's light. `fill_id` 0 drew the outline only.

## Composition and color, as numbers

Rules of thumb, not measurements: apply them, and let the person's taste overrule them. Where a
point falls in the frame is `world_to_camera_view` (look.md), 0 to 1 across and up.

- **Thirds.** The subject's center near 0.33 or 0.67 across, the open side where it faces or
  moves. Center it only when the picture is about the object (a product, a symmetric facade).
- **Headroom.** The top of a standing subject 0.85 to 0.9 up; nothing important within 0.05 of an edge.
- **One subject.** The brightest, most contrasting area is on it; anything that does not support it goes.
- **A limited palette.** Three to five hues, four fifths of the frame muted, one accent on the subject.
- **Focus tells scale.** Shallow focus close up makes a thing look like a model (focus.py).

## Choosing a look with the person

When the person cannot say what mood they want, or asks for "something punchier", show one render
under several view settings side by side, for the cost of one render:

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; selkies-modal-blender-tool looks "$P/scene.blend" --looks "as it is,punchy,soft,warm"
```

It renders once to OpenEXR and saves it under each look (`as it is`, `punchy`, `soft`, `contrast`,
`noir`, `warm`, `cool`, or Blender's own look names; `--exposures` and `--temperatures` vary one
setting). The file's compositor runs in it, so the finish is in every picture. Show the pictures
and ask which one. Each look in the answer carries what it changed (`"set": {"look": "AgX -
Punchy"}`) and `own` the file's settings; the tool never writes the file, so write the chosen
settings into `scene.view_settings` with a script, save, and glimpse once to show it took.
