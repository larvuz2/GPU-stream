<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Scripts that are fast and right on 5.2.4

What a script that builds or changes a scene needs on Blender 5.2.4: the API that changed since 4.x, data
written in bulk, operators with no window, Geometry Nodes from Python, the node assets Blender ships, volumes
and signed distance fields, attributes a shader reads, local extensions, and what crashes. Every line was run
on Blender 5.2.4 with no window (`blender -b`) on a 4-core machine with no GPU; nothing was run in the
Blender on the Screen, so what an operator does there is not claimed here.

**A person's script, or a slow one, is not rewritten first**: `selkies-modal-blender-tool run SCRIPT
--glimpse` (the `blender` skill) does the slow operators through the data API itself and stops at 60 s
with what was made saved and the slowest step named.

## What an older script gets wrong

Most Blender Python you remember is 4.x. Each line was probed on 5.2.4: the old form on the left raises an
error on 5.2.4 unless the line says **silent** (it runs and changes nothing).

```text
action.fcurves, action.groups              -> action.layers[0].strips[0].channelbag(slot).fcurves (animation.md)
mat.use_nodes = True / False               -> nothing: a new material has its nodes. silent, and False is ignored
scene.use_nodes = True; scene.node_tree    -> a "CompositorNodeTree" group in scene.compositing_node_group.
                                              use_nodes is silent (no tree appears); node_tree raises
Principled "Emission", "Subsurface"        -> "Emission Color" + "Emission Strength", "Subsurface Weight"
Principled "Specular"                      -> "Specular IOR Level"
ShaderNodeTexMusgrave                      -> Noise Texture, noise_type "FBM", "RIDGED_MULTIFRACTAL", ...
render.engine = "BLENDER_EEVEE_NEXT"       -> "BLENDER_EEVEE"; eevee.use_bloom and use_gtao are gone (rendering.md)
image_settings.file_format = "FFMPEG"      -> image_settings.media_type = "VIDEO" first, then the format
mesh.use_auto_smooth, calc_normals_split() -> mesh.set_sharp_from_angle(angle=...), mesh.corner_normals
edge.bevel_weight, edge.crease             -> EDGE float attributes "bevel_weight_edge", "crease_edge"
boolean.solver = "FAST"                    -> "FLOAT", "EXACT", or "MANIFOLD"
node_group.inputs.new(type, name)          -> node_group.interface.new_socket(name, in_out="INPUT", socket_type=...)
socket_type="NodeSocketFloatDistance"      -> "NodeSocketFloat", then item.subtype = "DISTANCE"
modifier["Socket_2"] = v                   -> getattr(modifier.properties.inputs, "Socket_2").value = v
key path 'modifiers["M"]["Socket_2"]'      -> 'modifiers["M"].properties.inputs.Socket_2.value' (a hand-made F-curve: silent)
Random Value inputs["Min_001"]             -> inputs["Min"]: one socket per role, its type follows data_type
import_scene.obj, export_mesh.stl, import_mesh.ply   -> wm.obj_import, wm.stl_export, wm.ply_import
import_image.to_plane, wm.collada_export   -> image.import_as_mesh_planes; Collada is gone
object.gpencil_add                         -> object.grease_pencil_add
bpy.ops.x.y(override_dict, ...)            -> with bpy.context.temp_override(...): bpy.ops.x.y(...)
bpy.context.active_object = ob             -> bpy.context.view_layer.objects.active = ob (context is read-only)
import bgl; import pyopenvdb               -> gpu; bpy.utils.expose_bundled_modules(), then import openvdb
scene["cycles"]["samples"]                 -> scene.cycles.samples
scene.sequence_editor.sequences            -> scene.sequence_editor.strips
```

**`hasattr(bpy.ops.x, "y")` is always true**, also for `import_scene.obj`, which raised "could not be found"
when called. `get_rna_type()` raises `KeyError` for an operator that is not registered:

```text
def op_exists(op):                                         op_exists("wm.obj_import") -> True
    mod, name = op.split(".")                              op_exists("import_scene.obj") -> False
    try: getattr(getattr(bpy.ops, mod), name).get_rna_type(); return True
    except KeyError: return False
