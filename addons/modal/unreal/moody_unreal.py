# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's Unreal tools, run inside the Unreal Editor that has the project open.

`selkies-modal-unreal-tool` (`unreal_tool.py`) calls these through the editor's
Remote Control API (`editor.py`), one tool per call, its arguments as JSON
(`run_json`), and reads the tool's answer from the line it prints after
`RESULT_PREFIX`. What a tool makes in the project goes under `/Game/Moody`
(`ROOT`), never into the team's own folders, and is saved there; the team's
levels and assets are read, never changed, but by `keep`, which saves what the
person changed in them and left unsaved, as the session ends.

**What looks at the project.**

- `catalog` takes a picture of every character (skeletal mesh) and prop
  (static mesh) with a scene capture in the editor's own world, so it is
  synchronous and quick: each asset is spawned for a moment far above the
  level (`STAGE`), photographed from three quarters in front against black,
  the capture limited to that one actor (its show-only list), and removed. The
  level's own lights light it.
- `health` lists what the project holds by kind, the hard references among its
  packages that lead nowhere, and the open level's actors whose mesh is
  missing; `unreal_tool.py` adds what only the files show (the heaviest
  assets, errors in the editor's log, missing plugins).

**What builds a shot.** `turntable`, `anim_sheet`, `shot`, and `flythrough`
each make a Level Sequence of their own under `/Game/Moody/Sequences`, which
`unreal_tool.py` then renders as a glimpse, captured in the editor's own world
so no game runs (`sequence_capture.py`, `render.py`). A character stands on its
floor by its geometry's own bounds (`bounds_of`), and in the level on the ground
below the player start (`player_start`). Everything in such a sequence is a
spawnable (the character, a floor, the camera), so it appears only while the
sequence plays and the level is left as it was. A turntable and an animation
sheet are filmed at `STAGE`, above the level, on a floor of their own; a shot
plays at the stage or at the level's player start; a flythrough flies over the
open level's own geometry. Cameras move by keys on their transform, aimed at
their subject (`look_at`); a move's keys are linear where it turns at a steady
rate (a turntable, an orbit) and eased where it starts and stops.

**What else.** `looks` makes a copy of a sequence for each mood with an
unbound post-process volume in it (a tint, exposure, saturation, contrast),
for `unreal_tool.py` to render one frame of each and lay them side by side.
`import_files` brings files of the project folder in as assets (pictures,
sounds, video, 3D). `playtest` plays the open level in the editor (Play In
Editor; its question about Blueprints with errors answered as "play anyway", as
`sequence_render` does, and those Blueprints named), walks the player's pawn forward and turns it when it is stuck, takes
a picture from the player's camera at a steady rate, and measures the
editor's frame rate meanwhile. 5.9's scripting can neither add a capture
component to the player nor spawn an actor in the play world, so a scene
capture is placed in the level before it plays (and removed after), which Play
In Editor copies into the play world, and each picture aims that copy along the
player's camera. The copy's pictures come out dark (a scene capture
adapts no exposure, and in 5.9 it took no exposure setting either:
measured 13 against the game's 139 in mean brightness, whatever bias or method
it was given), so `unreal_tool.py` brightens them. Where no copy arrives, the play viewport's high-resolution screenshot
is taken instead, seldom, since each stalls the editor for seconds; like a render it returns at once, and writes a marker file
when it is done. `play` starts the same Play In Editor for the person in the Unreal view, with nothing driving the
player, and `play_state` says when the player controls its pawn, which `selkies-modal-unreal-tool new --play` waits for.
"""

from __future__ import annotations

import json
import math
import os
import time

import unreal
from sequence_render import play_past_blueprint_errors

RESULT_PREFIX = "MOODY_TOOL "
ROOT = "/Game/Moody"
SEQUENCES = f"{ROOT}/Sequences"
IMPORTED = f"{ROOT}/Imported"
# Where a turntable, an animation sheet, a catalog's pictures, and a shot "at the stage" are filmed: high above
# any level's geometry
STAGE = unreal.Vector(0.0, 0.0, 100000.0)
FLOOR_MESH = "/Engine/BasicShapes/Plane"
FPS = 24
# The camera's horizontal field of view at the focal length it is given (35 mm on a 16:9 filmback, 23.76 mm wide)
FOCAL_MM = 35.0
FILMBACK_MM = 23.76
HFOV = 2 * math.degrees(math.atan(FILMBACK_MM / (2 * FOCAL_MM)))
# The moods `looks` renders, each as the post-process settings it overrides
MOODS = {
    "warm": {"scene_color_tint": (1.0, 0.86, 0.68), "auto_exposure_bias": 0.3},
    "cool": {"scene_color_tint": (0.76, 0.88, 1.0)},
    "night": {"scene_color_tint": (0.42, 0.52, 0.92), "auto_exposure_bias": -1.6},
    "noir": {"color_saturation": 0.0, "color_contrast": 1.35},
}
# The camera moves `shot` knows, and what each does
MOVES = ("push_in", "orbit", "dolly", "over_shoulder", "wide", "static")
# The playtest in progress: its tick callback and its state; and the tag of the capture it places for the play world
PLAYING: dict[str, object] = {}
CAPTURE_TAG = "MoodyPlaytestCapture"


# Small pieces


def registry() -> unreal.AssetRegistry:
    """The editor's asset registry."""
    return unreal.AssetRegistryHelpers.get_asset_registry()


def actors() -> unreal.EditorActorSubsystem:
    """The editor's actor subsystem, which spawns and removes actors in the open level."""
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def editor_world() -> unreal.World:
    """The level open in the editor."""
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def of_class(name: str, module: str = "/Script/Engine", path: str = "/Game") -> list[unreal.AssetData]:
    """The project's assets of a class under `path`, by name, leaving out Moody's own."""
    found = registry().get_assets_by_class(unreal.TopLevelAssetPath(module, name), True)
    return sorted(
        (a for a in found if str(a.package_name).startswith(path) and not str(a.package_name).startswith(ROOT)),
        key=lambda a: str(a.asset_name).lower(),
    )


def load(path: str) -> unreal.Object:
    """An asset by its path.

    Raises:
        ValueError: there is no such asset.
    """
    asset = unreal.load_asset(path)
    if asset is None:
        raise ValueError(f"{path} is not an asset of this project")
    return asset


def bounds_of(asset: unreal.Object) -> tuple[unreal.Vector, unreal.Vector]:
    """A mesh's own geometry as placed at `STAGE` with no rotation: the center and the half extent.

    The floor a tool stands a character on is the bottom of these. A skeletal mesh's actor bounds
    are not its geometry: Unreal pads them, or takes them from the physics asset, so an animation
    stays inside, and a floor at their bottom left the character standing in the air above it.
    So a skeletal mesh is measured by the bounds of its geometry as imported, and a static mesh by
    its bounding box; anything else by the actor it spawns.
    """
    if isinstance(asset, unreal.SkeletalMesh):
        own = asset.get_imported_bounds()
        center = own.get_editor_property("origin")
        return unreal.Vector(STAGE.x + center.x, STAGE.y + center.y, STAGE.z + center.z), own.get_editor_property("box_extent")
    if isinstance(asset, unreal.StaticMesh):
        box = asset.get_bounding_box()
        low, high = box.get_editor_property("min"), box.get_editor_property("max")
        return (
            unreal.Vector(STAGE.x + (low.x + high.x) / 2, STAGE.y + (low.y + high.y) / 2, STAGE.z + (low.z + high.z) / 2),
            unreal.Vector((high.x - low.x) / 2, (high.y - low.y) / 2, (high.z - low.z) / 2),
        )
    actor = actors().spawn_actor_from_object(asset, STAGE, unreal.Rotator(0, 0, 0))
    try:
        origin, extent = actor.get_actor_bounds(False)
    finally:
        actors().destroy_actor(actor)
    return origin, extent


def look_at(source: unreal.Vector, target: unreal.Vector) -> unreal.Rotator:
    """The rotation that aims a camera at `source` toward `target` (roll, pitch, yaw in degrees)."""
    dx, dy, dz = target.x - source.x, target.y - source.y, target.z - source.z
    return unreal.Rotator(0.0, math.degrees(math.atan2(dz, math.hypot(dx, dy))), math.degrees(math.atan2(dy, dx)))


# The camera's vertical field of view on a 16:9 frame
VFOV = 2 * math.degrees(math.atan(math.tan(math.radians(HFOV / 2)) * 9 / 16))


def frame_distance(radius: float, margin: float = 1.25) -> float:
    """How far a camera stands for a sphere of this radius to fit the frame's height, with a margin."""
    return radius * margin / math.sin(math.radians(VFOV / 2))


def sphere(extent: unreal.Vector) -> float:
    """The radius of the sphere around a box of this half extent."""
    return max(math.sqrt(extent.x**2 + extent.y**2 + extent.z**2), 1.0)


def around(center: unreal.Vector, distance: float, yaw: float, height: float) -> unreal.Vector:
    """A point at `distance` from `center` on the ground plane, toward `yaw` degrees, raised by `height`."""
    return unreal.Vector(
        center.x + distance * math.cos(math.radians(yaw)), center.y + distance * math.sin(math.radians(yaw)), center.z + height
    )


def safe_name(text: str) -> str:
    """An asset name made of letters, digits, and underscores."""
    return "".join(c if c.isalnum() else "_" for c in text).strip("_") or "Shot"


# Sequences


def fresh_sequence(name: str, frames: int) -> unreal.LevelSequence:
    """A new Level Sequence under `SEQUENCES`, replacing one of the same name, `frames` long at `FPS`."""
    path = f"{SEQUENCES}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    sequence = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, SEQUENCES, unreal.LevelSequence, unreal.LevelSequenceFactoryNew()
    )
    sequence.set_display_rate(unreal.FrameRate(FPS, 1))
    sequence.set_playback_start(0)
    sequence.set_playback_end(frames)
    return sequence


