# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A pose said in body terms: the arithmetic on a small skeleton, and the command on built files with Blender.

Run the second part with `BLENDER=/path/to/blender pytest addons/modal/blender`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the pose kit's arithmetic is NumPy")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_pose  # noqa: E402
import pose_math  # noqa: E402
import test_pose_kit  # noqa: E402

BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
needs_blender = pytest.mark.skipif(not BLENDER, reason="needs Blender: set BLENDER or put blender on the path")


def humanoid() -> tuple[body_pose.Humanoid, pose_math.Skeleton]:
    figure, _, solver = test_pose_kit.solver()
    return body_pose.Humanoid(solver), figure


def four_legs() -> pose_math.Skeleton:
    """A small four-legged skeleton standing on the floor, facing -Y."""
    joints = [("hips", None, (0, 0.3, 0.5), (0, 0, 0.5)), ("chest", "hips", (0, 0, 0.5), (0, -0.3, 0.52)),
              ("neck", "chest", (0, -0.3, 0.52), (0, -0.45, 0.72)), ("head", "neck", (0, -0.45, 0.72), (0, -0.6, 0.68)),
              ("tail", "hips", (0, 0.32, 0.52), (0, 0.55, 0.7))]
    for end, parent, y in (("f", "chest", -0.3), ("h", "hips", 0.3)):
        for side, x in (("L", 0.12), ("R", -0.12)):
            joints += [(f"{end}up.{side}", parent, (x, y, 0.45), (x, y + (0.05 if end == "h" else -0.03), 0.25)),
                       (f"{end}low.{side}", f"{end}up.{side}", (x, y + (0.05 if end == "h" else -0.03), 0.25), (x, y, 0.06)),
                       (f"{end}paw.{side}", f"{end}low.{side}", (x, y, 0.06), (x, y - 0.06, 0.01))]
    names = [joint[0] for joint in joints]
    rests = []
    for _, _, head, tail in joints:
        along = pose_math.unit(np.subtract(tail, head).astype(float))
        side = pose_math.unit(np.cross(along, [1.0, 0.0, 0.0]))
        matrix = np.eye(4)
        matrix[:3, :3] = np.stack([side, along, np.cross(side, along)], axis=1)
        matrix[:3, 3] = head
        rests.append(matrix)
    lengths = [float(np.linalg.norm(np.subtract(joint[3], joint[2]))) for joint in joints]
    return pose_math.Skeleton(names, [names.index(joint[1]) if joint[1] else -1 for joint in joints], rests, lengths)


def test_a_limb_reaching_past_its_length_stays_just_short_of_straight_with_its_joint_on_the_pole_side() -> None:
    joint, end = body_pose.reach(np.zeros(3), np.array([0.0, 0.0, -5.0]), 1.0, 1.0, np.array([0.0, -1.0, 0.0]))
    assert np.linalg.norm(end) == pytest.approx(1.998) and joint[1] < 0


def test_every_named_pose_solves_on_a_small_figure_with_no_joint_bent_backward() -> None:
    figure, skeleton = humanoid()
    for name in body_pose.named()["humanoid"]:
        solved = figure.solve(body_pose.resolved(name, "humanoid"))
        posed = skeleton.pose(solved.basis)
        for part in ("left_arm", "right_arm", "left_leg", "right_leg"):
            assert figure.solver.hinge_excess(posed, part).max() <= 3, (name, part)


def test_a_wave_raises_the_right_hand_above_its_shoulder_and_leaves_the_left_down() -> None:
    figure, skeleton = humanoid()
    posed = skeleton.pose(figure.solve(body_pose.resolved("wave", "humanoid")).basis)
    height = {name: posed[skeleton.index[name]][2, 3] for name in ("hand.R", "upper_arm.R", "hand.L", "upper_arm.L")}
    assert height["hand.R"] > height["upper_arm.R"] and height["hand.L"] < height["upper_arm.L"]


