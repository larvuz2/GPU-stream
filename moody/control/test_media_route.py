# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The routing acceptance cases after the agent has interpreted a brief, and the tool as the loop runs it."""

from __future__ import annotations

import json

import pytest

import genui
from generation import VIDEO_MODELS
from media_edit import OPERATIONS
import soundtrack
import styles
import video_look
from media_route import LOOK_PICTURE, PROPERTIES, STYLE_TAG, WORKFLOWS, asks_look, candidates, look_first, resolve
from test_api import ended, message, new_project, picture_entry, reply, say, studio, tool_results, use

__all__ = ["studio"]


@pytest.mark.parametrize(("brief", "route", "next_step"), [
    (dict(intent="clip", media={"start_frame": "@pier"}, seconds=5, audio=False), "specialist", "media_edit"),
    (dict(intent="clip", media={"start_frame": "@open", "end_frame": "@close"}), "specialist", "media_edit"),
    (dict(intent="clip", media={"cast": ["@actor"], "wardrobe": ["@coat"]}), "clip", "generate_video"),
    (dict(intent="clip", media={"subject_image": "@actor", "motion_video": "@dance"}), "specialist", "media_edit"),
    (dict(intent="commercial", seconds=8, aspect_ratio="16:9", media={"product": "@jar"}), "development", "Skill"),
    (dict(intent="film", audio=False, seconds=20), "development", "Skill"),
    (dict(intent="film", on_camera=True, seconds=25), "development", "Skill"),
    (dict(intent="film", seconds=20, direct=True), "minifilm", "Skill"),
    (dict(intent="film", seconds=240), "development", "Skill"),
    (dict(intent="film", seconds=240, developed=True), "production", "Skill"),
    (dict(intent="dialogue", media={"dialogue_audio": "@line"}), "dialogue", "shot_dialogue"),
    (dict(intent="edit", local_only=True, operation="reframe", aspect_ratio="9:16"), "local_edit", "workspace"),
    (dict(intent="variants", seconds=15), "variants", "workspace"),
    (dict(intent="review", media={"source_video": "@cut"}), "review", "library_look"),
    (dict(intent="clip", model="My named model"), "find_pin", "fal_models"),
    (dict(intent="edit", media={"soundtrack": "@score"}), "local_edit", "workspace"),
    (dict(intent="resume"), "resume", "library_list"),
    (dict(intent="commercial", on_camera=True, seconds=15, direct=True), "acted", "Skill"),
    (dict(intent="prompt"), "prompt", None),
])
def test_the_deliverable_decides_the_next_tool(brief, route, next_step):
    plan = resolve(**brief)
    assert (plan["route"], plan["next"]) == (route, next_step)
    assert plan["media"] == brief.get("media", {})
    for key in ("seconds", "audio", "aspect_ratio", "model"):
        if key in brief:
            assert plan["constraints"][key] == brief[key]


@pytest.mark.parametrize("media", [
    {"start_frame": "@a", "end_frame": ["@b", "@c"]}, {"end_frame": "@b"}, {"motion_video": "@dance"},
    {"cast": []}, {"cast": ["https://example.com/a"]}, {"unknown": "@a"},
])
def test_ambiguous_roles_fail_before_lookup(media):
    with pytest.raises(ValueError):
        resolve("clip", media=media)


def test_every_edit_is_discoverable_and_the_route_keeps_its_roles():
    assert resolve("catalog")["operations"].keys() == OPERATIONS.keys()
    for name, spec in OPERATIONS.items():
        for candidate in spec.candidates:
            media = {r: "@asset" for r in spec.required_roles}
            if spec.one_of:
                media[next(r for r in spec.one_of if r in candidate.fields)] = "@source"
            if name == "multimodal_reference":
                media["reference_videos"] = ["@bg"]
            plan = resolve("edit", operation=name, media=media, model=candidate.endpoint)
            assert plan["next"] == "media_edit" and plan["preflight"] is True
            assert plan["endpoints"] == [candidate.endpoint] and plan["checks"] == spec.checks


