# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Materials by name, made of nodes, with no picture and no download.

A material is asked for in words: a kind of `KINDS`, and after it, where wanted,
a color (`"leather"`, `"paint #1e4a8c"`). Each is a Principled BSDF whose color
and roughness vary and whose surface is bumped, from noise read in the object's
own coordinates, which are meters since a part has a scale of one. So a grain
keeps its size whatever the part measures, and a kind whose grain has a
direction (wood, brushed metal) is made once per axis and follows the part's
longest side.

The socket values under the links are the plain color and roughness of the
material: what a GLB carries (`asset_kit.export`) and what a person edits first.
"""

from __future__ import annotations

from dataclasses import dataclass

import bpy


@dataclass(frozen=True)
class Kind:
    """What one kind of material is made of.

    `grain` is how many times a meter the pattern repeats, `vary` how far the color strays from the given one,
    `bump` how strong the relief is, `stretch` how much the pattern is drawn out along the part, and `pattern`
    which texture it is read from.
    """

    color: str
    rough: float
    metal: float = 0.0
    grain: float = 6.0
    vary: float = 0.1
    bump: float = 0.15
    fine: float = 120.0
    stretch: float = 1.0
    pattern: str = "noise"
    coat: float = 0.0
    sheen: float = 0.0
    glass: float = 0.0
    glow: float = 0.0
    alpha: float = 1.0


KINDS = {
    "paint": Kind("#b01c1c", 0.28, 0.35, 3, 0.04, 0.0, coat=1.0),
    "steel": Kind("#a9adb3", 0.28, 1.0, 9, 0.08, 0.05),
    "brushed": Kind("#9ea2a8", 0.34, 1.0, 140, 0.14, 0.12, 400, 60),
    "chrome": Kind("#d9dde2", 0.08, 1.0, 4, 0.02, 0.0),
    "gold": Kind("#d8a63c", 0.22, 1.0, 14, 0.08, 0.04),
    "iron": Kind("#2b2c2e", 0.55, 0.8, 30, 0.25, 0.25, 180),
    "rubber": Kind("#17171a", 0.82, 0.0, 60, 0.12, 0.2, 260),
    "plastic": Kind("#d5d2c8", 0.42, 0.0, 5, 0.03, 0.03, 300),
    "wood": Kind("#8a5527", 0.45, 0.0, 22, 0.55, 0.25, 90, 18, "rings", 0.25),
    "leather": Kind("#6e3b1f", 0.46, 0.0, 14, 0.14, 0.35, 420, 1.0, "cells"),
    "fabric": Kind("#3f5d7d", 0.92, 0.0, 14, 0.16, 0.6, 320, sheen=0.5),
    "glass": Kind("#e8f2f2", 0.03, 0.0, 2, 0.0, 0.0, glass=1.0),
    "tinted": Kind("#10171c", 0.05, 0.0, 2, 0.0, 0.0, coat=1.0),
    "ceramic": Kind("#e9e4d8", 0.12, 0.0, 4, 0.05, 0.02, coat=1.0),
    "skin": Kind("#c98d6e", 0.5, 0.0, 26, 0.14, 0.2, 180),
    "scales": Kind("#3d6b3a", 0.38, 0.0, 16, 0.45, 0.9, 16, 1.0, "cells", 0.4),
    "stone": Kind("#8b877e", 0.85, 0.0, 5, 0.42, 0.7, 26, 1.0, "cells"),
    "concrete": Kind("#9a9892", 0.8, 0.0, 3, 0.18, 0.25, 70),
    "soil": Kind("#3b2718", 0.95, 0.0, 30, 0.45, 0.8, 90),
    "foliage": Kind("#3f7a2a", 0.55, 0.0, 14, 0.4, 0.15, 60),
    "liquid": Kind("#3a1c0c", 0.08, 0.0, 30, 0.2, 0.03, coat=0.5),
    "water": Kind("#7fb4c4", 0.02, 0.0, 6, 0.0, 0.25, 8, glass=1.0),
    "glow": Kind("#ffd9a0", 0.5, 0.0, 2, 0.0, 0.0, glow=6.0),
    "steam": Kind("#ffffff", 1.0, 0.0, 30, 0.0, 0.0, glow=0.35, alpha=0.16),
}
# The kinds whose pattern has a direction, so a part's own longest side picks it
ALONG = {"wood", "brushed"}


def linear(color: str) -> tuple[float, float, float]:
    """A `#rrggbb` color as the linear values Blender computes with.

    Raises:
        ValueError: where it is not six hexadecimal digits.
    """
    text = color.lstrip("#")
    if len(text) != 6:
        raise ValueError(f"A color is written #rrggbb, not {color!r}.")
    values = (int(text[at:at + 2], 16) / 255 for at in (0, 2, 4))
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values)


def named(words: str, axis: str = "x") -> bpy.types.Material:
    """The material `words` asks for (`"wood"`, `"paint #204a87"`), made once and shared.

    Raises:
        ValueError: for a kind `KINDS` does not have, naming the ones it does.
    """
    kind_name, _, color = words.strip().partition(" ")
    kind = KINDS.get(kind_name.lower())
    if kind is None:
        raise ValueError(f"There is no material {kind_name!r}. The kinds are {', '.join(KINDS)}; add a color as '#rrggbb'.")
    color = color.strip() or kind.color
    name = f"{kind_name.title()} {color}" + (f" along {axis}" if kind_name in ALONG else "")
    return bpy.data.materials.get(name) or built(name, kind, linear(color), axis if kind_name in ALONG else "")


def built(name: str, kind: Kind, color: tuple[float, float, float], axis: str) -> bpy.types.Material:
    """A new material of `kind` in `color`, its grain drawn out along `axis` where it has one."""
    material = bpy.data.materials.new(name)
    tree = material.node_tree
    surface = next(node for node in tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled")

    def node(kind_of: str, **values: object) -> bpy.types.Node:
        made = tree.nodes.new(kind_of)
        for key, value in values.items():
            made.inputs[key].default_value = value
        return made

    def put(socket: str, value: object) -> None:
        surface.inputs[socket].default_value = value

    put("Base Color", (*color, 1.0))
    put("Roughness", kind.rough)
    put("Metallic", kind.metal)
    put("Coat Weight", kind.coat)
    put("Coat Roughness", 0.04)
    put("Sheen Weight", kind.sheen)
    put("Transmission Weight", kind.glass)
    if kind.glow:
        put("Emission Color", (*color, 1.0))
        put("Emission Strength", kind.glow)
    if kind.alpha < 1:
        put("Alpha", kind.alpha)
    material.diffuse_color = (*color, kind.alpha)
    if not kind.vary and not kind.bump:
        return material

    coordinates = node("ShaderNodeTexCoord")
    stretch = tree.nodes.new("ShaderNodeMapping")
    if axis:
        stretch.inputs["Scale"].default_value = [1 / kind.stretch if letter == axis else 1.0 for letter in "xyz"]
    tree.links.new(coordinates.outputs["Object"], stretch.inputs["Vector"])

    def texture(scale: float, pattern: str) -> bpy.types.NodeSocket:
        """A gray pattern of `scale` repeats a meter."""
        if pattern == "cells":
            cells = node("ShaderNodeTexVoronoi", Scale=scale * 2)
            tree.links.new(stretch.outputs["Vector"], cells.inputs["Vector"])
            return cells.outputs["Distance"]
        noise = node("ShaderNodeTexNoise", Scale=scale, Detail=3.0, Distortion=2.5 if pattern == "rings" else 0.0)
        tree.links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
        return noise.outputs["Fac"]

    # A fine-grained kind keeps its cells for the relief: as color they read as spots
    broad = texture(kind.grain, "noise" if kind.fine > 200 else kind.pattern)
    if kind.vary:
        ramp = node("ShaderNodeValToRGB")
        low, high = ramp.color_ramp.elements
        # Noise and cell distances crowd the middle of their range
        low.position, high.position = (0.38, 0.62) if kind.pattern != "cells" or kind.fine > 200 else (0.1, 0.7)
        low.color = (*(c * (1 - kind.vary) for c in color), 1.0)
        high.color = (*(min(1.0, c * (1 + kind.vary) + 0.02 * kind.vary) for c in color), 1.0)
        tree.links.new(broad, ramp.inputs["Fac"])
        tree.links.new(ramp.outputs["Color"], surface.inputs["Base Color"])
        rough = node("ShaderNodeMapRange")
        rough.inputs["To Min"].default_value = max(0.02, kind.rough * 0.8)
        rough.inputs["To Max"].default_value = min(1.0, kind.rough * 1.25)
        tree.links.new(broad, rough.inputs["Value"])
        tree.links.new(rough.outputs["Result"], surface.inputs["Roughness"])
    if kind.bump:
        bump = node("ShaderNodeBump", Strength=min(1.0, kind.bump), Distance=0.5 / max(kind.fine, 1.0))
        tree.links.new(texture(kind.fine, kind.pattern), bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], surface.inputs["Normal"])
    return material
