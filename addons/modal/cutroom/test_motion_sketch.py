# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the Whiteboard Sketch: the SVG stroke reader, the icon finder and its drawing order, and the style's drawing.

The SVG reader and the icon finder are the standard library alone, so
their tests run anywhere. The style's own drawing needs NumPy, OpenCV, and
Pillow; a machine without one skips those tests, saying which is missing.
The icon library (`MOTIONKIT_DATA`) and the motion fonts (`MOTIONKIT_FONTS`)
are needed only by the tests that read every icon, find one by words, or
check the demo, whose layout is measured in those fonts; the rest build
their drawings from shapes. A test that runs `check` on a scene folder
works in its own folder, made the project folder (`CUTROOM_HOME`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from motionkit import icons, svgpath


def near(a: tuple[float, float], b: tuple[float, float], tol: float = 1e-6) -> bool:
    """Whether two points are within `tol` of each other."""
    return math.dist(a, b) <= tol


# --- the SVG reader ---------------------------------------------------------


def test_an_arc_is_the_half_circle_between_its_ends_on_the_side_its_sweep_names():
    (up,) = svgpath.parse_path("M0 0 A5 5 0 0 1 10 0")
    (down,) = svgpath.parse_path("M0 0 A5 5 0 0 0 10 0")
    for stroke in (up, down):
        assert near(stroke.points[0], (0, 0)) and near(stroke.points[-1], (10, 0))
        assert all(abs(math.dist(p, (5, 0)) - 5) < 1e-6 for p in stroke.points), "every point is on the circle"
    assert max(p[1] for p in up.points) < 1e-9, "a positive sweep turns clockwise on screen, over the top"
    assert min(p[1] for p in down.points) > -1e-9, "a negative sweep goes under"


def test_an_arc_too_small_to_reach_is_scaled_up_and_a_zero_radius_is_a_line():
    (scaled,) = svgpath.parse_path("M0 0 A1 1 0 0 1 10 0")
    assert all(abs(math.dist(p, (5, 0)) - 5) < 1e-6 for p in scaled.points)
    (flat,) = svgpath.parse_path("M0 0 A0 3 0 0 1 10 0")
    assert flat.points == [(0.0, 0.0), (10.0, 0.0)]


def test_the_large_arc_flag_takes_the_long_way_round():
    (short,) = svgpath.parse_path("M0 0 A10 10 0 0 1 10 10")
    (long_,) = svgpath.parse_path("M0 0 A10 10 0 1 1 10 10")
    assert long_.length() > 2.5 * short.length()
    assert abs(short.length() - math.pi * 10 / 2) < 0.05, "a quarter of a circle of radius 10"


def test_relative_commands_move_from_the_current_point_and_numbers_after_a_move_are_lines():
    (stroke,) = svgpath.parse_path("m10 10 5 0 l0 5 h-5 z")
    assert stroke.closed
    assert stroke.points == [(10, 10), (15, 10), (15, 15), (10, 15), (10, 10)]


def test_packed_numbers_and_touching_arc_flags_read_as_the_specification_says():
    packed = svgpath.parse_path("M17 5H9.5a1 1 0 000 7h5")[0].points
    spaced = svgpath.parse_path("M17 5 H9.5 a1 1 0 0 0 0 7 h5")[0].points
    assert packed == spaced
    assert svgpath.parse_path("M.5.5L-1-2l1e1 0")[0].points == [(0.5, 0.5), (-1, -2), (9, -2)]


def test_smooth_curves_reflect_the_last_control_point():
    (cubic,) = svgpath.parse_path("M0 0 C0 10 10 10 10 0 S20 -10 20 0", step=0.1)
    second = [p for p in cubic.points if 10 < p[0] < 20]
    assert min(p[1] for p in second) < -7, "the S curve bulges the other way, as its reflected control point says"
    (quad,) = svgpath.parse_path("M0 0 Q5 10 10 0 T20 0", step=0.1)
    assert min(p[1] for p in quad.points if p[0] > 10) == pytest.approx(-5, abs=0.05)


def test_a_close_starts_the_next_stroke_at_the_closed_strokes_start():
    first, second = svgpath.parse_path("M2 2 h4 v4 z l3 0")
    assert first.closed and first.points[-1] == (2, 2)
    assert second.points == [(2, 2), (5, 2)]


def test_bad_path_data_raises():
    with pytest.raises(svgpath.PathError):
        svgpath.parse_path("10 10 L 5 5")
    with pytest.raises(svgpath.PathError):
        svgpath.parse_path("M0 0 A5 5 0 2 1 10 0")


def test_shapes_trace_their_outlines():
    circle = svgpath.ellipse(12, 12, 5, 5)
    assert circle.closed and all(abs(math.dist(p, (12, 12)) - 5) < 1e-9 for p in circle.points)
    oval = svgpath.ellipse(0, 0, 9, 3)
    assert max(p[0] for p in oval.points) == pytest.approx(9) and max(p[1] for p in oval.points) == pytest.approx(3, abs=0.01)
    rounded = svgpath.rect(2, 4, 20, 10, rx=3)
    xs = [p[0] for p in rounded.points]
    ys = [p[1] for p in rounded.points]
    assert (min(xs), min(ys), max(xs), max(ys)) == pytest.approx((2, 4, 22, 14))
    assert min(math.dist(p, (2, 4)) for p in rounded.points) > 0.8, "the corner is rounded off"
    assert svgpath.rect(0, 0, 10, 4, ry=9).points == svgpath.rect(0, 0, 10, 4, rx=5, ry=2).points, (
        "a missing radius takes the other's value, and each is clamped to half its side"
    )


def test_a_document_is_read_in_order_with_every_element_kind():
    doc = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
      <path d="M1 1h4" /><circle cx="12" cy="12" r="2" /><rect x="1" y="1" width="4" height="4" rx="1" />
      <line x1="0" y1="0" x2="3" y2="4" /><polyline points="0,0 1,1 2,0" /><polygon points="0 0 4 0 2 3" />
      <ellipse cx="5" cy="5" rx="3" ry="1" /><text>ignored</text></svg>"""
    drawing = svgpath.parse_svg(doc)
    assert drawing.box == (0, 0, 24, 24)
    assert [len(s.points) > 1 for s in drawing.strokes] == [True] * 7
    assert drawing.strokes[0].points == [(1, 1), (5, 1)]
    assert drawing.strokes[3].length() == pytest.approx(5)
    assert drawing.strokes[5].closed and drawing.strokes[5].points[0] == drawing.strokes[5].points[-1]


def test_every_icon_in_the_library_reads_inside_its_box():
    names = icons.icon_names()
    if not names:
        pytest.skip(f"the icon library is not installed at {icons.icon_root()}")
    for name in names:
        drawing = icons.icon_drawing(name)
        assert drawing.strokes, name
        assert all(-1.5 <= x <= 25.5 and -1.5 <= y <= 25.5 for s in drawing.strokes for x, y in s.points), name


# --- the icon finder --------------------------------------------------------

NAMES = ("house", "house-plus", "houses", "dollar-sign", "badge-dollar-sign", "banknote", "user", "users", "lightbulb", "factory", "car", "car-front")


def test_the_finder_ranks_the_exact_name_then_names_holding_every_word():
    assert icons.find_icons("house", names=NAMES)[:2] == ["house", "houses"]
    assert icons.find_icons("Dollar", names=NAMES)[0] == "dollar-sign", "a word matches a longer name, fewest extra words first"
    assert icons.find_icons("cars", names=NAMES)[0] == "car", "a plural finds its singular"
    assert icons.find_icons("dollar sign", names=NAMES)[0] == "dollar-sign"


def test_everyday_words_find_icons_named_otherwise():
    assert icons.find_icons("money", names=NAMES)[0] == "banknote"
    assert icons.find_icons("idea", names=NAMES) == ["lightbulb"]
    assert icons.find_icons("home", names=NAMES)[0] == "house"
    assert icons.find_icons("qwertyuiop", names=NAMES) == []


LIBRARY = (
    *("mango", "toilet", "videotape", "ticket", "pipette", "car-taxi-front", "venetian-mask"),
    *("paper-bag", "file-text", "newspaper", "alarm-plus", "alarm-clock", "flame", "fire-extinguisher", "truck", "school", "bus", "glass-water", "droplet"),
)


def test_an_icon_is_taken_only_by_its_name_all_its_words_or_an_everyday_word(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(icons, "icon_names", lambda: LIBRARY)
    for query in ("man", "tax", "oil", "tap", "tick", "pipe", "fire truck", "school bus"):
        with pytest.raises(KeyError, match="near: "):
            icons.resolve_icon(query)
    taken = {"glass of water": "glass-water", "alarm": "alarm-clock", "paper": "file-text", "fire": "flame", "mask": "venetian-mask", "trucks": "truck"}
    assert {query: icons.resolve_icon(query) for query in taken} == taken
    assert icons.find_icons("man", names=LIBRARY) == ["mango"], "a near miss is still offered"


def test_an_icon_that_cannot_be_found_says_why(tmp_path, monkeypatch):
    monkeypatch.setenv("MOTIONKIT_DATA", str(tmp_path))
    with pytest.raises(KeyError, match="not installed"):
        icons.resolve_icon("house")


def test_strokes_are_drawn_outline_first_from_the_top_and_dots_last():
    outline = svgpath.Stroke([(3, 21), (3, 10), (12, 3), (21, 10), (21, 21), (3, 21)], True)
    door = svgpath.Stroke([(9, 21), (9, 13), (15, 13), (15, 21)])
    dot = svgpath.Stroke([(12, 17), (12.01, 17)])
    order = icons.drawing_order([dot, door, outline])
    assert order[0].points[0] == (12, 3), "the outline comes first, entered at its top"
    assert order[-1] is dot
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(order[0].points, order[0].points[1:]))
    assert area < 0, "a closed stroke turns counterclockwise on screen"
    line = icons.drawing_order([svgpath.Stroke([(20, 5), (2, 5)])])[0]
    assert line.points[0] == (2, 5), "a lone line is drawn left to right"


# --- the style's drawing ----------------------------------------------------


def numpy_kit():
    """NumPy and the style module, or a skip naming what is missing."""
    np = pytest.importorskip("numpy", reason="the sketch style draws with NumPy")
    pytest.importorskip("cv2", reason="the sketch style draws with OpenCV")
    pytest.importorskip("PIL", reason="the sketch style draws with Pillow")
    from motionkit.styles import sketch

    return np, sketch


def test_a_drawing_plan_moves_the_pen_along_every_stroke_in_order():
    np, sketch = numpy_kit()
    strokes = [np.array([[0.0, 0.0], [100.0, 0.0]]), np.array([[0.0, 50.0], [10.0, 50.0]])]
    plan = sketch.StrokePlan.of(strokes)
    assert np.allclose(plan.pen(0.0), (0, 0)) and np.allclose(plan.pen(1.0), (10, 50))
    a, b = plan.spans
    assert a[1] < b[0], "the pen lifts between strokes"
    assert (a[1] - a[0]) > (b[1] - b[0]), "a longer stroke takes longer"
    assert len(plan.visible(a[1] + 1e-6)) == 1 and len(plan.visible(1.0)) == 2
    xs = [plan.pen(t)[0] for t in np.linspace(0, a[1], 12)]
    assert all(x1 >= x0 for x0, x1 in zip(xs, xs[1:])), "the pen runs forward along a stroke"


def test_writing_wipes_letter_by_letter_and_the_pen_rides_the_ink():
    np, sketch = numpy_kit()
    words = sketch.Lettering.of("Plan it", 80)
    wipes = [words.wipe(t) for t in np.linspace(0, 1, 30)]
    assert all(b >= a for a, b in zip(wipes, wipes[1:]))
    assert np.array_equal(words.revealed(1.0), words.mask)
    half = words.revealed(0.5)
    assert 0 < int(half.astype(bool).sum()) < int(words.mask.astype(bool).sum())
    x, y = words.pen(0.3)
    assert 0 <= x <= words.mask.shape[1] and 0 <= y <= words.mask.shape[0]


def test_a_marker_stroke_covers_its_line_with_round_caps_and_nothing_far_from_it():
    np, sketch = numpy_kit()
    mask = np.zeros((100, 200), np.uint8)
    sketch.marker(mask, np.array([[20.0, 50.0], [180.0, 50.0]]), 12, seed=1)
    assert mask[50, 20:181].min() > 200
    assert mask[50, 15] > 100, "the cap reaches past the stroke's end"
    assert mask[:30].max() == 0 and mask[70:].max() == 0
    dot = np.zeros((40, 40), np.uint8)
    sketch.marker(dot, np.array([[20.0, 20.0], [20.1, 20.0]]), 10, seed=2)
    assert dot[20, 20] == 255 and dot[20, 11] == 0, "a dot is a round dab a little wider than the stroke"


def test_the_hand_is_drawn_the_same_every_time_with_its_tip_on_the_nib():
    np, sketch = numpy_kit()
    a = sketch.hand(2, sketch.COLORS["accent"], 1.0)
    b = sketch.hand.__wrapped__(2, sketch.COLORS["accent"], 1.0)
    assert np.array_equal(a.rgba, b.rgba)
    tx, ty = (int(round(v)) for v in a.tip)
    near_tip = a.rgba[ty - 6 : ty + 1, tx : tx + 8]
    assert near_tip[..., 3].max() == 255, "the nib is at the tip"
    other = sketch.hand(5, sketch.COLORS["accent"], 1.0)
    assert not np.array_equal(a.rgba, other.rgba), "a skin tone changes the drawing"


def test_the_hand_follows_the_pen_glides_between_near_drawings_and_leaves_between_far_ones():
    np, sketch = numpy_kit()

    def pen_at(x: float):
        return lambda f: (x, 100.0)

    jobs = [
        sketch.Job(0, 20, pen_at(100), (0, 0, 0)),
        sketch.Job(30, 50, pen_at(300), (1, 1, 1)),
        sketch.Job(200, 220, pen_at(500), (2, 2, 2)),
    ]

    def screen(p):
        return p

    size = (1080, 1920)
    assert sketch.hand_at(jobs, 10, screen, size) == ((100, 100), (0, 0, 0))
    (x, _), _ = sketch.hand_at(jobs, 25, screen, size)
    assert 100 < x < 300, "between near drawings the hand glides from one to the next"
    assert sketch.hand_at(jobs, 120, screen, size) is None, "between far drawings it is off the frame"
    (lx, ly), _ = sketch.hand_at(jobs, 55, screen, size)
    assert lx > 300 and ly > 100, "it leaves toward the lower right"


def test_shapes_close_and_arrows_end_in_their_head():
    np, sketch = numpy_kit()
    (box,) = sketch.shape_strokes("box", (100, 100), (200, 100))
    assert np.hypot(*(box[-1] - box[0])) < 30, "a box comes back past its start"
    shaft, head = sketch.shape_strokes("arrow", (0, 0), (0, 0), [(0, 0), (300, 0)])
    assert np.allclose(head[1], shaft[-1]), "the head's point is the shaft's end"
    with pytest.raises(KeyError):
        sketch.shape_strokes("hexagon", (0, 0), (10, 10))


def test_the_whiteboard_is_the_same_every_time_and_close_to_the_board_color():
    np, sketch = numpy_kit()
    a = sketch.whiteboard(320, 240, "x")
    assert np.array_equal(a, sketch.whiteboard(320, 240, "x"))
    assert np.abs(a.mean(axis=(0, 1)) - np.array(sketch.COLORS["board"])).max() < 6


def test_building_the_whiteboard_holds_little_more_than_its_picture():
    import tracemalloc

    np, sketch = numpy_kit()
    shapes = [{"id": f"d{i}", "kind": "draw", "shape": "circle", "place": [900 * (i % 3), 900 * (i // 3)], "size": 200} for i in range(9)]
    tracemalloc.start()
    try:
        world = sketch.build_world({"elements": shapes}, (1080, 1920))
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    picture = world.pyramid.levels[0].nbytes
    assert peak < 6 * picture, f"building the whiteboard peaked at {peak / picture:.1f} times its picture"


# --- the style's kinds, world, and demo ----------------------------------------

TEXT = "Draw the first box. Then write a word beside it, and wipe the old one away before the end."


def scene_kit():
    """NumPy, the style module, and the engine modules a scene needs, or a skip naming what is missing."""
    np, sketch = numpy_kit()
    from motionkit import render, spec, timing

    return np, sketch, render, spec, timing


def sketch_scene(elements: list[dict], camera: list[dict] | None = None):
    """A whiteboard scene over a made-up timing of `TEXT`, raising on any problem."""
    _, _, _, spec, timing = scene_kit()
    data: dict = {"style": "sketch", "elements": elements}
    if camera:
        data["camera"] = camera
    return spec.Scene(data, timing.fake_timing(TEXT))


def needs_library() -> None:
    """Skip, saying why, where the icon library or the motion fonts are not installed."""
    from motionkit import core

    if not icons.icon_names():
        pytest.skip(f"the icon library is not installed at {icons.icon_root()}")
    if not core.motion_fonts_installed():
        pytest.skip("the motion fonts are not installed; the demo is laid out in them")


def darkest(img, view, size, box: tuple[float, float, float, float]) -> float:
    """The darkest channel mean of the pixels a world box covers in a frame."""
    W, H = size
    x0, y0 = (box[0] - view.cx) * view.zoom + W / 2, (box[1] - view.cy) * view.zoom + H / 2
    x1, y1 = (box[2] - view.cx) * view.zoom + W / 2, (box[3] - view.cy) * view.zoom + H / 2
    region = img[int(y0) : int(y1) + 1, int(x0) : int(x1) + 1].astype(float).mean(axis=2)
    return float(region.min())


def test_an_erase_leaves_only_a_ghost_of_what_it_wipes():
    np, sketch, render, _, _ = scene_kit()
    scene = sketch_scene(
        [
            {"id": "b", "kind": "draw", "shape": "box", "at": {"word": "draw"}, "until": "end", "place": [400, 400], "w": 360, "h": 220, "weight": 16, "dur": 12},
            {"id": "e", "kind": "erase", "at": {"word": "wipe"}, "until": "end", "targets": ["b"], "dur": 20},
        ]
    )
    renderer = render.Renderer(scene)
    erase = scene.element("e")
    top_edge = (260, 280, 540, 300)
    before = erase.at - 2
    after = erase.at + 20 + sketch.LEAVE + 2
    ink = darkest(renderer.frame(before), scene.camera.at(before), scene.size, top_edge)
    ghost = darkest(renderer.frame(after), scene.camera.at(after), scene.size, top_edge)
    assert ink < 120, "the box is drawn in dark marker"
    assert ink < ghost and ghost > 200, "once wiped, only a faint ghost of it is left"


def test_the_pen_hand_finishes_leaving_as_an_eraser_comes_in_but_never_glides_across_one():
    _, sketch = numpy_kit()

    def pen_at(x: float):
        return lambda f: (x, 100.0)

    def screen(p):
        return p

    size = (1080, 1920)
    near = [sketch.Job(0, 20, pen_at(100), (0, 0, 0)), sketch.Job(40, 60, pen_at(300), (0, 0, 0))]
    assert sketch.hand_at(near, 30, screen, size) is not None, "without an erase between them the hand glides"
    wiped = [*near, sketch.Job(22, 35, pen_at(0), None)]
    assert sketch.hand_at(wiped, 24, screen, size) is not None, "it may still be leaving as the eraser comes in"
    assert sketch.hand_at(wiped, 30, screen, size) is None, "it neither glides across the erase nor comes back during it"
    (x, _), _ = sketch.hand_at(wiped, 37, screen, size)
    assert x > 300, "after the erase it comes back in from the lower right"


def test_an_arrow_between_two_drawings_stops_short_of_both():
    _, sketch, _, _, _ = scene_kit()
    from motionkit import core

    scene = {
        "elements": [
            {"id": "a", "kind": "draw", "shape": "step", "place": [0, 0], "size": 120},
            {"id": "b", "kind": "draw", "shape": "step", "place": [0, 500], "size": 120},
            {"id": "x", "kind": "draw", "shape": "arrow", "from": "a", "to": "b", "gap": 20, "bend": 0},
        ]
    }

    def place(ref):
        return core.resolve(scene, ref)

    boxes = sketch._boxes(scene, place)
    arrow = sketch.sketch_of(scene["elements"][2], place, boxes)
    shaft = arrow.strokes[0]
    assert shaft[0][1] > boxes("a")[3] + 15, "it leaves the first drawing's edge a gap behind"
    assert shaft[-1][1] < boxes("b")[1] - 15, "its point stops a gap short of the second"


def test_words_that_run_into_a_picture_are_found_but_a_mark_round_over_or_beside_them_or_a_wiped_drawing_is_not():
    _, sketch = numpy_kit()
    words = {"id": "w", "kind": "write", "text": "Start small", "place": [0, 0], "size": 90}
    crowded = {"elements": [words, {"id": "c", "kind": "draw", "shape": "step", "place": [120, -30], "size": 140}]}
    assert sketch.layout_problems(crowded), "a numbered step over the words is found"
    marks = [
        {"shape": "box", "place": [200, -30], "w": 520, "h": 160},
        {"place": [200, -30], "w": 520, "h": 160},
        {"shape": "circle", "place": [200, -30], "w": 560, "h": 200},
        {"shape": "cross", "place": [200, -30], "size": 300},
        {"shape": "check", "place": [480, -30], "size": 120},
    ]
    for mark in marks:
        drawn = {"elements": [words, {"id": "k", "kind": "draw", **mark}]}
        assert sketch.layout_problems(drawn) == [], f"a {mark.get('shape', 'box')} drawn round, over, or beside words is meant to touch them"
    wiped = {
        "elements": [
            {"id": "old", "kind": "write", "text": "Willpower", "place": [0, 0], "size": 90},
            {"id": "e", "kind": "erase", "targets": ["old"]},
            words,
        ]
    }
    assert sketch.layout_problems(wiped) == [], "words written where others were wiped are not crowded by them"


def scene_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, elements: list[dict]) -> Path:
    """A whiteboard scene folder of these elements over fake timing of `TEXT`, made the project folder."""
    _, _, _, _, timing = scene_kit()
    monkeypatch.setenv("CUTROOM_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "motion" / "case"
    folder.mkdir(parents=True)
    (folder / "timing.json").write_text(json.dumps(timing.fake_timing(TEXT)), encoding="utf-8")
    (folder / "scene.json").write_text(json.dumps({"style": "sketch", "elements": elements}), encoding="utf-8")
    return folder


def test_check_lists_words_that_run_into_a_drawing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _, _, render, _, _ = scene_kit()
    elements = [
        {"id": "w", "kind": "write", "text": "Start small", "at": "start", "until": "end", "place": [300, 400], "size": 90},
        {"id": "c", "kind": "draw", "shape": "step", "at": {"word": "write"}, "until": "end", "place": [420, 370], "size": 140},
    ]
    assert '"w" and "c" run into each other on the board' in render.check(scene_folder(tmp_path, monkeypatch, elements))


def test_check_lists_an_icon_it_cannot_be_sure_of_with_the_near_misses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _, _, render, _, _ = scene_kit()
    monkeypatch.setattr(icons, "icon_names", lambda: LIBRARY)
    elements = [
        {"id": "i", "kind": "draw", "icon": "fire truck", "at": "start", "until": "end", "place": [300, 400], "size": 200},
        {"id": "j", "kind": "draw", "icon": "qwertyuiop", "at": {"word": "write"}, "until": "end", "place": [900, 400], "size": 200},
    ]
    problems = render.check(scene_folder(tmp_path, monkeypatch, elements))
    assert any(p.startswith('"i": no icon is named') and "flame" in p and "truck" in p for p in problems), problems
    assert any(p.startswith('"j": no icon is named') for p in problems), problems


def test_check_lists_an_erase_of_something_not_on_the_board(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _, _, render, _, _ = scene_kit()
    elements = [
        {"id": "w", "kind": "write", "text": "Start small", "at": "start", "until": "end", "place": [300, 400], "size": 90},
        {"id": "e", "kind": "erase", "at": {"word": "wipe"}, "until": "end", "targets": ["w", "gone"]},
    ]
    problems = render.check(scene_folder(tmp_path, monkeypatch, elements))
    assert any(p.startswith('"e" erases "gone"') for p in problems), problems
    assert not any(p.startswith('"e" erases "w"') for p in problems)


def test_a_finished_drawing_painted_from_its_world_raster_covers_what_drawing_it_covered():
    np, sketch = numpy_kit()
    strokes = sketch.shape_strokes("circle", (300.0, 200.0), (180.0, 180.0), seed=3)
    on_screen, x0, y0 = sketch.ink_layer(strokes, 12, (600, 400), 1)
    kept, corner = sketch._finished_ink(strokes, 12, 1.0, 1)
    full_a = np.zeros((400, 600), np.uint8)
    full_a[y0 : y0 + on_screen.shape[0], x0 : x0 + on_screen.shape[1]] = on_screen
    full_b = np.zeros((400, 600), np.uint8)
    cx, cy = int(round(corner[0])), int(round(corner[1]))
    full_b[cy : cy + kept.shape[0], cx : cx + kept.shape[1]] = kept
    a, b = full_a > 128, full_b > 128
    assert (a & b).sum() / (a | b).sum() > 0.9, "the kept raster lies where the drawing was drawn"


def test_the_eraser_hand_is_drawn_the_same_every_time_with_the_eraser_under_its_hold():
    np, sketch = numpy_kit()
    a = sketch.gripped_eraser(2, 1.0)
    b = sketch.gripped_eraser.__wrapped__(2, 1.0)
    assert np.array_equal(a.rgba, b.rgba)
    hx, hy = (int(round(v)) for v in a.hold)
    assert a.rgba[hy, hx, 3] == 255
    assert not np.array_equal(a.rgba, sketch.gripped_eraser(5, 1.0).rgba), "a skin tone changes the drawing"


def test_the_board_grows_to_fill_every_close_shot_and_names_a_view_for_each_drawing():
    _, sketch, _, _, _ = scene_kit()
    size = (1080, 1920)
    far = [2400, 0, 2800, 300]
    scene = {
        "elements": [
            {"id": "s1", "kind": "draw", "shape": "step", "place": [0, 0], "size": 120},
            {"id": "w1", "kind": "write", "text": "Plan", "place": [120, 30], "size": 90},
        ],
        "camera": [{"at": "start", "view": {"box": far}}],
    }
    world = sketch.build_world(scene, size)
    assert {"wide", "board", "s1", "w1"} <= set(world.views)
    v = world.view({"box": far})
    bx0, by0, bx1, by1 = world.views["board"]["box"]
    half_w, half_h = size[0] / 2 / v.zoom, size[1] / 2 / v.zoom
    assert bx0 <= v.cx - half_w and v.cx + half_w <= bx1, "the board reaches past both sides of the shot"
    assert by0 <= v.cy - half_h and v.cy + half_h <= by1, "and past its top and bottom"


def test_an_icon_is_found_by_everyday_words_and_drawn_the_size_asked():
    _, sketch = numpy_kit()
    needs_library()
    drawn = sketch.sketch_of({"id": "i", "kind": "draw", "icon": "glass of water", "place": [500, 500], "size": 200}, lambda ref: tuple(ref))
    x0, y0, x1, y1 = drawn.box
    assert 100 < x1 - x0 <= 220 and 100 < y1 - y0 <= 220
    assert abs((x0 + x1) / 2 - 500) < 40 and abs((y0 + y1) / 2 - 500) < 40


def test_the_demo_keeps_words_clear_of_drawings_and_text_in_the_safe_area_in_both_orientations():
    _, sketch, render, _, _ = scene_kit()
    needs_library()
    data, _ = sketch.demo()
    assert sketch.layout_problems(data) == []
    for horizontal in (False, True):
        scene = render.demo_scene(sketch.STYLE, horizontal)
        assert render.still_stretches(scene) == []
        assert render.text_problems(scene) == []


def test_no_resting_shot_of_the_demo_cuts_a_drawing_with_the_frame_edge():
    _, sketch, render, _, _ = scene_kit()
    needs_library()
    for horizontal in (False, True):
        scene = render.demo_scene(sketch.STYLE, horizontal)
        W, H = scene.size
        boxes = sketch._boxes(scene.data, scene.place)
        wiped = {t: el.at for el in scene.elements if el.kind == "erase" for t in el.get("targets")}
        shown = [
            (el, sketch.element_box(el.data, scene.place, boxes))
            for el in scene.elements
            if el.kind == "draw" and el.get("shape") not in ("arrow", "line")
        ]
        sliced = set()
        for f in range(scene.frames):
            if not scene.camera.resting(f, scene.size):
                continue
            v = scene.camera.at(f)
            for el, (x0, y0, x1, y1) in shown:
                if el.at > f or wiped.get(el.id, scene.frames) <= f:
                    continue
                sx0, sy0 = (x0 - v.cx) * v.zoom + W / 2, (y0 - v.cy) * v.zoom + H / 2
                sx1, sy1 = (x1 - v.cx) * v.zoom + W / 2, (y1 - v.cy) * v.zoom + H / 2
                whole = sx0 >= 0 and sy0 >= 0 and sx1 <= W and sy1 <= H
                gone = sx1 <= 0 or sy1 <= 0 or sx0 >= W or sy0 >= H
                if not (whole or gone):
                    sliced.add((el.id, f))
        assert not sliced, f"{'horizontal' if horizontal else 'vertical'}: {sorted(sliced)[:5]}"