def test_an_anchor_never_becomes_a_soft_reference():
    plan = resolve("clip", media={"start_frame": "@a"}, audio=False, seconds=5)
    assert plan["operation"] == "animate" and plan["input"] == {"generate_audio": False, "duration_seconds": 5}
    refs = {"start_frame": "@a", "end_frame": "@b"}
    assert resolve("clip", media=refs)["operation"] == "transition"
    assert resolve("clip", media=refs, model="vendor/other")["next"] == "fal_model"
    assert resolve("clip", media={**refs, "product": "@bottle"})["route"] == "field_binding"
    assert resolve("clip", media={"reference_audio": ["@track"]})["operation"] == "multimodal_reference"
    assert resolve("clip", media={"reference_images": ["@keys"], "cast": ["@face"]})["route"] == "field_binding"


def test_incompatible_delivery_and_model_constraints_disqualify_the_default():
    assert len(resolve("commercial", direct=True, seconds=8, aspect_ratio="16:9")["rejected"]) == 2
    assert resolve("film", direct=True, seconds=9)["route"] == "custom_cut"
    assert resolve("film", direct=True, seconds=10)["route"] == "minifilm"
    assert resolve("film", direct=True, seconds=60, aspect_ratio="16:9")["route"] == "custom_cut"
    assert resolve("film", direct=True, seconds=180)["route"] == "acted"
    assert resolve("film", seconds=181, developed=True)["route"] == "production"
    assert resolve("clip", seconds=44)["next"] == "fal_models"
    assert resolve("music", seconds=301)["next"] == "fal_models"
    assert resolve("image", resolution="8K")["next"] == "fal_models"
    assert resolve("image", model="best")["model"] == "best"
    assert resolve("image", model="cheap") == resolve("image", model="quick")
    assert resolve("clip", model="fast", resolution="4k")["route"] == "check_pin"
    assert candidates("clip", {}, 6, "4k") == {VIDEO_MODELS["standard"][0]: "standard"}


def test_agent_validates_project_assets_without_spending_or_logging_private_material(studio):
    project = new_project(studio.client)["id"]
    picture_entry(studio, project, "@bottle", "Private label")
    good = use("media_route", intent="commercial", media={"product": "@bottle"}, seconds=8, aspect_ratio="16:9",
               developed=True, preview=True)
    wrong = use("media_route", intent="review", media={"source_video": "@bottle"})
    absent = use("media_route", intent="clip", media={"start_frame": "@missing"})
    studio.model.script(reply(good, wrong, absent), reply(say("I checked the source.")))
    message(studio.client, project, "Check the requirements without rendering.")
    results = tool_results(studio.model.requests[-1])
    routed = json.loads(results[good["id"]]["content"])
    assert routed["route"] == "cinematic_guide"
    assert routed["input"] == {"action": "plan", "seconds": 8, "aspect_ratio": "16:9"}
    assert "needs video" in results[wrong["id"]]["content"]
    assert "No library entry" in results[absent["id"]]["content"]
    records = [e["media_route"] for e in ended(studio.client, project) if "media_route" in e]
    assert len(records) == 1 and records[0]["roles"] == ["product"]
    assert "@bottle" not in str(records) and "Private label" not in str(records)
    assert not studio.fal.calls


def test_anchored_geometry_is_checked_against_the_source_instead_of_passing_an_ignored_flag():
    plan = resolve("clip", media={"start_frame": "@a"}, aspect_ratio="16:9", audio=False)
    assert "aspect_ratio" not in plan["input"]
    assert plan["constraints"]["aspect_ratio"] == "16:9" and "size the anchors" in plan["check"]


def test_resume_reports_only_own_incomplete_members_and_never_provider_urls(studio):
    project = new_project(studio.client)["id"]
    for n, state in enumerate(("uncertain", "delivered", "acknowledged", "sending", "ready")):
        studio.store.tables["fal_jobs"][str(n)] = {
            "project_id": project if n < 4 else "other", "reference": "private-ref", "member": n, "state": state,
            "created_at": "2026-01-01T00:00:00Z", "handle": {"response_url": "private-url"},
        }
    call = use("media_route", intent="resume")
    studio.model.script(reply(call), reply(say("I found the pending work.")))
    message(studio.client, project, "Check on my unfinished takes.")
    raw = tool_results(studio.model.requests[-1])[call["id"]]["content"]
    assert "private" not in raw
    batch, = json.loads(raw)["incomplete"]
    assert [(item["position"], item["action"]) for item in batch] == [
        (1, "reconcile_with_provider"), (3, "resume_same_settings"), (4, "reconcile_with_provider"),
    ]
    assert not studio.fal.calls