```

A factory scene renders with EEVEE, `cycles.samples` 4096, AgX, at 1920 x 1080: set all four. Python is
3.13.13 with NumPy 2.3.4.

## Data in bulk: NumPy and `foreach_set`

**Never loop in Python over vertices, attribute values, keys, or many objects.** Make a NumPy array and write
it with one `foreach_set`; read with `foreach_get` into an array of the right size. Make objects with
`bpy.data.objects.new` and link them; copies of one shape share one mesh. A terrain from arrays:

```python
# A 20 m terrain of 200 x 200 quads from NumPy, with a height attribute and a color attribute, in one call each.
import bpy, json
import numpy as np

old = bpy.data.objects.get("Terrain")
if old:
    bpy.data.meshes.remove(old.data)                      # removes the object with its mesh
n = 201                                                   # vertices per side
x, y = np.meshgrid(np.linspace(-10, 10, n), np.linspace(-10, 10, n))
z = 0.6 * np.sin(x / 3) * np.cos(y / 4)
co = np.c_[x.ravel(), y.ravel(), z.ravel()].astype(np.float32)
i = np.arange(n * n).reshape(n, n)
quads = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4).astype(np.int32)

me = bpy.data.meshes.new("Terrain")
me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.ravel())
me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
me.update(calc_edges=True)
me.attributes.new("height", "FLOAT", "POINT").data.foreach_set("value", z.ravel().astype(np.float32))
t = (z.ravel() - z.min()) / np.ptp(z)                     # 0 in the hollows, 1 on the tops
rgba = np.c_[0.25 + 0.4 * t, 0.35 + 0.2 * t, 0.2 + 0.1 * t, np.ones_like(t)].astype(np.float32)
me.color_attributes.new("ground", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())   # linear values
me.shade_smooth()
ob = bpy.data.objects.new("Terrain", me)
bpy.context.scene.collection.objects.link(ob)
pos = np.empty(len(me.vertices) * 3, np.float32)
me.attributes["position"].data.foreach_get("vector", pos)    # the fastest read of positions
print(json.dumps({"object": ob.name, "vertices": len(me.vertices), "faces": len(me.polygons),
                  "size": [round(float(v), 2) for v in np.ptp(pos.reshape(-1, 3), axis=0)], "invalid": me.validate()}))
```

Run with no window it printed `{"object": "Terrain", "vertices": 40401, "faces": 40000, "size": [20.0, 20.0,
1.2], "invalid": false}`; a second run left one `Terrain` and one mesh. Measured back to
back in one process, in two runs:

| Job | Python loop | Bulk | Faster |
|---|---|---|---|
| a 300 x 300 grid: `from_pydata` against `foreach_set` | 133 ms | 41 ms | 3.2 to 3.3 times |
| a float attribute on 90,000 points | 71 ms | 0.02 ms | about 3,500 times |
| move 90,000 vertices in z (`position` read and written) | 78 ms | 0.18 ms | 440 to 460 times |
| read 90,000 positions: `vertices` `"co"` | 52 ms | 2.2 ms | 23 to 25 times |
| read 90,000 positions: `attributes["position"]` | 52 ms | 0.07 ms | 740 to 770 times |
| 300 cubes: `primitive_cube_add` against `objects.new` | 1.4 to 1.5 s | 3.4 ms | 410 to 430 times |
| 3,000 keys: `keyframe_insert` against `foreach_set("co")` | 200 ms | 1 ms | 210 to 230 times |

```text
attr.data.foreach_set("value" | "vector" | "color", a.ravel())   flat arrays; "color" is linear, "color_srgb" display
me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv)      one (u, v) per loop; a FLOAT2 CORNER attribute
fc.keyframe_points.add(n); fc.keyframe_points.foreach_set("co", np.c_[frames, values].ravel()); fc.update()
fc.keyframe_points.foreach_set("interpolation", np.ones(n, np.int32))     1 is LINEAR
pc = bpy.data.pointclouds.new("Cloud"); pc.resize(n)              then attributes["position"]; add "radius" yourself
cv = bpy.data.hair_curves.new("Strands"); cv.add_curves([8] * 500); cv.position_data.foreach_set("vector", p)
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2.0)   size is half the width: a 4 m grid
```

An array of the wrong length raises `RuntimeError: internal error setting the array`. 0.5 written to
`color_srgb` reads 0.214 in `color`.

**An operator is fine for a handful of things.** A primitive operator cost about 5 ms a call: ten are nothing,
a thousand are five seconds, each left selected and active. The loop over vertices is what costs.

## Operators with no window

With no window `bpy.context.area` and `space_data` are `None`, nothing is active until a script makes it
so, and an operator in the wrong context may still return `{'FINISHED'}`: **check what it did, not what it
returned.** Give an object-mode operator its context with `temp_override`, which leaves the selection as it
was; without it, `shade_auto_smooth()` with nothing active returned `{'FINISHED'}` and added nothing.

```text
ov = dict(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob])
with bpy.context.temp_override(**ov):
    bpy.ops.object.shade_auto_smooth()                     adds a "Smooth by Angle" NODES modifier
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.modifier_apply(modifier="Bevel")         a wrong name returns {'CANCELLED'} and raises nothing
    bpy.ops.object.convert(target="MESH")
