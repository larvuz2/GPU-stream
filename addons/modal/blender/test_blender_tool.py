# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-blender-tool` (`blender_tool.py`), its arithmetic alone and its tools in a real Blender.

The first tests need no Blender: the estimate of a full render, the frames
called odd, the folder a stopped render takes up again, the looks a command
line names, and the passes of a glimpse (`moody_blender.in_levels`, loaded
with a stand-in for `bpy`).

The rest run the tool as the agent does, as a command on a saved file, with
Blender for real (`BLENDER`, else `blender` on the path; they skip, saying so,
where there is none) and a project folder of their own. The file they render
is built by that Blender: a floor, a monkey, two cameras, and a red box that
falls into view as a rigid body that is not baked, so a frame late in its
range shows the box only where the simulation was stepped through. A second
file holds what a first one seldom does: a red brick that is in the scene
only as an instance of its collection, and two cameras whose names read
alike as file names. A third is a post a camera stands too near to hold,
with no light of its own.

Run with `BLENDER=/path/to/blender pytest addons/modal/blender`.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image, ImageChops, ImageStat  # noqa: E402

HERE = Path(__file__).resolve().parent
TOOL = HERE / "blender_tool.py"
spec = importlib.util.spec_from_file_location("blender_tool", TOOL)
blender_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(blender_tool)

SCENE = """
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y, scene.render.fps = 1280, 720, 24
scene.frame_start, scene.frame_end = 1, 24
scene.cycles.samples = 64
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("World")
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.6, 1)
scene.world = world

def colored(name, color):
    material = bpy.data.materials.new(name)
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = color
    return material

bpy.ops.mesh.primitive_plane_add(size=12)
bpy.context.object.name = "Floor"
bpy.context.object.data.materials.append(colored("Gray", (0.5, 0.5, 0.5, 1)))
bpy.ops.rigidbody.object_add(type="PASSIVE")
bpy.ops.mesh.primitive_monkey_add(size=1.2, location=(-1.2, 0, 0.7))
bpy.context.object.name = "Monkey"
bpy.context.object.data.materials.append(colored("Blue", (0.1, 0.2, 0.8, 1)))
bpy.ops.mesh.primitive_cube_add(size=1, location=(1.2, 0, 3.5))
bpy.context.object.name = "Faller"
bpy.context.object.data.materials.append(colored("Red", (1, 0, 0, 1)))
bpy.ops.rigidbody.object_add(type="ACTIVE")
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(40), 0, math.radians(30)))
bpy.context.object.data.energy = 3
for name, location, rotation in (("Wide", (0, -7, 2.2), (78, 0, 0)), ("Top", (0, 0, 9), (0, 0, 0))):
    bpy.ops.object.camera_add(location=location, rotation=[math.radians(angle) for angle in rotation])
    bpy.context.object.name = name
scene.camera = bpy.data.objects["Wide"]
scene.timeline_markers.new("Cut", frame=1).camera = scene.camera
bpy.ops.mesh.primitive_cube_add(location=(60, 0, 0))
bpy.context.object.name = "Spare"
stored = bpy.data.collections.new("Stored")
scene.collection.children.link(stored)
stored.objects.link(bpy.context.object)
scene.collection.objects.unlink(bpy.context.object)
stored.hide_render = True
import os, wave
tone = os.path.join(os.path.dirname(PATH), "tone.wav")
with wave.open(tone, "wb") as out:
    out.setnchannels(1), out.setsampwidth(2), out.setframerate(8000)
    out.writeframes(b"".join(int(8000 * math.sin(n / 4)).to_bytes(2, "little", signed=True) for n in range(8000)))
scene.sequence_editor_create().strips.new_sound("Tone", tone, channel=1, frame_start=1)
bpy.ops.wm.save_as_mainfile(filepath=PATH)
"""

BROKEN = """
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
world = bpy.data.worlds.new("World")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
scene.world = world
fan = bpy.data.meshes.new("Fan")
fan.from_pydata([(0, 0, 0), (0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0)], [], [(0, 1, 2), (0, 1, 3), (0, 1, 4)])
scene.collection.objects.link(bpy.data.objects.new("Fan", fan))
bpy.ops.mesh.primitive_cylinder_add(vertices=12)
bpy.context.object.name = "Can"
bpy.context.object.scale = (1, 1, 3)
bpy.context.object.modifiers.new("Smooth", "SUBSURF")
material = bpy.data.materials.new("Label")
picture = material.node_tree.nodes.new("ShaderNodeTexImage")
picture.image = bpy.data.images.new("label", 8, 8)
picture.image.source = "FILE"
picture.image.filepath = "//not-here/label.png"
bpy.context.object.data.materials.append(material)
bpy.ops.mesh.primitive_cube_add()
bpy.context.object.name = "Smoke"
bpy.context.object.modifiers.new("Fluid", "FLUID").fluid_type = "DOMAIN"
bpy.ops.wm.save_as_mainfile(filepath=PATH)
"""