def test_shared_and_acted_commercials_preserve_placement_and_claims():
    plan = resolve("variants", local_only=True, audio=False, width=1080, height=1350, fps="30000/1001")
    assert plan["route"] == "variants" and plan["flags"] == ["--no-audio"]
    assert plan["constraints"] == dict(width=1080, height=1350, fps="30000/1001", aspect_ratio="4:5", audio=False, local_only=True)
    plan = resolve("commercial", seconds=15, on_camera=True, direct=True)
    assert plan["route"] == "acted" and plan["reference"] == "video/references/commercials.md"
    assert "approved claims" in plan["delivery"]
    assert resolve("commercial", seconds=15, aspect_ratio="4:5", direct=True)["route"] == "spot"
    assert resolve("edit", aspect_ratio="4:5", local_only=True)["route"] == "local_edit"
    assert resolve("clip", aspect_ratio="4:5")["route"] == "discover"


@pytest.mark.parametrize("brief", [
    dict(intent="clip", seconds=8), dict(intent="film", seconds=20), dict(intent="film", seconds=45, direct=True),
    dict(intent="commercial", seconds=15), dict(intent="explainer", seconds=60), dict(intent="animation", seconds=20),
    dict(intent="variants", seconds=15),
])
def test_every_plan_for_a_video_designs_its_sound_with_a_tool_that_makes_it_and_has_it_heard_first(brief):
    plan = resolve(**brief)
    for tool in ("`generate_audio`", "kind `music` on MiniMax Music 3", "kind `sound`", "kind `speech`", "Listen to it"):
        assert tool in plan["sound"]
    assert resolve(**brief, audio=True)["sound"] == plan["sound"]
    quiet = resolve(**brief, audio=False, silent_because="no sound please")
    assert quiet["sound"] == soundtrack.NO_SOUND and quiet["route"] == plan["route"]
    assert "sound" not in resolve("image") and "sound" not in resolve("edit", local_only=True)


def test_clips_cut_to_a_recording_are_planned_with_no_sound_of_their_own_and_a_film_that_has_it():
    plan = resolve("film", seconds=20, direct=True, audio=False, silent_because="@score")
    assert "cut to @score" in plan["sound"] and "--audio absent" not in plan["check"], "the film keeps the score"
    assert plan["constraints"]["silent_because"] == "@score"
    assert resolve("variants", audio=False, silent_because="@score")["flags"] == []
    with pytest.raises(ValueError, match="goes with audio false alone"):
        resolve("film", silent_because="@score")


def test_the_assembler_decides_whether_the_final_format_is_available():
    plan = resolve("film", width=1080, height=1920, resolution="1080p", fps="24/1", audio=False, direct=True)
    assert plan["route"] == "minifilm" and "--audio absent" in plan["check"]
    for spec in (dict(width=720, height=1280), dict(fps=30), dict(resolution="720p")):
        assert resolve("film", direct=True, **spec)["route"] == "custom_cut"
    plan = resolve("edit", operation="extend", media={"source_video": "@take"}, seconds=12)
    assert plan["constraints"]["seconds"] == 12 and "duration_seconds" not in plan["input"]


@pytest.mark.parametrize("spec", [
    dict(width=1), dict(height=True, width=1), dict(height=1920, width=1080, aspect_ratio="16:9"),
    dict(fps="23/0"), dict(fps=False), dict(fps=-24), dict(fps=float("nan")), dict(fps="1e4000"),
])
def test_bad_delivery_is_rejected_before_assets_are_made(spec):
    with pytest.raises(ValueError):
        resolve("film", **spec)


