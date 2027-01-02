<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Things that move

Keys, motion that reads well, loops, camera moves, rigs, shape keys, drivers, the NLA, animated files in
and out, and sound. Every line was run on Blender 5.2.4 with no window, on a 4-core machine with no GPU,
and ratios were measured back to back in one process. Nothing that needs the window (the Graph Editor,
the Dope Sheet, playback in the viewport) was run.

## Keys on 5.2.4

The first `keyframe_insert` builds the whole chain, and the curves live at its end:

```text
obj.keyframe_insert("location", index=2, frame=1)    an action, one layer, one KEYFRAME strip, a slot ("OBA"), a channelbag
ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves     the curves (ad = obj.animation_data)
anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)  the same, from bpy_extras; action.fcurves does not exist
```

New keys are BEZIER with AUTO_CLAMPED handles: every key is a stop. A property's keys go to the
data-block that owns it: a lens to the camera data (keying a camera and its data made one action with two
slots, `OBCam` and `CACam`), a material's value to its node tree, a shape key to the mesh's Key.

**Write keys in bulk.** `keyframe_insert` in a loop grows worse than linearly: for three channels it was
about 130 times slower than `write_keys` at 1,000 keys a channel (0.079 s) and about 650 times at 4,000
(1.1 to 1.3 s); `keyframe_points.insert(..., options={"FAST"})` was 12 to 53 times slower. Save this once
as `scripts/keys.py`; the scripts below import it:

```python
# Keys in bulk: one call per channel, whatever the number of keys. Import it from the other scripts.
import bpy
import numpy as np
from bpy_extras import anim_utils


def write_keys(idblock, path, frames, channels, interpolation="LINEAR"):
    """Replace the keys of `path` on `idblock` (an object, camera data, a Key...): one array per index, None skips one."""
    ad = idblock.animation_data or idblock.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(idblock.name)
    if ad.action_slot is None:
        ad.action_slot = ad.action.slots.new(id_type=idblock.id_type, name=idblock.name)
    bag = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
    frames = np.asarray(frames, np.float32)
    kind = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[interpolation].value
    for index, values in enumerate(channels):
        if values is None:
            continue
        fc = bag.fcurves.ensure(path, index=index)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(frames))
        co = np.empty(2 * len(frames), np.float32)
        co[0::2], co[1::2] = frames, values
        fc.keyframe_points.foreach_set("co", co)
        fc.keyframe_points.foreach_set("interpolation", np.full(len(frames), kind, np.int32))
        fc.update()
    idblock.update_tag()     # a property made after the scene was last evaluated reads 0 until this
```

It takes any path: `write_keys(cam.data, "lens", [1, 25], [[35, 85]])` read 60.0 at frame 13;
`'["low"]'` keys a custom property, `'pose.bones["foot target"].location'` a bone. Without the
`update_tag()`, a custom property made after a `frame_set` read 0.0 where its curve said 0.5.

**Interpolation and easing** are set on the key where a segment starts (`key.interpolation = "BACK";
key.easing = "EASE_OUT"`). From 0 to 1 over frames 1 to 21:

| Interpolation, easing | Frame 6 | 11 | 16 | For |
|---|---|---|---|---|
| BEZIER, the default | 0.156 | 0.5 | 0.844 | an object that starts and stops on screen |
| LINEAR | 0.25 | 0.5 | 0.75 | spins, loops, a camera already moving |
| CUBIC, EASE_OUT | 0.578 | 0.875 | 0.984 | arrives fast and settles |
| BACK, EASE_OUT | 0.817 | 1.088 | 1.064 | overshoots 8.8 % and comes back |
| BOUNCE, EASE_OUT | 0.473 | 0.766 | 0.973 | a drop onto a floor |

**Traps that give no error:**

- **An action given to a second object moves nothing**: its slot stays `None` (it sat at z 0.0 where the
  first object was at 5.0). Set `ad.action_slot = ad.action_suitable_slots[0]` after `ad.action = ...`.
- **One layer only**: `action.layers.new()` raises "An Action may not have more than one layer". Layer
  motion with NLA tracks.