def test_a_seat_holds_the_thighs_at_its_top_with_the_feet_before_the_knees() -> None:
    figure, _ = humanoid()
    stands = figure.solver.skeleton.pose(figure.solver.skeleton.rest_basis())
    hip = float(stands[figure.bone("thigh.L")][:3, 3] @ figure.up)
    top = figure.floor + 0.45 * (hip - figure.floor)
    posed = figure.skeleton.pose(figure.solve({"seat": {"top": top, "radius": 0.02}}).basis)
    hip_now, knee = posed[figure.bone("thigh.L")][:3, 3], posed[figure.bone("shin.L")][:3, 3]
    assert float(hip_now @ figure.up) == pytest.approx(top + 0.02, abs=1e-6)
    assert float((knee - hip_now) @ figure.forward) > 0.5 * float(np.linalg.norm(knee - hip_now))


def test_a_table_over_a_named_pose_changes_only_what_it_says() -> None:
    pose = body_pose.resolved({"pose": "wave", "right_hand": {"shape": "fist"}}, "humanoid")
    assert pose["right_hand"]["shape"] == "fist" and pose["right_hand"]["palm"] == "forward" and pose["torso"]


@pytest.mark.parametrize("asked", ["moonwalk", {"left_wing": {}}, {"head": {"look": "sideways"}}, {"left_hand": {"to": "moon"}}])
def test_what_a_pose_does_not_know_is_refused_with_the_words_it_does(asked: object) -> None:
    figure, _ = humanoid()
    with pytest.raises(body_pose.Unknown):
        figure.solve(body_pose.resolved(asked, "humanoid"))


def test_four_legs_are_read_from_the_shape_of_the_skeleton_alone() -> None:
    skeleton = four_legs()
    beast = body_pose.quadruped(skeleton, np.eye(4))
    assert {name: skeleton.names[leg[0]] for name, leg in beast.legs.items()} == {
        "front_left": "fup.L", "front_right": "fup.R", "hind_left": "hup.L", "hind_right": "hup.R"}
    assert beast.forward[1] < -0.9 and [skeleton.names[bone] for bone in beast.tail] == ["tail"]
    assert body_pose.quadruped(test_pose_kit.skeleton(), np.eye(4)) is None


def test_a_sitting_animal_lowers_its_haunches_and_keeps_its_front_paws_on_the_floor() -> None:
    skeleton = four_legs()
    figure = body_pose.Quadruped(skeleton, body_pose.quadruped(skeleton, np.eye(4)))
    posed = skeleton.pose(figure.solve(body_pose.resolved("sit", "quadruped")).basis)
    z = {name: posed[skeleton.index[name]][2, 3] for name in ("hips", "chest", "fpaw.L")}
    assert z["hips"] < z["chest"] - 0.1 and figure.tip(skeleton.index["fpaw.L"], posed)[2] == pytest.approx(0.01, abs=0.02)