def test_measured_transition_can_change_the_preflight_order_but_never_a_pin(studio):
    from dataclasses import replace

    import media_outcomes
    from test_media_outcomes import add

    project = new_project(studio.client)["id"]
    studio.sessions.config = replace(studio.sessions.config, media_ranking_percent=100)
    first, other = [candidate.endpoint for candidate in OPERATIONS["transition"].candidates]
    for _ in range(media_outcomes.MIN_SAMPLES):
        add(studio.store, project, first, decision="reject", task="transition")
        add(studio.store, project, other, decision="approve", task="transition")
    for tag in ("@a", "@b"):
        picture_entry(studio, project, tag, "Anchor")
    brief = dict(intent="clip", media={"start_frame": "@a", "end_frame": "@b"}, fps="30000/1001")
    auto, pinned = use("media_route", **brief), use("media_route", model=first, **brief)
    studio.model.script(reply(auto, pinned), reply(say("Here are the supported preflights.")))
    message(studio.client, project, "Check the transition options.")
    results = tool_results(studio.model.requests[-1])
    assert json.loads(results[auto["id"]]["content"])["endpoints"] == [other, first]
    assert json.loads(results[pinned["id"]]["content"])["endpoints"] == [first]
    assert not studio.fal.calls


def test_a_dialogue_repair_requires_permission_and_never_substitutes_a_named_model():
    plan = resolve("dialogue", media={"dialogue_audio": "@approved"})
    assert plan["next"] == "shot_dialogue" and plan["consent_required"]
    assert resolve("dialogue", model="other/sync")["next"] == "fal_model"


def test_edit_region_and_language_are_preserved_until_the_live_schema_check():
    with pytest.raises(ValueError, match="mask"):
        resolve("image", preserve=["outside_mask"])
    with pytest.raises(ValueError, match="silent"):
        resolve("edit", preserve=["dialogue"], audio=False)
    plan = resolve("edit", media={"source_image": "@a", "mask": "@region"}, preserve=["outside_mask"], output_format="png")
    assert plan["route"] == "field_binding" and "polarity" in plan["check"]
    assert plan["constraints"] == {"output_format": "png", "preserve": ["outside_mask"]}
    dub = resolve("edit", operation="dubbing", media={"source_video": "@take"}, language="es")
    assert dub["consent_required"] and dub["input"]["target_lang"] == "es"
    regional = resolve("edit", operation="dubbing", media={"source_video": "@take"}, language="es-MX")
    assert "target_lang" not in regional["input"] and regional["constraints"]["language"] == "es-MX"


def test_guide_keeps_look_roles_pin_and_delivery_constraints():
    media = {"cast": ["@traveler"], "location": "@station", "reference_images": ["@look"]}
    plan = resolve("film", media=media, model="vendor/model", width=1080, height=1350, fps=30, seconds=8.3, audio=False,
                   developed=True, preview=True)
    assert plan["next"] == "cinematic_guide" and plan["media"] == media
    assert plan["input"] == {"action": "plan", "seconds": 8.3, "aspect_ratio": "4:5"}
    assert plan["constraints"]["fps"] == 30 and "199 frames" in plan["check"]
    assert plan["handoff"] == {"model": "vendor/model", "audio": False}
    assert resolve("film", model="vendor/model", direct=True)["next"] == "fal_model"


def test_direct_and_anchored_clips_keep_their_original_provider_paths():
    assert resolve("clip", seconds=5)["next"] == "generate_video"
    assert resolve("clip", seconds=5, preview=True)["next"] == "cinematic_guide"
    assert resolve("clip", preview=True, media={"start_frame": "@opening"})["operation"] == "animate"
    assert resolve("clip", preview=True, media={"reference_videos": ["@dance"]})["operation"] == "multimodal_reference"
    with pytest.raises(ValueError, match="either"):
        resolve("clip", direct=True, preview=True)


@pytest.mark.parametrize("intent", ["film", "commercial", "series", "music_video"])
def test_a_production_is_developed_with_the_person_before_anything_is_rendered(intent):
    plan = resolve(intent, seconds=30)
    assert (plan["route"], plan["next"], plan["skill"]) == ("development", "Skill", "cinematic")
    assert plan["reference"] == "references/development.md"
    assert "art style" in plan["check"] and "developed=true" in plan["check"]


