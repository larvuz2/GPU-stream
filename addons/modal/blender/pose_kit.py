# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Posing a character, the part that runs inside Blender.

    blender -b --factory-startup --python-exit-code 1 --python pose_kit.py -- '{"tool": "solve", ...}'

`pose_tool.py` starts a Blender without a window, hands it one request, and
draws the sheets from what comes back: one line, `MOODY_TOOL ` and JSON, with
`error` in it where the request is refused (`Refused`). The arithmetic is
`pose_math.py`. `pose` poses from body terms instead of marks (`body_pose.py`),
on a humanoid or a four-legged rig, giving a figure without one a skeleton
(`auto_rig.py`), saying first where a pose tore it, and showing a model of the
asset kit in its own materials.

**Poses the files already hold** are read first (`gather`): the rest pose, the
pose the file renders as it was saved, every frame of every action that moves
the rig, and the actions of other files (a GLB's animation beside the rigged
`.blend`), carried onto the rig by bone name as turns from rest in the world,
since importers give the same bone different axes (`carry_over`). Marked
points rank them all, so a pose that is already there is found before any is
solved.

**A pose holds** (`hold`). An action, an NLA track, a driver, or a constraint
left on a bone overrides a pose set by hand at the next frame change, which is
at the latest the render. Writing a pose therefore mutes them all on the
body's bones; the action that was active is kept in a muted NLA track, and
nothing is deleted. The result is read back after a frame change (`holds`).

**The input file is never written.** Each solve saves a new `.blend` with its
textures packed and a camera named `CAMERA`; clay materials, lights of the
kit's own, and render settings are set only after that save, in memory.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# Beside this file, and `render_kit.py` one folder up, in the image and in the source tree alike
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

import auto_rig  # noqa: E402
import body_pose  # noqa: E402
import figure_parts  # noqa: E402
import moody_blender  # noqa: E402
import pose_math  # noqa: E402
import props  # noqa: E402
from render_kit import RESULT_PREFIX  # noqa: E402

CAMERA = "Pose camera"
# The long side of the renders a pose is compared in, and of one on the sheet of poses; samples of each
RENDER_SIDE = 1400
TILE_SIDE = 420
SAMPLES = 8
FINAL_SAMPLES = 48
# The most frames of one action that are tried, and the most tiles a sheet of poses holds
FRAMES_TRIED = 400
TILES = 24
# The directions a mesh's insideness is read along, a few of them since a part's mesh may be open at its joints;
# how many of a part's points are read; and how much more of a part may lie inside another than at rest
RAYS = tuple(Vector(direction).normalized() for direction in ((0.91, 0.33, 0.25), (-0.27, 0.93, 0.21), (0.19, -0.31, 0.93), (-0.88, -0.42, -0.2), (0.3, 0.2, -0.93)))
POINTS_READ = 240
BURIED_ALLOWED = 0.04
# What of two parts in each other shows in a picture: the share of one inside, or how many faces cross; and the most pairs said
SEEN_PERCENT, SEEN_FACES, SEEN_MOST = 4, 60, 4
# How much of a part asked to be in front may still be behind the other, where the two meet
BEHIND_ALLOWED = 0.05
# How near the middle of a part's flesh, as a share of its points, its capsule's radius is read
FLESH = 0.85
NOT_FLESH = re.compile(r"hair|hat|brow|lash", re.IGNORECASE)


class Refused(Exception):
    """What the kit will not do, as a sentence for whoever asked."""


def load(path: str) -> None:
    """Open a `.blend`, or import a GLB, glTF, or FBX into an empty scene."""
    if not os.path.isfile(path):
        raise Refused(f"There is no file at {path}.")
    if path.lower().endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bring_in(path)


def bring_in(path: str) -> tuple[list[bpy.types.Object], list[bpy.types.Action]]:
    """Add another file's objects to the scene; the objects and the actions that came.

    Raises:
        Refused: for another kind of file, or one Blender's importer fails on, with what it had brought removed.
    """
    objects, actions = set(bpy.data.objects), set(bpy.data.actions)
    kind = os.path.splitext(path)[1].lower()
    try:
        if kind in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=path)
        elif kind == ".fbx":
            bpy.ops.import_scene.fbx(filepath=path)
        elif kind == ".blend":
            with bpy.data.libraries.load(path) as (source, target):
                target.objects, target.actions = source.objects, source.actions
            for thing in target.objects:
                bpy.context.scene.collection.objects.link(thing)
        else:
            raise Refused(f"A character is read from a .blend, .glb, .gltf, or .fbx file, not {os.path.basename(path)}.")
    except RuntimeError as error:
        for thing in [thing for thing in bpy.data.objects if thing not in objects]:
            bpy.data.objects.remove(thing)
        for action in [action for action in bpy.data.actions if action not in actions]:
            bpy.data.actions.remove(action)
        raise Refused(f"Blender could not read {os.path.basename(path)}. Ask for it as a .glb, or export it again.") from error
    return [thing for thing in bpy.data.objects if thing not in objects], [action for action in bpy.data.actions if action not in actions]


def array(matrix: Matrix) -> np.ndarray:
    """A Blender matrix as an array."""
    return np.array(matrix, dtype=float)


def skeleton_of(arm: bpy.types.Object) -> pose_math.Skeleton:
    """An armature's bones as `pose_math` takes them."""
    bones = list(arm.data.bones)
    index = {bone.name: i for i, bone in enumerate(bones)}
    return pose_math.Skeleton(
        [bone.name for bone in bones],
        [index[bone.parent.name] if bone.parent else -1 for bone in bones],
        [array(bone.matrix_local) for bone in bones],
        [bone.length for bone in bones],
    )


