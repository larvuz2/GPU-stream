# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of the Evidence Board: the string's hang, the cork and its frame, the pinned pieces, the world, and the demo.

The board draws with NumPy, OpenCV, and Pillow; a machine without one
skips these tests, saying which is missing. Fonts fall back to the system's
where the motion fonts are not installed, which changes how text looks but
not what these tests hold, except the demo's layout, which is measured in
those fonts and is skipped without them. A test that reads a picture or
runs `check` on a scene folder works in its own folder, made the project
folder (`CUTROOM_HOME`), since every file a scene names must lie inside it.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the board draws with NumPy")
pytest.importorskip("cv2", reason="the board draws with OpenCV")
pytest.importorskip("PIL", reason="the board draws with Pillow")
board = pytest.importorskip("motionkit.styles.board")


def length(points) -> float:
    """A polyline's length."""
    return float(np.hypot(*np.diff(points, axis=0).T).sum())


def test_string_hangs_through_both_pins_with_the_length_its_slack_gives():
    p0, p1 = (100.0, 200.0), (700.0, 260.0)
    curve = board.catenary(p0, p1, 1.06, 400)
    assert np.allclose(curve[0], p0) and np.allclose(curve[-1], p1)
    chord = math.dist(p0, p1)
    assert length(curve) == pytest.approx(1.06 * chord, rel=0.005)
    t = (curve[:, 0] - p0[0]) / (p1[0] - p0[0])
    line_y = p0[1] + (p1[1] - p0[1]) * t
    assert (curve[1:-1, 1] >= line_y[1:-1] - 1e-6).all(), "string sags below the line between its pins, never above"


def test_more_slack_sags_deeper_and_none_is_the_straight_line():
    p0, p1 = (0.0, 0.0), (500.0, 0.0)
    depth = [board.catenary(p0, p1, s)[:, 1].max() for s in (1.01, 1.05, 1.15)]
    assert depth[0] < depth[1] < depth[2]
    tight = board.catenary(p0, p1, 1.0)
    assert np.allclose(tight[:, 1], 0)


def test_the_lowest_point_leans_toward_the_lower_pin():
    curve = board.catenary((0.0, 0.0), (600.0, 200.0), 1.08, 600)
    lowest = curve[curve[:, 1].argmax()]
    assert lowest[0] > 300, "a string between a high and a low pin hangs lowest nearer the low one"
    assert lowest[1] >= 200 - 1e-6


def test_a_string_reversed_is_the_same_curve_reversed_and_a_plumb_one_is_straight():
    a = board.catenary((50.0, 80.0), (450.0, 30.0), 1.05, 50)
    b = board.catenary((450.0, 30.0), (50.0, 80.0), 1.05, 50)
    assert np.allclose(a, b[::-1])
    plumb = board.catenary((100.0, 0.0), (100.0, 400.0), 1.1)
    assert np.allclose(plumb[:, 0], 100)


def test_string_sways_on_twos_with_its_pins_held():
    p0, p1 = (0.0, 0.0), (800.0, 100.0)
    frames = [board.sway(p0, p1, 1.05, f, "s") for f in range(0, 120, 7)]
    assert all(np.allclose(s[0], p0) and np.allclose(s[-1], p1) for s in frames)
    assert np.array_equal(board.sway(p0, p1, 1.05, 10, "s"), board.sway(p0, p1, 1.05, 11, "s"))
    moved = max(np.abs(s - frames[0]).max() for s in frames)
    assert 0 < moved < 0.05 * 800, "it moves, a little"


def test_string_drawn_along_paints_only_its_first_stretch():
    canvas = np.full((300, 900, 3), 128.0, np.float32)
    pts = board.catenary((50.0, 100.0), (850.0, 100.0), 1.04, 120)
    board.draw_string(canvas, pts, 5.0, reveal=0.3)
    changed = np.abs(canvas - 128).max(axis=2) > 1
    cols = np.where(changed.any(axis=0))[0]
    assert cols.min() < 70 and cols.max() < 400, "a third of the string reaches a third of the way"
    full = np.full((300, 900, 3), 128.0, np.float32)
    board.draw_string(full, pts, 5.0)
    assert np.where((np.abs(full - 128).max(axis=2) > 1).any(axis=0))[0].max() > 830


def test_cork_is_the_same_every_time_and_its_tile_has_no_seam():
    a = board.cork(500, 400, "case")
    assert np.array_equal(a, board.cork(500, 400, "case"))
    assert not np.array_equal(a, board.cork(500, 400, "other"))
    tile = board.cork_tile("case").astype(np.float32)
    seam = np.abs(tile[:, -1] - tile[:, 0]).mean()
    inside = np.abs(tile[:, 1:] - tile[:, :-1]).mean()
    assert seam < inside * 1.5, "the tile's right edge runs on into its left as any two columns do"


