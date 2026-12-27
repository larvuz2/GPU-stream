# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Renders V115's wheel in Blender (Cycles) as transparent sprites: `python3 wheel.py <folder>`.

Every turn of the wheel is a real turn of the model under a lamp that stays put. `rim.png` is the tire and felloe,
which look the same at every angle; `s<a>.png` is the twelve spokes and hub at `a` degrees clockwise (`a` below 30,
their spacing); `r<a>.png` is the one spoke that gets painted, at `a` degrees from straight up (below 360), alone.
The camera is orthographic and a sprite's side is `SPAN` wheel radii, so the page places it by the hub alone.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy

SPAN = 2.08
SIZE = 780
SPOKES = 12


def material(name: str, color: tuple[float, float, float], metal: float, rough: float) -> bpy.types.Material:
    """A principled material."""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    node = made.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Metallic"].default_value = metal
    node.inputs["Roughness"].default_value = rough
    return made


def ring(radius: float, tube: float, depth: float, paint: bpy.types.Material) -> bpy.types.Object:
    """A torus facing the camera."""
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=tube, major_segments=160, minor_segments=20,
                                     location=(0, 0, depth))
    made = bpy.context.object
    made.data.materials.append(paint)
    bpy.ops.object.shade_smooth()
    return made


def rod(turn: float, inner: float, outer: float, thick: float, depth: float, paint: bpy.types.Material) -> bpy.types.Object:
    """A tapered spoke pointing `turn` radians clockwise from straight up."""
    middle = (inner + outer) / 2
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=thick, radius2=thick * 0.72, depth=outer - inner,
                                    location=(middle * math.sin(turn), middle * math.cos(turn), depth),
                                    rotation=(-math.pi / 2, 0, -turn))
    made = bpy.context.object
    made.data.materials.append(paint)
    bpy.ops.object.shade_smooth()
    return made


def disc(radius: float, height: float, depth: float, paint: bpy.types.Material) -> bpy.types.Object:
    """A short cylinder facing the camera, its edge rounded."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=height, location=(0, 0, depth))
    made = bpy.context.object
    made.data.materials.append(paint)
    bevel = made.modifiers.new("bevel", "BEVEL")
    bevel.width = height / 3
    bevel.segments = 4
    return made


def stage() -> None:
    """An empty scene with the camera, the two lamps, and a clear background."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "Standard"
    camera = bpy.data.cameras.new("camera")
    camera.type = "ORTHO"
    camera.ortho_scale = SPAN
    eye = bpy.data.objects.new("camera", camera)
    eye.location = (0, 0, 5)
    scene.collection.objects.link(eye)
    scene.camera = eye
    for name, color, power, angles in (("sun", (1.0, 0.82, 0.6), 4.0, (-0.7, -0.7, 0)), ("sky", (0.55, 0.6, 1.0), 1.2, (0.6, 0.8, 0))):
        lamp = bpy.data.lights.new(name, "SUN")
        lamp.color, lamp.energy, lamp.angle = color, power, 0.2
        held = bpy.data.objects.new(name, lamp)
        held.rotation_euler = angles
        scene.collection.objects.link(held)
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.45, 0.4, 1)


def shoot(path: Path) -> None:
    """Render the scene to `path`."""
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main(folder: Path, wanted: list[int]) -> None:
    """Render the rim, the spoke sets, and the single spoke at each angle of `wanted`."""
    folder.mkdir(parents=True, exist_ok=True)
    stage()
    iron = material("iron", (0.045, 0.04, 0.055), 0.85, 0.34)
    brass = material("brass", (0.75, 0.48, 0.16), 1.0, 0.28)
    rubber = material("rubber", (0.018, 0.015, 0.018), 0.0, 0.62)
    cream = material("cream", (0.78, 0.66, 0.44), 0.1, 0.35)
    ring(0.965, 0.040, 0, rubber)
    ring(0.905, 0.028, 0, cream)
    ring(0.874, 0.008, 0.02, brass)
    shoot(folder / "rim.png")

    stage()
    iron = material("iron", (0.045, 0.04, 0.055), 0.85, 0.34)
    brass = material("brass", (0.75, 0.48, 0.16), 1.0, 0.28)
    pivot = bpy.data.objects.new("pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    parts = [rod(i * math.tau / SPOKES, 0.1, 0.885, 0.027, 0, iron) for i in range(SPOKES)]
    parts += [disc(0.145, 0.1, 0.02, brass), disc(0.07, 0.08, 0.1, iron), disc(0.028, 0.06, 0.16, brass)]
    for part in parts:
        part.parent = pivot
    for turn in range(360 // SPOKES):
        pivot.rotation_euler = (0, 0, -math.radians(turn))
        shoot(folder / f"s{turn}.png")

    stage()
    red = material("red", (0.82, 0.035, 0.008), 0.1, 0.3)
    spoke = rod(0, 0.15, 0.89, 0.034, 0.03, red)
    pivot = bpy.data.objects.new("pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    spoke.parent = pivot
    for turn in wanted:
        pivot.rotation_euler = (0, 0, -math.radians(turn))
        shoot(folder / f"r{turn}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]), [int(a) for a in sys.argv[2].split(",")] if len(sys.argv) > 2 else list(range(360)))
