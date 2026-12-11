# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A preview of one asset, the part that runs inside Blender.

    blender -b --factory-startup -t 4 --python-exit-code 1 --python preview_blender.py -- '{"file": ..., "out": ..., ...}'

`selkies-modal-unreal-preview asset` (`preview.py`) starts a Blender without a
window and with its factory settings, so nothing a person set in Blender (a GPU
device, an add-on, a startup file) changes the picture, and hands it this
script. The asset is read into an empty scene (glTF, FBX, OBJ), or a `.blend`
is opened, the cameras and lights it brought are taken out (`read`), and it is
photographed the way a studio shoots a product:

- a camera at three quarters from the front (glTF's front, Blender's -Y), a
  little above, turned toward the side for a long asset and raised for a flat
  one (`hero_view`), fitted to the asset (`fitted`): the corners of every
  rendered instance's bounds, seen from the camera, are made to fill `FILL`
  of the frame, centered, so a sword and a castle are framed alike;
- three area lights (key, fill, rim) placed and sized from the asset's size,
  their power growing with the square of their distance, so the exposure is
  the same whatever the asset's scale or units, and a dim gray sky under
  them so nothing turned away from the lights is black;
- a shadow catcher under the asset and a transparent film, so the picture is
  the asset and its shadow alone; `preview.py` lays it over the backdrop.

Cycles renders on the CPU, which every machine has and which leaves an
editor's GPU alone, with `SAMPLES` samples and Open Image Denoise, on at most
`threads` threads (four unless told), so a preview beside a running Unreal
daemon or a cook does not take the machine. `views` adds four pictures at
half the size (front, right, back, top), framed the same way, for a sheet.
`level` photographs a whole level, exported from Unreal Engine, from a high
corner (`LEVEL`), and `clay` gives its meshes one matte gray where Unreal
Engine could not bake their materials and left them white.

The answer is one line, `MOODY_TOOL ` and JSON: the pictures written, the
triangles rendered, the asset's size in centimeters (Blender's meters times
100, which is what Unreal shows), or `error`, a sentence, where the file could
not be read or holds nothing to render.
"""

from __future__ import annotations

import json
import math
import re
import sys
import time

import bpy
import numpy
from mathutils import Matrix, Quaternion, Vector

RESULT_PREFIX = "MOODY_TOOL "
SAMPLES = 16
# The share of the frame the asset fills, on its longer side
FILL = 0.84
FOCAL_MM, SENSOR_MM = 50.0, 36.0
# The hero picture's camera: degrees around from the front toward the asset's left, and above the horizon
HERO = (32.0, 16.0)
# An asset this many times longer front to back than across is long, and the hero picture looks at it from this far around
LONG, LONG_AROUND = 1.3, 58.0
# An asset under this height for its width is flat, and the hero picture looks at it from this many degrees above
FLAT, FLAT_ABOVE = 0.3, 38.0
# A level's picture: from a corner, well above, as a model on a table is looked at
LEVEL = (35.0, 50.0)
# The gray a level's meshes are given where their materials came out white
CLAY = (0.3, 0.3, 0.32, 1.0)
# The sheet's views: name, degrees around, degrees above
VIEWS = (("Front", 0.0, 6.0), ("Right", 90.0, 6.0), ("Back", 180.0, 6.0), ("Top", 0.0, 90.0))
# What a rendered object can be
SOLID = {"MESH", "CURVE", "CURVES", "SURFACE", "META", "FONT", "POINTCLOUD", "VOLUME"}


class Refused(Exception):
    """The asset cannot be previewed, in a sentence for the person."""


# A level's sky, a mesh kilometers across around it (`preview_overview.SKY_DOME`), which would be all a camera
# fitted to the level saw
SKY_DOME = re.compile(r"sky[ _-]?(sphere|dome)", re.IGNORECASE)


def emptied() -> None:
    """Start from a scene with nothing in it: Blender's factory scene holds a cube, a camera, and a light."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def read(path: str) -> None:
    """Bring the asset into the scene by its kind of file, without the cameras and lights it brought.

    The studio's lights are what light a preview: a light a file brings is in its own units and scale (a
    level's point lights of hundreds of watts, a sun of none), which no one rig could be fitted to.

    Raises:
        Refused: Blender has no reader for it, or the reader failed on it.
    """
    suffix = path.rsplit(".", 1)[-1].lower()
    try:
        if suffix != "blend":
            emptied()
        if suffix == "blend":
            bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
        elif suffix in ("glb", "gltf"):
            bpy.ops.import_scene.gltf(filepath=path)
        elif suffix == "fbx":
            # Blender's own FBX reader where this Blender has it (4.5 on), else the add-on's, which also reads
            # what the newer one refuses
            try:
                bpy.ops.wm.fbx_import(filepath=path)
            except (AttributeError, RuntimeError):
                bpy.ops.import_scene.fbx(filepath=path)
        elif suffix == "obj":
            bpy.ops.wm.obj_import(filepath=path)
        else:
            raise Refused(f"A preview reads .glb, .gltf, .fbx, .obj, and .blend files, not .{suffix}.")
    except RuntimeError as error:
        said = str(error).strip().splitlines()
        raise Refused(f"Blender could not read {path.rsplit('/', 1)[-1]}: {(said or ['no reason given'])[-1][:300]}") from None
    for thing in list(bpy.data.objects):
        if thing.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER"):
            bpy.data.objects.remove(thing, do_unlink=True)