with bpy.context.temp_override(object=a, active_object=a, selected_objects=[a, b], selected_editable_objects=[a, b]):
    bpy.ops.object.join()                                   b is gone, a holds both
```

**Edit mode needs the object really active and selected.** Under `temp_override(object=ob, ...)`,
`mode_set(mode="EDIT")` returned `{'FINISHED'}`, the object stayed in OBJECT mode, and every mesh operator
after it failed its poll, even with `edit_object` in the override:

```text
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
if ob.mode != "EDIT": raise RuntimeError(f"{ob.name} did not enter Edit Mode")
bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.bevel(offset=0.05, segments=2)
bpy.ops.object.mode_set(mode="OBJECT")                     ob.data shows edit-mode changes only after this
```

The beveled cube read 8 vertices in `ob.data` in Edit Mode, 56 back in OBJECT mode. UVs: surfaces.md.

| Operator, with no window | What happened |
|---|---|
| `shade_auto_smooth`, `transform_apply`, `modifier_apply`, `join`, `convert` | work under `temp_override` |
| `mode_set("EDIT")`, `mesh.select_all`, `mesh.bevel`, `uv.smart_project` | work, object active and selected |
| `mesh.primitive_*_add`, `object.voxel_remesh` | work |
| `render.opengl` | raises: no OpenGL context |
| `node.add_node` | poll fails: use `tree.nodes.new(...)` |
| `ed.undo_push`, `ed.undo` | the push returns FINISHED; undo fails its poll |
| `mode_set("SCULPT")`, `sculpt.dynamic_topology_toggle`; `sculpt.brush_stroke` | work; poll fails |
| `sculpt.mesh_filter` | **crashes Blender** (segmentation fault) |

**Never call a sculpt operator.** A sculpted bump is a falloff along the vertex normals in NumPy, written with
`foreach_set`; a Displace or Smooth modifier, `object.voxel_remesh`, or the SDF meshing below do the rest.

**Print with `flush=True` in a script that might crash.** When Blender crashed, every line a plain `print`
had written was lost from the log; with `print(..., flush=True)` every line before the crash was there.
Save before running such a script.

## Geometry Nodes from Python

A group with a typed interface, on a modifier, its inputs set by identifier and one of them keyed. Run it
after the terrain script:

```python
# Pebbles scattered on Terrain by a Geometry Nodes group built here; Density keyed from 2 to 20 per m² over 24 frames.
import bpy, json

def gn_inputs(mod):
    """Interface name -> identifier (Socket_2, ...) of a Geometry Nodes modifier's inputs."""
    return {i.name: i.identifier for i in mod.node_group.interface.items_tree
            if i.item_type == "SOCKET" and i.in_out == "INPUT"}

