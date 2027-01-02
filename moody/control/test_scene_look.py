# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A scene's look through the agent: `scene_look`, the pictures and takes made in it, and a pick on a card."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

import looks
import scripted_fal
import video_look
from generation import VIDEO_FRAME
from service import Refused
from test_api import (
    ALICE, ended, events, fal_catalog, message, new_project, picture_entry, reply, said, say, studio, tool_results, use,
)
from test_takes import card_of, lock

__all__ = ["fal_catalog", "studio"]

LOW_KEY, GOLDEN = "lt-low-key-person", "lt-golden-hour-person"
TEAL, AMBER = "cl-teal-orange-person", "cl-amber-person"


def project_of(studio: SimpleNamespace) -> str:
    """A film project on an account that can pay for what the calls make."""
    project = new_project(studio.client)["id"]
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    return project


def run(studio: SimpleNamespace, project: str, *calls: dict[str, Any], words: str = "Go on") -> list[dict[str, Any]]:
    """The results of a turn that makes these calls, in their order."""
    studio.model.script(reply(*calls), reply(say("Done.")))
    message(studio.client, project, words)
    results = tool_results(studio.model.requests[-1])
    return [results[call["id"]] for call in calls]


def answered(result: dict[str, Any]) -> dict[str, Any]:
    """A tool's answer as JSON."""
    assert not result.get("is_error"), result["content"]
    return json.loads(result["content"])


def entry(studio: SimpleNamespace, project: str, tag: str) -> dict[str, Any]:
    """The library entry of a project with this tag."""
    return next(row for row in studio.store.tables["assets"].values() if row["project_id"] == project and row["tag"] == tag)


def test_a_look_is_found_fixed_read_and_fixed_again_saying_what_was_there(studio):
    project = project_of(studio)
    found, first = run(
        studio, project, use("scene_look", action="find", words="moonlight", aspect="light"),
        use("scene_look", action="fix", light=LOW_KEY, color=TEAL, style="mf-hyperreal"),
    )
    assert answered(found)["frames"][0]["id"].startswith("lt-moonlight")
    assert answered(first)["sentences"] == f"{looks.frame(LOW_KEY).say} {looks.frame(TEAL).say}"
    kept = entry(studio, project, "@look-film")
    assert [item["look_frame"] for item in kept["media"]] == [LOW_KEY, TEAL], "the light's picture stands for the look"
    assert kept["section"] == looks.SECTION and kept["metadata"]["status"] == "approved"

    again, read, bad = run(
        studio, project, use("scene_look", action="fix", light="lt-golden-hour"), use("scene_look", action="read"),
        use("scene_look", action="fix", light=TEAL),
    )
    assert answered(again)["was"]["light"]["id"] == LOW_KEY and answered(again)["fixed"]["light"]["id"] == "lt-golden-hour-place"
    assert [one["scene"] for one in answered(read)["looks"]] == ["film"]
    assert bad["is_error"] and "no light of the library" in bad["content"]


def test_a_picture_is_made_in_the_fixed_look_without_being_told_and_none_stays_outside(studio):
    project = project_of(studio)
    picture_entry(studio, project, "@mara", "Mara")
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY, color=TEAL))
    run(studio, project, use("generate_image", prompt="@mara at the door", references=["@mara"]))
    run(studio, project, use("generate_image", prompt="A logo", scene="none"))
    (inside, sent), (_, outside) = studio.fal.calls[-2:]
    assert len(sent["image_urls"]) == 3 and inside.endswith("/edit")
    assert f"@Image2: {looks.LIGHT_ONLY} @Image3: {looks.COLOR_ONLY}" in sent["prompt"]
    assert looks.frame(LOW_KEY).say in sent["prompt"] and looks.frame(TEAL).say in sent["prompt"]
    assert "@Image1 is Mara." in sent["prompt"]
    assert outside["prompt"] == "A logo" and "image_urls" not in outside


def test_a_look_never_pushes_out_what_the_call_names(studio):
    project = project_of(studio)
    tags = [f"@r{number}" for number in range(9)]
    for tag in tags:
        picture_entry(studio, project, tag, tag[1:])
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY, color=TEAL))
    run(studio, project, use("generate_image", prompt="All of them", references=tags, model="quick"))
    sent = studio.fal.calls[-1][1]
    assert len(sent["image_urls"]) == 10 and f"@Image10: {looks.LIGHT_ONLY}" in sent["prompt"]