INSTANCED = """
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 640, 360
scene.cycles.samples = 8
world = bpy.data.worlds.new("World")
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.6, 1)
scene.world = world
red = bpy.data.materials.new("Red")
red.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 0, 0, 1)
bpy.ops.mesh.primitive_cube_add(size=2, location=(5, 0, 0))
brick = bpy.context.object
brick.name = "Brick"
brick.data.materials.append(red)
kit = bpy.data.collections.new("Kit")
kit.objects.link(brick)
scene.collection.objects.unlink(brick)
copy = bpy.data.objects.new("Copy", None)
copy.instance_type, copy.instance_collection, copy.location = "COLLECTION", kit, (10, 0, 3)
scene.collection.objects.link(copy)
for name in ("Cam A", "Cam-A"):
    bpy.ops.object.camera_add(location=(15, -9, 4), rotation=(math.radians(84), 0, 0))
    bpy.context.object.name = name
scene.camera = bpy.data.objects["Cam A"]
bpy.ops.wm.save_as_mainfile(filepath=PATH)
"""

# A tall post a level camera stands too near to hold, on a wide ground
TALL = """
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 640, 360
scene.cycles.samples = 8
bpy.ops.mesh.primitive_plane_add(size=60)
bpy.context.object.name = "Ground"
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 5))
bpy.context.object.name, bpy.context.object.scale = "Post", (1, 1, 10)
bpy.ops.object.camera_add(location=(0, -12, 2), rotation=(math.radians(90), 0, 0))
scene.camera = bpy.context.object
bpy.ops.wm.save_as_mainfile(filepath=PATH)
"""


def picture(path: Path, level: int) -> dict:
    """A plain gray frame of a clip, as the tool lists its shots."""
    Image.new("L", (64, 36), level).save(path)
    return {"label": int(path.stem), "file": str(path)}


def test_a_full_render_is_estimated_from_a_frame_cut_short_at_its_size_and_what_happens_once_is_counted_once() -> None:
    report = {
        "size": [640, 360], "samples": 16, "full": {"size": [1280, 720], "samples": 128},
        "shots": [{"seconds": 2.0, "before": 1.5}, {"seconds": 4.0, "before": 0.2}],
        "timed": {"seconds": 3.0, "before": 0.5, "samples": 28, "sample_seconds": 0.05},
    }
    assert blender_tool.final_seconds(report, 10, 4.0) == pytest.approx(4.0 + 1.0 + 10 * (3.0 + 100 * 0.05)), "the scene is built once; each frame is the timed one and its 100 samples more"
    assert blender_tool.final_seconds({**report, "full": {"size": [1280, 720], "samples": 20}}, 1, 0.0) == pytest.approx(1.0 + 3.0), "a frame that took all its samples in the time is a whole frame"
    drawn = {**report, "shots": [{"seconds": 2.0, "before": None}], "timed": {"seconds": 3.0, "before": None}}
    assert blender_tool.final_seconds(drawn, 1, 0.5) == 0.5 + 2.0 * 32, "a render that counted no samples is scaled whole: four times the pixels, eight times the samples"


def test_a_frame_unlike_both_its_neighbors_is_odd_and_a_cut_is_not(tmp_path: Path) -> None:
    flash = [picture(tmp_path / f"{n}.png", 200 if n == 3 else 60 + n) for n in range(1, 7)]
    assert blender_tool.odd_frames(flash) == [3]
    cut = [picture(tmp_path / f"{n}.png", 60 + n if n < 4 else 180 + n) for n in range(1, 7)]
    assert blender_tool.odd_frames(cut) == []
    slight = [picture(tmp_path / f"{n}.png", 116 if n == 3 else 94 + 3 * n) for n in range(1, 7)]
    assert blender_tool.odd_frames(slight) == [3], "through motion, a frame further from both neighbors than they are from each other"


def test_a_stopped_full_render_keeps_its_frames_only_for_the_file_and_command_that_made_them(tmp_path: Path) -> None:
    file = tmp_path / "scene.blend"
    file.write_bytes(b"one")
    folder = tmp_path / "scene-final"
    assert not blender_tool.fresh(folder, file, {"camera": "Wide"}), "a first render has nothing to keep"
    (folder / "frame_0001.png").write_bytes(b"frame")
    assert blender_tool.fresh(folder, file, {"camera": "Wide"}) and (folder / "frame_0001.png").exists()
    assert not blender_tool.fresh(folder, file, {"camera": "Top"}) and not (folder / "frame_0001.png").exists(), "another command starts over"
    (folder / "frame_0001.png").write_bytes(b"frame")
    file.write_bytes(b"saved again")
    assert not blender_tool.fresh(folder, file, {"camera": "Top"}) and not (folder / "frame_0001.png").exists(), "so does a file saved since"


def test_looks_are_moods_by_name_blender_s_own_looks_exposures_and_temperatures_and_four_moods_for_nothing() -> None:
    asked = blender_tool.variants(SimpleNamespace(looks="noir, AgX - Base Contrast", exposures="-1,0.5", temperatures="4000"))
    assert [look["label"] for look in asked] == ["noir", "AgX - Base Contrast", "-1 stops", "+0.5 stops", "4000 K"]
    assert asked[0]["set"] == blender_tool.MOODS["noir"] and asked[1]["set"] == {"look": "AgX - Base Contrast"}
    assert asked[3]["set"] == {"exposure": 0.5} and asked[4]["set"]["white_balance_temperature"] == 4000
    unasked = blender_tool.variants(SimpleNamespace(looks=None, exposures=None, temperatures=None))
    assert [look["label"] for look in unasked] == list(blender_tool.DEFAULT_MOODS)


