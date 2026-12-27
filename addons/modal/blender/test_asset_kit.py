# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The asset kit (`asset_kit.py`, `material_kit.py`) as a script of `selkies-modal-blender-tool run` uses it.

Each test runs a script through the tool in a real Blender (`BLENDER`, else
`blender` on the path; they skip, saying so, where there is none) and reads the
saved `.blend` and `.glb` back.

Run with `BLENDER=/path/to/blender pytest addons/modal/blender`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TOOL = HERE / "blender_tool.py"

STOOL = """
import asset_kit as k

k.group("Seat")
k.cushion("Pad", (0.4, 0.4, 0.08), at=(0, 0, 0.5), mat="leather #6e3b1f")
k.group("Frame")
k.box("Plate", (0.38, 0.38, 0.03), at=(0, 0, 0.455), mat="wood")
leg = k.tube("Leg", [(0.15, 0.15, 0.0), (0.12, 0.12, 0.45)], 0.02, mat="wood")
k.around(leg, 4)
window = k.box("Board", (0.2, 0.06, 0.1), at=(0, -0.17, 0.4), mat="wood")
k.cut(window, k.lathe("Hole cutter", [(0, -0.1), (0.02, -0.1), (0.02, 0.1), (0, 0.1)], at=(0, -0.17, 0.4), axis="y"))
k.screws("Stud", [(-0.05, -0.2, 0.4), (0.05, -0.2, 0.4)], 0.008)
k.finish("stool", height=0.6)
"""

FAULTY = """
import asset_kit as k

k.box("Table", (1.0, 0.6, 0.05), at=(0, 0, 0.025))
k.box("Lost lid", (0.2, 0.2, 0.02), at=(0, 0, 0.6))
k.finish("faulty", glb=False)
"""

# Every verb once, so none of them is only documented
EVERY = """
import asset_kit as k

base = k.box("Base", (1.0, 1.0, 0.1), at=(0, 0, 0.05), mat="concrete")
k.loft("Hull", [(-0.3, 0.1, 0.1, 0.2), (0, 0.3, 0.1, 0.4), (0.3, 0.1, 0.1, 0.2)], mat="paint")
k.shell("Sign", k.rect(0.3, 0.2, 0.03), 0.02, at=(0, -0.4, 0.2), mat="plastic")
k.membrane("Sail", [(0, 0, 0.3), (0.3, 0, 0.6), (0, 0, 0.9)], mat="fabric")
k.limbs("Root", [[(0.3, 0.3, 0.1, 0.05), (0.3, 0.3, 0.3, 0.03)], [(0.3, 0.3, 0.2, 0.02)]], mat="skin")
leaf = k.leaf("Leaf", 0.1, 0.05)
k.scatter(leaf, 12, ball=((0.3, 0.3, 0.4), 0.1))
pebble = k.lathe("Pebble", [(0, 0), (0.02, 0.01), (0, 0.02)], mat="stone")
k.scatter(pebble, 8, on=base)
k.lathe("Eye", [(0, 0), (0.02, 0), (0, 0.01)], at=(0.2, -0.5, 0.05), mat="glow", axis="-y")
k.mirror(k.box("Post", (0.05, 0.05, 0.3), at=(0.4, 0.4, 0.25), mat="iron"))
k.along(k.box("Slat", (0.02, 0.1, 0.02), at=(-0.4, -0.4, 0.11)), 3, (0.05, 0, 0))
k.text("Name", "OPEN", 0.05, at=(0, -0.42, 0.2), mat="gold")
k.tube("Stripe", k.onto(base, [(-0.4, 0, 0.5), (0.4, 0, 0.5)], way=(0, 0, -1)), 0.005, mat="rubber")
k.stitches("Stitch", [(-0.4, 0.2, 0.101), (0.4, 0.2, 0.101)])
k.steam((0.2, -0.2, 0.1))
for kind in ("steel", "brushed", "chrome", "glass", "tinted", "ceramic", "scales", "soil", "foliage", "liquid", "water", "glow"):
    k.material_kit.named(kind)
k.finish("every")
"""

