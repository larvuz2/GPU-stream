# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's Blender tools, the part that runs inside Blender.

    blender -b FILE --python-exit-code 1 --python moody_blender.py -- '{"tool": "render", "arguments": {...}}'

`blender_tool.py` starts a Blender without a window on a saved file and hands
it this script, so the Blender on the Screen stays free while it renders.
Nothing here saves: quality, camera, materials, a turntable's pivot, and an
orbit's camera are changed in memory for the one run and end with the
process, which is what lets a glimpse and the full render of the same command
differ in nothing but quality. The answer is one line, `MOODY_TOOL ` and JSON,
with `error` in it where the tool refused (`Refused`).

`render` is every picture the tools make. A run is a list of shots, each a way
to pose the scene (a frame, a camera, a step of a turn) and the file it
renders to:

- A **glimpse** renders at `side` pixels on its long side and at most
  `GLIMPSE_SAMPLES` samples with the denoiser on, and touches nothing that
  changes the look: bounces, color management, motion blur, and the
  compositor stay the file's. The full render is the file's own size and its
  samples, or `FINAL_SAMPLES` where the file asks for more, since a new file
  asks for 4096.
- A glimpse of many shots has a time budget. Its shots are rendered coarse to
  fine (`in_levels`): a few evenly spaced, then the ones between, and so on
  while the next level still fits the budget, so what was rendered is always
  evenly spaced and a heavy scene gives a shorter flipbook instead of a long
  wait.
- A **good** clip (`smoothed`) is the one to deliver and post while the full
  render is not asked for: `GOOD_SIDE` pixels on its long side at most, every
  frame of its length at the file's rate (`GOOD_RATE` at most), few samples
  with the denoiser and its albedo and normal passes, in a time budget. It
  renders as many evenly spaced frames as fit and makes the ones between from
  them (`between`), from each pixel's depth, point, and object. Where
  something changes shape (`bends`), which that cannot follow, the frames
  rendered are held in place of the ones between.
- What the camera cuts off is measured on every shot (`framing`) and said in
  `cut_off`; with `whole` the frame is first widened, in memory, until the
  subject stays inside on every shot.
- A full render of a clip that would outlast `HELD_SECONDS` outside a job
  stops after its first frame and says how to run it as one; what it rendered
  is what the job goes on from.
- A clip of a range that has every one of its frames carries the scene's
  sound (`heard`); a flipbook, a turntable, and an orbit are silent.
- A simulation that is not baked is stepped through from its start before any
  frame is rendered (`settle`), since a frame reached by a jump shows it wrong
  and nothing says so.
- A glimpse of Cycles ends with a frame of the full render cut short
  (`timed_frame`): its size and its denoiser, and as many of its samples as
  fit in `TIMED_SECONDS`, counted from the status lines Blender reports while
  it renders (`Phases`). What a sample costs at that size cannot be told from
  a small picture, which keeps neither a GPU nor a machine of many cores
  busy, and a few samples cannot tell it either: a GPU takes its first ones
  in small, slow batches. `blender_tool.py` estimates the full render from it.

Cycles renders unless EEVEE is asked for by name, whatever engine the file
names (a new file names EEVEE, which a machine with no display draws without
its GPU; `health` says where the file names another), on the GPU where this
machine has one: Cycles is asked which devices are here now (`gpu`), because
Blender's preferences are kept in the workspace and remember the GPU of a
machine that ran there before.

`run` and `convert` are the tools that do write: a script run and its scene
saved (`script_kit`), and a model moved between formats (`convert_kit`).

A machine with no GPU renders on its processors, at most as many threads as
its share of them (`usable_threads`), and a glimpse there stops sampling at
`GLIMPSE_SECONDS_CPU` whatever the scene. `--fit` brings, in memory, the
camera and the light a file without them needs to be seen (`fit`).

`looks` renders one frame to OpenEXR, which holds light, not a picture, and
saves it again under each set of view settings, so any number of looks cost
one render. `health` reads the file and reports what would spoil a render or
an export.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector

# `render_kit.py` is one folder up, in the image and in the source tree alike, and the other parts beside this file
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import between  # noqa: E402
import framing  # noqa: E402
from render_kit import RESULT_PREFIX, slug  # noqa: E402

# The most samples a glimpse takes, and the most a full render takes unless told
GLIMPSE_SAMPLES = 16
FINAL_SAMPLES = 128
# The most shots a glimpse's first, coarsest pass renders: the pass that is rendered whatever the budget
COARSEST = 4
# The longest a glimpse samples on the processor, in seconds; loading and denoising come on top
GLIMPSE_SECONDS_CPU = 15.0
# How long a glimpse samples a frame of the full render's size for, to time its samples
TIMED_SECONDS = 1.0
# The frames of a first look's clip
CLIP_LEAST, CLIP_MOST = 32, 96
# A good clip's long side at most, the smaller ones it falls to where too few frames would fit its time, and the most frames a second it plays
GOOD_SIDE, GOOD_SMALLER, GOOD_RATE = 960, (720, 640), 30.0
# A good clip's samples, and the most a fast machine gets
GOOD_SAMPLES, GOOD_SAMPLES_MOST = 4, 16
# The frames from one rendered to the next a good clip aims within, and the most it takes however slow the machine
GOOD_STEP, GOOD_STEP_MOST = 8, 16
# The most degrees a turn goes on between two rendered frames where they fit: a side coming into view, such as a label, is seen by one of them alone
GOOD_TURN = 9.0
# Roughly what making one frame between takes at `GOOD_SIDE`, in seconds, until the run has timed its own
BETWEEN_SECONDS = 0.15
# The longest a full render of a clip may be expected to take, in seconds, outside a job
HELD_SECONDS = 180.0
# From how many meshes that never move a clip renders them as one
MERGE_ABOVE = 300
# What a camera sees of the scene: the kinds of object with a surface or a volume of their own
SOLID = {"MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME", "CURVES", "POINTCLOUD"}
# The view settings a look is made of, in the order they are set: a look belongs to its view transform
VIEW_SETTINGS = ("view_transform", "look", "exposure", "gamma", "use_white_balance", "white_balance_temperature", "white_balance_tint")
FORMATS = {"png": ("PNG", "8", ".png"), "png16": ("PNG", "16", ".png"), "exr": ("OPEN_EXR", "32", ".exr")}
# What `health` calls heavy: an object's triangles, a picture's longer side in pixels, a file's samples
HEAVY_TRIANGLES, HEAVY_PIXELS, HEAVY_SAMPLES = 1_000_000, 4096, 1024
# The gray of the world a new file starts with
NEW_WORLD_GRAY = 0.0509
# How a status line of Cycles counts the samples done
SAMPLE_LINE = re.compile(r"Sample (\d+)/\d+")


class Refused(Exception):
    """What a tool will not do, as a sentence for whoever asked."""


class GpuWatch:
    """How hard the GPU worked while something rendered: the proof of where a render ran.

    The graphics driver is asked once a second for as long as the watch is on, and the highest answers are
    kept. A render that names a GPU and leaves `percent` at 0 ran somewhere else.
    """

    def __init__(self) -> None:
        self.peak = {"percent": 0, "mib": 0}
        self.done = threading.Event()
        threading.Thread(target=self.watch, daemon=True).start()

    def watch(self) -> None:
        """Ask until told to stop, or until the driver does not answer."""
        ask = ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"]
        while not self.done.wait(1.0):
            try:
                busy, memory = subprocess.run(ask, capture_output=True, text=True, timeout=5).stdout.split(",")[:2]
                self.peak = {"percent": max(self.peak["percent"], int(busy)), "mib": max(self.peak["mib"], int(memory))}
            except (OSError, ValueError, subprocess.TimeoutExpired):
                return


