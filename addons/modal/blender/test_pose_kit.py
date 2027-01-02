# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The pose kit: its arithmetic (`pose_math.py`) alone, and its steps (`pose_tool.py`) in a real Blender.

The first tests need NumPy and no Blender: bones named as different rigs name
them, a small skeleton posed and solved back from the points a camera sees of
it, and the camera and depth fits.

The rest run the tool as the agent does, with Blender for real (`BLENDER`,
else `blender` on the path; they skip, saying so, where there is none). The
character is built by that Blender: an armature with arms, five-fingered
hands, legs, feet, and a lock of hair; a skinned body; a second armature of
hair hung from the head bone; and two actions, the one it was saved with
swaying in place and another that ends in the target pose, a low crouch with
one hand down, the other raised by the face, and the head tilted. The target
is rendered from the file's camera, with its depth, and its joints are kept as
the truth the solves are measured against.

Run with `BLENDER=/path/to/blender pytest addons/modal/blender`.
"""

from __future__ import annotations

import json
import math
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the pose kit's arithmetic is NumPy")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pose_math  # noqa: E402

TOOL = HERE / "pose_tool.py"


def skeleton() -> pose_math.Skeleton:
    """A small standing figure facing -Y, its left toward +X, each bone's own axis running to the next joint."""
    joints = [
        ("hips", None, (0, 0, 1.0), (0, 0, 1.2)),
        ("spine", "hips", (0, 0, 1.2), (0, 0, 1.45)),
        ("neck", "spine", (0, 0, 1.45), (0, 0, 1.55)),
        ("head", "neck", (0, 0, 1.55), (0, 0, 1.8)),
        ("hair.01", "head", (0, 0.1, 1.75), (0, 0.2, 1.6)),
    ]
    for side, sign in (("L", 1), ("R", -1)):
        joints += [
            (f"upper_arm.{side}", "spine", (0.18 * sign, 0, 1.42), (0.46 * sign, 0, 1.42)),
            (f"forearm.{side}", f"upper_arm.{side}", (0.46 * sign, 0, 1.42), (0.72 * sign, 0, 1.42)),
            (f"hand.{side}", f"forearm.{side}", (0.72 * sign, 0, 1.42), (0.82 * sign, 0, 1.42)),
            (f"thumb.01.{side}", f"hand.{side}", (0.74 * sign, -0.03, 1.42), (0.78 * sign, -0.07, 1.42)),
            (f"middle.01.{side}", f"hand.{side}", (0.82 * sign, 0, 1.42), (0.9 * sign, 0, 1.42)),
            (f"thigh.{side}", "hips", (0.1 * sign, 0, 1.0), (0.1 * sign, -0.01, 0.55)),
            (f"shin.{side}", f"thigh.{side}", (0.1 * sign, -0.01, 0.55), (0.1 * sign, 0, 0.1)),
            (f"foot.{side}", f"shin.{side}", (0.1 * sign, 0, 0.1), (0.1 * sign, -0.14, 0.03)),
        ]
    names = [joint[0] for joint in joints]
    rests = []
    for _, _, head, tail in joints:
        along = pose_math.unit(np.subtract(tail, head).astype(float))
        side = pose_math.unit(np.cross(along, [0.0, 0.0, 1.0] if abs(along[2]) < 0.9 else [1.0, 0.0, 0.0]))
        matrix = np.eye(4)
        matrix[:3, :3] = np.stack([side, along, np.cross(side, along)], axis=1)
        matrix[:3, 3] = head
        rests.append(matrix)
    return pose_math.Skeleton(names, [names.index(joint[1]) if joint[1] else -1 for joint in joints], rests, [math.dist(joint[2], joint[3]) for joint in joints])


def aimed(rig_of: pose_math.Skeleton, basis: list, name: str, toward: tuple) -> list:
    """The pose with one bone swung so that it runs toward a world direction."""
    bone = rig_of.index[name]
    posed = rig_of.pose(basis)
    now = posed[bone][:3, 1]
    want = pose_math.unit(np.array(toward, dtype=float))
    axis = np.cross(now, want)
    turn = pose_math.rotation(pose_math.unit(axis) * math.acos(max(-1.0, min(1.0, float(now @ want)))))
    matrix = basis[bone].copy()
    matrix[:3, :3] = matrix[:3, :3] @ posed[bone][:3, :3].T @ turn @ posed[bone][:3, :3]
    return [matrix if i == bone else old for i, old in enumerate(basis)]


def camera() -> pose_math.Camera:
    position = np.array([1.2, -3.2, 1.5])
    return pose_math.Camera(position, pose_math.look_at(position, np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, 1.0])), 1600.0, 1200, 1200)


def solver() -> tuple[pose_math.Skeleton, pose_math.Rig, pose_math.Solver]:
    figure = skeleton()
    rig = pose_math.classify(figure)
    return figure, rig, pose_math.Solver(figure, rig, pose_math.landmarks(figure, rig), np.eye(4))