- **A bone renamed on a rig that shares its action renames the paths for both rigs**, and the other's bone
  stops (`pose.bones["shin"]` became `pose.bones["LowerLeg"]`). Copy first:
  `rig2.animation_data.action = rig2.animation_data.action.copy()`.
- **A driven property ignores its keys**: keyed to 9.0, it read its driver's 1.5.

## Motion that reads well without hand animation

Motion is arrays over frames written with `write_keys`. A rule of thumb is marked; the rest was measured.

- **Ease an object's move at both ends, a camera's at one at most.** An operated camera is already moving
  at the shot's first frame or still moving at its last (rule of thumb); one that eases from rest to rest
  inside a shot shows off the camera.
- **Overshoot and settle with `spring` below.** Following a 3 m move made in 1 s, at 2 Hz it overshot
  2.6 % with damping 0.3 (within 1 cm 11 frames after the leader stopped), 1.6 % with 0.5, and 0.5 % with
  0.7. A lower frequency is heavier and slower.
- **Overlap is a chain of springs**, each following the last: at 3.0, 2.6, 2.2, and 1.8 Hz with damping
  0.3 the peaks were 3.02, 3.07, 3.15, and 3.29 m, so the tip whips; stiffen or damp the tip.
- **Squash keeps volume** with side scale `1 / sqrt(z_scale)` (error 2e-16): 0.65 at contact, up to 1.25
  at speed.
- **Rules of thumb.** A reveal or an end pose holds 24 frames or more before a cut, and a held object
  keeps 1 cm of slow noise. A push-in covers 20 to 30 % of the distance in a 2 to 3 s shot; an orbit turns
  at most once in 4 s (3.75 degrees a frame at 24 fps). Copies of a motion get timing and scale offsets of
  0.8 to 1.3 times; things appear by scaling up from 0, never by popping in. 24 fps for a film look, 30
  or 60 for motion design. `scene.cycles.use_animated_seed` is False in a new file: set it for a clip, so
  the grain does not stay put while the picture moves.

```python
import math
import numpy as np


def spring(target, hz=2.0, damping=0.3, fps=24, substeps=4):
    """One value a frame that follows `target`, one value a frame, on a damped spring."""
    w, h, x, v, out = 2 * math.pi * hz, 1.0 / (fps * substeps), float(target[0]), 0.0, []
    for t in target:
        for _ in range(substeps):
            v += (w * w * (t - x) - 2 * damping * w * v) * h
            x += v * h
        out.append(x)
    return np.array(out)
```

## Loops whose last frame flows into the first

- **Key the cycle's end one frame past it and render 1 to L.** The Cycles F-modifier repeats from the first
  key to the last. A 24-frame bob keyed on 1 to 24 drifted 0.10 m in one cycle; keyed on 1 to 25, frame 25
  equal to frame 1, it repeated exactly.
- **Cycles comes first among the modifiers.** Behind a Noise modifier, even of strength 0, the curve did
  not repeat (0.0 at frame 37 where the loop gives 1.0).
- **An endless spin**: 0 at frame 1, 360 degrees at 25, LINEAR, then a Cycles modifier with `mode_before =
  mode_after = "REPEAT_OFFSET"` or `fc.extrapolation = "LINEAR"`: 720 degrees at 49 and 900 at 61 either way.
  A Bezier key at the seam stops it once a turn.
- **Procedural motion loops by phase**: the simple driver expression `fmod((frame - 1) / 48 + 0.3, 1.0)`
  read 0.3 at frames 1, 49, and 97; give each copy its own offset.
- **Noise loops on a circle in noise space** (seam difference 0.0). The radius sets the speed: over 48
  frames, radius 0.15, 0.3, 0.6, and 1.5 gave a largest step of 0.03, 0.06, 0.12, and 0.29 a frame.
  Sample `noise.noise(Vector((r * cos(a), r * sin(a), seed)))` with `a = 2 * pi * (frame - 1) / L`. It
  spanned -0.60 to 0.71 over 4,000 samples, not -1 to 1: scale amplitudes from the range you measure.

## Camera moves

