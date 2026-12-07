# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of Chart Story: how numbers print, how a bar race orders its bars over time, bars that wait for their cue, the source every chart must name, and what the style's own check says of data a chart cannot draw or words it cannot fit.

The style draws with NumPy, OpenCV, and Pillow; a machine without one skips
these tests, saying which is missing. Fonts fall back to the system's where
the motion fonts are not installed, which changes the type's widths but not
what these tests hold: they compare frames and places with each other,
never a size in pixels.
"""

from __future__ import annotations

import pytest

np = pytest.importorskip("numpy", reason="the chart style draws with NumPy")
pytest.importorskip("cv2", reason="the chart style draws with OpenCV")
pytest.importorskip("PIL", reason="the chart style draws with Pillow")
core = pytest.importorskip("motionkit.core")
Ctx = pytest.importorskip("motionkit.elements").Ctx
spec = pytest.importorskip("motionkit.spec")
render = pytest.importorskip("motionkit.render")
icons = pytest.importorskip("motionkit.icons")
timing = pytest.importorskip("motionkit.timing")
chart = pytest.importorskip("motionkit.styles.chart")

TEXT = "The first billion took all of history. The second took one hundred and twenty-two years. The eighth took just twelve."
SIZES = (core.VERTICAL, core.HORIZONTAL)

# Two runners that trade the lead between the keys, and one that never moves
KEYS = [
    (0, "1950", {"China": 544.0, "India": 346.3, "Japan": 86.4}),
    (60, "2023", {"China": 1422.6, "India": 1438.1, "Japan": 124.4}),
]

# The least each data kind needs besides its source
DATA_KINDS = {
    "bars": {"data": [["A", 1], ["B", 2]]},
    "line": {"points": [[2000, 1], [2010, 2]]},
    "donut": {"data": [["A", 1], ["B", 2]]},
    "number": {"value": 8.09},
    "race": {"keys": [{"at": "start", "label": "2000", "values": {"A": 1, "B": 2}}]},
    "units": {"total": 4, "count": 1},
    "compare": {"left": {"label": "1950", "value": 1}, "right": {"label": "2023", "value": 2}},
}


def scene_data(elements: list[dict], size: tuple[int, int] = core.VERTICAL) -> dict:
    """A one-panel Chart Story scene holding `elements`."""
    return {"style": "chart", "size": f"{size[0]}x{size[1]}", "world": {"panels": ["a"]}, "elements": elements}


def scene_of(elements: list[dict], size: tuple[int, int] = core.VERTICAL) -> spec.Scene:
    """A one-panel Chart Story scene over a made-up timing, raising on any problem."""
    return spec.Scene(scene_data(elements, size), timing.fake_timing(TEXT))


def chart_problems(elements: list[dict], size: tuple[int, int] = core.VERTICAL) -> list[str]:
    """What the chart style's own check says of a scene holding `elements`."""
    return chart.STYLE.problems(scene_of(elements, size))


def layout_ctx(scene: spec.Scene) -> Ctx:
    """A frame's context for reading where a chart lays its words out, without drawing."""
    return Ctx(scene, np.zeros((1, 1, 3), np.float32), 0, scene.world.home(), core.PieceCache())


def accent_span(img: np.ndarray) -> int:
    """How wide the run of accent-green pixels in a frame is, 0 when there are none."""
    rgb = img.astype(np.int16)
    green = (rgb[..., 1] - rgb[..., 0] > 70) & (rgb[..., 1] - rgb[..., 2] > 20)
    columns = np.flatnonzero(green.any(axis=0))
    return int(columns[-1] - columns[0] + 1) if columns.size else 0


def test_a_count_starts_from_zero_on_its_cue_and_lands_on_the_value():
    frames = np.arange(0, 60)
    counts = [chart.counted(f, 10, 40, 8.09) for f in frames]
    assert all(c == 0 for c in counts[:11])
    assert counts[40] == pytest.approx(8.09) and counts[-1] == pytest.approx(8.09)
    assert all(b >= a for a, b in zip(counts, counts[1:])), "a count never runs backward"


