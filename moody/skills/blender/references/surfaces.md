<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Clean meshes, UVs, baking, and files that leave Blender

What to check and fix before a model goes to a game engine, a web viewer, or another application: UV maps,
baked pictures, clean hard surfaces, levels of detail, what each file format keeps, hair, and shaping without
Sculpt Mode. Every line was run on Blender 5.2.4 with no window, on a 4-core machine with no GPU; times are
from there and are best read as ratios. Nothing here was run in the windowed Blender, on a GPU, or in another
engine reading the files. modeling.md has the import and export calls; this file adds what they lose.

## Before a file leaves

**Run `health` first.** `selkies-modal-blender-tool health FILE` reads the saved file. Planted in a test
file, each of these was reported: a picture that is not on the disk, an edge shared by three faces, open
edges under a Boolean, unapplied scale, a mesh with no material, Geometry Nodes instances (a GLB drops them
without `export_gn_mesh=True`), and faces of more than four sides under Subdivision. Its code also looks for
missing linked files, actions with no slot, broken drivers, and heavy meshes and pictures.
On a second file with six other faults it reported none of them. Those six are what `export_check.py` finds:

```python
# What `health` does not check before a model leaves Blender: UV maps, inside-out parts, loose geometry,
# pictures outside the project, and data maps read as color.
#   blender -b model.blend --python-exit-code 1 --python scripts/export_check.py
import json, os
import bpy
import numpy as np

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
DATA_INPUTS = {"Roughness", "Metallic", "Normal", "Alpha", "Specular IOR Level"}
DATA_NODES = {"ShaderNodeNormalMap", "ShaderNodeBump", "ShaderNodeDisplacement"}


def uv_overlap(mesh, res=256):
    """Share of the covered texels that two faces or more cover, and the UV triangles of no area."""
    uv = np.empty(len(mesh.loops) * 2, np.float32); mesh.uv_layers.active.data.foreach_get("uv", uv)
    tris = np.empty(len(mesh.loop_triangles) * 3, np.int32); mesh.loop_triangles.foreach_get("loops", tris)
    a, b, c = (uv.reshape(-1, 2)[tris.reshape(-1, 3)[:, k]] * res for k in range(3))
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    hits = np.zeros((res, res), np.uint16)
    for p, q, r, d in zip(a, b, c, area):
        if abs(d) < 1e-9: continue
        x0, y0 = np.clip(np.floor(np.minimum(np.minimum(p, q), r)).astype(int), 0, res)
        x1, y1 = np.clip(np.ceil(np.maximum(np.maximum(p, q), r)).astype(int), 0, res)
        ys, xs = np.mgrid[y0:y1, x0:x1] + 0.5
        w1 = ((q[1] - r[1]) * (xs - r[0]) + (r[0] - q[0]) * (ys - r[1])) / d
        w2 = ((r[1] - p[1]) * (xs - r[0]) + (p[0] - r[0]) * (ys - r[1])) / d
        hits[y0:y1, x0:x1] += ((w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)).astype(np.uint16)
    used = int((hits > 0).sum())
    return round(float((hits > 1).sum()) / max(used, 1), 3), int((np.abs(area) < 1e-9).sum())


found = []
depsgraph = bpy.context.evaluated_depsgraph_get()
for ob in bpy.context.scene.objects:
    if ob.type != "MESH" or ob.hide_render:
        continue
    mesh = ob.evaluated_get(depsgraph).to_mesh(); mesh.calc_loop_triangles()
    if not mesh.uv_layers:
        found.append(f"{ob.name}: no UV map; a picture or a bake has nowhere to go")
    else:
        overlap, flat = uv_overlap(mesh)
        if overlap > 0.02: found.append(f"{ob.name}: {overlap:.0%} of its UV texels are shared by two faces or more")
        if flat: found.append(f"{ob.name}: {flat} UV triangles of no area")
    edges = np.empty(len(mesh.loops), np.int32); mesh.loops.foreach_get("edge_index", edges)
    faces_per_edge = np.bincount(edges, minlength=len(mesh.edges))
    used = np.zeros(len(mesh.vertices), bool)
    if len(mesh.loops):
        corners = np.empty(len(mesh.loops), np.int32); mesh.loops.foreach_get("vertex_index", corners); used[corners] = True
    if (faces_per_edge == 0).any() or not used.all():
        found.append(f"{ob.name}: {int((faces_per_edge == 0).sum())} loose edges, {int((~used).sum())} vertices in no face")
    co = np.empty(len(mesh.vertices) * 3, np.float32); mesh.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    corners = np.empty(len(mesh.loop_triangles) * 3, np.int32); mesh.loop_triangles.foreach_get("vertices", corners)
    t = co[corners.reshape(-1, 3)]
    if len(t) and (faces_per_edge[faces_per_edge > 0] == 2).all():   # closed: the volume's sign says which way it faces
        volume = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6 * np.sign(ob.matrix_world.determinant())
        if volume < 0: found.append(f"{ob.name}: inside out (normals face in)")
    ob.evaluated_get(depsgraph).to_mesh_clear()

root = os.path.realpath(P)
for image in bpy.data.images:
    if image.source != "FILE" or image.packed_file or not image.users:
        continue
    path = os.path.realpath(bpy.path.abspath(image.filepath))
    if not path.startswith(root + os.sep):
        found.append(f"picture {image.name} is outside the project: {path}")
    data = {link.to_socket.name for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes
            if n.bl_idname == "ShaderNodeTexImage" and n.image == image for link in n.outputs["Color"].links
            if link.to_socket.name in DATA_INPUTS or link.to_node.bl_idname in DATA_NODES}
    if data and image.colorspace_settings.name != "Non-Color":
        found.append(f"picture {image.name} feeds {', '.join(sorted(data))} but is read as {image.colorspace_settings.name}")
print("CHECK " + json.dumps({"file": os.path.basename(bpy.data.filepath), "found": found}))
```

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b model.blend --python-exit-code 1 --python scripts/export_check.py 2>&1 | grep "^CHECK\|rror:"
```

On a file of seven cubes, one clean and six with one fault each, it named the six and not the clean one, in
0.5 s: no UV map, every face on the same UV square (100%), inside out, 1 loose edge and 3 loose vertices, a
picture outside the project, and a picture feeding Roughness read as sRGB. The lines below fixed them, and a
second check found nothing:

```text
bpy.ops.mesh.delete_loose(use_verts=True, use_edges=True, use_faces=False)   Edit Mode, all selected
bpy.ops.mesh.normals_make_consistent(inside=False)                           Edit Mode, all selected: faces out
unwrap(ob, "smart")                                                          no UV map, or overlapping UVs (below)
shutil.copy2(path, inside); image.filepath = bpy.path.relpath(inside)        a picture into textures/, saved file
image.colorspace_settings.name = "Non-Color"                                 roughness, metal, normal, bump pictures
```

The inside-out test reads the sign of the whole object's volume, so it holds for one closed part: a part
inside out among several right ones is the repair of objects.md.

## UV maps with no window

**The object active, selected, and in Edit Mode.** Every UV operator here ran with no window that way.
Under `bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob])` instead,
`mode_set(mode="EDIT")` returned `{'FINISHED'}` and the object stayed in Object Mode. An object linked by the
script is missing from `view_layer.objects` until `view_layer.update()`, and one removed leaves a `None` there
until the next update. Selecting an object of an excluded collection raises; deselecting it does not.

Measured on three shapes. Stretch is how far each face's share of the map strays from its share of the
surface (0: every face keeps its proportion); coverage is the share of the square used; overlap is the share
of used texels under two faces or more:

| Method | Beveled box 2 x 1 x 0.4 m | Can, 32 sides | Head, subdivided twice |
|---|---|---|---|
| `smart_project(angle_limit=66°)` | stretch 0.02, coverage 0.42 | stretch 0.10, coverage 0.70 | stretch 0.11, coverage 0.49 |
| `unwrap(method="ANGLE_BASED")`, seams marked | | stretch 0.00, coverage 0.77 | |
| the same, no seams | | stretch 0.23 | stretch 1.94: unusable |
| smart, then `seams_from_islands`, then angle-based | | | stretch 0.06, coverage 0.46 |
| `cube_project` | overlap 1.0: opposite faces stacked | overlap 1.0 | overlap 0.84 |
| `cylinder_project` | 20 UV triangles of no area | stretch 0.00, 60 of no area: caps collapse | overlap 0.14 |
| `lightmap_pack` | stretch 0.51, coverage 0.78 | stretch 0.23 | coverage 0.17 |

- **Hard parts:** smart project. **Turned and cylindrical parts:** seams on the cap rims and one side
  edge, then angle-based. **Organic shapes:** smart project's cuts as seams, then angle-based, which halved
  its stretch on the head. **Cube and cylinder projection** stack or collapse faces: not for a bake or a
  game, only for a tiling picture on a box. **Lightmap pack** is for a second UV map only.
- **Pack with AABB while you iterate and CONCAVE once at the end.** On the head the final pack raised
  coverage from 0.49 to 0.69 and took 1.2 s against 0.02 s; on the box 0.42 to 0.55, 2.3 s.

```python
import bpy, math