def key(channel: unreal.MovieSceneScriptingChannel, frame: int, value: float, linear: bool) -> None:
    """Key a channel at a frame, linearly or eased."""
    interpolation = unreal.MovieSceneKeyInterpolation.LINEAR if linear else unreal.MovieSceneKeyInterpolation.AUTO
    channel.add_key(unreal.FrameNumber(frame), value, 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, interpolation)


def place(
    sequence: unreal.LevelSequence,
    binding: unreal.MovieSceneBindingProxy,
    keys: list[tuple[int, unreal.Vector, unreal.Rotator]],
    scale: float | tuple[float, float, float] = 1.0,
    linear: bool = False,
    continuous: bool = True,
) -> None:
    """Key a binding's transform: each `(frame, location, rotation)`, over the whole sequence.

    With `continuous`, each yaw is taken the short way from the one before, as a camera that keeps
    aiming at a subject has to be; a turntable's full turn is keyed as it is given.
    """
    section = binding.add_track(unreal.MovieScene3DTransformTrack).add_section()
    section.set_range(sequence.get_playback_start(), sequence.get_playback_end())
    channels = section.get_all_channels()
    previous_yaw = None
    for frame, location, rotation in keys:
        yaw = rotation.yaw
        if continuous and previous_yaw is not None:
            # Keep the yaw continuous, so a turn through 180 degrees does not spin the long way round
            while yaw - previous_yaw > 180:
                yaw -= 360
            while yaw - previous_yaw < -180:
                yaw += 360
        previous_yaw = yaw
        for index, value in enumerate((location.x, location.y, location.z, rotation.roll, rotation.pitch, yaw)):
            key(channels[index], frame, value, linear)
    sizes = scale if isinstance(scale, tuple) else (scale, scale, scale)
    for index, value in enumerate(sizes):
        key(channels[6 + index], sequence.get_playback_start(), value, True)