def test_a_bar_grows_only_from_its_cue_and_is_full_once_grown():
    grown = [chart.growth(f, 30, 14) for f in range(0, 60)]
    assert all(g == 0 for g in grown[:31])
    assert grown[44] == pytest.approx(1.0) and grown[-1] == pytest.approx(1.0)
    assert all(b >= a for a, b in zip(grown, grown[1:]))


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_a_highlighted_bar_is_not_drawn_before_its_word_and_grows_after_it(size):
    bars = {
        "id": "b", "kind": "bars", "at": "start", "until": "end", "place": "a", "title": "Years each billion took",
        "source": "UN World Population Prospects 2024", "highlight": "8th",
        "data": [{"label": "2nd", "value": 122}, {"label": "8th", "value": 12, "at": {"word": "eighth"}}],
    }
    scene = scene_of([bars], size)
    cue = scene.cue({"word": "eighth"})
    assert chart.bar_starts(scene.elements[0], scene)[1] == cue
    renderer = render.Renderer(scene)
    before, growing, grown, later = (accent_span(renderer.frame(f)) for f in (cue - 1, cue + 4, cue + 24, cue + 40))
    assert before == 0, "the highlighted bar waits for the word that names it"
    assert 0 < growing < grown, "it grows after its word"
    assert later == pytest.approx(grown, abs=6), "and holds its length once grown"


def test_once_a_key_has_held_the_bars_stand_in_the_order_of_its_values():
    for frame, _, values in KEYS:
        _, places = chart.race_state(KEYS, frame + 10)
        by_value = sorted(values, key=lambda name: -values[name])
        assert sorted(places, key=places.get) == by_value
        assert all(places[name] == pytest.approx(rank) for rank, name in enumerate(by_value))


def test_a_bar_that_passes_another_trades_places_smoothly():
    track = [chart.race_state(KEYS, f)[1] for f in range(0, 80)]
    for before, after in zip(track, track[1:]):
        for name in before:
            assert abs(after[name] - before[name]) < 0.2, f"{name} jumps between frames"
    assert all(places["Japan"] == pytest.approx(2) for places in track), "a bar nobody passes stays put"
    assert track[0]["China"] == 0 and track[-1]["China"] == 1


def test_the_bar_passed_hides_its_words_while_the_rows_touch_and_the_passing_bar_never_does():
    touching = []
    for f in range(0, 80):
        places = chart.race_state(KEYS, f)[1]
        shown = chart.race_shown(KEYS, f, top=8)
        assert shown["India"] == 1.0 and shown["Japan"] == 1.0, f"frame {f}: the passing bar and a bar nobody passes keep their words"
        if abs(places["China"] - places["India"]) < 1.0 - 1e-6:
            touching.append(f)
            assert shown["China"] == 0.0, f"frame {f}: the rows touch while China's words still show"
    assert touching, "the keys make India pass China"
    assert chart.race_shown(KEYS, touching[0] - 2, top=8)["China"] < 1.0, "the words start fading before the rows meet"
    assert chart.race_shown(KEYS, touching[-1] + 6, top=8)["China"] == 1.0, "and come back once the rows part"


def test_the_year_ticks_through_every_year_between_keys():
    years = [int(chart.race_label(KEYS, f)) for f in range(-5, 70)]
    assert years[0] == 1950 and years[-1] == 2023
    assert all(b >= a for a, b in zip(years, years[1:]))
    assert len(set(years)) > 40, "the year counts through the years between the keys"


def test_a_bar_leaving_the_race_fades_inside_the_last_row():
    top = 8
    for place in np.linspace(0, top, 81):
        slot = chart.race_slot(float(place), top)
        assert slot <= top - 0.75 + 1e-9, "a fading bar never sinks onto the source line under the chart"
        if place <= top - 1:
            assert slot == pytest.approx(place)


