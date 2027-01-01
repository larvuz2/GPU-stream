# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A generated video's look is chosen on the card that approves it: what names it, and everything that settles it.

The first tests read `video_look.py` alone. The rest run a project's agent on
the fakes of `test_api.py`, from a first message whose project has no
discipline yet, which is how a video is most often asked for.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

import genui
import looks
import media_route
import styles
import takes
import video_look
from agent import SPECS, picked_style_line, system_prompt
from gates import LOOK_HELD
from definitions import kind_reference, opening_card, read_skills, skills_directory
from test_api import (
    ALICE, CATALOG, attached, auth, ended, events, fal_catalog, message, new_project, picture_entry, reply, said, say, studio,
    tool_results, use,
)
from test_takes import card_of, generate, lock

__all__ = ["fal_catalog", "studio"]

HARBOR = "A short video of the harbor waking up at dawn."
PNG = b"\x89PNG picture"


def harbor(references: tuple[tuple[str, str], ...] = (), **changed: Any) -> dict[str, Any]:
    """An eight-second take of the harbor at dawn, with the references given as pairs of a tag and its role."""
    return {
        "take_id": "harbor", "title": "The harbor wakes", "model": "standard", "duration_seconds": 8, "aspect_ratio": "16:9",
        "references": [{"tag": tag, "role": role} for tag, role in references],
        "beats": [{"start": 0, "end": 8, "action": "Boats rock as the first light reaches the quay.",
                   "camera": "Wide shot, 24mm, slow push-in", "sound": "Gulls, water on hulls."}],
        **changed,
    }