def add_mesh(sequence: unreal.LevelSequence, mesh: unreal.Object) -> unreal.MovieSceneBindingProxy:
    """A spawnable of a skeletal or static mesh: a mesh actor whose template is given the mesh, movable.

    A spawnable made from the mesh asset itself (`add_spawnable_from_instance`) is silently not made
    in 5.9, so the actor's class is spawned and its template given the mesh.
    """
    if isinstance(mesh, unreal.SkeletalMesh):
        binding = sequence.add_spawnable_from_class(unreal.SkeletalMeshActor)
        component = binding.get_object_template().get_editor_property("skeletal_mesh_component")
        if hasattr(component, "set_skeletal_mesh_asset"):
            component.set_skeletal_mesh_asset(mesh)
        else:
            component.set_skeletal_mesh(mesh)
    else:
        binding = sequence.add_spawnable_from_class(unreal.StaticMeshActor)
        component = binding.get_object_template().get_editor_property("static_mesh_component")
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.set_static_mesh(mesh)
    return binding


def animate(sequence: unreal.LevelSequence, binding: unreal.MovieSceneBindingProxy, animation: unreal.AnimSequence) -> None:
    """Play an animation on a skeletal mesh binding for the whole sequence, repeating where it is shorter."""
    section = binding.add_track(unreal.MovieSceneSkeletalAnimationTrack).add_section()
    section.set_range(sequence.get_playback_start(), sequence.get_playback_end())
    params = section.get_editor_property("params")
    params.set_editor_property("animation", animation)
    section.set_editor_property("params", params)


def add_floor(sequence: unreal.LevelSequence, center: unreal.Vector, radius: float) -> None:
    """A plain floor under a subject at the stage, wide enough for its shadow."""
    floor = add_mesh(sequence, load(FLOOR_MESH))
    size = max(radius * 8 / 100.0, 10.0)
    place(sequence, floor, [(0, center, unreal.Rotator(0, 0, 0))], scale=(size, size, 1.0))


def add_camera(sequence: unreal.LevelSequence, keys: list[tuple[int, unreal.Vector, unreal.Rotator]], linear: bool = False) -> None:
    """A spawnable cine camera on those keys, focused at infinity, cut to for the whole sequence."""
    binding = sequence.add_spawnable_from_class(unreal.CineCameraActor)
    try:
        component = binding.get_object_template().get_cine_camera_component()
        focus = component.get_editor_property("focus_settings")
        focus.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
        component.set_editor_property("focus_settings", focus)
        component.set_editor_property("current_focal_length", FOCAL_MM)
    except Exception:  # an engine whose template is not reachable keeps the camera's defaults
        pass
    place(sequence, binding, keys, linear=linear)
    cut = sequence.add_track(unreal.MovieSceneCameraCutTrack).add_section()
    cut.set_range(sequence.get_playback_start(), sequence.get_playback_end())
    cut.set_camera_binding_id(sequence.get_binding_id(binding))


def save(sequence: unreal.LevelSequence) -> str:
    """Save a sequence of Moody's and return its path."""
    unreal.EditorAssetLibrary.save_loaded_asset(sequence, False)
    return sequence.get_path_name()


# What an animation sheet shows first, by the words in an animation's name; aim poses and additive layers are left out
SHEET_FIRST = ("idle", "walk", "jog", "run", "sprint", "jump", "land", "fall", "crouch", "attack", "punch", "kick", "hit", "death")
SHEET_SKIP = ("_ao_", "ao_", "aimoffset", "additive", "_ads")


def sheet_order(names: list[str]) -> list[str]:
    """Animations in the order a sheet shows them, one of each kind before a second of any.

    The kinds are `SHEET_FIRST`'s words, in that order, then everything else; aim poses and additive
    layers are left out. So a sheet of nine shows an idle, a walk, a jog, a run, a jump, and so on,
    rather than nine variants of one walk.
    """
    kept = sorted((name for name in names if not any(word in name.lower() for word in SHEET_SKIP)), key=str.lower)
    groups: list[list[str]] = [[] for _ in range(len(SHEET_FIRST) + 1)]
    for name in kept:
        groups[next((i for i, word in enumerate(SHEET_FIRST) if word in name.lower()), len(SHEET_FIRST))].append(name)
    order: list[str] = []
    while any(groups):
        for group in groups:
            if group:
                order.append(group.pop(0))
    return order


def animations_for(mesh: unreal.SkeletalMesh) -> list[unreal.AssetData]:
    """The project's animation sequences made for a skeletal mesh's skeleton."""
    skeleton = mesh.get_editor_property("skeleton")
    if skeleton is None:
        return []
    wanted = skeleton.get_path_name()
    found = []
    for data in of_class("AnimSequence"):
        try:
            tag = str(data.get_tag_value("Skeleton"))
        except Exception:
            tag = ""
        if wanted in tag:
            found.append(data)
    return found


def ground_below(spot: unreal.Vector, depth: float = 2000.0) -> unreal.Vector | None:
    """The level's ground straight below a point, or `None` where there is none within `depth`.

    Only static geometry counts as ground: a level often has a character standing at its player
    start, and a trace that met its capsule stood the shot's character on that one's head.
    """
    hit = unreal.SystemLibrary.line_trace_single_for_objects(
        editor_world(), spot, unreal.Vector(spot.x, spot.y, spot.z - depth),
        [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], False, [], unreal.DrawDebugTrace.NONE, True,
    )
    if hit is None:
        return None
    blocked = hit.to_tuple()
    return blocked[4] if blocked[0] else None


def player_start() -> unreal.Vector:
    """The ground where the open level's player starts, or the world's origin where it has none.

    A player start stands at the middle of the player's capsule, not on the ground, so a character
    placed at it floated; the ground below it is found by a trace, else the capsule's usual
    half-height is taken off.
    """
    for actor in actors().get_all_level_actors():
        if isinstance(actor, unreal.PlayerStart):
            spot = actor.get_actor_location()
            return ground_below(spot) or unreal.Vector(spot.x, spot.y, spot.z - 90.0)
    return unreal.Vector(0.0, 0.0, 0.0)