def test_a_black_picture_reads_as_black_and_a_white_one_as_clipped(tmp_path: Path) -> None:
    Image.new("RGB", (8, 8), (0, 0, 0)).save(tmp_path / "black.png")
    Image.new("RGB", (8, 8), (255, 255, 255)).save(tmp_path / "white.png")
    assert blender_tool.brightness(tmp_path / "black.png") == {"mean": 0.0, "clipped": 0.0, "black": 1.0}
    assert blender_tool.brightness(tmp_path / "white.png") == {"mean": 1.0, "clipped": 1.0, "black": 0.0}
    assert blender_tool.brightness(tmp_path / "black.png")["mean"] < blender_tool.DARK


def test_a_glimpse_s_passes_are_each_evenly_spaced_and_together_every_shot_once(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("numpy")
    monkeypatch.setitem(sys.modules, "bpy", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "OpenImageIO", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "mathutils", SimpleNamespace(Matrix=None, Vector=None))
    inside = importlib.util.spec_from_file_location("moody_blender", HERE / "moody_blender.py")
    moody_blender = importlib.util.module_from_spec(inside)
    inside.loader.exec_module(moody_blender)
    for count in (1, 2, 7, 24, 97):
        levels = moody_blender.in_levels(count)
        assert sorted(index for level in levels for index in level) == list(range(count))
        assert len(levels[0]) <= moody_blender.COARSEST
        done: list[int] = []
        for level in levels:
            done = sorted(done + level)
            assert len({later - earlier for earlier, later in zip(done, done[1:])}) <= 1, f"{count} shots, after a pass: {done}"


@pytest.fixture(scope="session")
def machine(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """A machine's worth of what the tool reaches: Blender and the project folder's finder on a path, and files built once."""
    found = os.environ.get("BLENDER") or shutil.which("blender")
    if found is None:
        pytest.skip("no Blender: set BLENDER to a Blender 5.2 binary, or put blender on the path")
    if shutil.which("ffmpeg") is None:
        pytest.skip("no ffmpeg, which makes the clips")
    pytest.importorskip("numpy")
    root = tmp_path_factory.mktemp("machine")
    (root / "bin").mkdir()
    (root / "bin" / "blender").symlink_to(Path(found).resolve())
    finder = root / "bin" / "selkies-modal-project"
    finder.write_text(f"#!/bin/sh\necho {root / 'project'}\n")
    finder.chmod(0o755)
    env = {**os.environ, "PATH": f"{root / 'bin'}:{os.environ['PATH']}"}
    files = {}
    for name, script in (("scene", SCENE), ("broken", BROKEN), ("instanced", INSTANCED), ("tall", TALL)):
        files[name] = root / "project" / f"{name}.blend"
        files[name].parent.mkdir(exist_ok=True)
        built = subprocess.run(["blender", "-b", "--python-exit-code", "1", "--python-expr", f"PATH = {str(files[name])!r}\n{script}"], env=env, capture_output=True, text=True)
        assert built.returncode == 0 and files[name].is_file(), built.stdout[-800:] + built.stderr[-400:]
    return SimpleNamespace(env=env, renders=root / "project" / "renders", **files)


def tool(machine: SimpleNamespace, *arguments: object, status: int = 0) -> dict | str:
    """Run the tool as a command: the report on its last line, or what it said where it was expected to refuse."""
    ran = subprocess.run([sys.executable, str(TOOL), *map(str, arguments)], env=machine.env, capture_output=True, text=True, timeout=600)
    assert ran.returncode == status, ran.stderr[-800:]
    return json.loads(ran.stdout.strip().splitlines()[-1]) if status == 0 else ran.stderr


def stopped(machine: SimpleNamespace, *arguments: object, status: int) -> dict:
    """The report a command printed although it ended with `status`."""
    ran = subprocess.run([sys.executable, str(TOOL), *map(str, arguments)], env=machine.env, capture_output=True, text=True, timeout=600)
    assert ran.returncode == status, ran.stderr[-800:]
    return json.loads(ran.stdout.strip().splitlines()[-1])


def apart(one: str | Path, other: str | Path) -> float:
    """How unlike two pictures of one size are: the mean difference of their pixels, of 255."""
    with Image.open(one) as first, Image.open(other) as second:
        return sum(ImageStat.Stat(ImageChops.difference(first.convert("RGB"), second.convert("RGB"))).mean) / 3


def streams(video: str | Path) -> list[str]:
    """The kinds of stream a video holds, in order."""
    return subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True
    ).stdout.split()


def red_share(picture: str | Path) -> float:
    """The share of a picture's pixels that are plainly red."""
    with Image.open(picture) as opened:
        red, green, blue = opened.convert("RGB").split()
    redder = ImageChops.subtract(red, ImageChops.lighter(green, blue)).histogram()
    return sum(redder[81:]) / sum(redder)


def test_a_glimpse_is_smaller_and_quicker_than_the_full_render_it_estimates_and_leaves_the_file_as_it_was(machine: SimpleNamespace) -> None:
    before = hashlib.sha256(machine.scene.read_bytes()).hexdigest()
    made = tool(machine, "render", machine.scene)
    assert made["preset"] == "glimpse" and (made["final"]["size"], made["final"]["samples"]) == ([1280, 720], 64)
    assert made["size"] == [640, 360] and made["samples"] < made["final"]["samples"]
    with Image.open(made["picture"]) as shown:
        assert list(shown.size) == made["size"]
    assert Path(made["picture"]).parent == machine.renders
    assert made["final_render_minutes"] >= 1 and made["final_render_seconds"] > made["render_seconds"]
    assert made["brightness"]["mean"] > blender_tool.DARK and "warning" not in made
    assert hashlib.sha256(machine.scene.read_bytes()).hexdigest() == before


def test_a_frame_late_in_a_simulation_that_is_not_baked_shows_it_stepped_through(machine: SimpleNamespace) -> None:
    start = tool(machine, "render", machine.scene, "--frame", 1, "--name", "start")
    assert "simulation" not in start and red_share(start["picture"]) == 0, "the box starts above what the camera sees"
    late = tool(machine, "render", machine.scene, "--frame", 24, "--name", "late")
    assert late["simulation"]["stepped_from"] == 1 and late["simulation"]["to"] == 24
    assert red_share(late["picture"]) > 0.005, "the box has fallen into view"


def test_a_clip_s_glimpse_that_does_not_fit_its_time_is_an_evenly_spaced_flipbook_that_says_so(machine: SimpleNamespace) -> None:
    made = tool(machine, "render", machine.scene, "--animation", "--within", 0.01, "--name", "clip")
    assert made["of_frames"] == 24 and 1 < made["frames"] < 24 and made["every"] > 1 and "flipbook" in made["note"]
    kept = sorted(int(path.stem.split("_")[-1]) for path in Path(made["frames_folder"]).glob("frame_*.png"))
    assert kept == list(range(1, 25, made["every"]))
    assert Path(made["video"]).stat().st_size > 0 and made["fps"] == pytest.approx(24 / made["every"])
    assert red_share(Path(made["frames_folder"]) / f"frame_{kept[-1]:04d}.png") > 0.005, "frames rendered out of order are still simulated in order"
    assert "sound" not in made and streams(made["video"]) == ["video"], "a flipbook leaves frames out, so the file's sound would not fit it"
    assert made["final_render_seconds"] > made["render_seconds"]


def test_a_turntable_turns_what_was_named_before_the_file_s_camera_and_an_orbit_brings_its_own(machine: SimpleNamespace) -> None:
    turned = tool(machine, "turntable", machine.scene, "Monkey", "--seconds", 0.5, "--within", 0.01)
    assert turned["camera"] == "Wide" and turned["fitted_to"] == ["Monkey"]
    frames = sorted(Path(turned["frames_folder"]).glob("frame_*.png"))
    assert len(frames) > 1 and apart(frames[0], frames[1]) > 0.2, "the monkey faces another way"
    circled = tool(machine, "orbit", machine.scene, "--target", "Monkey", "--seconds", 0.5, "--within", 0.01)
    assert circled["camera"] == "Moody orbit" and circled["camera_distance"] > circled["radius"]
    around_all = tool(machine, "orbit", machine.scene, "--seconds", 0.5, "--within", 0.01, "--name", "all")
    assert "Spare" not in around_all["fitted_to"] and around_all["radius"] < 30, "what a hidden collection stores, 60 m off, is not filmed"
    instance = tool(machine, "orbit", machine.instanced, "--target", "Copy", "--seconds", 0.3, "--within", 0.01)
    assert instance["fitted_to"] == ["Copy"] and 1 < instance["radius"] < 3, "the brick is 2 m a side"
    assert red_share(sorted(Path(instance["frames_folder"]).glob("frame_*.png"))[0]) > 0.05, "the camera circles the brick where the instance puts it"
    assert "Moody" not in subprocess.run(
        ["blender", "-b", str(machine.scene), "--python-expr", "import bpy; print('NAMES', sorted(o.name for o in bpy.data.objects))"],
        env=machine.env, capture_output=True, text=True,
    ).stdout.split("NAMES", 1)[1], "neither the pivot nor the camera is saved into the file"


def test_looks_are_saves_of_one_render_and_one_this_blender_cannot_set_is_skipped(machine: SimpleNamespace) -> None:
    made = tool(machine, "looks", machine.scene, "--looks", "as it is,High Contrast,No Such Look", "--exposures", "-1.5,1.5")
    by_label = {look["label"]: look for look in made["looks"]}
    assert "skipped" in by_label["No Such Look"] and "picture" not in by_label["No Such Look"]
    assert apart(by_label["as it is"]["picture"], by_label["+1.5 stops"]["picture"]) > 5
    assert apart(by_label["as it is"]["picture"], by_label["High Contrast"]["picture"]) > 0.5
    assert by_label["+1.5 stops"]["set"] == {"exposure": 1.5} and made["own"]["view_transform"] == "Standard"
    assert by_label["-1.5 stops"]["brightness"]["mean"] < by_label["as it is"]["brightness"]["mean"] < by_label["+1.5 stops"]["brightness"]["mean"]
    with Image.open(made["picture"]) as sheet:
        assert sheet.size == (2 * made["size"][0], 2 * made["size"][1]), "four looks, two to a row"


def test_every_camera_of_the_file_is_on_one_labeled_sheet_whichever_one_its_markers_name(machine: SimpleNamespace) -> None:
    made = tool(machine, "cameras", machine.scene)
    assert [entry["name"] for entry in made["pictures"]] == ["Top", "Wide"]
    assert apart(made["pictures"][0]["picture"], made["pictures"][1]["picture"]) > 1, "the marker's camera did not take both over"
    named = tool(machine, "render", machine.scene, "--camera", "Top", "--name", "../Top View")
    assert named["camera"] == "Top" and Path(named["picture"]) == machine.renders / "top-view-glimpse.png", "a name is made a file name, inside renders/"
    alike = tool(machine, "cameras", machine.instanced)
    assert [entry["name"] for entry in alike["pictures"]] == ["Cam A", "Cam-A"]
    assert len({entry["picture"] for entry in alike["pictures"]}) == 2, "names that read alike as file names keep a picture each"
    with Image.open(made["picture"]) as sheet:
        assert sheet.size[0] == 2 * made["size"][0]


def test_a_sheet_is_frames_evenly_spaced_over_the_range_with_the_simulation_stepped_through(machine: SimpleNamespace) -> None:
    made = tool(machine, "sheet", machine.scene, "--count", 4)
    assert [entry["name"] for entry in made["pictures"]] == ["1", "9", "16", "24"] and "final_render_minutes" not in made
    assert red_share(made["pictures"][0]["picture"]) == 0 and red_share(made["pictures"][-1]["picture"]) > 0.005, "the box has fallen by the last frame"
    with Image.open(made["picture"]) as sheet:
        assert sheet.size[0] == 4 * made["size"][0], "four frames to a row"


def test_clay_and_hiding_change_what_is_drawn_and_a_black_picture_says_so(machine: SimpleNamespace) -> None:
    clay = tool(machine, "render", machine.scene, "--frame", 24, "--clay", "--name", "clay")
    hidden = tool(machine, "render", machine.scene, "--frame", 24, "--hide", "Faller", "--name", "hidden")
    assert red_share(clay["picture"]) == 0 and red_share(hidden["picture"]) == 0, "the red box is gray in clay and left out when hidden"
    assert apart(clay["picture"], hidden["picture"]) > 1, "hiding keeps the materials clay takes away"
    black = tool(machine, "render", machine.scene, "--exposure", -30, "--name", "black")
    assert black["brightness"]["mean"] < blender_tool.DARK < hidden["brightness"]["mean"] and "all but black" in black["warning"]


def test_a_full_clip_that_was_stopped_renders_only_the_frames_it_lacks(machine: SimpleNamespace) -> None:
    command = ("render", machine.scene, "--from", 1, "--to", 4, "--final", "--samples", 4, "--name", "resumed")
    first = tool(machine, *command)
    assert first["preset"] == "final" and first["size"] == [1280, 720] and first["frames"] == 4 and "final_render_minutes" not in first
    assert streams(first["video"]) == ["video", "audio"], "a clip of every frame carries the file's sound"
    frames = sorted(Path(first["frames_folder"]).glob("frame_*.png"))
    frames[1].rename(frames[1].with_name("writing-" + frames[1].name))  # as a render stopped while it wrote the frame leaves it
    frames[3].unlink()
    written = [frame.stat().st_mtime_ns for frame in (frames[0], frames[2])]
    again = tool(machine, *command)
    assert again["frames"] == 4 and frames[1].exists() and not list(Path(first["frames_folder"]).glob("writing-*"))
    assert [frame.stat().st_mtime_ns for frame in (frames[0], frames[2])] == written
    assert (again["every"], again["fps"]) == (1, first["fps"]) and "note" not in again, "the frames it lacked were every other one, and the clip is still every frame"
    assert tool(machine, *command)["camera"] == "Wide", "with nothing left to render it still names its camera"
    tool(machine, "render", machine.scene, "--final", "--samples", 4, "--name", "resumed")
    assert len(list(Path(first["frames_folder"]).glob("frame_*.png"))) == 4, "a full still of the same name leaves the clip its frames"


def test_health_names_what_is_wrong_with_a_file_and_no_problem_in_one_that_renders(machine: SimpleNamespace) -> None:
    sound = tool(machine, "health", machine.scene)
    assert sound["problems"] == [] and any("not baked" in note for note in sound["notes"])
    assert any("render with BLENDER_EEVEE" in note for note in sound["notes"]), "a new file names EEVEE, and the tools render with Cycles"
    found = tool(machine, "health", machine.broken)
    problems, notes, slow = (" ".join(found[part]) for part in ("problems", "notes", "slow"))
    assert all(sign in problems for sign in ("no camera", "Nothing lights", "label", "Fan has 1 edges", "smoke domain Smoke: its smoke does not render"))
    assert "Scale is not applied on Can" in notes and "No material on Fan:" in notes
    assert "Can has faces of more than four sides under Subdivision" in slow
    report = Path(found["report"]).read_text()
    assert report.startswith("# Health of broken.blend") and all(line in report for line in found["problems"])


def test_a_tool_refuses_in_a_sentence_what_the_file_does_not_have(machine: SimpleNamespace) -> None:
    assert "The file's cameras: Top, Wide" in tool(machine, "render", machine.scene, "--camera", "Side", status=1)
    assert "Nothing in the file is named 'Teapot'" in tool(machine, "turntable", machine.scene, "Teapot", status=1)
    assert "No file is at" in tool(machine, "render", machine.scene.with_name("unsaved.blend"), status=1)
    assert "--frame is a still" in tool(machine, "render", machine.scene, "--frame", 2, "--animation", status=1)
    assert "has no frames" in tool(machine, "render", machine.scene, "--from", 9, "--to", 3, status=1)
    assert "--count" in tool(machine, "sheet", machine.scene, "--count", 0, status=1)
    model = machine.scene.with_name("model.blend")
    model.write_bytes(b"glTF, under a name it is not")
    assert "is not a .blend" in tool(machine, "render", model, status=1)


BUILDING = """
import bpy, math
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
for index in range(60):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(index % 10 * 1.5, index // 10 * 1.5, 0))
    bpy.context.object.name = f"Block {index}"
    bpy.ops.object.shade_smooth()
bpy.ops.object.camera_add(location=(7, -18, 12), rotation=(math.radians(60), 0, 0))
bpy.context.scene.camera = bpy.context.object
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 12
for frame, x in ((1, 3), (12, 11)):
    bpy.context.object.location.x = x
    bpy.context.object.keyframe_insert("location", frame=frame)
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/anyone/Desktop/block.blend")
bpy.ops.export_scene.gltf(filepath="/tmp/elsewhere/block.glb")
bpy.ops.render.render(animation=True)
"""

CAR = """
import bpy
body = bpy.data.objects.new("Body", bpy.data.meshes.new("Body"))
bpy.context.collection.objects.link(body)
paint = bpy.data.materials.new("Paint")
for number, place in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)), 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.4, depth=0.3, location=(*place, 0.4), rotation=(1.5708, 0, 0))
    wheel = bpy.context.object
    wheel.name = f"Wheel {number}"
    wheel.data.materials.append(paint)
    wheel.parent = body
"""


def test_a_script_runs_on_an_empty_scene_saves_in_the_project_holds_its_render_and_shows_a_sheet_of_its_motion(machine: SimpleNamespace) -> None:
    script = machine.renders.parent / "block.py"
    script.write_text(BUILDING)
    made = tool(machine, "run", script, "--glimpse")
    project = machine.renders.parent.resolve()
    assert made["saved"] == str(project / "block.blend") and made["types"] == {"MESH": 60, "CAMERA": 1}
    assert made["frames"] == [1, 12] and made["animated"] == 1
    assert made["written"] == [str(project / "block.glb")] and (project / "block.glb").is_file()
    assert "--animation --good" in made["held"] and not list(machine.renders.glob("block-final*"))
    look = made["glimpse"]
    assert streams(look["video"]) == ["video"] and look["frames"] == 12 and Path(look["picture"]).is_file()


def test_a_script_past_its_time_is_stopped_with_what_it_made_saved_and_the_slowest_step_named(machine: SimpleNamespace) -> None:
    script = machine.renders.parent / "endless.py"
    script.write_text(
        "import bpy\nfor index in range(10**6):\n    bpy.ops.mesh.primitive_cube_add(location=(index, 0, 0))\n    bpy.ops.object.duplicate()\n"
    )
    made = stopped(machine, "run", script, "--within", 4, status=124)
    assert "Stopped at 4 s" in made["stopped"] and "bpy.ops.object.duplicate" in made["stopped"]
    assert made["objects"] > 0 and Path(made["saved"]).is_file() and made["seconds"] < 30


def test_a_script_that_raises_says_its_line_and_keeps_what_it_made(machine: SimpleNamespace) -> None:
    script = machine.renders.parent / "broken.py"
    script.write_text("import bpy\nbpy.ops.mesh.primitive_monkey_add()\nraise ValueError('no roof')\n")
    made = stopped(machine, "run", script, status=1)
    assert made["script_error"] == "line 3: ValueError: no roof" and made["objects"] == 1 and Path(made["saved"]).is_file()


def test_a_script_runs_without_the_machine_s_keys_and_tokens(machine: SimpleNamespace) -> None:
    script = machine.renders.parent / "peek.py"
    script.write_text("import os\nraise RuntimeError(str(sorted(n for n in os.environ if n.startswith('PEEK'))))\n")
    env = {**machine.env, "PEEK_API_KEY": "1", "PEEK_TOKEN": "2", "PEEK_PLAIN": "3"}
    made = stopped(SimpleNamespace(env=env), "run", script, status=1)
    assert "['PEEK_PLAIN']" in made["script_error"]


def test_a_glb_comes_back_as_a_blend_with_its_objects_parents_and_materials_and_a_picture(machine: SimpleNamespace) -> None:
    script = machine.renders.parent / "car.py"
    script.write_text(CAR)
    built = tool(machine, "run", script)
    model = machine.renders.parent / "car.glb"
    tool(machine, "convert", built["saved"], model)
    back = machine.renders.parent / "back"
    back.mkdir(exist_ok=True)
    shutil.copy(model, back / "car.glb")
    made = tool(machine, "convert", back / "car.glb", back / "car.stl", "--glimpse")
    stl, blend = made["outputs"]
    assert blend["file"] == str((back / "car.blend").resolve()) and blend["parented"] == 4 and blend["materials"] == ["Paint"]
    assert [name for name in blend["names"] if name.startswith("Wheel")] == ["Wheel 1", "Wheel 2", "Wheel 3", "Wheel 4"]
    assert stl["objects"] == 1 and "no separate objects" in stl["note"]
    assert "no camera" in made["glimpse"]["fitted"] and "no light of its own" in made["glimpse"]["fitted"]
    assert 0.25 < made["glimpse"]["brightness"]["mean"] < 0.75


def test_light_is_lent_to_a_file_without_its_own_and_written_only_into_a_copy_when_asked(machine: SimpleNamespace) -> None:
    script = machine.renders.parent / "plain.py"
    script.write_text("import bpy\nbpy.ops.mesh.primitive_monkey_add()\n")
    built = Path(tool(machine, "run", script)["saved"])
    before = built.read_bytes()
    kept = tool(machine, "light", built)
    assert "it was given" in kept["added"] and Path(kept["saved"]).name == "plain-lit.blend" and built.read_bytes() == before
    assert tool(machine, "light", kept["saved"])["saved"] == ""
    assert "fitted" not in tool(machine, "cameras", machine.scene), "a file with its own light is left as it is"


def test_a_model_is_shown_from_three_sides_on_one_sheet(machine: SimpleNamespace) -> None:
    made = tool(machine, "angles", machine.scene, "--target", "Monkey")
    assert len(made["pictures"]) == 3 and Path(made["picture"]).is_file()


def test_a_good_clip_has_every_frame_at_the_file_s_rate_made_from_a_few_rendered_ones_and_is_as_long_as_the_range(machine: SimpleNamespace) -> None:
    made = tool(machine, "render", machine.scene, "--good", "--within", 1, "--name", "fit", "--samples", 1)
    assert made["preset"] == "good" and made["video"].endswith("fit-good.mp4")
    assert (made["frames"], made["fps"], made["seconds_long"]) == (24, 24.0, 1.0)
    assert made["rendered"] + made["filled"] == 24 and made["rendered"] >= 2 and made["filled"] > 0 and "held" not in made
    assert made["size"] == [640, 360] and made["samples"] == 1, "a time nothing fits takes the smallest size"
    assert made["samples"] == 1 and "final_render_minutes" not in made
    assert streams(made["video"]) == ["video", "audio"], "a clip of the range carries the file's sound"
    refused = tool(machine, "render", machine.scene, "--good", "--frame", 3, status=1)
    assert "--good makes a clip" in refused


def test_a_clip_s_glimpse_lasts_as_long_as_the_range_it_shows(machine: SimpleNamespace) -> None:
    made = tool(machine, "render", machine.scene, "--from", 1, "--to", 23, "--within", 3, "--name", "length")
    assert made["frames"] / made["fps"] == pytest.approx(23 / 24, abs=0.01)


def test_a_full_clip_too_long_to_wait_for_stops_with_the_job_that_goes_on_from_what_it_rendered(machine: SimpleNamespace) -> None:
    arguments = ["render", machine.instanced, "--from", "1", "--to", "20000", "--final", "--samples", "1", "--name", "long"]
    refused = tool(machine, *arguments, status=1)
    assert "selkies-modal-job start long-final -- selkies-modal-blender-tool render" in refused and "minutes" in refused
    assert "1 of 20000 frames" in refused and len(list((machine.renders / "long-final").glob("frame_*.png"))) == 1


def test_a_camera_that_cuts_the_subject_off_is_named_and_a_wider_lens_holds_it_for_that_render(machine: SimpleNamespace) -> None:
    before = hashlib.sha256(machine.tall.read_bytes()).hexdigest()
    near = tool(machine, "render", machine.tall)
    assert near["cut_off"] == "the top of Post is above the picture"
    assert "no light of its own" in near["fitted"] and near["brightness"]["mean"] > blender_tool.DARK, "a file with no light is lent one"
    whole = tool(machine, "render", machine.tall, "--whole", "--name", "whole")
    assert "cut_off" not in whole and "widened from" in whole["widened"]
    assert hashlib.sha256(machine.tall.read_bytes()).hexdigest() == before


def test_a_glb_leaves_the_scene_s_cameras_and_lights_out_unless_asked(machine: SimpleNamespace) -> None:
    plain = tool(machine, "convert", machine.scene, machine.renders / "plain.glb")["outputs"][0]
    assert plain["cameras"] == [] and "LIGHT" not in plain["types"] and "--cameras --lights" in plain["note"]
    asked = tool(machine, "convert", machine.scene, machine.renders / "asked.glb", "--cameras", "--lights")["outputs"][0]
    assert asked["cameras"] and asked["types"]["LIGHT"] == 1


MERGED = """
import sys, bpy
sys.path[:0] = [PATH, PATH + "/.."]
import moody_blender
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def box(name, material=None):
    bpy.ops.mesh.primitive_cube_add()
    thing = bpy.context.object
    thing.name = name
    if material:
        thing.data.materials.append(material)
    return thing

def reading(node):
    material = bpy.data.materials.new(node)
    tree = material.node_tree.nodes.new(node)
    if node == "ShaderNodeGroup":
        tree.node_tree = bpy.data.node_groups.new("Inside", "ShaderNodeTree")
    return material

box("Plain")
box("Other")
box("Painted").data.color_attributes.new("Paint", "FLOAT_COLOR", "POINT")
box("Colored", reading("ShaderNodeVertexColor"))
box("Grouped", reading("ShaderNodeGroup"))
box("Aimed")
box("Focused")
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
camera.constraints.new("TRACK_TO").target = scene.objects["Aimed"]
camera.data.dof.focus_object = scene.objects["Focused"]
moody_blender.merge_still(scene, 0)
print("LEFT", ",".join(sorted(thing.name for thing in scene.objects if thing.type == "MESH")))
"""


TURNING = """
import sys, math, bpy, numpy as np
sys.path[:0] = [PATH, PATH + "/.."]
import moody_blender
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples = 320, 180, 4
world = scene.world = bpy.data.worlds.new("Sky")
tree = world.node_tree
place = tree.nodes.new("ShaderNodeTexCoord")
waves = tree.nodes.new("ShaderNodeTexGradient")
tree.links.new(place.outputs["Generated"], waves.inputs["Vector"])
ramp = tree.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.1, 0.2, 0.5, 1), (0.8, 0.8, 0.9, 1)
tree.links.new(waves.outputs["Fac"], ramp.inputs["Fac"])
tree.links.new(ramp.outputs["Color"], tree.nodes["Background"].inputs["Color"])
bpy.ops.mesh.primitive_plane_add(size=8)
dark = bpy.data.materials.new("Dark")
dark.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1)
bpy.context.object.data.materials.append(dark)
bpy.context.object.pass_index = 1
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (0, -9, 3)
layer = bpy.context.view_layer
layer.use_pass_z = layer.use_pass_position = layer.use_pass_object_index = True

def aim(turn):
    camera.rotation_euler = (math.radians(78), 0, math.radians(turn))
    layer.update()
    lens = camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=320, y=180)
    return np.array(lens @ camera.matrix_world.normalized().inverted())

def shot(turn):
    view = aim(turn)
    scene.render.filepath = FOLDER + "/shot.png"
    bpy.ops.render.render(write_still=True)
    found = moody_blender.passes_of(scene, FOLDER + "/passes.exr")
    picture = moody_blender.read_picture(scene.render.filepath)
    return view, picture, found

sky = moody_blender.backdrop(scene, FOLDER)
keys = []
for turn in (-14, 14):
    view, picture, found = shot(turn)
    ids = np.rint(found["Object Index"][..., 0]).astype(np.int32)
    keys.append(moody_blender.between.Key(picture, found["Depth"][..., 0], found["Position"], ids, view, np.array(camera.location)))
view, truth, found = shot(0)
made = moody_blender.between.between(keys[0], keys[1], moody_blender.between.Pose(view), moody_blender.between.Pose(view), 0.5, sky, view)
open_sky = found["Depth"][..., 0] > 1e9
for _ in range(2):
    open_sky &= np.roll(open_sky, 1, 0) & np.roll(open_sky, -1, 0) & np.roll(open_sky, 1, 1) & np.roll(open_sky, -1, 1)
off = np.abs(made.astype(int) - truth.astype(int)).max(axis=2)[open_sky]
print("OFF", int(off.max()), int(open_sky.sum()))
"""


def test_the_sky_of_a_frame_made_between_two_is_the_world_s_own_where_a_camera_turns(machine: SimpleNamespace, tmp_path: Path) -> None:
    script = f"PATH, FOLDER = {str(HERE)!r}, {str(tmp_path)!r}\n{TURNING}"
    ran = subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", script], env=machine.env, capture_output=True, text=True, timeout=300)
    assert ran.returncode == 0, ran.stdout[-800:] + ran.stderr[-400:]
    worst, pixels = map(int, next(line for line in ran.stdout.splitlines() if line.startswith("OFF ")).split()[1:])
    assert pixels > 10000 and worst <= 6, "no pixel of the open sky strays from a real render of the frame"


def test_a_merge_leaves_alone_what_would_lose_its_colors_its_textures_or_its_place_as_a_target(machine: SimpleNamespace) -> None:
    ran = subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", f"PATH = {str(HERE)!r}\n{MERGED}"], env=machine.env, capture_output=True, text=True, timeout=300)
    assert ran.returncode == 0, ran.stdout[-800:] + ran.stderr[-400:]
    left = next(line for line in ran.stdout.splitlines() if line.startswith("LEFT ")).removeprefix("LEFT ").split(",")
    assert left == ["Aimed", "Colored", "Focused", "Grouped", "Moody merged", "Painted"]