@pytest.fixture(scope="module")
def files(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The pose test's character, the same without a rig, and a four-legged animal made of the asset kit's limbs."""
    pytest.importorskip("PIL")
    folder = tmp_path_factory.mktemp("body")
    scene = folder / "scene.py"
    scene.write_text(test_pose_kit.SCENE)
    animal = folder / "animal.py"
    animal.write_text(
        "import bpy, sys\n"
        f"sys.path.insert(0, {str(HERE)!r})\n"
        "folder = sys.argv[sys.argv.index('--') + 1]\n"
        "bpy.ops.wm.open_mainfile(filepath=folder + '/character.blend')\n"
        "body = bpy.data.objects['Body']\n"
        "for thing in list(bpy.data.objects):\n"
        "    if thing != body: bpy.data.objects.remove(thing)\n"
        "body.parent = None\n"
        "body.modifiers.clear()\n"
        "body.vertex_groups.clear()\n"
        "bpy.ops.export_scene.gltf(filepath=folder + '/unrigged.glb')\n"
        "import asset_kit as k\n"
        "bpy.ops.wm.read_factory_settings(use_empty=True)\n"
        "legs = []\n"
        "for x in (-0.13, 0.13):\n"
        "    legs += [[(x, -0.3, 0.52, 0.085), (x, -0.32, 0.3, 0.05), (x, -0.3, 0.07, 0.042), (x, -0.36, 0.035, 0.042)],\n"
        "             [(x, 0.3, 0.55, 0.1), (x, 0.37, 0.32, 0.055), (x, 0.32, 0.08, 0.042), (x, 0.26, 0.035, 0.042)]]\n"
        "k.limbs('Dog', legs + [[(0, -0.3, 0.55, 0.17), (0, 0.3, 0.57, 0.15)], [(0, -0.32, 0.6, 0.11), (0, -0.52, 0.85, 0.1), (0, -0.66, 0.8, 0.055)],\n"
        "                       [(0, 0.34, 0.62, 0.05), (0, 0.62, 0.84, 0.022)]], 'skin', detail=0.025)\n"
        "bpy.ops.wm.save_as_mainfile(filepath=folder + '/dog.blend')\n"
    )
    for script in (scene, animal):
        built = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script), "--", str(folder)],
                               capture_output=True, text=True, timeout=600)
        assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-1000:]
    return folder


def posed(folder: Path, *arguments: str) -> dict:
    """The pose command's one line."""
    run = subprocess.run([sys.executable, str(HERE / "pose_tool.py"), "pose", *arguments, "--out", str(folder / "out")],
                         capture_output=True, text=True, timeout=600, env={**os.environ, "BLENDER": BLENDER})
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout.strip().splitlines()[-1])


@needs_blender
def test_a_rigged_figure_takes_named_and_described_poses_as_a_sheet_and_a_loop(files: Path) -> None:
    answer = posed(files, str(files / "character.blend"), "wave", '{"pose": "walk", "head": {"look": "left"}}', "--loop", "1")
    assert answer["body"] == "humanoid" and [one["pose"] for one in answer["poses"]] == ["wave", "walk"]
    assert answer["poses"][0]["clipping"] == "nothing runs into anything" and answer["poses"][0]["floor"].endswith("m from the floor")
    assert Path(answer["picture"]).is_file() and Path(answer["file"]).is_file() and Path(answer["loop"]["glb"]).is_file()


@needs_blender
def test_a_figure_with_no_rig_is_given_one_and_posed(files: Path) -> None:
    answer = posed(files, str(files / "unrigged.glb"), "cheer")
    assert answer["body"] == "humanoid" and any("no rig" in note for note in answer["notes"])
    assert "reach" not in answer["poses"][0]


@needs_blender
def test_a_four_legged_animal_with_no_rig_sits(files: Path) -> None:
    answer = posed(files, str(files / "dog.blend"), "sit")
    assert answer["body"] == "quadruped" and answer["poses"][0]["floor"].startswith("lowest point")


ROBOT = """
import asset_kit as k
k.box("Chest", (0.46, 0.3, 0.4), at=(0, 0, 1.12), mat="paint", round=0.09)
k.lathe("Waist", [(0, 0.8), (0.11, 0.8), (0.12, 0.93), (0, 0.93)], mat="rubber")
k.box("Hips", (0.34, 0.24, 0.16), at=(0, 0, 0.77), mat="paint", round=0.06)
k.box("Head", (0.36, 0.3, 0.28), at=(0, 0, 1.52), mat="paint", round=0.1)
for s in (-1, 1):
    side = "L" if s > 0 else "R"
    k.tube(f"Upper arm {side}", [(s * 0.3, 0, 1.2), (s * 0.33, 0, 0.98)], 0.045, mat="rubber")
    k.tube(f"Forearm {side}", [(s * 0.33, 0, 0.95), (s * 0.35, -0.03, 0.74)], [0.05, 0.065], mat="paint")
    k.tube(f"Thigh {side}", [(s * 0.1, 0, 0.74), (s * 0.12, 0, 0.42)], 0.06, mat="rubber")
    k.tube(f"Shin {side}", [(s * 0.12, 0, 0.4), (s * 0.12, 0, 0.1)], [0.065, 0.085], mat="paint")
    k.box(f"Foot {side}", (0.15, 0.28, 0.1), at=(s * 0.12, -0.05, 0.05), mat="paint", round=0.04)
k.finish("robot", height=1.7)
"""


