# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Light for showing a file that has none of its own, inside Blender.

A script or an imported model usually arrives with the gray world a new file
starts with and no lamp, or one lamp and nothing to fill its shadows, and
renders as a dark shape on dark gray. `present` lends such a scene a light:
a daylight sky, and a sun where it has no lamp, for something the size of a
building or standing on a ground; a studio's graded backdrop, floor, key,
fill, and rim for one object. It then renders a thumbnail and moves the
exposure until the picture is neither dim nor washed out. All of it is in
memory for the one render: `keep` is the tool that writes it into the file.

A scene has light of its own where its world is not the untouched one, or it
holds more than one lamp, or an area or spot lamp, which is placed on
purpose. Such a scene is left exactly as it is.
"""

from __future__ import annotations

import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

# The gray of the world a new file starts with, and how far from it still counts as untouched
NEW_WORLD_GRAY = 0.0509
UNTOUCHED_WITHIN = 0.004
# The longer side, in meters, from which a scene is taken to be a place rather than one object
PLACE_SIZE = 7.0
# The mean brightness, of 1, a presented picture is brought to, and the range it is left alone in
AIMED_BRIGHTNESS, BRIGHTNESS_RANGE = 0.42, (0.3, 0.55)
# The most stops the exposure is moved
MOST_STOPS = 2.5
# The kinds of object whose bounds say how large a scene is
SOLID = {"MESH", "CURVE", "SURFACE", "META", "FONT"}


def untouched(world: bpy.types.World | None) -> bool:
    """Whether a world is missing or still the plain gray a new file has."""
    if world is None or world.node_tree is None:
        return True
    background = next((node for node in world.node_tree.nodes if node.bl_idname == "ShaderNodeBackground"), None)
    if background is None:
        return True
    color = background.inputs["Color"]
    return not color.is_linked and all(abs(value - NEW_WORLD_GRAY) < UNTOUCHED_WITHIN for value in color.default_value[:3])


def wants_light(scene: bpy.types.Scene) -> bool:
    """Whether a scene has no light of its own to be shown by."""
    lamps = [thing for thing in scene.objects if thing.type == "LIGHT" and not thing.hide_render]
    return untouched(scene.world) and len(lamps) <= 1 and all(lamp.data.type in ("SUN", "POINT") for lamp in lamps)


def bounds(things: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    """The lowest and highest corner around objects, in the world."""
    corners = [thing.matrix_world @ Vector(corner) for thing in things for corner in thing.bound_box]
    return (
        Vector(min(corner[axis] for corner in corners) for axis in range(3)),
        Vector(max(corner[axis] for corner in corners) for axis in range(3)),
    )


def measured(scene: bpy.types.Scene) -> dict:
    """What decides the light: the bounds of the scene's surfaces, whether one of them is a ground, and whether it is a place."""
    bpy.context.view_layer.update()
    solid = [thing for thing in scene.objects if thing.type in SOLID and not thing.hide_render]
    if not solid:
        return {"low": Vector((-1.0, -1.0, 0.0)), "high": Vector((1.0, 1.0, 2.0)), "ground": False, "place": False}
    low, high = bounds(solid)
    span = high - low
    ground = False
    for thing in solid:
        one, other = bounds([thing])
        size = other - one
        flat = size.z <= 0.02 * max(size.x, size.y, 1e-6)
        if flat and one.z <= low.z + 0.05 * max(span.z, 1e-6) and size.x >= 0.8 * span.x and size.y >= 0.8 * span.y and len(solid) > 1:
            ground = True
    return {"low": low, "high": high, "ground": ground, "place": ground or max(span) >= PLACE_SIZE}