@pytest.mark.parametrize(
    "name, role",
    [
        ("mixamorig:LeftArm", ("upper_arm", "L")),
        ("mixamorig:RightForeArm", ("forearm", "R")),
        ("mixamorig:LeftUpLeg", ("thigh", "L")),
        ("mixamorig:LeftHandIndex2", ("finger.index", "L")),
        ("upperarm_l", ("upper_arm", "L")),
        ("calf_r", ("shin", "R")),
        ("DEF-upper_arm.L", ("upper_arm", "L")),
        ("shoulder.R", ("clavicle", "R")),
        ("thumb.01.L", ("finger.thumb", "L")),
        ("J_Bip_C_Hips", ("hips", "")),
        ("Head", ("head", "")),
        ("hair_front_L", None),
        ("eyebrow.L", None),
        ("upperarm_twist_01_l", None),
        ("skirt_leg_L", None),
        ("jaw", None),
    ],
)
def test_a_bone_is_told_apart_by_the_name_a_rig_gives_it(name: str, role: tuple | None) -> None:
    assert pose_math.role_of(name) == role


def test_the_characters_left_comes_from_how_it_stands_and_hair_is_an_accessory() -> None:
    figure = skeleton()
    rig = pose_math.classify(figure)
    assert rig.roles["upper_arm.L"] == "upper_arm.L"
    assert rig.left[0] > 0.9 and rig.forward[1] < -0.9
    assert rig.accessories == ["hair.01"] and not rig.warnings

    swapped = pose_math.Skeleton(
        [name.replace(".L", ".X").replace(".R", ".L").replace(".X", ".R") for name in figure.names], figure.parents, figure.rest, figure.lengths
    )
    rig = pose_math.classify(swapped)
    assert rig.roles["upper_arm.L"] == "upper_arm.R", "the bone on the character's left is its left arm, whatever it is named"
    assert any("reverse" in warning for warning in rig.warnings)


def test_limbs_with_names_that_say_nothing_are_found_by_the_shape_of_the_tree() -> None:
    figure = skeleton()
    nameless = pose_math.Skeleton([f"Bone.{i:03d}" for i in range(len(figure.names))], figure.parents, figure.rest, figure.lengths)
    rig = pose_math.classify(nameless)
    assert rig.roles["upper_arm.L"] == f"Bone.{figure.index['upper_arm.L']:03d}"
    assert rig.roles["shin.R"] == f"Bone.{figure.index['shin.R']:03d}"
    assert rig.warnings


def test_a_pose_and_its_basis_say_the_same_thing() -> None:
    figure = skeleton()
    basis = aimed(figure, figure.rest_basis(), "forearm.L", (0, -1, 0.3))
    again = figure.basis_of(figure.pose(basis))
    assert max(float(np.abs(a - b).max()) for a, b in zip(basis, again)) < 1e-9


def marks_of(solve: pose_math.Solver, basis: list, names: list[str], noise: float = 0.0) -> dict:
    seen, _ = camera().project(solve.locate(basis, names))
    throw = random.Random(3)
    return {name: point + np.array([throw.uniform(-noise, noise), throw.uniform(-noise, noise)]) for name, point in zip(names, seen)}


def test_only_the_marked_limb_is_moved_and_the_solve_is_the_same_every_time() -> None:
    figure, _, solve = solver()
    start = aimed(figure, figure.rest_basis(), "upper_arm.R", (-0.5, 0, -1))
    target = aimed(figure, start, "upper_arm.L", (0.6, -0.5, -0.6))
    target = aimed(figure, target, "forearm.L", (0.1, -0.7, 0.7))
    marks = marks_of(solve, target, ["elbow.L", "wrist.L", "hand.L"])
    basis, how = solve.solve(start, [pose_math.Target(camera(), marks)])
    assert how["parts"] == ["left_arm"]
    assert max(solve.misses(basis, pose_math.Target(camera(), marks)).values()) < 8
    for name in figure.names:
        if name not in how["moved"]:
            assert np.array_equal(basis[figure.index[name]], start[figure.index[name]]), name
    again, _ = solve.solve(start, [pose_math.Target(camera(), marks)])
    assert all(np.array_equal(a, b) for a, b in zip(basis, again))


def test_marked_joints_and_a_depth_recover_a_limb_that_points_toward_the_camera() -> None:
    figure, _, solve = solver()
    target = aimed(figure, figure.rest_basis(), "thigh.L", (0.2, -1, -0.2))
    target = aimed(figure, target, "shin.L", (0, 0.2, -1))
    names = ["pelvis", "hip.L", "hip.R", "knee.L", "ankle.L", "toe.L", "shoulder.L", "shoulder.R"]
    marks = marks_of(solve, target, names, 3)
    _, depth = camera().project(solve.locate(target, names))
    grays = {name: float(1.4 - d / 4) for name, d in zip(names, depth)}
    basis, _ = solve.solve(figure.rest_basis(), [pose_math.Target(camera(), marks, set(), grays)], parts=["left_leg"])
    miss = np.linalg.norm(solve.locate(basis, ["knee.L", "ankle.L"]) - solve.locate(target, ["knee.L", "ankle.L"]), axis=1)
    assert miss.max() < 0.06, "within 6 cm in space, depth included"