class Character:
    """The rig to pose: the scene's armature with the most of a body, its bones, roles, and marks."""

    def __init__(self) -> None:
        rigs = [(thing, skeleton_of(thing)) for thing in bpy.context.scene.objects if thing.type == "ARMATURE"]
        if not rigs:
            raise Refused("The file has no armature: there is no rig to pose.")
        found = [(arm, skeleton, pose_math.classify(skeleton)) for arm, skeleton in rigs]
        self.arm, self.skeleton, self.rig = max(found, key=lambda one: (len(one[2].body()), len(one[1].names)))
        self.others = [thing for thing, _ in rigs if thing != self.arm]
        self.world = array(self.arm.matrix_world)
        # What has been muted so far for a pose to hold, in words
        self.aside: list[str] = []
        self.meshes = [thing for thing in bpy.context.scene.objects if thing.type == "MESH" and not thing.hide_render and self.bone_of_object(thing) is not False]
        self.marks = pose_math.landmarks(self.skeleton, self.rig, self.head_offsets())
        self.solver = pose_math.Solver(self.skeleton, self.rig, self.marks, self.world)
        self.solver.radii.update(self.flesh())

    def bone_of_object(self, thing: bpy.types.Object) -> str | None | bool:
        """The bone a whole object hangs from (through other rigs and parents), `None` for a skinned one, `False` for one that is not the character's."""
        step = thing
        while step is not None:
            if any(modifier.type == "ARMATURE" and modifier.object == self.arm for modifier in step.modifiers):
                return None
            if step.parent == self.arm:
                return step.parent_bone if step.parent_type == "BONE" else None
            step = step.parent
        return False

    def bones_of_vertices(self, thing: bpy.types.Object, count: int) -> list[str | None]:
        """For each vertex of a mesh, the bone that carries it most."""
        whole = self.bone_of_object(thing)
        if whole:
            return [whole] * count
        groups = {group.index: group.name for group in thing.vertex_groups if group.name in self.skeleton.index}
        out: list[str | None] = []
        for vertex in thing.data.vertices:
            weights = [(element.weight, groups[element.group]) for element in vertex.groups if element.group in groups]
            out.append(max(weights)[1] if weights else None)
        return out + [None] * (count - len(out))

    def evaluated(self, thing: bpy.types.Object) -> tuple[np.ndarray, list[list[int]]]:
        """A mesh as it stands now: its vertices in the world and its faces."""
        shape = thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = shape.to_mesh()
        points = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", points)
        faces = [list(polygon.vertices) for polygon in mesh.polygons]
        shape.to_mesh_clear()
        world = array(shape.matrix_world)
        return points.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3], faces

    def head_offsets(self) -> dict[str, np.ndarray]:
        """The face's points in the head bone's space, measured on the head's mesh at rest (hair left out); nothing where no mesh is the head's."""
        head = self.rig.roles.get("head")
        if not head:
            return {}
        self.arm.data.pose_position = "REST"
        bpy.context.view_layer.update()
        found = []
        for thing in self.meshes:
            if re.search(r"hair|hat|brow|lash", thing.name, re.IGNORECASE):
                continue
            points, _ = self.evaluated(thing)
            bones = self.bones_of_vertices(thing, len(points))
            found.append(points[[i for i, bone in enumerate(bones) if bone == head]])
        self.arm.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        points = np.concatenate(found) if found else np.empty((0, 3))
        if len(points) < 8:
            return {}
        turn = self.world[:3, :3]
        up, forward, left = (pose_math.unit(turn @ axis) for axis in (self.rig.up, self.rig.forward, self.rig.left))
        middle = points.mean(axis=0)
        front = points[(points - middle) @ forward > 0]
        picked = {
            "nose": points[np.argmax((points - middle) @ forward)],
            "head_top": points[np.argmax((points - middle) @ up - 0.3 * np.abs((points - middle) @ forward))],
            "chin": front[np.argmin((front - middle) @ up)],
            "ear.L": points[np.argmax((points - middle) @ left)],
            "ear.R": points[np.argmin((points - middle) @ left)],
        }
        back = np.linalg.inv(self.world @ self.skeleton.rest[self.skeleton.index[head]])
        return {name: (back @ np.append(point, 1))[:3] for name, point in picked.items()}

    def shape(self) -> tuple[pose_math.Shape, list[bool]]:
        """The character's meshes as they stand, joined, with each point's four heaviest bones; and whether each point is flesh rather than hair or a hat."""
        points, triangles, bones, weights, flesh = [], [], [], [], []
        count = 0
        for thing in self.meshes:
            shown = thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = shown.to_mesh()
            mesh.calc_loop_triangles()
            here = np.empty(len(mesh.vertices) * 3)
            mesh.vertices.foreach_get("co", here)
            faces = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int64)
            mesh.loop_triangles.foreach_get("vertices", faces)
            index, weight = np.full((len(mesh.vertices), 4), -1), np.zeros((len(mesh.vertices), 4))
            whole = self.bone_of_object(thing)
            if whole:
                index[:, 0], weight[:, 0] = self.skeleton.index[whole], 1.0
            else:
                groups = {group.index: self.skeleton.index[group.name] for group in thing.vertex_groups if group.name in self.skeleton.index}
                for number, vertex in enumerate(mesh.vertices):
                    held = sorted(((e.weight, groups[e.group]) for e in vertex.groups if e.group in groups), reverse=True)[:4]
                    total = sum(one[0] for one in held)
                    for slot, (share, bone) in enumerate(held if total > 0 else []):
                        index[number, slot], weight[number, slot] = bone, share / total
            shown.to_mesh_clear()
            world = array(shown.matrix_world)
            points.append(here.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
            triangles.append(faces.reshape(-1, 3) + count)
            bones.append(index)
            weights.append(weight)
            flesh += [not NOT_FLESH.search(thing.name)] * len(index)
            count += len(index)
        if not count:
            return pose_math.Shape(np.empty((0, 3)), np.empty((0, 3), dtype=np.int64), np.empty((0, 4), dtype=np.int64), np.empty((0, 4))), []
        return pose_math.Shape(np.concatenate(points), np.concatenate(triangles), np.concatenate(bones), np.concatenate(weights)), flesh

    def flesh(self) -> dict[int, float]:
        """The radius of each body bone's capsule, measured on the mesh at rest around the bone."""
        self.arm.data.pose_position = "REST"
        bpy.context.view_layer.update()
        shape, flesh = self.shape()
        self.arm.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        if not flesh:
            return {}
        posed = self.skeleton.pose(self.skeleton.rest_basis())
        out = {}
        solid = np.array(flesh)
        for bone in self.solver.parts_of:
            here = shape.points[solid & (shape.bones[:, 0] == bone)]
            if len(here) >= 8:
                start, end, _ = self.solver.capsules(posed, [bone])
                out[bone] = float(np.quantile(pose_math.to_segments(here, start, end), FLESH))
        return out

    def read_pose(self) -> list[np.ndarray]:
        """The pose the rig is in as Blender evaluates it, whatever drives it."""
        bpy.context.view_layer.update()
        shown = self.arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return self.skeleton.basis_of([array(shown.pose.bones[name].matrix) for name in self.skeleton.names])

    def joints_now(self) -> np.ndarray:
        """Every bone's head in the world, as Blender evaluates it."""
        bpy.context.view_layer.update()
        shown = self.arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        world = array(shown.matrix_world)
        return np.array([(world @ np.append(shown.pose.bones[name].head, 1))[:3] for name in self.skeleton.names])


def curves(action: bpy.types.Action) -> list[bpy.types.FCurve]:
    """Every curve of an action."""
    return [curve for layer in action.layers for strip in layer.strips for bag in strip.channelbags for curve in bag.fcurves]


def moves(action: bpy.types.Action, skeleton: pose_math.Skeleton) -> bool:
    """Whether an action keys a bone of the skeleton."""
    keyed = (re.match(r'pose\.bones\["(.+?)"\]', curve.data_path) for curve in curves(action))
    return any(found and found[1] in skeleton.index for found in keyed)


def played(arm: bpy.types.Object, action: bpy.types.Action, skeleton: pose_math.Skeleton):
    """Each tried frame of an action on an armature, as `(frame, basis)`, with the armature's own animation set aside and put back."""
    scene = bpy.context.scene
    data = arm.animation_data or arm.animation_data_create()
    before = (data.action, getattr(data, "action_slot", None), data.use_nla, scene.frame_current, [bone.matrix_basis.copy() for bone in arm.pose.bones])
    data.use_nla = False
    for bone in arm.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    data.action = action
    if data.action_slot is None and action.slots:
        data.action_slot = action.slots[0]
    first, last = (int(round(value)) for value in action.frame_range)
    frames = sorted({*range(first, last + 1, max(1, (last - first) // FRAMES_TRIED)), last})
    try:
        for frame in frames:
            scene.frame_set(frame)
            shown = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
            yield frame, skeleton.basis_of([array(shown.pose.bones[name].matrix) for name in skeleton.names])
    finally:
        data.action = before[0]
        if before[0] is not None and before[1] is not None:
            data.action_slot = before[1]
        data.use_nla = before[2]
        for bone, basis in zip(arm.pose.bones, before[4]):
            bone.matrix_basis = basis
        scene.frame_set(before[3])


def bare(name: str) -> str:
    """A bone's name as two files would share it."""
    return re.sub(r"\.\d{3}$", "", name.split(":")[-1]).lower()


def carry_over(source: bpy.types.Object, its: pose_math.Skeleton, its_rig: pose_math.Rig, basis: list[np.ndarray], character: Character) -> list[np.ndarray]:
    """Another armature's pose on the character: each bone of a shared name turned from rest as the source's is, in the world."""
    skeleton, world = character.skeleton, character.world
    theirs = array(source.matrix_world)

    def frame(rig: pose_math.Rig, at: np.ndarray) -> np.ndarray:
        return pose_math.orthonormal(np.stack([at[:3, :3] @ rig.left, at[:3, :3] @ rig.forward, at[:3, :3] @ rig.up], axis=1))

    align = frame(character.rig, world) @ frame(its_rig, theirs).T
    posed = its.pose(basis)
    named = {bare(name): i for i, name in enumerate(its.names)}
    hips = character.rig.roles.get("hips")

    def height(rest: list[np.ndarray], at: np.ndarray, rig: pose_math.Rig) -> float:
        return float(np.ptp([(at[:3, :3] @ matrix[:3, 3]) @ pose_math.unit(at[:3, :3] @ rig.up) for matrix in rest])) or 1.0

    scale = height(skeleton.rest, world, character.rig) / height(its.rest, theirs, its_rig)
    result, mine = skeleton.rest_basis(), [None] * len(skeleton.names)
    turned = pose_math.orthonormal(world[:3, :3])
    for bone in skeleton.order:
        parent = skeleton.parents[bone]
        base = skeleton.local[bone] if parent < 0 else mine[parent] @ skeleton.local[bone]
        other = named.get(bare(skeleton.names[bone]))
        if other is not None:
            delta = pose_math.orthonormal(theirs[:3, :3] @ posed[other][:3, :3]) @ pose_math.orthonormal(theirs[:3, :3] @ its.rest[other][:3, :3]).T
            wanted = align @ delta @ align.T @ pose_math.orthonormal(world[:3, :3] @ skeleton.rest[bone][:3, :3])
            result[bone][:3, :3] = pose_math.orthonormal(base[:3, :3]).T @ turned.T @ wanted
            if skeleton.names[bone] == hips:
                travel = align @ (theirs[:3, :3] @ (posed[other][:3, 3] - its.rest[other][:3, 3])) * scale
                result[bone][:3, 3] = np.linalg.solve(world[:3, :3] @ base[:3, :3], travel)
        mine[bone] = base @ result[bone]
    return result


def gather(character: Character, others: list[str]) -> list[dict]:
    """Every pose the file and the other files already hold, each `{label, action, frame, basis, keyframe}`.

    `keyframe` marks an action's first, last, and farthest-from-rest frame, the ones a sheet shows.
    """
    skeleton = character.skeleton
    found = [
        {"label": "rest pose", "basis": skeleton.rest_basis(), "keyframe": True},
        {"label": "as the file renders now", "basis": character.read_pose(), "keyframe": True},
    ]

    def add(prefix: str, arm: bpy.types.Object, action: bpy.types.Action, its: pose_math.Skeleton, its_rig: pose_math.Rig | None) -> None:
        frames = []
        for frame, basis in played(arm, action, its):
            if its_rig is not None:
                basis = carry_over(arm, its, its_rig, basis, character)
            frames.append({"label": f"{prefix}{action.name} @ {frame}", "action": action.name, "frame": frame, "basis": basis, "keyframe": False})
        if not frames:
            return
        rest = np.array([matrix[:3, 3] for matrix in skeleton.pose(skeleton.rest_basis())])
        far = max(range(len(frames)), key=lambda i: float(np.linalg.norm(np.array([m[:3, 3] for m in skeleton.pose(frames[i]["basis"])]) - rest, axis=1).sum()))
        for i in (0, far, len(frames) - 1):
            frames[i]["keyframe"] = True
        found.extend(frames)

    for action in [action for action in bpy.data.actions if moves(action, skeleton)]:
        add("", character.arm, action, skeleton, None)
    for path in others:
        try:
            objects, actions = bring_in(path)
        except Refused as error:
            character.rig.warnings.append(str(error))
            continue
        for arm in [thing for thing in objects if thing.type == "ARMATURE"]:
            its = skeleton_of(arm)
            its_rig = pose_math.classify(its)
            for action in [action for action in actions if moves(action, its)]:
                add(f"{os.path.basename(path)}: ", arm, action, its, its_rig)
        for thing in objects:
            bpy.data.objects.remove(thing)
        for action in actions:
            bpy.data.actions.remove(action)
    bpy.context.view_layer.update()
    return found


def camera_from_scene(width: int, height: int) -> pose_math.Camera | None:
    """The scene's camera, seen at a picture's size."""
    thing = bpy.context.scene.camera
    if thing is None or thing.data.type != "PERSP":
        return None
    data, matrix = thing.data, array(thing.matrix_world)
    vertical = data.sensor_fit == "VERTICAL"
    side = height if vertical else (width if data.sensor_fit == "HORIZONTAL" else max(width, height))
    focal = data.lens / (data.sensor_height if vertical else data.sensor_width) * side
    center = (width / 2 - data.shift_x * max(width, height), height / 2 + data.shift_y * max(width, height))
    return pose_math.Camera(matrix[:3, 3], pose_math.orthonormal(matrix[:3, :3]), focal, width, height, center)


def camera_to_json(camera: pose_math.Camera, source: str) -> dict:
    """A camera as `camera_from_json` reads it."""
    center = camera.center or (camera.width / 2, camera.height / 2)
    return {
        "position": [round(float(v), 6) for v in camera.position], "axes": camera.axes.tolist(), "focal": float(camera.focal),
        "width": camera.width, "height": camera.height, "center": list(center), "source": source,
    }


def camera_from_json(kept: dict, width: int, height: int) -> pose_math.Camera:
    """A kept camera, at a picture's size."""
    scale = max(width, height) / max(kept["width"], kept["height"])
    center = (width / 2 + (kept["center"][0] - kept["width"] / 2) * scale, height / 2 + (kept["center"][1] - kept["height"] / 2) * scale)
    return pose_math.Camera(np.array(kept["position"]), np.array(kept["axes"]), kept["focal"] * scale, width, height, center)


def front_camera(character: Character, width: int, height: int, basis: list[np.ndarray] | None = None) -> pose_math.Camera:
    """A camera that looks the character in the face and holds all of it."""
    posed = character.skeleton.pose(basis or character.skeleton.rest_basis())
    heads = np.array([character.solver.place(matrix, np.zeros(3)) for matrix in posed])
    middle = (heads.min(axis=0) + heads.max(axis=0)) / 2
    radius = float(np.linalg.norm(heads - middle, axis=1).max()) * 1.2
    focal = 50 / 36 * max(width, height)
    distance = focal * radius / (min(width, height) / 2)
    position = middle + character.solver.forward * distance
    return pose_math.Camera(position, pose_math.look_at(position, middle, character.solver.up), focal, width, height)


def choose_camera(character: Character, asked: dict, poses: list[dict], marks: dict[str, np.ndarray], size: tuple[int, int]) -> tuple[pose_math.Camera, str]:
    """The camera to look through, and where it came from: the one kept for this work, the file's, one fitted to the marks, or a front view."""
    width, height = size
    if asked.get("camera") and os.path.isfile(asked["camera"]):
        with open(asked["camera"]) as kept:
            data = json.load(kept)
        return camera_from_json(data, width, height), f"the camera kept for this work ({data['source']})"
    scene = camera_from_scene(width, height)
    if scene is not None:
        return scene, "the file's camera"
    usable = [name for name in marks if name in character.marks]
    if len(usable) >= 4:
        return fit_to_marks(character, [pose for pose in poses if pose["keyframe"]], marks, size)[0], "fitted to the marks"
    return front_camera(character, width, height), "a front view (the file has no camera and too few joints are marked)"


def fit_to_marks(character: Character, poses: list[dict], marks: dict[str, np.ndarray], size: tuple[int, int]) -> tuple[pose_math.Camera, float, dict]:
    """The camera and the pose among `poses` that together put the joints nearest their marks, with the mean miss in pixels."""
    usable = [name for name in marks if name in character.marks]
    pixels = np.array([marks[name] for name in usable])
    tried: list[tuple[float, int, pose_math.Camera]] = []
    for i, pose in enumerate(poses[:TILES]):
        camera, miss = pose_math.fit_camera(character.solver.locate(pose["basis"], usable), pixels, *size, character.solver.up, character.solver.forward)
        tried.append((miss, i, camera))
    miss, i, camera = min(tried, key=lambda one: (one[0], one[1]))
    return camera, miss, poses[i]


def pixels_of(path: str) -> np.ndarray:
    """A picture as `(height, width, 4)` numbers from 0 to 1, top row first, as the file holds them (no color transform)."""
    if not os.path.isfile(path):
        raise Refused(f"There is no picture at {path}.")
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    width, height = image.size
    values = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(values)
    bpy.data.images.remove(image)
    return values.reshape(height, width, 4)[::-1]


def grays_under(path: str, marks: dict[str, np.ndarray], size: tuple[int, int]) -> dict[str, float]:
    """What a depth picture reads at each mark: the middle value of the few pixels there that are not background."""
    image = pixels_of(path)
    height, width = image.shape[:2]
    corner = image[0, 0]
    out = {}
    for name, point in marks.items():
        x, y = int(point[0] * width / size[0]), int(point[1] * height / size[1])
        window = image[max(0, y - 3) : y + 4, max(0, x - 3) : x + 4].reshape(-1, 4)
        there = window[(window[:, 3] > 0.5) & (np.abs(window[:, :3] - corner[:3]).max(axis=1) > 0.004)] if len(window) else window
        if len(there) >= 5:
            out[name] = float(np.median(there[:, 0]))
    return out


def outline_of(path: str, size: tuple[int, int]) -> np.ndarray | None:
    """The reference's silhouette at the marks' size: its alpha where it has one, else what differs from a plain background; `None` for a busy one."""
    image = pixels_of(path)
    height, width = image.shape[:2]
    if image[..., 3].min() < 16 / 255:
        mask = image[..., 3] > 0.5
    else:
        mask = np.abs(image[..., :3] - image[0, 0, :3]).max(axis=2) > 10 / 255
        border = np.concatenate([mask[0], mask[-1], mask[:, 0], mask[:, -1]])
        if border.mean() >= 0.25:
            return None
    rows, columns = (np.arange(size[1]) * height // size[1]), (np.arange(size[0]) * width // size[0])
    return mask[np.ix_(rows, columns)]


def marked(asked: dict, key: str = "points") -> dict[str, np.ndarray]:
    """The marks of a request, as arrays."""
    return {name: np.array(point[:2], dtype=float) for name, point in (asked.get(key) or {}).items()}


def check_marks(character: Character, names) -> None:
    """Refuse a mark this rig has no place for.

    Raises:
        Refused: naming the marks and the ones there are.
    """
    unknown = sorted(name for name in names if name not in character.marks)
    if unknown:
        raise Refused(f"This rig has no joint named {', '.join(unknown)}. It has: {', '.join(sorted(character.marks))}.")


def ranked(character: Character, poses: list[dict], camera: pose_math.Camera, marks: dict[str, np.ndarray]) -> list[tuple[float, dict]]:
    """The poses with their mean miss from the marks, nearest first.

    An action's first, last, or farthest frame that is about as near as the nearest frame of all goes first:
    it is the pose the animation was made to reach, and its neighbors are only on the way there.
    """
    out = []
    for pose in poses:
        misses = character.solver.misses(pose["basis"], pose_math.Target(camera, marks))
        out.append((float(np.mean(list(misses.values()))) if misses else math.inf, pose))
    out.sort(key=lambda one: one[0])
    key = next((one for one in out if one[1]["keyframe"]), None)
    if out and key is not None and key[0] <= out[0][0] * 1.05 + 1.0:
        out.remove(key)
        out.insert(0, key)
    return out


def hold(character: Character, basis: list[np.ndarray]) -> None:
    """Put the rig in a pose that stays through a frame change and a render, noting in `character.aside` what was set aside for it."""
    arm, body = character.arm, character.rig.body()
    world = arm.matrix_world.copy()
    aside = character.aside
    for action in bpy.data.actions:
        action.use_fake_user = True
    data = arm.animation_data
    if data is not None:
        action = data.action
        if action is not None:
            track = data.nla_tracks.new()
            track.name = f"Kept: {action.name}"
            track.strips.new(action.name, int(action.frame_range[0]), action)
            track.mute = True
            data.action = None
            aside.append(f"the action {action.name}")
        for track in data.nla_tracks:
            if not track.mute:
                track.mute = True
                aside.append(f"the NLA track {track.name}")
        for curve in data.drivers:
            found = re.match(r'pose\.bones\["(.+?)"\]', curve.data_path)
            if found and found[1] in body and not curve.mute:
                curve.mute = True
                aside.append(f"a driver on {found[1]}")
    arm.data.pose_position = "POSE"
    for bone, name in enumerate(character.skeleton.names):
        pose_bone = arm.pose.bones[name]
        live = [constraint for constraint in pose_bone.constraints if not constraint.mute]
        if live and name in body:
            for constraint in live:
                constraint.mute = True
            aside.append(f"{len(live)} constraint(s) on {name}")
            live = []
        pose_bone.matrix_basis = Matrix.Identity(4) if live else Matrix(basis[bone].tolist())
    arm.matrix_world = world
    bpy.context.view_layer.update()


def holds(character: Character) -> bool:
    """Whether the pose is the same after going to another frame and back, which a render does."""
    scene, before = bpy.context.scene, character.joints_now()
    frame = scene.frame_current
    scene.frame_set(frame + 7)
    after = character.joints_now()
    scene.frame_set(frame)
    return bool(np.abs(after - before).max() < 1e-4 * character.solver.height and np.abs(character.joints_now() - before).max() < 1e-4 * character.solver.height)


def part_meshes(character: Character) -> dict[str, tuple[np.ndarray, BVHTree]]:
    """Each body part's points and surface as they stand, from the faces its bones carry."""
    shape, _ = character.shape()
    parts = character.solver.parts_of
    named = sorted(set(parts.values()))
    of_bone = np.full(len(character.skeleton.names) + 1, -1)
    for bone, part in parts.items():
        of_bone[bone] = named.index(part)
    of_point = of_bone[shape.bones[:, 0]] if len(shape.points) else np.empty(0, dtype=int)
    out = {}
    for number, part in enumerate(named):
        faces = shape.triangles[of_point[shape.triangles[:, 0]] == number] if len(shape.points) else []
        if len(faces):
            used, local = np.unique(faces, return_inverse=True)
            points = shape.points[used]
            out[part] = points, BVHTree.FromPolygons([Vector(p) for p in points], local.reshape(-1, 3).tolist())
    return out


def inside(tree: BVHTree, point: Vector, step: float) -> bool:
    """Whether a point is inside a surface: most of a few rays from it leave more often than they enter."""
    within = 0
    for ray in RAYS:
        winding, origin = 0, point
        for _ in range(64):
            hit, normal, _, _ = tree.ray_cast(origin, ray)
            if hit is None:
                break
            winding += 1 if normal.dot(ray) > 0 else -1
            origin = hit + ray * step
        within += winding > 0
    return within > len(RAYS) / 2


def overlaps(character: Character) -> dict[str, tuple[int, float]]:
    """For each two parts that should not touch and do: how many faces run through each other, and the largest share of either inside the other."""
    meshes = part_meshes(character)
    step = 1e-4 * character.solver.height
    bounds = {part: (points.min(axis=0), points.max(axis=0)) for part, (points, _) in meshes.items()}

    def buried(part: str, other: str) -> float:
        points = meshes[part][0]
        points = points[:: max(1, len(points) // POINTS_READ)]
        near = points[((points >= bounds[other][0]) & (points <= bounds[other][1])).all(axis=1)]
        return sum(inside(meshes[other][1], Vector(p), step) for p in near) / len(points)

    out = {}
    names = sorted(meshes)
    for i, first in enumerate(names):
        for second in names[i + 1 :]:
            if pose_math.joined(first, second) or (bounds[first][0] > bounds[second][1]).any() or (bounds[second][0] > bounds[first][1]).any():
                continue
            crossing = len(meshes[first][1].overlap(meshes[second][1]))
            share = max(buried(first, second), buried(second, first))
            if crossing or share:
                out[f"{first} and {second}"] = crossing, share
    return out


def clipping(now: dict[str, tuple[int, float]], rest: dict[str, tuple[int, float]]) -> dict[str, dict]:
    """The parts that run into each other, or lie inside each other, more than they do at rest."""
    out = {}
    for pair, (crossing, share) in now.items():
        was, held = rest.get(pair, (0, 0.0))
        if crossing > 1.3 * was + 2 or share > held + BURIED_ALLOWED:
            out[pair] = {"crossing_faces": crossing, "inside_percent": round(100 * share)}
    return out


def seen(clipped: dict[str, dict]) -> list[str]:
    """The pairs of `clipping` that a picture shows, the most visible first.

    Skin that brushes where two parts move past each other is left out, as are the two legs, which press
    together in ordinary poses until one is well inside the other.
    """
    def shows(pair: str) -> bool:
        found = clipped[pair]
        kinds = {end.removeprefix("left ").removeprefix("right ") for end in pair.split(" and ")}
        if kinds in ({"thigh"}, {"shin"}):
            return found["inside_percent"] >= 3 * SEEN_PERCENT
        return found["inside_percent"] >= SEEN_PERCENT or found["crossing_faces"] >= SEEN_FACES

    order = sorted(clipped, key=lambda pair: (-clipped[pair]["inside_percent"], -clipped[pair]["crossing_faces"]))
    return [pair for pair in order if shows(pair)][:SEEN_MOST]


def unseen(character: Character, basis: list[np.ndarray], camera: pose_math.Camera, names: list[str]) -> list[str]:
    """The marks among `names` that the camera cannot see, another part that does not join theirs standing before them."""
    meshes = part_meshes(character)
    marks, parts = character.marks, character.solver.parts_of
    eye = Vector(camera.position)
    out = []
    for name, point in zip(names, character.solver.locate(basis, names) if names else []):
        ray = Vector(point) - eye
        reach = ray.length - 0.008 * character.solver.height
        mine = parts.get(marks[name].bone)
        if mine and any(
            tree.ray_cast(eye, ray.normalized(), reach)[0] is not None for part, (_, tree) in meshes.items() if not pose_math.joined(mine, part)
        ):
            out.append(name)
    return out


def out_of_order(character: Character, camera: pose_math.Camera, in_front: list[tuple[str, str]]) -> dict[str, int]:
    """For each `in_front` pair the pose does not keep: the share of the near part, in percent, that the far one stands before."""
    meshes = part_meshes(character)
    eye = Vector(camera.position)
    out = {}
    for near, far in in_front:
        front, back = pose_math.part_key(near), pose_math.part_key(far)
        if front not in meshes or back not in meshes:
            continue
        points = meshes[front][0]
        points = points[:: max(1, len(points) // POINTS_READ)]
        rays = [Vector(point) - eye for point in points]
        share = sum(meshes[back][1].ray_cast(eye, ray.normalized(), ray.length)[0] is not None for ray in rays) / len(rays)
        if share > BEHIND_ALLOWED:
            out[f"{near} before {far}"] = round(100 * share)
    return out


def zooms(marks: dict[str, np.ndarray], model: dict[str, list[float]], size: tuple[int, int], measured: dict) -> list[dict]:
    """Where each zoom of the comparison looks, and what is wrong there that joints a few pixels off do not say."""
    out = []
    for name, part, names, least in pose_math.ZOOMS:
        box = pose_math.zoom_box(marks, model, names, least, size)
        if box is None:
            continue
        limb = pose_math.ZOOM_LIMBS[name]
        wrong = []
        # The zoom's own end first, then the deepest: a label has room for one or two
        pairs = [(pair.split(" and "), held) for pair, held in measured.get("clipping", {}).items()]
        for (first, second), _ in sorted(pairs, key=lambda one: (limb[0] not in one[0], -one[1]["inside_percent"])):
            if first in limb or second in limb:
                own, other = (first, second) if first in limb else (second, first)
                wrong.append(f"{own.split(' ', 1)[-1]} in {other}")
        hidden = [mark for mark in measured.get("hidden_in_pose", []) if mark in names]
        if hidden:
            wrong.append(f"hides {', '.join(hidden)}")
        wrong += [f"behind: {pair}" for pair in measured.get("in_front_not_met", {}) if pose_math.part_key(pair.split()[0]) in limb]
        out.append({"name": name, "part": part, "box": box, "wrong": wrong})
    return out


def stage_camera(camera: pose_math.Camera) -> None:
    """Make the scene's camera one that sees what `camera` does, under the name `CAMERA`."""
    scene = bpy.context.scene
    old = bpy.data.objects.get(CAMERA)
    if old is not None:
        bpy.data.objects.remove(old)
    data = bpy.data.cameras.new(CAMERA)
    side = max(camera.width, camera.height)
    data.sensor_fit, data.sensor_width, data.lens = "AUTO", 36.0, camera.focal * 36.0 / side
    center = camera.center or (camera.width / 2, camera.height / 2)
    data.shift_x, data.shift_y = (camera.width / 2 - center[0]) / side, (center[1] - camera.height / 2) / side
    distance = float(np.linalg.norm(camera.position))
    data.clip_start, data.clip_end = max(0.001, distance / 1000), max(1000.0, distance * 100)
    thing = bpy.data.objects.new(CAMERA, data)
    scene.collection.objects.link(thing)
    matrix = np.eye(4)
    matrix[:3, :3], matrix[:3, 3] = camera.axes, camera.position
    thing.matrix_world = Matrix(matrix.tolist())
    for marker in scene.timeline_markers:
        marker.camera = None
    scene.camera = thing
    render = scene.render
    render.resolution_x, render.resolution_y, render.resolution_percentage = camera.width, camera.height, 100
    render.film_transparent = True
    render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format, render.image_settings.color_mode = "PNG", "RGBA"


def shoot(path: str, side: int, samples: int, clay: bool, denoise: bool = False) -> None:
    """Render the scene as it stands into `path`, transparent behind the character, at `side` pixels on its long side.

    Clay replaces every material and lights the figure from the camera's side, so form reads whatever the
    file's lights are; otherwise the file's materials and lights render, and lights are added only where it
    has none. Both are set in memory, after any save.
    """
    scene = bpy.context.scene
    render, camera = scene.render, scene.camera
    full = (render.resolution_x, render.resolution_y)
    render.resolution_percentage = max(1, min(100, math.ceil(100 * side / max(full))))
    render.engine, render.use_compositing, render.use_sequencer = "CYCLES", False, False
    moody_blender.gpu(scene)
    scene.cycles.samples, scene.cycles.use_denoising = samples, denoise
    if denoise:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    added, hidden = [], []
    lamps = [thing for thing in scene.objects if thing.type == "LIGHT" and not thing.hide_render]
    world = scene.world
    override = [layer.material_override for layer in scene.view_layers]
    look = scene.view_settings.view_transform
    if clay:
        material = bpy.data.materials.new("Pose clay")
        surface = next(node for node in material.node_tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled")
        surface.inputs["Base Color"].default_value, surface.inputs["Roughness"].default_value = (0.6, 0.6, 0.6, 1.0), 0.8
        for layer in scene.view_layers:
            layer.material_override = material
        for lamp in lamps:
            lamp.hide_render = True
            hidden.append(lamp)
        scene.view_settings.view_transform = "Standard"
    if clay or (not lamps and (world is None or world.name == "World")):
        scene.world = bpy.data.worlds.new("Pose world")
        background = scene.world.node_tree.nodes["Background"]
        background.inputs["Color"].default_value, background.inputs["Strength"].default_value = (0.35, 0.35, 0.38, 1.0), 1.0
        for energy, turn in ((2.6, (-35, -30)), (0.8, (-10, 50))):
            lamp = bpy.data.objects.new("Pose sun", bpy.data.lights.new("Pose sun", "SUN"))
            lamp.data.energy = energy
            lamp.rotation_euler = (camera.matrix_world.to_3x3() @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[0]), 3, "X")).to_euler()
            scene.collection.objects.link(lamp)
            added.append(lamp)
    render.filepath = path
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        for lamp in added:
            bpy.data.objects.remove(lamp)
        for lamp in hidden:
            lamp.hide_render = False
        for layer, material in zip(scene.view_layers, override):
            layer.material_override = material
        scene.world, scene.view_settings.view_transform = world, look
        render.resolution_percentage = 100


def projected(character: Character, basis: list[np.ndarray], camera: pose_math.Camera) -> dict[str, list[float]]:
    """Where every mark of the rig falls in the picture under a pose."""
    names = list(character.marks)
    seen, _ = camera.project(character.solver.locate(basis, names))
    return {name: [round(float(x), 1), round(float(y), 1)] for name, (x, y) in zip(names, seen)}


def azimuth_of(view: dict) -> float:
    """How far around the character a second view's camera stands from the reference's, in degrees.

    A turntable's frame says it: `frame` of `of` in a full turn, counted from `same_as_reference`, the frame
    that looks as the reference does.

    Raises:
        Refused: where the view says neither.
    """
    if "azimuth" in view:
        return float(view["azimuth"])
    if "frame" in view and view.get("of"):
        return 360.0 * (view["frame"] - view.get("same_as_reference", 0)) / view["of"]
    raise Refused('A view gives "azimuth" in degrees, or "frame" and "of" of a turntable.')


def view_camera(character: Character, camera: pose_math.Camera, basis: list[np.ndarray], degrees: float) -> pose_math.Camera:
    """The reference's camera carried around the character."""
    about = character.solver.locate(basis, ["pelvis"])[0]
    return camera.turned(about, character.solver.up, degrees)


def size_of(asked: dict) -> tuple[int, int]:
    """The picture's size the marks are in: the reference's, else the scene's render size."""
    if asked.get("size"):
        return int(asked["size"][0]), int(asked["size"][1])
    render = bpy.context.scene.render
    return render.resolution_x * render.resolution_percentage // 100, render.resolution_y * render.resolution_percentage // 100


def side_in_picture(character: Character, camera: pose_math.Camera) -> str:
    """Where the character's own left is in the picture, at rest."""
    names = [name for name in ("wrist.L", "wrist.R") if name in character.marks]
    if len(names) < 2:
        return "unknown: the rig has no two wrists"
    seen, _ = camera.project(character.solver.locate(character.skeleton.rest_basis(), names))
    if abs(seen[0][0] - seen[1][0]) < camera.width * 0.05:
        return "one behind the other: this camera sees the character from the side"
    return f"the character's LEFT hand is on the picture's {'right' if seen[0][0] > seen[1][0] else 'left'}"


def open_character(asked: dict) -> Character:
    """Load the request's file and find its rig."""
    load(asked["file"])
    return Character()


def mark_kinds(names) -> dict[str, list[str]]:
    """The rig's marks by what each is placed on: a joint's center, the end of a finger or toe, or a point of the head's surface."""
    out: dict[str, list[str]] = {"joint center, inside the body": [], "tip, the far end": [], "surface point on the head": []}
    for name in sorted(names):
        kind = name.split(".")[0]
        at = 1 if kind in (*pose_math.FINGERS, "toe") else (2 if kind in ("head_top", "nose", "chin", "ear") else 0)
        list(out.values())[at].append(name)
    return out


def tool_rig(asked: dict) -> dict:
    """The rig in words, with a front view and where each joint is on it."""
    character = open_character(asked)
    rig, skeleton = character.rig, character.skeleton
    head = rig.roles.get("head")
    hung = []
    for thing in bpy.context.scene.objects:
        step = thing
        while step.parent is not None and step.parent != character.arm:
            step = step.parent
        if step.parent == character.arm and step.parent_type == "BONE" and step.parent_bone == head:
            hung.append(thing.name)
    camera = front_camera(character, 1200, 1200)
    basis = character.read_pose()
    seen = side_in_picture(character, camera_from_scene(*size_of(asked)) or camera)
    hold(character, skeleton.rest_basis())
    stage_camera(camera)
    shoot(asked["picture"], 1200, SAMPLES, True)
    constrained = sorted(bone.name for bone in character.arm.pose.bones if bone.constraints and bone.name in rig.body())
    warnings = list(rig.warnings)
    if constrained:
        warnings.append(
            f"{len(constrained)} body bones are driven by constraints (a control rig): posing mutes them and turns the bones directly. Check the result."
        )
    missing = [role for role in ("hips", "head", "upper_arm.L", "forearm.L", "hand.L", "thigh.L", "shin.L", "foot.L") if role not in rig.roles]
    if missing:
        warnings.append(f"Not found: {', '.join(missing)}.")

    def of(side: str) -> dict:
        roles = {role[:-2]: bone for role, bone in rig.roles.items() if role.endswith(side)}
        roles["fingers"] = {key[:-2]: len(chain) for key, chain in rig.fingers.items() if key.endswith(side)}
        return roles

    posed = max((float(np.abs(matrix - np.eye(4)).max()) for matrix in basis), default=0.0)
    return {
        "armature": character.arm.name, "bones": len(skeleton.names), "other_armatures": [thing.name for thing in character.others],
        "middle": {**{role: bone for role, bone in rig.roles.items() if "." not in role[-2:]}, "spine": rig.spine},
        "left": of(".L"), "right": of(".R"), "parented_to_head": hung,
        "accessories_never_posed": len(rig.accessories), "accessory_examples": rig.accessories[:12],
        "in_the_picture": seen, "marks": mark_kinds(character.marks), "saved_in_rest_pose": posed < 1e-3,
        "warnings": warnings, "points": projected(character, skeleton.rest_basis(), camera),
    }


def tool_poses(asked: dict) -> dict:
    """The poses the files hold, rendered from the target camera, the nearest to the marks first where marks are given."""
    character = open_character(asked)
    size = size_of(asked)
    marks = marked(asked)
    check_marks(character, marks)
    poses = gather(character, asked.get("others") or [])
    camera, source = choose_camera(character, asked, poses, marks, size)
    shown = [pose for pose in poses if pose["keyframe"]]
    errors = {}
    if marks:
        order = ranked(character, poses, camera, marks)
        errors = {pose["label"]: round(miss, 1) for miss, pose in order}
        best = order[0][1]
        rest = [pose for _, pose in order if pose["keyframe"] and pose is not best]
        shown = [best, *rest]
    counted = sorted({pose["action"] for pose in poses if "action" in pose})
    keys = sorted({key.name for thing in character.meshes if thing.data.shape_keys for key in thing.data.shape_keys.key_blocks[1:]})
    tiles = []
    stage_camera(camera)
    for number, pose in enumerate(shown[:TILES], 1):
        hold(character, pose["basis"])
        picture = os.path.join(asked["work"], f"pose-{number}.png")
        shoot(picture, TILE_SIDE, 6, True, True)
        tiles.append({"number": number, "label": pose["label"], "picture": picture, "error_px": errors.get(pose["label"])})
    return {
        "camera": source, "actions": counted, "frames_tried": sum(1 for pose in poses if "action" in pose), "shape_keys": keys[:40],
        "poses": tiles, "not_shown": max(0, len(shown) - TILES), "warnings": character.rig.warnings,
    }


def tool_camera(asked: dict) -> dict:
    """The camera of the reference: the file's, or one fitted to the marks, kept for the steps that follow."""
    character = open_character(asked)
    size = size_of(asked)
    marks = marked(asked)
    check_marks(character, marks)
    poses = gather(character, asked.get("others") or [])
    scene = camera_from_scene(*size)
    miss = before = None
    mask = outline_of(asked["reference"], size) if asked.get("reference") else None

    def off(seen_by: pose_math.Camera, basis: list[np.ndarray]) -> dict:
        """How far the marks and the whole outline are off under a camera."""
        out = {}
        if marks:
            out["mean_miss_px"] = round(float(np.mean(list(character.solver.misses(basis, pose_math.Target(seen_by, marks)).values()))), 1)
        if mask is not None:
            hold(character, basis)
            shape = character.shape()[0]
            cells = (pose_math.PICTURE_CELLS, max(1, round(pose_math.PICTURE_CELLS * size[1] / size[0])))
            drawn = pose_math.raster(seen_by.project(shape.points)[0], shape.triangles, (0, 0, *size), cells)
            out["outline_percent"] = round(100 * pose_math.differs(drawn, pose_math.silhouette_in(mask, (0, 0, *size), cells)))
        return out

    if len(marks) >= 4 and (asked.get("fit") or scene is None):
        among = [pose for pose in poses if pose["keyframe"] and asked.get("start") in (None, "best", pose["label"])]
        if not among:
            raise Refused(f"No pose is called {asked['start']!r}: `poses` lists them.")
        old = choose_camera(character, {"camera": asked["keep"]}, poses, {}, size)[0]
        camera, miss, pose = fit_to_marks(character, among, marks, size)
        source, start = "fitted to the marks", pose["label"]
        before = off(old, pose["basis"])
    else:
        camera, source = choose_camera(character, {}, poses, marks, size)
        pose, start = poses[1], poses[1]["label"]
        if marks:
            miss = ranked(character, [pose], camera, marks)[0][0]
    with open(asked["keep"], "w") as kept:
        json.dump(camera_to_json(camera, source), kept)
    fitted = {} if before is None else {"fitted": ["position", "aim", "roll", "focal length"], "before": before, "after": off(camera, pose["basis"])}
    hold(character, pose["basis"])
    stage_camera(camera)
    picture = os.path.join(asked["work"], "camera.png")
    shoot(picture, RENDER_SIDE, SAMPLES, True)
    warnings = []
    if miss is not None and miss > 0.06 * size[1]:
        warnings.append(f"The marks are {miss:.0f} px off on average: the pose or the camera differs. Solve, or fit with --fit.")
    return {
        "camera": source, "file": asked["keep"], "pose_shown": start, "lens_mm": round(camera.focal * 36 / max(size), 1), "size": list(size),
        "mean_miss_px": None if miss is None else round(miss, 1), **fitted, "render": picture, "warnings": warnings,
    }


def pairs_of(asked: dict) -> list[tuple[str, str]]:
    """The request's `in_front` pairs, the nearer part first.

    Raises:
        Refused: for anything that is not a list of pairs.
        ValueError: for a part that is not one.
    """
    pairs = asked.get("in_front") or []
    if not isinstance(pairs, list) or any(not isinstance(pair, list) or len(pair) != 2 for pair in pairs):
        raise Refused('"in_front" is a list of pairs of parts, the nearer first: [["hand.L", "shin.L"]].')
    for near, far in pairs:
        pose_math.part_key(near), pose_math.part_key(far)
    return [(near, far) for near, far in pairs]


def report(character: Character, basis: list[np.ndarray], camera: pose_math.Camera, asked: dict, at_rest: dict[str, tuple[int, float]]) -> dict:
    """What is measured of a pose, which the rig stands in, against the marks: each joint and part, directions, clipping, marks out of sight, and limits."""
    marks = marked(asked)
    faces = asked.get("faces") or {}
    joints = character.solver.misses(basis, pose_math.Target(camera, marks))
    parts = {}
    for part, names in pose_math.PART_MARKS.items():
        here = [joints[name] for name in names if name in joints]
        if here:
            parts[part] = round(float(np.mean(here)), 1)
    seen = [name for name in marks if name in character.marks and name not in set(asked.get("hidden") or [])]
    return {
        "mean_px": round(float(np.mean(list(joints.values()))), 1) if joints else None,
        "per_part_px": dict(sorted(parts.items(), key=lambda item: -item[1])),
        "per_joint_px": dict(sorted(joints.items(), key=lambda item: -item[1])),
        "directions_off_degrees": character.solver.direction_misses(basis, camera, faces),
        "clipping": clipping(overlaps(character), at_rest),
        "hidden_in_pose": unseen(character, basis, camera, seen),
        "in_front_not_met": out_of_order(character, camera, pairs_of(asked)),
        "past_limits": character.solver.past_limits(basis),
    }


def around(character: Character, asked: dict, camera: pose_math.Camera, basis: list[np.ndarray], turn: float) -> list[dict]:
    """The pose rendered from the side and from each second view that has a picture: what the reference's camera cannot show."""
    wanted = [{"azimuth": turn * azimuth_of(view), "reference": view["picture"]} for view in asked.get("views") or [] if view.get("picture")][:2]
    out = []
    for number, view in enumerate(wanted or [{"azimuth": 90.0, "reference": None}]):
        stage_camera(view_camera(character, camera, basis, view["azimuth"]))
        picture = os.path.join(asked["work"], f"view-{number}.png")
        shoot(picture, TILE_SIDE * 2, 6, not asked.get("materials"), True)
        out.append({"render": picture, **view})
    stage_camera(camera)
    return out


def tool_solve(asked: dict) -> dict:
    """Solve the pose from the marks, write it into a copy of the file, and render it for the comparison."""
    began = time.monotonic()
    if os.path.abspath(asked["out"]) == os.path.abspath(asked["file"]):
        raise Refused("The posed file is a copy: name another file than the one read.")
    character = open_character(asked)
    size = size_of(asked)
    marks = marked(asked)
    check_marks(character, marks)
    faces, fingers, parts = asked.get("faces") or {}, asked.get("fingers") or {}, asked.get("parts")
    if not marks and not faces and not fingers:
        raise Refused("Nothing says what the pose should be: give points, faces, or fingers.")
    poses = gather(character, asked.get("others") or [])
    camera, source = choose_camera(character, asked, poses, marks, size)
    start = asked.get("start") or "best"
    if start == "best":
        miss, chosen = ranked(character, poses, camera, marks)[0] if marks else (None, poses[1])
    else:
        named = {"saved": "as the file renders now", "rest": "rest pose"}.get(start, start)
        chosen = next((pose for pose in poses if pose["label"] == named), None)
        if chosen is None:
            raise Refused(f"No pose is called {start!r}: `poses` lists them.")
    hold(character, character.skeleton.rest_basis())
    at_rest = overlaps(character)
    hold(character, chosen["basis"])
    stage_camera(camera)
    start_picture = os.path.join(asked["work"], "start.png")
    shoot(start_picture, TILE_SIDE * 2, 6, True)

    in_front = pairs_of(asked)
    hidden = set(asked.get("hidden") or [])
    grays = grays_under(asked["depth"], marks, size) if asked.get("depth") else {}

    def targets_for(turn: float) -> list[pose_math.Target]:
        out = [pose_math.Target(camera, marks, hidden, grays, asked.get("depth_encoding") == "srgb")]
        for view in asked.get("views") or []:
            check_marks(character, view["points"])
            seen = view_camera(character, camera, chosen["basis"], turn * azimuth_of(view))
            out.append(pose_math.Target(seen, marked(view), set(view.get("hidden") or []), free=True))
        return out

    def solved_with(turn: float):
        targets = targets_for(turn)
        basis, how = character.solver.solve(chosen["basis"], targets, faces, fingers, parts, in_front, hidden)
        return basis, how, targets

    # A turntable may spin either way: both are solved, and the one that fits better is kept
    tries = [solved_with(1.0)] + ([solved_with(-1.0)] if asked.get("views") else [])
    basis, how, targets = min(tries, key=lambda one: one[1]["cost"])
    if source == "fitted to the marks" and marks:
        camera = fit_to_marks(character, [{"basis": basis, "label": "solved"}], marks, size)[0]
        targets = targets_for(1.0)
        basis, how = character.solver.solve(basis, targets, faces, fingers, parts, in_front, hidden)

    refined, mask = {}, outline_of(asked["reference"], size) if asked.get("reference") else None
    if mask is not None and marks:
        hold(character, basis)
        rules = character.solver.sight_rules(targets, in_front, hidden)
        refiner = pose_math.Refiner(character.solver, character.shape()[0], basis, targets, mask, rules)
        ends = {name: character.rig.roles.get(chain[0][0]) for name, chain in pose_math.REFINED.items()}
        names = [name for name, end in ends.items() if end in how["moved"]]
        # A depth picture was read through the fitted camera, which then stays
        outlines = refiner.run(names, "fitted" in source and not asked.get("depth") and not parts)
        basis, camera = refiner.basis, refiner.camera
        refined = {name: [round(100 * before), round(100 * after)] for name, (before, after) in outlines.items()}

    hold(character, basis)
    predicted = character.skeleton.pose(basis)
    drift = np.abs(character.joints_now() - np.array([character.solver.place(matrix, np.zeros(3)) for matrix in predicted])).max()
    before = character.solver.misses(chosen["basis"], pose_math.Target(camera, marks))
    measured = report(character, basis, camera, asked, at_rest)
    if refined:
        measured["outline_percent_before_and_after_refining"] = refined
    stayed = holds(character)
    stage_camera(camera)
    try:
        bpy.ops.file.pack_all()
    except RuntimeError as error:
        measured.setdefault("notes", []).append(f"Not every texture could be packed into the file: {error}")
    bpy.ops.wm.save_as_mainfile(filepath=asked["out"], copy=True, compress=True)
    solved_seconds = time.monotonic() - began
    picture = os.path.join(asked["work"], "render.png")
    shoot(picture, RENDER_SIDE, SAMPLES, not asked.get("materials"), True)
    turn = -1.0 if len(tries) > 1 and tries[1][1]["cost"] < tries[0][1]["cost"] else 1.0
    views = around(character, asked, camera, basis, turn)

    warnings = list(character.rig.warnings)
    if not stayed:
        warnings.append("The pose does not hold through a frame change: something still drives the rig. Do not show this as done.")
    if drift > 0.01 * character.solver.height:
        warnings.append(f"Blender places a joint {drift / character.solver.height:.0%} of the height from where the solve put it: the rig inherits in its own way. Check.")
    if not asked.get("depth") and not asked.get("views"):
        warnings.append(
            "Only one view and no depth: a limb toward or away from the camera looks the same here. Where the reference shows one part before another, "
            'say so in the marks ("in_front": [["hand.L", "shin.L"]]); turntable frames as views, or a depth picture, settle the rest.'
        )
    if how["ambiguous"]:
        warnings.append(f"One view does not settle depth for {', '.join(how['ambiguous'])}: give \"in_front\" pairs, --depth, or a turntable view, or ask the person which way.")
    if source.startswith("a front view") or "fitted" in source:
        warnings.append(f"The camera is {source}: it may not be the reference's.")
    model = projected(character, basis, camera)
    return {
        "posed": asked["out"], "started_from": chosen["label"], "camera": source, "moved_parts": how["parts"], "bones_moved": len(how["moved"]),
        "set_aside": character.aside[:12], "holds": stayed, "start_mean_px": round(float(np.mean(list(before.values()))), 1) if before else None,
        "solve_seconds": round(solved_seconds, 1), **measured, "warnings": warnings,
        "render": picture, "start_render": start_picture, "views": views, "model_points": model, "size": list(size), "zooms": zooms(marks, model, size, measured),
    }


def tool_compare(asked: dict) -> dict:
    """Measure and render a file's pose as it stands."""
    character = open_character(asked)
    size = size_of(asked)
    marks = marked(asked)
    check_marks(character, marks)
    basis = character.read_pose()
    camera, source = choose_camera(character, asked, [{"basis": basis, "keyframe": True, "label": "saved"}], marks, size)
    hold(character, character.skeleton.rest_basis())
    at_rest = overlaps(character)
    hold(character, basis)
    measured = report(character, basis, camera, asked, at_rest)
    stage_camera(camera)
    picture = os.path.join(asked["work"], "render.png")
    shoot(picture, RENDER_SIDE, SAMPLES, not asked.get("materials"), True)
    views = around(character, asked, camera, basis, 1.0)
    model = projected(character, basis, camera)
    return {"camera": source, **measured, "render": picture, "views": views, "model_points": model, "size": list(size), "zooms": zooms(marks, model, size, measured)}


def tool_final(asked: dict) -> dict:
    """The transparent picture to hand over: the file's own materials, its camera, at its size."""
    character = open_character(asked)
    scene = bpy.context.scene
    camera = camera_from_scene(*size_of(asked))
    if camera is None:
        raise Refused("The file has no camera: render the file `solve` wrote.")
    before = character.joints_now()
    stage_camera(camera)
    shoot(asked["picture"], max(camera.width, camera.height), asked.get("samples") or FINAL_SAMPLES, False, True)
    moved = float(np.abs(character.joints_now() - before).max())
    return {"picture": asked["picture"], "size": [camera.width, camera.height], "frame": scene.frame_current, "pose_unchanged_by_render": moved < 1e-4 * character.solver.height}


# The picture of each view of a posed figure, and how much of it the figure fills
POSE_VIEW = (480, 600)
POSE_FILL = 0.9
# How far the camera of the second view stands around to the character's left, in degrees
THREE_QUARTER = 40.0
# The most of a resting hand that may lie inside what it rests on, as a percentage
RESTING_INSIDE = 25


class Beast:
    """A four-legged rig to pose: what `hold` and the views read of a character."""

    def __init__(self, arm: bpy.types.Object, skeleton: pose_math.Skeleton, found: body_pose.Beast) -> None:
        self.arm, self.skeleton, self.world = arm, skeleton, array(arm.matrix_world)
        self.aside: list[str] = []
        self.rig = pose_math.Rig(up=found.up, forward=found.forward, left=found.left, roles={name: name for name in skeleton.names})
        self.solver = body_pose.Quadruped(skeleton, found)


def posable(body: str | None) -> tuple[object, str, list[bpy.types.Object], list[str], auto_rig.Read | None]:
    """The loaded file's figure ready to pose: it, its kind (`humanoid` or `quadruped`), its meshes, what was done to get
    it there, and what was read to make its rig, where the file had none.

    A file without a rig is given one (`auto_rig`), its parts made plain meshes.
    """
    notes: list[str] = []
    scene = bpy.context.scene
    made: list[bpy.types.Object] = []
    read = None
    if not any(thing.type == "ARMATURE" for thing in scene.objects):
        try:
            read = auto_rig.rig(body)
        except auto_rig.Unreadable as error:
            raise Refused(str(error)) from error
        bpy.context.view_layer.update()
        body, made = read.kind, read.meshes
        source = {"said": "from the joints its script named", "parts": "guessed from its parts", "shape": "guessed from its outline"}[read.joints]
        notes.append(f"the figure had no rig: a {read.kind} skeleton was made {source}, without fingers, and its parts are plain meshes in the posed copy")
    rigs = [(thing, skeleton_of(thing)) for thing in scene.objects if thing.type == "ARMATURE"]
    arm, skeleton = max(rigs, key=lambda one: len(one[1].names))
    found = None if body == "humanoid" else body_pose.quadruped(skeleton, array(arm.matrix_world))
    if found is not None:
        return Beast(arm, skeleton, found), "quadruped", made or [thing for thing in scene.objects if thing.type == "MESH" and not thing.hide_render], notes, read
    if body == "quadruped":
        raise Refused("The rig shows no four legs standing on the floor: stand the animal on all four, or delete the armature in a copy, and run pose again.")
    character = Character()
    return character, "humanoid", made or character.meshes, notes + character.rig.warnings, read


def shown_points(meshes: list[bpy.types.Object]) -> np.ndarray:
    """Every vertex of the meshes as they stand, in the world."""
    graph = bpy.context.evaluated_depsgraph_get()
    out = []
    for thing in meshes:
        shown = thing.evaluated_get(graph)
        mesh = shown.to_mesh()
        local = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", local)
        shown.to_mesh_clear()
        world = array(shown.matrix_world)
        out.append(local.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
    return np.concatenate(out) if out else np.empty((0, 3))


def grounded(figure: object, basis: list[np.ndarray], meshes: list[bpy.types.Object], floor: float) -> list[np.ndarray]:
    """The pose with the figure moved up or down until its lowest point is on the floor."""
    bpy.context.view_layer.update()
    lift = floor - float(shown_points(meshes)[:, 2].min())
    root = figure.skeleton.order[0]
    frame_of = figure.world[:3, :3] @ figure.skeleton.local[root][:3, :3]
    out = [matrix.copy() for matrix in basis]
    out[root][:3, 3] += np.linalg.solve(frame_of, np.array([0.0, 0.0, lift]))
    return out


def facing(figure: object, points: np.ndarray, degrees: float) -> pose_math.Camera:
    """A long-lens camera before the figure, carried `degrees` around toward its left, framed on the points."""
    turn = figure.world[:3, :3]
    up = np.array([0.0, 0.0, 1.0])
    forward = turn @ figure.rig.forward
    forward = pose_math.unit(forward - up * float(forward @ up))
    way = pose_math.rotation(up * math.radians(degrees)) @ forward
    middle = (points.min(axis=0) + points.max(axis=0)) / 2
    size = float(np.linalg.norm(np.ptp(points, axis=0))) or 1.0
    position = middle + way * size * 6 + up * size * 0.7
    width, height = POSE_VIEW
    camera = pose_math.Camera(position, pose_math.look_at(position, middle, up), 1.0, width, height)
    seen, _ = camera.project(points)
    half = np.array([width / 2, height / 2])
    spread = np.abs(seen - half).max(axis=0)
    camera.focal = float((POSE_FILL * half / np.maximum(spread, 1e-9)).min())
    return camera


def balance(character: Character, points: np.ndarray, floor: float) -> str:
    """Whether the weight is over what touches the floor, in words."""
    height = character.solver.height
    touching = points[points[:, 2] < floor + 0.03 * height][:, :2]
    if not len(touching):
        return "off the ground"
    marks = [name for name in ("pelvis", "chest", "chest", "head") if name in character.marks]
    weight = character.solver.locate(character.read_pose(), marks).mean(axis=0)[:2]
    off = np.maximum(touching.min(axis=0) - weight, 0) + np.maximum(weight - touching.max(axis=0), 0)
    return "over what stands on the floor" if np.linalg.norm(off) < 0.07 * height else "outside what stands on the floor: it would tip, unless it is moving"


def tool_pose(asked: dict) -> dict:
    """Pose the figure by named or described body poses, render each from two sides, and save a posed copy."""
    began = time.monotonic()
    load(asked["file"])
    # The asset kit's models are shown as they look; another file in clay, unless asked
    materials = bool(asked.get("materials")) or figure_parts.kit_root() is not None
    try:
        seat = props.bring(asked["seat"]) if asked.get("seat") else None
        things = [props.bring(one) for one in asked.get("hold") or []]
    except props.Missing as error:
        raise Refused(str(error)) from error
    figure, kind, meshes, notes, read = posable(asked.get("body"))
    if (seat or things) and kind != "humanoid":
        raise Refused("A seat and held things are for a two-legged figure.")
    try:
        poses = [body_pose.resolved(one, kind) for one in asked["poses"]]
        solver = figure.solver if kind == "quadruped" else body_pose.Humanoid(figure.solver)
    except body_pose.Unknown as error:
        raise Refused(str(error)) from error
    scene = bpy.context.scene
    render = scene.render
    # What the views change, put back before the posed copy is saved: it renders as the file it came from
    kept = (scene.camera, render.engine, render.resolution_x, render.resolution_y, render.resolution_percentage, render.film_transparent,
            scene.cycles.samples)
    figure.arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    floor = float(shown_points(meshes)[:, 2].min())
    rest_overlaps = overlaps(figure) if kind == "humanoid" else {}
    figure.arm.data.pose_position = "POSE"
    loose = {thing for thing, _, _ in read.draped} if read else set()
    skinned = [thing for thing in meshes if thing not in loose]
    cloth = props.Cloth(read, figure.arm, meshes) if read and read.draped else None
    if cloth:
        notes.append(f"{', '.join(sorted({thing['part'] for thing in loose})[:6])} hang loose; k.hard(part) in the script keeps one rigid")
    for thing in [*things, *([seat] if seat else [])]:
        props.show(thing)
    solved, holdings, sat = [], [], []
    for number, (pose, one) in enumerate(zip(poses, asked["poses"])):
        said = {"pose": one} if isinstance(one, str) else one
        try:
            if seat:
                pose, placed = on_seat(figure, solver, cloth, seat, pose, floor)
                sat.append(placed)
            holding = None
            if things:
                holding, pose = in_hands(figure, solver, things, str(said.get("pose", "")), pose, said)
            poses[number] = pose
            holdings.append(holding)
            solved.append(solver.solve(pose))
        except (body_pose.Unknown, props.Missing) as error:
            raise Refused(str(error)) from error
    hold(figure, solved[0].basis)
    # A floor the file came with stays in it, and out of the views
    shown = {one.object for one in [*things, *([seat] if seat else [])]}
    floors = [thing for thing in scene.objects if thing.type == "MESH" and thing not in meshes and thing not in shown and not thing.hide_render and notes]
    for thing in floors:
        thing.hide_render = True
    size = figure.solver.height if kind == "humanoid" else float(np.ptp(shown_points(meshes), axis=0).max())
    out, bases, shots, broken, worn, placings = [], [], [], [], [], []
    for number, (pose, one) in enumerate(zip(poses, solved)):
        set_basis(figure, one.basis)
        basis = one.basis if pose.get("air") or seat else grounded(figure, one.basis, skinned, floor)
        set_basis(figure, basis)
        bases.append(basis)
        bpy.context.view_layer.update()
        under = props.seated(seat, sat[number], figure.solver.height) if seat else None
        if cloth:
            one, basis = hands_out(figure, solver, cloth, pose, holdings[number], under, meshes, skinned, floor, (one, basis))
            bases[-1] = basis
        placed = [(seat, "seat", "", sat[number])] if seat else []
        holding = holdings[number]
        if holding:
            placed += holding.places(marked_at(figure, basis))
        for thing, _, _, matrix in placed:
            thing.object.matrix_world = matrix
        placings.append(placed)
        if cloth:
            worn.append(cloth.shaped(shown_points(meshes), float(pose.get("wind", 0)), under, floor))
            cloth.wear(worn[-1])
        bpy.context.view_layer.update()
        points = shown_points(meshes)
        torn = read.whole.torn(points) if read else []
        checks: dict = {"broken": torn} if torn else {}
        broken += [sentence for sentence in torn if sentence not in broken]
        short = {name: round(float(np.linalg.norm(target - tip)) / size, 3) for name, (target, tip) in one.reached.items()}
        missed = [f"{name.replace('_', ' ')} falls {round(100 * miss)}% of the body's size short of where it was asked" for name, miss in short.items() if miss > 0.06]
        if missed:
            checks["reach"] = missed
        if kind == "humanoid":
            clipped = clipping(overlaps(figure), rest_overlaps)
            # Two hands asked to the same place meet there
            targets = [str(pose.get(f"{side}_hand", {}).get("to", "")) for side in ("left", "right")]
            if targets[0] and targets[0] == targets[1]:
                clipped = {pair: found for pair, found in clipped.items() if not all(end.startswith(("left hand", "left forearm", "right hand", "right forearm")) for end in pair.split(" and "))}
            # A hand asked to touch something rests on it, a little into its flesh
            resting = [f"{side} hand and " for side in ("left", "right") if "to" in pose.get(f"{side}_hand", {})]
            clipped = {
                pair: found for pair, found in clipped.items()
                if found["inside_percent"] > RESTING_INSIDE or not any(start in f"{pair} and " for start in resting)
            }
            if clipped or not torn:
                checks["clipping"] = [f"{pair} run into each other" for pair in seen(clipped)] or "nothing runs into anything"
            past = figure.solver.past_limits(basis)
            if past:
                checks["joints"] = past
            checks["balance"] = ("in the air" if pose.get("air") else "seated" if seat else
                                 "on a seat: none is given; pose it with --seat" if pose.get("seat") else balance(figure, points, floor))
        checks["floor"] = "in the air" if pose.get("air") else f"lowest point {float(points[:, 2].min()) - floor:+.3f} m from the floor"
        if seat or holding:
            now = marked_at(figure, basis)
            checks["hands_m"] = {name: [round(float(v), 3) for v in (now[f"wrist.{side}"] + now[f"hand.{side}"]) / 2]
                                 for side, name in props.HANDS.items()}
        if holding:
            checks["held"] = [f"{thing.name}: {way}, {' and '.join(props.HANDS[side] for side in hands)} hand"
                              for thing, way, hands, _ in placed if way != "seat"]
        out.append(checks)
        framed = np.concatenate([points, *[thing.points() @ np.array(matrix)[:3, :3].T + np.array(matrix)[:3, 3] for thing, _, _, matrix in placed]])
        for view, degrees in (("front", 0.0), ("three-quarter", THREE_QUARTER)):
            stage_camera(facing(figure, framed, degrees))
            path = os.path.join(asked["work"], f"pose-{number}-{view}.png")
            shoot(path, max(POSE_VIEW), SAMPLES, not materials, materials)
            shots.append({"pose": number, "view": view, "picture": path})
    for thing in floors:
        thing.hide_render = False
    for thing in [thing for thing in bpy.data.objects if thing.name == CAMERA]:
        bpy.data.objects.remove(thing)
    (scene.camera, render.engine, render.resolution_x, render.resolution_y, render.resolution_percentage, render.film_transparent,
     scene.cycles.samples) = kept
    loop = asked.get("loop")
    if len(bases) > 1:
        names = [bone for bone in figure.skeleton.names if bone in figure.rig.body()]
        frames = [1 + round(number * (loop or len(bases)) * scene.render.fps / len(bases)) for number in range(len(bases))]
        if loop:
            frames.append(1 + round(loop * scene.render.fps))
        if cloth:
            for number, shapes in enumerate(worn):
                cloth.wear(shapes, f"pose {number + 1}")
            for thing, _, _ in read.draped:
                keys = thing.data.shape_keys.key_blocks[1:]
                for at, shown in zip(frames, [*range(len(keys)), 0]):
                    for number, key in enumerate(keys):
                        key.value = 1.0 if number == shown else 0.0
                        key.keyframe_insert("value", frame=at)
        for at, placed in zip(frames, [*placings, placings[0]]):
            for thing, _, _, matrix in placed:
                thing.object.rotation_mode = "QUATERNION"
                thing.object.location, thing.object.rotation_quaternion = matrix.to_translation(), matrix.to_quaternion()
                thing.object.keyframe_insert("location", frame=at)
                thing.object.keyframe_insert("rotation_quaternion", frame=at)
        for at, basis in zip(frames, [*bases, bases[0]]):
            set_basis(figure, basis)
            for name in names:
                bone = figure.arm.pose.bones[name]
                bone.rotation_mode = "QUATERNION"
                bone.keyframe_insert("rotation_quaternion", frame=at)
                bone.keyframe_insert("location", frame=at)
        figure.arm.animation_data.action.name = "loop" if loop else "poses"
        scene.frame_start, scene.frame_end = 1, frames[-1] - 1 if loop else frames[-1]
        scene.frame_set(1)
    else:
        set_basis(figure, bases[0])
        if cloth:
            cloth.wear(worn[0])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=asked["out"], copy=True)
    answer: dict = {}
    if broken:
        # Said first: a torn figure is not one to hand over
        answer["broken"] = broken
        answer["fix"] = (
            "Move the joints named to where these parts turn, or name each part for what moves it (Sleeve, Beard, Belt), then pose it again."
            if read.joints == "said" else
            "Its joints were guessed. Name them in the script that builds it, before k.finish: "
            "k.joints(neck=(x, y, z), head=..., shoulder=..., elbow=..., wrist=..., hip=..., knee=..., ankle=...), then pose it again."
        )
    if seat:
        answer["seat_m"] = round(props.seat_top(seat, figure.solver.height)[0], 3)
    if seat or any(pose.get("seat") for pose in poses):
        answer["seat_fits_m"] = round(sitting_height(figure, cloth, floor), 3)
    answer.update({"body": kind, "file": asked["out"], "poses": out, "shots": shots, "seconds": round(time.monotonic() - began, 1)})
    if loop:
        # The GLB plays the loop alone; what the file already held stays in the .blend
        for track in list(figure.arm.animation_data.nla_tracks):
            figure.arm.animation_data.nla_tracks.remove(track)
        for action in [action for action in bpy.data.actions if action != figure.arm.animation_data.action]:
            bpy.data.actions.remove(action)
        bpy.ops.export_scene.gltf(filepath=asked["out"][:-6] + ".glb", export_format="GLB")
        answer["loop"] = {"glb": asked["out"][:-6] + ".glb", "seconds": loop}
    if notes or figure.aside:
        answer["notes"] = notes + [f"set aside so the pose holds: {one}" for one in figure.aside]
    return answer


def marked_at(figure: object, basis: list[np.ndarray]) -> dict[str, np.ndarray]:
    """Every landmark of the rig in the world under a pose, by name."""
    names = list(figure.marks)
    return dict(zip(names, figure.solver.locate(basis, names)))


def facing_of(figure: object) -> tuple[np.ndarray, np.ndarray]:
    """The figure's forward and left in the world."""
    turn = figure.world[:3, :3]
    return pose_math.unit(turn @ figure.rig.forward), pose_math.unit(turn @ figure.rig.left)


def sitting_height(figure: object, cloth: object, floor: float) -> float:
    """The seat height in meters at which the figure's feet rest flat on the floor."""
    marks = marked_at(figure, figure.skeleton.rest_basis())
    radius = cloth.radius if cloth else figure.solver.height * 0.06
    return float(marks["knee.L"][2] - floor - radius)


def on_seat(figure: object, solver: object, cloth: object, seat: object, pose: dict, floor: float) -> tuple[dict, object]:
    """A pose set onto a seat: the pose with where to sit and what the hands rest on, and the seat's matrix under it."""
    top, middle, size = props.seat_top(seat, figure.solver.height)
    scale = float(np.linalg.norm(figure.world[:3, 0]))
    radius = cloth.radius if cloth else figure.solver.height * 0.06
    height = float((np.linalg.inv(figure.world) @ np.array([0.0, 0.0, floor + top, 1.0]))[2])
    pose = {**pose, "seat": {"top": height, "radius": radius / scale}, "air": False}
    for name in props.HANDS.values():
        pose.setdefault(f"{name}_hand", {"to": f"{name}_thigh", "palm": "down"})
    marks = marked_at(figure, solver.solve(pose).basis)
    forward, _ = facing_of(figure)
    # The hips sit toward the back of the seat, so that the thighs lie along it
    ahead = max(0.0, min(0.5 * float(size[1]) - 0.08 * figure.solver.height, 0.1 * figure.solver.height))
    under = np.array([*(marks["pelvis"][:2] + forward[:2] * ahead), floor + top])
    anchor = np.array([middle[0], middle[1], seat.box()[0][2] + top])
    return pose, props.place(seat, props.turned(forward), anchor, under)


def in_hands(figure: object, solver: object, things: list, name: str, pose: dict, asked: dict) -> tuple[object, dict]:
    """The holding that places what the figure holds, and the pose with its hands on it; a hand `asked` says is left as said."""
    marks = marked_at(figure, figure.skeleton.rest_basis())
    arm = float(np.linalg.norm(marks["elbow.L"] - marks["shoulder.L"]) + np.linalg.norm(marks["wrist.L"] - marks["elbow.L"]))
    forward, left = facing_of(figure)
    holding = props.Holding(things, name, forward, left, figure.solver.height, arm)
    now = marked_at(figure, solver.solve(pose).basis)
    back = np.linalg.inv(figure.world)
    pose = dict(pose)
    for side, table in holding.hands(now).items():
        key = f"{props.HANDS[side]}_hand"
        if key in asked:
            continue
        if "point" in table:
            table = {**table, "point": (back @ np.append(table["point"], 1.0))[:3].tolist()}
        pose[key] = table
    if "read" in holding.ways() and "head" not in asked:
        level = (now["shoulder.L"] + now["shoulder.R"]) / 2 + forward * 0.55 * arm - np.array([0.0, 0.0, 0.3 * arm])
        away = now["nose"] - level
        pose["head"] = {"nod": float(np.clip(0.6 * math.degrees(math.atan2(away[2], max(float(np.linalg.norm(away[:2])), 1e-6))), 6, 22))}
    return holding, pose


def hands_out(figure: object, solver: object, cloth: object, pose: dict, holding: object, under: object, meshes: list, skinned: list,
              floor: float, posed: tuple) -> tuple:
    """The pose and its basis with every free hand that a skirt would cover moved out onto the cloth, so that it rests on it or holds it."""
    one, basis = posed
    pose = dict(pose)
    back = np.linalg.inv(figure.world)
    busy = {side for _, _, hands in holding.held for side in hands} if holding else set()
    for attempt in range(3):
        marks = marked_at(figure, basis)
        shapes = cloth.shaped(shown_points(meshes), float(pose.get("wind", 0)), under, floor)
        moved = {side: target for side, target in cloth.covered(marks, shapes).items() if side not in busy}
        if not moved:
            break
        for side, target in moved.items():
            # Higher on a later try, where a flared skirt is narrower and the arm still reaches
            target = target + np.array([0.0, 0.0, 0.04 * attempt * figure.solver.height])
            key = f"{props.HANDS[side]}_hand"
            pose[key] = {**(pose.get(key) or {}), "point": (back @ np.append(target, 1.0))[:3].tolist()}
        one = solver.solve(pose)
        set_basis(figure, one.basis)
        basis = one.basis if pose.get("air") or under else grounded(figure, one.basis, skinned, floor)
        set_basis(figure, basis)
        bpy.context.view_layer.update()
    return one, basis


def set_basis(figure: object, basis: list[np.ndarray]) -> None:
    """Put a held rig's bones where a pose says."""
    for bone, name in enumerate(figure.skeleton.names):
        figure.arm.pose.bones[name].matrix_basis = Matrix(basis[bone].tolist())
    bpy.context.view_layer.update()


TOOLS = {"rig": tool_rig, "poses": tool_poses, "camera": tool_camera, "solve": tool_solve, "compare": tool_compare, "final": tool_final, "pose": tool_pose}


def main() -> None:
    """Run the request after `--` and print its answer."""
    asked = json.loads(sys.argv[sys.argv.index("--") + 1])
    try:
        answer = TOOLS[asked["tool"]](asked)
    except (Refused, ValueError, KeyError, RuntimeError) as error:
        answer = {"error": str(error) if not isinstance(error, KeyError) else f"The request lacks {error}."}
    # An importer's traceback can leave its line open, and the answer is read from a line's start
    print("\n" + RESULT_PREFIX + json.dumps(answer), flush=True)


if __name__ == "__main__":
    main()