@needs_blender
def test_a_kit_figure_of_hard_parts_is_read_as_it_renders_and_each_part_follows_one_bone(tmp_path: Path) -> None:
    script = tmp_path / "robot.py"
    script.write_text(
        f"import bpy, sys\nsys.path.insert(0, {str(HERE)!r})\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
        f"import os\nos.chdir({str(tmp_path)!r})\n" + ROBOT
    )
    built = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)], capture_output=True, text=True, timeout=600)
    assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-1000:]
    answer = posed(tmp_path, str(tmp_path / "robot.blend"), "wave")
    assert answer["body"] == "humanoid" and answer["poses"][0]["clipping"] == "nothing runs into anything"
    read = tmp_path / "read.py"
    read.write_text(
        "import bpy, json\n"
        "out = {}\n"
        "for thing in bpy.context.scene.objects:\n"
        "    if thing.type == 'MESH' and thing.vertex_groups:\n"
        "        out[thing.name] = sorted({thing.vertex_groups[g.group].name for v in thing.data.vertices for g in v.groups})\n"
        "print('READ ' + json.dumps({'bound': out, 'curves': sum(t.type == 'CURVE' for t in bpy.context.scene.objects)}))\n"
    )
    ran = subprocess.run([BLENDER, "-b", answer["file"], "--factory-startup", "--python", str(read)], capture_output=True, text=True, timeout=300)
    found = json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("READ "))[5:])
    assert found["curves"] == 0 and all(len(bones) == 1 for bones in found["bound"].values())
    assert found["bound"]["Forearm R"] == ["forearm.R"] and found["bound"]["Upper arm L"] == ["upper_arm.L"] and found["bound"]["Chest"][0] in ("chest", "spine")


@needs_blender
def test_a_kit_animal_with_wings_keeps_them_on_its_trunk(tmp_path: Path) -> None:
    script = tmp_path / "winged.py"
    script.write_text(
        f"import sys\nsys.path.insert(0, {str(HERE)!r})\nimport bpy, os\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
        f"os.chdir({str(tmp_path)!r})\nimport asset_kit as k\n"
        "legs = []\n"
        "for x in (-0.16, 0.16):\n"
        "    legs += [[(-0.25, x, 0.5, 0.1), (-0.27, x, 0.28, 0.055), (-0.24, x, 0.07, 0.045), (-0.31, x, 0.035, 0.04)],\n"
        "             [(0.3, x, 0.52, 0.11), (0.37, x, 0.3, 0.055), (0.32, x, 0.08, 0.045), (0.26, x, 0.035, 0.04)]]\n"
        "k.limbs('Body', legs + [[(-0.3, 0, 0.55, 0.17), (0.3, 0, 0.57, 0.15)], [(-0.32, 0, 0.6, 0.11), (-0.52, 0, 0.85, 0.1), (-0.68, 0, 0.8, 0.055)],\n"
        "                      [(0.34, 0, 0.62, 0.05), (0.7, 0, 0.4, 0.022)]], 'skin', detail=0.025)\n"
        "for s in (-1, 1):\n"
        "    k.membrane('Wing ' + ('L' if s < 0 else 'R'), [(0, s * 0.15, 0.68), (0, s * 0.6, 1.2), (0.2, s * 1.1, 1.4), (0.5, s * 0.7, 0.9)], 0.01, mat='leather')\n"
        "k.finish('winged')\n"
    )
    built = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)], capture_output=True, text=True, timeout=600)
    assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-1000:]
    answer = posed(tmp_path, str(tmp_path / "winged.blend"), "sit", "walk")
    assert answer["body"] == "quadruped" and len(answer["poses"]) == 2
    read = tmp_path / "read.py"
    read.write_text(
        "import bpy, json\n"
        "out = {t.name: sorted({t.vertex_groups[g.group].name for v in t.data.vertices for g in v.groups}) for t in bpy.context.scene.objects if t.type == 'MESH' and t.name.startswith('Wing')}\n"
        "print('READ ' + json.dumps(out))\n"
    )
    ran = subprocess.run([BLENDER, "-b", answer["file"], "--factory-startup", "--python", str(read)], capture_output=True, text=True, timeout=300)
    wings = json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("READ "))[5:])
    assert len(wings) == 2 and all(len(bones) == 1 and bones[0] in ("chest", "hips") for bones in wings.values())