def test_the_frame_rings_the_cork_and_the_wall_lies_beyond_it():
    canvas = board.cork(600, 500, "f")
    before = canvas.copy()
    board.frame(canvas, (100, 100, 500, 400), 40, "f")
    assert np.array_equal(canvas[250, 250], before[250, 250]), "the middle of the board is untouched"
    assert canvas[105, 300].mean() < before[105, 300].mean(), "the frame shades the cork beside it"
    wall = canvas[5:30, 5:30].mean()
    wood = canvas[80, 300].mean()
    assert wall < wood < before.mean(), "the wall is darker than the wood, the wood than the cork"


def test_building_the_board_holds_little_more_than_its_picture():
    import tracemalloc

    pins = [{"id": f"p{i}", "kind": "pin", "item": "sticky", "place": [900 * (i % 3), 900 * (i // 3)], "text": "Who?"} for i in range(9)]
    tracemalloc.start()
    try:
        world = board.build_world({"elements": pins}, (1080, 1920))
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    picture = world.pyramid.levels[0].nbytes
    assert peak < 4 * picture, f"building the board peaked at {peak / picture:.1f} times its picture"


def test_pieces_are_drawn_the_same_every_time_with_their_pin_on_them():
    makers = [
        lambda: board.polaroid("person", "Who?", 280, 1.0, seed=1),
        lambda: board.index_card(["Seen at 9", "Blue car"], "Oct 12", 380, 1.0, seed=2),
        lambda: board.clipping("Man missing", "Police ask for help", "car", 400, 1.0, seed=3),
        lambda: board.sticky("Where was he?", 240, 1.0, seed=4),
    ]
    for make in makers:
        a, b = make(), make()
        assert np.array_equal(a.rgba, b.rgba)
        x, y = (int(v) for v in a.pin)
        assert a.rgba[y, x, 3] == 255, "the pin goes into the piece, not beside it"


def test_a_card_grows_with_its_lines_and_a_sticky_note_stays_square():
    short = board.index_card(["one"], "", 380, 1.0, seed=1).rgba
    long_ = board.index_card(["one", "two", "three", "four", "five", "six", "seven"], "", 380, 1.0, seed=1).rgba
    assert long_.shape[0] > short.shape[0] and long_.shape[1] == short.shape[1]
    note = board.sticky("a long message that has to wrap onto several lines to fit", 240, 1.0, seed=1).rgba
    assert abs(note.shape[0] - note.shape[1]) <= 6


def test_a_stamp_is_rough_ink_in_the_string_red():
    piece = board.stamp("Classified", 80, 1.0, seed=3)
    inked = piece[..., 3] > 40
    assert inked.any()
    assert np.allclose(piece[inked][:, :3].mean(axis=0), board.COLORS["string"], atol=2)
    strong = (piece[..., 3] > 200).sum() / inked.sum()
    assert 0.05 < strong < 0.95, "the ink is uneven: some of the stamp prints full, some faint"


def test_a_pin_head_is_lit_from_the_upper_left():
    piece, (cx, cy) = board.pin_head(board.COLORS["pin-blue"], 16, 1.0)
    assert piece[int(cy), int(cx), 3] == 255
    upper_left = piece[int(cy - 7), int(cx - 7), :3].astype(int).sum()
    lower_right = piece[int(cy + 9), int(cx + 9), :3].astype(int).sum()
    assert upper_left > lower_right


def test_a_built_in_subject_is_a_snapshot_and_an_unknown_one_is_refused():
    photo = board.subject("person", 120, 3)
    assert photo.shape == (120, 120)
    assert photo[100, 60] < photo[10, 10], "a dark figure against a lighter backdrop"
    with pytest.raises(KeyError):
        board.subject("celebrity", 120)


def test_the_cork_grows_to_fill_every_close_shot_but_leaves_the_wide_one_its_frame():
    size = (1080, 1920)
    far = [3000, 0, 3300, 300]
    pins = [{"id": "p", "kind": "pin", "item": "sticky", "place": [0, 0], "text": "Who?"}]
    world = board.build_world({"elements": pins, "camera": [{"at": "start", "view": {"box": far}}]}, size)
    assert {"wide", "board", "p"} <= set(world.views)
    v = world.view({"box": far})
    bx0, by0, bx1, by1 = world.views["board"]["box"]
    half_w, half_h = size[0] / 2 / v.zoom, size[1] / 2 / v.zoom
    assert bx0 <= v.cx - half_w and v.cx + half_w <= bx1 and by0 <= v.cy - half_h and v.cy + half_h <= by1
    plain = board.build_world({"elements": pins}, size).views["board"]
    widened = board.build_world({"elements": pins, "camera": [{"at": "start", "view": "wide"}, {"at": 30, "view": "board"}]}, size).views["board"]
    assert widened == plain, "shots of the whole board do not grow it"


def test_a_pinned_photo_is_read_from_the_project_folder_and_one_outside_it_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from PIL import Image
    from motionkit import render, spec, timing

    monkeypatch.setenv("CUTROOM_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    text = "Here is the photo we found at the scene that night."
    means = []
    for name, shade in (("dark.png", 10), ("light.png", 245)):
        Image.new("RGB", (80, 60), (shade, shade, shade)).save(tmp_path / name)
        pin = {"id": "p", "kind": "pin", "item": "photo", "at": "start", "until": "end", "place": [0, 0], "file": name}
        scene = spec.Scene({"style": "board", "elements": [pin], "camera": [{"at": "start", "view": "p"}]}, timing.fake_timing(text), folder=tmp_path)
        frame = render.Renderer(scene).frame(scene.end).astype(float)
        means.append(frame[800:1100, 400:700].mean())
    assert means[1] - means[0] > 60, "the print shows the picture in the file"
    outside = {"style": "board", "elements": [{**pin, "file": "../elsewhere.png"}]}
    assert spec.Scene(outside, timing.fake_timing(text), folder=tmp_path, strict=False).problems


def test_check_lists_string_run_across_a_cards_words(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from motionkit import render

    elements = [
        {"id": "c", "kind": "pin", "item": "card", "at": "start", "until": "end", "place": [400, 300], "title": "Witness", "lines": ["Seen at the station", "9:40 PM, alone"]},
        {"id": "s", "kind": "string", "at": {"word": "string"}, "until": "end", "from": [0, 420], "to": [900, 420], "slack": 1.0},
    ]
    folder = scene_folder(tmp_path, monkeypatch, "A witness saw him at the station, and the string ties it all together.", elements)
    assert 'the string "s" runs over the words on "c"' in render.check(folder)


def scene_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, elements: list[dict]) -> Path:
    """A board scene folder of these elements over fake timing of `text`, in a project folder of its own under `tmp_path`."""
    from motionkit import timing

    project = tmp_path / "project"
    folder = project / "motion" / "case"
    folder.mkdir(parents=True)
    monkeypatch.setenv("CUTROOM_HOME", str(project))
    monkeypatch.chdir(project)
    (folder / "timing.json").write_text(json.dumps(timing.fake_timing(text)), encoding="utf-8")
    (folder / "scene.json").write_text(json.dumps({"style": "board", "elements": elements}), encoding="utf-8")
    return folder


def test_a_picture_is_only_a_built_in_subject_and_check_names_any_other_without_opening_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from PIL import Image
    from motionkit import render

    secret = tmp_path / "secret.png"
    Image.new("RGB", (40, 30), (200, 30, 30)).save(secret)
    pins = [
        {"id": "a", "kind": "pin", "item": "polaroid", "at": "start", "until": "end", "place": [0, 0], "picture": str(secret), "caption": "Him"},
        {"id": "b", "kind": "pin", "item": "clipping", "at": "start", "until": "end", "place": [900, 0], "headline": "Seen", "picture": "dog"},
    ]
    folder = scene_folder(tmp_path, monkeypatch, "Here is a photo of him, and here is the paper that ran it.", pins)
    opened = []
    real_open = Image.open
    monkeypatch.setattr(Image, "open", lambda fp, *a, **k: opened.append(str(fp)) or real_open(fp, *a, **k))
    problems = render.check(folder)
    assert str(secret) not in opened, "a picture named outside the project is never read"
    for name in ("a", "b"):
        assert any(p.startswith(f'"{name}": picture ') and "person" in p for p in problems), problems
    with pytest.raises(KeyError):
        board.picture(str(secret), (40, 30))


def test_check_names_an_unknown_pin_color_and_string_tied_to_no_pinned_piece_or_before_its_piece_is_pinned(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from motionkit import render

    elements = [
        {"id": "c", "kind": "pin", "item": "card", "at": {"word": "card"}, "until": "end", "place": [0, 0], "title": "Witness", "pin": "purple"},
        {"id": "d", "kind": "pin", "item": "sticky", "at": "start", "until": "end", "place": [900, 0], "text": "Why?"},
        {"id": "st", "kind": "stamp", "at": "start", "until": "end", "place": [450, 900], "text": "Closed"},
        {"id": "s1", "kind": "string", "at": "start", "until": "end", "from": "d", "to": "c"},
        {"id": "s2", "kind": "string", "at": {"word": "card"}, "until": "end", "from": "d", "via": ["ghost"], "to": "st", "pin": "orange"},
    ]
    folder = scene_folder(tmp_path, monkeypatch, "Start here, then the card comes in, and the string ties it all.", elements)
    problems = render.check(folder)
    for expected in ('"c": no pin color "purple"', '"s2": no pin color "orange"', 'the string "s2" ties onto "ghost"', 'the string "s2" ties onto "st"', 'the string "s1" ties onto "c"'):
        assert any(p.startswith(expected) for p in problems), (expected, problems)
    assert not any(p.startswith('the string "s1" ties onto "d"') for p in problems), "a piece pinned before its string is fine"


def test_the_demo_keeps_string_off_every_word_and_text_in_the_safe_area_in_both_orientations():
    from motionkit import core, render

    if not core.motion_fonts_installed():
        pytest.skip("the motion fonts are not installed; the demo is laid out in them")
    data, _ = board.demo()
    assert board.layout_problems(data) == []
    for horizontal in (False, True):
        scene = render.demo_scene(board.STYLE, horizontal)
        assert render.still_stretches(scene) == []
        assert render.text_problems(scene) == []