READ = """
import bpy, json
print("READ " + json.dumps({
    "objects": {o.name: [o.type, [m.type for m in o.modifiers], o.hide_render] for o in bpy.data.objects},
    "collections": sorted(c.name for c in bpy.data.collections),
    "materials": sorted(m.name for m in bpy.data.materials),
    "camera": bpy.context.scene.camera.name,
    "lowest": min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.name == "Leg" for v in o.data.splines[0].bezier_points) if "Leg" in bpy.data.objects else 0,
}))
"""


@pytest.fixture(scope="module")
def machine(tmp_path_factory: pytest.TempPathFactory) -> dict:
    """Blender and the project folder's finder on a path, and a project folder."""
    found = os.environ.get("BLENDER") or shutil.which("blender")
    if found is None:
        pytest.skip("no Blender: set BLENDER to a Blender 5.2 binary, or put blender on the path")
    pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    root = tmp_path_factory.mktemp("assets")
    (root / "bin").mkdir()
    (root / "project").mkdir()
    (root / "bin" / "blender").symlink_to(Path(found).resolve())
    finder = root / "bin" / "selkies-modal-project"
    finder.write_text(f"#!/bin/sh\necho {root / 'project'}\n")
    finder.chmod(0o755)
    return {"env": {**os.environ, "PATH": f"{root / 'bin'}:{os.environ['PATH']}"}, "project": root / "project"}


def run(machine: dict, name: str, script: str, status: int = 0) -> dict:
    """Run a script through the tool, as the agent does, and give its report."""
    path = machine["project"] / f"{name}.py"
    path.write_text(script)
    ran = subprocess.run([sys.executable, str(TOOL), "run", str(path)], env=machine["env"], capture_output=True, text=True, timeout=600)
    assert ran.returncode == status, ran.stderr[-800:]
    return json.loads(ran.stdout.strip().splitlines()[-1])


def read(machine: dict, name: str) -> dict:
    """What a saved `.blend` holds."""
    path = machine["project"] / f"{name}.blend"
    ran = subprocess.run(["blender", "-b", str(path), "--python-expr", READ], env=machine["env"], capture_output=True, text=True, timeout=600)
    return json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("READ "))[5:])


def test_a_finished_model_stands_on_the_floor_at_its_size_and_a_person_can_edit_it(machine: dict) -> None:
    asset = run(machine, "stool", STOOL)["asset"]
    assert asset["size_m"][2] == pytest.approx(0.6, abs=0.002) and not {"floating", "unpainted", "flipped"} & set(asset)
    held = read(machine, "stool")
    assert {"Stool", "Seat", "Frame", "Cutters", "Studio"} <= set(held["collections"])
    assert {"Pad", "Plate", "Leg", "Leg 2", "Board", "Stud"} <= set(held["objects"])
    assert held["objects"]["Board"][1] == ["BEVEL", "BOOLEAN", "BEVEL"], "the cut and its bevel stay live"
    assert held["objects"]["Hole cutter"][2], "a cutter is not rendered"
    assert held["camera"] == "Camera" and any(name.startswith("Leather #6e3b1f") for name in held["materials"])
    assert (machine["project"] / "stool.glb").is_file()


def test_the_glb_holds_the_model_alone_in_plain_colors(machine: dict) -> None:
    glb = (machine["project"] / "stool.glb").read_bytes()
    size = int.from_bytes(glb[12:16], "little")
    document = json.loads(glb[20:20 + size])
    names = [node.get("name", "") for node in document["nodes"]]
    assert "Pad" in names and not {"Camera", "Moody floor", "Hole cutter"} & set(names)
    assert "cameras" not in document and all("baseColorFactor" in m["pbrMetallicRoughness"] for m in document["materials"])


def test_a_part_that_touches_nothing_is_named_as_floating(machine: dict) -> None:
    asset = run(machine, "faulty", FAULTY)["asset"]
    assert asset["floating"] == ["Lost lid: 0.54 m from Table"] and "glb" not in asset
    assert asset["triangles"] > 20