@needs_blender
def test_a_pose_name_that_is_not_there_is_refused_with_the_names_that_are(files: Path) -> None:
    run = subprocess.run([sys.executable, str(HERE / "pose_tool.py"), "pose", str(files / "character.blend"), "moonwalk", "--out", str(files / "out")],
                         capture_output=True, text=True, timeout=600, env={**os.environ, "BLENDER": BLENDER})
    assert run.returncode != 0 and "sit_chair" in run.stderr


# A short chubby figure with a tall wide hat, a beard, and its arms down, in separate parts
GNOME = """COAT, SKIN, BEARD, HAT, BOOT = "fabric #2f6fb0", "skin #e8b08a", "fabric #f3efe6", "fabric #c23b2e", "leather #4a2c1a"
k.group("Body")
k.limbs("Coat", [[(0, 0, 0.3, 0.17), (0, 0, 0.45, 0.16), (0, 0, 0.58, 0.12)]], mat=COAT)
k.lathe("Belt", [(0.165, -0.02), (0.18, -0.02), (0.18, 0.02), (0.165, 0.02)], at=(0, 0, 0.36), mat=BOOT)
k.box("Buckle", (0.07, 0.02, 0.05), at=(0, -0.182, 0.36), mat="gold", round=0.006)
k.group("Head")
k.limbs("Head", [[(0, 0, 0.72, 0.115), (0, -0.01, 0.76, 0.11)]], mat=SKIN)
k.limbs("Nose", [[(0, -0.12, 0.74, 0.035), (0, -0.135, 0.735, 0.035)]], mat="skin #dd8f6b")
for x in (-0.045, 0.045):
    k.lathe("Eye", [(0, 0), (0.014, 0), (0, 0.01)], at=(x, -0.108, 0.785), mat="plastic #15181c", axis="-y", smooth=2)
k.limbs("Beard", [[(-0.07, -0.08, 0.7, 0.05), (0, -0.11, 0.62, 0.075), (0.07, -0.08, 0.7, 0.05)], [(0, -0.12, 0.62, 0.07), (0, -0.14, 0.48, 0.02)]], mat=BEARD)
k.lathe("Hat", [(0.05, 0.8), (0.15, 0.82), (0.14, 0.85), (0.1, 0.98), (0.05, 1.12), (0, 1.22)], mat=HAT, smooth=2)
for s in (-1, 1):
    k.group("Left" if s > 0 else "Right")
    k.limbs("Sleeve", [[(s * 0.13, 0, 0.56, 0.055), (s * 0.2, 0, 0.45, 0.05), (s * 0.22, -0.02, 0.35, 0.05)]], mat=COAT)
    k.limbs("Mitten", [[(s * 0.225, -0.03, 0.3, 0.045), (s * 0.225, -0.035, 0.27, 0.04)]], mat=BOOT)
    k.limbs("Leg", [[(s * 0.08, 0, 0.22, 0.07), (s * 0.085, 0, 0.1, 0.06)]], mat="fabric #6b5844")
    k.limbs("Boot", [[(s * 0.085, 0, 0.05, 0.06), (s * 0.09, -0.08, 0.045, 0.055)]], mat=BOOT)
"""