def overlap(a: core.Box, b: core.Box) -> bool:
    """Whether two boxes share any area."""
    return a.x0 < b.x1 and b.x0 < a.x1 and a.y0 < b.y1 and b.y0 < a.y1


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_two_race_rows_never_show_their_words_over_each_other(size, monkeypatch):
    scene = render.demo_scene(chart.STYLE, size == core.HORIZONTAL)
    race = next(el for el in scene.elements if el.kind == "race")
    keys = chart.race_keys(race, scene)
    frame = [0]
    shown: dict[int, list[tuple[str, core.Box]]] = {}
    lay = chart.Plot.lay

    def recording(self, piece, x, y, **kw):
        box = lay(self, piece, x, y, **kw)
        key = kw.get("key")
        if box is not None and self.el is race and isinstance(key, tuple) and key[0] in ("label", "value") and kw.get("opacity", 1.0) > 0:
            shown.setdefault(frame[0], []).append((key[1], box))
        return box

    monkeypatch.setattr(chart.Plot, "lay", recording)
    renderer = render.Renderer(scene)
    # Every drawn frame from the second key to the last, where bars pass each other and enter and leave the top
    for f in range(keys[1][0], keys[-1][0] + 14, 2):
        frame[0] = f
        renderer.frame(f)
    assert len(shown) > 20
    for f, boxes in shown.items():
        for i, (a, box_a) in enumerate(boxes):
            for b, box_b in boxes[i + 1 :]:
                assert a == b or not overlap(box_a, box_b), f"frame {f}: the words of {a} and {b} show over each other"


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_a_donut_legend_row_arrives_with_its_slice_and_never_reads_a_share_it_does_not_have(size, monkeypatch):
    data = [["Asia", 4776.7], ["Africa", 1479.7], ["Americas", 1041.8], ["Europe", 747.0], ["Oceania", 45.6]]
    donut = {"id": "d", "kind": "donut", "at": {"word": "second"}, "until": "end", "place": "a", "highlight": "Asia", "data": data, "source": "UN WPP 2024"}
    scene = scene_of([donut], size)
    el = scene.elements[0]
    starts = chart.donut_starts(el, scene)
    total = sum(v for _, v in data)
    finals = [core.format_number(v / total * 100, suffix="%") for _, v in data]
    rows: dict[int, list[tuple[int, str]]] = {}
    lay_figure = chart.lay_figure
    frame = [0]

    def recording(plot, text, *args, **kw):
        key = kw.get("key")
        if isinstance(key, tuple) and key[0] == "dvalue":
            rows.setdefault(key[1], []).append((frame[0], text))
        return lay_figure(plot, text, *args, **kw)

    monkeypatch.setattr(chart, "lay_figure", recording)
    renderer = render.Renderer(scene)
    for f in range(el.at, starts[-1] + 20):
        frame[0] = f
        renderer.frame(f)
    assert sorted(rows) == list(range(len(data))), "every slice brings its row"
    for i, seen in rows.items():
        for f, text in seen:
            assert chart.growth(core.on_twos(f), starts[i], 10) > 0, f"frame {f}: {data[i][0]}'s row shows before its slice"
            assert text != "0%", f"frame {f}: {data[i][0]} reads 0% though its share is {finals[i]}"
        shares = [float(text.rstrip("%")) for _, text in seen]
        assert shares == sorted(shares), f"{data[i][0]}'s share counts up with its slice"
        assert seen[-1][1] == finals[i]


def test_a_count_never_prints_zero_once_started_unless_zero_is_the_data():
    percent = {"decimals": 0, "suffix": "%"}
    assert chart.fmt(chart.counting(13.0, 0.0, percent), percent) == "1%"
    assert chart.fmt(chart.counting(0.4, 0.0, percent), percent) == "0%", "a share below a step shows as itself"
    compact = {"decimals": 1, "compact": True}
    assert chart.counting(8_090_000_000, 0.0, compact) > 0 and not chart.fmt(chart.counting(8_090_000_000, 0.0, compact), compact).startswith("0.0")
    assert chart.counting(0.0, 0.5, percent) == 0.0
    assert chart.counting(59.0, 1.0, percent) == pytest.approx(59.0)