def test_a_second_view_of_any_size_settles_depth() -> None:
    figure, _, solve = solver()
    target = aimed(figure, figure.rest_basis(), "thigh.L", (0.2, -1, -0.2))
    target = aimed(figure, target, "shin.L", (0, 0.2, -1))
    names = ["pelvis", "hip.L", "hip.R", "knee.L", "ankle.L", "toe.L", "shoulder.L", "shoulder.R"]
    side = camera().turned(np.array([0.0, 0.0, 1.0]), solve.up, 90)
    seen, _ = side.project(solve.locate(target, names))
    views = [
        pose_math.Target(camera(), marks_of(solve, target, names, 2)),
        pose_math.Target(side, {name: point * 0.4 + 30 for name, point in zip(names, seen)}, free=True),
    ]
    basis, _ = solve.solve(figure.rest_basis(), views, parts=["left_leg"])
    miss = np.linalg.norm(solve.locate(basis, ["knee.L", "ankle.L"]) - solve.locate(target, ["knee.L", "ankle.L"]), axis=1)
    assert miss.max() < 0.05


def test_a_knee_is_never_bent_backward() -> None:
    figure, _, solve = solver()
    wrong = aimed(figure, figure.rest_basis(), "shin.L", (0, -0.8, -0.6))
    marks = marks_of(solve, wrong, ["knee.L", "ankle.L", "toe.L"])
    basis, _ = solve.solve(figure.rest_basis(), [pose_math.Target(camera(), marks)])
    assert not [line for line in solve.past_limits(basis) if "backward" in line]


def test_a_camera_is_found_from_marked_joints() -> None:
    figure, _, solve = solver()
    names = ["head", "wrist.L", "wrist.R", "ankle.L", "ankle.R", "pelvis", "toe.L"]
    points = solve.locate(figure.rest_basis(), names)
    pixels, _ = camera().project(points)
    found, miss = pose_math.fit_camera(points, pixels, 1200, 1200, solve.up, solve.forward)
    assert miss < 2 and np.linalg.norm(found.position - camera().position) < 0.8


def test_a_depth_picture_is_read_whichever_way_it_is_scaled() -> None:
    depth = np.array([2.0, 2.4, 2.9, 3.1, 3.6])
    for gray in (depth / 5, 1 - depth / 5):
        assert np.abs(pose_math.fit_depth(gray, depth) - depth).max() < 1e-6