def gnome(folder: Path, joints: str = "") -> Path:
    """The gnome built by the asset kit, with or without its joints said."""
    script = folder / "gnome.py"
    script.write_text(
        f"import sys\nsys.path.insert(0, {str(HERE)!r})\nimport bpy, os\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
        f"os.chdir({str(folder)!r})\nimport asset_kit as k\n" + GNOME + joints + "k.finish('gnome', height=1.2)\n"
    )
    built = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)], capture_output=True, text=True, timeout=600)
    assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-1000:]
    return folder / "gnome.blend"


def rig_of(folder: Path, file: str) -> dict:
    """Where the posed copy's joints stand at rest, in the world."""
    read = folder / "rig.py"
    read.write_text(
        "import bpy, json\n"
        "arm = bpy.data.objects['Rig']\n"
        "print('RIG ' + json.dumps({b.name: list(arm.matrix_world @ b.head_local) for b in arm.data.bones}))\n"
    )
    ran = subprocess.run([BLENDER, "-b", file, "--factory-startup", "--python", str(read)], capture_output=True, text=True, timeout=300)
    return json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("RIG "))[4:])


SAID = ("k.joints(neck=(0, 0, 0.66), head=(0, 0, 0.71), shoulder=(0.13, 0, 0.56), elbow=(0.2, 0, 0.45), wrist=(0.22, -0.02, 0.35), "
        "hip=(0.08, 0, 0.22), knee=(0.082, 0, 0.16), ankle=(0.085, 0, 0.08))\n")


@needs_blender
def test_joints_a_script_names_are_kept_through_finish_and_sized_with_the_model(tmp_path: Path) -> None:
    answer = posed(tmp_path, str(gnome(tmp_path, SAID)), "wave")
    assert any("the joints its script named" in note for note in answer["notes"]) and "broken" not in answer
    joints = rig_of(tmp_path, answer["file"])
    # Built 1.19 m tall and finished at 1.2 m, so twice what the script said of a 0.6 m model, mirrored
    factor = joints["upper_arm.L"][2] / 0.56
    assert factor > 0.9
    assert joints["upper_arm.L"][0] == pytest.approx(0.13 * factor, abs=0.02) and joints["upper_arm.R"][0] == pytest.approx(-0.13 * factor, abs=0.02)
    assert joints["forearm.L"][2] == pytest.approx(0.45 * factor, abs=0.02)


@needs_blender
def test_a_guessed_figure_under_a_tall_hat_has_its_shoulders_below_its_head_and_faces_front(tmp_path: Path) -> None:
    answer = posed(tmp_path, str(gnome(tmp_path)), "cheer")
    assert any("guessed from its parts" in note for note in answer["notes"]) and "broken" not in answer
    assert not any("reverse" in note for note in answer["notes"])
    joints = rig_of(tmp_path, answer["file"])
    assert joints["upper_arm.L"][2] < joints["neck"][2] < joints["head"][2] and joints["upper_arm.L"][0] > 0 > joints["upper_arm.R"][0]


@needs_blender
def test_a_pose_that_pulls_an_arm_off_is_said_first_with_what_to_give(tmp_path: Path) -> None:
    wrong = SAID.replace("shoulder=(0.13, 0, 0.56)", "shoulder=(0.13, 0, 1.0)").replace("neck=(0, 0, 0.66), head=(0, 0, 0.71)", "neck=(0, 0, 1.05), head=(0, 0, 1.1)")
    answer = posed(tmp_path, str(gnome(tmp_path, wrong)), "cheer")
    assert next(iter(answer)) == "broken" and "came away" in answer["broken"][0] and "fix" in answer
    assert answer["poses"][0]["broken"] and answer["poses"][0].get("clipping") != "nothing runs into anything"


