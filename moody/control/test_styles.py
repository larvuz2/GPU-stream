# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The catalog of video styles: the agent's lookup over the bundled copy, a chosen style's first turn, and the publish.

The lookup reads `video_styles.json` as `styles_build.py` wrote it, so these
tests also hold what was built: the page's catalog and the agent's list the
same styles, the page's filter counts are its own styles counted, no hidden
style and no brand name is shipped, and every style the page lists has its
media where it says. The publish runs against a stand-in store that records
what it is asked, from a staging folder these tests write. The search the
database runs is Postgres's (`moody_video_styles_search`), held by the
migration's own checks. Run with `pytest moody/control`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import styles
import styles_build

PAGE = json.loads(styles_build.WEB_CATALOG.read_text())
WEBP = b"RIFF" + (12).to_bytes(4, "little") + b"WEBPVP8L" + b"\0" * 4
MP4 = (16).to_bytes(4, "big") + b"ftypisom" + b"\0" * 8


def test_a_style_is_found_by_the_words_a_person_would_use() -> None:
    assert styles.search("rain at night")[0]["id"] == "cf-503"
    assert styles.search("map of a voyage")[0]["id"] == "mo-map"
    assert styles.search("x-ray shark")[0]["id"] == "as-xray"
    assert styles.search("claymation")[0]["name"] == "Claymation"


def test_a_lookup_answers_at_most_three_and_a_code_film_carries_its_recipe() -> None:
    found = styles.lookup("glass")
    assert 1 <= len(found["styles"]) <= styles.USUAL
    film = next(style for style in found["styles"] if style["skill"] == "code-film")
    assert set(film["recipe"]) == set(styles.AGENT_RECIPE)
    assert set(film["recipe"]["entry"]) == {"keep", "change", "start"}
    assert all(film["recipe"][field] for field in ("signature", "form", "check", "source"))


def test_a_longer_list_for_a_card_comes_without_recipes_and_never_past_the_most() -> None:
    wide = styles.lookup("", {"visual": "cinematic"}, limit=styles.MOST)
    assert styles.USUAL < len(wide["styles"]) <= styles.MOST
    assert all("recipe" not in style for style in wide["styles"]) and "by its id" in wide["said"]
    assert len(styles.lookup("", {"visual": "cinematic"}, limit=99)["styles"]) == len(wide["styles"])
    assert [style["id"] for style in styles.lookup("", {"visual": "cinematic"})["styles"]] == [
        style["id"] for style in wide["styles"][: styles.USUAL]
    ]


def test_a_style_is_looked_up_by_its_id_and_an_unknown_id_finds_nothing() -> None:
    one = styles.lookup(id="cf-503")
    assert [style["id"] for style in one["styles"]] == ["cf-503"]
    assert styles.lookup(id="mo-shadow")["styles"][0]["ready_made_style"] == "shadow"
    assert styles.lookup(id="cf-99999")["styles"] == []


def test_filters_keep_only_styles_carrying_a_named_value_by_id_or_label() -> None:
    by_id = styles.search("", {"visual": "cinematic", "mood": ["tense"]})
    by_label = styles.search("", {"visual": "Cinematic", "mood": "Tense"})
    assert by_id and by_id == by_label
    assert all("cinematic" in style["visual"] and "tense" in style["mood"] for style in by_id)
    assert all(style["simple"] for style in styles.search("", {"simple": True}))
    assert all("animals" in style["subject"] for style in styles.search("water", {"subject": "animals"}))


def test_a_filter_that_names_nothing_is_refused_with_what_it_could_be() -> None:
    with pytest.raises(ValueError, match="filter by visual"):
        styles.search("", {"genre": "noir"})
    with pytest.raises(ValueError, match="one of"):
        styles.search("", {"color": "plaid"})


def test_the_first_turn_of_a_chosen_style_names_it_and_sends_the_agent_straight_to_work() -> None:
    style, sentence = styles.first_turn("cf-503")
    assert style["id"] == "cf-503" and style["recipe"]["signature"]
    assert "Wet streets at night" in sentence and "`code-film`" in sentence and "go straight to work" in sentence
    assert "`map`" in styles.first_turn("mo-map")[1]
    assert styles.first_turn(None) is None and styles.first_turn("cf-99999") is None