SCENE = """
import bpy, json, math, sys
from mathutils import Matrix, Vector
folder = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 2266, 1488
scene.frame_start, scene.frame_end = 1, 40

def armature(name, joints):
    data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bone_name, parent, head, tail, radius in joints:
        bone = data.edit_bones.new(bone_name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm

def material(name, color):
    made = bpy.data.materials.new(name)
    made.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = color
    return made

def lump(name, points_from, points_to, radius, mat, weights):
    a, b = Vector(points_from), Vector(points_to)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1)
    thing = bpy.context.object
    thing.name = name
    half = (b - a).length / 2
    thing.data.transform(Matrix.Diagonal((radius, radius, half + radius * 0.4, 1)))
    thing.data.transform(Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
    thing.data.materials.append(mat)
    thing.vertex_groups.new(name=weights).add(range(len(thing.data.vertices)), 1.0, "REPLACE")
    return thing

def joined(things, name, arm):
    bpy.ops.object.select_all(action="DESELECT")
    for thing in things:
        thing.select_set(True)
    bpy.context.view_layer.objects.active = things[0]
    bpy.ops.object.join()
    things[0].name = name
    things[0].modifiers.new("Armature", "ARMATURE").object = arm
    things[0].parent = arm
    return things[0]

J = [("hips", None, (0, 0, 0.95), (0, 0, 1.12), 0.12), ("spine", "hips", (0, 0, 1.12), (0, 0, 1.26), 0.11),
     ("chest", "spine", (0, 0, 1.26), (0, 0, 1.46), 0.13), ("neck", "chest", (0, 0, 1.46), (0, 0, 1.56), 0.045),
     ("head", "neck", (0, 0, 1.56), (0, 0, 1.78), 0.11)]
for side, s in (("L", 1), ("R", -1)):
    J += [(f"shoulder.{side}", "chest", (0.03 * s, 0, 1.41), (0.17 * s, 0, 1.41), 0.05),
          (f"upper_arm.{side}", f"shoulder.{side}", (0.17 * s, 0, 1.41), (0.45 * s, 0.01, 1.41), 0.05),
          (f"forearm.{side}", f"upper_arm.{side}", (0.45 * s, 0.01, 1.41), (0.71 * s, 0, 1.41), 0.038),
          (f"hand.{side}", f"forearm.{side}", (0.71 * s, 0, 1.41), (0.79 * s, 0, 1.41), 0.032)]
    for finger, y in (("index", -0.028), ("middle", -0.009), ("ring", 0.01), ("pinky", 0.029)):
        J += [(f"{finger}.01.{side}", f"hand.{side}", (0.795 * s, y, 1.41), (0.835 * s, y, 1.41), 0.009),
              (f"{finger}.02.{side}", f"{finger}.01.{side}", (0.835 * s, y, 1.41), (0.87 * s, y, 1.41), 0.008)]
    J += [(f"thumb.01.{side}", f"hand.{side}", (0.73 * s, -0.03, 1.41), (0.762 * s, -0.062, 1.405), 0.012),
          (f"thumb.02.{side}", f"thumb.01.{side}", (0.762 * s, -0.062, 1.405), (0.79 * s, -0.082, 1.4), 0.01),
          (f"thigh.{side}", "hips", (0.1 * s, 0, 0.95), (0.1 * s, -0.012, 0.52), 0.075),
          (f"shin.{side}", f"thigh.{side}", (0.1 * s, -0.012, 0.52), (0.1 * s, 0, 0.1), 0.052),
          (f"foot.{side}", f"shin.{side}", (0.1 * s, 0, 0.1), (0.1 * s, -0.13, 0.035), 0.045),
          (f"toe.{side}", f"foot.{side}", (0.1 * s, -0.13, 0.035), (0.1 * s, -0.21, 0.03), 0.032)]
J += [("hair.front", "head", (0, -0.09, 1.76), (0, -0.12, 1.69), 0.02)]
rig = armature("Rig", J)

skin, cloth = material("Skin", (0.55, 0.32, 0.22, 1)), material("Cloth", (0.08, 0.2, 0.5, 1))
body = []
for name, parent, head, tail, radius in J:
    if name == "head":
        body.append(lump("skull", (0, 0, 1.6), (0, 0, 1.738), 0.105, skin, name))
        body.append(lump("nose", (0, -0.09, 1.65), (0, -0.155, 1.632), 0.028, skin, name))
        for s in (1, -1):
            body.append(lump("ear", (0.105 * s, 0, 1.645), (0.115 * s, 0, 1.675), 0.018, skin, name))
    elif name != "hair.front":
        mat = cloth if name in ("hips", "spine", "chest") or name.startswith(("thigh", "shin")) else skin
        body.append(lump(name, head, tail, radius, mat, name))
joined(body, "Body", rig)

hair_rig = armature("HairRig", [("hair.01", None, (0, 0.07, 1.74), (0, 0.15, 1.62), 0), ("hair.02", "hair.01", (0, 0.15, 1.62), (0, 0.17, 1.46), 0)])
gradient = material("Hair gradient", (1, 1, 1, 1))
tree = gradient.node_tree
ramp, coordinates, split = tree.nodes.new("ShaderNodeValToRGB"), tree.nodes.new("ShaderNodeTexCoord"), tree.nodes.new("ShaderNodeSeparateXYZ")
ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.6, 0.05, 0.3, 1), (0.05, 0.05, 0.08, 1)
tree.links.new(coordinates.outputs["Generated"], split.inputs[0])
tree.links.new(split.outputs["Z"], ramp.inputs["Fac"])
tree.links.new(ramp.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])
hair = joined([lump("lock1", (0, 0.07, 1.74), (0, 0.15, 1.62), 0.06, gradient, "hair.01"), lump("lock2", (0, 0.15, 1.62), (0, 0.17, 1.46), 0.045, gradient, "hair.02")], "Hair", hair_rig)
bpy.context.view_layer.update()
world = hair_rig.matrix_world.copy()
hair_rig.parent, hair_rig.parent_type, hair_rig.parent_bone = rig, "BONE", "head"
bpy.context.view_layer.update()
hair_rig.matrix_world = world

data = bpy.data.cameras.new("Camera")
data.lens = 50
cam = bpy.data.objects.new("Camera", data)
scene.collection.objects.link(cam)
cam.location = (1.35, -2.9, 1.2)
cam.rotation_euler = (Vector((0, -0.1, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3
sun.rotation_euler = (math.radians(50), 0, math.radians(20))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("Sky")
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.4, 0.4, 0.45, 1)

def update():
    bpy.context.view_layer.update()

def turn(name, rotation):
    bone = rig.pose.bones[name]
    head = bone.head.copy()
    bone.matrix = Matrix.Translation(head) @ rotation.to_4x4() @ Matrix.Translation(-head) @ bone.matrix
    update()

def aim(name, toward, toward_child):
    bone = rig.pose.bones[name]
    now = (rig.pose.bones[toward_child].head if toward_child else bone.tail) - bone.head
    turn(name, now.rotation_difference(Vector(toward)).to_matrix())

def twist(name, degrees):
    bone = rig.pose.bones[name]
    turn(name, Matrix.Rotation(math.radians(degrees), 3, (bone.tail - bone.head).normalized()))

def palm_toward(side, want):
    hand = rig.pose.bones[f"hand.{side}"]
    normal = hand.matrix.to_3x3() @ hand.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -1))
    along = (rig.pose.bones[f"middle.01.{side}"].head - hand.head).normalized()
    a, b = normal - along * normal.dot(along), Vector(want) - along * Vector(want).dot(along)
    angle = math.degrees(a.angle(b)) * (1 if a.cross(b).dot(along) > 0 else -1)
    twist(f"forearm.{side}", angle * 0.7)
    twist(f"hand.{side}", angle * 0.3)

def crouch():
    hips = rig.pose.bones["hips"]
    hips.matrix = Matrix.Translation((0, 0.08, -0.45)) @ hips.matrix
    update()
    turn("hips", Matrix.Rotation(math.radians(12), 3, "X"))
    turn("spine", Matrix.Rotation(math.radians(16), 3, "X"))
    turn("chest", Matrix.Rotation(math.radians(14), 3, "X"))
    turn("head", Matrix.Rotation(math.radians(-30), 3, "X"))
    turn("head", Matrix.Rotation(math.radians(22), 3, "Y"))
    aim("thigh.L", (0.35, -0.92, -0.12), "shin.L")
    aim("shin.L", (0.0, 0.55, -0.83), "foot.L")
    aim("foot.L", (0.1, -0.95, -0.3), "toe.L")
    aim("thigh.R", (-0.55, -0.75, -0.36), "shin.R")
    aim("shin.R", (0.05, 0.8, -0.6), "foot.R")
    aim("foot.R", (-0.25, -0.85, -0.45), "toe.R")
    aim("upper_arm.L", (0.45, -0.35, -0.82), "forearm.L")
    aim("forearm.L", (0.05, -0.3, -0.95), "hand.L")
    aim("hand.L", (0.15, -0.95, -0.25), "middle.01.L")
    aim("upper_arm.R", (-0.65, -0.6, -0.45), "forearm.R")
    aim("forearm.R", (0.45, -0.3, 0.84), "hand.R")
    aim("hand.R", (0.2, -0.1, 0.97), "middle.01.R")
    palm_toward("R", cam.location - rig.pose.bones["hand.R"].head)
    palm_toward("L", (0, 0, -1))

def key(frame):
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.keyframe_insert("rotation_quaternion", frame=frame)
        bone.keyframe_insert("location", frame=frame)

def clear():
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    update()

update()
rig.animation_data_create()
strike = bpy.data.actions.new("strike")
strike.use_fake_user = True
rig.animation_data.action = strike
scene.frame_set(1)
clear(); key(1)
crouch()
target = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
# The animation's end is near the target, not on it: one arm is a few degrees off
turn("forearm.L", Matrix.Rotation(math.radians(7), 3, "X"))
key(40)
idle = bpy.data.actions.new("idle")
rig.animation_data.action = idle
clear(); key(1)
turn("spine", Matrix.Rotation(math.radians(5), 3, "Y")); key(20)
clear(); key(40)
# Saved with the idle action active, which overrides any pose set by hand at the next frame change
scene.frame_set(20)
bpy.ops.wm.save_as_mainfile(filepath=folder + "/character.blend")

rig.animation_data.action = strike
bpy.ops.export_scene.gltf(filepath=folder + "/animated.glb", export_format="GLB", export_animation_mode="ACTIVE_ACTIONS")

# The same rig with no animation of the target, standing in its rest pose
rig.animation_data_clear()
for action in list(bpy.data.actions):
    bpy.data.actions.remove(action)
clear()
bpy.ops.wm.save_as_mainfile(filepath=folder + "/tpose.blend")

# The truth: the target's joints in the world, turns, and picture
for name, basis in target.items():
    rig.pose.bones[name].matrix_basis = basis
update()
from bpy_extras.object_utils import world_to_camera_view
def pixel(point):
    at = world_to_camera_view(scene, cam, point)
    return [at.x * 2266, (1 - at.y) * 1488], at.z
head = rig.pose.bones["head"]
def on_head(point):
    return head.matrix @ head.bone.matrix_local.inverted() @ Vector(point)
world_points = {"head_top": on_head((0, 0, 1.78)), "nose": on_head((0, -0.167, 1.63)), "chin": on_head((0, -0.085, 1.575)),
                "neck": rig.pose.bones["neck"].head, "pelvis": rig.pose.bones["hips"].head}
for side in "LR":
    for mark, bone in (("shoulder", "upper_arm"), ("elbow", "forearm"), ("wrist", "hand"), ("hip", "thigh"), ("knee", "shin"), ("ankle", "foot")):
        world_points[f"{mark}.{side}"] = rig.pose.bones[f"{bone}.{side}"].head
    world_points[f"hand.{side}"] = rig.pose.bones[f"middle.01.{side}"].head
    world_points[f"toe.{side}"] = rig.pose.bones[f"toe.{side}"].tail
truth = {
    "points": {name: pixel(point)[0] for name, point in world_points.items()},
    "world": {name: list(point) for name, point in world_points.items()},
    "turns": {bone.name: [list(row) for row in bone.matrix.to_3x3().normalized()] for bone in rig.pose.bones},
    "side": {},
    "basis": {name: [list(row) for row in matrix] for name, matrix in target.items()},
}
# The same joints seen a quarter turn around, as a turntable's frame shows them
about = rig.pose.bones["hips"].head.copy()
quarter = Matrix.Rotation(math.radians(90), 4, "Z")
kept = cam.matrix_world.copy()
cam.matrix_world = Matrix.Translation(about) @ quarter @ Matrix.Translation(-about) @ kept
update()
truth["side"] = {name: pixel(point)[0] for name, point in world_points.items()}
scene.render.engine, scene.cycles.samples = "CYCLES", 8
scene.render.film_transparent, scene.render.resolution_percentage = True, 50
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = folder + "/side.png"
bpy.ops.render.render(write_still=True)
scene.render.resolution_percentage = 100
cam.matrix_world = kept
update()
open(folder + "/truth.json", "w").write(json.dumps(truth))

scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
clay = material("Clay", (0.6, 0.6, 0.6, 1))
bpy.context.view_layer.material_override = clay
scene.view_settings.view_transform = "Standard"
scene.render.filepath = folder + "/reference.png"
bpy.ops.render.render(write_still=True)
# The depth: gray from the distance ahead of the camera
depth = bpy.data.materials.new("Depth")
tree = depth.node_tree
tree.nodes.clear()
camera_data, ranged = tree.nodes.new("ShaderNodeCameraData"), tree.nodes.new("ShaderNodeMapRange")
ranged.inputs["From Min"].default_value, ranged.inputs["From Max"].default_value = 2.0, 4.5
ranged.inputs["To Min"].default_value, ranged.inputs["To Max"].default_value = 1.0, 0.0
emission, out = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeOutputMaterial")
tree.links.new(camera_data.outputs["View Z Depth"], ranged.inputs["Value"])
tree.links.new(ranged.outputs[0], emission.inputs["Color"])
tree.links.new(emission.outputs[0], out.inputs["Surface"])
bpy.context.view_layer.material_override = depth
scene.view_settings.view_transform = "Raw"
scene.render.filepath = folder + "/depth.png"
bpy.ops.render.render(write_still=True)
"""