STOOL = "k.box('Seat', (0.5, 0.45, 0.06), at=(0, 0, 0.17), mat='wood')\nk.lathe('Leg', [(0, 0), (0.08, 0), (0.08, 0.15), (0, 0.15)], mat='wood')\n"
BOOK = "k.box('Cover', (0.3, 0.2, 0.03), at=(0, 0, 0.015), mat='leather')\n"
ROBE = "k.lathe('Robe skirt', [(0.26, 0.06), (0.2, 0.22), (0.17, 0.34)], mat='fabric', wall=0.01)\n"


def thing(folder: Path, name: str, script: str) -> Path:
    """A thing built by the asset kit in its own file."""
    made = folder / f"{name}.py"
    made.write_text(
        f"import sys\nsys.path.insert(0, {str(HERE)!r})\nimport bpy, os\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
        f"os.chdir({str(folder)!r})\nimport asset_kit as k\n" + script + f"k.finish('{name}', glb=False)\n"
    )
    built = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(made)], capture_output=True, text=True, timeout=600)
    assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-1000:]
    return folder / f"{name}.blend"


@needs_blender
def test_a_figure_sits_on_a_thing_and_holds_one_with_its_skirt_over_its_thighs(tmp_path: Path) -> None:
    figure = gnome(tmp_path, ROBE + SAID)
    stool, book = thing(tmp_path, "stool", STOOL), thing(tmp_path, "book", BOOK)
    answer = posed(tmp_path, str(figure), "read", "--seat", str(stool), "--hold", str(book))
    pose = answer["poses"][0]
    assert answer["seat_m"] == pytest.approx(0.2, abs=0.01) and answer["seat_fits_m"] > 0
    assert any("hang loose" in note and "Robe skirt" in note for note in answer["notes"]) and "broken" not in answer
    assert pose["balance"] == "seated" and pose["held"] == ["book: read, left and right hand"]
    left, right = pose["hands_m"]["left"], pose["hands_m"]["right"]
    assert left[0] > 0 > right[0] and left[2] > answer["seat_m"]
    read = tmp_path / "scene.py"
    read.write_text(
        "import bpy, json\n"
        "dg = bpy.context.evaluated_depsgraph_get()\n"
        "skirt = bpy.data.objects['Robe skirt'].evaluated_get(dg)\n"
        "out = {'names': sorted(o.name for o in bpy.context.scene.objects), 'transparent': bpy.context.scene.render.film_transparent,\n"
        "       'front': min((skirt.matrix_world @ v.co).y for v in skirt.data.vertices), 'camera': bpy.context.scene.camera.name}\n"
        "print('READ ' + json.dumps(out))\n"
    )
    ran = subprocess.run([BLENDER, "-b", answer["file"], "--factory-startup", "--python", str(read)], capture_output=True, text=True, timeout=300)
    scene = json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("READ "))[5:])
    assert {"stool", "book"} <= set(scene["names"]) and not scene["transparent"] and scene["camera"] == "Camera"
    # The skirt has moved forward over the lap, past where it stood
    assert scene["front"] < -0.29


@needs_blender
def test_a_thing_that_is_not_there_is_refused_by_name(tmp_path: Path) -> None:
    run = subprocess.run([sys.executable, str(HERE / "pose_tool.py"), "pose", str(gnome(tmp_path, SAID)), "read", "--hold", "lantern", "--out", str(tmp_path / "out")],
                         capture_output=True, text=True, timeout=600, env={**os.environ, "BLENDER": BLENDER})
    assert run.returncode != 0 and "no part or group called 'lantern'" in run.stderr