def test_parts_joined_to_move_turn_about_their_pivot_as_one_object(machine: dict) -> None:
    script = (
        "import asset_kit as k\n"
        "k.box('Case', (0.6, 0.4, 0.2), at=(0, 0, 0.1), mat='wood', round=0)\n"
        "lid = k.box('Lid top', (0.6, 0.4, 0.02), at=(0, 0, 0.21), mat='wood', round=0)\n"
        "knob = k.box('Knob', (0.04, 0.03, 0.03), at=(0, -0.18, 0.23), mat='gold')\n"
        "k.moving('Lid', [lid, knob], pivot=(0, 0.2, 0.2), open=-60, axis='x')\n"
        "k.finish('chest')\n"
    )
    asset = run(machine, "moving", script)["asset"]
    assert asset["parts"] == 2 and "floating" not in asset, asset.get("floating")
    # Lifted at the front: the lid's far edge stands well above the case
    assert asset["size_m"][2] > 0.45
    glb = (machine["project"] / "chest.glb").read_bytes()
    document = json.loads(glb[20:20 + int.from_bytes(glb[12:16], "little")])
    lid = next(node for node in document["nodes"] if node.get("name") == "Lid")
    assert lid["translation"] == pytest.approx([0, 0.2, -0.2], abs=1e-3) and lid["rotation"] != [0, 0, 0, 1]


@pytest.mark.parametrize(("line", "said"), [
    ("k.loft('A', [(0, 1, 0.5, 0.2), (1, 1, 0, 1)])", "the whole width, then where its bottom and top are"),
    ("k.loft('A', [(0, 1, 0, 1), (1, 1, 0, 1)], axis='up')", "along axis x, y, or z"),
    ("k.shell('A', [(0, 0), (1, 0)], 0.1)", "three or more (a, b) points"),
    ("k.screws('A', [(0, 0, 0)], facing='front')", "screws' facing is a direction"),
    ("k.onto(k.box('A', (1, 1, 1)), [(0, 0, 2), (0, 1, 2)], way='down')", "onto's way is a direction"),
    ("k.box('A', (1, 1, 1)); k.finish('a', view='front')", "view and up are the camera's degrees"),
])
def test_a_wrong_value_is_refused_in_one_line_that_says_the_right_form(machine: dict, line: str, said: str) -> None:
    error = run(machine, "wrong", f"import asset_kit as k\n{line}\n", status=1)["script_error"]
    assert said in error


def test_the_floor_and_backdrop_meet_without_an_edge_from_a_low_wide_camera(machine: dict) -> None:
    run(machine, "low", 'import asset_kit as k\nk.box("Cube", (0.3, 0.3, 0.3), at=(0, 0, 0.15))\nk.finish("low", glb=False)\n')
    script = machine["project"] / "low_view.py"
    script.write_text(
        "import bpy, json\n"
        "from mathutils import Vector\n"
        "scene = bpy.context.scene\n"
        "eye = bpy.data.objects.new('Low', bpy.data.cameras.new('Low'))\n"
        "scene.collection.objects.link(eye)\n"
        "eye.data.lens, scene.camera = 20, eye\n"
        "eye.location = (1.5, -2.5, 0.1)\n"
        "eye.rotation_euler = (Vector((1.5, 0, 0.1)) - eye.location).to_track_quat('-Z', 'Y').to_euler()\n"
        "scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples = 64, 96, 4\n"
        "scene.render.filepath = bpy.path.abspath('//low_view.png')\n"
        "bpy.ops.render.render(write_still=True)\n"
        "image = bpy.data.images.load(scene.render.filepath)\n"
        "print('COLUMN ' + json.dumps([image.pixels[(row * 64 + 4) * 4] for row in range(96)]))\n"
    )
    ran = subprocess.run([str(machine["project"].parent / "bin" / "blender"), "-b", str(machine["project"] / "low.blend"), "--factory-startup", "--python", str(script)], capture_output=True, text=True, timeout=300)
    column = json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("COLUMN "))[7:])
    assert min(column) > 0.3 and max(abs(a - b) for a, b in zip(column, column[1:])) < 0.08