def gn_set(obj, mod, **values):
    """Set inputs by interface name, then tag the object so its evaluated result is not stale."""
    ident = gn_inputs(mod)
    for name, value in values.items():
        getattr(mod.properties.inputs, ident[name]).value = value     # fetch properties.inputs fresh every time
    obj.update_tag()

def pebble_group():
    if "Pebbles" in bpy.data.node_groups:                          # a second run replaces the group
        bpy.data.node_groups.remove(bpy.data.node_groups["Pebbles"])
    ng = bpy.data.node_groups.new("Pebbles", "GeometryNodeTree")
    ng.is_modifier = True
    io = ng.interface
    io.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")    # receives the object's mesh
    io.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    d = io.new_socket("Density", in_out="INPUT", socket_type="NodeSocketFloat")
    d.default_value, d.min_value, d.max_value = 5.0, 0.0, 500.0
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces")
    rock = N.new("GeometryNodeMeshIcoSphere"); rock.inputs["Radius"].default_value = 0.04
    inst = N.new("GeometryNodeInstanceOnPoints")
    join = N.new("GeometryNodeJoinGeometry")
    L.new(gi.outputs["Geometry"], dist.inputs["Mesh"])
    L.new(gi.outputs["Density"], dist.inputs["Density"])
    L.new(dist.outputs["Points"], inst.inputs["Points"])
    L.new(rock.outputs["Mesh"], inst.inputs["Instance"])
    L.new(gi.outputs["Geometry"], join.inputs["Geometry"])            # keep the terrain itself
    L.new(inst.outputs["Instances"], join.inputs["Geometry"])
    L.new(join.outputs["Geometry"], go.inputs["Geometry"])
    return ng

scene = bpy.context.scene
terrain = bpy.data.objects["Terrain"]
for m in [m for m in terrain.modifiers if m.name == "Pebbles"]:
    terrain.modifiers.remove(m)
terrain.animation_data_clear()
mod = terrain.modifiers.new("Pebbles", "NODES")
mod.node_group = pebble_group()
path = f'modifiers["{mod.name}"].properties.inputs.{gn_inputs(mod)["Density"]}.value'
for frame, density in ((1, 2.0), (24, 20.0)):
    gn_set(terrain, mod, Density=density)
    terrain.keyframe_insert(path, frame=frame)