# The tools


def sun_side() -> float:
    """The yaw, in degrees, a camera looks from to see the sides the open level's sun lights, at three quarters."""
    for actor in actors().get_all_level_actors():
        if isinstance(actor, unreal.DirectionalLight):
            travel = actor.get_actor_forward_vector()
            return math.degrees(math.atan2(-travel.y, -travel.x)) + 35.0
    return -135.0


def catalog(folder: str, size: int = 384, limit: int = 48) -> dict:
    """A picture of each character and prop of the project, and the project's levels by name.

    Each picture is `<folder>/<kind>/<asset name>.png`, `size` pixels square; at most `limit` of each kind.
    """
    world = editor_world()
    capture = actors().spawn_actor_from_class(unreal.SceneCapture2D, STAGE, unreal.Rotator(0, 0, 0))
    component = capture.get_editor_property("capture_component2d")
    target = unreal.RenderingLibrary.create_render_target2d(world, size, size, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    component.set_editor_property("texture_target", target)
    component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    component.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
    component.set_editor_property("capture_every_frame", False)
    component.set_editor_property("fov_angle", 40.0)
    # A light beside the camera, so a picture never depends on where the level's sun happens to fall
    key_light = actors().spawn_actor_from_class(unreal.PointLight, STAGE, unreal.Rotator(0, 0, 0))
    light = key_light.get_editor_property("point_light_component")
    light.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    side = sun_side()
    pictures: dict[str, list[dict]] = {"characters": [], "props": []}
    skipped: list[str] = []
    try:
        for kind, class_name in (("characters", "SkeletalMesh"), ("props", "StaticMesh")):
            os.makedirs(f"{folder}/{kind}", exist_ok=True)
            for data in of_class(class_name)[:limit]:
                asset = data.get_asset()
                subject = actors().spawn_actor_from_object(asset, STAGE, unreal.Rotator(0, 0, 0))
                try:
                    origin, extent = subject.get_actor_bounds(False)
                    # The bounding sphere fits in the 40-degree view from this far
                    radius = max(math.sqrt(extent.x**2 + extent.y**2 + extent.z**2), 1.0)
                    distance = radius * 1.1 / math.sin(math.radians(20.0))
                    eye = around(origin, distance, side, distance * 0.35)
                    capture.set_actor_location_and_rotation(eye, look_at(eye, origin), False, True)
                    key_light.set_actor_location(around(origin, distance * 0.8, side - 40.0, distance * 0.6), False, True)
                    light.set_editor_property("attenuation_radius", distance * 4)
                    light.set_editor_property("intensity", 12.0 * (distance / 100.0) ** 2)
                    component.clear_show_only_components()
                    component.show_only_actor_components(subject, False)
                    component.capture_scene()
                    name = f"{safe_name(str(data.asset_name))}.png"
                    unreal.RenderingLibrary.export_render_target(world, target, f"{folder}/{kind}", name)
                    pictures[kind].append({"asset": str(data.package_name), "name": str(data.asset_name), "picture": f"{folder}/{kind}/{name}"})
                except Exception as error:
                    skipped.append(f"{data.asset_name}: {type(error).__name__}: {error}")
                finally:
                    actors().destroy_actor(subject)
    finally:
        actors().destroy_actor(capture)
        actors().destroy_actor(key_light)
    levels = [{"asset": str(a.package_name), "name": str(a.asset_name)} for a in of_class("World")]
    return {
        "characters": pictures["characters"],
        "props": pictures["props"],
        "levels": levels,
        "counts": {"characters": len(of_class("SkeletalMesh")), "props": len(of_class("StaticMesh")), "levels": len(levels)},
        "skipped": skipped[:10],
    }


def turntable(asset: str, seconds: float = 4.0, animation: str = "") -> dict:
    """A sequence that turns a mesh once on a floor at the stage, the camera still at three quarters in front."""
    mesh = load(asset)
    origin, extent = bounds_of(mesh)
    radius = sphere(extent)
    frames = max(int(seconds * FPS), 24)
    sequence = fresh_sequence(f"SEQ_Turntable_{safe_name(mesh.get_name())}", frames)
    floor_center = unreal.Vector(STAGE.x, STAGE.y, origin.z - extent.z)
    add_floor(sequence, floor_center, radius)
    subject = add_mesh(sequence, mesh)
    place(sequence, subject, [(0, STAGE, unreal.Rotator(0, 0, 0)), (frames, STAGE, unreal.Rotator(0, 0, 360.0))], linear=True, continuous=False)
    if animation:
        animate(sequence, subject, load(animation))
    distance = frame_distance(radius, 1.05)
    eye = around(origin, distance, -110.0, radius * 0.25)
    add_camera(sequence, [(0, eye, look_at(eye, origin))])
    return {"sequence": save(sequence), "frames": frames}


def anim_sheet(asset: str, limit: int = 16, seconds: float = 3.0) -> dict:
    """A sequence of a character's animations side by side, one copy of the character playing each, in rows.

    Returns the animations in the order they stand: rows from the top, left to right.
    """
    mesh = load(asset)
    if not isinstance(mesh, unreal.SkeletalMesh):
        raise ValueError(f"{asset} is not a skeletal mesh, so it has no animations")
    found = {str(data.asset_name): data for data in animations_for(mesh)}
    chosen = [found[name] for name in sheet_order(list(found))][:limit]
    if not chosen:
        raise ValueError(f"No animation of this project is made for {mesh.get_name()}'s skeleton")
    origin, extent = bounds_of(mesh)
    width = max(extent.x, extent.y) * 2 * 1.6
    height = extent.z * 2 * 1.25
    columns = math.ceil(math.sqrt(len(chosen)))
    rows = math.ceil(len(chosen) / columns)
    frames = max(int(seconds * FPS), 24)
    sequence = fresh_sequence(f"SEQ_AnimSheet_{safe_name(mesh.get_name())}", frames)
    order = []
    for index, data in enumerate(chosen):
        row, column = divmod(index, columns)
        spot = unreal.Vector(STAGE.x, STAGE.y + (column - (columns - 1) / 2) * width, STAGE.z - row * height)
        copy = add_mesh(sequence, mesh)
        # Facing the camera, which looks along +X, turned a little to three quarters
        place(sequence, copy, [(0, spot, unreal.Rotator(0, 0, 120.0))])
        animate(sequence, copy, data.get_asset())
        order.append(str(data.asset_name))
    middle = unreal.Vector(STAGE.x, STAGE.y, STAGE.z - (rows - 1) * height / 2 + (origin.z - STAGE.z))
    # Fit the grid's width, or its height at 16:9, whichever is larger
    half_width = max(columns * width, rows * height * 16 / 9) / 2 * 1.04
    distance = half_width / math.tan(math.radians(HFOV / 2))
    eye = unreal.Vector(middle.x - distance, middle.y, middle.z)
    add_camera(sequence, [(0, eye, unreal.Rotator(0, 0, 0))])
    return {"sequence": save(sequence), "frames": frames, "animations": order, "columns": columns, "rows": rows}


def shot(character: str, animation: str = "", move: str = "push_in", seconds: float = 4.0, at: str = "stage", travel: float = 0.0, name: str = "") -> dict:
    """A sequence of a character, playing an animation where one is given, filmed with one of `MOVES`.

    `at` is `stage` (a floor high above the level), `player_start` (the open level's), or `x,y,z`.
    `travel` moves the character that many centimeters forward over the shot, for a walk or a run.
    """
    if move not in MOVES:
        raise ValueError(f"A move is one of {', '.join(MOVES)}")
    mesh = load(character)
    origin, extent = bounds_of(mesh)
    radius = sphere(extent)
    if at == "stage":
        base = STAGE
    elif at == "player_start":
        base = player_start()
    else:
        x, y, z = (float(part) for part in at.split(","))
        base = unreal.Vector(x, y, z)
    frames = max(int(seconds * FPS), 24)
    sequence = fresh_sequence(f"SEQ_{safe_name(name or mesh.get_name() + '_' + move)}", frames)
    lift = origin.z - STAGE.z
    # The character stands with its lowest point on the ground, wherever its pivot is
    bottom = lift - extent.z
    start = unreal.Vector(base.x, base.y, base.z - bottom)
    end = unreal.Vector(base.x + travel, base.y, base.z - bottom)
    if at == "stage":
        add_floor(sequence, unreal.Vector(base.x + travel / 2, base.y, base.z), max(radius, travel / 2))
    subject = add_mesh(sequence, mesh)
    # Skeletal meshes face +Y in Unreal; turned so the character moves, and looks, along +X
    facing = unreal.Rotator(0, 0, -90.0) if isinstance(mesh, unreal.SkeletalMesh) else unreal.Rotator(0, 0, 0)
    place(sequence, subject, [(0, start, facing), (frames, end, facing)], linear=True)
    if animation:
        animate(sequence, subject, load(animation))
    distance = frame_distance(radius, 1.1)

    def target(frame: int) -> unreal.Vector:
        part = frame / frames
        return unreal.Vector(start.x + travel * part, start.y, start.z + lift)

    keys: list[tuple[int, unreal.Vector, unreal.Rotator]] = []
    linear = False
    steps = list(range(0, frames + 1, 6)) + ([frames] if frames % 6 else [])
    for frame in steps:
        part = frame / frames
        center = target(frame)
        if move == "push_in":
            eye = around(center, distance * (1.7 - 0.8 * part), 160.0, radius * 0.3)
        elif move == "orbit":
            eye = around(center, distance, 120.0 + 120.0 * part, radius * 0.3)
            linear = True
        elif move == "dolly":
            eye = unreal.Vector(center.x + distance * 0.9, center.y - distance * (0.6 - 1.2 * part), center.z + radius * 0.2)
        elif move == "over_shoulder":
            eye = unreal.Vector(center.x - radius * 2.6, center.y + radius * 0.7, center.z + radius * 0.45)
            keys.append((frame, eye, look_at(eye, unreal.Vector(center.x + radius * 6, center.y, center.z + radius * 0.3))))
            continue
        elif move == "wide":
            eye = around(center, distance * 2.6, 150.0, radius * 0.8)
        else:
            eye = around(target(0), distance * 1.2, 150.0, radius * 0.3)
        keys.append((frame, eye, look_at(eye, center)))
    add_camera(sequence, keys, linear=linear)
    return {"sequence": save(sequence), "frames": frames, "move": move, "at": at}


def level_bounds() -> tuple[unreal.Vector, unreal.Vector]:
    """The open level's geometry: the center and half extent of what it shows in game.

    Static meshes only, the sky and its likes left out by their size, and cameras, captures, and
    anything hidden in game left out, since their editor-only meshes are not the level.
    """
    low = [math.inf] * 3
    high = [-math.inf] * 3
    for actor in actors().get_all_level_actors():
        if isinstance(actor, (unreal.SceneCapture, unreal.CameraActor)) or actor.get_editor_property("hidden"):
            continue
        shown = [c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if not c.get_editor_property("hidden_in_game")]
        if not shown:
            continue
        origin, extent = actor.get_actor_bounds(False)
        if max(extent.x, extent.y, extent.z) > 100000 or max(extent.x, extent.y, extent.z) <= 0:
            continue
        for axis, (o, e) in enumerate(((origin.x, extent.x), (origin.y, extent.y), (origin.z, extent.z))):
            low[axis] = min(low[axis], o - e)
            high[axis] = max(high[axis], o + e)
    if low[0] == math.inf:
        raise ValueError("The open level has no geometry to fly over")
    center = unreal.Vector(*((a + b) / 2 for a, b in zip(low, high)))
    extent = unreal.Vector(*((b - a) / 2 for a, b in zip(low, high)))
    return center, extent


def flythrough(seconds: float = 8.0) -> dict:
    """A sequence that flies a camera half round the open level, high, looking at its middle."""
    center, extent = level_bounds()
    radius = max(extent.x, extent.y) * 1.05
    frames = max(int(seconds * FPS), 48)
    sequence = fresh_sequence("SEQ_Flythrough", frames)
    keys = []
    for frame in list(range(0, frames + 1, 6)) + ([frames] if frames % 6 else []):
        part = frame / frames
        eye = around(center, radius, -150.0 + 180.0 * part, extent.z + radius * 0.35)
        keys.append((frame, eye, look_at(eye, center)))
    add_camera(sequence, keys, linear=True)
    return {"sequence": save(sequence), "frames": frames, "level": editor_world().get_path_name()}


def looks(sequence: str, moods: list[str] | None = None) -> dict:
    """A copy of a sequence for each mood, with an unbound post-process volume that gives the mood."""
    source = load(sequence)
    chosen = moods or list(MOODS)
    unknown = [mood for mood in chosen if mood not in MOODS]
    if unknown:
        raise ValueError(f"A mood is one of {', '.join(MOODS)}")
    made = []
    for mood in chosen:
        path = f"{SEQUENCES}/{source.get_name()}_Look_{mood}"
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            unreal.EditorAssetLibrary.delete_asset(path)
        copy = unreal.EditorAssetLibrary.duplicate_asset(source.get_path_name(), path)
        binding = copy.add_spawnable_from_class(unreal.PostProcessVolume)
        volume = binding.get_object_template()
        volume.set_editor_property("unbound", True)
        settings = volume.get_editor_property("settings")
        for field, value in MOODS[mood].items():
            settings.set_editor_property(f"override_{field}", True)
            if field == "scene_color_tint":
                settings.set_editor_property(field, unreal.LinearColor(*value, 1.0))
            elif field in ("color_saturation", "color_contrast"):
                settings.set_editor_property(field, unreal.Vector4(value, value, value, 1.0))
            else:
                settings.set_editor_property(field, value)
        volume.set_editor_property("settings", settings)
        made.append({"mood": mood, "sequence": save(copy)})
    start, end = source.get_playback_start(), source.get_playback_end()
    return {"looks": made, "middle_frame": (start + end) // 2}


def import_files(files: list[str], folder: str = IMPORTED) -> dict:
    """Bring files of the project folder into the project as assets under `folder`.

    Pictures become textures, sounds sound waves, 3D files meshes (Unreal's importers, unattended),
    and a video a File Media Source that plays it from the project's `Content/Movies` folder,
    where it is copied, so the project carries it.
    """
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    made, refused = [], []
    for path in files:
        extension = os.path.splitext(path)[1].lower()
        try:
            if extension in (".mp4", ".mov", ".webm", ".mkv"):
                movies = os.path.join(unreal.Paths.project_content_dir(), "Movies")
                os.makedirs(movies, exist_ok=True)
                copied = os.path.join(movies, os.path.basename(path))
                with open(path, "rb") as source, open(copied, "wb") as target:
                    target.write(source.read())
                name = safe_name(os.path.splitext(os.path.basename(path))[0])
                media = tools.create_asset(name, folder, unreal.FileMediaSource, unreal.FileMediaSourceFactoryNew())
                media.set_file_path(f"./Movies/{os.path.basename(path)}")
                unreal.EditorAssetLibrary.save_loaded_asset(media, False)
                made.append({"file": path, "assets": [media.get_path_name()]})
                continue
            task = unreal.AssetImportTask()
            task.set_editor_property("filename", path)
            task.set_editor_property("destination_path", folder)
            task.set_editor_property("automated", True)
            task.set_editor_property("save", True)
            task.set_editor_property("replace_existing", True)
            tools.import_asset_tasks([task])
            paths = [str(p) for p in task.get_editor_property("imported_object_paths")]
            (made if paths else refused).append({"file": path, "assets": paths} if paths else {"file": path, "reason": "Unreal imported nothing"})
        except Exception as error:
            refused.append({"file": path, "reason": f"{type(error).__name__}: {error}"})
    return {"imported": made, "refused": refused, "folder": folder}


def health(limit: int = 4000) -> dict:
    """What the project holds by kind, its hard references that lead nowhere, and the open level's missing meshes."""
    counts: dict[str, int] = {}
    packages = set()
    for data in registry().get_assets_by_path("/Game", True):
        name = str(data.package_name)
        if name.startswith(ROOT):
            continue
        kind = str(data.asset_class_path.asset_name)
        counts[kind] = counts.get(kind, 0) + 1
        packages.add(name)
    options = unreal.AssetRegistryDependencyOptions(
        include_soft_package_references=False,
        include_hard_package_references=True,
        include_searchable_names=False,
        include_soft_management_references=False,
        include_hard_management_references=False,
    )
    broken = []
    checked = 0
    for package in sorted(packages)[:limit]:
        checked += 1
        for dependency in registry().get_dependencies(package, options) or []:
            dependency = str(dependency)
            if dependency.startswith("/Game/") and dependency not in packages and not registry().get_assets_by_package_name(dependency):
                broken.append({"package": package, "missing": dependency})
    missing_meshes = []
    for actor in actors().get_all_level_actors():
        for component in actor.get_components_by_class(unreal.StaticMeshComponent):
            if component.get_editor_property("static_mesh") is None:
                missing_meshes.append(actor.get_actor_label())
                break
    return {
        "counts": dict(sorted(counts.items(), key=lambda item: -item[1])),
        "packages": len(packages),
        "checked": checked,
        "broken_references": broken[:200],
        "actors_missing_meshes": missing_meshes[:200],
        "level": editor_world().get_path_name(),
        "project_dir": os.path.abspath(unreal.Paths.project_dir()),
    }


def playtest(
    folder: str,
    marker: str,
    seconds: float = 20.0,
    rate: float = 8.0,
    size: tuple[int, int] = (960, 540),
    start: list[float] | None = None,
    commands: list[str] | None = None,
) -> dict:
    """Play the open level in the editor for `seconds`, walking the player, and take pictures from its camera.

    A scenario is where the player starts (`start`, a world location it is moved to as play begins)
    and the console commands run in the play world as it begins (`commands`: a cheat, a time dilation,
    a variable a test needs), so the same playtest can be run again after a fix. Returns at once; the
    pictures are `<folder>/<n>.png`, and `marker` gets the outcome, the frame rate measured, and how far
    the player travelled when it ends.

    Raises:
        RuntimeError: a playtest or a play session runs already.
    """
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if PLAYING or level.is_in_play_in_editor():
        raise RuntimeError("The editor is playing already; wait for that to end.")
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(marker):
        os.remove(marker)
    state: dict = {
        "began": None, "deltas": [], "shots": 0, "next": 0.5, "stuck": 0.0, "error": "", "camera": None, "captured": False,
        "elapsed": 0.0, "set_up": False, "travelled": 0.0, "last": None, "ran": [],
    }
    # A scene capture placed in the level before it plays, which Play In Editor copies into the play world with
    # everything else (a transient one is not copied), and removed when the playtest ends
    target = unreal.RenderingLibrary.create_render_target2d(editor_world(), size[0], size[1], unreal.TextureRenderTargetFormat.RTF_RGBA8)
    placed = actors().spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, -100000), unreal.Rotator(0, 0, 0))
    placed.set_editor_property("tags", [unreal.Name(CAPTURE_TAG)])
    placed_component = placed.get_editor_property("capture_component2d")
    placed_component.set_editor_property("texture_target", target)
    placed_component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    placed_component.set_editor_property("capture_every_frame", False)

    def finish(success: bool) -> None:
        """End the play session; the rest waits until it has ended (`close`), when the level can be changed again."""
        if state.get("ending"):
            return
        state.update(ending=True, success=success, ended_at=time.monotonic())
        if level.is_in_play_in_editor():
            level.editor_request_end_play()

    def close() -> None:
        """Remove the placed capture, stop ticking, and write the outcome and the frame rate to the marker."""
        unreal.unregister_slate_post_tick_callback(PLAYING["handle"])
        PLAYING.clear()
        try:
            actors().destroy_actor(placed)
        except Exception as error:  # say so rather than leave it unremarked in the level
            state["error"] = state["error"] or f"The placed capture could not be removed: {error}"
        deltas = state["deltas"][5:] or state["deltas"]
        fps = [1.0 / d for d in deltas if d > 0]
        low = sorted(fps)[: max(1, len(fps) // 100)] if fps else [0.0]
        outcome = {
            "success": state["success"],
            "pictures": state["shots"],
            "rate": rate,
            # How many pictures a second were taken in fact, which the video plays at so its speed is true
            "actual_rate": round(state["shots"] / max(state["elapsed"] - 0.5, 1.0), 2),
            "average_fps": round(sum(fps) / len(fps), 1) if fps else 0.0,
            "low_fps": round(sum(low) / len(low), 1),
            "error": state["error"],
            "travelled_m": round(state["travelled"] / 100.0, 1),
            "commands_run": state["ran"],
        }
        with open(f"{marker}.part", "w") as written:
            json.dump(outcome, written)
        os.replace(f"{marker}.part", marker)

    def tick(delta: float) -> None:
        if state.get("ending"):
            # The play world is torn down over a few frames; the level can be changed only after
            if not level.is_in_play_in_editor() or time.monotonic() - state["ended_at"] > 30:
                close()
            return
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if world is None:
                if state["began"] is None and time.monotonic() - PLAYING["asked"] > 60:
                    state["error"] = "The level did not start playing within a minute."
                    finish(False)
                return
            now = time.monotonic()
            if state["began"] is None:
                state["began"] = now
            elapsed = now - state["began"]
            state["elapsed"] = elapsed
            if not state["captured"]:
                # A frame after a picture carries the picture's own cost, which the game's frame rate does not
                state["deltas"].append(delta)
            state["captured"] = False
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            controller = unreal.GameplayStatics.get_player_controller(world, 0)
            if pawn is not None and controller is not None and not state["set_up"]:
                state["set_up"] = True
                if start:
                    pawn.set_actor_location(unreal.Vector(*start), False, True)
                for command in commands or []:
                    unreal.SystemLibrary.execute_console_command(world, command, controller)
                    state["ran"].append(command)
            if pawn is not None:
                here = pawn.get_actor_location()
                if state["last"] is not None:
                    state["travelled"] += (here - state["last"]).length()
                state["last"] = here
            if pawn is not None and controller is not None:
                rotation = controller.get_control_rotation()
                forward = unreal.MathLibrary.get_forward_vector(unreal.Rotator(0, 0, rotation.yaw))
                pawn.add_movement_input(forward, 1.0, False)
                speed = pawn.get_velocity().length()
                state["stuck"] = state["stuck"] + delta if elapsed > 1.0 and speed < 30.0 else 0.0
                if state["stuck"] > 0.6 or (int(elapsed) % 6 == 5 and int(elapsed - delta) % 6 == 4):
                    controller.set_control_rotation(unreal.Rotator(rotation.roll, rotation.pitch, rotation.yaw + 75.0))
                    state["stuck"] = 0.0
            if state["camera"] is None:
                copies = unreal.GameplayStatics.get_all_actors_with_tag(world, CAPTURE_TAG)
                state["camera"] = copies[0] if copies else False
            if elapsed >= state["next"]:
                manager = unreal.GameplayStatics.get_player_camera_manager(world, 0)
                if state["camera"]:
                    # The copy in the play world, aimed along the player's camera
                    state["camera"].set_actor_location_and_rotation(manager.get_camera_location(), manager.get_camera_rotation(), False, True)
                    component = state["camera"].get_editor_property("capture_component2d")
                    component.set_editor_property("fov_angle", manager.get_fov_angle())
                    component.capture_scene()
                    unreal.RenderingLibrary.export_render_target(world, component.get_editor_property("texture_target"), folder, f"{state['shots']:04d}.png")
                    state["next"] = max(state["next"] + 1.0 / rate, elapsed)
                    state["captured"] = True
                else:
                    # No copy reached the play world: the play viewport's screenshot, which stalls the editor, so seldom
                    unreal.AutomationLibrary.take_high_res_screenshot(size[0], size[1], f"{folder}/{state['shots']:04d}.png")
                    state["next"] += 2.0
                state["shots"] += 1
            if elapsed >= seconds:
                finish(True)
        except Exception as error:
            state["error"] = f"{type(error).__name__}: {error}"
            finish(False)

    PLAYING["asked"] = time.monotonic()
    PLAYING["handle"] = unreal.register_slate_post_tick_callback(tick)
    failing = play_past_blueprint_errors()
    level.editor_request_begin_play()
    return {"level": editor_world().get_path_name(), "seconds": seconds, "rate": rate, "blueprints_with_errors": failing}


def play() -> dict:
    """Start Play In Editor on the open level for the person in the Unreal view, and return at once.

    The play session runs in the level viewport the editor streams, so the
    person controls the player there; nothing drives it, unlike a playtest.
    Blueprints that do not compile are played past, as a person's "play
    anyway" would (`play_past_blueprint_errors`), and named. `play_state`
    says when the player is in control.
    """
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if PLAYING or level.is_in_play_in_editor():
        return {"already_playing": True, "blueprints_with_errors": []}
    failing = play_past_blueprint_errors()
    level.editor_request_begin_play()
    return {"already_playing": False, "blueprints_with_errors": failing, "level": editor_world().get_path_name()}


def play_state() -> dict:
    """Whether a play session runs, and whether its first player controls a pawn: the game is playable."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if world is None:
        return {"playing": False, "controlled": False}
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    controller = unreal.GameplayStatics.get_player_controller(world, 0)
    controlled = pawn is not None and controller is not None and controller.get_controlled_pawn() == pawn
    return {"playing": True, "controlled": controlled, "pawn": pawn.get_class().get_name() if pawn is not None else None}


def keep(end_play: bool = True) -> dict:
    """Save every change the editor holds unsaved, and say which project and level are open.

    Run as the session ends (`selkies-modal-keep`), so that the next session
    reopens the project on the same level with nothing lost (`unreal/autostart`),
    and before a web publish (`web_publish.py`). A level that was never saved
    has no file to go to, and saving it under one would ask where, so it is
    saved under `/Game/Moody/Kept` with the time in its name, and that is the
    level the next session opens. The editor saves nothing while a play session
    runs, so the answer says one runs (`playing`, with the `project`); with
    `end_play` it is also asked to end, and the caller asks again once it has,
    while a publish leaves the person's play session running.
    """
    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if level_editor.is_in_play_in_editor():
        if end_play:
            level_editor.editor_request_end_play()
        return {"playing": True, "project": unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())}
    world = editor_world()
    level = world.get_path_name().split(".", 1)[0]
    if not level.startswith("/Game/"):
        level = f"{ROOT}/Kept/{time.strftime('Untitled_%Y%m%d_%H%M%S')}"
        if not unreal.EditorLoadingAndSavingUtils.save_map(world, level):
            raise RuntimeError(f"the untitled level could not be saved as {level}")
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("the editor did not save every changed asset; its log says which")
    return {"project": unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path()), "level": level}


def quit_editor() -> dict:
    """Have the editor quit once this call has answered, as closing its window does."""
    unreal.SystemLibrary.quit_editor()
    return {"quitting": True}


def project_dir() -> dict:
    """The open project's folder on this machine."""
    return {"project_dir": os.path.abspath(unreal.Paths.project_dir())}


def take_in(folders: list[str], asset: str) -> dict:
    """Have the asset registry read new files under `folders`, then load `asset`; says what it is, or why it did not load."""
    if folders:
        registry().scan_paths_synchronous(folders, True)
    path = asset if "." in asset.rsplit("/", 1)[-1] else f"{asset}.{asset.rsplit('/', 1)[-1]}"
    loaded = unreal.load_asset(path)
    if loaded is None:
        found = registry().get_assets_by_path(asset, True)
        return {"loaded": None, "assets_in_folder": len(found), "note": "a folder, or an asset Unreal could not load; the editor's log says why"}
    return {"loaded": loaded.get_path_name(), "class": loaded.get_class().get_name()}


def sequence_range(sequence: str) -> dict:
    """A sequence's playback range, first frame and the one after its last, and its middle frame."""
    source = load(sequence)
    start, end = source.get_playback_start(), source.get_playback_end()
    return {"start": start, "end": end, "middle_frame": (start + end) // 2}


TOOLS = {
    "keep": keep,
    "quit_editor": quit_editor,
    "project_dir": project_dir,
    "take_in": take_in,
    "sequence_range": sequence_range,
    "catalog": catalog,
    "turntable": turntable,
    "anim_sheet": anim_sheet,
    "shot": shot,
    "flythrough": flythrough,
    "looks": looks,
    "import_files": import_files,
    "health": health,
    "playtest": playtest,
    "play": play,
    "play_state": play_state,
}


def run_json(tool: str, arguments: str) -> None:
    """Run a tool with its arguments as JSON, its answer or its failure printed after `RESULT_PREFIX`."""
    try:
        answer = TOOLS[tool](**json.loads(arguments))
    except Exception as error:  # every failure is the caller's to report, in the editor's words
        answer = {"error": f"{type(error).__name__}: {error}"}
    print(RESULT_PREFIX + json.dumps(answer))
