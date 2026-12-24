# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The look library and a scene's look (`looks.py`), read without a project."""

from __future__ import annotations

import time
from typing import Any

import pytest

import looks
import palettes

LOW_KEY, GOLDEN, TEAL = "lt-low-key-person", "lt-golden-hour-person", "cl-teal-orange-person"


def entry(scene: str, media: list[dict[str, Any]] | None = None, **record: Any) -> dict[str, Any]:
    """A scene's library entry as the store keeps it."""
    return {
        "tag": f"@look-{scene}", "metadata": {looks.RECORD: {"scene": scene, **record}, "status": "approved"},
        "media": media or [],
    }


def held(*rows: dict[str, Any]) -> dict[str, looks.Look]:
    """The looks of a library of these entries."""
    return looks.fixed(rows)


def test_a_search_finds_a_light_by_its_mood_and_a_palette_by_its_color():
    assert looks.search("moonlight at night", aspect=looks.LIGHT)[0].kind == "lt-moonlight"
    assert looks.search("black and white", aspect=looks.COLOR)[0].kind == "cl-mono"
    teal = looks.search(color="#1d6b70", aspect=looks.COLOR)
    assert teal and all(palettes.holds(one.reading.palette, "#1d6b70") <= looks.NEAR for one in teal)
    found = looks.search("dark", aspect=looks.LIGHT, scene="place")
    assert found and all(one.scene == "place" for one in found) and len({one.kind for one in found}) == len(found)
    with pytest.raises(ValueError, match="#1a2b3c"):
        looks.search(color="teal")


def test_an_offer_leads_with_what_the_words_name_and_is_varied_without_them():
    for aspect in looks.ASPECTS:
        plain = looks.suggested(aspect, "", "place")
        assert len(plain) == len(set(plain)) == looks.OFFERED
        assert all(looks.frame(one).scene == "place" and looks.frame(one).aspect == aspect for one in plain)
    assert looks.frame(looks.suggested(looks.LIGHT, "she waits by a campfire", "person")[0]).kind == "lt-firelight"


def test_a_scene_takes_from_the_film_what_it_is_not_given_and_the_films_look_applies_by_itself():
    library = held(entry("film", light=GOLDEN, color=TEAL), entry("kitchen", light=LOW_KEY))
    kitchen = looks.resolved(library, "Kitchen")
    assert (kitchen.light, kitchen.color) == (LOW_KEY, TEAL)
    roof = looks.resolved(library, "roof")
    assert (roof.scene, roof.light) == ("roof", GOLDEN), "a scene with no look of its own takes the film's under its name"
    assert looks.resolved(held(entry("film", light=GOLDEN)), None).scene == "film"
    assert looks.resolved(library, "none") is None and looks.resolved({}, "kitchen") is None


def test_a_call_naming_no_scene_is_refused_with_the_names_where_a_scene_has_a_look_of_its_own():
    library = held(entry("film", light=GOLDEN), entry("kitchen", light=LOW_KEY))
    with pytest.raises(looks.NotFixed, match="film, kitchen"):
        looks.resolved(library, None)
    with pytest.raises(looks.NotFixed, match="ending"):
        looks.resolved(held(entry("ending", light=LOW_KEY)), None)
    with pytest.raises(looks.NotFixed, match="No look is fixed for roof"):
        looks.resolved(held(entry("kitchen", light=LOW_KEY), entry("hall", light=GOLDEN)), "roof")


def test_a_record_edited_by_hand_names_only_what_the_library_has():
    row = entry(
        "kitchen", light="../../etc/passwd", color=LOW_KEY, style="nothing", like="/etc/passwd",
        palette=["#112233", "red", "url(x)"], words="x " * 1000, reading={"key": "high"}, picked="later",
        earlier=["y " * 1000, None, *"abcdefghijkl"],
    )
    (look,) = held(row).values()
    assert (look.light, look.color, look.style, look.like, look.picked) == ("", "", "", "", 0)
    assert look.palette == ("#112233",) and len(look.words) <= looks.WORDS_CHARACTERS and look.like_reading is None
    assert len(look.earlier) <= looks.EARLIER and max(map(len, look.earlier)) <= looks.WORDS_CHARACTERS
    assert held({**row, "tag": "@look-other"}) == {}, "a record stands under its own scene's tag alone"
    assert held({**row, "metadata": {**row["metadata"], "status": "rejected"}}) == {}


def test_the_sentences_come_from_the_library_in_the_same_words_every_time():
    (look,) = held(entry("film", light=LOW_KEY, color=TEAL, palette=["#112233"])).values()
    said = look.sentences()
    assert said == f"{looks.frame(LOW_KEY).say} {looks.frame(TEAL).say} Palette: #112233."
    once = looks.said_in("A man waits.", look)
    assert once == looks.said_in(once, look) and once.endswith(said)