def test_several_looks_are_never_guessed_between_and_a_named_scene_takes_the_films(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=GOLDEN),
        use("scene_look", action="fix", scene="The kitchen", light=LOW_KEY))
    (unnamed,) = run(studio, project, use("generate_image", prompt="A cup"))
    assert unnamed["is_error"] and "film, the-kitchen" in unnamed["content"] and not studio.fal.calls
    run(studio, project, use("generate_image", prompt="A cup", scene="roof"))
    assert looks.frame(GOLDEN).say in studio.fal.calls[-1][1]["prompt"]


def test_a_look_the_person_locked_on_a_card_is_fixed_for_the_film_by_the_first_picture(studio):
    project = project_of(studio)
    studio.model.script(reply(use("show_ui", **video_look.card("person"))))
    message(studio.client, project, "A film about a lighthouse keeper")
    (card,) = [event["data"] for event in events(studio.client, project)["events"] if event["kind"] == "ui"]
    picked = {"look": {"light": {"id": LOW_KEY, "name": "x"}, "color": {"id": TEAL, "name": "x"}}}
    studio.model.script(reply(use("generate_image", prompt="The keeper")), reply(say("There.")))
    assert lock(studio, {"id": project}, card, picked, "Use this look").status_code == 202
    words = said(studio.model.requests[-2])[0]
    assert f'the light "Low key" ({LOW_KEY})' in words and "It is the film's look" in words
    assert looks.frame(LOW_KEY).say in studio.fal.calls[-1][1]["prompt"]
    assert entry(studio, project, "@look-film")["metadata"][looks.RECORD]["color"] == TEAL

    run(studio, project, use("scene_look", action="fix", light=GOLDEN))
    run(studio, project, use("generate_image", prompt="The keeper again"))
    assert looks.frame(GOLDEN).say in studio.fal.calls[-1][1]["prompt"], "an earlier pick never replaces a later fix"


def approved_shot(studio: SimpleNamespace, project: str) -> str:
    """A picture made in the look as it stands, kept as `@wide` and approved; the signed link it is sent by."""
    run(studio, project, use("generate_image", prompt="The kitchen", save_to={"tag": "@wide", "section": "Frames", "name": "Wide"}))
    run(studio, project, use("library_upsert", section="Frames", name="Wide", tag="@wide", status="approved"))
    return signed(entry(studio, project, "@wide")["media"][0])


def signed(item: dict[str, Any]) -> str:
    """The link a library file is sent by."""
    return f"https://storage.example.test/{item['path']}?token=signed"


def frame_link(studio: SimpleNamespace, project: str, frame: str, scene: str = "film") -> str:
    """The link the copy of a frame in a scene's look entry is sent by."""
    media = entry(studio, project, f"@look-{scene}")["media"]
    return signed(next(item for item in media if item.get(looks.FRAME_MARK) == frame))


def test_an_approved_picture_goes_first_and_the_picked_frame_after_it(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    wide = approved_shot(studio, project)
    run(studio, project, use("generate_image", prompt="The kitchen, closer"))
    sent = studio.fal.calls[-1][1]
    assert sent["image_urls"] == [wide, frame_link(studio, project, LOW_KEY)]
    assert f"@Image1: {looks.APPROVED} @Image2: {looks.BOTH}" in sent["prompt"]


def test_a_picture_approved_under_an_earlier_look_is_not_sent_for_the_new_one(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=GOLDEN))
    golden = approved_shot(studio, project)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    run(studio, project, use("generate_image", prompt="The kitchen, closer"))
    assert golden not in studio.fal.calls[-1][1]["image_urls"]
    assert studio.fal.calls[-1][1]["image_urls"] == [frame_link(studio, project, LOW_KEY)]


