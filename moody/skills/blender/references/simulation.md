<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Simulation: things that fall, drape, flow, and scatter

Rigid bodies, cloth, soft bodies, smoke, fire, and liquid, a Geometry Nodes simulation zone, and particles:
how to set each up from a script, prove that it moved, bake it, turn it into keys, and what it costs. Every
line was run on Blender 5.2.4 with no window, on a 4-core machine with no GPU; times are from that machine
and ratios were measured back to back in one process. Hair dynamics, Dynamic Paint, force fields, and the
windowed Blender were not run. Keys, rigs, and cameras are in animation.md; fog and volumes as a look are in
finishing.md.

## A simulation never jumps

**Setting a frame far from the last one does not run a simulation to it.** Blender computes frame N of a
simulation from frame N-1. `scene.frame_set(36)` straight after opening a file, or a render of `-f 36` on
the command line, gives a wrong picture and no error. One file with every kind, opened fresh and read at
frame 36 two ways:

| Kind | Reached by a jump | Stepped from frame 1 |
|---|---|---|
| Rigid boxes, heights | 1.0, 1.6, 2.2, 2.8: where they started | 0.25, 0.75, 1.25, 0.32: one fell off |
| Cloth over a ball, lowest point | -0.236: through the ball and the floor | 0.246: draped |
| Soft body, lowest point | 1.6: has not moved | 0.013: on the floor |
| Particles over a collider, mean height | 0.001: lying on the floor | 2.669: up after a bounce |
| Simulation zone moving points up 5 cm a frame | 3.1: two steps | 4.8: thirty-six steps |
| Smoke, sum of the density grid | 151.8 | 612.4 |

Particles with no collider came out the same both ways; the collider is what breaks them. A command-line
`-f 30` rendered rigid boxes at their start heights (2.0 to 5.0; stepped, 0.25 to 1.62). The only sign is
`point_cache.info` on cloth and particles, `"... not exact since frame 1"` after a jump; the rigid body
world's says nothing.

**The two fixes.** Step every frame from the start (`for f in range(scene.frame_start, last + 1):
scene.frame_set(f)`), or bake. Once every frame has been set in order, frames can be set in any order and
read right (stepping 1 to 48, then setting 1, then 36, gave the stepped column again).

**A save is not a bake.** Stepped and saved, cloth and smoke came back from the file and read right by a
jump; rigid bodies and simulation zones came back unsimulated.

**What the toolbox does.** It steps unbaked rigid bodies, cloth, soft bodies, particles, fluid domains
(one with nothing baked, or one that keeps its cache as it plays, `REPLAY`), and simulation zones from
their start to the last frame asked before it renders, then renders frames in any order, and `render`
and `sheet` report it: `"simulation": {"stepped_from": 1, "to": 30, "seconds": 0.3}`. `health` notes "The
file has a simulation that is not baked". A stopped `--final` that resumes steps everything again, so
bake before a long one (bake.py).

## Recipes

Each runs on the open file, replaces what it made on a second run, steps the scene's range (1 to 48 here),
and prints one line of JSON that proves the thing moved. Run them from `scripts/` like any other (SKILL.md
recipe 2), saving first. Each sets its cache to the scene's range: **every cache starts at 1 to 250**.

### Rigid bodies: things that fall and stack

```python
# scripts/drop.py: five boxes dropped on a floor; replaced on a second run.
import bpy, json
scene = bpy.context.scene
for old in [o for o in scene.objects if o.name.startswith("Drop ")]:
    bpy.data.objects.remove(old)
bpy.ops.mesh.primitive_plane_add(size=6)
floor = bpy.context.object; floor.name = "Drop Floor"
bpy.ops.rigidbody.object_add(type="PASSIVE")                 # makes the scene's rigid body world on first use
floor.rigid_body.collision_shape = "BOX"
boxes = []
for i in range(5):
    bpy.ops.mesh.primitive_cube_add(size=0.4, location=(0.06 * i, 0.03 * i, 0.5 + 0.45 * i))
    box = bpy.context.object; box.name = f"Drop Box {i}"
    bpy.ops.rigidbody.object_add(type="ACTIVE")
    box.rigid_body.collision_shape = "BOX"                    # the default is CONVEX_HULL
    box.rigid_body.mass, box.rigid_body.friction = 2.0, 0.6
    boxes.append(box)
cache = scene.rigidbody_world.point_cache
cache.frame_start, cache.frame_end = scene.frame_start, scene.frame_end    # the cache defaults to 1 to 250
for frame in range(scene.frame_start, scene.frame_end + 1):              # every frame, in order
    scene.frame_set(frame)
print(json.dumps({"frame": scene.frame_current, "heights": [round(b.matrix_world.translation.z, 3) for b in boxes],
                  "cache": cache.info}))
```