def unwrap(ob, method="smart", final=False):
    """Give ob a UV map: "smart" for hard parts, "angle" where seams are marked, "islands" for organic shapes."""
    vl = bpy.context.view_layer; vl.update()            # an object linked by script is not in the view layer before this
    for o in bpy.context.scene.objects: o.select_set(False)
    vl.objects.active = ob; ob.select_set(True)
    if not ob.data.uv_layers: ob.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    if ob.mode != "EDIT": raise RuntimeError(f"{ob.name} did not enter Edit Mode")
    bpy.ops.mesh.select_all(action="SELECT")
    if method in ("smart", "islands"): bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
    if method == "islands": bpy.ops.uv.seams_from_islands()        # smart project's cuts become seams
    if method in ("angle", "islands"): bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.003)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(shape_method="CONCAVE" if final else "AABB", rotate=True, margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")                          # the UVs reach ob.data only on leaving Edit Mode
```

Mark seams before an `"angle"` unwrap with `edge.use_seam = True` on the mesh in Object Mode. Read the result
back with `export_check.py`: no UV line for the object means a map exists, does not overlap, and has no
triangle of no area.

## Baking pictures with Cycles

A material made of nodes renders in Blender and arrives in a GLB as plain values: the procedural crate below
wrote a GLB of 1.8 kB with no picture. Baking writes the look into pictures on the UV map, and a material
made of those pictures travels. `bake_maps.py` bakes color, roughness, and normal, keeps a material named
`<object> baked` in the file (the object keeps its own), and writes a GLB wearing the baked one:

```python
# Bake an object's look into pictures (color, roughness, normal), keep a material made of them, and write a GLB
# that carries it. With --from, the look and the detail come from a high-detail object onto this simple one.
#   blender -b crate.blend --python-exit-code 1 --python scripts/bake_maps.py -- Crate
#   blender -b rock.blend --python-exit-code 1 --python scripts/bake_maps.py -- "Rock low" --from "Rock high" --extrusion 0.05
import argparse, json, os, struct, sys
import bpy
import numpy as np

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
ask = argparse.ArgumentParser()
ask.add_argument("target"); ask.add_argument("--from", dest="high"); ask.add_argument("--size", type=int, default=1024)
ask.add_argument("--extrusion", type=float, default=0.05, help="meters: more than the detail stands off the simple surface")
args = ask.parse_args(sys.argv[sys.argv.index("--") + 1:])
scene, low = bpy.context.scene, bpy.data.objects[args.target]
high = bpy.data.objects[args.high] if args.high else None
if not low.data.uv_layers:
    raise SystemExit(f"{low.name} has no UV map: unwrap it first")
if not low.material_slots:
    low.data.materials.append(bpy.data.materials.new(low.name))
scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 1   # these maps need no more samples
MAGENTA = (1.0, 0.0, 1.0, 1.0)                                                           # what no bake wrote
os.makedirs(os.path.join(P, "textures"), exist_ok=True)


def covered(mesh, side):
    """Texels the UV triangles cover, on a side x side grid."""
    mesh.calc_loop_triangles()
    uv = np.empty(len(mesh.loops) * 2, np.float32); mesh.uv_layers.active.data.foreach_get("uv", uv)
    corners = np.empty(len(mesh.loop_triangles) * 3, np.int32); mesh.loop_triangles.foreach_get("loops", corners)
    inside = np.zeros((side, side), bool)
    for p, q, r in uv.reshape(-1, 2)[corners.reshape(-1, 3)] * side:
        d = (q[1] - r[1]) * (p[0] - r[0]) + (r[0] - q[0]) * (p[1] - r[1])
        if abs(d) < 1e-9: continue
        x0, y0 = np.clip(np.floor(np.minimum(np.minimum(p, q), r)).astype(int), 0, side)
        x1, y1 = np.clip(np.ceil(np.maximum(np.maximum(p, q), r)).astype(int), 0, side)
        ys, xs = np.mgrid[y0:y1, x0:x1] + 0.5
        w1 = ((q[1] - r[1]) * (xs - r[0]) + (r[0] - q[0]) * (ys - r[1])) / d
        w2 = ((r[1] - p[1]) * (xs - r[0]) + (p[0] - r[0]) * (ys - r[1])) / d
        inside[y0:y1, x0:x1] |= (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)
    return inside


mask = covered(low.data, 256)
report, baked = {"object": low.name, "from": args.high}, {}
for name, kind, colorspace, extra in (("color", "DIFFUSE", "sRGB", {"pass_filter": {"COLOR"}}),
                                      ("roughness", "ROUGHNESS", "Non-Color", {}), ("normal", "NORMAL", "Non-Color", {})):
    title = f"{low.name} {name}"
    image = bpy.data.images.get(title) or bpy.data.images.new(title, args.size, args.size, alpha=False)
    image.scale(args.size, args.size); image.colorspace_settings.name = colorspace
    image.pixels.foreach_set(np.tile(np.array(MAGENTA, np.float32), args.size * args.size))
    for slot in low.material_slots:                 # every material needs the image in a node that is selected and active
        nodes = slot.material.node_tree.nodes
        node = nodes.get("Bake target") or nodes.new("ShaderNodeTexImage"); node.name = "Bake target"; node.image = image
        for other in nodes: other.select = False
        node.select = True; nodes.active = node
    for thing in bpy.context.view_layer.objects: thing.select_set(thing in (low, high))
    bpy.context.view_layer.objects.active = low
    done = bpy.ops.object.bake(type=kind, use_selected_to_active=high is not None, cage_extrusion=args.extrusion,
                               max_ray_distance=args.extrusion * 2 if high else 0.0, margin=8, **extra)
    if "FINISHED" not in done:
        raise SystemExit(f"the {name} bake did not run: is {low.name} visible, and does it have faces?")
    pixels = np.empty(args.size * args.size * 4, np.float32); image.pixels.foreach_get(pixels)
    seen = pixels.reshape(args.size, args.size, 4)[::args.size // 256, ::args.size // 256][:256, :256][mask]
    report[name] = {"unwritten": round(float((np.abs(seen - MAGENTA).max(1) < 0.01).mean()), 3)}    # 0: every face baked
    if name != "normal":
        report[name]["spread"] = round(float(seen[:, :3].std(0).mean()), 3)                       # near 0: one flat value
    else:
        report[name]["flat"] = round(float((np.abs(seen[:, :3] - (0.5, 0.5, 1.0)).max(1) < 0.02).mean()), 3)  # near 1: no detail found
        report[name]["facing_away"] = round(float((seen[:, 2] < 0.6).mean()), 3)                   # above 0: rays hit the far side
    image.filepath_raw = os.path.join(P, "textures", title.replace(" ", "-") + ".png"); image.file_format = "PNG"; image.save()
    image.filepath = bpy.path.relpath(image.filepath_raw) if bpy.data.filepath else image.filepath_raw
    baked[name] = image

material = bpy.data.materials.get(low.name + " baked") or bpy.data.materials.new(low.name + " baked")
material.use_fake_user = True                      # kept in the file though nothing wears it between exports
tree = material.node_tree; tree.nodes.clear()
shader, out = tree.nodes.new("ShaderNodeBsdfPrincipled"), tree.nodes.new("ShaderNodeOutputMaterial")
tree.links.new(shader.outputs["BSDF"], out.inputs["Surface"])
pictures = {name: tree.nodes.new("ShaderNodeTexImage") for name in baked}
for name, node in pictures.items(): node.image = baked[name]
bump = tree.nodes.new("ShaderNodeNormalMap")
tree.links.new(pictures["color"].outputs["Color"], shader.inputs["Base Color"])
tree.links.new(pictures["roughness"].outputs["Color"], shader.inputs["Roughness"])
tree.links.new(pictures["normal"].outputs["Color"], bump.inputs["Color"]); tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
bpy.ops.wm.save_mainfile()

worn = [slot.material for slot in low.material_slots]   # the export wears the baked material; the file keeps its own
for slot in low.material_slots: slot.material = material
for thing in bpy.context.view_layer.objects: thing.select_set(thing == low)
glb = os.path.join(P, "exports", low.name.replace(" ", "-") + ".glb"); os.makedirs(os.path.dirname(glb), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True, export_animations=False)
for slot, original in zip(low.material_slots, worn): slot.material = original
with open(glb, "rb") as f:
    f.read(12); size, _ = struct.unpack("<II", f.read(8)); gltf = json.loads(f.read(size))
report["glb"] = {"file": os.path.relpath(glb, P), "bytes": os.path.getsize(glb), "images": len(gltf.get("images", [])),
                 "maps": sorted({key for m in gltf.get("materials", []) for key in [*m, *m.get("pbrMetallicRoughness", {})] if key.endswith("Texture")})}
print("BAKE " + json.dumps(report))
```

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b rock.blend --python-exit-code 1 --python scripts/bake_maps.py -- "Rock low" --from "Rock high" --extrusion 0.05 2>&1 | grep "^BAKE\|rror:"
```

A 1 m cube with a noise material on two slots, and a 1 m cube baked from a copy of 24,576 faces with bumps
rising 0 to 30 mm, each at 1024 px in under 5 s a run:

```text
BAKE {"object": "Rock low", "from": "Rock high", "color": {"unwritten": 0.0, "spread": 0.03}, "roughness": {"unwritten": 0.0, "spread": 0.048}, "normal": {"unwritten": 0.0, "flat": 0.039, "facing_away": 0.0}, "glb": {"file": "exports/Rock-low.glb", "bytes": 1255552, "images": 3, "maps": ["baseColorTexture", "metallicRoughnessTexture", "normalTexture"]}}
```

**Two failures give no error, and the numbers in that line catch them:**

- **A material without the selected, active Image Texture node** is skipped: with two of six faces on such a
  material the bake returned `{'FINISHED'}` and wrote 67% of the map. With no such node anywhere it returned
  `{'CANCELLED'}` and raised nothing. The script puts the node in every material and stops on a cancel;
  `unwritten` above 0 is a material it could not reach.
- **Too little cage extrusion.** From the high copy onto the low cube: extrusion 0 with an unlimited ray gave
  normals facing away from the surface on 100% of the map; 10 mm, on 86%; 30 and 60 mm agreed with each
  other everywhere. With extrusion 1 mm and a ray of 2 mm the rays found nothing: `flat` 1.0, color
  `spread` 0.005, and a GLB of 52 kB against 1.26 MB. Set the extrusion above the tallest detail and read
  `facing_away` (want 0) and `flat` (want well under 1).

The rest, measured on the crate at 256 px:

- **Samples.** Against 64 samples, a bake at 1 differed on average by 0.0004 for color, 0.0005 for
  roughness, and 0.0003 for normal. Ambient occlusion is light and needs samples: 1 was off by 0.05 and 8
  by 0.0096.
- **Margin** is pixels of color spread past each island so the map does not bleed at the seams: the default
  is 16 (`ADJACENT_FACES`); margin 0 wrote 0.1% of the texels outside the islands, 8 wrote 17%, 16 wrote 26%.
- **A bump that bakes flat.** The Bump node's Distance defaults to 0.001 m here, so a bump driven by noise
  baked a normal map of one flat value; with Distance 0.02 it carried the detail.
- **What arrived.** The GLB's material had `baseColorTexture`, `metallicRoughnessTexture`, and
  `normalTexture` and three PNGs inside it: the exporter packs a roughness picture into the metal-roughness
  map itself. To see the baked look, show the GLB in a card (objects.md).

`glb_report.py` reads any GLB's JSON without Blender, for a check of what was written:

```python
# What a GLB holds, read from its JSON chunk without Blender.
#   python3 scripts/glb_report.py exports/house.glb
import json, struct, sys

with open(sys.argv[1], "rb") as f:
    magic, _, _ = struct.unpack("<4sII", f.read(12))
    size, kind = struct.unpack("<II", f.read(8))
    if magic != b"glTF" or kind != 0x4E4F534A:
        raise SystemExit("not a GLB")
    g = json.loads(f.read(size))
acc = g.get("accessors", [])
copies = {}                                          # how many nodes draw each mesh, counting GPU instances
for node in g.get("nodes", []):
    if "mesh" in node:
        gpu = node.get("extensions", {}).get("EXT_mesh_gpu_instancing")
        copies[node["mesh"]] = copies.get(node["mesh"], 0) + (acc[gpu["attributes"]["TRANSLATION"]]["count"] if gpu else 1)
tris = [sum(acc[p["indices"]]["count"] // 3 for p in m["primitives"] if "indices" in p) for m in g.get("meshes", [])]
print("GLB " + json.dumps({
    "meshes": len(tris), "triangles_stored": sum(tris), "triangles_drawn": sum(t * copies.get(i, 0) for i, t in enumerate(tris)),
    "nodes": len(g.get("nodes", [])),
    "materials": {m.get("name"): sorted(k for k in [*m, *m.get("pbrMetallicRoughness", {})] if k.endswith("Texture"))
                  for m in g.get("materials", [])},
    "images": len(g.get("images", [])), "uv": all("TEXCOORD_0" in p["attributes"] for m in g.get("meshes", []) for p in m["primitives"]),
    "animations": [a.get("name") for a in g.get("animations", [])], "skins": len(g.get("skins", [])),
    "extensions": g.get("extensionsUsed", [])}))
```

Compare `triangles_drawn` with the scene's evaluated triangles: fewer means a modifier was not applied or
instances were dropped. Rigs, skins, and animation in exported files are in animation.md.

## Clean hard surfaces

**Booleans: MANIFOLD, then count.** Non-manifold edges of the result, as evaluated:

| Case | MANIFOLD | EXACT | FLOAT |
|---|---|---|---|
| a cutter whose top lies in the base's top | 0 | 0 | 4, and 3% less volume |
| 12 holes through a 64-sided tube, one modifier over a collection | 0, 0.058 s | 0, 1.41 s | 1,631, 12% less volume |

MANIFOLD and EXACT gave the same volume; MANIFOLD was 24 times faster. Count after every boolean, as
modeling.md's measuring snippet does.

**Bevel with hardened normals.** On a smooth-shaded box with a 20 mm, 3-segment Bevel, the corner normals
inside its big flat faces leaned up to 10.56°, a visible smear. `harden_normals = True` on the Bevel brought
it to 0.03°; a Weighted Normal modifier alone (`keep_sharp = True`) to 0.23°. Use both:

```text
bevel = obj.modifiers.new("Bevel", "BEVEL"); bevel.width, bevel.segments, bevel.limit_method, bevel.harden_normals = 0.02, 3, "ANGLE", True
obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = True     after the Bevel; faces smooth-shaded
```

**Apply scale before a bevel.** A 0.02 m Bevel on a cube scaled (2, 1, 0.25) and not applied came out 40 mm
wide along X and 5 mm along Z; applied, 20 mm both ways (modeling.md has the call).

**Caps of quads under Subdivision.** A cylinder's n-gon caps (the default of `primitive_cylinder_add` and
`bmesh.ops.create_cone`) subdivide slowly and dome. A 64-sided cylinder at Subdivision level 2:

| Caps | First evaluation | Faces | Top |
|---|---|---|---|
| one 64-sided face each | 0.435 s | 1,536 | sunk 6.3 mm below the cap's height, no flat area |
| a fan of triangles (`bmesh.ops.poke`) | 0.208 s | 2,560 | a 64-edge pole, no flat area |
| an inset ring around a 64-sided face | 0.397 s | 3,584 | flat to 65% of the radius |
| an inset ring around a grid of quads | 0.003 s | 11,264 | flat to 85% of the radius |

```python
import bpy, bmesh

def quad_caps(ob, ring=0.05):
    """Replace each n-gon cap with a ring of quads around a grid of quads (sides a multiple of 4)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.inset_individual(bm, faces=[f for f in bm.faces if len(f.verts) > 4], thickness=ring, use_even_offset=True)
    bm.verts.index_update(); caps = [f for f in bm.faces if len(f.verts) > 4]
    rims = [{v.index for v in f.verts} for f in caps]
    bmesh.ops.delete(bm, geom=caps, context="FACES_ONLY")
    bm.to_mesh(ob.data); bm.free()
    vl = bpy.context.view_layer; vl.update()
    for o in bpy.context.scene.objects: o.select_set(False)
    vl.objects.active = ob; ob.select_set(True)
    for rim in rims:                                    # one rim at a time: fill_grid bridges two selected rims instead
        for v in ob.data.vertices: v.select = v.index in rim
        for e in ob.data.edges: e.select = set(e.vertices) <= rim
        for f in ob.data.polygons: f.select = False
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.fill_grid(span=len(rim) // 4)     # returns FINISHED even when nothing was selected
        bpy.ops.object.mode_set(mode="OBJECT")
```

Run on 32, 48, and 64 sides it left no face over four sides and no open edge. Count open edges after it:
`fill_grid` with nothing selected, and `bmesh.ops.grid_fill` given one rim, both make no faces and say
nothing.

## Levels of detail and weight

**Decimate's ratio counts triangles.** On a head of 62,976 triangles (31,488 quads), COLLAPSE at 0.5, 0.25,
and 0.1 gave 31,488, 15,744, and 6,296 triangles, exactly the ratio, while the face count fell only to 63%,
39%, and 18%. Each took under 0.6 s, and the UV map stayed. Two other modes:

- **DISSOLVE** (planar, `angle_limit` 5°) took a box subdivided to 1,452 triangles back to 12; COLLAPSE 0.1
  left 144 on the same box. Use it on flat hard-surface parts.
- **UNSUBDIV** with 2 iterations gave back 7,872 quads from the head's 31,488: the cage of a subdivided mesh.

```text
low = bpy.data.objects.new(f"{src.name} LOD1", src.data); src.users_collection[0].objects.link(low)
d = low.modifiers.new("Decimate", "DECIMATE"); d.decimate_type, d.ratio = "COLLAPSE", 0.25     a quarter of the triangles
```

**Repeat a thing as instances, never copies.** 500 rocks of 320 triangles, written to GLB and read with
`glb_report.py`:

| Placement | Export arguments | GLB | What it holds |
|---|---|---|---|
| copies (`mesh.copy()` each) | `export_apply=True` | 11.6 MB | 500 meshes |
| one mesh shared by 500 objects | the same | 95 kB | 1 mesh, 500 nodes |
| the same, parented to one empty | `export_gpu_instances=True` | 45 kB | 1 node, `EXT_mesh_gpu_instancing` |
| 500 empties instancing a collection | `export_apply=True` | 111 kB | 1,001 nodes, one the source rock |
| Geometry Nodes, Instance on Points | `export_apply=True` | 25 kB | **no rocks**: only the source rock |
| the same | `export_gn_mesh=True` | 93 kB | 500 rocks, 502 nodes |
| the same | `export_gn_mesh=True, export_gpu_instances=True` | 68 kB | 500 rocks in 2 nodes |

- **The source ships too.** The rock that the instances copy, kept in a collection excluded from the view
  layer, was written at its own place by both exports that used it. `use_visible=True` left it out, and so
  did `hide_render` on it with `use_renderable=True`.
- `export_gpu_instances` needs a parent empty for shared meshes; GN instances qualify as they are. Whether
  an engine reads the extension was not tried here.

## What each format keeps

One scene: a beveled cube with weighted normals, a UV map, and a picture for its color; a cube under
Subdivision; a plane with 9 Geometry Nodes instances. Each export's folder was moved elsewhere, as a file is
when it is sent, and read back (a GLB by `glb_report.py`, the rest imported into an empty scene):

| Format | Defaults that lose work | Arguments used | Read back with them |
|---|---|---|---|
| GLB | `export_apply=False`: 32 triangles of 560, bevel and subdivision gone; GN instances dropped | `export_apply=True, export_gn_mesh=True, use_visible=True` | all 560 drawn, UVs, the picture inside |
| FBX | the picture as a path on this machine, not in the file; no smoothing groups (`mesh_smooth_type="OFF"`) | `path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE"` | modifiers applied, UVs, the picture packed; GN instances lost either way |
| USD | the Subdivision cage, not its surface (`export_subdivision="BEST_MATCH"`); pictures in a `textures/` folder beside the file | a `.usdz` path (one file, pictures inside) and `export_subdivision="TESSELLATE"` | the surface, UVs, the picture; GN instances arrive as empty meshes |
| OBJ | the `.mtl` names the picture by its path on this machine | `path_mode="COPY"`, and send the `.obj`, `.mtl`, and picture together | modifiers applied, UVs, GN instances as separate objects, the picture, roughness |
| STL | units (meters unless `global_scale=1000.0`), UVs, materials | | modifiers and GN instances, all 560 triangles |

- **FBX and USD lose Geometry Nodes instances.** A Realize Instances node before the tree's Group Output
  made them mesh: 180 triangles written, 180 read back from each. Applying a tree that ends in instances
  fails with "Evaluated geometry from modifier does not contain a mesh".
- **An import is the read-back for FBX, USD, and OBJ:** `bpy.ops.wm.read_factory_settings(use_empty=True)`,
  the importer of modeling.md, then count triangles, UV layers, and pictures whose file exists.
- **A GLB keeps Geometry Nodes instances** when written by modeling.md's `export_glb.py`, which selects
  from the view layer and passes `export_gn_mesh=True`.

## Hair and fur as curves

**From the node assets that ship with Blender.** The hair object needs the surface active and selected; the
assets are appended from Blender's own files (`system_resource` with a file in `path=` returns an empty
string, so join the path); their inputs are set through the identifier with `getattr` (scripting.md):

