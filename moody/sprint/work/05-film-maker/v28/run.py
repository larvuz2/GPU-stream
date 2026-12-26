# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V28's marble run: its parts, and the Bullet simulation of the marbles on them.

The run stands in the x-z plane against a board. Two colliders that are never
drawn close it in front and behind, so the simulation keeps to the plane the
camera reads. Every marble is held until its release frame, then left to the
solver; the only other scripted motion is the stopper on the title block,
which rises after the fourth marble has crossed, so the gold one stays.
"""

import math

import bpy

FPS = 30
FRAMES = 660
RADIUS = 0.17
SLOT = 0.37
RELEASES = [0.3, 1.1, 1.9, 2.7, 3.9]

# Each ramp as (x of its high end, z of its high end, x of its low end, z of its low end).
RAMPS = [
    (-2.45, 8.15, 1.55, 7.42),
    (2.45, 6.8, -1.55, 6.07),
    (-2.45, 5.45, 1.55, 4.72),
    (2.45, 4.1, -0.9, 3.45),
]
TITLE_TOP = 2.55


def body(obj, kind: str, shape: str, friction: float, bounce: float, mass: float = 1.0) -> None:
    """Give `obj` a rigid body of `kind` ('ACTIVE' or 'PASSIVE')."""
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.rigidbody.object_add()
    obj.select_set(False)
    rb = obj.rigid_body
    rb.type = kind
    rb.collision_shape = shape
    rb.friction = friction
    rb.restitution = bounce
    rb.mass = mass
    rb.use_margin = True
    rb.collision_margin = 0.0
    rb.linear_damping = 0.02
    rb.angular_damping = 0.05


def cube(name: str, center, size, tilt: float = 0.0, bevel: float = 0.02):
    """A box of `size`, turned `tilt` radians about y."""
    mesh = bpy.data.meshes.new(name)
    x, y, z = (s / 2 for s in size)
    verts = [(i * x, j * y, k * z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    obj.rotation_euler = (0, tilt, 0)
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    return obj


def plank(name: str, start, end, thick: float = 0.12, depth: float = 0.42):
    """A ramp whose top face runs from `start` to `end`, each an (x, z)."""
    (x0, z0), (x1, z1) = start, end
    length = math.hypot(x1 - x0, z1 - z0)
    angle = math.atan2(z1 - z0, x1 - x0)
    if angle > math.pi / 2:
        angle -= math.pi
    elif angle < -math.pi / 2:
        angle += math.pi
    nx, nz = -math.sin(angle), math.cos(angle)
    return cube(name, ((x0 + x1) / 2 - nx * thick / 2, 0, (z0 + z1) / 2 - nz * thick / 2), (length, depth, thick), -angle)


def sphere(name: str, center, radius: float):
    """A smooth ball."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=center)
    obj = bpy.context.object
    obj.name = name
    for face in obj.data.polygons:
        face.use_smooth = True
    obj.select_set(False)
    return obj