def test_a_take_is_sent_the_approved_picture_and_both_picked_frames(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY, color=TEAL))
    wide = approved_shot(studio, project)
    studio.agent.takes_first = True
    take = {
        "take_id": "one", "title": "The keeper", "model": "standard", "duration_seconds": 6, "aspect_ratio": "16:9",
        "beats": [{"start": 0, "end": 6, "action": "He lights the lamp.", "camera": "Medium, 40mm, locked off.",
                   "sound": "Wind, then the lamp catching."}],
    }
    studio.model.script(reply(use("show_take", title="The keeper", takes=[take])))
    message(studio.client, project, "Show me")
    card = card_of(studio, {"id": project})
    (shown,) = card["takes"]
    assert [reference["tag"] for reference in shown["references"]] == ["@wide", "@look-film"]
    studio.model.script(reply(use("generate_video", take="one")), reply(say("Made.")))
    answer = {"action": "generate", "approve": ["one"], "takes": [{key: shown[key] for key in (
        "take_id", "title", "model", "duration_seconds", "aspect_ratio", "resolution", "audio", "references", "beats",
        "standing")}]}
    assert lock(studio, {"id": project}, card, answer, "Generate").status_code == 202
    sent = studio.fal.calls[-1][1]
    assert sent["image_urls"] == [wide, frame_link(studio, project, LOW_KEY), frame_link(studio, project, TEAL)]
    assert looks.COLOR_ONLY in sent["prompt"]


def test_a_card_for_one_scene_changes_that_scene_and_no_other(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=GOLDEN))
    card = video_look.card("person")
    card["components"] = {**card["components"], "for": "ending"}
    studio.model.script(reply(use("show_ui", **card)))
    message(studio.client, project, "For the ending, let me pick another light")
    (shown,) = [event["data"] for event in events(studio.client, project)["events"] if event["kind"] == "ui"]
    picked = {"look": {"light": {"id": LOW_KEY, "name": "x"}}}
    studio.model.script(reply(use("generate_image", prompt="The last shot", scene="ending")), reply(say("There.")))
    assert lock(studio, {"id": project}, shown, picked, "Use this look").status_code == 202
    words = said(studio.model.requests[-2])[0]
    assert "the look of the scene ending alone" in words and "the film's look" not in words
    assert looks.frame(LOW_KEY).say in studio.fal.calls[-1][1]["prompt"]
    assert entry(studio, project, "@look-film")["metadata"][looks.RECORD]["light"] == GOLDEN

    run(studio, project, use("scene_look", action="fix", scene="ending", light="lt-blue-hour-person"))
    run(studio, project, use("generate_image", prompt="The last shot again", scene="ending"))
    assert looks.frame("lt-blue-hour-person").say in studio.fal.calls[-1][1]["prompt"], "the pick is older than the fix"
    (refused,) = run(studio, project, use("show_ui", **{**card, "components": {**card["components"], "for": "The End"}}))
    assert refused["is_error"] and 'is written "the-end"' in refused["content"]


def test_a_fix_changes_only_the_parts_it_is_given(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY, color=TEAL, style="mf-hyperreal"))
    (blue,) = run(studio, project, use("scene_look", action="fix", light="lt-blue-hour-person"))
    fixed = answered(blue)["fixed"]
    assert (fixed["light"]["id"], fixed["color"]["id"], fixed["style"]["id"]) == ("lt-blue-hour-person", TEAL, "mf-hyperreal")
    (plain,) = run(studio, project, use("scene_look", action="fix", color="", palette=["#102030"]))
    fixed = answered(plain)["fixed"]
    assert "color" not in fixed and fixed["light"]["id"] == "lt-blue-hour-person" and fixed["palette"] == ["#102030"]
    (named,) = run(studio, project, use("scene_look", action="fix", palette=["teal"]))
    assert named["is_error"] and "#rrggbb" in named["content"]


def test_a_look_made_like_a_picture_of_the_project_sends_a_copy_of_it(studio):
    project = project_of(studio)
    frame = looks.picture(GOLDEN)
    row, _ = studio.sessions.upsert_asset(studio.store.tables["projects"][project], "References", "Mine", "@mine", "", None)
    studio.sessions.store_media(studio.store.tables["projects"][project], row, frame, "image/webp", "mine.webp")
    (fixed, missing) = run(
        studio, project, use("scene_look", action="fix", like="@mine"), use("scene_look", action="fix", like="@theirs"))
    assert answered(fixed)["fixed"]["like"] == "@mine" and answered(fixed)["sentences"].startswith("Light and color: ")
    assert missing["is_error"] and "@theirs" in missing["content"]
    (copy,) = entry(studio, project, "@look-film")["media"]
    assert copy["look_like"] == "@mine" and copy["path"] != entry(studio, project, "@mine")["media"][0]["path"]