```python
import os
import bpy

lib = os.path.join(bpy.utils.system_resource("DATAFILES"), "assets", "nodes", "procedural_hair_node_assets.blend")
with bpy.data.libraries.load(lib) as (src, dst):
    dst.node_groups = [n for n in src.node_groups if n in ("Generate Hair Curves", "Interpolate Hair Curves", "Set Hair Curve Profile")]
with bpy.context.temp_override(active_object=head, object=head, selected_objects=[head]):
    bpy.ops.object.curves_empty_hair_add(location=head.location)    # head: active and selected, with a UV map
hair = bpy.context.view_layer.objects.active


def node_asset(obj, group, **values):
    """Add a node asset as a modifier and set its inputs by their interface names, through the identifier."""
    mod = obj.modifiers.new(group, "NODES"); mod.node_group = bpy.data.node_groups[group]
    ident = {i.name: i.identifier for i in mod.node_group.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}
    for name, value in values.items():
        getattr(mod.properties.inputs, ident[name]).value = value   # fetch .inputs again after any interface change
    obj.update_tag()                                                 # without it the evaluated hair is stale
    return mod


node_asset(hair, "Generate Hair Curves", **{"Hair Length": 0.08, "Density": 3000.0, "Hair Material": hair_material})
node_asset(hair, "Interpolate Hair Curves", Density=60000.0)
node_asset(hair, "Set Hair Curve Profile", Radius=0.0003)
```