# The faces a person reading the reference would give
FACES = {"palm.R": "camera", "palm.L": "down"}
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
needs_blender = pytest.mark.skipif(not BLENDER, reason="needs Blender: set BLENDER or put blender on the path")


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The test character's files, its reference and depth pictures, and the truth, built once."""
    pytest.importorskip("PIL")
    folder = tmp_path_factory.mktemp("pose")
    script = folder / "scene.py"
    script.write_text(SCENE)
    built = subprocess.run(
        [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script), "--", str(folder)], capture_output=True, text=True, timeout=600
    )
    assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-1000:]
    return folder


def tool(folder: Path, *arguments: str) -> dict:
    """Run a command of the tool and read its one line."""
    run = subprocess.run(
        [sys.executable, str(TOOL), *arguments, "--out", str(folder / "out")], capture_output=True, text=True, timeout=600, env={**os.environ, "BLENDER": BLENDER}
    )
    assert run.returncode == 0, run.stderr[-2000:]
    lines = run.stdout.strip().splitlines()
    assert len(lines) == 1, run.stdout
    return json.loads(lines[0])


def run_elsewhere(folder: Path, posed: str, marks: str) -> dict:
    """Solve one limb of a pass file into another folder."""
    run = subprocess.run(
        [sys.executable, str(TOOL), "solve", posed, "--points", marks, "--reference", str(folder / "reference.png"), "--parts", "left_leg", "--out", str(folder / "elsewhere")],
        capture_output=True, text=True, timeout=600, env={**os.environ, "BLENDER": BLENDER},
    )
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout)


