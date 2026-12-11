# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-unreal-preview` (`preview.py`, `preview_overview.py`) without Unreal Engine or Blender.

The map is drawn from scenes shaped as `headless_inspect_scene` answers them: `SCENE` is part of one a daemon
answered for the NeonArena demo level, which gives no bounds, and `with_bounds` the same scene as a newer plugin
answers it. Blender, the MCP command, and the editor's Python are stand-ins on `PATH` that answer as the real ones
do, so what is tested is everything around them: the checks on what is asked, the answers, the exit statuses, the
backdrop, and the index. The renders themselves were made and looked at on a machine without a GPU.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("preview", HERE / "preview.py")
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)
import preview_overview  # noqa: E402

CUBE, CYLINDER = "/Engine/BasicShapes/Cube.Cube", "/Engine/BasicShapes/Cylinder.Cylinder"


def actor(label: str, kind: str, location: list[float], scale: list[float] | None = None, mesh: str | None = None,
          rotation: list[float] | None = None, **more: object) -> dict:
    """One actor as `headless_inspect_scene` lists it."""
    made = {"label": label, "name": label, "class": kind, "location": location, "rotation": rotation or [0, 0, 0],
            "scale": scale or [1, 1, 1], **more}
    if mesh:
        made["mesh"] = mesh
    return made


SCENE = {
    "world": "NeonArena",
    "game_mode": "/Script/HeadlessDemo.HeadlessArenaGameMode",
    "actors": [
        actor("WorldSettings", "WorldSettings", [0, 0, 0]),
        {**actor("Brush0", "Brush", [0, 0, 0]), "name": "Brush_0"},
        actor("AbstractNavData-Default", "AbstractNavData", [0, 0, 0]),
        actor("ArenaFloor", "StaticMeshActor", [0, 0, -25], [30, 30, 0.5], CUBE),
        actor("WallNorth", "StaticMeshActor", [1450, 0, 90], [1, 30, 2], CUBE),
        actor("WallSouth", "StaticMeshActor", [-1450, 0, 90], [1, 30, 2], CUBE),
        actor("PillarNorth", "StaticMeshActor", [880, 0, 85], [1.3, 1.3, 1.7], CYLINDER),
        actor("CenterRingDecal", "StaticMeshActor", [0, 0, 2], [0.85, 0.85, 1], "/Game/Meshes/SM_PedestalGlowRing.SM_PedestalGlowRing"),
        actor("Monolith", "StaticMeshActor", [0, 0, 412], [1, 1, 1], "/Game/Meshes/SM_Monolith.SM_Monolith"),
        actor("ArenaKeySun", "DirectionalLight", [0, 0, 1600], rotation=[-45, 135, 0], intensity=8, color=[1, 0.9, 0.8]),
        actor("EastMagentaFill", "PointLight", [0, 1050, 360], intensity=5000, color=[1, 0.1, 0.8]),
        actor("HeadlessPlayerStart", "PlayerStart", [0, 0, 110]),
        actor("HeadlessSkyAtmosphere", "SkyAtmosphere", [0, 0, 0]),
        actor("HeadlessFog", "ExponentialHeightFog", [0, 0, 120]),
        actor("HeadlessPostProcess", "PostProcessVolume", [0, 0, 0]),
    ],
}


