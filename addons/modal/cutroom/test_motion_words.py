# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of Bold Words: the layout's size and reading, the safe margin every block keeps, words landing as they are said, and the draft.

The style draws with NumPy, OpenCV, and Pillow; a machine without one skips
these tests, saying which is missing. Fonts fall back to the system's where
the motion fonts are not installed, which changes the type's widths but not
what these tests hold: they compare one layout with another and every block
with the margin, never a size in pixels.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the words style draws with NumPy")
pytest.importorskip("cv2", reason="the words style draws with OpenCV")
pytest.importorskip("PIL", reason="the words style draws with Pillow")
core = pytest.importorskip("motionkit.core")
spec = pytest.importorskip("motionkit.spec")
render = pytest.importorskip("motionkit.render")
timing = pytest.importorskip("motionkit.timing")
words = pytest.importorskip("motionkit.styles.words")

TEXT = "Nobody tells you this. Discipline is uncomfortable, and it should be. Ninety percent of people quit. So start today."
SIZES = (core.VERTICAL, core.HORIZONTAL)


def scene_of(elements: list[dict], size=core.VERTICAL, text: str = TEXT, **fields) -> spec.Scene:
    """A words scene over a made-up timing, raising on any problem."""
    data = {"style": "words", "size": f"{size[0]}x{size[1]}", "elements": elements, **fields}
    return spec.Scene(data, timing.fake_timing(text))


def marks_at(scene: spec.Scene, f: int) -> dict[str, core.Box]:
    """Every element's marked ink at frame `f`, one box each."""
    marks: list = []
    render.Renderer(scene).frame(f, marks)
    out: dict[str, core.Box] = {}
    for element_id, box, _ in marks:
        out[element_id] = box.union(out.get(element_id))
    return out


def inside(box: core.Box, safe: core.Box, slack: float = 0.5) -> bool:
    """Whether a box lies within another, to half a pixel."""
    return box.x0 >= safe.x0 - slack and box.y0 >= safe.y0 - slack and box.x1 <= safe.x1 + slack and box.y1 <= safe.y1 + slack


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_the_longest_display_line_with_a_highlight_stays_inside_the_margin(size):
    elements = [
        {"id": "p", "kind": "phrase", "at": {"word": "discipline"}, "until": {"word": "ninety"}, "text": "*Uncomfortable*", "layout": "stack", "mark": "box", "punch": True},
        {"id": "q", "kind": "phrase", "at": {"word": "ninety"}, "until": "end", "text": "*Discipline* is uncomfortable", "layout": "stack", "mark": "under"},
    ]
    scene = scene_of(elements, size)
    safe = core.safe_box(size)
    for el in scene.elements:
        settled = render.settled(scene, el)
        for f in range(el.at, min(el.until, settled + 12)):
            box = marks_at(scene, f)[el.id]
            assert inside(box, safe), f"{el.id} at frame {f}: {box} crosses the safe area {safe}"
    assert render.text_problems(scene) == []


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_a_highlight_is_measured_with_its_padding_and_tilt(size):
    scene = scene_of([{"id": "p", "kind": "phrase", "at": "start", "until": "end", "text": "You *make* it.", "mark": "box"}], size)
    el = scene.elements[0]
    placed = words.fitted(words.phrase_tokens(el), "heavy", core.safe_box(size), mark="box")
    (made,) = [p for p in placed if p.em]
    block, letters = words.reach(made, "box"), words.reach(made, "color")
    assert block.x0 < letters.x0 and block.x1 > letters.x1 and block.y0 < letters.y0 and block.y1 > letters.y1
    neighbors = [words.reach(p, "color") for p in placed if not p.em and p.line == made.line]
    assert all(n.x1 <= block.x0 or n.x0 >= block.x1 for n in neighbors), "the block keeps clear of the words beside it"
    assert inside(marks_at(scene, render.settled(scene, el))["p"], core.safe_box(size))


def test_a_stack_in_a_horizontal_frame_is_centered_as_a_block():
    scene = scene_of([{"id": "p", "kind": "phrase", "at": "start", "until": "end", "text": "Here's the *truth*", "layout": "stack"}], core.HORIZONTAL)
    box = marks_at(scene, render.settled(scene, scene.elements[0]))["p"]
    left, right = box.x0, scene.W - box.x1
    assert abs(left - right) < scene.W * 0.04, "as much room on either side"


def test_a_short_word_is_not_left_alone_at_the_end_of_a_line():
    box = core.Box(0, 0, 880, 600)
    placed = words.layout(words.parse("of *success* is showing up"), "heavy", box, "fill", "center", 110)
    lines: dict[int, list[str]] = {}
    for p in placed:
        lines.setdefault(p.line, []).append(p.text)
    lone = [line[0] for k, line in lines.items() if k != min(lines) and len(line) == 1 and len(line[0]) <= 3]
    assert lone == [], f"a short word alone on a line: {lines}"


def test_fewer_words_make_larger_type_and_a_forced_break_is_kept():
    box = core.Box(0, 0, 900, 1200)
    few = words.layout(words.parse("Start today"), "heavy", box, "fill", "center", 400)
    many = words.layout(words.parse("Most people wait for the perfect moment to start"), "heavy", box, "fill", "center", 400)
    assert min(p.size for p in few) > max(p.size for p in many)
    broken = words.layout(words.parse("It never|comes."), "heavy", box, "fill", "center", 400)
    assert broken[2].line > broken[1].line, "a line breaks where the text says"
    for p in few + many:
        assert p.x >= box.x0 - 0.5 and p.x + p.width <= box.x1 + 0.5