def noisy_marks(folder: Path, name: str, noise: tuple[float, float] = (5.0, 10.0)) -> Path:
    """A marks file of the truth's points, each thrown off by a few pixels, as a person or a vision model marks them."""
    truth = json.loads((folder / "truth.json").read_text())
    throw = random.Random(11)
    points = {}
    for mark, (x, y) in truth["points"].items():
        far, around = throw.uniform(*noise), throw.uniform(0, 2 * math.pi)
        points[mark] = [round(x + far * math.cos(around)), round(y + far * math.sin(around))]
    path = folder / name
    path.write_text(json.dumps({"points": points, "faces": FACES}))
    return path


def with_side_view(folder: Path, marks: Path) -> Path:
    """The marks with those of the turntable frame a quarter turn around, at its own half size."""
    truth = json.loads((folder / "truth.json").read_text())
    throw = random.Random(12)
    side = {mark: [round(x / 2 + throw.uniform(-4, 4)), round(y / 2 + throw.uniform(-4, 4))] for mark, (x, y) in truth["side"].items()}
    path = folder / "views.json"
    path.write_text(json.dumps({**json.loads(marks.read_text()), "views": [{"frame": 30, "of": 120, "picture": "side.png", "points": side}]}))
    return path


def joint_errors(folder: Path, posed: Path) -> tuple[float, float]:
    """How far a posed file's limbs are from the truth: the mean and the worst turn of a limb's direction, in degrees."""
    script = folder / "read.py"
    script.write_text(
        "import bpy, json\n"
        "bpy.context.scene.frame_set(bpy.context.scene.frame_current + 3)\n"
        "rig = bpy.data.objects['Rig']\n"
        "shown = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())\n"
        "print('READ ' + json.dumps({b.name: [list(r) for r in b.matrix.to_3x3().normalized()] for b in shown.pose.bones}))\n"
    )
    read = subprocess.run([BLENDER, "-b", str(posed), "--factory-startup", "--python", str(script)], capture_output=True, text=True, timeout=300)
    turns = json.loads(next(line for line in read.stdout.splitlines() if line.startswith("READ "))[5:])
    truth = json.loads((folder / "truth.json").read_text())["turns"]
    limbs = [f"{bone}.{side}" for bone in ("upper_arm", "forearm", "thigh", "shin") for side in "LR"]
    angles = [math.degrees(math.acos(max(-1.0, min(1.0, float(np.array(turns[name])[:, 1] @ np.array(truth[name])[:, 1]))))) for name in limbs]
    return float(np.mean(angles)), float(max(angles))