@needs_blender
def test_a_part_that_swings_out_from_what_it_covered_is_said_to_stand_far_off(tmp_path: Path) -> None:
    script = tmp_path / "off.py"
    script.write_text(
        f"import json, sys\nsys.path.insert(0, {str(HERE)!r})\nimport numpy as np\nimport figure_parts\n"
        "rings = np.array([(0.2 * np.cos(a), 0.2 * np.sin(a), z) for z in np.linspace(0, 1, 30) for a in np.linspace(0, 6.28, 30)])\n"
        "rest = np.concatenate([rings, rings * (1.05, 1.05, 0.5)])\n"
        "pieces = [np.arange(900), np.arange(900, 1800)]\n"
        "out = []\n"
        "for name in ('Robe skirt', 'Left arm'):\n"
        "    whole = figure_parts.Whole(rest, pieces, [], ['Body', name], [[], []])\n"
        "    horn = rest.copy()\n"
        "    horn[900:, 1] -= (0.5 - horn[900:, 2]) * 1.2\n"
        "    out.append(whole.torn(horn))\n"
        "print('OFF ' + json.dumps(out))\n"
    )
    ran = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script)], capture_output=True, text=True, timeout=300)
    skirt, arm = json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("OFF "))[4:])
    assert skirt == ["Robe skirt stands far off the body it covered"] and arm == []


@needs_blender
def test_brushes_and_legs_pressed_together_are_left_out_and_the_worst_overlap_is_said_first(tmp_path: Path) -> None:
    script = tmp_path / "seen.py"
    script.write_text(
        f"import json, sys\nsys.path.insert(0, {str(HERE)!r})\nimport pose_kit\n"
        "found = lambda share, faces: {'inside_percent': share, 'crossing_faces': faces}\n"
        "print('SEEN ' + json.dumps(pose_kit.seen({'left thigh and right thigh': found(6, 90), 'head and left upper arm': found(1, 12),\n"
        "                                          'left hand and torso': found(8, 10), 'right forearm and torso': found(20, 80)})))\n"
    )
    ran = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script)], capture_output=True, text=True, timeout=300)
    said = json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("SEEN "))[5:])
    assert said == ["right forearm and torso", "left hand and torso"]


@needs_blender
def test_a_free_hand_a_skirt_would_cover_rests_outside_it(tmp_path: Path) -> None:
    wide = "k.lathe('Robe skirt', [(0.42, 0.04), (0.34, 0.22), (0.2, 0.34)], mat='fabric', wall=0.01)\n"
    answer = posed(tmp_path, str(gnome(tmp_path, wide + SAID)), '{"left_hand": {"at": [0.1, 0.05, -0.99]}}')
    read = tmp_path / "hand.py"
    read.write_text(
        "import bpy, json\n"
        "from mathutils import Vector\n"
        "from mathutils.bvhtree import BVHTree\n"
        "dg = bpy.context.evaluated_depsgraph_get()\n"
        "skirt = BVHTree.FromObject(bpy.data.objects['Robe skirt'], dg)\n"
        "arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')\n"
        "hand = next(b for b in arm.pose.bones if b.name in ('hand.L', 'LeftHand') or ('hand' in b.name.lower() and b.name.endswith('L')))\n"
        "spot = arm.matrix_world @ ((hand.head + hand.tail) / 2)\n"
        "out = Vector((spot.x, spot.y, 0)).normalized()\n"
        "place = bpy.data.objects['Robe skirt'].matrix_world.inverted()\n"
        "hit = skirt.ray_cast(place @ spot, (place.to_3x3() @ out).normalized(), 1.0)\n"
        "print('OUT ' + json.dumps(hit[0] is None))\n"
    )
    ran = subprocess.run([BLENDER, "-b", answer["file"], "--factory-startup", "--python", str(read)], capture_output=True, text=True, timeout=300)
    assert json.loads(next(line for line in ran.stdout.splitlines() if line.startswith("OUT "))[4:]), ran.stdout[-2000:]


@needs_blender
def test_joints_said_wrongly_are_refused_in_a_sentence(tmp_path: Path) -> None:
    script = tmp_path / "wrong.py"
    script.write_text(f"import sys\nsys.path.insert(0, {str(HERE)!r})\nimport asset_kit as k\nk.joints('quadruped', tail=(0, 0, 0))\n")
    ran = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script)], capture_output=True, text=True, timeout=300)
    assert ran.returncode == 1 and "A quadruped has no joint tail" in ran.stdout + ran.stderr