It printed `{"frame": 48, "heights": [0.2, 0.6, 1.0, 1.4, 1.8], "cache": "48 frames in memory (13 KiB)."}`:
five 0.4 m boxes stacked on the floor.

- **Active** falls and is pushed; **passive** stays where it is and is hit (a floor, a table, walls).
  A passive box with `rigid_body.kinematic = True` follows its keys and pushes: one keyed from x -2 to 1
  shoved a resting box to x 1.58.
- **Shape.** Name the form (`BOX`, `SPHERE`, `CYLINDER`, `CAPSULE`). The default, `CONVEX_HULL`, fills every
  hollow: a ball dropped into a ring rested on top of it (z 0.4); with the ring's shape `MESH` it fell
  through the hole. Defaults: mass 1.0 kg, friction 0.5, margin 0.04, 10 substeps a frame.
- **Sleep.** `use_deactivation` and `use_start_deactivated` both True hold a box in the air until something
  hits it: an untouched one stayed at z 1.0; one a falling box struck came down to 0.25.

### Cloth over a collider

```python
# scripts/drape.py: a cloth dropped over a ball; replaced on a second run.
import bpy, json
scene = bpy.context.scene
for old in [o for o in scene.objects if o.name.startswith("Drape ")]:
    bpy.data.objects.remove(old)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(0, 0, 0.5))
ball = bpy.context.object; ball.name = "Drape Ball"
ball.modifiers.new("Collision", "COLLISION")
ball.collision.thickness_outer = 0.01                         # the gap the cloth keeps, in meters
bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=1.6, location=(0, 0, 1.3))
sheet = bpy.context.object; sheet.name = "Drape Sheet"
cloth = sheet.modifiers.new("Cloth", "CLOTH")
cloth.settings.quality = 5                                    # steps a frame; raise it when cloth passes through
cloth.collision_settings.distance_min = 0.01
cloth.point_cache.frame_start, cloth.point_cache.frame_end = scene.frame_start, scene.frame_end
sheet.modifiers.new("Smooth", "SUBSURF").levels = 1           # after the cloth: smooths the folds it made
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
ev = sheet.evaluated_get(bpy.context.evaluated_depsgraph_get())
zs = [(sheet.matrix_world @ v.co).z for v in ev.data.vertices]
print(json.dumps({"frame": scene.frame_current, "lowest": round(min(zs), 3), "highest": round(max(zs), 3),
                  "ball_top": 1.0, "cache": cloth.point_cache.info}))
```

It printed `{"frame": 48, "lowest": 0.206, "highest": 1.017, "ball_top": 1.0, "cache": "48 frames in memory
(2.8 MiB)."}`: the cloth rests 1.7 cm over the top of the ball and hangs to 0.21 m.

- **Everything the cloth must not pass through** carries a Collision modifier, the floor too. Detail is the
  grid's subdivisions; a Subdivision after the Cloth smooths the folds without adding to what is simulated.
  Self-collision is off by default (`cloth.collision_settings.use_self_collision`, not timed here).
- **Pin** an edge with a vertex group of weight 1: `cloth.settings.vertex_group_mass = "pin"`. A curtain
  pinned along its top this way kept its top at 2.5 m for 48 frames.

### Soft body: a thing that squashes and keeps its shape

An icosphere (subdivisions 3, radius 0.4) dropped from 1.2 m on a floor with a Collision modifier:

```text
soft = jelly.modifiers.new("Softbody", "SOFT_BODY")
soft.settings.use_goal = False                       on by default: it held the ball in the air, sagging 7 cm
soft.settings.pull, soft.settings.push, soft.settings.bend = 0.9, 0.9, 2.0     the defaults (0.5, 0.5, 0) slump
soft.point_cache.frame_start, soft.point_cache.frame_end = scene.frame_start, scene.frame_end
```

It landed at frame 16, squashed from 0.8 to 0.74 m, and bounced; with the default stiffness it became a
0.12 m puddle. A wobble that must loop is a spring on keys (animation.md).

### Smoke and fire