counts = {}
for frame in (1, 12, 24):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    counts[frame] = sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == terrain)
print(json.dumps({"path": path, "instances by frame": counts}))
```

Run with no window it printed `{"path": "modifiers[\"Pebbles\"].properties.inputs.Socket_2.value",
"instances by frame": {"1": 810, "12": 4172, "24": 8010}}`, the same on a second run. What it rests on:

- **An input is read and written only as `getattr(modifier.properties.inputs, identifier).value`.**
  `modifier["Socket_2"] = v` raises `TypeError`; `modifier.properties.inputs["Socket_2"]` is a raw group whose
  `.value` raises `AttributeError`; a name (`"Density"`) raises `AttributeError`. Identifiers come in
  creation order (`Socket_0`, `Socket_2`, ...): read them from `interface.items_tree`, never guess.
- **Tag the object after setting an input** (`obj.update_tag()`). Without it the evaluated result kept the
  old value (160 instances after setting density 20, 30, and 40); `view_layer.update()` and `frame_set()`
  did not refresh it; after `update_tag()` it was right (800 at density 50).
- **Never hold `modifier.properties.inputs` across a change of the group's interface.** Kept in a variable
  and used after `interface.new_socket` and an evaluation, it crashed Blender; fetched again, it read fine.
- **A menu input takes its display string** (`"Collection"`, `"Circle"`); a wrong one raises `TypeError`
  listing the choices.
- **Animate an input on its path**, with `keyframe_insert(path, frame=f)` or `driver_add(path)` (a driver
  `a * 100` on a property of 0.5 gave 800 instances, 400 at 0.25). An F-curve made by hand on the 4.x path
  `modifiers["M"]["Socket_2"]` is accepted, reads `is_valid` True, and moves nothing.
- **Link by socket name where names are unique.** Math repeats its: `inputs["Value"]` is the first input,
  `inputs["Value_001"]` or `inputs[1]` the second. A Mix node set to `RGBA` resolves `inputs["A"]` to color.

**Instances are not in the mesh.** A tree that ends in instances (Instance on Points, Scatter on Surface, a
collection) leaves the evaluated mesh as the base geometry. A 4 m plane with 800 spheres instanced on it:

| Reader | What it saw |
|---|---|
| `evaluated_get(dg).to_mesh()`, `bmesh.from_object` | 4 vertices: the plane |
| evaluated `dimensions` | 4 x 4 x 0 m; with Realize Instances 4.08 x 4.08 x 0.1 m |
| `depsgraph.object_instances`, `instances_pointcloud()` | 800 |
| a GLB written with the default `export_gn_mesh=False` | the plane alone, 852 bytes, no warning |

With `export_gn_mesh=True` the GLB held every instance as an object sharing one mesh (surfaces.md);
`health` names the objects whose instances a GLB would leave out. Realize Instances in the tree when the
result must be one mesh to measure or print.

```text
[i.object.name for i in dg.object_instances if i.is_instance]   copy inside the loop: a kept item raises ReferenceError
geometry = obj.evaluated_get(dg).evaluated_geometry()            hold it: chained, the cloud raised ReferenceError
cloud = geometry.instances_pointcloud()                          "instance_transform" (FLOAT4X4) per instance; its
m.reshape(-1, 4, 4)[:, 3, :3]                                    translations; the cloud's "position" held garbage
```

To look at a scatter, save and run `render` for a glimpse; for a keyed input, `sheet` first.

## Node assets that ship with Blender

Blender's own `assets/nodes/` folder (under `bpy.utils.system_resource("DATAFILES")`) holds node groups that
append with no network. `geometry_nodes_essentials.blend` has Scatter on Surface, Array, Instance on
Elements, Randomize Transforms, Curve to Tube, Smooth Geometry, Displace Geometry, and selections; hair,
dynamics, compositing, and shading groups have files of their own. Stones from a collection of three on the
terrain, with `gn_set` from the pebble script:

```text
def node_asset(blend, group):
    if group not in bpy.data.node_groups:
        path = os.path.join(bpy.utils.system_resource("DATAFILES"), "assets", "nodes", blend)
        with bpy.data.libraries.load(path) as (source, target): target.node_groups = [group]
    return bpy.data.node_groups[group]
mod = terrain.modifiers.new("Stones", "NODES")
mod.node_group = node_asset("geometry_nodes_essentials.blend", "Scatter on Surface")
gn_set(terrain, mod, **{"Instance Type": "Collection", "Collection": stones, "Pick Instance": True,
                        "Density": 0.5, "Seed": 3, "Randomize": True, "Randomize Scale": 0.5})
```

It placed 200 stones, 60, 81, and 59 of each shape.

- **Set `Pick Instance` with a collection.** Without it each point took the whole collection: 600 stones,
  three inside each other at each of 200 places.
- **Untouched, the asset makes placeholders**: with no Object or Collection it put a small 8-vertex shape at
  each point (16 on 16 m², at the default density of 1 per m²).
- **The source collection can be hidden** from render and viewport (`stones.hide_render = True`): its stones
  still rendered as instances.
- The assets' inputs are long lists: print `gn_inputs(mod)` before setting any.

## Volumes and signed distance fields

**A shape from a formula** goes through OpenVDB, which ships inside Blender's Python, and Volume to Mesh:

```python
# A watertight blob from a signed distance function in NumPy: an OpenVDB grid, a Volume object, Volume to Mesh.
import bpy, bmesh, json, os
import numpy as np