@needs_blender
def test_the_rig_is_told_in_words_with_the_sides_as_the_camera_sees_them(made: Path) -> None:
    rig = tool(made, "rig", str(made / "character.blend"))
    assert rig["left"]["upper_arm"] == "upper_arm.L" and rig["right"]["shin"] == "shin.R"
    assert rig["left"]["fingers"]["index"] == 2
    assert "LEFT hand is on the picture's right" in rig["in_the_picture"]
    assert "HairRig" in rig["parented_to_head"] and "hair.front" in rig["accessory_examples"]
    assert Path(rig["picture"]).is_file()


@needs_blender
def test_a_pose_the_files_already_hold_is_found_and_listed_first(made: Path) -> None:
    marks = noisy_marks(made, "marks.json")
    for files in (["character.blend"], ["tpose.blend", "animated.glb"]):
        listed = tool(made, "poses", *(str(made / name) for name in files), "--points", str(marks), "--reference", str(made / "reference.png"))
        first = listed["poses"][0]
        assert first["label"].endswith("@ 40") and ("strike" in first["label"] or "animated.glb" in first["label"]), listed["poses"][:3]
        assert first["error_px"] < 30
        assert Path(listed["picture"]).is_file()


@needs_blender
def test_starting_from_the_animations_end_the_solve_reaches_the_target_and_the_pose_holds(made: Path) -> None:
    marks = noisy_marks(made, "marks.json")
    before = (made / "character.blend").read_bytes()
    solved = tool(made, "solve", str(made / "character.blend"), "--points", str(marks), "--reference", str(made / "reference.png"), "--depth", str(made / "depth.png"))
    assert solved["started_from"] == "strike @ 40"
    assert solved["holds"] and any("idle" in line for line in solved["set_aside"])
    assert solved["mean_px"] < 10
    assert Path(solved["picture"]).is_file() and Path(solved["progress"]).is_file()
    assert (made / "character.blend").read_bytes() == before, "the file read is never written"
    mean, worst = joint_errors(made, Path(solved["posed"]))
    assert mean < 10 and worst < 25, (mean, worst)


@needs_blender
def test_from_a_t_pose_marks_and_depth_recover_the_crouch_without_touching_hair(made: Path) -> None:
    marks = noisy_marks(made, "marks.json")
    solved = tool(made, "solve", str(made / "tpose.blend"), "--points", str(marks), "--reference", str(made / "reference.png"), "--depth", str(made / "depth.png"))
    assert solved["holds"] and solved["mean_px"] < 14 < solved["start_mean_px"]
    mean, worst = joint_errors(made, Path(solved["posed"]))
    assert mean < 15 and worst < 40, (mean, worst)
    script = made / "hair.py"
    script.write_text("import bpy, json\nrig = bpy.data.objects['Rig']\nprint('READ ' + json.dumps([list(r) for r in rig.pose.bones['hair.front'].matrix_basis]))\n")
    read = subprocess.run([BLENDER, "-b", solved["posed"], "--factory-startup", "--python", str(script)], capture_output=True, text=True, timeout=300)
    hair = json.loads(next(line for line in read.stdout.splitlines() if line.startswith("READ "))[5:])
    assert np.abs(np.array(hair) - np.eye(4)).max() < 1e-5

    again = tool(made, "solve", solved["posed"], "--points", str(marks), "--reference", str(made / "reference.png"), "--parts", "left_arm")
    assert again["pass"] == solved["pass"] + 1 and again["posed"].endswith(f"-pass-{again['pass']}.blend")
    elsewhere = run_elsewhere(made, solved["posed"], str(marks))
    assert elsewhere["pass"] == solved["pass"] + 1, "a pass solved from a pass file follows it, wherever it is written"
    assert again["started_from"] == "as the file renders now" and again["moved_parts"] == ["left_arm"]

    final = tool(made, "final", again["posed"], "--samples", "4")
    from PIL import Image

    with Image.open(final["picture"]) as picture:
        assert picture.mode == "RGBA" and picture.size == (2266, 1488)
        assert picture.getchannel("A").getextrema() == (0, 255)
    assert final["pose_unchanged_by_render"]