def test_the_page_and_the_agent_list_the_same_styles_and_no_hidden_one() -> None:
    page_ids = [style["id"] for style in PAGE["styles"]]
    assert page_ids == [style["id"] for style in styles.styles()]
    assert len(page_ids) == len(set(page_ids))
    assert not {f"cf-{number}" for number in styles_build.HIDDEN} & set(page_ids)
    assert {style["id"] for style in styles_build.MOODY_STYLES} <= set(page_ids)


def test_the_page_counts_each_filter_value_over_its_own_styles() -> None:
    for group, values in PAGE["filters"].items():
        for value in values:
            assert value["count"] == sum(1 for style in PAGE["styles"] if value["id"] in style[group]), (group, value)
    assert PAGE["simple"]["count"] == sum(1 for style in PAGE["styles"] if style["simple"])
    assert set(PAGE["filters"]) == {"visual", "subject", "mood", "color"}


def test_the_example_libraries_show_each_kind_of_light_and_camera_move_by_films_of_that_kind() -> None:
    by_id = {style["id"]: style for style in styles.styles()}
    films = [style["recipe"] for style in by_id.values() if style["skill"] == "code-film"]
    assert set(PAGE["libraries"]) == {"light", "camera"}
    for library, kinds in PAGE["libraries"].items():
        assert {kind["label"] for kind in kinds} == {styles_build.american(film[library]) for film in films}
        assert len({kind["id"] for kind in kinds}) == len(kinds)
        for kind in kinds:
            assert 5 <= len(kind["styles"]) == len(set(kind["styles"])) <= 7 and len(kind["line"]) <= 42, kind
            assert {styles_build.american(by_id[one]["recipe"][library]) for one in kind["styles"]} == {kind["label"]}, kind
            assert "colour" not in kind["label"].lower() + kind["line"].lower()


def test_an_example_that_is_not_of_its_kind_stops_the_build(monkeypatch: pytest.MonkeyPatch) -> None:
    recipes = [{"number": 1, "recipe": {"light": "Night"}}, {"number": 2, "recipe": {"light": "Studio"}}]
    monkeypatch.setattr(styles_build, "LIBRARIES", {"light": [("Night", "Dark", (1, 2)), ("Studio", "Even", (2,))]})
    with pytest.raises(ValueError, match=r"shows Night with \[2\]"):
        styles_build.libraries(recipes)
    monkeypatch.setattr(styles_build, "LIBRARIES", {"light": [("Night", "Dark", (1,))]})
    with pytest.raises(ValueError, match="leaves out"):
        styles_build.libraries(recipes)


def test_no_brand_or_studio_name_is_a_word_a_style_is_found_by() -> None:
    for style in styles.styles():
        found = " ".join([style["name"], style["line"], *style.get("words", [])]).lower()
        assert not [brand for brand in styles_build.BRAND_WORDS if brand in found], style["id"]


def test_every_style_the_page_lists_has_its_poster_and_clip_where_it_says() -> None:
    public = styles_build.MOODY / "web" / "public"
    for style in PAGE["styles"]:
        for field in ("poster", "clip"):
            path = style[field]
            if path.startswith("/"):
                assert (public / path.lstrip("/")).is_file(), path
            elif style["sample"]:
                assert (styles_build.SAMPLES / path).is_file(), path
    assert sum(1 for style in PAGE["styles"] if style["sample"]) == styles_build.SAMPLE_COUNT


def test_names_and_lines_are_american_english_and_one_sentence() -> None:
    assert styles_build.american("Watercolour theatre in Grey") == "Watercolor theater in Gray"
    assert styles_build.sentence("A tram turns. Then it stops.") == "A tram turns."
    for style in PAGE["styles"]:
        assert "colour" not in (style["name"] + style["line"]).lower()