def rendered_instances() -> list[tuple[bpy.types.Object, Matrix]]:
    """Every object instance the render will draw, with its world matrix: objects, collection instances, and geometry nodes'."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    found = []
    for instance in depsgraph.object_instances:
        thing = instance.object
        if thing.type in SOLID and not thing.original.hide_render:
            found.append((thing, instance.matrix_world.copy()))
    return found


def corners(instances: list[tuple[bpy.types.Object, Matrix]]) -> list[Vector]:
    """The world corners of each instance's evaluated bounds, which follow a rig's pose and a modifier's result."""
    return [matrix @ Vector(corner) for thing, matrix in instances for corner in thing.bound_box]


def triangles(instances: list[tuple[bpy.types.Object, Matrix]]) -> int:
    """How many triangles the meshes rendered have, each instance counted, read without a loop over faces in Python."""
    total = 0
    for thing, _ in instances:
        if thing.type != "MESH" or thing.data is None:
            continue
        polygons = thing.data.polygons
        if not len(polygons):
            continue
        sides = numpy.empty(len(polygons), dtype=numpy.int32)
        polygons.foreach_get("loop_total", sides)
        total += int(sides.sum()) - 2 * len(polygons)
    return total


def fitted(points: list[Vector], center: Vector, turn: Quaternion) -> Vector:
    """Where a camera turned by `turn` stands so that every point is in frame, filling `FILL` of it, centered.

    The camera looks down its -Z. In its frame each point is `x` across, `y` up, and `depth` along the view, and
    at distance `d` from the center a point is in frame where `|x| <= t * (d + depth)`, `t` the tangent of half
    the field of view times `FILL`. The least such `d` frames the points; the camera is then moved across by the
    middle of what it sees, which centers it, and the distance found again, a few times over.
    """
    right, up, forward = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0)), turn @ Vector((0, 0, -1))
    local = [((point - center).dot(right), (point - center).dot(up), (point - center).dot(forward)) for point in points]
    reach = SENSOR_MM / 2 / FOCAL_MM * FILL
    across = upward = 0.0
    distance = 1.0
    for _ in range(4):
        distance = max(max(abs(x - across), abs(y - upward)) / reach - depth for x, y, depth in local)
        distance = max(distance, 1e-4)
        seen_x = [(x - across) / (distance + depth) for x, y, depth in local]
        seen_y = [(y - upward) / (distance + depth) for x, y, depth in local]
        across += (min(seen_x) + max(seen_x)) / 2 * distance
        upward += (min(seen_y) + max(seen_y)) / 2 * distance
    distance = max(max(abs(x - across), abs(y - upward)) / reach - depth for x, y, depth in local)
    return center - forward * distance + right * across + up * upward


def turned(around: float, above: float) -> Quaternion:
    """The camera's turn to look at the asset from `around` degrees about it and `above` degrees over the horizon."""
    if above >= 89.9:
        return Quaternion((0, 0, 1), math.radians(around))
    a, e = math.radians(around), math.radians(above)
    looking = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)))
    return looking.to_track_quat("-Z", "Y")


def hero_view(size: Vector) -> tuple[float, float]:
    """The hero picture's view: `HERO`, turned toward the side for an asset longer front to back than across (a
    fox, a car, a corridor), which seen from the front is foreshortened, and from higher up for a flat one (a
    floor, a terrain, a rug), which seen from low is a sliver."""
    flatness = size.z / max(size.x, size.y, 1e-6)
    around = HERO[0] if size.y <= size.x * LONG else LONG_AROUND
    return (around, HERO[1] if flatness >= FLAT else FLAT_ABOVE)