`quick_smoke` builds the domain around the source, with the volume material a domain needs to render at all.
It runs with no window when only the selection is overridden:

```python
# scripts/smoke.py: smoke (or fire) rising from a ball; replaced on a second run.
import bpy, json
STYLE = "SMOKE"                                                 # SMOKE, FIRE, or BOTH
scene = bpy.context.scene
for old in [o for o in scene.objects if o.name.startswith("Smoke ")]:
    bpy.data.objects.remove(old)
for old in [m for m in bpy.data.materials if m.name.startswith("Smoke Domain Material")]:
    bpy.data.materials.remove(old)                            # quick_smoke makes a new one each run
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(0, 0, 0.3))
source = bpy.context.object; source.name = "Smoke Source"
with bpy.context.temp_override(selected_objects=[source]):     # not active_object: it adds the domain as active
    bpy.ops.object.quick_smoke(style=STYLE)
domain = bpy.context.view_layer.objects.active; domain.name = "Smoke Domain"
source.hide_render = True                                       # quick_smoke leaves the source visible
settings = domain.modifiers["Fluid"].domain_settings
settings.resolution_max = 32                                    # cells on the longest side
settings.cache_frame_start, settings.cache_frame_end = scene.frame_start, scene.frame_end
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
grid = domain.evaluated_get(bpy.context.evaluated_depsgraph_get()).modifiers["Fluid"].domain_settings
dens = grid.density_grid; flame = grid.flame_grid
print(json.dumps({"frame": scene.frame_current, "domain": [round(d, 2) for d in domain.dimensions], "cells": len(dens),
                  "density_sum": round(sum(dens), 1), "flame_max": round(max(flame), 3) if len(flame) else None,
                  "material": domain.active_material.name}))
```

It printed `{"frame": 48, "domain": [2.5, 2.5, 4.5], "cells": 10368, "density_sum": 327.2, "flame_max": 0.0,
"material": "Smoke Domain Material"}`; with `STYLE = "FIRE"`, `"density_sum": 51.1, "flame_max": 0.957`, and
a small render with no light in the scene showed an orange flame.

- **Read the grids from the evaluated domain**: the original object's are empty.
- **The material** `quick_smoke` makes is a Principled Volume on the Volume output, density 5.0 from the
  `density` attribute, Blackbody Intensity 1.0 for fire. A domain built by hand needs one or renders nothing.
- **The domain is the box the smoke lives in**; `resolution_max` counts cells along its longest side.
  `quick_liquid` also ran this way; the liquid below is built by hand to place the domain exactly.

### Liquid

A domain built by hand, here a 1 m box with its bottom 5 mm under a floor at 0, and a ball of water in it:

```text
domain = bpy.context.object                          a cube of size 1 at (0, 0, 0.495)
fluid = domain.modifiers.new("Fluid", "FLUID"); fluid.fluid_type = "DOMAIN"
settings = fluid.domain_settings
settings.domain_type, settings.resolution_max = "LIQUID", 48
settings.use_mesh = True                             a surface to render, not only particles
settings.cache_frame_start, settings.cache_frame_end = scene.frame_start, scene.frame_end
bsdf.inputs["Transmission Weight"].default_value, bsdf.inputs["IOR"].default_value = 1.0, 1.33    the domain's material
flow = blob.modifiers.new("Fluid", "FLUID"); flow.fluid_type = "FLOW"     a sphere of radius 0.18 at z 0.75
flow.flow_settings.flow_type, flow.flow_settings.flow_behavior = "LIQUID", "GEOMETRY"   its volume, once
blob.hide_render = True
```

With drop.py's frame (remove `Pour ` objects, step, read the evaluated domain), the domain's evaluated mesh
had 30,296 vertices from z 0.011 to 0.551 at frame 48: the water spread over the box's floor. The domain
object becomes the liquid's surface, so its material is the water's.

### A Geometry Nodes simulation zone

A zone carries geometry and any values from one frame to the next; `Delta Time` is the seconds since the
last frame. Points that fall under gravity:

```python
# scripts/zone.py: 121 points falling under gravity in a simulation zone; replaced on a second run.
import bpy, json
scene = bpy.context.scene
for old in [o for o in scene.objects if o.name.startswith("Zone ")]:
    bpy.data.objects.remove(old)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=10, size=1, location=(0, 0, 2))
rain = bpy.context.object; rain.name = "Zone Rain"
tree = bpy.data.node_groups.get("Zone Fall") or bpy.data.node_groups.new("Zone Fall", "GeometryNodeTree")
tree.nodes.clear(); tree.interface.clear()
tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N, L = tree.nodes, tree.links
given, result = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
points = N.new("GeometryNodeMeshToPoints")
start, end = N.new("GeometryNodeSimulationInput"), N.new("GeometryNodeSimulationOutput")
start.pair_with_output(end)
end.state_items.new("VECTOR", "Velocity")                    # a second state carried from frame to frame
gravity = N.new("ShaderNodeVectorMath"); gravity.operation = "SCALE"; gravity.inputs[0].default_value = (0, 0, -9.81)
speed = N.new("ShaderNodeVectorMath"); speed.operation = "ADD"
move = N.new("ShaderNodeVectorMath"); move.operation = "SCALE"
place = N.new("GeometryNodeSetPosition")
L.new(given.outputs[0], points.inputs["Mesh"]); L.new(points.outputs[0], start.inputs["Geometry"])
L.new(start.outputs["Delta Time"], gravity.inputs["Scale"])          # seconds since the last frame
L.new(start.outputs["Velocity"], speed.inputs[0]); L.new(gravity.outputs[0], speed.inputs[1])
L.new(speed.outputs[0], move.inputs[0]); L.new(start.outputs["Delta Time"], move.inputs["Scale"])
L.new(start.outputs["Geometry"], place.inputs["Geometry"]); L.new(move.outputs[0], place.inputs["Offset"])
L.new(place.outputs[0], end.inputs["Geometry"]); L.new(speed.outputs[0], end.inputs["Velocity"])
L.new(end.outputs["Geometry"], result.inputs[0])
rain.modifiers.new("Fall", "NODES").node_group = tree
for frame in range(scene.frame_start, 25):
    scene.frame_set(frame)
ev = rain.evaluated_get(bpy.context.evaluated_depsgraph_get())
geometry = ev.evaluated_geometry()                           # keep it in a name while reading
cloud = geometry.pointcloud                                  # the points; ev.data is an empty mesh
z = (rain.matrix_world @ cloud.attributes["position"].data[0].vector).z    # positions are local
fps = scene.render.fps / scene.render.fps_base
print(json.dumps({"frame": scene.frame_current, "points": len(cloud.points), "z": round(z, 3), "expected": round(2 - 9.81 / fps ** 2 * 23 * 24 / 2, 3)}))
```

It printed `{"frame": 24, "points": 121, "z": -2.701, "expected": -2.701}`: exactly the step-by-step sum.

- **Points are not in `ev.data`**: read `ev.evaluated_geometry().pointcloud` with the geometry held in a name
  (through a temporary it raised `ReferenceError: StructRNA of type PointCloud has been removed`). Positions
  are local: multiply by `matrix_world`. Inputs are set as scripting.md says.

### Cloth from the node asset that ships with Blender

`Cloth Dynamics (Experimental)` in Blender's `geometry_nodes_dynamics_assets.blend` is cloth built as a
simulation zone, and it ran with no window. A 1 m grid (30 by 20) stood upright at z 2, held along its left
edge by a boolean point attribute (`held`, True on that edge; `tree` is the appended group):

```text
lib = os.path.join(bpy.utils.system_resource("DATAFILES"), "assets", "nodes", "geometry_nodes_dynamics_assets.blend")
with bpy.data.libraries.load(lib) as (src, dst): dst.node_groups = ["Cloth Dynamics (Experimental)"]
pin = flag.data.attributes.new("pin", "BOOLEAN", "POINT"); pin.data.foreach_set("value", held)
mod = flag.modifiers.new("Cloth", "NODES"); mod.node_group = tree
ident = {i.name: i.identifier for i in tree.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}
group = getattr(mod.properties.inputs, ident["Pin Group"])
group.type, group.attribute_name = "ATTRIBUTE", "pin"                 the input reads the attribute
flag.update_tag()
```

Stepped to 48, the held edge stayed within 7 mm and the free corner swung from (0.5, 0, 2.5) to (-0.22,
0.08, 1.56). Other inputs (Stretchiness, Bendiness, Substeps, Mass, an Effectors Collection) are in
`tree.interface.items_tree`; two are named Gravity. It is experimental and has no self-collision; colliders
through Effectors and the file's `Hair Dynamics` were not run.

## Baking with no window