class RecordingStore:
    """A stand-in for `service.Store` that keeps the files and rows a publish writes."""

    def __init__(self) -> None:
        self.files: dict[str, tuple[bytes, str]] = {}
        self.rows: dict[str, dict[str, Any]] = {}

    def upload(self, bucket: str, path: str, data: bytes, content_type: str) -> None:
        assert bucket == styles.BUCKET
        self.files[path] = (data, content_type)

    def upsert_many(self, table: str, rows: list[dict[str, Any]], on_conflict: str) -> None:
        assert (table, on_conflict) == (styles.TABLE, "id")
        self.rows.update({row["id"]: dict(row) for row in rows})

    def every(self, table: str, **query: str) -> list[dict[str, Any]]:
        before = query["published_at"].removeprefix("lt.")
        return [{"id": row["id"]} for row in self.rows.values() if row["published_at"] < before]

    def delete(self, table: str, **query: str) -> None:
        before = query["published_at"].removeprefix("lt.")
        self.rows = {key: row for key, row in self.rows.items() if row["published_at"] >= before}


def staged(folder: Path, ids: list[str], hidden: str | None = None) -> Path:
    """A staging folder with a row and media for each code film id, one of them hidden and without files, and Moody's map."""
    rows = []
    for named in ids:
        shown = named != hidden
        if shown:
            (folder / "posters").mkdir(parents=True, exist_ok=True)
            (folder / "clips").mkdir(parents=True, exist_ok=True)
            (folder / "posters" / f"{named}.webp").write_bytes(WEBP)
            (folder / "clips" / f"{named}.mp4").write_bytes(MP4)
        rows.append(styles_build.row(styles.by_id(named) or {}, hidden=not shown))
    rows.append(styles_build.row(styles.by_id("mo-map") or {}, hidden=False))
    (folder / "LICENSE").write_text(styles_build.NOTICE_TEXT)
    (folder / "index.json").write_text(json.dumps({"styles": rows}))
    return folder


def test_a_publish_uploads_the_shown_films_media_and_writes_every_row(tmp_path: Path) -> None:
    store = RecordingStore()
    said = styles.publish(store, staged(tmp_path, ["cf-503", "cf-1", "cf-2"], hidden="cf-2"), say=lambda _: None)
    assert said["styles"] == 4 and said["hidden"] == 1
    assert set(store.files) == {"posters/cf-503.webp", "clips/cf-503.mp4", "posters/cf-1.webp", "clips/cf-1.mp4", "LICENSE"}
    assert store.files["clips/cf-503.mp4"][1] == "video/mp4"
    assert store.rows["cf-2"]["hidden"] and not store.rows["cf-503"]["hidden"]
    assert store.rows["cf-503"]["recipe"]["number"] == 503
    assert [row["id"] for row in sorted(store.rows.values(), key=lambda row: row["place"])] == ["cf-503", "cf-1", "cf-2", "mo-map"]


def test_a_publish_again_with_fewer_styles_removes_the_rows_it_no_longer_lists(tmp_path: Path) -> None:
    store = RecordingStore()
    styles.publish(store, staged(tmp_path / "one", ["cf-503", "cf-1"]), say=lambda _: None)
    again = styles.publish(store, staged(tmp_path / "two", ["cf-503"]), say=lambda _: None)
    assert again["removed"] == 1 and set(store.rows) == {"cf-503", "mo-map"}


def test_a_staging_folder_with_a_wrong_file_publishes_nothing_and_names_each_problem(tmp_path: Path) -> None:
    folder = staged(tmp_path, ["cf-503", "cf-1"])
    (folder / "clips" / "cf-1.mp4").write_bytes(b"not a film")
    (folder / "posters" / "cf-503.webp").unlink()
    (folder / "LICENSE").unlink()
    store = RecordingStore()
    with pytest.raises(styles.Unpublishable) as refused:
        styles.publish(store, folder, say=lambda _: None)
    problems = " | ".join(refused.value.problems)
    assert "cf-1 clip" in problems and "cf-503 poster" in problems and "LICENSE" in problems
    assert store.files == {} and store.rows == {}