def build() -> dict:
    """The run and its marbles; returns the named parts."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FRAMES
    bpy.ops.rigidbody.world_add()
    world = scene.rigidbody_world
    world.substeps_per_frame = 40
    world.solver_iterations = 40
    world.point_cache.frame_end = FRAMES
    parts = {"ramps": [], "walls": [], "marbles": [], "stopper": None, "title": None, "tray": []}

    for index, (x0, z0, x1, z1) in enumerate(RAMPS):
        ramp = plank(f"ramp{index}", (x0, z0), (x1, z1))
        body(ramp, "PASSIVE", "BOX", 0.5, 0.25)
        parts["ramps"].append(ramp)

    for side in (-1, 1):
        wall = cube(f"wall{side}", (side * 2.66, 0, 6.0), (0.22, 0.5, 5.6))
        body(wall, "PASSIVE", "BOX", 0.3, 0.45)
        parts["walls"].append(wall)
    for side in (-1, 1):
        guard = cube(f"guard{side}", (0, side * (RADIUS + 0.03 + 0.1), 5.0), (7, 0.2, 10), bevel=0)
        body(guard, "PASSIVE", "BOX", 0.0, 0.0)
        guard.hide_render = True

    # The title block: a slightly falling top the marbles cross from left to right.
    title_left, title_right = -1.9, 1.75
    top = plank("titletop", (title_left, TITLE_TOP + 0.2), (title_right, TITLE_TOP), thick=0.1, depth=0.5)
    body(top, "PASSIVE", "BOX", 0.5, 0.15)
    parts["ramps"].append(top)
    lip = cube("titlelip", (title_left - 0.02, 0, TITLE_TOP + 0.45), (0.1, 0.46, 0.55))
    body(lip, "PASSIVE", "BOX", 0.3, 0.3)
    parts["walls"].append(lip)

    # The jar at the lower right takes the first four.
    for name, center, size in (("jarfloor", (2.33, 0, 0.45), (1.0, 0.5, 0.1)), ("jarleft", (1.85, 0, 1.05), (0.08, 0.5, 1.2)),
                               ("jarright", (2.82, 0, 1.6), (0.08, 0.5, 2.4))):
        part = cube(name, center, size)
        body(part, "PASSIVE", "BOX", 0.6, 0.1)
        parts["tray"].append(part)

    stopper = cube("stopper", (0.75, 0, TITLE_TOP - 0.4), (0.09, 0.2, 0.34))
    body(stopper, "PASSIVE", "BOX", 0.6, 0.1)
    stopper.rigid_body.kinematic = True
    parts["stopper"] = stopper

    x0, z0, x1, z1 = RAMPS[0]
    frames = [max(2, round(at * FPS)) for at in RELEASES]
    for index, release in enumerate(frames):
        x = x0 + 0.34
        floor = z0 - (z0 - z1) * 0.34 / (x1 - x0) + RADIUS + 0.03
        marble = sphere(f"marble{index}", (x, 0, floor + index * SLOT), RADIUS)
        body(marble, "ACTIVE", "SPHERE", 0.5, 0.3)
        marble.keyframe_insert("location", frame=1)
        for ahead in range(index):
            marble.location.z = floor + (index - ahead) * SLOT
            marble.keyframe_insert("location", frame=frames[ahead] + 6)
            marble.location.z -= SLOT
            marble.keyframe_insert("location", frame=frames[ahead] + 16)
        marble.location.z = floor
        marble.keyframe_insert("location", frame=release)
        marble.rigid_body.kinematic = True
        marble.rigid_body.keyframe_insert("kinematic", frame=1)
        marble.rigid_body.kinematic = False
        marble.rigid_body.keyframe_insert("kinematic", frame=release)
        parts["marbles"].append(marble)
    return parts


def rest_z(x: float) -> float:
    """Height of the stopper's center when it stands at `x` on the title top."""
    return TITLE_TOP + 0.2 * (1.75 - x) / 3.65 + 0.12


def simulate(parts: dict) -> tuple[list, int]:
    """Step every frame; returns each marble's matrices per frame and the frame the stopper rose."""
    scene = bpy.context.scene
    stopper = parts["stopper"]
    tracks = [[] for _ in parts["marbles"]]
    rose = 0
    for frame in range(1, FRAMES + 1):
        if rose:
            lift = min(1.0, (frame - rose) / 8)
            stopper.location.z = TITLE_TOP - 0.4 + lift * (rest_z(0.75) - TITLE_TOP + 0.4)
        scene.frame_set(frame)
        for track, marble in zip(tracks, parts["marbles"]):
            track.append(marble.matrix_world.copy())
        fourth = tracks[3][-1].translation
        if not rose and fourth.x > 1.2 and fourth.z < TITLE_TOP + 0.6:
            rose = frame + 4
    return tracks, rose


if __name__ == "__main__":
    tracks, rose = simulate(build())
    print("stopper", rose)
    for index, track in enumerate(tracks):
        print("marble", index)
        print("  " + " ".join(f"{f/FPS:.1f}:({m.translation.x:.1f},{m.translation.z:.1f})" for f, m in enumerate(track) if f % 15 == 0))