def test_what_comes_back_is_measured_against_the_look_and_never_refused(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    studio.fal.files[".png"] = looks.picture("lt-high-key-place")
    (made,) = run(studio, project, use("generate_image", prompt="A room"))
    assert "Measured against the look: it is brighter" in str(made["content"]) and ended(studio.client, project)[-1]["ok"]
    studio.fal.files[".png"] = looks.picture(LOW_KEY)
    (kept,) = run(studio, project, use("generate_image", prompt="A room"))
    assert "its brightness and contrast hold" in str(kept["content"])


def test_a_take_of_a_scene_carries_the_look_and_its_video_is_marked(studio):
    project = project_of(studio)
    studio.agent.takes_first = True
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    take = {
        "take_id": "one", "title": "The keeper", "model": "standard", "duration_seconds": 6, "aspect_ratio": "16:9",
        "beats": [{"start": 0, "end": 6, "action": "He lights the lamp.", "camera": "Medium, 40mm, locked off.",
                   "sound": "Wind, then the lamp catching."}],
    }
    studio.model.script(reply(use("show_take", title="The keeper", takes=[take])))
    message(studio.client, project, "Show me")
    card = card_of(studio, {"id": project})
    (shown,) = card["takes"]
    assert shown["scene"] == "film" and looks.frame(LOW_KEY).say in shown["prompt"]
    assert [reference["tag"] for reference in shown["references"]] == ["@look-film"]
    studio.model.script(reply(use("generate_video", take="one", save_to={"tag": "@one", "section": "Clips", "name": "One"})),
                        reply(say("Made.")))
    answer = {"action": "generate", "approve": ["one"], "takes": [{key: shown[key] for key in (
        "take_id", "title", "model", "duration_seconds", "aspect_ratio", "resolution", "audio", "references", "beats",
        "standing")}]}
    assert lock(studio, {"id": project}, card, answer, "Generate").status_code == 202
    sent = studio.fal.calls[-1][1]
    assert sent["prompt"].count(looks.frame(LOW_KEY).say) == 1 and len(sent["image_urls"]) == 1
    assert entry(studio, project, "@one")["media"][0][looks.MADE_IN] == "film"


def shown_look(studio: SimpleNamespace, project: str, scene: str | None = None) -> dict[str, Any]:
    """A look card the agent showed, for one scene where one is named."""
    card = video_look.card("person")
    if scene:
        card["components"] = {**card["components"], "for": scene}
    studio.model.script(reply(use("show_ui", **card)))
    message(studio.client, project, "Let me pick the look")
    return [event["data"] for event in events(studio.client, project)["events"] if event["kind"] == "ui"][-1]


def test_a_pick_is_kept_by_the_next_picture_where_storing_it_failed_at_the_first(studio, monkeypatch):
    project = project_of(studio)
    card = shown_look(studio, project)
    store, failures = studio.sessions.store_media, [Refused(502, "Storage did not answer.")]

    def failing_once(*given: Any, **named: Any) -> dict[str, Any]:
        if failures:
            raise failures.pop()
        return store(*given, **named)

    monkeypatch.setattr(studio.sessions, "store_media", failing_once)
    studio.model.script(reply(use("generate_image", prompt="The keeper")), reply(use("generate_image", prompt="The keeper")), reply(say("There.")))
    assert lock(studio, {"id": project}, card, {"look": {"light": {"id": LOW_KEY, "name": "x"}}}, "Use this look").status_code == 202
    (made,) = studio.fal.calls
    assert looks.frame(LOW_KEY).say in made[1]["prompt"] and made[1]["image_urls"] == [frame_link(studio, project, LOW_KEY)]


def test_a_style_picked_for_one_scene_does_not_become_the_projects(studio):
    project = project_of(studio)
    picked = {"look": {"style": {"id": "mf-noir", "name": "x"}, "light": {"id": LOW_KEY, "name": "x"}}}
    for scene, style in (("ending", None), (None, "mf-noir")):
        card = shown_look(studio, project, scene)
        studio.model.script(reply(say("Good.")))
        assert lock(studio, {"id": project}, card, picked, "Use this look").status_code == 202
        assert studio.store.tables["projects"][project].get("video_style") == style


TAKE = {
    "take_id": "one", "title": "The keeper", "model": "standard", "duration_seconds": 6, "aspect_ratio": "16:9",
    "beats": [{"start": 0, "end": 6, "action": "He lights the lamp.", "camera": "Medium, 40mm, locked off.",
               "sound": "Wind, then the lamp catching."}],
}


def take_shown(studio: SimpleNamespace, project: str, take: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The card that shows a take, and the take as the card has it."""
    studio.model.script(reply(use("show_take", title="The keeper", takes=[take])))
    message(studio.client, project, "Show me")
    card = card_of(studio, {"id": project})
    return card, card["takes"][0]


def approval(shown: dict[str, Any]) -> dict[str, Any]:
    """The page's answer that approves a take as the card showed it."""
    return {"action": "generate", "approve": [shown["take_id"]], "takes": [{key: shown[key] for key in (
        "take_id", "title", "model", "duration_seconds", "aspect_ratio", "resolution", "audio", "references", "beats", "standing")}]}


def test_a_take_shown_in_an_earlier_look_is_shown_again_before_it_is_made(studio):
    project = project_of(studio)
    studio.agent.takes_first = True
    run(studio, project, use("scene_look", action="fix", light=GOLDEN))
    old_card, old = take_shown(studio, project, TAKE)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    studio.model.script(reply(use("generate_video", take="one")), reply(say("It has to be shown again.")))
    assert lock(studio, {"id": project}, old_card, approval(old), "Generate").status_code == 202
    (refused,) = tool_results(studio.model.requests[-1]).values()
    assert refused["is_error"] and "show it again with show_take" in refused["content"] and not studio.fal.calls

    # Revised from how it was left, as the agent does it: the earlier light's sentence and picture are still in it
    card, shown = take_shown(studio, project, {**TAKE, "standing": old["standing"], "references": old["references"]})
    assert shown["prompt"].count(looks.frame(LOW_KEY).say) == 1 and looks.frame(GOLDEN).say not in shown["prompt"]
    assert [one["note"] for one in shown["references"]] == [looks.BOTH]
    studio.model.script(reply(use("generate_video", take="one")), reply(say("Made.")))
    assert lock(studio, {"id": project}, old_card, approval(old), "Generate").status_code == 202
    (refused,) = tool_results(studio.model.requests[-1]).values()
    assert refused["is_error"] and not studio.fal.calls, "an answer to the earlier card approves the earlier light"
    studio.model.script(reply(use("generate_video", take="one")), reply(say("Made.")))
    assert lock(studio, {"id": project}, card, approval(shown), "Generate").status_code == 202
    assert studio.fal.calls[-1][1]["image_urls"] == [frame_link(studio, project, LOW_KEY)]


def link_of(studio: SimpleNamespace, project: str, frame: str) -> str:
    """The link a frame is sent by, from whichever of the project's looks holds it."""
    held = [
        item for row in studio.store.tables["assets"].values() if row["project_id"] == project
        for item in row["media"] if item.get(looks.FRAME_MARK) == frame
    ]
    return signed(held[0])


@pytest.mark.parametrize(("own", "light", "color"), [
    ({"light": GOLDEN}, GOLDEN, TEAL),
    ({"color": AMBER}, LOW_KEY, AMBER),
])
def test_a_take_of_a_scene_that_changed_one_part_shows_and_is_sent_its_own_two_frames(studio, own, light, color):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY, color=TEAL), use("scene_look", action="fix", scene="roof", **own))
    studio.agent.takes_first = True
    card, shown = take_shown(studio, project, {**TAKE, "scene": "roof"})
    assert [(one["tag"], one["note"]) for one in shown["references"]] == [("@look-roof", looks.LIGHT_ONLY)]
    (picture,) = card["media"]
    assert picture["name"] == "@look-roof" and picture["url"] == link_of(studio, project, light), "the card shows the light that is sent"
    studio.model.script(reply(use("generate_video", take="one")), reply(say("Made.")))
    assert lock(studio, {"id": project}, card, approval(shown), "Generate").status_code == 202
    sent = studio.fal.calls[-1][1]
    assert sent["image_urls"] == [link_of(studio, project, light), link_of(studio, project, color)]
    assert sent["prompt"].count(looks.LIGHT_ONLY) == 1 and f"@Image2: {looks.COLOR_ONLY}" in sent["prompt"]