class Phases:
    """How the render underway is getting on, from the status lines Blender reports.

    Cycles reports `Sample 0/128` as its first sample starts and `Sample 28/128` as it goes, a batch of
    samples at a time, then `Sample 0/128` once more as the frame ends; what comes before the first is
    loading the scene and building what rays are traced against. EEVEE reports no such line, and its
    shots have no `before`.
    """

    def __init__(self) -> None:
        self.samples: list[tuple[float, int]] = []
        bpy.app.handlers.render_stats.append(self.note)

    def note(self, line: object, *_: object) -> None:
        """Keep the time of each line that counts samples, with its count."""
        counted = SAMPLE_LINE.search(line) if isinstance(line, str) else None
        if counted:
            self.samples.append((time.monotonic(), int(counted[1])))

    def shoot(self, scene: bpy.types.Scene, path: str) -> dict:
        """Render the scene as it stands into `path`, and say how long it took, and how long of that came before its first sample.

        Blender writes the picture under another name beside `path`, and it is moved onto `path` once whole:
        a render stopped while it writes leaves no half-written frame under a name a resumed one keeps.
        """
        self.samples = []
        folder, name = os.path.split(path)
        scene.render.filepath = writing = os.path.join(folder, "writing-" + name)
        began = time.monotonic()
        bpy.ops.render.render(write_still=True)
        os.replace(writing, path)
        before = round(self.samples[0][0] - began, 3) if self.samples else None
        return {"seconds": round(time.monotonic() - began, 3), "before": before}


def in_levels(count: int, coarsest: int = COARSEST) -> list[list[int]]:
    """The numbers below `count` in passes from coarse to fine: at most `coarsest` evenly spaced, then those halfway between, and on."""
    step = 1
    while len(range(0, count, step)) > coarsest:
        step *= 2
    levels, done = [], set()
    while step:
        levels.append([index for index in range(0, count, step) if index not in done])
        done.update(levels[-1])
        step //= 2
    return levels


def size_of(scene: bpy.types.Scene) -> list[int]:
    """The size a render of the scene comes out at, in pixels."""
    render = scene.render
    return [render.resolution_x * render.resolution_percentage // 100, render.resolution_y * render.resolution_percentage // 100]


def gpu(scene: bpy.types.Scene) -> str:
    """Have Cycles render on this machine's GPU where it has one, and name what it renders on."""
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = kind
            here = [device for device in preferences.get_devices_for_type(kind) if device.type == kind]
        except TypeError:  # this build of Cycles knows no such kind of device
            continue
        if here:
            for device in preferences.devices:
                device.use = device in here
            scene.cycles.device, scene.cycles.denoising_use_gpu = "GPU", True
            return f"{kind}: {here[0].name}"
    scene.cycles.device = "CPU"
    return "CPU"


def usable_threads() -> int | None:
    """The processors this machine's share allows, where that is fewer than the ones Blender would count and use.

    A container can see its host's processors while it may only use a few, and
    that many render threads cost memory and time for nothing.
    """
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        share = math.ceil(int(quota) / int(period))
    except (OSError, ValueError):
        return None
    return max(1, share) if share < len(os.sched_getaffinity(0)) else None


def fit(scene: bpy.types.Scene) -> str:
    """Give a scene with no camera one for this render, and light one that has none of its own (`light_kit`); what was brought, in sentences."""

    brought = []
    if scene.camera is None:
        cameras = [thing for thing in scene.objects if thing.type == "CAMERA"]
        if cameras:
            film_from(scene, cameras[0])
        else:
            circle, _ = turning(scene, {"orbit": True, "elevation": 22.0})
            circle(0.0)
            brought.append("The file has no camera, so this picture brought one fitted to everything.")
    brought.append(lend(scene, {}))
    return " ".join(filter(None, brought))


def lend(scene: bpy.types.Scene, asked: dict) -> str:
    """Light a file that has no light of its own for this render (`light_kit`), and say what was lent; nothing where it has light.

    Every render does it, so a file looks in a good or a full render as it did in its glimpse. An exposure
    that was asked for is kept.
    """
    import light_kit

    lent = light_kit.present(scene)
    if lent and asked.get("exposure") is None:
        light_kit.expose(scene)
    return lent


def still(thing: bpy.types.Object) -> bool:
    """Whether a mesh stands where it is through the whole animation and looks the same merged with others."""
    if thing.type != "MESH" or thing.hide_render or thing.modifiers or thing.constraints or thing.children or thing.instance_type != "NONE":
        return False
    if thing.particle_systems or thing.rigid_body is not None and thing.rigid_body.type == "ACTIVE":
        return False
    holder = thing
    while holder is not None:
        if holder.animation_data is not None or holder.constraints:
            return False
        holder = holder.parent
    mesh = thing.data
    if mesh.shape_keys is not None or mesh.animation_data is not None or mesh.has_custom_normals or mesh.color_attributes:
        return False
    # A texture, or anything read from an object's own coordinates or data, would move or be lost with the
    # merge, and what a node group reads is not looked into
    placed = {"ShaderNodeTexImage", "ShaderNodeTexCoord", "ShaderNodeObjectInfo", "ShaderNodeAttribute", "ShaderNodeUVMap", "ShaderNodeVertexColor", "ShaderNodeGroup"}
    return not any(
        node.bl_idname in placed or node.bl_idname.startswith("ShaderNodeTex")
        for slot in thing.material_slots if slot.material and slot.material.node_tree for node in slot.material.node_tree.nodes
    )


def merge_still(scene: bpy.types.Scene, above: int) -> int:
    """Join the meshes that never move into one, in memory, where there are more than `above`; how many were joined.

    Each object costs a draw and a sync of its own on every frame, so a scene of thousands of small ones
    renders a clip several times slower than the same faces in one mesh. The arrays are read and written
    in bulk: `bpy.ops.object.join` takes seconds where this takes a fraction of one.
    """
    # What another object aims at, follows, or focuses on has to stay what it is
    holders = [*scene.objects, *(bone for thing in scene.objects if thing.pose is not None for bone in thing.pose.bones)]
    aimed = {getattr(constraint, "target", None) for holder in holders for constraint in holder.constraints}
    aimed |= {thing.data.dof.focus_object for thing in scene.objects if thing.type == "CAMERA"}
    things = [thing for thing in rendered(scene) if still(thing) and thing not in aimed]
    if len(things) <= above:
        return 0
    bpy.context.view_layer.update()
    places, corners, starts, painted, smooth, materials = [], [], [], [], [], []
    vertex_count = loop_count = 0
    for thing in things:
        mesh, matrix = thing.data, np.array(thing.matrix_world, np.float32)
        place = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", place)
        places.append(place.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])
        corner = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", corner)
        start = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("loop_start", start)
        flat = np.empty(len(mesh.polygons), bool)
        mesh.polygons.foreach_get("use_smooth", flat)
        index = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("material_index", index)
        own = [slot.material for slot in thing.material_slots] or [None]
        for material in own:
            if material not in materials:
                materials.append(material)
        table = np.array([materials.index(material) for material in own], np.int32)
        corners.append(corner + vertex_count)
        starts.append(start + loop_count)
        painted.append(table[np.clip(index, 0, len(own) - 1)])
        smooth.append(flat)
        vertex_count += len(mesh.vertices)
        loop_count += len(mesh.loops)
    merged = bpy.data.meshes.new("Moody merged")
    merged.vertices.add(vertex_count)
    merged.loops.add(loop_count)
    merged.polygons.add(sum(map(len, starts)))
    merged.vertices.foreach_set("co", np.concatenate(places).ravel())
    merged.loops.foreach_set("vertex_index", np.concatenate(corners))
    merged.polygons.foreach_set("loop_start", np.concatenate(starts))
    for material in materials:
        merged.materials.append(material)
    merged.polygons.foreach_set("material_index", np.concatenate(painted))
    merged.polygons.foreach_set("use_smooth", np.concatenate(smooth))
    merged.update(calc_edges=True)
    bpy.data.batch_remove(things)
    scene.collection.objects.link(bpy.data.objects.new("Moody merged", merged))
    return len(things)