bpy.utils.expose_bundled_modules()                         # makes Blender's own openvdb importable
import openvdb as vdb

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
path = os.path.join(P, "volumes", "blob.vdb"); os.makedirs(os.path.dirname(path), exist_ok=True)
for name in ("Blob", "Blob volume"):
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name])
vox, lo = 0.02, np.array([-1.0, -0.7, -0.7])               # meters per voxel (cost and detail); the grid's corner
x, y, z = np.meshgrid(*(lo[k] + vox * np.arange(n) for k, n in enumerate((100, 70, 70))), indexing="ij")
a = np.sqrt((x + 0.35) ** 2 + y ** 2 + z ** 2) - 0.5        # sphere r 0.5 at x = -0.35
b = np.sqrt((x - 0.35) ** 2 + y ** 2 + z ** 2) - 0.4        # sphere r 0.4 at x = +0.35
h = np.clip(0.5 + 0.5 * (b - a) / 0.15, 0, 1)
sdf = b * (1 - h) + a * h - 0.15 * h * (1 - h)              # smooth union, blended over 0.15 m

grid = vdb.FloatGrid(); grid.name = "density"
grid.copyFromArray(np.clip(-sdf, 0, None).astype(np.float32))   # positive inside, 0 outside
grid.transform = vdb.createLinearTransform(voxelSize=vox)
vdb.write(path, grids=[grid])
vol = bpy.data.volumes.get("Blob") or bpy.data.volumes.new("Blob")
vol.filepath = path; vol.grids.load()
source = bpy.data.objects.new("Blob volume", vol)
source.location, source.hide_render = lo, True             # index (0, 0, 0) sits at the object's origin
blob = bpy.data.objects.new("Blob", bpy.data.meshes.get("Blob") or bpy.data.meshes.new("Blob"))
for ob in (source, blob):
    bpy.context.scene.collection.objects.link(ob)
to_mesh = blob.modifiers.new("To Mesh", "VOLUME_TO_MESH")   # on the mesh object, pointing at the volume
to_mesh.object, to_mesh.grid_name, to_mesh.threshold = source, "density", 1e-4

bm = bmesh.new(); bm.from_object(blob, bpy.context.evaluated_depsgraph_get())
co = np.array([v.co for v in bm.verts])
print(json.dumps({"vertices": len(bm.verts), "size": [round(float(v), 3) for v in np.ptp(co, axis=0)],
                  "volume_m3": round(bm.calc_volume(signed=True), 3),
                  "open_edges": sum(1 for e in bm.edges if not e.is_manifold)}))