def test_a_look_the_person_deleted_or_rejected_does_not_come_back_from_the_card_it_was_picked_on(studio):
    project = project_of(studio)
    picked = {"look": {"light": {"id": LOW_KEY, "name": "x"}}}
    for undo in ("deleted", "rejected"):
        card = shown_look(studio, project)
        studio.model.script(reply(use("generate_image", prompt="The keeper")), reply(say("There.")))
        assert lock(studio, {"id": project}, card, picked, "Use this look").status_code == 202
        assert looks.frame(LOW_KEY).say in studio.fal.calls[-1][1]["prompt"], "a new pick is a new look"
        row = entry(studio, project, "@look-film")
        if undo == "deleted":
            del studio.store.tables["assets"][row["id"]]
        else:
            run(studio, project, use("library_upsert", section=row["section"], name=row["name"], tag=row["tag"], status="rejected"))
        run(studio, project, use("generate_image", prompt="The keeper again"))
        assert studio.fal.calls[-1][1]["prompt"] == "The keeper again", undo


def test_a_picked_look_is_kept_by_a_turn_that_makes_nothing(studio):
    project = project_of(studio)
    card = shown_look(studio, project)
    studio.model.script(reply(say("Low key it is. Tell me about the keeper.")))
    assert lock(studio, {"id": project}, card, {"look": {"light": {"id": LOW_KEY, "name": "x"}}}, "Use this look").status_code == 202
    assert entry(studio, project, "@look-film")["metadata"][looks.RECORD]["light"] == LOW_KEY