def sky(scene: bpy.types.Scene, stops: list[tuple[float, tuple[float, float, float]]], strength: float) -> None:
    """Give the scene a world graded by height: `stops` of (height of the view direction from -1 to 1, color)."""
    world = bpy.data.worlds.new("Moody sky")
    scene.world = world
    tree = world.node_tree
    background = next(node for node in tree.nodes if node.bl_idname == "ShaderNodeBackground")
    coordinates = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    mapped = tree.nodes.new("ShaderNodeMapRange")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    mapped.inputs["From Min"].default_value, mapped.inputs["From Max"].default_value = -1.0, 1.0
    elements = ramp.color_ramp.elements
    while len(elements) < len(stops):
        elements.new(1.0)
    for element, (height, color) in zip(elements, stops):
        element.position, element.color = (height + 1) / 2, (*color, 1.0)
    tree.links.new(coordinates.outputs["Generated"], split.inputs[0])
    tree.links.new(split.outputs["Z"], mapped.inputs["Value"])
    tree.links.new(mapped.outputs["Result"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = strength


def sun(scene: bpy.types.Scene, name: str, bearing: float, elevation: float, energy: float, color: tuple[float, float, float], angle: float) -> None:
    """A sun that shines from `bearing` (degrees around Z from -Y) and `elevation` degrees up."""
    lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
    lamp.data.energy, lamp.data.color, lamp.data.angle = energy, color, math.radians(angle)
    toward = Vector((math.sin(math.radians(bearing)), -math.cos(math.radians(bearing)), math.tan(math.radians(elevation)))).normalized()
    lamp.rotation_euler = toward.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(lamp)


def floor(scene: bpy.types.Scene, found: dict, color: tuple[float, float, float]) -> None:
    """A wide matte plane just under everything, so what stands on nothing casts its shadow on something."""
    low, high = found["low"], found["high"]
    middle, reach = (low + high) / 2, max(high - low) * 400
    height = low.z - max(high - low) * 0.002
    mesh = bpy.data.meshes.new("Moody floor")
    mesh.from_pydata([(middle.x + x * reach, middle.y + y * reach, height) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
    paint = bpy.data.materials.new("Moody floor")
    surface = next(node for node in paint.node_tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled")
    surface.inputs["Base Color"].default_value, surface.inputs["Roughness"].default_value = (*color, 1.0), 0.75
    mesh.materials.append(paint)
    scene.collection.objects.link(bpy.data.objects.new("Moody floor", mesh))


def facing(scene: bpy.types.Scene, found: dict) -> float:
    """The bearing from the scene's middle to its camera, in degrees around Z from -Y."""
    if scene.camera is None:
        return -35.0
    away = scene.camera.matrix_world.translation - (found["low"] + found["high"]) / 2
    return math.degrees(math.atan2(away.x, -away.y))


def present(scene: bpy.types.Scene) -> str:
    """Light a scene that has none of its own, and say what was lent; nothing where it has light.

    The sun and the studio's lamps are placed from where the camera stands on the first frame.
    """
    if not wants_light(scene):
        return ""
    found = measured(scene)
    lamps = any(thing.type == "LIGHT" for thing in scene.objects)
    bearing = facing(scene, found)
    if found["place"]:
        sky(scene, [(-1.0, (0.22, 0.2, 0.18)), (0.0, (0.82, 0.86, 0.92)), (0.25, (0.5, 0.66, 0.9)), (1.0, (0.16, 0.32, 0.68))], 0.9)
        if not lamps:
            sun(scene, "Moody sun", bearing - 40.0, 38.0, 3.5, (1.0, 0.93, 0.82), 1.5)
        if not found["ground"]:
            floor(scene, found, (0.2, 0.19, 0.17))
        lent = "a daylight sky" + ("" if lamps else " and sun")
    else:
        # At the horizon the backdrop is as light as the lit floor, so the floor's far edge does not show from a low or wide camera
        sky(scene, [(-1.0, (0.1, 0.1, 0.11)), (-0.25, (0.3, 0.31, 0.33)), (0.0, (0.55, 0.57, 0.6)), (0.35, (0.6, 0.62, 0.65)), (1.0, (0.9, 0.92, 1.0))], 0.65)
        if not lamps:
            sun(scene, "Moody key", bearing - 45.0, 42.0, 2.0, (1.0, 0.95, 0.88), 25.0)
            sun(scene, "Moody fill", bearing + 60.0, 18.0, 0.7, (0.86, 0.91, 1.0), 60.0)
            sun(scene, "Moody rim", bearing + 165.0, 35.0, 2.2, (1.0, 1.0, 1.0), 10.0)
        if not found["ground"]:
            floor(scene, found, (0.3, 0.31, 0.32))
        lent = "a studio backdrop and floor" + ("" if lamps else " with key, fill, and rim lights")
    lacks = "no sky or backdrop, only a lamp" if lamps else "no light of its own"
    return f"The file has {lacks}, so this picture was lent {lent}."


def brightness(scene: bpy.types.Scene) -> float:
    """The mean brightness, of 1, of a thumbnail of the frame as it would be saved."""
    render, cycles = scene.render, scene.cycles
    kept = render.resolution_percentage, render.filepath, cycles.samples, cycles.use_denoising, render.image_settings.file_format
    render.resolution_percentage = max(1, round(render.resolution_percentage * 96 / max(1, render.resolution_x * render.resolution_percentage // 100)))
    cycles.samples, cycles.use_denoising, render.image_settings.file_format = 4, False, "PNG"
    with tempfile.TemporaryDirectory() as folder:
        render.filepath = os.path.join(folder, "probe.png")
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(render.filepath)
        pixels = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
    render.resolution_percentage, render.filepath, cycles.samples, cycles.use_denoising, render.image_settings.file_format = kept
    return float(pixels.reshape(-1, 4)[:, :3].max(axis=1).mean())


def expose(scene: bpy.types.Scene) -> None:
    """Move the exposure, in memory, where a thumbnail comes out dim or washed out."""
    if scene.render.engine != "CYCLES" or scene.camera is None:
        return
    for _ in range(2):
        mean = brightness(scene)
        if BRIGHTNESS_RANGE[0] <= mean <= BRIGHTNESS_RANGE[1]:
            return
        stops = 2.0 * math.log2(AIMED_BRIGHTNESS / max(mean, 0.02))
        scene.view_settings.exposure = max(-MOST_STOPS, min(MOST_STOPS, scene.view_settings.exposure + stops))


def keep(asked: dict) -> dict:
    """Write the light `present` lends into the open file, and save it as `save`."""
    scene = bpy.context.scene
    lent = present(scene)
    if lent:
        expose(scene)
        bpy.ops.wm.save_as_mainfile(filepath=asked["save"])
    return {"saved": asked["save"] if lent else "", "added": lent.replace("this picture was lent", "it was given") or "Nothing: the file has light of its own."}