**The toolbox films a turn with no keys in the file.** `turntable FILE TARGET...` turns the named objects
in front of the file's camera; `orbit FILE [--target NAME]...` circles them with its own camera, fitted
to their bounds (`--elevation` 15, `--seconds` 4 unless told). Use them to show a thing from all sides.
Key a camera when the move belongs in the file: shots cut by markers, a path that clears a wall, a
camera delivered or exported.

This script keys a push-in on the objects named `Subject...`, then one even turn, with a marker at each cut:

```python
# Two shots of the objects named Subject...: a push-in already moving at its first frame, then one even turn;
# a marker at each cut. Run it on the open file; it replaces its own cameras, keys, and markers.
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as to_frame

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
sys.path.insert(0, os.path.join(P, "scripts"))
from keys import write_keys

SUBJECT, PUSH, ORBIT = "Subject", (1, 48), (49, 120)        # each shot's first and last frame
scene = bpy.context.scene
corners = [o.matrix_world @ Vector(c) for o in scene.objects if o.name.startswith(SUBJECT) for c in o.bound_box]
center = sum(corners, Vector()) / len(corners)


def camera(name, lens=50):
    if old := bpy.data.objects.get(name):
        data = old.data; bpy.data.objects.remove(old); bpy.data.cameras.remove(data)
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); cam.data.lens = lens
    scene.collection.objects.link(cam)
    return cam


def box(cam):
    """Where the subject's box falls in the frame, 0..1: x from, x to, y from, y to."""
    uv = [to_frame(scene, cam, p) for p in corners]
    return [round(f(v[i] for v in uv), 3) for i in (0, 1) for f in (min, max)]


def fit(cam, margin=0.08):
    """Move `cam` back along its view axis until the subject sits inside the frame with `margin` all round."""
    bpy.context.view_layer.update()                       # matrix_world is stale right after a rotation is set
    axis = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    near, far = 0.01, 1000.0
    for _ in range(30):
        cam.location = center - axis * (near + far) / 2
        bpy.context.view_layer.update()
        inside = all(margin <= v <= 1 - margin for v in box(cam)) and all(to_frame(scene, cam, p).z > 0 for p in corners)
        near, far = (near, (near + far) / 2) if inside else ((near + far) / 2, far)
    return far, axis


push = camera("Camera push")                              # from 15 degrees above, 20 degrees round
push.rotation_euler = (math.radians(75), 0, math.radians(20))
dist, axis = fit(push)
f = np.arange(PUSH[0], PUSH[1] + 1); u = (f - PUSH[0]) / (PUSH[1] - PUSH[0])
loc = np.array([center - axis * d for d in dist * (1 - 0.25 * (1 - (1 - u) ** 2))])    # 25 % closer, easing out
write_keys(push, "location", f, loc.T)

orbit = camera("Camera orbit")                            # the push's first position, turned once; key one frame past
f = np.arange(ORBIT[0], ORBIT[1] + 2); turn = math.radians(20) + 2 * np.pi * (f - ORBIT[0]) / (ORBIT[1] - ORBIT[0] + 1)
r = math.hypot(*(loc[0] - np.array(center))[:2])
write_keys(orbit, "location", f, [center.x + r * np.sin(turn), center.y - r * np.cos(turn), np.full(len(f), loc[0][2])])
aim = bpy.data.objects.get("Aim") or bpy.data.objects.new("Aim", None)
if aim.name not in scene.collection.objects:
    scene.collection.objects.link(aim)
aim.location = center
track = orbit.constraints.new("TRACK_TO")
track.target, track.track_axis, track.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"

for m in [m for m in scene.timeline_markers if m.name.startswith("Shot ")]:
    scene.timeline_markers.remove(m)
scene.timeline_markers.new("Shot push", frame=PUSH[0]).camera = push      # the first shot's marker too
scene.timeline_markers.new("Shot orbit", frame=ORBIT[0]).camera = orbit
scene.frame_start, scene.frame_end = PUSH[0], ORBIT[1]
report = {}
for frame in (PUSH[0], PUSH[1], ORBIT[0], ORBIT[1]):
    scene.frame_set(frame); report[frame] = [scene.camera.name, box(scene.camera)]
print(json.dumps({"fit_distance": round(dist, 3), "frames": [scene.frame_start, scene.frame_end], "shots": report}))
```