@needs_blender
def test_a_turntable_frame_settles_what_one_camera_cannot(made: Path) -> None:
    marks = with_side_view(made, noisy_marks(made, "marks.json"))
    solved = tool(made, "solve", str(made / "tpose.blend"), "--points", str(marks), "--reference", str(made / "reference.png"))
    mean, worst = joint_errors(made, Path(solved["posed"]))
    assert mean < 6 and worst < 15, (mean, worst)
    assert not [line for line in solved["warnings"] if "Only one view" in line]


@needs_blender
def test_a_mark_the_rig_has_no_place_for_is_refused_in_a_sentence(made: Path) -> None:
    marks = made / "bad.json"
    marks.write_text(json.dumps({"points": {"tail": [1, 2]}, "size": [2266, 1488]}))
    run = subprocess.run(
        [sys.executable, str(TOOL), "solve", str(made / "tpose.blend"), "--points", str(marks), "--out", str(made / "out")],
        capture_output=True, text=True, timeout=300, env={**os.environ, "BLENDER": BLENDER},
    )
    assert run.returncode == 1 and "no joint named tail" in run.stderr and not run.stdout


def test_a_part_deep_inside_another_is_pushed_out_toward_the_camera() -> None:
    figure, rig, solve = solver()
    seen = camera()
    basis = aimed(figure, figure.rest_basis(), "upper_arm.L", (-0.3, 0.0, -1.0))
    hand = figure.index["hand.L"]
    pairs = solve.clip_pairs([figure.index["upper_arm.L"]])
    deep = solve.clip_depths(figure.pose(basis), pairs)
    assert any(pair[0] == hand and depth > 0 for pair, depth in zip(pairs, deep)), "the arm was aimed into the body"
    target = pose_math.Target(seen, marks_of(solve, basis, ["elbow.L", "wrist.L", "hand.L"]))
    solved, _ = solve.solve(figure.rest_basis(), [target], parts=["left_arm"])
    after = solve.clip_depths(figure.pose(solved), pairs)
    assert after.max() < max(solve.clip_depths(figure.pose(basis), pairs).max() / 2, 0.02)


def test_a_part_named_in_front_is_ordered_before_the_other_and_a_wrong_name_is_refused() -> None:
    figure, rig, solve = solver()
    seen = camera()
    target = pose_math.Target(seen, {})
    rules = solve.sight_rules([target], [("hand.L", "shin.L")], set())
    assert rules == [(solve.part_bones("left hand"), [figure.index["shin.L"]])]
    with pytest.raises(ValueError, match="body part"):
        solve.sight_rules([target], [("hand", "shin.L")], set())
    eye = np.zeros(3)
    start, end = np.array([[-1.0, 0.0, 2.0]]), np.array([[1.0, 0.0, 2.0]])
    past = pose_math.behind(eye, np.array([[0.0, 0.0, 3.0], [0.0, 0.0, 1.0]]), start, end, np.array([0.2]))
    assert past[0, 0] > 1.0 and past[1, 0] == 0.0


def test_a_silhouette_is_drawn_from_triangles_and_a_turn_is_searched_for() -> None:
    corners = np.array([[2.0, 2.0], [8.0, 2.0], [8.0, 6.0], [2.0, 6.0]])
    mask = pose_math.raster(corners, np.array([[0, 1, 2], [0, 2, 3]]), (0, 0, 10, 8), (10, 8))
    assert mask.sum() == 24 and mask[2:6, 2:8].all()
    values, cost = pose_math.pattern_search(lambda tried: abs(float(tried[0]) - 0.7), np.array([0.5]), np.array([1.0]), 6)
    assert cost < 0.05 and abs(values[0] - 0.7) < 0.05


def test_a_file_of_names_and_places_is_read_as_its_points(tmp_path: Path) -> None:
    flat = tmp_path / "flat.json"
    flat.write_text(json.dumps({"wrist.L": [1, 2]}))
    run = subprocess.run(
        [sys.executable, "-c", "import sys, json, pose_tool; print(json.dumps(pose_tool.read_marks(sys.argv[1])))", str(flat)],
        capture_output=True, text=True, timeout=60, cwd=HERE,
    )
    assert json.loads(run.stdout) == {"points": {"wrist.L": [1, 2]}}, run.stderr


def test_a_place_without_a_name_is_cropped_as_spot_and_a_bad_one_is_refused(tmp_path: Path) -> None:
    pytest.importorskip("PIL")
    from PIL import Image

    Image.new("RGBA", (400, 300), (0, 0, 0, 0)).save(tmp_path / "target.png")
    command = [sys.executable, str(TOOL), "reference", str(tmp_path / "target.png"), "--out", str(tmp_path / "out"), "--at"]
    run = subprocess.run([*command, "100,90"], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0 and json.loads(run.stdout)["parts"] == ["spot"], run.stderr
    assert subprocess.run([*command, "here"], capture_output=True, text=True, timeout=120).returncode != 0