A bake computes every frame once and stores it, so any frame then renders right in any order, in any
Blender, and a stopped render resumes without simulating again. **Save the file first**: caches are written
beside it. One script bakes everything in a saved file and saves it:

```python
# scripts/bake.py: bake every simulation of the saved file over the scene's range, then save it.
import bpy, json, time
scene = bpy.context.scene
assert bpy.data.filepath, "save the file first: caches are written beside it"
first, last = scene.frame_start, scene.frame_end
done = {}
for ob in scene.objects:                 # fluids and zones first: the point-cache bake below steps the scene
    for m in ob.modifiers:
        if m.type == "FLUID" and m.fluid_type == "DOMAIN":
            s = m.domain_settings
            s.cache_type = "ALL"         # with REPLAY, the default, a bake keeps frame 1 only and says it is baked
            s.cache_frame_start, s.cache_frame_end = first, last
            s.cache_directory = "//cache/" + bpy.path.clean_name(ob.name)
            began = time.monotonic()
            with bpy.context.temp_override(scene=scene, object=ob, active_object=ob, selected_objects=[ob]):
                bpy.ops.fluid.free_all(); bpy.ops.fluid.bake_all()
            done[ob.name] = {"baked": s.has_cache_baked_data, "seconds": round(time.monotonic() - began, 1),
                             "folder": s.cache_directory}
        elif m.type == "NODES" and any(b.node and b.node.bl_idname == "GeometryNodeSimulationOutput" for b in m.bakes):
            began = time.monotonic()
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob],
                                           selected_editable_objects=[ob]):
                bpy.ops.object.simulation_nodes_cache_bake(selected=True)       # packed into the .blend
            done[ob.name] = {"packed": True, "seconds": round(time.monotonic() - began, 1)}   # a zone has no flag
caches = [scene.rigidbody_world.point_cache] if scene.rigidbody_world else []
for ob in scene.objects:
    caches += [m.point_cache for m in ob.modifiers if m.type in ("CLOTH", "SOFT_BODY")]
    if "Fluid" not in ob.modifiers:                         # a liquid domain's own particles are its cache's
        caches += [p.point_cache for p in ob.particle_systems]
for cache in caches:
    cache.frame_start, cache.frame_end = first, last
if caches:
    began = time.monotonic()
    bpy.ops.ptcache.free_bake_all(); bpy.ops.ptcache.bake_all(bake=True)    # rigid, cloth, soft, particles
    done["point_caches"] = {"baked": all(c.is_baked for c in caches), "seconds": round(time.monotonic() - began, 1)}
bpy.ops.wm.save_mainfile()
print(json.dumps({"range": [first, last], "baked": done}))
```

Run it on the saved file in a Blender with no window, as a job when it may pass four minutes (SKILL.md
recipe 3), then load the result into the window with `bpy.ops.wm.revert_mainfile()` before anything else
there saves over it:

```bash
P="$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}"; selkies-modal-job start bake -- blender -b "$P/shot.blend" --python-exit-code 1 --python "$P/scripts/bake.py"
```

On a file holding drop, drape, smoke, zone, and pour (48 frames) it printed `{"range": [1, 48], "baked":
{"Smoke Domain": {"baked": true, "seconds": 18.2, ...}, "Zone Rain": {"packed": true, "seconds": 1.4},
"Pour Domain": {"baked": true, "seconds": 16.1, ...}, "point_caches": {"baked": true, "seconds": 3.2}}}`.
The smoke's 18.2 s include stepping the unbaked liquid beside it (alone, 0.8 s). Opened in a fresh Blender
and read at frame 48 by a jump, every one read as stepped, the zone included
(-17.211, the exact fall over 47 steps). A Blender that held the file and ran `revert_mainfile()` after the
bake read the baked boxes right.

- **Is it baked?** `point_cache.is_baked` for rigid bodies, cloth, soft bodies, and particles; a domain's
  `domain_settings.has_cache_baked_data`, trustworthy only with `cache_type = "ALL"` (Traps). A zone has no
  flag: open the saved file in a new Blender, jump to the last frame, and compare. A reopened rigid body bake
  reads `"... cache is outdated!"` in `point_cache.info` and still plays right.
- **Where it lands.** Point caches go inside the .blend (1.8 MB above); `cache.use_disk_cache = True` writes
  `blendcache_<file>/<cache.name>_<frame>_00.bphys` beside it. A fluid domain writes its `cache_directory`:
  3.7 MB for 48 frames of smoke at 32, 70 MB for the liquid at 48. A zone packs into the .blend, or with
  `mod.bake_target, mod.bake_directory = "DISK", "//bake_zone"` into that folder.