- **Set "Hair Material" on Generate Hair Curves.** The hair rendered in it while `hair.data.materials` stayed
  empty. `hair_material` is a material whose surface is a Principled Hair BSDF (`parametrization = "COLOR"`).
- **The defaults are not hair:** Density 10 a square meter, Hair Length 1 m, Radius 0.01 m. On a head of
  10 cm radius, 3,000 guides a square meter gave 382 curves, and Interpolate at 60,000 gave about 7,480
  curves and 89,800 points. Without Set Hair Curve Profile the strands rendered as thick as wool; with
  Radius 0.3 mm (it tapers to a median of 0.15 mm) they read as hair.
- **`Hair Dynamics`** is added with the hair object and pinned last (`use_pin_to_last`), so each asset added
  goes above it.
- **A render of hair** needs Cycles, the material, and the radius. Look at it with a glimpse
  (`selkies-modal-blender-tool render FILE`). EEVEE was not run.

**From arrays,** for strands placed by a script: 400 strands of 5 points built and rendered with no node:

```text
hc = bpy.data.hair_curves.new("Fur"); hc.add_curves([5] * 400)                 400 curves of 5 points
hc.attributes["position"].data.foreach_set("vector", points.ravel())           points: (400, 5, 3) float32, root first
radius = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); radius.data.foreach_set("value", r)
hc.materials.append(hair_material); fur = bpy.data.objects.new("Fur", hc)       here the data's material is the one used
```