def test_a_face_is_calm_unless_another_expression_is_asked_and_a_crown_rests_on_the_hair(machine: dict) -> None:
    script = (
        "import json, bpy, asset_kit as k\n"
        "def brow(expression):\n"
        "    made = k.face((0, -0.1, 1.6), 0.2, expression=expression)\n"
        "    inner = next(part for part in made if part.name.startswith('Brow'))\n"
        "    points = [point for points, _ in k.surfaces([inner]).values() for point in points]\n"
        "    for part in made:\n"
        "        bpy.data.objects.remove(part)\n"
        "    nose, temple = max(points, key=lambda p: p.x), min(points, key=lambda p: p.x)\n"
        "    return temple.z - nose.z\n"
        "slant = {name: brow(name) for name in ('calm', 'angry', 'sad')}\n"
        "head = k.lathe('Head', [(0, -0.1), (0.07, -0.07), (0.1, 0), (0.07, 0.07), (0, 0.1)], at=(0, 0, 1.6), mat='skin')\n"
        "locks = k.hair((0, 0, 1.6), 0.1, length=0.3)\n"
        "crown = k.lathe('Crown', [(0.07, 0), (0.08, 0), (0.09, 0.05)], at=(0, 0, 1.5), mat='gold')\n"
        "k.wear(crown, [head, locks])\n"
        "bpy.context.view_layer.update()\n"
        "made = {name: [p for points, _ in k.surfaces([part]).values() for p in points] for name, part in (('hair', locks), ('crown', crown))}\n"
        "rim = min(p.z for p in made['crown'])\n"
        "under = max(p.z for p in made['hair'] if 0.06 < p.xy.length < 0.08)\n"
        "open(bpy.path.abspath('//faces.json'), 'w').write(json.dumps({'slant': slant, 'gap': rim - under,\\\n"
        "    'deep': max(p.y for p in made['hair']) - min(p.y for p in made['hair'])}))\n"
    )
    run(machine, "faces", "import os\nos.chdir(" + repr(str(machine["project"])) + ")\n" + script.replace("bpy.path.abspath('//faces.json')", "'faces.json'"))
    said = json.loads((machine["project"] / "faces.json").read_text())
    assert abs(said["slant"]["calm"]) < 0.01 < said["slant"]["angry"] and said["slant"]["sad"] < -0.008
    assert -0.02 < said["gap"] < 0.005 and said["deep"] > 0.18
    error = run(machine, "smug", "import asset_kit as k\nk.face((0, 0, 1), 0.2, expression='smug')\n", status=1)["script_error"]
    assert "calm, happy, angry, surprised, sad" in error


def test_every_verb_builds_and_no_part_of_it_is_left_without_a_material(machine: dict) -> None:
    report = run(machine, "every", EVERY)
    assert "script_error" not in report and "unpainted" not in report["asset"]
    held = read(machine, "every")
    assert held["objects"]["Post"][1] == ["BEVEL", "MIRROR"] and held["objects"]["Root"][1] == ["REMESH", "SMOOTH"]


def test_a_material_or_color_the_kit_does_not_know_is_refused_in_words_with_what_it_does_know(machine: dict) -> None:
    said = run(machine, "unknown", 'import asset_kit as k\nk.box("A", (1, 1, 1), mat="velvet")\n', status=1)["script_error"]
    assert "There is no material 'velvet'" in said and "fabric" in said
    said = run(machine, "color", 'import asset_kit as k\nk.box("A", (1, 1, 1), mat="paint red")\n', status=1)["script_error"]
    assert "#rrggbb" in said


def test_a_model_made_elsewhere_is_brought_in_as_named_parts_and_finished_at_its_size(machine: dict) -> None:
    run(machine, "source", 'import asset_kit as k\nk.limbs("Blob", [[(0, 0, 0.5, 0.4), (0, 0, 1.0, 0.2)]])\nk.finish("source")\n')
    script = 'import asset_kit as k\nk.bring("Statue", "source.glb", faces=500)\nk.finish("statue", height=0.3)\n'
    asset = run(machine, "statue", script)["asset"]
    assert asset["size_m"][2] == pytest.approx(0.3, abs=0.002) and asset["parts"] == 1
    assert read(machine, "statue")["objects"]["Statue"][1] == ["DECIMATE"]