@pytest.mark.parametrize("kind_name", sorted(DATA_KINDS))
def test_every_data_chart_needs_a_source(kind_name):
    element = {"id": "x", "kind": kind_name, "at": "start", "until": "end", "place": "a", **DATA_KINDS[kind_name]}
    problems = spec.validate(scene_data([element]), timing.fake_timing(TEXT))
    assert any(p.endswith(f".source: missing; a {kind_name} needs it") for p in problems), problems
    assert spec.validate(scene_data([{**element, "source": "UN World Population Prospects 2024"}]), timing.fake_timing(TEXT)) == []


def test_a_headline_shows_no_data_and_needs_no_source():
    element = {"id": "q", "kind": "headline", "at": "start", "until": "end", "place": "a", "text": "How did we reach *eight billion*?"}
    assert spec.validate(scene_data([element]), timing.fake_timing(TEXT)) == []


def test_a_blank_source_fails_validation_naming_the_field():
    element = {"id": "n", "kind": "number", "at": "start", "until": "end", "place": "a", "value": 8.09, "source": "  "}
    problems = spec.validate(scene_data([element]), timing.fake_timing(TEXT))
    assert any('(id "n").source: blank' in p for p in problems), problems


def test_a_count_start_and_a_units_mark_are_checked_like_any_cue():
    elements = [
        {"id": "n", "kind": "number", "at": "start", "start": {"word": "trillion"}, "until": "end", "place": "a", "value": 8.09, "source": "UN WPP 2024"},
        {"id": "u", "kind": "units", "at": "start", "mark": {"word": "decade"}, "until": "end", "place": "a", "total": 4, "count": 1, "source": "UN WPP 2024"},
    ]
    problems = spec.validate(scene_data(elements), timing.fake_timing(TEXT))
    assert any('(id "n").start' in p and "trillion" in p for p in problems), problems
    assert any('(id "u").mark' in p and "decade" in p for p in problems), problems


# Data each kind cannot draw, and the field `check` must name for it
BAD_DATA = [
    ("bars", {"data": []}, "data"),
    ("donut", {"data": []}, "data"),
    ("bars", {"data": [["Asia", "lots"]]}, "data[0].value"),
    ("race", {"keys": []}, "keys"),
    ("race", {"keys": [{"at": "start", "values": {"A": "many"}}]}, "keys[0].values.A"),
    ("units", {"total": 0, "count": 0}, "total"),
    ("units", {"total": 4, "count": 9}, "count"),
    ("number", {"value": "eight billion"}, "value"),
    ("compare", {"left": [1950, 228], "right": {"label": "2023", "value": 1480}}, "left"),
]


@pytest.mark.parametrize(("kind_name", "fields", "field"), BAD_DATA, ids=[f"{k}-{f}" for k, _, f in BAD_DATA])
def test_check_names_data_a_chart_cannot_draw_and_its_timing_hooks_survive_it(kind_name, fields, field):
    element = {"id": "x", "kind": kind_name, "at": "start", "until": "end", "place": "a", "source": "UN WPP 2024", **fields}
    scene = scene_of([element])
    render.still_stretches(scene)
    render.text_problems(scene)
    problems = chart.STYLE.problems(scene)
    assert any(p.startswith(f'elements[0] (id "x").{field}: ') for p in problems), problems


def test_a_line_whose_x_is_a_word_is_told_x_is_a_number_and_x_labels_can_write_words():
    months = {"id": "m", "kind": "line", "at": "start", "until": "end", "place": "a", "source": "NOAA", "points": [["Jan", 5], ["Feb", 7]]}
    problems = chart.STYLE.problems(scene_of([months]))
    assert any(p.startswith('elements[0] (id "m").points[0]: ') and "x_labels" in p for p in problems), problems
    named = {**months, "points": [[1, 5], [2, 7], [12, 9]], "x_labels": [[1, "Jan"], [12, "Dec"]]}
    scene = scene_of([named])
    assert chart.STYLE.problems(scene) == []
    ctx = layout_ctx(scene)
    el = scene.elements[0]
    body = chart.chrome(ctx, el, chart.chart_box(ctx, el))["body"]
    assert [text for _, text in chart._line_layout(ctx, el, body)["x_ticks"]] == ["Jan", "Dec"]