def test_a_video_from_words_alone_keeps_its_frame_when_a_look_is_fixed(studio):
    project = project_of(studio)
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    picture_entry(studio, project, "@wide", "Wide")
    for call, shape in (({}, VIDEO_FRAME), ({"references": ["@look-film"]}, VIDEO_FRAME), ({"references": ["@wide"]}, "auto")):
        run(studio, project, use("generate_video", prompt="A boat", model="standard", **call))
        sent = studio.fal.calls[-1][1]
        assert sent["aspect_ratio"] == shape and frame_link(studio, project, LOW_KEY) in sent["image_urls"]
        assert sent["prompt"].count(looks.BOTH) == 1


def test_a_look_is_never_the_picture_a_video_starts_from(studio, fal_catalog, monkeypatch):
    project = project_of(studio)
    start = "someone/clip/image-to-video"
    monkeypatch.setitem(scripted_fal.ENDPOINTS, start, {
        "entry": ("Clip", "image-to-video", "", "active"), "price": (0.05, "second"),
        "schema": ({"prompt": scripted_fal.PROMPT, "image_url": {"type": "string"}}, ["prompt"], {"video": scripted_fal.FILE}),
    })
    fal_catalog.answers[start] = {"video": {"url": f"{scripted_fal.FILES}/clip.mp4", "content_type": "video/mp4"}}
    wide = signed(picture_entry(studio, project, "@wide", "Wide")["media"][0])
    run(studio, project, use("scene_look", action="fix", light=LOW_KEY))
    for references, begins in (([], None), (["@wide"], wide)):
        run(studio, project, use("generate_video", prompt="A boat", model=start, references=references))
        endpoint, sent = fal_catalog.runs[-1]
        assert endpoint == start and sent.get("image_url") == begins
        assert looks.frame(LOW_KEY).say in sent["prompt"] and looks.BOTH not in sent["prompt"]


def test_the_words_of_an_earlier_look_give_way_to_the_new_ones(studio):
    project = project_of(studio)
    studio.agent.takes_first = True
    run(studio, project, use("scene_look", action="fix", words="Candlelit and amber"))
    _, old = take_shown(studio, project, TAKE)
    assert old["prompt"].count("Candlelit and amber.") == 1
    run(studio, project, use("scene_look", action="fix", words="Cold blue neon"))
    _, shown = take_shown(studio, project, {**TAKE, "standing": old["standing"]})
    assert shown["prompt"].count("Cold blue neon.") == 1 and "Candlelit" not in shown["prompt"]
    run(studio, project, use("generate_image", prompt="A boat, candlelit and amber inside. Candlelit and amber. Cold blue neon. Fog."))
    assert studio.fal.calls[-1][1]["prompt"].startswith("A boat, candlelit and amber inside. Fog.\n\nCold blue neon.")
