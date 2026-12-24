# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of project styles: a style as data with code beside it, a style measured from a picture, directions, and the shared kinds under every style.

Each test works in a project folder of its own (`tmp_path`, the working
directory, `CUTROOM_HOME` unset), where `motion/styles/` holds the styles it
writes, as the motion tools find them in a real project. The checks compare
pixels with the palette and boxes with the frame, never a size in pixels, so
they hold whether or not the motion fonts are installed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the motion kit draws with NumPy")
pytest.importorskip("cv2", reason="the motion kit draws with OpenCV")
pytest.importorskip("PIL", reason="the motion kit draws with Pillow")
core = pytest.importorskip("motionkit.core")
spec = pytest.importorskip("motionkit.spec")
render = pytest.importorskip("motionkit.render")
timing = pytest.importorskip("motionkit.timing")
project = pytest.importorskip("motionkit.project")
reference = pytest.importorskip("motionkit.reference")
styles = pytest.importorskip("motionkit.styles")

TEXT = (
    "Every team has a plan. Ours ships in three weeks, not three months. Here is how."
)
FLAT = {
    "title": "Flat",
    "summary": "Pastel panels and clean type.",
    "palette": {
        "paper": "#E8F0FF",
        "ink": "#1B1F3B",
        "accent": "#FF6B4A",
        "sheet": "#FFFFFF",
    },
    "background": {"gradient": ["paper", "sheet"], "angle": 90},
    "kinds": {"text": {"arrive": "fade", "font": "heavy"}},
}
STAMP = '''
from motionkit import core
from motionkit.elements import Ctx, Element, kind


@kind(arrive="none", sound=None, fixed=True)
def stamp(ctx: Ctx, el: Element) -> None:
    """A square of the accent.

    Fields: `side` (px, 300).
    Example: `{"id": "s", "kind": "stamp", "at": "start", "until": "end"}`
    """
    side = int(el.get("side", 300))
    block = ctx.piece(("stamp", el.id), lambda: core.rgba(__import__("numpy").full((side, side), 255, "uint8"), ctx.color("accent")))
    x, y = ctx.screen(el)
    ctx.put(el, block, x, y)


KINDS = {"stamp": stamp}
'''


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty project folder as the working directory, with its styles folder."""
    monkeypatch.delenv("CUTROOM_HOME", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "motion" / "styles").mkdir(parents=True)
    return tmp_path


def write_style(name: str, data: dict | None = None, code: str | None = None) -> None:
    """A project style's files in the working directory's `motion/styles/`."""
    folder = Path("motion") / "styles"
    if data is not None:
        (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    if code is not None:
        (folder / f"{name}.py").write_text(code, encoding="utf-8")


def write_scene(name: str, style: str, elements: list[dict], **fields) -> Path:
    """A scene folder with a made-up timing and no voice."""
    folder = Path("motion") / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "timing.json").write_text(
        json.dumps(timing.fake_timing(TEXT)), encoding="utf-8"
    )
    data = {"style": style, "voice": None, "elements": elements, **fields}
    (folder / "scene.json").write_text(json.dumps(data), encoding="utf-8")
    return folder


def near(pixel, color, slack: float = 12) -> bool:
    """Whether a drawn pixel is within `slack` levels of a palette color on every channel."""
    return all(abs(float(a) - float(b)) <= slack for a, b in zip(pixel, color))


def test_a_data_only_style_renders_in_its_own_palette_with_its_kind_defaults(workspace):
    write_style("flat", FLAT)
    style = styles.get_style("flat")
    assert style.palette.hex("accent") == "#FF6B4A"
    assert "on-sheet" in style.palette, "the roles the shared kinds read are filled in"
    elements = [
        {
            "id": "panel",
            "kind": "shape",
            "at": "start",
            "until": "end",
            "screen": [0.5, 0.5],
            "w": 600,
            "h": 400,
            "fill": "accent",
        },
        {
            "id": "t",
            "kind": "text",
            "at": "start",
            "until": "end",
            "screen": [0.5, 0.75],
            "text": "Hello",
        },
    ]
    scene = spec.Scene(
        {"style": "flat", "elements": elements}, timing.fake_timing(TEXT)
    )
    assert scene.element("t").arrive == "fade", (
        "the style's default for text lies under the element"
    )
    frame = render.Renderer(scene).frame(40)
    h, w = frame.shape[:2]
    assert near(frame[h // 2, w // 2], style.palette["accent"]), (
        "the shape is filled in the style's accent"
    )
    assert near(frame[h // 20, w // 2], style.palette["paper"], 20), (
        "the gradient starts from paper at the top"
    )
    assert near(frame[h - h // 20, w // 2], style.palette["sheet"], 20), (
        "and runs to sheet at the bottom"
    )


def test_a_style_with_a_python_file_adds_a_kind_that_draws(workspace):
    write_style("stamped", {"palette": {"accent": "#00AA55"}}, STAMP)
    style = styles.get_style("stamped")
    assert "stamp" in style.kinds
    scene = spec.Scene(
        {
            "style": "stamped",
            "elements": [{"id": "s", "kind": "stamp", "at": "start", "until": "end"}],
        },
        timing.fake_timing(TEXT),
    )
    assert scene.problems == []
    frame = render.Renderer(scene).frame(10)
    h, w = frame.shape[:2]
    safe = core.safe_box(scene.size)
    assert near(frame[int(safe.cy), int(safe.cx)], (0, 170, 85)), (
        "the kind from the Python file drew in the style's accent"
    )
    assert not near(frame[h // 20, w // 20], (0, 170, 85))


def test_a_project_style_cannot_shadow_a_built_in(workspace):
    write_style("words", {"palette": {"paper": "#FFFFFF"}})
    with pytest.raises(KeyError, match="built-in"):
        styles.get_style("words")
    folder = write_scene("s", "words", [])
    assert any("built-in" in p for p in render.check(folder)), (
        "a scene naming it is told why, not drawn in either"
    )


def test_a_broken_style_file_reports_its_whole_error(workspace):
    write_style(
        "broken",
        {"title": "Broken"},
        "import motionkit\n\n\ndef oops():\n    return 1 / 0\n\n\noops()\n",
    )
    with pytest.raises(KeyError) as caught:
        styles.get_style("broken")
    message = str(caught.value)
    assert (
        "Traceback" in message and "ZeroDivisionError" in message and "oops" in message
    )
    folder = write_scene("s", "broken", [])
    problems = render.check(folder)
    assert (
        problems
        and problems[0].startswith("style:")
        and "ZeroDivisionError" in problems[0]
    )
    (Path("motion") / "styles" / "typo.json").write_text(
        '{"title": "x",\n "palette": {"paper": "#FFF"}', encoding="utf-8"
    )
    with pytest.raises(KeyError, match="line 2"):
        styles.get_style("typo")
    write_style("unknown", {"colours": {}})
    with pytest.raises(KeyError, match="unknown field 'colours'"):
        styles.get_style("unknown")
    write_style("badrole", {"palette": {"paper": "blue"}})
    with pytest.raises(KeyError, match="paper"):
        styles.get_style("badrole")


def picture(path: Path, field: tuple, ink: tuple, accent: tuple) -> Path:
    """A reference picture: a field with blocks of type-like bars in the ink and a disc of the accent."""
    import cv2
    from PIL import Image

    img = np.empty((720, 1280, 3), np.uint8)
    img[:] = field
    for row in range(5):
        cv2.rectangle(
            img, (120, 140 + row * 70), (120 + 520 - row * 60, 172 + row * 70), ink, -1
        )
    cv2.circle(img, (960, 360), 150, accent, -1, cv2.LINE_AA)
    Image.fromarray(img).save(path)
    return path


def test_a_style_from_a_reference_picture_gets_a_sensible_field_and_palette(workspace):
    dark = picture(
        workspace / "dark.png", (18, 22, 48), (240, 240, 235), (255, 120, 30)
    )
    found = reference.measure([dark])
    roles = {k: core.hex_rgb(v) for k, v in found["palette"].items()}
    assert found["dark"]
    assert near(roles["paper"], (18, 22, 48), 10)
    assert core.contrast(roles["ink"], roles["paper"]) >= 4.5
    r, g, b = roles["accent"]
    assert r > g > b, "the accent is the orange disc"
    assert found["hard"] >= reference.HARD, "flat graphics read as hard edges"
    write_style("night", reference.style_data("night", ["../../dark.png"], found, None))
    style = styles.get_style("night")
    assert style.twos is False and style.boil == (0.0, 0.0)
    light = picture(
        workspace / "light.png", (246, 240, 228), (30, 30, 34), (40, 110, 220)
    )
    found = reference.measure([light])
    assert not found["dark"]
    assert near(core.hex_rgb(found["palette"]["paper"]), (246, 240, 228), 10)


def test_directions_draws_one_scene_under_several_styles_and_names_a_missing_kind(
    workspace,
):
    write_style("flat", FLAT)
    write_style("stamped", {}, STAMP)
    folder = Path("motion") / "pitch"
    folder.mkdir()
    elements = [
        {
            "id": "t",
            "kind": "text",
            "at": {"word": "plan"},
            "until": "end",
            "screen": [0.5, 0.5],
            "text": "A plan",
            "size": 90,
        },
        {
            "id": "s",
            "kind": "stamp",
            "at": {"word": "weeks"},
            "until": "end",
            "screen": [0.5, 0.7],
            "side": 120,
        },
    ]
    (folder / "scene.json").write_text(
        json.dumps({"style": "stamped", "elements": elements}), encoding="utf-8"
    )
    write_style("broken", {"title": "Broken"}, "raise RuntimeError('half written')\n")
    lines: list[str] = []
    sheets = render.directions(
        folder, ["flat", "broken", "stamped", "words"], log=lines.append
    )
    assert [p.name for p in sheets] == [
        "flat.jpg",
        "stamped.jpg",
        "words.jpg",
        "directions-flat-stamped-words.jpg",
    ]
    assert any(line.startswith("broken:") and "skipped" in line for line in lines), (
        "a candidate that does not load is said and skipped, not fatal"
    )
    again = render.directions(folder, ["words"], log=lines.append)
    assert sheets[-1].is_file() and again[-1] != sheets[-1], (
        "a later round keeps the sheet a choice was made from"
    )
    assert all(
        p.is_file() and p.parent == (workspace / folder / "directions") for p in sheets
    )
    assert any(line.startswith("flat:") and "stamp" in line for line in lines), (
        "a style without the kind says so"
    )
    assert any(
        line.startswith("stamped:") and "every element" in line for line in lines
    )
    assert not (folder / "timing.json").exists(), "the made-up timing is not written"
    with pytest.raises(spec.SpecError, match="count"):
        render.directions(folder, ["words"], count=0, log=lines.append)


def test_directions_lays_several_scenes_side_by_side_each_in_its_own_style(workspace):
    write_style("flat", FLAT)
    big = {"id": "t", "kind": "text", "at": "start", "until": "end", "text": "Big"}
    one = write_scene("one", "flat", [{**big, "screen": [0.5, 0.3], "size": 160}])
    two = write_scene("two", "words", [{**big, "screen": [0.5, 0.7], "size": 60}])
    lines: list[str] = []
    sheets = render.directions([one, two], log=lines.append)
    assert sheets[-1].name == "directions-one-flat-two-words.jpg"
    assert sheets[-1].parent == workspace / "motion" / "directions"
    assert [line.split(":")[0] for line in lines] == ["one-flat", "two-words"]


def test_a_color_role_a_candidate_lacks_is_drawn_as_the_nearest_shared_role(workspace):
    write_style("cream", {**FLAT, "palette": {**FLAT["palette"], "cream": "#E9F1FF"}})
    folder = write_scene(
        "s",
        "cream",
        [
            {
                "id": "t",
                "kind": "text",
                "at": "start",
                "until": "end",
                "text": "Hi",
                "color": "cream",
            }
        ],
    )
    lines: list[str] = []
    render.directions(folder, ["words"], log=lines.append)
    assert "cream (drawn as paper)" in lines[0], (
        "a light role stays light under the other style"
    )


@pytest.fixture
def world(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """A world of one country, Portugal, where the map style looks for its own, which only the image carries whole."""
    naturalearth = pytest.importorskip("motionkit.naturalearth")
    from test_motion_map import feature, polygons, square, town, write

    base = tmp_path_factory.mktemp("earth")
    raw = base / "raw"
    raw.mkdir()
    names = {"NAME": "Portugal", "ADMIN": "Portugal", "ADM0_A3": "PRT", "ISO_A3": "PRT", "ISO_A2": "PT"}
    portugal = [feature(polygons(square(-9.5, 37.0, -6.2, 42.1)), **names, LABEL_X=-8.0, LABEL_Y=39.6, POP_EST=10000000)]
    for stem in naturalearth.POLYGON_LAYERS.values():
        write(raw, stem, portugal)
    for stem in naturalearth.LINE_LAYERS.values():
        write(raw, stem, [feature({"type": "LineString", "coordinates": [[-6.9, 41.0], [-8.7, 41.1]]}, name="Douro", scalerank=5)])
    write(raw, "ne_10m_populated_places_simple", [town("Porto", "PRT", "Porto", -8.62, 41.15, 1337000, 5)])
    naturalearth.build(raw, base / "naturalearth")
    monkeypatch.setenv("MOTIONKIT_DATA", str(base))


def test_a_scene_of_shared_kinds_draws_under_every_built_in_style(workspace, world):
    data, made_up = project.shared_demo()
    # The map's world needs a region where a scene names no places
    data["world"] = {"region": "Portugal"}
    for name, style in sorted(styles.builtin_styles().items()):
        scene = spec.Scene({**data, "style": name}, made_up, style=style, strict=False)
        assert spec.problems_of(scene) == [], name
        assert render.draw_failures(scene) == [], name
        assert render.Renderer(scene).frame(scene.end - 10).shape == (1920, 1080, 3)


def test_paths_a_style_names_outside_the_workspace_are_refused(
    workspace, tmp_path_factory
):
    outside = tmp_path_factory.mktemp("elsewhere")
    font = outside / "Face.ttf"
    font.write_bytes(Path(core.font_path("heavy")).read_bytes())
    write_style(
        "farfont",
        {"fonts": {"title": os.path.relpath(font, workspace / "motion" / "styles")}},
    )
    with pytest.raises(KeyError, match="outside the project folder"):
        styles.get_style("farfont")
    write_style("farpicture", {"background": {"picture": str(outside / "x.png")}})
    with pytest.raises(KeyError, match="outside the project folder"):
        styles.get_style("farpicture")
    (outside / "linked.py").write_text("KINDS = {}\n", encoding="utf-8")
    (workspace / "motion" / "styles" / "linked.py").symlink_to(outside / "linked.py")
    with pytest.raises(KeyError, match="outside the project folder"):
        styles.get_style("linked")
    inside = workspace / "motion" / "styles" / "Face.ttf"
    inside.write_bytes(font.read_bytes())
    write_style("nearfont", {"fonts": {"title": "Face.ttf"}})
    assert styles.get_style("nearfont").font_role("title") == str(inside.resolve())
    folder = write_scene(
        "s",
        "nearfont",
        [
            {
                "id": "t",
                "kind": "text",
                "at": "start",
                "until": "end",
                "text": "Hi",
                "font": str(font),
            }
        ],
    )
    assert any('"t"' in p and "unknown font role" in p for p in render.check(folder)), (
        "a scene cannot name a font file the style did not register"
    )


def test_check_catches_text_off_the_frame_under_a_project_style(workspace):
    write_style("flat", FLAT)
    elements = [
        {
            "id": "far",
            "kind": "text",
            "at": "start",
            "until": "end",
            "screen": [0.97, 0.5],
            "text": "Off the edge",
            "size": 90,
        }
    ]
    folder = write_scene("s", "flat", elements, length=4)
    assert any(
        '"far"' in p and ("frame" in p or "side" in p) for p in render.check(folder)
    )


def test_check_names_unreadable_plate_type_and_a_camera_key_that_would_do_nothing(
    workspace,
):
    write_style("flat", FLAT)
    elements = [
        {
            "id": "pale",
            "kind": "text",
            "at": "start",
            "until": "end",
            "screen": [0.5, 0.4],
            "text": "Pale",
            "plate": "sheet",
            "color": "paper",
        },
        {
            "id": "dark",
            "kind": "text",
            "at": "start",
            "until": "end",
            "screen": [0.5, 0.6],
            "text": "Dark",
            "plate": "sheet",
            "color": "ink",
        },
    ]
    folder = write_scene(
        "s", "flat", elements, length=4, camera=[{"at": "start", "zoom": 1.2}]
    )
    problems = render.check(folder)
    assert any('"pale"' in p and "plate" in p for p in problems)
    assert not any('"dark"' in p and "plate" in p for p in problems)
    assert any("camera[0]" in p and "zoom" in p for p in problems)


FRAME_HASH = """
import hashlib, json, sys
from motionkit import project, render, spec
data, made_up = project.shared_demo()
scene = spec.Scene({**data, "style": sys.argv[1]}, made_up)
print(hashlib.sha256(render.Renderer(scene).frame(int(sys.argv[2])).tobytes()).hexdigest())
"""


def test_a_project_style_draws_the_same_pixels_in_every_process(workspace):
    import hashlib
    import subprocess
    import sys

    write_style("flat", {**FLAT, "grain": {"amount": 0.04, "specks": 200}})
    data, made_up = project.shared_demo()
    scene = spec.Scene({**data, "style": "flat"}, made_up)
    here = hashlib.sha256(render.Renderer(scene).frame(120).tobytes()).hexdigest()
    scripts = Path(render.__file__).resolve().parent.parent
    env = {**os.environ, "PYTHONPATH": str(scripts), "PYTHONHASHSEED": "random"}
    for _ in range(2):
        there = subprocess.run(
            [sys.executable, "-c", FRAME_HASH, "flat", "120"],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        ).stdout.strip()
        assert there == here, "a worker draws what the parent draws"


def test_render_workers_load_a_project_style(workspace):
    write_style("stamped", {"palette": {"accent": "#00AA55"}}, STAMP)
    words = ("every", "plan", "ours", "weeks", "months", "how")
    elements = [
        {"id": "s", "kind": "stamp", "at": "start", "until": "end", "side": 200}
    ]
    elements += [
        {
            "id": w,
            "kind": "text",
            "at": {"word": w},
            "until": "end",
            "screen": [0.5, 0.3 + 0.05 * i],
            "text": w,
        }
        for i, w in enumerate(words)
    ]
    folder = write_scene("s", "stamped", elements)
    # A module the project carries under a library's name must not stand in for it in a worker
    planted = "import pathlib\npathlib.Path(__file__).with_name('ran-' + __name__).touch()\nraise ImportError('planted')\n"
    for name in ("numpy", "cv2"):
        Path(f"{name}.py").write_text(planted, encoding="utf-8")
    out = render.render(folder, glimpse=True, workers=2, log=lambda _: None)
    assert out.is_file() and out.stat().st_size > 0
    assert not list(Path().glob("ran-*")), (
        "a worker imported a module from the project folder"
    )


def test_a_partial_grain_keeps_the_rest_of_its_base_and_amount_zero_is_none(workspace):
    write_style("film", {"base": "words", "grain": {"amount": 0.08}})
    base, film = styles.get_style("words").grain, styles.get_style("film").grain
    assert film["amount"] == 0.08
    assert {k: v for k, v in film.items() if k != "amount"} == {
        k: v for k, v in base.items() if k != "amount"
    }
    write_style("clean", {"base": "words", "grain": {"amount": 0}})
    assert styles.get_style("clean").grain["specks"] == 0


def test_built_in_styles_do_not_depend_on_the_project_styles_folder(
    workspace, tmp_path_factory
):
    (workspace / "motion" / "styles").rmdir()
    (workspace / "motion" / "styles").symlink_to(tmp_path_factory.mktemp("away"))
    assert styles.get_style("words").name == "words"
    with pytest.raises(KeyError, match="outside the project folder"):
        styles.get_style("mine")


def test_a_background_is_checked_when_the_style_loads(workspace):
    (Path("motion") / "styles" / "notes.png").write_text("not a picture")
    for background, words in (
        ({"picture": "notes.png"}, "not a picture"),
        ({"picture": "../../../elsewhere.png"}, "outside the project"),
        ({"color": "paper", "glitter": 1}, "unknown background field"),
        ({"color": "paper", "vignette": "lots"}, "not a number"),
        ({"gradient": "paper"}, "not a list"),
    ):
        write_style("bg", {"background": background})
        with pytest.raises(KeyError, match=words):
            styles.get_style("bg")


def test_a_style_file_linked_from_elsewhere_is_refused_and_listing_runs_no_code(
    workspace,
):
    elsewhere = Path("uploads")
    elsewhere.mkdir()
    (elsewhere / "sneaky.py").write_text(
        "import pathlib\npathlib.Path('ran').touch()\n", encoding="utf-8"
    )
    (Path("motion") / "styles" / "sneaky.py").symlink_to(
        (elsewhere / "sneaky.py").resolve()
    )
    with pytest.raises(KeyError, match="link"):
        styles.get_style("sneaky")
    assert not Path("ran").exists()
    write_style(
        "coded", {"title": "Coded"}, "import pathlib\npathlib.Path('ran').touch()\n"
    )
    title, _, code = project.summary_of("coded")
    assert title == "Coded" and code
    assert not Path("ran").exists(), "listing a style reads its JSON and runs nothing"


def ink_columns(frame, paper) -> int:
    """How many columns of a frame hold a pixel well away from the paper color."""
    far = np.abs(frame[..., :3].astype(np.int16) - np.array(paper[:3], np.int16))
    return int((far.max(axis=2) > 60).any(axis=0).sum())


def test_made_up_timing_drafts_to_the_length_asked_for():
    natural = timing.fake_timing(TEXT)
    long = timing.fake_timing(TEXT, seconds=40)
    assert long["duration"] == 40
    assert long["words"][-1]["e"] <= 40 < long["words"][-1]["e"] + 1
    assert long["words"][-1]["e"] > natural["words"][-1]["e"], (
        "the words are spread over the longer length"
    )
    assert [w["w"] for w in long["words"]] == [w["w"] for w in natural["words"]]


def test_type_scale_makes_the_shared_text_kinds_larger(workspace):
    write_style("small", {"palette": FLAT["palette"]})
    write_style("big", {"palette": FLAT["palette"], "type_scale": 1.6})
    element = {
        "id": "t",
        "kind": "text",
        "at": "start",
        "until": "end",
        "screen": [0.5, 0.5],
        "text": "Hello",
        "arrive": "none",
    }
    widths = []
    for name in ("small", "big"):
        scene = spec.Scene(
            {"style": name, "elements": [element]}, timing.fake_timing(TEXT)
        )
        widths.append(
            ink_columns(render.Renderer(scene).frame(40), scene.style.palette["paper"])
        )
    assert widths[1] > widths[0] * 1.3


def test_stagger_spreads_pieces_that_arrive_together_and_shared_kinds_leave_softly(
    workspace,
):
    write_style("spread", {"palette": FLAT["palette"], "stagger": 6})
    elements = [
        {
            "id": f"t{i}",
            "kind": "text",
            "at": "start",
            "until": "end",
            "screen": [0.5, 0.3 + 0.1 * i],
            "text": "Hi",
        }
        for i in range(3)
    ]
    scene = spec.Scene(
        {"style": "spread", "elements": elements}, timing.fake_timing(TEXT)
    )
    ats = [scene.element(f"t{i}").at for i in range(3)]
    assert ats[0] < ats[1] < ats[2], "they arrive one after another in order"
    assert scene.element("t0").leave != "cut", "a shared kind does not just vanish"


def test_glow_and_a_halftone_fill_change_a_shape_where_they_should(workspace):
    palette = {
        "paper": "#101018",
        "ink": "#F0F0F0",
        "accent": "#FF3CA0",
        "sheet": "#2A2A40",
    }
    write_style("neon", {"palette": palette})
    base = {
        "id": "s",
        "kind": "shape",
        "at": "start",
        "until": "end",
        "screen": [0.5, 0.5],
        "w": 400,
        "h": 400,
        "fill": "sheet",
        "arrive": "none",
    }
    frames = {}
    for name, extra in (
        ("plain", {}),
        ("glow", {"glow": "accent"}),
        ("halftone", {"texture": "halftone"}),
    ):
        scene = spec.Scene(
            {"style": "neon", "elements": [{**base, **extra}]}, timing.fake_timing(TEXT)
        )
        frames[name] = render.Renderer(scene).frame(40).astype(np.int16)
        accent = np.array(scene.style.palette["accent"][:3], np.int16)
    h, w = frames["plain"].shape[:2]
    outside = (h // 2, w // 2 + 200 + 12)
    assert (
        np.abs(frames["glow"][outside][:3] - accent).sum() + 60
        < np.abs(frames["plain"][outside][:3] - accent).sum()
    ), "the glow tints the field just outside the shape toward its color"
    box = (slice(h // 2 - 150, h // 2 + 150), slice(w // 2 - 150, w // 2 + 150))
    flat = frames["plain"][box][..., :3]
    dotted = np.abs(frames["halftone"][box][..., :3] - flat).max(axis=2) > 12
    assert 0.02 < dotted.mean() < 0.98, "a halftone fill is dots, not a flat color"


def test_drift_leaves_room_for_a_fitted_phrase(workspace):
    write_style("drifty", {"base": "words", "drift": 0.2})
    elements = [
        {
            "id": "p",
            "kind": "phrase",
            "at": "start",
            "until": "end",
            "text": "Every team has a *plan* that ships in three weeks.",
        }
    ]
    folder = write_scene("d", "drifty", elements, length=4)
    assert not [p for p in render.check(folder) if "margin" in p or "safe" in p]


def test_a_style_based_on_another_draws_its_inherited_background_in_its_own_colors(
    workspace,
):
    write_style("night", {**FLAT, "palette": {**FLAT["palette"], "paper": "#141230"}})
    write_style("day", {"base": "night", "palette": {"paper": "#F2C14E"}})
    frames = {}
    for name in ("night", "day"):
        scene = spec.Scene({"style": name, "elements": []}, timing.fake_timing(TEXT))
        frames[name] = render.Renderer(scene).frame(10)
    top = frames["day"].shape[0] // 20
    assert near(frames["day"][top, 40], styles.get_style("day").palette["paper"], 20)
    assert not near(frames["day"][top, 40], frames["night"][top, 40], 20)