def blank(studio: SimpleNamespace, **body: Any) -> str:
    """A project made from its first message, with no discipline or kind yet, on an account that can make video."""
    project = new_project(studio.client, **{"name": "", "discipline": "", "format": "", **body})["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    studio.agent.takes_first = True
    return project


def show(studio: SimpleNamespace, project: str, words: str, *references: tuple[str, str], **given: Any) -> str:
    """What the agent is told when the turn a message starts shows the harbor's take.

    The refusal's text, or nothing where the card was shown.
    """
    call = use("show_take", title="The harbor", takes=[harbor(references)], **given)
    studio.model.script(reply(call), reply(say("The look comes first.")))
    message(studio.client, project, words)
    end = ended(studio.client, project)[-1]
    if end["ok"]:
        # The card ended the turn, so the words after a refusal were never asked for
        studio.model.steps.clear()
        return ""
    assert end["summary"] == LOOK_HELD
    return tool_results(studio.model.requests[-1])[call["id"]]["content"]


def offered(told: str) -> dict[str, Any]:
    """The picker a first turn's state writes out for a film card, read from its text as the agent reads it."""
    return json.JSONDecoder().raw_decode(told, told.index("beside the story: ") + len("beside the story: "))[0]


def cards(studio: SimpleNamespace, project: str) -> list[dict[str, Any]]:
    """Every card a project's conversation shows, oldest first."""
    return [event["data"] for event in events(studio.client, project)["events"] if event["kind"] == "ui"]


# What is read without a project


def shown(asked: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """A card call as `show_ui` checks it: the card and the kind of each input."""
    return genui.card(
        genui.catalog(), "look", asked["title"], asked["components"], None, asked.get("submit"), asked["waits"], None, {},
        asked.get("instant", False),
    )


def test_the_card_is_one_show_ui_takes_as_it_is_written():
    for scene in ("place", "person"):
        for animated in (False, True):
            asked = video_look.card(scene, animated)
            data, inputs = shown(asked)
            spec, asked_for = data["spec"], asked["components"]
            assert inputs == {"look": "look_picker"} and data["waits"] and asked["submit"] == "Use this look"
            assert spec["scene"] == scene and spec["styles"][0] == asked_for["styles"][0], "the recommendation stays first"
            for part, aspect in (("lights", "light"), ("colors", "color")):
                assert spec[part] == asked_for[part] and len(spec[part]) >= 4, "each offer is of frames the page shows"
                assert all(looks.frame(one).aspect == aspect and looks.frame(one).scene == scene for one in spec[part])
    assert video_look.card()["components"]["styles"][:2] == ["mf-hyperreal", "mf-3d"]
    moody = video_look.card(brief="two friends talk by moonlight, black and white")["components"]
    assert looks.frame(moody["lights"][0]).kind == "lt-moonlight" and looks.frame(moody["colors"][0]).kind == "cl-mono"
    explainer = video_look.card(drawn=True)
    assert shown(explainer)[1] == {"look": "style_picker"}, "a video drawn in code is not lit"
    animation = [styles.by_id(one) for one in video_look.card(animated=True)["components"]["styles"]]
    assert animation[0]["id"] == "mf-3d" and all(style["art"] != "realistic" for style in animation)
    assert "mf-hyperreal" not in video_look.fitting(animated=True) and "keep mf-3d first" in video_look.fitting(animated=True)


@pytest.mark.parametrize(("words", "said"), [
    ("as an anime", "Make the harbor as an anime, please"),
    ("As An  Anime.", "the harbor\nas an anime"),
    ("just make it", "Just make it!"),
    ("tú elige", "No sé, tú elige"),
    ("don't ask, go", "Don’t ask, go"),
    ("3D", "a 3D harbor"),
    ("动漫", "做一个动漫短片"),
])
def test_words_the_person_wrote_settle_a_look_whatever_their_case_spacing_and_language(words, said):
    assert video_look.unheard(words, ["Hello", said]) is None


@pytest.mark.parametrize("words", ["short video", "A short video", "30 seconds", "make a video", "un vídeo corto", "ein kurzes Video"])
def test_words_that_only_name_the_thing_asked_for_settle_nothing(words):
    assert video_look.unheard(words, [words]) == f'"{words}" says what to make, not how it looks.'


def test_words_nobody_wrote_settle_nothing_and_no_words_are_no_problem():
    assert video_look.unheard("in watercolor", ["A short video of the harbor"]) == '"in watercolor" is not in any message the person sent.'
    assert video_look.unheard(" … ", ["anything …"]) == video_look.unheard("", []) == ""


def entry(kind: str = "image", status: str | None = None, **item: Any) -> dict[str, Any]:
    """A library entry with one file, as the store keeps it."""
    return {"id": "asset", "metadata": {"status": status} if status else {}, "media": [{"kind": kind, "path": "p", **item}]}


def test_a_reference_gives_the_look_where_the_person_brought_it_or_approved_it_or_an_earlier_take_ends_on_it():
    gives = video_look.gives_look
    assert gives("character", entry(), {"asset"}, False), "attached to a message"
    assert gives("place", entry(**{video_look.UPLOADED_MARK: True}), (), False), "added in the library panel"
    assert gives("frame", entry(**{takes.CONTINUATION_MARK: {"of": "@one", "seconds": 8}}), (), False), "a frame of an earlier take"
    assert gives("place", entry(status="approved"), (), True) and gives("place", entry(status="selected"), (), True)
    assert gives("style", entry(), (), True), "a style picture they have seen"
    picked = {**entry(), "metadata": {"picked_from": "@style-c"}}
    assert gives("style", picked, (), False), "the option they picked, kept as the style in the turn after the pick"


def test_a_reference_nobody_chose_or_that_says_nothing_of_the_look_leaves_it_open():
    gives = video_look.gives_look
    assert not gives("place", entry(), (), True) and not gives("place", entry(status="proposed"), (), True)
    assert not gives("place", entry(status="approved"), (), False), "approved by the turn that made it"
    assert not gives("style", entry(), (), False), "a style picture this turn made"
    assert not gives("style", entry(status="rejected"), (), True)
    for role in ("prop", "product", "voice"):
        assert not gives(role, entry(), {"asset"}, True), role
    assert not gives("voice", entry(kind="audio"), {"asset"}, True) and not gives("place", {**entry(), "media": []}, {"asset"}, True)


# A project's first message


def test_a_plan_for_a_clip_whose_look_is_open_says_the_take_card_carries_it_and_stops_nowhere_before(studio):
    project = blank(studio)
    call = use("media_route", intent="clip", seconds=8)
    studio.model.script(reply(call), reply(say("Writing it.")))
    message(studio.client, project, HARBOR)
    plan = json.loads(tool_results(studio.model.requests[-1])[call["id"]]["content"])
    assert (plan["next"], plan["route"]) == ("show_take", "clip") and "model" not in plan and "first" not in plan
    assert plan["look"] == {"where": media_route.TAKE_LOOK} and "no card asks for it" in plan["look"]["where"]
    (trace,) = [end["media_route"] for end in ended(studio.client, project)]
    assert (trace["look"], trace["next"]) == ("open", "show_take")


def test_a_take_with_no_look_to_show_is_refused_and_then_shows_the_recommended_one_chosen(studio):
    project = blank(studio)
    told = show(studio, project, HARBOR)
    assert not cards(studio, project), "nothing was shown to approve"
    assert styles.looks_line() in told and "Ask the person nothing" in told and "show_ui" not in told
    assert show(studio, project, "Go on"), "the refusal holds, in a later turn as in the first"

    assert show(studio, project, "Go on", style="mf-hyperreal") == ""
    card = card_of(studio, {"id": project})
    assert card["look"] == {"id": "mf-hyperreal", "name": "Hyper-realistic", "source": "recommended", "scene": "place"}
    assert card["takes"][0]["standing"]["look"].startswith(styles.by_id("mf-hyperreal")["look"]), "sent as it is shown"


def test_another_look_picked_on_the_take_card_goes_back_to_be_written_again_and_becomes_the_projects(studio):
    project = blank(studio)
    assert show(studio, project, HARBOR, style="mf-hyperreal") == ""
    card = card_of(studio, {"id": project})
    pick = {"id": "mf-3d", "name": "3D animated"}
    refused = lock(studio, {"id": project}, card, {**generate(harbor()), "look": pick})
    assert refused.status_code == 400, "a look nothing was written in is never generated"

    studio.model.script(reply(say("Writing it again.")))
    asked = {"action": "revise", "takes": [harbor()], "approve": [], "note": "", "look": pick}
    assert lock(studio, {"id": project}, card, asked).status_code == 202
    words, state = said(studio.model.requests[-1])
    assert "pass style=mf-3d" in words and styles.by_id("mf-3d")["look"] in words.replace('\\', '')
    assert studio.store.tables["projects"][project]["video_style"] == "mf-3d" and "Video style: mf-3d" in state
    assert show(studio, project, "Go on", style="mf-hyperreal"), "the old look is not shown over their pick"


def test_the_card_shows_the_look_on_a_person_where_the_take_has_a_character(studio):
    project = blank(studio)
    picture_entry(studio, project, "@mara", "Mara")
    assert show(studio, project, "Mara at the harbor", ("@mara", "character"), style="mf-3d") == ""
    assert card_of(studio, {"id": project})["look"]["scene"] == "person"


def test_a_look_card_the_person_asked_for_still_settles_the_look(studio):
    project = blank(studio)
    studio.model.script(reply(say("Compare them."), use("show_ui", **video_look.card())))
    message(studio.client, project, "Show me some looks to compare")
    (card,) = cards(studio, project)
    assert "decide_seconds" not in card, "a look never goes ahead by itself"
    picked = {"look": {"style": {"id": "mf-hyperreal", "name": "Hyper-realistic"}}}
    studio.model.script(reply(use("show_take", title="The harbor", takes=[harbor()])))
    assert lock(studio, {"id": project}, card, picked, "Hyper-realistic").status_code == 202
    words, state = said(studio.model.requests[-1])
    look = styles.by_id("mf-hyperreal")["look"]
    assert look in words and "no further question about the look" in words
    assert f"Video style: mf-hyperreal (its look line, for every prompt: {json.dumps(look)})" in state
    assert card_of(studio, {"id": project})["look"]["source"] == "saved" and ended(studio.client, project)[-1]["ok"]


def test_a_take_after_a_style_card_nobody_answered_is_shown(studio):
    project = blank(studio)
    studio.model.script(reply(use("show_ui", **video_look.card())))
    message(studio.client, project, HARBOR)
    assert show(studio, project, "Whatever you like") == "" and card_of(studio, {"id": project})


@pytest.mark.parametrize("discipline", [{"discipline": "media", "format": "Film & TV"}, {"discipline": "music"}, {}])
def test_a_take_waits_for_its_look_in_every_discipline(studio, discipline):
    assert show(studio, blank(studio, **discipline), HARBOR)


# What settles a look besides the card


def test_the_persons_own_words_settle_the_look_and_stay_on_the_card_so_a_revision_needs_none(studio):
    project = blank(studio)
    ask = "A short video of the harbor waking up at dawn, as an anime"
    assert '"in watercolor" is not in any message the person sent.' in show(studio, project, ask, look="in watercolor")
    assert '"short video" says what to make, not how it looks.' in show(studio, project, "Go on", look="short video")
    assert show(studio, project, "Go on", look="as an anime") == ""
    assert card_of(studio, {"id": project})[video_look.WORDS_KEY] == "as an anime"
    assert show(studio, project, "Slower") == "", "the same take, revised"


def test_a_picture_the_agent_made_in_this_turn_settles_no_look_and_one_the_person_attached_does(studio):
    project = blank(studio)
    made = use("generate_image", prompt="The harbor at dawn", save_to={"section": "Places", "name": "The harbor", "tag": "@harbor"})
    kept = use("library_upsert", section="Places", name="The harbor", tag="@harbor", status="approved")
    call = use("show_take", title="The harbor", takes=[harbor((("@harbor", "place"),))])
    studio.model.script(reply(made), reply(kept), reply(call), reply(say("The look comes first.")))
    message(studio.client, project, HARBOR)
    assert [end["ok"] for end in ended(studio.client, project)] == [True, True, False]

    (photo,) = attached(studio.client, project, [("harbor.png", PNG, "image/png")])
    studio.model.script(reply(use("show_take", title="The harbor", takes=[harbor(((photo["tag"], "place"),))])))
    sent = studio.client.post(f"/v1/projects/{project}/messages", headers=auth("alice-token"),
                              json={"text": "Bring this to life", "attachments": [photo["id"]]})
    assert sent.status_code == 202 and card_of(studio, {"id": project})["takes"][0]["references"][0]["tag"] == photo["tag"]


def test_a_picture_the_person_puts_in_the_library_panel_settles_the_look_of_what_is_made_from_it(studio):
    project = blank(studio)
    row, _ = studio.sessions.upsert_asset(studio.store.tables["projects"][project], "Places", "The harbor", "@harbor", "", None)
    added = studio.client.post(f"/v1/projects/{project}/library/{row['id']}/media", headers=auth("alice-token"),
                               files={"file": ("harbor.png", PNG, "image/png")})
    assert added.status_code == 200, added.text
    assert show(studio, project, "Animate the harbor picture", ("@harbor", "place")) == ""


def test_a_film_whose_style_was_picked_in_pictures_has_its_look(studio):
    project = blank(studio)
    picture_entry(studio, project, media_route.STYLE_TAG, "The film's style")
    assert show(studio, project, "The first take") == ""


def test_a_take_shown_again_goes_on_in_the_look_its_card_showed_and_an_approved_one_settles_the_next(studio):
    project = blank(studio)
    assert show(studio, project, "The harbor at dawn. You choose the look", look="You choose the look") == ""
    card = card_of(studio, {"id": project})
    row = next(row for row in studio.store.tables["project_events"].values() if row["data"].get("ui_id") == card["ui_id"])
    del row["data"][video_look.WORDS_KEY]
    assert show(studio, project, "Again") == "", "a revision goes on in the look the card showed"
    studio.model.script(reply(say("Making it.")))
    assert lock(studio, {"id": project}, card, generate(harbor())).status_code == 202
    assert show(studio, project, "Now the lighthouse") == ""


def test_a_project_with_a_video_style_is_let_through_without_a_read(studio, monkeypatch):
    project = blank(studio, style="mf-clay")
    turn = SimpleNamespace(look_settled=False, project=studio.store.tables["projects"][project], project_id=project)
    monkeypatch.setattr(studio.store, "every", lambda *_, **__: pytest.fail("the style is already in hand"))
    assert studio.agent.look_unsettled(turn) is False


# What the agent is told before it asks


def test_a_first_turn_of_a_film_kind_carries_the_film_cards_picker_and_every_art_style(studio):
    studio.agent.skills = read_skills(skills_directory())
    video = next(skill for skill in studio.agent.skills if skill.name == "video")
    for kind in CATALOG.disciplines["media"]["formats"]:
        project = blank(studio, discipline="media", format=kind)
        studio.model.script(reply(say("How should it look?")))
        message(studio.client, project, HARBOR)
        state = said(studio.model.requests[-1])[1]
        card = opening_card(video, kind)
        assert card in state, kind
        if kind in ("Education", "Other"):
            assert styles.looks_line() not in state, "drawn in code, or one clip whose take card carries the look"
            continue
        assert offered(state)["styles"][:2] == list(styles.leaders()) and styles.looks_line() in state, kind
        assert f'"scene": "{offered(state)["scene"]}"' in card, (kind_reference(kind), "the picker agrees with the card's text")


def test_a_first_turn_with_no_discipline_known_leaves_the_look_to_the_take_card_that_shows_it_chosen():
    prompt = " ".join(system_prompt(CATALOG, {"id": "p", "discipline": "", "format": ""}, frozenset({"cpu"}), ["studio", "video"]).split())
    assert "look_picker" not in prompt and "choose the look" not in prompt
    assert "The card shows its look chosen" in SPECS["show_take"]["description"]
    assert len(prompt) < 6000


def test_the_agent_looks_up_one_set_of_styles_by_its_kind_and_a_kind_there_is_not_is_refused(studio):
    project = blank(studio)
    art, wrong = use("video_styles", query="paper", kind="art"), use("video_styles", query="paper", kind="painted")
    studio.model.script(reply(art, wrong), reply(say("Two paper looks fit.")))
    message(studio.client, project, "Which looks are there in paper?")
    results = tool_results(studio.model.requests[-1])
    found = json.loads(results[art["id"]]["content"])["styles"]
    assert found and all(style["art"] and style["look"] for style in found)
    assert results[wrong["id"]]["is_error"] and "art" in results[wrong["id"]]["content"]


def test_an_art_style_picked_on_a_card_is_told_as_a_look_and_a_drawn_one_by_its_skill():
    art = picked_style_line('"Pick a look"', {"id": "mf-3d", "name": "3D animated"})
    assert art.startswith('[The person picked the art style "3D animated" (mf-3d) on the card "Pick a look"') and "`video` skill" not in art
    drawn = picked_style_line('"Pick a look"', {"id": "mo-map", "name": "Map story"})
    assert "It is made with the `motion` skill, its ready-made style `map`" in drawn