bm.free()
```

Run with no window it printed `{"vertices": 16764, "size": [1.62, 1.0, 1.0], "volume_m3": 0.802,
"open_edges": 0}` for a shape 1.6 by 1.0 by 1.0 m; a second run replaced it.

- **Store the grid positive inside and 0 outside**; the threshold is then how far inside the surface sits:
  1e-4 gave 1.62 m, 0.1 gave 1.40 m, 0.5 gave nothing. A raw SDF (negative inside) meshed at threshold 0
  came back the right size and **inside out** (signed volume -0.77 m³).
- **Volume to Mesh goes on a mesh object** that points at the volume object: on the volume object
  `modifiers.new(..., "VOLUME_TO_MESH")` returns `None`. There is no `bpy.data.volumes.load`.
- **Index (0, 0, 0) sits at the volume object's origin**: place the object at the grid's corner. The array's
  axes are x, y, z in that order (`indexing="ij"`).

**A fog is not a size.** Mesh to Volume, then Volume to Mesh, in Geometry Nodes gave a 1 m cube back
between 0.900 m (Interior Band Width 0.1, threshold 0.5) and 1.027 m (band 0.03, threshold 0.01): use it for
fog, and the SDF route below for a shape that must keep its size.

**A smooth union of meshes** goes through SDF grids in Geometry Nodes: per object, Object Info into Mesh to
SDF Grid, all into SDF Grid Boolean (Union), then SDF Grid Fillet and Grid to Mesh at threshold 0. A 1 m box
and a 0.6 m sphere at voxel 0.02 came out 1.6 x 1.3 x 1.4 m (exact), with no open edges, in 0.37 s:

```text
union = N.new("GeometryNodeSDFGridBoolean"); union.operation = "UNION"     UNION takes the multi-input "Grid 2"
info = N.new("GeometryNodeObjectInfo"); info.transform_space = "RELATIVE"; info.inputs["Object"].default_value = ob
sdf = N.new("GeometryNodeMeshToSDFGrid"); sdf.inputs["Voxel Size"].default_value = 0.02
L.new(info.outputs["Geometry"], sdf.inputs["Mesh"]); L.new(sdf.outputs["SDF Grid"], union.inputs["Grid 2"])
fillet = N.new("GeometryNodeSDFGridFillet"); fillet.inputs["Iterations"].default_value = 6
to_mesh = N.new("GeometryNodeGridToMesh"); to_mesh.inputs["Threshold"].default_value = 0.0
```

The group has only an output socket; put it on an empty mesh object and hide the parts from render.

**Metaballs merge by name.** `Meta` and `Meta.001` made one surface on `Meta` (1,800 vertices) and none on
`Meta.001`; renamed `Drop`, each had its own 888. Give metaballs names that share no base.

## Attributes and object properties a shader reads

A value per point comes from an attribute; one number for a whole object from a custom property:

```text
me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())
a = nodes.new("ShaderNodeAttribute"); a.attribute_type = "GEOMETRY"; a.attribute_name = "tint"    output "Color"
ob["glow"] = 0.0; ob.keyframe_insert('["glow"]', frame=1)
g = nodes.new("ShaderNodeAttribute"); g.attribute_type = "OBJECT"; g.attribute_name = "glow"      output "Fac"
```

On an emission plate (Cycles, 64 x 32) the halves rendered red and blue as written, black at frame 1 (`glow`
0) and full at frame 10 (`glow` 1); keys from `keyframe_insert` ease (0.417 at frame 5).

**One build, several looks.** Tag objects with a role in the build (`ob["role"] = "sign"`) and make no
materials there; a look is a function from role to material that only swaps `ob.data.materials`. A material
no object holds is dropped on save: give each look's materials `use_fake_user = True` (look.md).

## A local extension, with no network

`bpy.app.online_access` is False, so nothing comes from the extensions site, but an extension written in
the project builds and installs offline. Its folder holds a `blender_manifest.toml` (`schema_version =
"1.0.0"`, `id`, `version`, `name`, `tagline`, `maintainer`, `type = "add-on"`, `blender_version_min =
"5.2.0"`, `license = ["SPDX:GPL-3.0-or-later"]`) and an `__init__.py` with `register()` and `unregister()`:

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; blender --command extension build --source-dir "$P/extensions/count_tools" --output-dir "$P/extensions"
```

It wrote `count_tools-0.1.0.zip`. A script installs and enables it in a running Blender; later Blenders
start with it enabled (under `--factory-startup` only with `--addons bl_ext.user_default.count_tools`):

```text
bpy.ops.extensions.package_install_files(filepath=zip_path, repo="user_default", enable_on_install=True)
bpy.ops.count.objects()                                    its operator ran: {'FINISHED'}
```

## What crashes, and what silently does nothing

**Crashes** (a segmentation fault; what was not saved is lost): `sculpt.mesh_filter` with no window, and
a `modifier.properties.inputs` held across a change of the group's interface.

**Runs and does nothing, with no error:** `mat.use_nodes = False` and `scene.use_nodes = True`; a Geometry
Nodes input set without `obj.update_tag()`; an F-curve made by hand on `modifiers["M"]["Socket_2"]`;
`mode_set(mode="EDIT")` under `temp_override`; `shade_auto_smooth()` with nothing active; `modifier_apply`
with a wrong name (`{'CANCELLED'}`); a GLB of instances without `export_gn_mesh=True`; Scatter on Surface
with a collection and no `Pick Instance`; a metaball whose name shares a base with another (it evaluates
to nothing); a raw SDF meshed at threshold 0 (inside out); a plain `print` before a crash.