def with_bounds(scene: dict) -> dict:
    """The scene as a plugin that gives `bounds` and `level` answers it, with a character and a bounded volume."""
    bounded = json.loads(json.dumps(scene))
    for entry in bounded["actors"]:
        shape = preview_overview.shape_outline(entry.get("mesh", ""), tuple(entry["location"]), tuple(entry["rotation"]), tuple(entry["scale"]))
        if shape is not None:
            xs, ys = [x for x, _ in shape[0]], [y for _, y in shape[0]]
            entry["bounds"] = {"origin": [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, entry["location"][2]],
                               "extent": [(max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2, 50]}
    bounded["actors"].append({**actor("Hero", "BP_HeroCharacter_C", [-600, -600, 90]), "bounds": {"origin": [-600, -600, 90], "extent": [40, 40, 90]}})
    bounded["actors"].append({**actor("KillZone", "TriggerVolume", [0, 0, -500]), "bounds": {"origin": [0, 0, -500], "extent": [90000, 90000, 100]}})
    bounded["level"] = "/Game/Maps/NeonArena"
    return bounded


def color_at(picture: Image.Image, scene: dict, at: tuple[float, float], size: int) -> tuple[int, int, int]:
    """The map's color where a world point is drawn, the map laid out again as `draw` lays it out."""
    plan = preview_overview.planned(scene)
    left, top, right, bottom = preview_overview.extent_of(plan.things)
    width, height = picture.size
    strip = max(44, size // 14)
    margin = max(24, size // 22)
    scale = min((width - 2 * margin) / (right - left), (height - strip - 2 * margin) / (bottom - top))
    x = width / 2 + (at[0] - (left + right) / 2) * scale
    y = (height - strip) / 2 + (at[1] - (top + bottom) / 2) * scale
    return picture.convert("RGB").getpixel((round(x), round(y)))


def test_a_scene_without_bounds_is_mapped_from_the_basic_shapes_and_dots_for_the_rest() -> None:
    picture, shown = preview_overview.draw(SCENE, 800)
    assert shown == {"level": "NeonArena", "actors": 8, "extent_m": [30.0, 30.0], "bounds": False}, (
        "machinery, sky, fog, and the sun are not counted; the floor's 30 m cube sets the extent; the unbounded volume is left out"
    )
    assert picture.size[0] == 800
    floor = color_at(picture, SCENE, (-700, -700), 800)
    wall = color_at(picture, SCENE, (-1450, -700), 800)
    assert floor[0] == floor[1] - 3 and 70 < floor[0] < 200, "the floor is a gray footprint"
    assert wall[0] > floor[0], "a wall, whose top is higher, is lighter than the floor it stands on"
    start = color_at(picture, SCENE, (0, 25), 800)
    assert start[1] > 150 and start[1] > start[0] + 50, "the player start is green"


def test_a_scene_with_bounds_draws_them_and_a_volume_does_not_stretch_the_map() -> None:
    scene = with_bounds(SCENE)
    picture, shown = preview_overview.draw(scene, 800)
    assert shown["bounds"] is True and shown["level"] == "NeonArena"
    assert shown["extent_m"] == [30.0, 30.0], "a 1800 m trigger volume is outlined, not fitted"
    assert shown["actors"] == 10
    hero = color_at(picture, scene, (-600, -575), 800)
    assert hero[2] > 200 and hero[2] > hero[0] + 80, "a character is blue"


def test_a_basic_shape_turned_about_its_yaw_is_drawn_turned() -> None:
    outline, top = preview_overview.shape_outline(CUBE, (0.0, 0.0, 0.0), (0.0, 45.0, 0.0), (1.0, 1.0, 2.0))
    assert max(x for x, _ in outline) == pytest.approx(50 * 2**0.5)
    assert len(outline) == 4 and top == pytest.approx(100)


def test_actors_of_no_known_size_are_dots_and_the_environment_is_named_by_kind() -> None:
    plan = preview_overview.planned(SCENE)
    dots = [thing.label for thing in plan.things if not thing.outline and thing.kind == "mesh"]
    assert dots == ["CenterRingDecal", "Monolith"]
    assert plan.environment == ["sun", "sky", "fog"] and plan.sun_yaw == 135


def test_a_sky_dome_mesh_is_environment_and_does_not_set_the_extent() -> None:
    dome = {
        "class": "StaticMeshActor", "label": "SM_SkySphere", "location": [0, 0, 0],
        "bounds": {"origin": [0, 0, 0], "extent": [1638400, 1638400, 1638400]},
    }
    floor = {
        "class": "StaticMeshActor", "label": "Floor", "location": [0, 0, 0],
        "bounds": {"origin": [0, 0, 0], "extent": [2000, 2000, 10]},
    }
    plan = preview_overview.planned({"level": "/Game/L", "actors": [dome, floor]})
    assert [thing.label for thing in plan.things] == ["Floor"] and plan.environment == ["sky"]
    assert preview_overview.draw({"level": "/Game/L", "actors": [dome, floor]}, 400)[1]["extent_m"] == [40.0, 40.0]


def test_an_empty_level_is_still_a_map() -> None:
    picture, shown = preview_overview.draw({"world": "Untitled_1", "actors": []}, 400)
    assert shown["actors"] == 0 and shown["extent_m"] == [10.0, 10.0]
    assert picture.size == (400, 400 + 44)


@pytest.mark.parametrize("answer, expected", [
    ({"ok": True, "structured": SCENE}, "NeonArena"),
    ({"ok": True, "text": json.dumps(SCENE)}, "NeonArena"),
])
def test_the_scene_is_read_from_structured_content_or_text(answer: dict, expected: str) -> None:
    assert preview.scene_of(answer)["world"] == expected


def test_a_scene_cut_short_is_read_whole_from_its_file_which_is_then_removed(tmp_path: Path) -> None:
    whole = tmp_path / "headless_inspect_scene.txt"
    whole.write_text(json.dumps(SCENE))
    assert preview.scene_of({"ok": True, "text": json.dumps(SCENE)[:100], "full_text": str(whole)})["world"] == "NeonArena"
    assert not whole.exists()


def test_an_answer_with_no_scene_is_refused() -> None:
    with pytest.raises(preview.Failed, match="lists no actors"):
        preview.scene_of({"ok": True, "text": "{}"})


@pytest.fixture
def session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project folder and a `PATH` whose `selkies-modal-project` names it, as a session's does."""
    folder = tmp_path / "workspace" / "projects" / "default"
    folder.mkdir(parents=True)
    tools = tmp_path / "bin"
    tools.mkdir()
    stand_in(tools / "selkies-modal-project", f"print({str(folder)!r})")
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.chdir(folder)
    return folder


def stand_in(path: Path, body: str) -> Path:
    """A command on `PATH` written in Python, run by the interpreter running the tests."""
    path.write_text(f"#!{sys.executable}\nimport json, sys, time\nfrom pathlib import Path\n{body}\n")
    path.chmod(0o755)
    return path


def run(*arguments: str) -> tuple[int, dict]:
    """Run the command as the agent does, and return its status and its last line of JSON."""
    ran = subprocess.run([sys.executable, str(HERE / "preview.py"), *arguments], capture_output=True, text=True, timeout=60)
    return ran.returncode, json.loads(ran.stdout.strip().splitlines()[-1])


def test_an_overview_of_a_saved_scene_is_saved_indexed_and_answered(session: Path) -> None:
    (session / "neon.json").write_text(json.dumps(with_bounds(SCENE)))
    status, answer = run("overview", "--scene", "neon.json", "--size", "512")
    assert status == 0, answer
    assert answer["ok"] and answer["kind"] == "overview" and answer["level"] == "/Game/Maps/NeonArena"
    assert answer["actors"] == 10 and answer["extent_m"] == [30.0, 30.0]
    picture = Path(answer["picture"])
    assert picture.parent == session / "renders" / "previews" / "overview" and picture.name.startswith("neonarena-")
    with Image.open(picture) as made:
        assert made.size[0] == 512
    index = json.loads((session / "renders" / "previews" / "index.json").read_text())
    assert index[0]["kind"] == "overview" and index[0]["picture"] == str(picture) and index[0]["source"] == "/Game/Maps/NeonArena"


def test_the_index_is_newest_first_and_keeps_fifty(session: Path) -> None:
    for number in range(55):
        preview.indexed("asset", f"thing-{number}", session / f"thing-{number}.png", "x.glb")
    index = json.loads((session / "renders" / "previews" / "index.json").read_text())
    assert len(index) == 50 and index[0]["name"] == "thing-54" and index[-1]["name"] == "thing-5"
    preview.indexed("asset", "thing-20", session / "thing-20.png", "x.glb")
    index = json.loads((session / "renders" / "previews" / "index.json").read_text())
    assert [entry["name"] for entry in index].count("thing-20") == 1 and index[0]["name"] == "thing-20"


@pytest.mark.parametrize("arguments, said", [
    (["asset", "../outside.glb"], "outside this project's folder"),
    (["asset", "link.glb"], "outside this project's folder"),
    (["asset", "notes.txt"], "not .txt"),
    (["asset", "missing.glb"], "not a file"),
    (["asset", "chest.glb", "--name", "Chest_1"], "is not a name"),
    (["asset", "chest.glb", "--size", "4096"], "between 64 and 1024"),
    (["unreal-asset", "/Game/../Engine/Thing"], "not a /Game asset path"),
    (["unreal-asset", "/Engine/BasicShapes/Cube"], "not a /Game asset path"),
    (["overview", "--size", "9000"], "between 64 and 2048"),
    (["overview", "--scene", "../outside.json"], "outside this project's folder"),
    (["teleport"], "invalid choice"),
])
def test_what_is_asked_wrongly_is_refused_with_status_2_and_a_sentence(session: Path, arguments: list[str], said: str) -> None:
    (session.parent / "outside.glb").write_bytes(b"glTF")
    (session.parent / "outside.json").write_text("{}")
    (session / "link.glb").symlink_to(session.parent / "outside.glb")
    (session / "notes.txt").write_text("notes")
    (session / "chest.glb").write_bytes(b"glTF")
    status, answer = run(*arguments)
    assert status == 2 and answer["ok"] is False and said in answer["error"]


def test_a_rendered_overview_is_the_level_exported_and_rendered_and_refused_with_status_4_without_the_exporter(
        session: Path, blender: Path) -> None:
    stand_in(blender.parent / "selkies-modal-unreal-python", EDITOR_PYTHON)
    status, answer = run("overview", "--render", "--size", "256")
    assert status == 0, answer
    assert answer["rendered"] is True and answer["level"] == "/Game/Maps/NeonArena" and answer["extent_m"] == [1.0, 1.0]
    picture = Path(answer["picture"])
    assert picture.parent == session / "renders" / "previews" / "overview" and picture.name.startswith("neonarena-")
    (session / "unsupported").write_text("")
    status, answer = run("overview", "--render")
    assert status == 4 and "not offered" in answer["error"]
    status, answer = run("overview", "--render", "--scene", "neon.json")
    assert status == 2


def test_an_overview_where_unreal_engine_is_not_answering_ends_with_status_3(session: Path) -> None:
    stand_in(Path(os.environ["PATH"].split(os.pathsep)[0]) / "selkies-modal-unreal-mcp",
             'print(json.dumps({"ok": False, "error": "The MCP server is not answering."})); sys.exit(3)')
    status, answer = run("overview")
    assert status == 3 and answer["error"] == "The MCP server is not answering."


def test_an_overview_asks_the_daemon_for_the_scene(session: Path) -> None:
    stand_in(Path(os.environ["PATH"].split(os.pathsep)[0]) / "selkies-modal-unreal-mcp",
             f'assert sys.argv[1:] == ["call", "headless_inspect_scene", "{{}}"]\nprint(json.dumps({{"ok": True, "text": {json.dumps(json.dumps(SCENE))}}}))')
    status, answer = run("overview")
    assert status == 0 and answer["level"] == "NeonArena" and answer["bounds"] is False


BLENDER = '''
asked = json.loads(sys.argv[sys.argv.index("--") + 1])
assert "--factory-startup" in sys.argv and sys.argv[sys.argv.index("-t") + 1] == "4"
assert asked.get("clay") is asked.get("level"), "a level's render, and only it, is clay where Unreal Engine could not bake"
if "slow" in asked["file"]:
    time.sleep(30)
if "broken" in asked["file"]:
    print("MOODY_TOOL " + json.dumps({"error": "Blender could not read broken.glb: Bad GLB"}))
    sys.exit(0)
from PIL import Image
picture = Image.new("RGBA", (asked["size"], asked["size"]), (0, 0, 0, 0))
picture.paste((200, 120, 60, 255), (asked["size"] // 4, asked["size"] // 4, 3 * asked["size"] // 4, 3 * asked["size"] // 4))
picture.save(asked["out"])
views = []
for name in ("Front", "Right", "Back", "Top") if asked["views"] else ():
    path = asked["views_out"] + "-" + name.lower() + ".png"
    picture.resize((asked["size"] // 2, asked["size"] // 2)).save(path)
    views.append({"name": name, "picture": path})
print("MOODY_TOOL " + json.dumps({"picture": asked["out"], "views": views, "triangles": 12, "size_cm": [100.0, 100.0, 100.0]}))
'''


@pytest.fixture
def blender(session: Path) -> Path:
    """A Blender that answers as `preview_blender.py` does, a square in the middle of a transparent picture."""
    return stand_in(Path(os.environ["PATH"].split(os.pathsep)[0]) / "blender", BLENDER)


def test_an_asset_is_laid_over_the_backdrop_with_a_sheet_of_views(session: Path, blender: Path) -> None:
    (session / "assets").mkdir()
    (session / "assets" / "TreasureChest.glb").write_bytes(b"glTF")
    status, answer = run("asset", "assets/TreasureChest.glb", "--views", "--size", "256")
    assert status == 0, answer
    assert answer["name"] == "treasure-chest" and answer["device"] == "CPU" and answer["triangles"] == 12
    assert answer["picture"] == str(session / "renders" / "previews" / "assets" / "treasure-chest.png")
    assert answer["sheet"] == str(session / "renders" / "previews" / "assets" / "treasure-chest-views.png")
    with Image.open(answer["picture"]) as made:
        assert made.mode == "RGB" and made.getpixel((128, 128)) == (200, 120, 60)
        assert made.getpixel((2, 2)) == preview.BACKDROP[0] and made.getpixel((2, 253))[0] < 40, "the backdrop darkens downward"
    with Image.open(answer["sheet"]) as sheet:
        assert sheet.size == (256, 256)
    index = json.loads((session / "renders" / "previews" / "index.json").read_text())
    assert index[0] == {**index[0], "kind": "asset", "name": "treasure-chest", "source": str(session / "assets" / "TreasureChest.glb")}


def test_a_file_blender_cannot_read_fails_with_blenders_sentence(session: Path, blender: Path) -> None:
    (session / "broken.glb").write_bytes(b"glTF")
    status, answer = run("asset", "broken.glb")
    assert status == 1 and answer == {"ok": False, "error": "Blender could not read broken.glb: Bad GLB"}


def test_a_preview_past_its_bound_is_stopped(session: Path, blender: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (session / "slow.glb").write_bytes(b"glTF")
    monkeypatch.setattr(preview, "ASSET_SECONDS", 2.0)
    with pytest.raises(preview.Failed, match="longer than 2 s and was stopped"):
        preview.asset("slow.glb", None, False, None)


EDITOR_PYTHON = '''
script = Path(sys.argv[1]).read_text()
values = {}
exec(script.split("def say", 1)[0].split("import unreal", 1)[1], values)
if not values["path"]:
    level = {"file": values["out"], "level": "/Game/Maps/NeonArena", "baked": False}
    if Path("unsupported").exists():
        level = {"unsupported": "Unreal Engine's glTF exporter is not enabled here."}
    Path(values["out"]).write_bytes(b"glTF")
    Path(values["answer"]).write_text(json.dumps(level))
    sys.exit(0)
if "Missing" in values["path"]:
    Path(values["answer"]).write_text(json.dumps({"error": values["path"] + " is not an asset of this project."}))
    sys.exit(0)
Path(values["out"]).write_bytes(b"glTF")
source = Path("source.txt").read_text() if Path("source.txt").exists() else ""
Path(values["answer"]).write_text(json.dumps({"file": values["out"], "source_file": source, "baked": False}))
'''


def test_an_unreal_asset_is_exported_by_unreal_engine_and_rendered(session: Path, blender: Path) -> None:
    stand_in(blender.parent / "selkies-modal-unreal-python", EDITOR_PYTHON)
    status, answer = run("unreal-asset", "/Game/Props/SM_Chest", "--size", "128")
    assert status == 0, answer
    assert answer["source"] == "/Game/Props/SM_Chest" and answer["name"] == "sm-chest" and Path(answer["picture"]).is_file()
    assert "rendered_from" not in answer and "plain colors" in answer["note"], "with no source file, the export is rendered and said to be flat"
    status, answer = run("unreal-asset", "/Game/Props/Missing")
    assert status == 1 and answer["error"] == "/Game/Props/Missing is not an asset of this project."


def test_an_unreal_asset_imported_from_a_file_of_the_project_is_rendered_from_that_file(session: Path, blender: Path) -> None:
    stand_in(blender.parent / "selkies-modal-unreal-python", EDITOR_PYTHON)
    (session / "assets").mkdir()
    (session / "assets" / "chest.glb").write_bytes(b"glTF")
    (session / "source.txt").write_text(str(session / "assets" / "chest.glb"))
    status, answer = run("unreal-asset", "/Game/Props/SM_Chest")
    assert status == 0 and answer["rendered_from"] == str(session / "assets" / "chest.glb") and "note" not in answer
    (session / "source.txt").write_text("/elsewhere/chest.glb")
    status, answer = run("unreal-asset", "/Game/Props/SM_Chest")
    assert status == 0 and "rendered_from" not in answer, "a source outside the project folder is not read"


def test_an_unreal_asset_where_unreal_engine_is_not_answering_ends_with_status_3(session: Path, blender: Path) -> None:
    stand_in(blender.parent / "selkies-modal-unreal-python", 'print("The Unreal Editor is not open.", file=sys.stderr); sys.exit(1)')
    status, answer = run("unreal-asset", "/Game/Props/SM_Chest")
    assert status == 3 and "not answering" in answer["error"]