- **An unsaved file** bakes a disk cache into memory without a word, and a fluid domain's cache goes to a
  folder under `/tmp` that disappears with that Blender.
- **One point cache**: `with bpy.context.temp_override(scene=scene, point_cache=cache):
  bpy.ops.ptcache.bake(bake=True)`.
- **Free a bake before changing anything**: a box moved 5 m after its bake still played at x 0.17; freed and
  stepped, at 5.0. `ptcache.free_bake_all()` (it leaves `.bphys` files on disk), `fluid.free_all()` and
  `object.simulation_nodes_cache_delete(selected=True)` under the overrides of bake.py.
- **Two operators need the window.** `rigidbody.bake_to_keyframes` failed with
  `anim.keyframe_insert_by_name.poll() failed, context is incorrect`, with or without an override: step and
  write the keys yourself (next section). `graph.sound_to_samples` failed the same way; animation.md reads
  a sound into keys.

## A simulation as plain keys

Keys play in any Blender, in any order, with no cache, and go out in glTF and FBX. Rigid bodies become keys
by recording each object's place every frame. This uses `write_keys` from animation.md's `scripts/keys.py`:

```python
# scripts/to_keys.py: replace every active rigid body's simulation with one LINEAR key a frame.
import bpy, json, os, sys, time
import numpy as np
from mathutils import Euler
P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
sys.path.insert(0, os.path.join(P, "scripts"))
from keys import write_keys                                    # animation.md
scene = bpy.context.scene
movers = [o for o in scene.objects if o.rigid_body and o.rigid_body.type == "ACTIVE"]
first, last = scene.frame_start, scene.frame_end
began = time.monotonic()
track = {o.name: np.zeros((last - first + 1, 6), np.float32) for o in movers}
for row, frame in enumerate(range(first, last + 1)):          # every frame in order: the simulation runs
    scene.frame_set(frame)
    for o in movers:
        m = o.matrix_world
        turn = m.to_euler("XYZ", Euler(track[o.name][row - 1, 3:].tolist())) if row else m.to_euler("XYZ")
        track[o.name][row] = (*m.translation, *turn)           # the hint above keeps turns past 180 degrees whole
for o in movers:
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.rigidbody.object_remove()                      # the keys drive it from now on
    o.rotation_mode = "XYZ"
    write_keys(o, "location", range(first, last + 1), [track[o.name][:, k] for k in range(3)])
    write_keys(o, "rotation_euler", range(first, last + 1), [track[o.name][:, k] for k in range(3, 6)])
scene.frame_set(last)
print(json.dumps({"keyed": len(movers), "frames": last - first + 1, "seconds": round(time.monotonic() - began, 2),
                  "heights": [round(o.matrix_world.translation.z, 3) for o in movers],
                  "rigid_left": sum(o.rigid_body is not None for o in movers)}))
```

After drop.py it printed `{"keyed": 5, "frames": 48, "seconds": 0.01, "heights": [0.2, 0.6, 1.0, 1.4, 1.8],
"rigid_left": 0}`. Exported with `export_scene.gltf(use_selection=True, export_animations=True)` (17 kB) and
imported into an empty scene, the five heights at frame 24 matched the source to the millimeter.

- **What it costs**: the stepping, and the simulation itself: to change it, run drop.py again.
- **FBX of several keyed objects**: write it with `bake_anim_use_all_actions=False`. With the default (True)
  the 182 kB file brought every box back moving as the first box (all five at 0.2 at frame 24); with False
  (21 kB) they matched.
- **Cloth, soft bodies, and liquid** change shape, not place, so keys cannot carry them. Alembic does:
  `wm.alembic_export(filepath=..., start=1, end=48, selected=True)` wrote the drape in 4.6 MB, and its import
  played it from a Mesh Sequence Cache. The Subdivision on top was left out (lowest point 0.197 against
  0.206) unless `apply_subdiv=True`, which matched exactly and wrote 72 MB.

## What it costs

On this machine, stepping each case once:

| Case | Frames | Seconds |
|---|---|---|
| Rigid bodies, 5 boxes | 96 | 0.02 |
| Rigid bodies, 100 boxes, 10 / 20 / 40 substeps | 96 | 0.53 / 1.07 / 2.08 |
| Cloth on a ball, 441 / 1,681 / 6,561 vertices, quality 5 | 48 | 1.01 / 2.08 / 8.82 |
| Cloth, 1,681 vertices, quality 10 | 48 | 3.74 |
| Cloth node asset, 651 vertices | 48 | 0.48 |
| Soft body, 642 vertices | 48 | 0.26 |
| Particles, 5,000 | 48 | 0.04 |
| Smoke, resolution 32 / 64 | 24 | 1.61 / 16.45 |
| Liquid, resolution 32 / 64 | 24 | 2.77 / 18.31 |

- Twice the substeps took twice the time; cloth quality 10 took 1.8 times quality 5; four times the cloth's
  vertices took 2.1 and then 4.2 times as long.
- **Mantaflow is the expensive one**: one doubling of the resolution cost 10 times for smoke and 6.6 times
  for liquid. Draft at 32 and go up only when the person wants more detail.
- **A volume renders slowly**: the smoke frame (320 by 180, 8 samples) took 2.05 s, 0.21 s without it.

**Fake it when nothing has to collide**: a few things that fall or bounce (keys or a spring, animation.md),
cloth rippling in a breeze, a churning surface. A Displace modifier whose noise drifts with a keyed empty
needs no cache and reads the same at any frame in any order:

```text
wave = sheet.modifiers.new("Wave", "DISPLACE")        sheet: a 2 m grid of 40 by 40
wave.texture = bpy.data.textures.new("Ripple Noise", "CLOUDS"); wave.texture.noise_scale = 0.6
wave.texture_coords, wave.texture_coords_object = "OBJECT", mover        mover: an empty
wave.strength, wave.mid_level = 0.15, 0.5
mover.keyframe_insert("location", frame=1); mover.location = (2, 1, 0); mover.keyframe_insert("location", frame=48)
```

Three vertices read 0.965, 1.005, 0.95 at frame 30, other heights at frame 10, and the same three again at
frame 30. Simulate where contact is the point: a stack that topples, cloth on furniture, smoke, fire, and
splashing liquid.

## Traps that fail silently

- **A cache shorter than the scene.** Every cache starts at 1 to 250. With caches ending at 24 in a 48-frame
  scene, a falling box and a falling sheet stopped in mid-air at frame 24 (the box at 15.53 m through 48).
  Set each cache's range to the scene's, as the recipes and bake.py do.
- **A smoke domain with no material renders nothing.** The smoke frame without its material came out exactly
  as with the domain hidden (mean 0.2272 both, 0.2297 with it), and `health` reports it as a problem.
  quick_smoke adds one; a domain made by hand needs a Principled Volume on its Volume output.
- **A REPLAY bake.** `fluid.bake_all()` on a domain left at `cache_type = "REPLAY"` returned FINISHED and set
  `has_cache_baked_data`, but wrote frame 1 only: a jump to frame 20 read a density of 216, stepped 890.
  Set `"ALL"` first (bake.py does): it wrote all 24 frames and read 910.
- **A volume box sharing a plane with a floor.** A Principled Volume box (density 0.05) whose bottom sat on
  the floor speckled the floor under it (mean 0.493, spread 0.090), against 0.659 and 0.025 with the box sunk
  5 mm. Sink a domain's bottom a few millimeters under a floor, as pour.py does (finishing.md has the
  same rule for fog).
- **Particles with a collider** are wrong on a jump even where nothing else in the file simulates: a script
  that reads or renders them steps from the start or bakes, as the toolbox does.
- **The source renders.** quick_smoke leaves the source's `hide_render` off, and a flow object is an
  ordinary mesh: set it True, as the recipes do.
- **Not traps here**: an unapplied scale on a passive floor (a 1 m plane scaled 10 times caught a box 3 m out)
  and on a cloth collider (a ball scaled 2 times held the cloth at 1.033 over its 1.0 top) both worked.

## Looking at a simulation

The toolbox renders the saved file: save first.

1. `selkies-modal-blender-tool sheet FILE --count 8`: frames across the range on one picture, for one
   stepping; check that things fall, land, and stay where they should.
2. `selkies-modal-blender-tool render FILE --animation`: a glimpse of the clip, after the same stepping.
3. Show that glimpse and ask (SKILL.md, recipe 4). On a yes: bake (bake.py), save, then
   `render FILE --animation --final` as a job.