def test_a_lines_points_are_its_data_never_read_as_places():
    months = {"id": "m", "kind": "line", "at": "start", "until": "end", "place": "a", "source": "NOAA", "points": [["Jan", 5], ["Feb", 7]]}
    assert spec.validate(scene_data([months]), timing.fake_timing(TEXT)) == []

def test_an_unknown_area_is_named_with_the_areas_there_are():
    element = {"id": "b", "kind": "bars", "at": "start", "until": "end", "place": "a", "area": "middle", "source": "UN WPP 2024", "data": [["A", 1]]}
    problems = chart_problems([element])
    assert any(p.startswith('elements[0] (id "b").area: ') and "full" in p and "lower" in p for p in problems), problems


@pytest.mark.parametrize("kind_name", ["donut", "compare"])
def test_a_donut_or_compare_refuses_a_negative_value(kind_name):
    fields = {"data": [["Gain", 5], ["Loss", -3]]} if kind_name == "donut" else {"left": {"label": "2000", "value": -3}, "right": {"label": "2020", "value": 5}}
    field = "data[1].value" if kind_name == "donut" else "left.value"
    element = {"id": "x", "kind": kind_name, "at": "start", "until": "end", "place": "a", "source": "UN WPP 2024", **fields}
    problems = chart_problems([element])
    assert any(p.startswith(f'elements[0] (id "x").{field}: ') and "negative" in p for p in problems), problems


@pytest.mark.parametrize("orient", ["rows", "columns"])
def test_a_negative_bar_runs_the_other_way_from_the_zero_axis(orient):
    bars = {
        "id": "b", "kind": "bars", "at": "start", "until": "end", "place": "a", "orient": orient, "source": "UN WPP 2024",
        "highlight": ["Up", "Down"], "data": [["Up", 5], ["Down", -3]],
    }
    scene = scene_of([bars])
    img = render.Renderer(scene).frame(chart.bar_starts(scene.elements[0], scene)[-1] + 30).astype(np.int16)
    green = (img[..., 1] - img[..., 0] > 70) & (img[..., 1] - img[..., 2] > 20)
    # Rows stack down the frame and grow along x; columns stand side by side and grow along y
    across, along = (0, 1) if orient == "rows" else (1, 0)
    lines = np.flatnonzero(green.any(axis=along))
    assert lines.size, "the bars are drawn"
    split = int(np.argmax(np.diff(lines))) + 1
    extents = []
    for part in (lines[:split], lines[split:]):
        band = green.take(part, axis=across)
        reach = np.flatnonzero(band.any(axis=across))
        extents.append((int(reach[0]), int(reach[-1])))
    (up0, up1), (down0, down1) = extents
    if orient == "rows":
        assert down0 < up0 - 40 and down1 < up0 + 12, f"the negative bar runs left from where the positive one starts: {extents}"
    else:
        assert down1 > up1 + 40 and down0 > up1 - 12, f"the negative bar hangs down from where the positive one stands: {extents}"


def test_a_donuts_shares_are_rounded_to_add_up_to_a_hundred(monkeypatch):
    donut = {"id": "d", "kind": "donut", "at": "start", "until": "end", "place": "a", "source": "UN WPP 2024", "data": [["A", 1], ["B", 1], ["C", 1]]}
    scene = scene_of([donut])
    shares: dict[int, str] = {}
    lay_figure = chart.lay_figure

    def recording(plot, text, *args, **kw):
        key = kw.get("key")
        if isinstance(key, tuple) and key[0] == "dvalue":
            shares[key[1]] = text
        return lay_figure(plot, text, *args, **kw)

    monkeypatch.setattr(chart, "lay_figure", recording)
    render.Renderer(scene).frame(chart.donut_starts(scene.elements[0], scene)[-1] + 30)
    assert len(shares) == 3
    assert sum(int(text.rstrip("%")) for text in shares.values()) == 100, shares