def test_the_development_check_keeps_the_chosen_style_as_a_tagged_picture_attached_to_the_faces():
    check = resolve("film", seconds=30)["check"]
    assert check.count(STYLE_TAG) >= 2 and "developed=true" in check
    assert check.index("art style") < check.index("faces") < check.index("developed=true"), "the style is chosen first"


def test_the_development_answer_sends_the_agent_to_the_skills_reference_before_anything_is_made():
    plan = resolve("film", seconds=30)
    check = plan["check"]
    assert plan["reference"] in check, "the check names the reference the route returns, so it cannot stand in for it"
    assert check.index("Read") < check.index(plan["reference"]) < check.index("art style"), "reading comes first"
    assert check.index("brief") < check.index("art style"), "the brief is agreed before any style is shown"


def test_the_story_its_picture_and_the_faces_are_locked_on_one_card_and_the_places_are_made_after_it():
    check = resolve("film", seconds=30)["check"]
    locked = check.index("one card with the story, that picture, and the faces")
    assert check.index("one picture of their story") < check.index("on the look card") < check.index("the leads' faces, one each") < locked < check.index("developed=true")
    assert "place" not in check and "options" not in check and "a time" not in check, "nothing else is asked before the take"
    developed = PROPERTIES["developed"]["description"]
    assert all(said in developed for said in ("locked the card", "story", "faces", "key picture", "art style"))
    assert "place" not in developed and "options" not in developed
    production = resolve("film", seconds=240, developed=True)["check"]
    assert production.index("faces") < production.index("the places,") < production.index("storyboard") < production.index("nothing to approve")
    for intent in ("film", "commercial"):
        said = WORKFLOWS[intent]
        assert said.index("look card") < said.index("faces on one card") < said.index("references") < said.index("storyboard") < said.index("takes")


def test_a_film_with_two_places_plans_again_with_both_place_pictures_and_one_place_stays_a_bare_tag(studio):
    project = new_project(studio.client)["id"]
    for tag in ("@style", "@lead", "@harbor", "@lighthouse"):
        picture_entry(studio, project, tag, "A picture made in the chosen style")
    both = use("media_route", intent="film", seconds=20, developed=True,
               media={"style": "@style", "cast": ["@lead"], "location": ["@harbor", "@lighthouse"]})
    one = use("media_route", intent="film", seconds=20, developed=True,
              media={"style": "@style", "cast": ["@lead"], "location": "@harbor"})
    studio.model.script(reply(both, one), reply(say("Both are ready to storyboard.")))
    message(studio.client, project, "The faces and the places are locked.")
    results = tool_results(studio.model.requests[-1])
    for call, places in ((both, ["@harbor", "@lighthouse"]), (one, "@harbor")):
        assert not results[call["id"]].get("is_error"), results[call["id"]]["content"]
        plan = json.loads(results[call["id"]]["content"])
        assert plan["route"] == "minifilm" and plan["media"]["location"] == places
    with pytest.raises(ValueError, match="location"):
        resolve("film", developed=True, media={"location": []})
    assert not studio.fal.calls


DEVELOPED_ROUTES = [
    (dict(intent="film", seconds=20), "minifilm"),
    (dict(intent="film", audio=False, seconds=20), "minifilm"),
    (dict(intent="film", on_camera=True, seconds=25), "acted"),
    (dict(intent="film", seconds=180), "acted"),
    (dict(intent="film", seconds=9), "custom_cut"),
    (dict(intent="film", seconds=1), "custom_cut"),
    (dict(intent="film", seconds=240), "production"),
    (dict(intent="film", model="vendor/model"), "check_pin"),
    (dict(intent="film", model="My named model"), "find_pin"),
    (dict(intent="film", model="cinematic", seconds=20), "minifilm"),
    (dict(intent="commercial", on_camera=True, seconds=15), "acted"),
    (dict(intent="commercial", seconds=15, aspect_ratio="4:5"), "spot"),
    (dict(intent="commercial", seconds=8, aspect_ratio="16:9", media={"product": "@jar"}), "spot"),
    (dict(intent="series"), "production"),
    (dict(intent="music_video", media={"soundtrack": "@track"}), "production"),
]