It printed `{"fit_distance": 4.24, "frames": [1, 120], "shots": {"1": ["Camera push", [0.223, 0.756,
0.08, 0.834]], "48": ["Camera push", [0.122, 0.841, -0.086, 0.931]], "49": ["Camera orbit", ...], ...}}`,
the same on a second run. A box is where the subject falls, 0 to 1 across and up: 8 % from the bottom
edge at frame 1, past it at 48 (-0.086), which is the push cropping; fit with a larger margin to keep it
whole. A `sheet` of the saved file showed the push, the cut at 49, and the turn.

- **`matrix_world` is stale right after a rotation is set.** Without `fit`'s first `update()`, the camera
  was fitted as if it looked straight down and went 1,000 m away.
- **Frames before the first marker take that marker's camera**: with one marker at 49, frame 1 rendered
  from the orbit camera. Mark the first frame too.
- **A dolly or a truck** is the push along another line. **Handheld** is two octaves of noise on rotation
  (1.5 and 6 a second, the second at 0.3 of the first), scaled to 0.6, 0.25, and 0.4 degrees peak to peak
  on X, Y, and Z from the measured range.

## Rigs with no window

Armatures, automatic weights, IK, constraints, and baking all ran with no window. This script rigs the
mesh `Leg` with two deforming bones, an IK target, and a knee pole, keys a step, and reads the skin back:

```python
# A two-bone IK rig for the mesh LIMB from three points, skinned with automatic weights; keys one step on the
# foot target and reads back that the skin follows. Run it on the open file; it replaces its own rig.
import bpy, json, math
import numpy as np
from mathutils import Vector

LIMB, RIG = "Leg", "Leg rig"
HIP, KNEE, ANKLE = Vector((0, 0, 0.95)), Vector((0, -0.03, 0.48)), Vector((0, 0, 0))    # the knee a little forward, -Y
scene, limb = bpy.context.scene, bpy.data.objects[LIMB]
if old := bpy.data.objects.get(RIG):                      # a second run: undo the first
    if old.animation_data and old.animation_data.action:
        bpy.data.actions.remove(old.animation_data.action)
    data = old.data; bpy.data.objects.remove(old); bpy.data.armatures.remove(data)
for m in [m for m in limb.modifiers if m.type == "ARMATURE"]:
    limb.modifiers.remove(m)
limb.vertex_groups.clear(); limb.parent = None

rig = bpy.data.objects.new(RIG, bpy.data.armatures.new(RIG)); scene.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
bones = rig.data.edit_bones
upper = bones.new("upper"); upper.head, upper.tail = HIP, KNEE
lower = bones.new("lower"); lower.head, lower.tail = KNEE, ANKLE
lower.parent, lower.use_connect = upper, True
target = bones.new("foot target"); target.head, target.tail = ANKLE, ANKLE + Vector((0, 0.15, 0))
pole = bones.new("knee pole"); pole.head = KNEE + (KNEE - (HIP + ANKLE) / 2).normalized() * 0.8
pole.tail = pole.head + Vector((0, 0, 0.1))
target.use_deform = pole.use_deform = False               # controls: no vertex group, no weight
bpy.ops.object.mode_set(mode="OBJECT")
limb.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")           # automatic weights; adds the Armature modifier

ik = rig.pose.bones["lower"].constraints.new("IK")
ik.target, ik.subtarget, ik.chain_count = rig, "foot target", 2
ik.pole_target, ik.pole_subtarget, ik.pole_angle = rig, "knee pole", math.radians(-90)
foot = rig.pose.bones["foot target"]
for frame, y, z in ((1, 0, 0), (7, -0.1, 0.15), (13, -0.2, 0)):      # this bone's axes are the world's
    foot.location = (0, y, z); foot.keyframe_insert("location", frame=frame)


def readback(frame):
    scene.frame_set(frame)
    skin = limb.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.empty(len(skin.data.vertices) * 3, np.float32); skin.data.vertices.foreach_get("co", co)
    w = np.array(skin.matrix_world); co = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
    ankle, knee = rig.matrix_world @ rig.pose.bones["lower"].tail, rig.matrix_world @ rig.pose.bones["lower"].head
    return {"skin_lowest": [round(float(v), 3) for v in co[co[:, 2].argmin()]], "ankle": [round(v, 3) for v in ankle],
            "knee": [round(v, 3) for v in knee], "missed_target_m": round((ankle - rig.matrix_world @ foot.head).length, 3)}


print(json.dumps({"groups": [g.name for g in limb.vertex_groups], "frames": {f: readback(f) for f in (1, 7, 13)}}))
```

