# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Models between `.blend` and the exchange formats, inside Blender, and what a scene holds.

`convert` opens or imports one file and writes it as each file asked for,
the format being the file's suffix (`FORMATS`). Objects stay separate, with
their names, their parents, their materials, and their animation wherever the
format carries them; what a format cannot carry is named (`LOSES`) rather
than found out later. A `.blend` is written first, from the scene as it was
read, and every other file is read back into an empty scene afterward, so
the report says what each one actually holds. A scene that came from another
format has its frame range set to its animation, so it plays in Blender.
"""

from __future__ import annotations

import collections
import os

import bpy

FORMATS = (".blend", ".glb", ".gltf", ".fbx", ".obj", ".stl", ".usd", ".usda", ".usdc", ".usdz")
# What a format does not carry, said where a scene that has it is written in the format
LOSES = {
    ".obj": "OBJ keeps no parents, no animation, no lights, and no cameras.",
    ".stl": "STL keeps one unnamed mesh: no separate objects, names, parents, materials, or animation.",
}
# How many names a report lists
NAMES_SHOWN = 20


def empty_scene() -> None:
    """A scene with nothing in it: Blender's start-up one, which has a world, without its cube, lamp, camera, and material."""
    bpy.ops.wm.read_factory_settings()
    for blocks in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.materials):
        for block in list(blocks):
            blocks.remove(block)


def animated(thing: bpy.types.Object) -> bool:
    """Whether an object moves or deforms by keys: its own action, or its shape keys'."""
    keys = getattr(thing.data, "shape_keys", None)
    return any(holder is not None and holder.animation_data is not None and holder.animation_data.action is not None for holder in (thing, keys))


def holds() -> dict:
    """What the scene holds, for a report: objects by type and name, parents, vertices, materials, and animation."""
    things = list(bpy.context.scene.objects)
    scene = bpy.context.scene
    return {
        "objects": len(things),
        "types": dict(collections.Counter(thing.type for thing in things)),
        "names": sorted(thing.name for thing in things)[:NAMES_SHOWN],
        "parented": sum(thing.parent is not None for thing in things),
        "vertices": sum(len(thing.data.vertices) for thing in things if thing.type == "MESH"),
        "materials": sorted({slot.material.name for thing in things for slot in thing.material_slots if slot.material})[:NAMES_SHOWN],
        "animated": sum(animated(thing) for thing in things),
        "cameras": sorted(thing.name for thing in things if thing.type == "CAMERA")[:NAMES_SHOWN],
        "frames": [scene.frame_start, scene.frame_end],
    }


def bring(path: str) -> None:
    """Add another format's model to the open scene.

    Raises:
        ValueError: where the suffix is none of `FORMATS`, or is `.blend`, which is opened rather than imported.
    """
    suffix = os.path.splitext(path)[1].lower()
    if suffix in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif suffix == ".fbx":
        bpy.ops.wm.fbx_import(filepath=path)
    elif suffix == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif suffix == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    elif suffix in (".usd", ".usda", ".usdc", ".usdz"):
        bpy.ops.wm.usd_import(filepath=path)
    else:
        raise ValueError(f"{suffix or 'a file with no suffix'} is not a format this converts: {', '.join(FORMATS)}.")


def read(path: str) -> None:
    """Open a `.blend`, or import any other format into an empty scene.

    Raises:
        ValueError: where the suffix is none of `FORMATS`.
    """
    suffix = os.path.splitext(path)[1].lower()
    if suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
        return
    empty_scene()
    bring(path)
    spans = [action.frame_range for action in bpy.data.actions]
    if spans:
        scene = bpy.context.scene
        scene.frame_start = int(min(span[0] for span in spans))
        scene.frame_end = max(scene.frame_start, round(max(span[1] for span in spans)))
        scene.frame_set(scene.frame_start)


def write(path: str, cameras: bool = False, lights: bool = False) -> None:
    """Write the scene as the format of the file's suffix, every object of it.

    A GLB or glTF is a model for a page or an engine, which brings its own camera and light: the scene's
    are written only where asked for.
    """
    suffix = os.path.splitext(path)[1].lower()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    moving = any(animated(thing) for thing in bpy.context.scene.objects)
    if suffix == ".blend":
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    elif suffix in (".glb", ".gltf"):
        # Modifiers are applied into the meshes, which an exporter cannot do to a mesh with shape keys
        keyed = any(getattr(thing.data, "shape_keys", None) for thing in bpy.context.scene.objects)
        bpy.ops.export_scene.gltf(
            filepath=path, export_format="GLB" if suffix == ".glb" else "GLTF_SEPARATE", export_apply=not keyed,
            export_cameras=cameras, export_lights=lights,
        )
    elif suffix == ".fbx":
        bpy.ops.export_scene.fbx(filepath=path, path_mode="COPY", embed_textures=True)
    elif suffix == ".obj":
        bpy.ops.wm.obj_export(filepath=path)
    elif suffix == ".stl":
        bpy.ops.wm.stl_export(filepath=path)
    else:
        bpy.ops.wm.usd_export(filepath=path, export_animation=moving)


def convert(asked: dict) -> dict:
    """Read `source` and write each of `outputs`; report what the source held and what each file written holds."""
    source, outputs = asked["source"], asked["outputs"]
    read(source)
    made = {"source": {"file": source, **holds()}, "outputs": []}
    for path in sorted(outputs, key=lambda path: not path.lower().endswith(".blend")):
        write(path, asked.get("cameras", False), asked.get("lights", False))
    for path in outputs:
        suffix = os.path.splitext(path)[1].lower()
        entry = {"file": path, "bytes": os.path.getsize(path)}
        if suffix in LOSES:
            entry["note"] = LOSES[suffix]
        left = [kind for kind in ("cameras", "lights") if suffix in (".glb", ".gltf") and not asked.get(kind)]
        if left:
            entry["note"] = f"The scene's {' and '.join(left)} are left out; --{' --'.join(left)} writes them."
        made["outputs"].append(entry)
    for entry in made["outputs"]:
        read(entry["file"])
        entry.update(holds())
    return made