@pytest.mark.parametrize(("brief", "route"), DEVELOPED_ROUTES)
def test_a_developed_or_direct_production_reaches_the_route_its_delivery_selects(brief, route):
    developed = resolve(**brief, developed=True)
    assert developed["route"] == route == resolve(**brief, direct=True)["route"]
    assert developed["media"] == brief.get("media", {})


def test_a_plan_whose_look_is_open_leads_with_the_card_of_the_styles_its_video_takes():
    clip = look_first(resolve("clip", seconds=8))
    assert (clip["next"], clip["then"]) == ("show_ui", "generate_video") and "model" not in clip, "the person's own model makes it"
    assert clip["first"]["show_ui"] == video_look.card()
    assert look_first(resolve("clip", media={"cast": ["@mara"]}))["first"]["show_ui"]["components"]["scene"] == "person"

    animation = look_first(resolve("animation"))
    offer = animation["first"]["show_ui"]["components"]["styles"]
    assert offer[0] == "mf-3d" and all(styles.by_id(one)["art"] != styles.REALISTIC for one in offer)
    assert (animation["then"], animation["skill"]) == ("Skill", "animated-short") and "mf-hyperreal" not in animation["first"]["fit"]

    explainer = look_first(resolve("explainer"))
    asked = explainer["first"]["show_ui"]["components"]
    assert (asked["type"], asked["styles"]) == (genui.STYLE_PICKER, []) and not {"lights", "colors"} & asked.keys()
    assert "with kind drawn" in explainer["first"]["fit"]
    assert (explainer["next"], explainer["then"], explainer["skill"]) == ("show_ui", "Skill", "motion")

    for intent, scene in (("film", "person"), ("commercial", "place")):
        production = look_first(resolve(intent, seconds=60))
        assert production["first"]["show_ui"] == video_look.card(scene)
        assert "The brief goes before this card" in production["first"]["why"] and "brief" not in clip["first"]["why"]
        assert (production["then"], production["skill"], production["route"]) == ("Skill", "cinematic", "development")


def test_a_look_card_goes_out_under_a_picture_of_the_persons_moment_except_for_a_video_drawn_in_code():
    for intent in ("clip", "animation", "film", "commercial"):
        assert LOOK_PICTURE in look_first(resolve(intent))["first"]["why"], intent
    assert LOOK_PICTURE not in look_first(resolve("explainer"))["first"]["why"]


@pytest.mark.parametrize(("brief", "asks"), [
    (dict(intent="clip"), True),
    (dict(intent="clip", media={"start_frame": "@pier"}), True),
    (dict(intent="animation"), True),
    (dict(intent="explainer"), True),
    (dict(intent="clip", direct=True), False),
    (dict(intent="clip", local_only=True), False),
    (dict(intent="clip", preview=True), False),
    (dict(intent="clip", media={"source_video": "@cut"}), False),
    (dict(intent="film"), True),
    (dict(intent="commercial", seconds=15), True),
    (dict(intent="film", direct=True), False),
    (dict(intent="film", developed=True), False),
    (dict(intent="image"), False),
    (dict(intent="edit"), False),
])
def test_the_look_is_asked_first_of_every_new_video_and_of_nothing_else(brief, asks):
    assert asks_look(resolve(**brief)) is asks


def test_the_catalog_says_a_clips_look_comes_first():
    assert WORKFLOWS["clip"].startswith("Where no look is chosen, show one picture") and resolve("catalog")["workflows"]["clip"] == WORKFLOWS["clip"]


def test_a_plan_names_the_way_that_fits_it_and_answers_what_was_asked_beside_it():
    plan = resolve("film", seconds=20, direct=True)
    assert plan["approach"]["id"] and plan["approach"]["skill"] and "asked" not in plan
    asked = resolve("clip", approach="https://youtu.be/6a_1vLkNc7g")
    assert asked["route"] == "clip" and asked["asked"]["approach"]["id"] == "vibe-sampling"