def test_an_icon_the_library_refuses_is_named_with_its_near_misses_and_its_grid_still_draws():
    units = {"id": "u", "kind": "units", "at": "start", "until": "end", "place": "a", "total": 10, "count": 3, "icon": "man", "source": "UN WPP 2024"}
    scene = scene_of([units])
    named = [p for p in chart.STYLE.problems(scene) if p.startswith('elements[0] (id "u").icon: ')]
    assert named, "check names the refused icon"
    if icons.icon_names():
        assert "near: " in named[0], named
    assert not any(p.startswith("frame ") for p in render.text_problems(scene)), "the grid draws in the default unit"


def test_a_times_change_from_zero_prints_no_tag():
    assert chart.change_text(0, 5, "times") == ""
    assert chart.change_text(2, 13, "times") == "x6.5"


def one_line_past(role: str, size: int, width: float, most: int) -> str:
    """Words added one at a time until, wrapped to `width` at `size`, they take one line more than `most`."""
    words = "every word the author wrote stays on the chart while smaller type can hold it".split()
    out = words[0]
    i = 1
    while len(core.wrap(out, role, size, width)) <= most:
        out += " " + words[i % len(words)]
        i += 1
    return out


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_a_deck_or_source_one_line_too_long_shrinks_to_show_every_word(size):
    probe = scene_of([{"id": "b", "kind": "bars", "at": "start", "until": "end", "place": "a", "source": "UN", "data": [["A", 1]]}], size)
    width = chart.chart_box(layout_ctx(probe), probe.elements[0]).w
    type_sizes = chart.SIZES[core.is_vertical(size)]
    deck = one_line_past(chart.DECK, type_sizes["deck"], width, 3)
    source = "Source: " + one_line_past(chart.TICK, type_sizes["source"], width, 2)
    element = {"id": "b", "kind": "bars", "at": "start", "until": "end", "place": "a", "title": "Shares", "deck": deck, "source": source, "data": [["A", 1]]}
    scene = scene_of([element], size)
    ctx = layout_ctx(scene)
    el = scene.elements[0]
    lay = chart.chrome(ctx, el, chart.chart_box(ctx, el))
    assert " ".join(line for line, _ in lay["deck"]) == deck
    assert " ".join(line for line, _ in lay["source"]) == source
    assert chart.STYLE.problems(scene) == []


def test_words_too_long_to_fit_even_in_smaller_type_are_named_by_check():
    deck = " ".join(["a deck that goes on and on"] * 12) + " zebra"
    source = " ".join(["UN World Population Prospects"] * 8) + " okapi"
    names = ["Democratic Republic of the Congo", "B", "C", "D", "E", "F", "G", "H"]
    element = {
        "id": "b", "kind": "bars", "at": "start", "until": "end", "place": "a", "orient": "columns", "title": "Too much",
        "deck": deck, "source": source, "data": [[name, i + 1] for i, name in enumerate(names)],
    }
    problems = chart_problems([element])
    for field, last in (("deck", "zebra"), ("source", "okapi"), ("data[0].label", "Congo")):
        assert any(p.startswith(f'elements[0] (id "b").{field}: ') and last in p for p in problems), (field, problems)


@pytest.mark.parametrize("size", SIZES, ids=["vertical", "horizontal"])
def test_the_demo_passes_every_check(size):
    scene = render.demo_scene(chart.STYLE, size == core.HORIZONTAL)
    data, said = chart.STYLE.demo()
    assert spec.validate({**data, "style": "chart", "size": f"{size[0]}x{size[1]}"}, said) == []
    assert render.text_problems(scene) == []
    assert render.still_stretches(scene) == []