On a 1 m cylinder of 1,584 vertices it printed `{"groups": ["upper", "lower"], "frames": {"1": {...,
"missed_target_m": 0.0}, "7": {"skin_lowest": [0.0, -0.165, 0.125], "ankle": [-0.0, -0.1, 0.15], "knee":
[0.0, -0.3, 0.587], "missed_target_m": 0.0}, "13": {..., "missed_target_m": 0.019}}}`, and the same
on a second run.

- **Check that the skin follows** by its evaluated vertices: its lowest point rose to 0.125 m with the
  ankle at 0.15. Automatic weights gave the upper bone 1.0 at 0.9 m, 0.15 against the lower's 0.85 at
  the knee, and the lower bone 1.0 at 0.1 m; the two control bones got no group.
- **A target out of reach is missed without a word.** At frame 13 the target was 20 cm forward on the
  floor with the hip at full leg length: the ankle stopped 19 mm short. Lower the hip until
  `missed_target_m` is 0.
- **The pole angle decides where the knee points**: for these bones -90 degrees put it toward the pole
  (-Y), 0 toward -X, 90 toward +Y. Read the knee back after setting it.
- **Bake constraints into keys** before an export or a reuse: in pose mode with the bones selected,
  `bpy.ops.nla.bake(frame_start=1, frame_end=24, only_selected=True, visual_keying=True,
  clear_constraints=True, bake_types={"POSE"})` took 5 ms, removed the IK, and kept the ankle where it was.
- **Pick up with Child Of**: at the pickup frame add it (hand as target), set `con.set_inverse_pending =
  True`, and key `'constraints["Child Of"].influence'` 0 the frame before and 1 on it, CONSTANT. The cup
  stayed put until frame 11, then rode the hand.
- **A motion path as data**: `bpy.ops.object.paths_calculate(display_type="RANGE", range="SCENE")` on the
  selected, active object, then `obj.motion_path.points[i].co`: arcs and spacing without a render.

## Shape keys, drivers, and the NLA