def test_the_catalog_answers_a_link_it_does_not_know_plainly_with_the_closest_ways():
    answer = resolve("catalog", approach="https://youtu.be/AAAAAAAAAAA")
    assert "not_ours" in answer and answer["closest"] and "workflows" not in answer


def test_a_productions_look_is_picked_on_the_look_card_and_then_made_one_picture_of_its_story():
    check = resolve("film")["check"]
    assert check.index("the brief") < check.index("one picture of their story in it") < check.index("on the look card"), "shown, then asked"
    assert "or at once where they named the style" in check, "a style they brought is not asked for again"


def test_a_camera_rehearsal_belongs_to_production_after_the_storyboard_and_only_on_request():
    early = resolve("film", seconds=8, preview=True)
    assert early["route"] == "development" and "rehearsal belongs to production, after the storyboard" in early["check"]
    assert resolve("commercial", seconds=8, preview=True)["route"] == "development"
    rehearsal = resolve("film", seconds=8, preview=True, developed=True)
    assert rehearsal["next"] == "cinematic_guide" and rehearsal["input"] == {"action": "plan", "seconds": 8}
    assert resolve("commercial", seconds=8, preview=True, developed=True)["next"] == "cinematic_guide"
    assert "first sequence" in resolve("film", seconds=240, preview=True, developed=True)["check"]
    assert resolve("clip", seconds=5, preview=True)["next"] == "cinematic_guide"
    assert resolve("film", seconds=8, developed=True)["next"] != "cinematic_guide"


def test_development_keeps_the_delivery_constraints_and_roles():
    media = {"cast": ["@lead"], "product": "@jar"}
    plan = resolve("commercial", media=media, width=1080, height=1350, fps="30000/1001", audio=False, model="vendor/model",
                   language="es", preserve=["logo"], seconds=15)
    assert plan["route"] == "development" and plan["media"] == media
    assert plan["constraints"] == dict(width=1080, height=1350, fps="30000/1001", aspect_ratio="4:5", audio=False,
                                       model="vendor/model", language="es", preserve=["logo"], seconds=15)
    assert "approved claims" in plan["delivery"] and "export" in plan["verify"]


def test_edits_of_existing_work_and_invalid_briefs_are_not_diverted_to_development():
    assert resolve("film", local_only=True)["route"] == "local_edit"
    assert resolve("dialogue", media={"dialogue_audio": "@line"})["route"] == "dialogue"
    assert resolve("variants", seconds=15)["route"] == "variants"
    assert resolve("clip", media={"start_frame": "@a", "mask": "@m"})["route"] == "field_binding"
    for intent in ("prompt", "library", "review", "resume"):
        assert resolve(intent)["route"] == intent
    with pytest.raises(ValueError, match="operation"):
        resolve("film", operation="reframe")
    with pytest.raises(ValueError, match="developed"):
        resolve("film", developed="yes")


def test_a_film_developed_with_its_cast_and_no_place_goes_on_and_is_told_to_make_its_places():
    cast = {"style": "@style", "cast": ["@lead"]}
    unplaced = resolve("film", seconds=20, developed=True, media=cast)
    assert (unplaced["route"], unplaced["skill"]) == ("minifilm", "cinematic")
    said = unplaced["places"]
    assert "Every take is sent its place" in said and "one picture of each place" in said and "best" not in said and STYLE_TAG in said
    assert "Options of a place only when the person asks" in said
    assert resolve("film", seconds=240, developed=True, media=cast)["places"] == said, "a longer film is told the same"
    placed = resolve("film", seconds=20, developed=True, media={**cast, "location": "@harbor"})
    assert placed["route"] == "minifilm" and "places" not in placed
    direct = resolve("film", seconds=20, direct=True, media={"cast": ["@lead"]})
    assert direct["route"] == "minifilm" and "places" not in direct, "made without stopping, as asked"
    assert "places" not in resolve("film", seconds=20, media=cast), "nothing is said of places while the cast is open"