def clayed(instances: list[tuple[bpy.types.Object, Matrix]]) -> None:
    """Every mesh in one matte gray, for a level exported with its materials left white: a model in clay reads
    better than one in paper."""
    clay = bpy.data.materials.new("Preview clay")
    clay.use_nodes = True
    surface = next(node for node in clay.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    surface.inputs["Base Color"].default_value = CLAY
    surface.inputs["Roughness"].default_value = 0.7
    for thing in {thing.original for thing, _ in instances if thing.type == "MESH"}:
        thing.data.materials.clear()
        thing.data.materials.append(clay)


def studio(scene: bpy.types.Scene, center: Vector, size: float, floor: float) -> None:
    """Lights, a sky, and a shadow catcher for an asset `size` across, whose lowest point is at `floor`."""
    sky = bpy.data.worlds.new("Preview sky")
    sky.use_nodes = True
    background = next(node for node in sky.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.42, 0.45, 0.5, 1.0)
    background.inputs["Strength"].default_value = 0.35
    scene.world = sky
    radius = max(size / 2, 1e-3)
    for name, around, above, distance, power, spread, warmth in (
        ("Key", -40.0, 42.0, 3.2, 7.0, 1.4, (1.0, 0.96, 0.9)),
        ("Fill", 55.0, 14.0, 3.6, 2.2, 2.2, (0.9, 0.95, 1.0)),
        ("Rim", 160.0, 35.0, 3.0, 6.0, 1.2, (1.0, 1.0, 1.0)),
    ):
        light = bpy.data.lights.new(name, "AREA")
        light.shape, light.size = "DISK", radius * spread
        light.color = warmth
        reach = radius * distance
        light.energy = power * reach * reach
        placed = bpy.data.objects.new(name, light)
        a, e = math.radians(around), math.radians(above)
        placed.location = center + Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * reach
        placed.rotation_mode = "QUATERNION"
        placed.rotation_quaternion = (center - placed.location).to_track_quat("-Z", "Y")
        scene.collection.objects.link(placed)
    bpy.ops.mesh.primitive_plane_add(size=radius * 60, location=(center.x, center.y, floor))
    ground = bpy.context.active_object
    ground.name = "Preview ground"
    ground.is_shadow_catcher = True
    ground.visible_glossy = False


def configured(scene: bpy.types.Scene, threads: int) -> None:
    """Cycles on the CPU, few samples and denoised, a transparent film, at most `threads` threads."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = threads
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.use_persistent_data = True


def shoot(scene: bpy.types.Scene, camera: bpy.types.Object, points: list[Vector], center: Vector, view: tuple[float, float],
          side: int, path: str) -> None:
    """Render one picture of the asset, `side` pixels square, from a view `(around, above)` in degrees."""
    turn = turned(*view)
    camera.rotation_mode = "QUATERNION"
    camera.rotation_quaternion = turn
    camera.location = fitted(points, center, turn)
    reach = (camera.location - center).length
    span = max((point - center).length for point in points)
    camera.data.clip_start = max(reach - span * 1.5, reach * 0.01, 1e-4)
    camera.data.clip_end = reach + span * 4
    scene.render.resolution_x = scene.render.resolution_y = side
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def preview(asked: dict) -> dict:
    """Read the asset, light it, and render the pictures asked for; what was made.

    Raises:
        Refused: the file could not be read or holds nothing that renders.
    """
    began = time.monotonic()
    read(asked["file"])
    if asked.get("level"):
        for thing in list(bpy.data.objects):
            if SKY_DOME.search(thing.name):
                bpy.data.objects.remove(thing, do_unlink=True)
    read_seconds = time.monotonic() - began
    scene = bpy.context.scene
    if scene.frame_current != scene.frame_start:
        scene.frame_set(scene.frame_start)
    instances = rendered_instances()
    points = corners(instances)
    if not points:
        raise Refused(f"{asked['file'].rsplit('/', 1)[-1]} holds nothing that renders: no mesh, curve, or volume.")
    low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    size = high - low
    if max(size) <= 0:
        raise Refused(f"{asked['file'].rsplit('/', 1)[-1]} has no size: every vertex is at one point.")
    center = (low + high) / 2
    configured(scene, int(asked.get("threads") or 4))
    studio(scene, center, size.length, low.z)
    camera = bpy.data.objects.new("Preview camera", bpy.data.cameras.new("Preview camera"))
    camera.data.lens, camera.data.sensor_width, camera.data.sensor_fit = FOCAL_MM, SENSOR_MM, "AUTO"
    scene.collection.objects.link(camera)
    scene.camera = camera
    side = int(asked.get("size") or 768)
    if asked.get("clay"):
        clayed(instances)
    shoot(scene, camera, points, center, LEVEL if asked.get("level") else hero_view(size), side, asked["out"])
    views = []
    for name, around, above in VIEWS if asked.get("views") else ():
        path = f"{asked['views_out']}-{name.lower()}.png"
        shoot(scene, camera, points, center, (around, above), max(128, side // 2), path)
        views.append({"name": name, "picture": path})
    return {
        "picture": asked["out"],
        "views": views,
        "triangles": triangles(instances),
        "size_cm": [round(axis * 100 * scene.unit_settings.scale_length, 1) for axis in size],
        "objects": len({thing.original.name for thing, _ in instances}),
        "read_seconds": round(read_seconds, 2),
        "blender": bpy.app.version_string,
    }


def main() -> None:
    """Preview what the arguments after `--` ask for and print the answer."""
    asked = json.loads(sys.argv[sys.argv.index("--") + 1])
    try:
        answer = preview(asked)
    except Refused as error:
        answer = {"error": str(error)}
    print(RESULT_PREFIX + json.dumps(answer), flush=True)


if __name__ == "__main__":
    main()