def test_set_type_never_runs_past_its_box_whatever_the_width():
    texts = ("Start today", "Most people wait for the perfect moment to start", "Discipline is uncomfortable, and it should be.")
    for text in texts:
        for width in range(600, 1101, 25):
            box = core.Box(0, 0, width, 1200)
            placed = words.layout(words.parse(text), "heavy", box, "fill", "center", 400)
            assert min(p.x for p in placed) >= box.x0, (text, width)
            assert max(p.x + p.width for p in placed) <= box.x1, (text, width)


def test_each_word_of_a_phrase_lands_on_the_frame_it_is_said():
    scene = scene_of([{"id": "p", "kind": "phrase", "at": {"word": "discipline", "off": -2}, "until": "end", "text": "Discipline is *uncomfortable*"}])
    el = scene.elements[0]
    frames = words.word_frames(el, scene, words.phrase_tokens(el))
    assert frames[0] == el.at
    assert frames[1] == pytest.approx(scene.cue({"word": "is"}), abs=2)
    assert frames[2] == pytest.approx(scene.cue({"word": "uncomfortable"}), abs=2)
    assert frames == sorted(frames)
    before, after = (marks_at(scene, frames[2] + d).get("p") for d in (-3, 6))
    assert after.w > before.w or after.h > before.h, "the last word appears when it is said"


def test_a_phrase_with_a_box_of_its_own_arrives_inside_it():
    elements = [{"id": "p", "kind": "phrase", "at": "start", "until": "end", "text": "Discipline is *uncomfortable*", "layout": "stack", "mark": "box", "box": [0.1, 0.3, 0.7, 0.6]}]
    scene = scene_of(elements)
    own = core.Box(0.1 * scene.W, 0.3 * scene.H, 0.7 * scene.W, 0.6 * scene.H)
    el = scene.elements[0]
    for f in range(el.at, render.settled(scene, el) + 12):
        box = marks_at(scene, f)[el.id]
        assert inside(box, own, core.safe_margin(scene.size) * core.BREATH_SHARE), f"frame {f}: {box} leaves {own}"


def test_a_typed_line_and_its_caret_keep_inside_the_margin():
    for size in SIZES:
        scene = scene_of([{"id": "t", "kind": "typed", "at": "start", "until": "end", "text": "Discipline is uncomfortable, and it should be."}], size)
        safe = core.safe_box(size)
        for f in range(0, scene.frames, 7):
            box = marks_at(scene, f).get("t")
            if box is not None:
                assert inside(box, safe), (size, f, box)


def test_the_draft_covers_every_word_with_numbers_counted_and_beats_at_sentences():
    said = timing.fake_timing("People quit early. 90% never come back. So start today. Today!")
    draft = words.draft(said, core.VERTICAL)
    scene = spec.Scene(draft, said)
    kinds = [el.kind for el in scene.elements]
    assert "counter" in kinds and "slam" in kinds
    assert [b["title"] for b in draft["beats"]][0] == "Hook" and len(draft["beats"]) == 4
    spans = sorted((el.at, el.until) for el in scene.elements)
    assert spans[0][0] <= scene.cue({"word": "90%"})
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), "one phrase at a time"
    assert spans[-1][1] == scene.frames
    assert render.text_problems(scene) == []


@pytest.mark.parametrize(("written", "shown"), [("1935", "1935"), ("1,935", "1,935"), ("$1250", "$1250"), ("90%", "90%")])
def test_a_drafted_counter_lands_on_the_number_as_the_script_writes_it(written: str, shown: str, monkeypatch: pytest.MonkeyPatch):
    said = timing.fake_timing(f"In {written}. Then nothing happened for years.")
    scene = spec.Scene(words.draft(said, core.VERTICAL), said)
    (el,) = [e for e in scene.elements if e.kind == "counter"]
    drawn: list[str] = []
    piece = core.text_piece
    monkeypatch.setattr(core, "text_piece", lambda text, *a, **k: drawn.append(text) or piece(text, *a, **k))
    render.Renderer(scene).frame(words._counter_end(el, scene) + 5)
    assert shown in "".join(drawn)


def test_a_phrase_cut_short_by_its_length_never_ends_on_a_word_that_leans_on_the_next_or_splits_a_name():
    said = timing.fake_timing("This is how the Cut Room edits a video by code. The test pattern plays at three times the speed.")
    phrases = [[said["words"][i]["w"] for i in g] for g in words.split_phrases(said["words"], 5)]
    assert [w for p in phrases for w in p] == [w["w"] for w in said["words"]]
    assert all(len(p) <= 5 for p in phrases)
    assert not any(p[-1].lower() in words.LEANING for p in phrases), phrases
    assert ["the", "Cut", "Room"] == next(p[:3] for p in phrases if "Room" in p), "a name stays on one card"


def test_the_demo_has_no_problems_in_either_orientation():
    for horizontal in (False, True):
        scene = render.demo_scene(words.STYLE, horizontal)
        assert render.text_problems(scene) == []
        assert render.still_stretches(scene) == []


def test_check_passes_the_draft_and_the_demo_whose_counters_take_a_value_not_a_place(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CUTROOM_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    said = timing.fake_timing("People quit early. 90% never come back. So start today. Today!")
    demo, demo_said = words.demo()
    for name, data, heard in (("draft", words.draft(said, core.VERTICAL), said), ("demo", {**demo, "style": "words"}, demo_said)):
        assert any(el["kind"] == "counter" for el in data["elements"]), name
        folder = tmp_path / "motion" / name
        folder.mkdir(parents=True)
        (folder / "scene.json").write_text(json.dumps(data), encoding="utf-8")
        (folder / "timing.json").write_text(json.dumps(heard), encoding="utf-8")
        assert [p for p in render.check(folder) if not p.startswith("voice:")] == [], name