def clip_frames(scene: bpy.types.Scene, budget: float, phases: Phases, folder: str) -> tuple[list[int], float]:
    """The frames a first look's clip renders, evenly spaced over the scene's range, and the rate it plays at.

    Two frames are timed (the first builds what rays are traced against), and as many are taken as fit
    the budget, `CLIP_LEAST` to `CLIP_MOST`. The rate is the one at which the frames taken last as long as
    the range does, so the clip is the length of the real one.
    """
    first, last = scene.frame_start, scene.frame_end
    began, taken = time.monotonic(), 0.0
    for frame in (first, (first + last) // 2):
        scene.frame_set(frame)
        taken = phases.shoot(scene, os.path.join(folder, "probe.png"))["seconds"]
    os.remove(os.path.join(folder, "probe.png"))
    length = last - first + 1
    count = min(length, max(CLIP_LEAST, min(CLIP_MOST, int((budget - (time.monotonic() - began)) / max(taken, 0.05)))))
    frames = sorted({round(first + (last - first) * step / max(1, count - 1)) for step in range(count)})
    return frames, len(frames) * scene.render.fps / scene.render.fps_base / length


def see_through(material: bpy.types.Material | None) -> bool:
    """Whether a material lets light through its surface, as glass does."""
    if material is None or material.node_tree is None:
        return False
    for node in material.node_tree.nodes:
        if node.bl_idname in ("ShaderNodeBsdfGlass", "ShaderNodeBsdfRefraction"):
            return True
        if node.bl_idname == "ShaderNodeBsdfPrincipled" and node.inputs["Transmission Weight"].default_value >= 0.5:
            return True
    return False


def film_from(scene: bpy.types.Scene, camera: bpy.types.Object) -> None:
    """Render from `camera`, whatever cameras the file's markers name.

    A marker that names a camera makes it the scene's at every frame change and at every render, so one set
    by hand lasts until the next of either and nothing says so. The markers let go of theirs, in memory.
    """
    for marker in scene.timeline_markers:
        marker.camera = None
    scene.camera = camera


def prepare(scene: bpy.types.Scene, asked: dict) -> dict:
    """Set the scene up for one run, in memory, and report what it renders with and what the full render would.

    Raises:
        Refused: where a camera, a collection, or a view transform that was named is not in the file.
    """
    render = scene.render
    render.engine = asked.get("engine") or "CYCLES"
    if asked.get("camera"):
        camera = scene.objects.get(asked["camera"])
        if camera is None or camera.type != "CAMERA":
            names = sorted(thing.name for thing in scene.objects if thing.type == "CAMERA")
            raise Refused(f"No camera is named {asked['camera']!r}. The file's cameras: {', '.join(names) or 'none'}.")
        film_from(scene, camera)
    final, good = bool(asked.get("final")), bool(asked.get("good"))
    full, percentage, denoiser = size_of(scene), render.resolution_percentage, None
    if not final:
        side = GOOD_SIDE if good else asked["side"]
        render.resolution_percentage = max(1, round(render.resolution_percentage * min(1.0, side / max(full))))
    if render.engine == "CYCLES":
        most = asked.get("samples") or min(scene.cycles.samples, FINAL_SAMPLES)
        scene.cycles.samples = most if final else asked.get("samples") or GOOD_SAMPLES if good else min(most, GLIMPSE_SAMPLES)
        denoiser = scene.cycles.denoiser if scene.cycles.use_denoising else None
        if not final:
            scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
        device, samples = gpu(scene), scene.cycles.samples
        if not final and not good and device == "CPU":
            scene.cycles.time_limit = GLIMPSE_SECONDS_CPU
        if asked.get("clip_budget") or good:
            scene.cycles.denoising_quality, scene.cycles.denoising_prefilter = "FAST", "FAST"
        if good:
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        threads = usable_threads()
        if threads:
            render.threads_mode, render.threads = "FIXED", threads
    elif render.engine == "BLENDER_WORKBENCH":
        scene.display.shading.color_type, scene.display.shading.light = "MATERIAL", "STUDIO"
        most = samples = 8
        device = "WORKBENCH"
    else:
        most = asked.get("samples") or scene.eevee.taa_render_samples
        scene.eevee.taa_render_samples = samples = most if final else min(most, GLIMPSE_SAMPLES)
        device = "EEVEE"
    render.use_persistent_data = True

    image = render.image_settings
    if hasattr(image, "media_type"):  # a file set up to write a movie has to be told it writes pictures first
        image.media_type = "IMAGE"
    image.file_format, image.color_depth, extension = FORMATS[asked.get("image_format") or "png"]
    if image.file_format == "OPEN_EXR":
        image.color_depth, image.exr_codec = ("32", "ZIP") if final else ("16", "ZIP")

    if asked.get("exposure") is not None:
        scene.view_settings.exposure = asked["exposure"]
    if asked.get("view"):
        try:
            scene.view_settings.view_transform = asked["view"]
        except TypeError as error:
            raise Refused(f"This Blender has no view transform named {asked['view']!r}: {error}") from error
    if asked.get("sun_elevation") is not None:
        sky = next((node for node in scene.world.node_tree.nodes if node.bl_idname == "ShaderNodeTexSky"), None) if scene.world else None
        if sky is None:
            raise Refused("The file's world has no Sky Texture whose sun could be moved.")
        sky.sun_elevation = math.radians(asked["sun_elevation"])
    for name in asked.get("show") or []:
        if name not in bpy.data.collections:
            raise Refused(f"No collection is named {name!r}.")
        bpy.data.collections[name].hide_render = False
    hidden = tuple(asked.get("hide") or [])
    for thing in scene.objects:
        if hidden and thing.name.startswith(hidden):
            thing.hide_render = True
    if asked.get("clay"):
        clay = bpy.data.materials.new("Moody clay")
        surface = next(node for node in clay.node_tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled")
        surface.inputs["Base Color"].default_value, surface.inputs["Roughness"].default_value = (0.8, 0.8, 0.8, 1.0), 0.9
        for layer in scene.view_layers:
            layer.material_override = clay
        for thing in scene.objects:
            slots = [slot.material for slot in thing.material_slots]
            if thing.name.startswith("Glass") or (slots and all(see_through(material) for material in slots)):
                thing.hide_render = True
    return {
        "engine": render.engine, "device": device, "samples": samples, "size": size_of(scene), "extension": extension,
        "full": {"size": full, "samples": most, "denoiser": denoiser}, "percentage": percentage,
    }


def timed_frame(scene: bpy.types.Scene, phases: Phases, used: dict) -> dict:
    """A frame of the full render cut short, timed: its size, its denoiser, its file, and `TIMED_SECONDS` of its samples.

    Returns the frame's `seconds` and how many of them came `before` its first sample, the `samples` it
    took, and `sample_seconds`, what each took after the first, or the first where it had time for no
    more; only the first two where Blender counted no samples. Cycles takes one sample however short
    the limit, so a frame whose single sample outlasts it is still timed, by that sample. The scene is
    left as the full render's, so this is the last thing a glimpse does, and the file it writes is not
    kept.
    """
    full, cycles = used["full"], scene.cycles
    scene.render.resolution_percentage = used["percentage"]
    cycles.samples, cycles.time_limit, cycles.use_denoising = full["samples"], TIMED_SECONDS, bool(full["denoiser"])
    if full["denoiser"]:
        cycles.denoiser = full["denoiser"]
    with tempfile.TemporaryDirectory() as folder:
        timed = phases.shoot(scene, os.path.join(folder, "timed" + used["extension"]))
    counted = [(when, count) for when, count in phases.samples if count]
    if counted:
        began, (first, one), (last, most) = phases.samples[0][0], counted[0], counted[-1]
        timed["samples"] = most
        timed["sample_seconds"] = (last - first) / (most - one) if most > one else (first - began) / one
    return timed


def rendered(scene: bpy.types.Scene) -> list[bpy.types.Object]:
    """The scene's objects that a render shows: not hidden from renders themselves, in a collection that is neither left out of the view layer nor hidden from them."""
    layers, shown = [bpy.context.view_layer.layer_collection], set()
    while layers:
        layer = layers.pop()
        if not (layer.exclude or layer.collection.hide_render):
            shown.update(thing for thing in layer.collection.objects if not thing.hide_render)
            layers += layer.children
    return [thing for thing in scene.objects if thing in shown]


def named(scene: bpy.types.Scene, names: list[str]) -> list[bpy.types.Object]:
    """The objects that were named, each with its children, or every object of a named collection; all of the scene's for no name. Only those a render shows something of (`filmed`).

    Raises:
        Refused: where a name is neither an object nor a collection, or nothing named has a surface.
    """
    found: list[bpy.types.Object] = []
    for name in names:
        if scene.objects.get(name) is not None:
            found += [scene.objects[name], *scene.objects[name].children_recursive]
        elif name in bpy.data.collections:
            found += list(bpy.data.collections[name].all_objects)
        else:
            raise Refused(f"Nothing in the file is named {name!r}: name an object or a collection.")
    shown = rendered(scene)
    # The floor lent to an unlit file is a backdrop, not something to circle
    solid = [thing for thing in (dict.fromkeys(found) if names else shown) if filmed(thing) and thing in shown and thing.name != "Moody floor"]
    if not solid:
        raise Refused("There is nothing to film: no object with a surface was named, or none is left to render.")
    return solid


def instanced(thing: bpy.types.Object) -> list[bpy.types.Object]:
    """The objects of the collection an object stands in the scene for (an empty that instances one); none for any other object."""
    collection = thing.instance_collection if thing.instance_type == "COLLECTION" else None
    return [inner for inner in collection.all_objects if not inner.hide_render] if collection is not None else []


def filmed(thing: bpy.types.Object) -> bool:
    """Whether a camera sees something of an object: a surface or a volume of its own, or one in the collection it instances."""
    return thing.type in SOLID or any(filmed(inner) for inner in instanced(thing))


def corners_of(thing: bpy.types.Object) -> list[Vector]:
    """The corners of an object's bounding box, in the world; for an instance of a collection, those of what it holds, where the instance puts them."""
    if thing.type in SOLID:
        return [thing.matrix_world @ Vector(corner) for corner in thing.bound_box]
    inside = instanced(thing)
    if not inside:
        return []
    placed = thing.matrix_world @ Matrix.Translation(-thing.instance_collection.instance_offset)
    return [placed @ corner for inner in inside for corner in corners_of(inner)]


def sphere_around(things: list[bpy.types.Object]) -> tuple[Vector, float]:
    """The middle of the objects' bounding boxes and the radius that reaches their farthest corner."""
    corners = [corner for thing in things for corner in corners_of(thing)]
    low = Vector(min(corner[axis] for corner in corners) for axis in range(3))
    high = Vector(max(corner[axis] for corner in corners) for axis in range(3))
    center = (low + high) / 2
    return center, max((corner - center).length for corner in corners)


def turning(scene: bpy.types.Scene, asked: dict) -> tuple[Callable[[float], None], dict]:
    """Set up a turn of the scene and return what poses it at a share of the turn, with what it was fitted to.

    A turntable stands the named objects on a pivot at the middle of their bounds and turns the pivot, in
    front of the file's own camera and lights: an object keeps its place and its own animation, since only
    the matrix that ties it to its parent is changed. An orbit brings a camera instead and circles what was
    named, or everything, at a distance that fits its bounding sphere in the frame's narrower side.

    Raises:
        Refused: where a turntable has no camera to film from, or `named` refuses.
    """
    things = named(scene, asked.get("target") or [])
    bpy.context.view_layer.update()
    if asked.get("count") and not asked.get("target"):
        things = [thing for thing in things if thing.dimensions.z > 0.01 * max(thing.dimensions.x, thing.dimensions.y)] or things
    center, radius = sphere_around(things)
    fitted = {"fitted_to": [thing.name for thing in things[:8]], "center": [round(value, 3) for value in center], "radius": round(radius, 3)}
    if not asked.get("orbit"):
        if scene.camera is None:
            raise Refused("A turntable is filmed from the file's camera, and the file has none: add one, or use orbit, which brings its own.")
        pivot = bpy.data.objects.new("Moody turntable", None)
        scene.collection.objects.link(pivot)
        pivot.location = center
        stand = Matrix.Translation(center).inverted()
        for thing in things:
            if thing.parent in things:
                continue
            world = thing.matrix_world.copy()
            thing.parent = pivot
            thing.matrix_parent_inverse = stand @ world @ thing.matrix_basis.inverted()

        def turn(share: float) -> None:
            pivot.rotation_euler = (0.0, 0.0, 2 * math.pi * share)
            bpy.context.view_layer.update()

        return turn, fitted

    camera = bpy.data.objects.new("Moody orbit", bpy.data.cameras.new("Moody orbit"))
    scene.collection.objects.link(camera)
    film_from(scene, camera)
    width, height = size_of(scene)
    wide = 2 * math.atan(camera.data.sensor_width / 2 / camera.data.lens)
    narrow = 2 * math.atan(math.tan(wide / 2) * min(width, height) / max(width, height))
    # A few close looks frame by the wider side: the subject is inspected, and a sphere round it wastes most of the picture
    distance = radius / math.sin(wide / 2) * 1.08 if asked.get("count") else radius / math.sin(narrow / 2) * 1.08
    camera.data.clip_start, camera.data.clip_end = max(0.001, (distance - radius) / 10), (distance + radius) * 10
    elevation = math.radians(asked.get("elevation", 15.0))

    def circle(share: float) -> None:
        bearing = 2 * math.pi * share - math.pi / 4
        offset = Vector((math.sin(bearing) * math.cos(elevation), -math.cos(bearing) * math.cos(elevation), math.sin(elevation)))
        camera.location = center + offset * distance
        camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()

    return circle, {**fitted, "camera_distance": round(distance, 3)}


def simulated(scene: bpy.types.Scene) -> int | None:
    """The frame the earliest simulation that is not baked starts on, or `None` where the scene has none.

    Counted are the rigid body world, cloth, soft bodies, particles, fluid domains, and Geometry Nodes
    simulation zones. A zone does not say whether it is baked, so it always counts: stepping through a
    baked one only reads it. Neither does a fluid domain that keeps its cache as it plays (`REPLAY`):
    baked, it holds its first frame alone and calls itself baked.
    """
    starts = []
    world = scene.rigidbody_world
    if world is not None and world.enabled and world.collection is not None and world.collection.objects and not world.point_cache.is_baked:
        starts.append(world.point_cache.frame_start)
    for thing in scene.objects:
        for modifier in thing.modifiers:
            if modifier.type in ("CLOTH", "SOFT_BODY") and not modifier.point_cache.is_baked:
                starts.append(modifier.point_cache.frame_start)
            elif modifier.type == "FLUID" and modifier.fluid_type == "DOMAIN":
                domain = modifier.domain_settings
                if domain.cache_type == "REPLAY" or not domain.has_cache_baked_data:
                    starts.append(domain.cache_frame_start)
            elif modifier.type == "NODES" and any(bake.node is not None and bake.node.bl_idname == "GeometryNodeSimulationOutput" for bake in modifier.bakes):
                starts.append(scene.frame_start)
        starts.extend(system.point_cache.frame_start for system in thing.particle_systems if system.settings.type == "EMITTER" and not system.point_cache.is_baked)
    return min(starts) if starts else None


def settle(scene: bpy.types.Scene, last: int) -> dict:
    """Step a simulation that is not baked from its start to frame `last`; what was stepped, or nothing where there is none.

    Setting a frame far from the one before does not run a simulation forward: rigid bodies stay where they
    started, cloth falls through what should catch it, a simulation zone advances one step, and no error
    says so. Set one after another from the start, every frame is simulated and kept in memory, and frames
    can then be set in any order, which is what lets a glimpse render them coarse to fine.
    """
    first = simulated(scene)
    if first is None or last <= first:
        return {}
    began = time.monotonic()
    for frame in range(first, last + 1):
        scene.frame_set(frame)
    return {"simulation": {"stepped_from": first, "to": last, "seconds": round(time.monotonic() - began, 1)}}


def heard(scene: bpy.types.Scene, first: int, last: int, folder: str) -> dict:
    """The scene's sound over frames `first` to `last`, mixed into a file for the clip to carry; nothing where it has none."""
    editor = scene.sequence_editor
    if editor is None or not any(strip.type == "SOUND" and not strip.mute for strip in editor.strips_all):
        return {}
    scene.frame_start, scene.frame_end = first, last
    path = os.path.join(folder, "sound.wav")
    bpy.ops.sound.mixdown(filepath=path, check_existing=False, container="WAV", codec="PCM", format="S16", mixrate=48000)
    return {"sound": path}


def bends(scene: bpy.types.Scene, shots: list) -> str:
    """Why the frames between two rendered ones cannot be made from them, or nothing where they can.

    A point moved with its object tells where a pixel goes while objects move whole. It tells nothing of a
    surface that changes shape, of particles and smoke, of instances that move on their own, or through a
    panoramic lens. Shape is asked of the meshes themselves: everything with a modifier, shape keys, or
    animated data is evaluated at a few instants of the clip and its vertices compared. A material that
    reads an object's index is left alone too, since that number is what marks the objects here.
    """
    things = rendered(scene)
    if any(thing.particle_systems or any(modifier.type == "FLUID" for modifier in thing.modifiers) for thing in things):
        return "particles or smoke"
    if scene.camera.data.type not in ("PERSP", "ORTHO"):
        return "a panoramic camera"
    trees = [material.node_tree for material in bpy.data.materials if material.node_tree] + list(bpy.data.node_groups)
    if any(node.bl_idname == "ShaderNodeObjectInfo" and node.outputs["Object Index"].is_linked for tree in trees for node in tree.nodes):
        return "a material that reads object indices"
    shaped = [
        thing for thing in things
        if thing.type in SOLID - {"VOLUME", "CURVES", "POINTCLOUD"} and (thing.modifiers or getattr(thing.data, "shape_keys", None) or thing.data.animation_data)
    ]
    first = None
    for number in sorted({round((len(shots) - 1) * step / 4) for step in range(5)}):
        shots[number][2]()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        forms = []
        for thing in shaped:
            evaluated = thing.evaluated_get(depsgraph)
            mesh = evaluated.to_mesh()
            vertices = np.empty(0 if mesh is None else len(mesh.vertices) * 3, np.float32)
            if mesh is not None:
                mesh.vertices.foreach_get("co", vertices)
                evaluated.to_mesh_clear()
            forms.append(vertices)
        forms.append(np.array([instance.matrix_world for instance in depsgraph.object_instances if instance.is_instance], np.float32))
        if first is None:
            first = forms
        elif any(now.shape != then.shape or not np.allclose(now, then, atol=1e-5) for now, then in zip(forms, first)):
            return "something in it changes shape"
    return ""


class Instant(NamedTuple):
    """The scene as one output frame of a good clip has it: its camera, and where each numbered object is."""

    camera: str
    view: np.ndarray
    eye: np.ndarray
    places: np.ndarray
    hidden: frozenset[int]


def passes_of(scene: bpy.types.Scene, path: str) -> dict[str, np.ndarray]:
    """The depth, point, and object index of the render just made, by way of a multilayer OpenEXR at `path`.

    A pass the file's setup did not keep is missing from what is returned.
    """
    image = scene.render.image_settings
    image.media_type = "MULTI_LAYER_IMAGE"
    image.file_format, image.color_depth, image.exr_codec = "OPEN_EXR_MULTILAYER", "32", "NONE"
    bpy.data.images["Render Result"].save_render(path, scene=scene)
    image.media_type = "IMAGE"
    image.file_format, image.color_depth = "PNG", "8"
    source, found, part = oiio.ImageInput.open(path), {}, 0
    while source.seek_subimage(part, 0):
        spec = source.spec()
        name = spec.channelnames[0].split(".")[-2]
        if name in ("Depth", "Position", "Object Index"):
            found[name] = source.read_image(part, 0, 0, spec.nchannels, "float")
        part += 1
    source.close()
    os.remove(path)
    return found


def read_picture(path: str) -> np.ndarray:
    """A picture's colors, as 8-bit RGB."""
    source = oiio.ImageInput.open(path)
    pixels = source.read_image(0, 0, 0, 3, "uint8")
    source.close()
    return pixels


def write_picture(path: str, pixels: np.ndarray) -> None:
    """Write 8-bit RGB as a PNG, lightly compressed: it is read once, by the encoder."""
    spec = oiio.ImageSpec(pixels.shape[1], pixels.shape[0], 3, "uint8")
    spec.attribute("png:compressionLevel", 1)
    target = oiio.ImageOutput.create(path)
    target.open(path, spec)
    target.write_image(pixels)
    target.close()


def backdrop(scene: bpy.types.Scene, folder: str) -> between.Sky | None:
    """The world alone in every direction, rendered once through the file's own color management (`between.Sky`).

    It is a copy of the scene with nothing in it but a panoramic camera, which only Cycles has. `None`
    where the camera sees no world (a transparent film, a world hidden from it) or the world moves.
    """
    world = scene.world
    if scene.render.film_transparent or world is None or not world.cycles_visibility.camera:
        return None
    if world.animation_data or (world.node_tree and world.node_tree.animation_data):
        return None
    alone = scene.copy()
    camera = bpy.data.cameras.new("Moody sky")
    eye = bpy.data.objects.new("Moody sky", camera)
    path = os.path.join(folder, "sky.png")
    try:
        alone.animation_data_clear()
        alone.timeline_markers.clear()
        for thing in list(alone.collection.objects):
            alone.collection.objects.unlink(thing)
        for child in list(alone.collection.children):
            alone.collection.children.unlink(child)
        alone.collection.objects.link(eye)
        camera.type, camera.panorama_type = "PANO", "EQUIRECTANGULAR"
        eye.rotation_euler = (math.pi / 2, 0, 0)
        alone.camera = eye
        render = alone.render
        render.engine, render.filepath, render.use_border, render.use_motion_blur = "CYCLES", path, False, False
        render.resolution_x, render.resolution_y, render.resolution_percentage = 4096, 2048, 100
        render.image_settings.file_format, render.image_settings.color_mode = "PNG", "RGB"
        alone.cycles.samples, alone.cycles.use_denoising, alone.cycles.time_limit = 1, False, 0
        bpy.ops.render.render(write_still=True, scene=alone.name)
        picture = between.Sky(read_picture(path))
        os.remove(path)
        return picture
    finally:
        bpy.data.scenes.remove(alone)
        bpy.data.objects.remove(eye)
        bpy.data.cameras.remove(camera)


def smoothed(scene: bpy.types.Scene, shots: list, asked: dict, folder: str, phases: Phases, used: dict) -> dict:
    """Render a good clip: every output frame of its length into `folder`, some rendered and the rest made between them.

    The first and the last frame are rendered and timed. Where too few frames would fit the budget at
    `GOOD_SIDE`, the picture shrinks (`GOOD_SMALLER`); where the machine is fast, it takes more samples.
    Frames are then rendered in order, the step to the next one chosen from what the last cost and what is
    left, so a machine that slows down takes longer steps and is not cut off, and each span between two is
    filled as soon as both are there. A cut to another camera gets a rendered frame, and the frames before
    it are made from the one side alone. Where `bends` says the frames between cannot be made, more frames
    are rendered at the same cost and each is held in place of its neighbors.

    Returns what the report says of it: `rendered`, `filled`, `samples`, `size`, and why nothing was made
    between (`held`).
    """
    began, budget, length = time.monotonic(), asked["budget"], len(shots)
    why = bends(scene, shots)
    if asked["kind"] != "turn":
        merge_still(scene, MERGE_ABOVE)
    things = rendered(scene)
    if not why:
        layer = bpy.context.view_layer
        layer.use_pass_z = layer.use_pass_position = layer.use_pass_object_index = True
        for number, thing in enumerate(things, 1):
            thing.pass_index = number
    instants: dict[int, Instant] = {}
    width, height = 0, 0
    sky = None if why else backdrop(scene, folder)

    def instant(number: int) -> Instant:
        if number not in instants:
            shots[number][2]()
            camera = scene.camera
            depsgraph = bpy.context.evaluated_depsgraph_get()
            lens = camera.calc_matrix_camera(depsgraph, x=width, y=height, scale_x=scene.render.pixel_aspect_x, scale_y=scene.render.pixel_aspect_y)
            places = np.array([Matrix.Identity(4)] + [thing.matrix_world for thing in things], np.float64)
            hidden = frozenset(number for number, thing in enumerate(things, 1) if thing.hide_render)
            instants[number] = Instant(camera.name, np.array(lens @ camera.matrix_world.normalized().inverted()), np.array(camera.matrix_world.translation), places, hidden)
        return instants[number]

    def path_of(number: int) -> str:
        return os.path.join(folder, f"frame_{number + 1:04d}.png")

    def shoot(number: int) -> tuple[between.Key | None, np.ndarray | None]:
        """Render output frame `number`; the frame ready to be thrown onto others, with the places it saw."""
        nonlocal why
        shots[number][2]()
        phases.shoot(scene, path_of(number))
        if why:
            return None, None
        found = passes_of(scene, os.path.join(folder, "passes.exr"))
        here = instant(number)
        if len(found) < 3 or found["Depth"].shape[:2] != (height, width):
            why = "the file's setup keeps no depth of its frames"
            return None, None
        ids = np.rint(found["Object Index"][..., 0]).astype(np.int32)
        ids[ids > len(things)] = 0
        return between.Key(read_picture(path_of(number)), found["Depth"][..., 0], found["Position"], ids, here.view, here.eye), np.linalg.inv(here.places)

    def posed(places_then: np.ndarray, at: Instant) -> between.Pose:
        moves = at.places @ places_then
        moves[0] = np.eye(4)
        moved = None if np.allclose(moves, np.eye(4), atol=1e-6) else moves.astype(np.float32)
        return between.Pose(at.view, moved, tuple(at.hidden))

    full, percentage = max(used["full"]["size"]), used["percentage"]
    cycles = scene.cycles if used["engine"] == "CYCLES" else None
    side, samples = min(GOOD_SIDE, full), used["samples"]

    def probe() -> tuple[tuple, tuple, float]:
        """Render the first and the last frame at the size and samples now set, and time the second."""
        nonlocal width, height
        scene.render.resolution_percentage = max(1, round(percentage * side / full))
        if cycles:
            cycles.samples = samples
        width, height = size_of(scene)
        instants.clear()
        first = shoot(0)
        start = time.monotonic()
        last = shoot(length - 1) if length > 1 else first
        return first, last, time.monotonic() - start

    def affordable(cost: float, filling: float) -> float:
        """How many frames can still be rendered at `cost` each, the rest of the clip made between them."""
        left = budget - (time.monotonic() - began)
        return max(0.0, (left - length * filling) / max(cost - filling, 0.05))

    def wanted() -> float:
        if why:
            return length / 2
        return max(length / GOOD_STEP, 360 / GOOD_TURN if asked["kind"] == "turn" else 0.0)

    first, last, cost = probe()
    guess = 0.0 if why else BETWEEN_SECONDS * (side / GOOD_SIDE) ** 2
    for smaller in GOOD_SMALLER:
        if smaller >= side or affordable(cost, guess) >= wanted():
            break
        side = smaller
        first, last, cost = probe()
        guess = 0.0 if why else BETWEEN_SECONDS * (side / GOOD_SIDE) ** 2
    while cycles and not asked.get("samples") and samples < GOOD_SAMPLES_MOST and affordable(cost * 1.7, guess) >= length / 2:
        samples *= 2
        first, last, cost = probe()

    def make(path: str, task: tuple) -> None:
        write_picture(path, between.between(*task))

    keys, filling, spent_filling, filled = 2 if length > 1 else 1, guess, 0.0, 0
    number, here = 0, first
    with ThreadPoolExecutor(max_workers=usable_threads() or min(4, os.cpu_count() or 1)) as pool:
        while number < length - 1:
            ahead = length - 1 - number
            more = max(0.0, budget - (time.monotonic() - began) - filling * ahead) / max(cost - filling, 0.05)
            step = max(1, min(GOOD_STEP_MOST, math.ceil(ahead / (more + 1))))
            after = min(length - 1, number + step)
            cut = next((at for at in range(number + 1, after + 1) if instant(at).camera != instant(number).camera), None)
            after = cut or after
            start = time.monotonic()
            there = last if after == length - 1 else shoot(after)
            if after != length - 1:
                cost, keys = (cost + time.monotonic() - start) / 2, keys + 1
            print(f"FRAME {keys} rendered, {after + 1} of {length} reached", flush=True)
            start = time.monotonic()
            jobs = []
            for at in range(number + 1, after):
                share = (at - number) / (after - number)
                # A frame whose own passes are lacking holds the nearer of the two rendered ones
                if why or here[0] is None or there[0] is None:
                    shutil.copyfile(path_of(number if share < 0.5 and not cut or cut else after), path_of(at))
                    continue
                now = instant(at)
                other = None if cut else there[0]
                task = (here[0], other, posed(here[1], now), None if cut else posed(there[1], now), share, sky, now.view)
                jobs.append(pool.submit(make, path_of(at), task))
            for job in jobs:
                job.result()
            if jobs:
                spent_filling += time.monotonic() - start
                filled += len(jobs)
                filling = spent_filling / filled
            number, here = after, there
    held = {"held": why} if why and length > keys else {}
    return {"rendered": keys, "filled": length - keys, "samples": samples, "size": size_of(scene), **held}


def render(asked: dict) -> dict:
    """Render the shots that were asked for into `folder` and report each with its time.

    `kind` says what the shots are: `frames` (the frames listed, those of a `range` whose missing end is the
    scene's own, `spread` frames evenly spaced over the scene's range, or the frame the file was saved on),
    `cameras` (one picture from every camera), or `turn` (a turntable or an orbit of `seconds`, `turning`). With a
    `budget` in seconds they are rendered in passes from coarse to fine, and a pass that would not fit is
    not started. With `resume`, a shot whose file is already there is not rendered again. With `good`,
    the shots are every output frame of the clip and `smoothed` renders them. With `whole`, the cameras
    are widened before anything is rendered until the subject stays in on every shot. With `held`, the
    command that would run this as a job, a clip expected to outlast `HELD_SECONDS` is refused after its
    first frame.

    Raises:
        Refused: where the file has no camera to render from, `prepare` or `turning` refuses, or a full
            clip is too long to wait for.
    """
    scene = bpy.context.scene
    used = prepare(scene, asked)
    folder, extension = asked["folder"], used["extension"]
    fitted = fit(scene) if asked.get("fit") else lend(scene, asked)
    os.makedirs(folder, exist_ok=True)
    shots: list[tuple[str, object, Callable[[], None]]] = []
    extra: dict = {"fitted": fitted} if fitted else {}
    began, last = time.monotonic(), scene.frame_current
    phases, taken, played = Phases(), {}, None
    good, turned = bool(asked.get("good")), asked["kind"] == "turn"
    subject = None
    if asked["kind"] != "cameras" and not asked.get("clip_budget") and not turned:
        subject = framing.Subject([thing for thing in rendered(scene) if filmed(thing)], still, corners_of)
    if asked.get("clip_budget"):
        if scene.camera is None:
            raise Refused("The file has no camera to render from: add one and save, or use orbit, which brings its own.")
        extra.update(settle(scene, scene.frame_end))
        subject = framing.Subject([thing for thing in rendered(scene) if filmed(thing)], still, corners_of)
        merge_still(scene, MERGE_ABOVE)
        frames, played = clip_frames(scene, asked["clip_budget"], phases, folder)
        shots = [(f"frame_{frame:04d}", frame, lambda frame=frame: scene.frame_set(frame)) for frame in frames]
        last = scene.frame_current
    elif asked["kind"] == "cameras":
        cameras = sorted((thing for thing in scene.objects if thing.type == "CAMERA"), key=lambda thing: thing.name)
        shots = [(f"{number}-{slug(camera.name)}", camera.name, lambda camera=camera: film_from(scene, camera)) for number, camera in enumerate(cameras, 1)]
    elif asked["kind"] == "turn":
        turn_to, extra = turning(scene, asked)
        subject = framing.Subject([thing for thing in rendered(scene) if filmed(thing)], lambda thing: False, corners_of)
        count = asked.get("count") or max(2, round(asked["seconds"] * scene.render.fps / scene.render.fps_base))
        shots = [(f"frame_{step + 1:04d}", step + 1, lambda step=step: turn_to(step / count)) for step in range(count)]
    else:
        first, last = scene.frame_start, scene.frame_end
        if asked.get("range"):
            first, last = (given if given is not None else own for given, own in zip(asked["range"], (first, last)))
            if first > last:
                raise Refused(f"A clip from frame {first} to frame {last} has no frames: its first frame comes before its last.")
            every = math.ceil(scene.render.fps / scene.render.fps_base / GOOD_RATE - 0.01) if good else 1
            frames = list(range(first, last + 1, every))
        elif asked.get("spread"):
            most = max(1, asked["spread"] - 1)
            frames = sorted({round(first + (last - first) * step / most) for step in range(asked["spread"])})
        else:
            frames = asked.get("frames") or [scene.frame_current]
        shots = [(f"frame_{frame:04d}", frame, lambda frame=frame: scene.frame_set(frame)) for frame in frames]
        last = max(frames)
    if scene.camera is None and asked["kind"] != "cameras" or not shots:
        raise Refused("The file has no camera to render from: add one and save, or use orbit, which brings its own.")
    extra.update(settle(scene, last))

    cuts: dict[int, dict] = {}
    if asked.get("whole") and subject is not None:
        cameras = []
        for index, (_, _, pose) in enumerate(shots):
            pose()
            cuts[index] = framing.outside(scene, subject)
            cameras.append(scene.camera)
        factor = framing.widening(cuts.values())
        if factor > 1:
            extra["widened"] = framing.widen(cameras, factor)
        cuts.clear()

    watch = GpuWatch() if used["device"].startswith(("OPTIX", "CUDA")) else None
    budget = None if good else asked.get("budget")
    if good:
        extra.update(smoothed(scene, shots, asked, folder, phases, used))
        used = {**used, "samples": extra.pop("samples"), "size": extra.pop("size")}
        for index, (_, label, pose) in enumerate(shots):
            pose()
            cuts[index] = framing.outside(scene, subject)
            taken[index] = {"label": label, "camera": scene.camera.name}
        if asked.get("range"):
            extra.update(heard(scene, first, last, folder))
    for level in [] if good else in_levels(len(shots)) if budget else [list(range(len(shots)))]:
        if taken:
            typical = sorted(shot["seconds"] for shot in taken.values())[len(taken) // 2]
            if time.monotonic() - began + typical * len(level) > budget:
                break
        for index in level:
            stem, label, pose = shots[index]
            path = os.path.join(folder, stem + extension)
            if asked.get("resume") and os.path.exists(path) and os.path.getsize(path) > 0:
                continue
            pose()
            if subject is not None:
                cuts[index] = framing.outside(scene, subject)
            shot = phases.shoot(scene, path)
            taken[index] = {"label": label, "file": path, "camera": scene.camera.name, **shot}
            print(f"FRAME {len(taken)} of {len(shots)} rendered, {taken[index]['seconds']:.1f} s", flush=True)
            if asked.get("held"):
                hold(asked["held"], shots, index, folder, extension, shot, time.monotonic() - began)
    done = sorted(taken)
    if asked.get("range") and not good and (not budget or len(taken) == len(shots)):
        extra.update(heard(scene, first, last, folder))
    if taken and used["engine"] == "CYCLES" and not good and not asked.get("final") and asked["kind"] != "cameras" and not asked.get("spread") and asked.get("timed", True):
        extra["timed"] = timed_frame(scene, phases, used)
    if watch is not None:
        watch.done.set()
        extra["gpu_peak"] = watch.peak
    if used["engine"] == "BLENDER_EEVEE" and taken:  # what drew it is known only once it has drawn
        import gpu as drawing

        used["device"] = f"{drawing.platform.backend_type_get()}: {drawing.platform.renderer_get()}"
    if played:
        extra["clip_fps"] = played
    cut_off = framing.sentence(cuts.values(), subject.names) if cuts else ""
    if cut_off:
        extra["cut_off"] = cut_off
    fps = scene.render.fps / scene.render.fps_base
    if good and asked.get("range") and len(shots) > 1:
        fps /= shots[1][1] - shots[0][1]
    return {
        **used, **extra, "camera": ", ".join(dict.fromkeys(taken[index]["camera"] for index in done)) or scene.camera.name,
        "fps": fps, "shots": [] if good else [taken[index] for index in done], "of": len(shots),
        "every": done[1] - done[0] if budget and len(done) > 1 else 1,
        "view": {key: getattr(scene.view_settings, key) for key in VIEW_SETTINGS[:3]},
    }


def hold(job: str, shots: list, index: int, folder: str, extension: str, shot: dict, spent: float) -> None:
    """Stop a full clip that is too long to wait for, judged from the frame just rendered.

    A frame is taken to cost what this one did after its first sample, which leaves out what is built once.

    Raises:
        Refused: where the frames still to render after shot `index` would take the run past `HELD_SECONDS`,
            with the command that runs it as a job.
    """
    missing = sum(not os.path.exists(os.path.join(folder, stem + extension)) for stem, _, _ in shots[index + 1:])
    frame = shot["seconds"] - (shot["before"] or 0.0)
    if spent + missing * frame <= HELD_SECONDS:
        return
    minutes = math.ceil((spent + missing * frame) / 60)
    raise Refused(
        f"The full render would take about {minutes} minutes on this machine, too long to wait for: run it as a job with "
        f"`{job}` and follow it with `selkies-modal-job wait`. What is rendered ({len(shots) - missing} of {len(shots)} frames) is kept, and the job goes on from it."
    )


def looks(asked: dict) -> dict:
    """Render one frame to OpenEXR and save it under each variant's view settings; report each picture.

    A variant is a label and the view settings it changes from the file's own (`VIEW_SETTINGS`). One this
    Blender cannot set (a look of another view transform) is reported as `skipped` with why.
    """
    scene = bpy.context.scene
    used = prepare(scene, {**asked, "image_format": "exr"})
    if scene.camera is None:
        raise Refused("The file has no camera to render from: add one and save.")
    lent = lend(scene, asked)
    frame = scene.frame_current if asked.get("frame") is None else asked["frame"]
    stepped = settle(scene, frame)
    scene.frame_set(frame)
    folder = asked["folder"]
    os.makedirs(folder, exist_ok=True)
    shot = Phases().shoot(scene, os.path.join(folder, "light.exr"))
    light = bpy.data.images.load(os.path.join(folder, "light.exr"))
    image, view = scene.render.image_settings, scene.view_settings
    image.file_format, image.color_depth = "PNG", "8"
    own = {key: getattr(view, key) for key in VIEW_SETTINGS}
    made = []
    for number, variant in enumerate(asked["variants"], 1):
        for key in VIEW_SETTINGS:
            setattr(view, key, own[key])
        try:
            for key in VIEW_SETTINGS:
                if key in variant["set"]:
                    setattr(view, key, variant["set"][key])
        except TypeError as error:
            made.append({"label": variant["label"], "skipped": str(error).split(": ", 1)[-1]})
            continue
        path = os.path.join(folder, f"{number}-{slug(variant['label'])}.png")  # -1 stops and +1 stops read alike as a name
        light.save_render(path, scene=scene)
        made.append({"label": variant["label"], "picture": path, "set": variant["set"]})
    return {**used, **stepped, **({"fitted": lent} if lent else {}), "camera": scene.camera.name, "frame": frame, "shots": [shot], "looks": made, "own": own}


def edge_counts(mesh: bpy.types.Mesh) -> tuple[int, int, int, int]:
    """A mesh's triangles, faces of more than four sides, edges with one face only, and edges shared by more than two faces."""
    sides = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_total", sides)
    edges = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("edge_index", edges)
    faces = np.bincount(edges, minlength=len(mesh.edges))
    return int((sides - 2).sum()), int((sides > 4).sum()), int((faces == 1).sum()), int((faces > 2).sum())


def listed(names: list[str]) -> str:
    """Names as a sentence's list: the first five, and how many more."""
    return ", ".join(names[:5]) + (f", and {len(names) - 5} more" if len(names) > 5 else "")


def health(_asked: dict) -> dict:
    """Read the file and report what would spoil a render, an export, or the time a render takes.

    Each finding is a sentence that says what to do. `problems` are wrong whatever was meant (a picture
    that is not on the disk, an action that will not play); `notes` are right in some files and not in
    others (an open mesh is a fault in a print and nothing in a floor). Meshes are counted as they
    evaluate, with their modifiers, in bulk reads, so a scene of a million faces takes seconds.
    """
    scene = bpy.context.scene
    problems: list[str] = []
    notes: list[str] = []
    slow: list[str] = []
    things = rendered(scene)

    if scene.camera is None:
        problems.append("The scene has no camera: nothing renders but an orbit, which brings its own.")
    lights = [thing for thing in things if thing.type == "LIGHT"]
    world = scene.world.node_tree if scene.world is not None else None
    background = next((node for node in world.nodes if node.bl_idname == "ShaderNodeBackground"), None) if world else None
    dark_world = background is None or (not background.inputs["Color"].is_linked and (background.inputs["Strength"].default_value == 0 or max(background.inputs["Color"].default_value[:3]) == 0))
    glowing = [material for material in bpy.data.materials if material.node_tree and any(
        node.bl_idname == "ShaderNodeEmission" or (node.bl_idname == "ShaderNodeBsdfPrincipled" and node.inputs["Emission Strength"].default_value > 0 and max(node.inputs["Emission Color"].default_value[:3]) > 0)
        for node in material.node_tree.nodes)]
    if not lights and dark_world and not glowing:
        problems.append("Nothing lights the scene: no light, a black world, and no material that glows. The render is black.")
    missing = [image.name for image in bpy.data.images if image.source in ("FILE", "SEQUENCE", "MOVIE") and image.packed_file is None and image.filepath and not os.path.exists(bpy.path.abspath(image.filepath, library=image.library))]
    if missing:
        problems.append(f"Pictures the file points to are not on this machine and render pink: {listed(missing)}.")
    gone = [library.filepath for library in bpy.data.libraries if not os.path.exists(bpy.path.abspath(library.filepath))]
    if gone:
        problems.append(f"Linked files are not on this machine, and what they hold is missing from the scene: {listed(gone)}.")

    sky = next((node for node in world.nodes if node.bl_idname == "ShaderNodeTexSky"), None) if world else None
    suns = [thing.name for thing in lights if thing.data.type == "SUN"]
    if sky is not None and sky.sky_type in ("PREETHAM", "HOSEK_WILKIE") and not suns:
        notes.append(f"The sky is of type {sky.sky_type}, which colors the scene and casts no sun shadow: use MULTIPLE_SCATTERING with its sun disc on, or add a Sun light.")
    if sky is not None and sky.sky_type in ("SINGLE_SCATTERING", "MULTIPLE_SCATTERING") and sky.sun_disc and suns:
        notes.append(f"The sky's own sun disc lights the scene and so does the Sun light {suns[0]}: two suns. Turn the disc off or remove the light.")
    if background is not None and not background.inputs["Color"].is_linked and lights and all(abs(value - NEW_WORLD_GRAY) < 0.001 for value in background.inputs["Color"].default_value[:3]):
        notes.append("The world is still the gray a new file starts with, and it fills every shadow with the same flat light: darken it, or give the scene a sky.")
    if scene.render.engine != "CYCLES":
        notes.append(f"The file is set to render with {scene.render.engine}. The tools render with Cycles unless told `--engine BLENDER_EEVEE`.")
    if simulated(scene) is not None:
        notes.append("The file has a simulation that is not baked. The tools step through it from its start before they render; bake it before a long full render, so a render that stops does not simulate again.")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    triangles, bare, unseen, scaled, heaviest = 0, [], [], [], []
    for thing in things:
        if thing.type != "MESH":
            continue
        if any(abs(abs(value) - 1) > 1e-4 for value in thing.scale) or min(thing.scale) < 0:
            scaled.append(thing.name)
        evaluated = thing.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        count, many_sided, open_edges, shared = edge_counts(mesh)
        evaluated.to_mesh_clear()
        triangles += count
        if count and not any(slot.material for slot in thing.material_slots):
            smoke = any(modifier.type == "FLUID" and modifier.fluid_type == "DOMAIN" and modifier.domain_settings.domain_type == "GAS" for modifier in thing.modifiers)
            (unseen if smoke else bare).append(thing.name)
        if count > HEAVY_TRIANGLES:
            heaviest.append(f"{thing.name} ({count:,})")
        if shared:
            problems.append(f"{thing.name} has {shared} edges that more than two faces share: it is not a solid, and a boolean, a print, or a physics engine will reject it.")
        if open_edges and any(modifier.type in ("BOOLEAN", "SOLIDIFY") for modifier in thing.modifiers):
            notes.append(f"{thing.name} has {open_edges} open edges under a modifier that wants a closed solid.")
        cage = thing.data
        if any(modifier.type in ("SUBSURF", "MULTIRES") for modifier in thing.modifiers) and any(polygon.loop_total > 4 for polygon in cage.polygons):
            slow.append(f"{thing.name} has faces of more than four sides under Subdivision, which subdivide slowly and pinch: inset them into rings of quads.")
    if scaled:
        notes.append(f"Scale is not applied on {listed(scaled)}: modifiers, booleans, and exports read the unscaled mesh. Apply it (`transform_apply(scale=True)`).")
    if bare:
        notes.append(f"No material on {listed(bare)}: they render in a default gray.")
    if unseen:
        problems.append(f"No material on the smoke domain {listed(unseen)}: its smoke does not render. Give it a material with a Principled Volume.")

    scattered = sorted({instance.parent.original.name for instance in depsgraph.object_instances if instance.is_instance and instance.parent is not None and any(modifier.type == "NODES" for modifier in instance.parent.original.modifiers)})
    if scattered:
        notes.append(f"Geometry Nodes on {listed(scattered)} makes instances: a GLB leaves them out unless it is exported with `export_gn_mesh=True`.")
    silent = [block.name for block in [*bpy.data.objects, *bpy.data.cameras, *bpy.data.lights, *bpy.data.shape_keys, *bpy.data.materials] if block.animation_data is not None and block.animation_data.action is not None and block.animation_data.action_slot is None]
    if silent:
        problems.append(f"An action is assigned and no slot of it on {listed(silent)}: nothing moves. Set `animation_data.action_slot = animation_data.action_suitable_slots[0]`.")
    muted = [thing.name for thing in scene.objects if thing.animation_data is not None and thing.animation_data.action is None and thing.animation_data.nla_tracks and all(track.mute for track in thing.animation_data.nla_tracks)]
    if muted:
        notes.append(f"The clips of {listed(muted)} are in muted tracks and none is the active action, as a glTF import leaves them: nothing plays until one is assigned.")
    broken = sorted({block.name for block in [*bpy.data.objects, *bpy.data.materials, *bpy.data.node_groups] if block.animation_data is not None for driver in block.animation_data.drivers if not driver.driver.is_valid})
    if broken:
        problems.append(f"A driver does not evaluate on {listed(broken)}, and what it drives reads 0: only simple expressions survive in a file opened elsewhere.")

    if heaviest:
        slow.append(f"Heavy meshes, in triangles: {listed(heaviest)}.")
    large = [f"{image.name} ({image.size[0]} x {image.size[1]})" for image in bpy.data.images if max(image.size) > HEAVY_PIXELS]
    if large:
        slow.append(f"Pictures over {HEAVY_PIXELS} pixels a side: {listed(large)}. Each takes four times the memory of the size below.")
    if scene.cycles.samples > HEAVY_SAMPLES:
        slow.append(f"The file asks for {scene.cycles.samples} samples, a new file's own number: the tools render {FINAL_SAMPLES} unless `--samples` says more.")
    lit_by_mesh = [material.name for material in glowing if material.cycles.emission_sampling != "NONE"]
    if lit_by_mesh and lights:
        slow.append(f"Materials that glow are sampled as lights ({listed(lit_by_mesh)}). One that glows for looks and is not meant to light the scene renders faster with `material.cycles.emission_sampling = 'NONE'`.")
    if any(thing.type == "VOLUME" for thing in things) or any(material.node_tree and any(node.bl_idname in ("ShaderNodeVolumePrincipled", "ShaderNodeVolumeScatter") for node in material.node_tree.nodes) for material in bpy.data.materials):
        slow.append("The scene has a volume: it is the noisiest thing in a glimpse and the slowest in a full render. Judge it with the denoiser on.")

    width, height = size_of(scene)
    lines = [
        f"{width} x {height} pixels, frames {scene.frame_start} to {scene.frame_end} at {scene.render.fps / scene.render.fps_base:g} a second, {len(things)} objects, {triangles:,} triangles, view {scene.view_settings.view_transform}.",
    ]
    for title, found in (("Problems", problems), ("Worth a look", notes), ("What costs time", slow)):
        lines += ["", f"## {title}", "", *([f"- {line}" for line in found] or ["Nothing found."])]
    return {"problems": problems, "notes": notes, "slow": slow, "triangles": triangles, "objects": len(things), "lines": lines}


def run(asked: dict) -> dict:
    """Run a script and save what it made (`script_kit`, loaded for this tool alone, as `convert_kit` is)."""
    import script_kit

    return script_kit.run(asked)


def convert(asked: dict) -> dict:
    """Move a model between formats (`convert_kit`)."""
    import convert_kit

    return convert_kit.convert(asked)


def light(asked: dict) -> dict:
    """Write the light a first look lends into the file (`light_kit.keep`)."""
    import light_kit

    return light_kit.keep(asked)


TOOLS = {"render": render, "looks": looks, "health": health, "run": run, "convert": convert, "light": light}


def main() -> None:
    """Run the tool the command line names and print its answer."""
    request = json.loads(sys.argv[sys.argv.index("--") + 1])
    try:
        answer = TOOLS[request["tool"]](request["arguments"])
    except Refused as refusal:
        answer = {"error": str(refusal)}
    print(RESULT_PREFIX + json.dumps(answer), flush=True)


if __name__ == "__main__":
    main()