def test_an_approved_picture_of_the_look_goes_first_with_the_picked_frames_after_it():
    media = [{"kind": "image", "path": "l", "look_frame": LOW_KEY}, {"kind": "image", "path": "c", "look_frame": TEAL}]
    look_entry = entry("film", media, light=LOW_KEY, color=TEAL)
    (look,) = held(look_entry).values()
    frames = [looks.Picture("@look-film", "l", looks.LIGHT_ONLY), looks.Picture("@look-film", "c", looks.COLOR_ONLY)]
    assert looks.pictures(look, [look_entry]) == frames
    made = {"kind": "image", "path": "s", looks.MADE_IN: "film", looks.KEY_MARK: look.key()}
    shot = {"tag": "@shot", "metadata": {}, "media": [made]}
    sheet = {**shot, "tag": "@sheet", "metadata": {"status": "approved", "variant_of": "@mara"}}
    assert [one.path for one in looks.pictures(look, [look_entry, shot, sheet])] == ["l", "c"], "nobody approved one"
    approved = {**shot, "metadata": {"status": "approved"}}
    assert looks.pictures(look, [look_entry, sheet, approved]) == [looks.Picture("@shot", "s", looks.APPROVED), *frames]
    other = looks.changed(look, {"light": GOLDEN})
    assert "s" not in [one.path for one in looks.pictures(other, [look_entry, approved])], "it shows the look as it was"


def test_the_check_says_a_frames_own_light_holds_and_names_what_another_light_changes():
    (look,) = held(entry("film", light=LOW_KEY)).values()
    assert looks.drift(looks.frame(LOW_KEY).reading, look).endswith("its brightness and contrast hold.")
    bright = looks.drift(looks.frame("lt-high-key-place").reading, look)
    assert "brighter" in bright and "darker ground" in bright
    (words,) = held(entry("film", words="like an old letter")).values()
    assert looks.drift(looks.frame(LOW_KEY).reading, words) is None


def test_the_check_holds_between_the_two_pictures_of_every_light():
    for one in looks.frames():
        if one.aspect == looks.LIGHT and one.id.endswith("-person"):
            other = looks.frame(f"{one.kind}-place")
            assert "its brightness and contrast hold" in looks.drift(other.reading, looks.Look("film", light=one.id)), one.kind


def test_a_pick_replaces_what_it_gives_and_keeps_the_rest():
    film = looks.Look("film", light=LOW_KEY, color=TEAL, style="mf-3d")
    after = looks.picked(film, {"light": {"id": GOLDEN, "name": "Golden hour"}}, 7)
    assert (after.light, after.color, after.style, after.picked) == (GOLDEN, TEAL, "mf-3d", 7)
    like = looks.changed(film, {"like": "@mine"})
    assert (like.light, like.color) == ("", "") and looks.changed(like, {"color": TEAL}).like == ""
    assert looks.changed(like, {"words": "dim"}).like == "@mine" and looks.changed(film, {"color": ""}).color == ""
    own = looks.picked(film, {"own": {"line": "soot and  chalk"}}, 8)
    assert (own.words, own.style, own.light) == ("soot and chalk", "", LOW_KEY)


def test_a_prompt_that_says_an_earlier_look_says_only_the_one_it_is_made_in():
    earlier = looks.Look("film", light=GOLDEN, color=TEAL, palette=("#102030", "#405060"))
    prompt = looks.said_in("The keeper climbs the stair.", earlier)
    look = looks.Look("film", light=LOW_KEY)
    assert looks.said_in(prompt, look) == looks.said_in("The keeper climbs the stair.", look)
    copied = looks.Look("film", like="@mine", like_reading=looks.frame(GOLDEN).reading)
    assert looks.said_in(looks.said_in("The keeper.", copied), look) == looks.said_in("The keeper.", look)
    assert looks.said_in(prompt, None) == prompt


def test_a_look_remembers_the_words_it_held_and_takes_them_out_only_where_they_are_a_sentence():
    look = looks.changed(looks.changed(looks.Look("film", words="Dim"), {"words": "Bright"}), {"words": ""})
    assert look.earlier == ("Bright", "Dim") and looks.changed(look, {"light": LOW_KEY}).earlier == look.earlier
    left = looks.unsaid("The room is Dim. Dim. Bright.\nDim.\nA Bright. idea", looks.words_of({"film": look}))
    assert left == "The room is Dim.\nA Bright. idea"


def test_a_text_of_many_spaces_is_read_in_one_pass():
    begun = time.monotonic()
    assert looks.unsaid(f".{' ' * 100_000}x", ("dim",)).endswith("x")
    assert time.monotonic() - begun < 5, "a run of spaces is read again from each of them"