## Shaping without Sculpt Mode

**Sculpt Mode does not work with no window.** `mode_set(mode="SCULPT")` returned `{'FINISHED'}`; then
`sculpt.mesh_filter` and `object.voxel_remesh` each ended Blender with a segmentation fault (exit 139), and
`sculpt.brush_stroke` failed its poll. Shape with modifiers instead.

- **Apply scale before a voxel remesh.** On a cube scaled (1, 0.8, 2) and not applied, a 50 mm voxel made
  edges up to 100 mm long (2,646 faces); applied, every edge was 50 mm or less (3,830 faces).
- **Remesh drops vertex groups.** A Displace limited to a vertex group, after a Remesh modifier, moved
  nothing anywhere; with the Remesh off it moved the top 17.5 mm and the bottom 0. To mask detail on a
  remeshed form, apply the remesh first (`bpy.ops.object.voxel_remesh()`), then make the group.
- **Multiresolution** subdivides by operator under `bpy.context.temp_override(object=ob, active_object=ob)`:
  `bpy.ops.object.multires_subdivide(modifier="Multires", mode="CATMULL_CLARK")` three times gave 3 levels.

A lumpy stone from a box of 1 x 1 x 0.6 m, as run (11,232 faces):

```text
bpy.ops.object.transform_apply(scale=True)                                       active and selected
r = ob.modifiers.new("Remesh", "REMESH"); r.mode, r.voxel_size = "VOXEL", 0.08   an even base of quads
s = ob.modifiers.new("Subdivision", "SUBSURF"); s.levels = s.render_levels = 2
tex = bpy.data.textures.new("Lumps", "CLOUDS"); tex.noise_scale = 0.3
d = ob.modifiers.new("Lumps", "DISPLACE"); d.texture, d.texture_coords, d.strength = tex, "LOCAL", 0.08
ob.modifiers.new("Relax", "CORRECTIVE_SMOOTH")                                  softens the displaced faces
```

Look at it with a glimpse. Displaced detail leaves Blender as triangles: for a game or a page, bake it onto a
simpler copy with `bake_maps.py --from`, and run `export_check.py` on what goes.