**A new shape key is on.** After `ob.shape_key_add(name="Basis", from_mix=False)`, `k =
ob.shape_key_add(name="Smile", from_mix=False)` has `k.value` 1.0, so a shape edited into `k.data` shows
at once (the grid rose 0.2 with nothing keyed): set `k.value = 0.0`, then key it
(`k.keyframe_insert("value", frame=12)` goes to the Key's action, `key_blocks["Smile"].value`). A mesh
with shape keys refuses `modifier_apply` ("Modifier cannot be applied to a mesh with shape keys"): apply
first. Shape keys are for a deformation of fixed topology that bones cannot make: a smile, a blink.

**Only Simple Expressions survive another Blender.** `d = obj.driver_add("location", 2).driver`, then
`d.expression` and variables (`v = d.variables.new(); v.name = "k"; v.targets[0].id = beat;
v.targets[0].data_path = '["low"]'`); `d.is_simple_expression` says which kind it is:

| Expression | Here | Saved, opened in a fresh Blender, with or without `-y` |
|---|---|---|
| `1 + 0.5 * k`, `0.5 * sin(2 * pi * frame / 24)` (simple) | 1.5, -0.129 | the same |
| `math.sin(frame)` | 0.0, `is_valid` False | the same |
| `wobble(frame)`, a function in `bpy.app.driver_namespace` | 0.105 | 0.0, `is_valid` False |

A failed driver is one line on standard error and a 0. Write `sin`, never `math.sin`, and key arrays
with `write_keys` instead of registering a function.

**The NLA plays one action many times.** `track = obj.animation_data_create().nla_tracks.new()`, then
`strip = track.strips.new("Hop", start, action); strip.repeat = 3` played a 24-frame hop from 1 to 73;
three objects started 8 frames apart on one action, each strip taking its only slot by itself. Leave
those objects' `action` empty: an active action plays on top of the strips.

**A Geometry Nodes input** is keyed by its identifier (scripting.md has the rest):
`item = getattr(mod.properties.inputs, socket.identifier); item.value = 2.0; item.keyframe_insert("value",
frame=11)`, path `modifiers["Lift"].properties.inputs.Socket_2.value`; the plane read z 0, then 2.

**Simulation** (rigid bodies, cloth, fluid, simulation zones) is in simulation.md.

## A rigged, animated file in or out

A two-bone IK leg skinned to a mesh, a face with an animated `Smile` shape key, and one material, written
with each exporter's **default** options and imported into an empty scene:

| Format, export call | Size | Comes back with | Moves after import |
|---|---|---|---|
| GLB, `export_scene.gltf(filepath=..., export_format="GLB")` | 101 kB | armature, skin, shape keys, base color; an extra `Icosphere`; vertices split, 1,080 to 1,416 | the rig's clip **muted in an NLA track**: rest pose; once played, as the source (IK sampled into the bones) |
| FBX, `export_scene.fbx(filepath=...)` | 92 kB | armature plus three `_end` leaf bones, skin, shape keys, base color | at once, as the source; one action with slots `OBRig` and `KEKey` |
| USD, `wm.usd_export(filepath=...)` | 90 kB | armature, skin, shape keys, base color; objects renamed after their meshes; an extra one-bone `Skel` | **no**: the current frame only; with `export_animation=True`, as the source, and it sets the range |
| Alembic, `wm.alembic_export(filepath=...)` | 1.55 MB | meshes only: no armature, shape keys, or materials | as the source, from a Mesh Sequence Cache |
| OBJ, `wm.obj_export(filepath=...)` | 123 kB | meshes and base color, turned 90 degrees about X | no: the current frame's pose |
| BVH, `export_anim.bvh(filepath=..., frame_start=1, frame_end=24)` | 6 kB | bones only, plus a root `__0` for a rig of several roots | the bones' motion, turned 90 degrees unless imported with `axis_forward="Y", axis_up="Z"` |

- **Deliver a rig as FBX with `add_leaf_bones=False`, or as GLB for the web.** USD needs
  `export_animation=True`; Alembic and OBJ are for motion nobody will edit. A motion-capture BVH from
  elsewhere is Y-up and takes the importer's defaults.
- **Only USD's importer sets the scene's range**; after the others, `scene.frame_start, scene.frame_end =
  (int(f) for f in action.frame_range)` (FBX left it at 1 to 250).
- **A glTF rig arrives in its rest pose**, its clip in a muted NLA track and no action active (its
  shape-key clip played at once). Import with `disable_bone_shape=True` to leave out the `Icosphere`, then
  play the first clip:

```python
import bpy

scene = bpy.context.scene
for obj in scene.objects:
    ad = obj.animation_data
    if ad and ad.action is None and ad.nla_tracks:
        ad.action = ad.nla_tracks[0].strips[0].action           # the first clip; each other track holds another
        ad.action_slot = ad.action_suitable_slots[0]            # without a slot it does not move
        scene.frame_start, scene.frame_end = (int(f) for f in ad.action.frame_range)
```

The leg's lowest point at frame 12 then sat where the source's did (y 0.163), with the range 1 to 24.

## Sound

One object, light, or material that follows a drum, a section, or a cue of a song is a `moody-sound bake --to blender`
(the `sound-and-image` skill's `references/programs.md`): smoothed keys on whatever it names. For a whole rig driven from
one empty, this script adds the project's `sounds/beat.wav` as a strip and keys its loudness, frame by frame, in two
bands on an empty `Beat`:

```python
# The project's sounds/beat.wav as a strip that sets the shot's length, and its loudness per frame in two bands,
# keyed 0..1 on custom properties of an empty "Beat" for drivers to read. Run it on the open file; it replaces its work.
import bpy, json, os, sys
import aud
import numpy as np

P = os.path.join(os.environ["SELKIES_MODAL_WORKSPACE"], os.environ.get("SELKIES_MODAL_PROJECT", "projects/default"))
sys.path.insert(0, os.path.join(P, "scripts"))
from keys import write_keys

SOUND, START = os.path.join(P, "sounds", "beat.wav"), 1
scene = bpy.context.scene
edit = scene.sequence_editor_create()
for strip in [s for s in edit.strips if s.name == "Sound"]:
    edit.strips.remove(strip)
strip = edit.strips.new_sound("Sound", SOUND, channel=1, frame_start=START)
scene.frame_start, scene.frame_end = START, strip.frame_final_end - 1
beat = bpy.data.objects.get("Beat") or bpy.data.objects.new("Beat", None)
if beat.name not in scene.collection.objects:
    scene.collection.objects.link(beat)
fps, sound = scene.render.fps / scene.render.fps_base, aud.Sound(SOUND)
rate, report = sound.specs[0], {}
for name, band in (("low", sound.lowpass(150)), ("high", sound.highpass(2000))):
    samples = band.rechannel(1).cache().data()[:, 0]
    edges = (np.arange(int(len(samples) / rate * fps) + 1) * rate / fps).astype(int)
    rms = np.sqrt(np.add.reduceat(samples[: edges[-1]] ** 2, edges[:-1]) / np.diff(edges))
    beat[name] = 0.0
    write_keys(beat, f'["{name}"]', np.arange(len(rms)) + START, [rms / max(rms.max(), 1e-9)])
    report[name] = sorted(int(i) + START for i in np.argsort(rms)[-6:])
print(json.dumps({"range": [scene.frame_start, scene.frame_end], "fps": fps, "loudest_frames": report}))
```

On a 4 s test track of 120 beats a minute at 24 fps it printed `{"range": [1, 96], "fps": 24.0,
"loudest_frames": {"low": [1, 13, 25, 37, 73, 85], "high": [7, 19, 31, 67, 79, 91]}}`: the thump every
twelfth frame, the click between. A driver `1 + 0.3 * k` on a cube's scale, `k` reading `["low"]`, gave
1.3 at frame 13 and 1.001 at 19.

- **The Graph Editor's Sound to Samples fails with no window** ("poll() failed, context is incorrect");
  the `aud` and NumPy analysis replaces it (0.08 s for 4 s of sound).
- **A strip's volume is keyed on the scene** (`strip.keyframe_insert("volume", frame=1)`, into
  `SceneAction`), and a mixdown honors it: faded from 0 at frame 1 to 1 at 12, the first 50 ms peaked at
  0.008 against 0.743 later.
- **A mixdown** of the scene's range: `bpy.ops.sound.mixdown(filepath=..., check_existing=False,
  container="WAV", codec="PCM", format="S16", mixrate=48000)` wrote 4.011 s for 96 frames in 0.04 s.

**A full clip carries the file's sound.** A clip the toolbox renders with every frame
(`render ... --animation --final`, or a glimpse that reached every frame) is given the sound of the
file's sound strips, mixed down for its range; its report names the mix (`sound`). A flipbook leaves
frames out, so it has none. A clip already rendered takes another sound without rendering again, its
picture copied as it is:

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && ffmpeg -y -v error -i renders/shots-final.mp4 -i sounds/beat.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest renders/shots-sound.mp4
```

## Looking at motion

The toolbox renders the saved file: save before each look.

1. `sheet FILE --count 8`: eight frames across the range on one picture; check arcs, cuts, and framing.
2. `render FILE --from F --to L` or `--animation`: a glimpse of the clip, evenly spaced frames where the
   time budget does not reach all of them (`every`); `odd_frames` names a flash or a missing object.
3. `render FILE --animation --final`, as a job, once the person has approved the glimpse.
