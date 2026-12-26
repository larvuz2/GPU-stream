"""Takes, clips, and pictures that name no model, the film route, old cards, and drafts made in full quality.

The provider is `scripted_fal.py` behind a real `Fal`, and `board.trimmed`
is watched rather than run (`conftest.uncut_films`).
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

import board
import media_models
import scripted_fal
import takes
from agent import TAKE_SETTING
from generation import HAPPY_WAN, KLING, KLING_FINISH, KLING_FRAME, Price
from scripted_fal import UPSCALE
from test_api import (
    ALICE, auth, ended, events, fal_catalog, media_entry, message, new_project, picture_entry, reply, say, studio, use,
)
from test_takes import card_of, entry, film_with_cast, generate, lock

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio"]


def rain(**changed: Any) -> dict[str, Any]:
    """A ten-second take of a film in the kitchen, as the agent writes one: no model named."""
    return {
        "take_id": "rain",
        "title": "Rain",
        "model": "cinematic",
        "duration_seconds": 10,
        "references": [{"tag": "@kitchen", "role": "place"}],
        "beats": [{"start": 0, "end": 10, "action": "Rain runs down the window of @kitchen.",
                   "camera": "Wide shot, 24mm, locked off", "sound": "Rain on the glass."}],
        "save_to": {"section": "Shots", "name": "Rain", "tag": "@rain"},
        **changed,
    }


def asking(studio: SimpleNamespace, on: bool) -> None:
    """Set whether a video waits for an approved take."""
    studio.agent.takes_first = True
    if not on:
        patched = studio.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": {TAKE_SETTING: True}})
        assert patched.status_code == 200


def run(studio: SimpleNamespace, film: dict[str, Any], *calls: dict[str, Any]) -> list[dict[str, Any]]:
    """A turn that makes these calls, and the `tool_end` of each."""
    studio.model.script(reply(*calls), reply(say("Done.")))
    assert message(studio.client, film["id"], "Go on").status_code == 202
    return ended(studio.client, film["id"])[-len(calls):]


def drafted(studio: SimpleNamespace, film: dict[str, Any]) -> dict[str, Any]:
    """A film shown, approved, and made on the default model; its card's take and the call's `tool_end`."""
    studio.model.script(reply(use("show_take", title="Rain", takes=[rain()])))
    message(studio.client, film["id"], "The kitchen in the rain")
    card = card_of(studio, film)
    studio.model.script(reply(use("generate_video", take="rain")), reply(say("Made.")))
    assert lock(studio, film, card, generate(card["takes"][0])).status_code == 202
    return {"card": card, "ended": ended(studio.client, film["id"])[-1]}


def test_a_film_that_names_no_model_is_drafted_on_kling_a_second_longer_cut_there_and_charged_what_its_card_said(
    studio, fal_catalog, monkeypatch,
):
    cuts: list[int] = []
    monkeypatch.setattr(board, "trimmed", lambda data, pictures: cuts.append(pictures) or (data, 0.0))
    asking(studio, True)
    film = film_with_cast(studio)
    made = drafted(studio, film)
    (shown,) = made["card"]["takes"]
    assert shown["model"] == "kling-draft" and shown["film"] is True and shown["resolution"] == "480p"
    ((endpoint, sent),) = fal_catalog.runs
    assert endpoint == KLING and int(sent["duration"]) == 11 and sent["resolution"] == "480p"
    assert cuts == [1], "the board is cut from the film as it arrives"
    assert made["ended"]["ok"] is True and made["ended"]["credits"] == pytest.approx(shown["credits"], abs=0.01)
    page = json.dumps(events(studio.client, film["id"]))
    assert "draft_id" not in page and "draft-1" not in page, "the draft's private id is never sent to the page"
    assert "draft-1" not in json.dumps(studio.model.requests[-1]["messages"]), "nor read by the agent"


def test_a_draft_is_made_in_full_quality_once_as_the_newest_media_of_its_entry(studio, fal_catalog):
    asking(studio, True)
    film = film_with_cast(studio)
    drafted(studio, film)
    other = new_project(studio.client)
    (elsewhere,) = run(studio, other, use("finish_draft", draft="@rain"))
    assert elsewhere["ok"] is False, "a draft is its own project's alone"

    (finished,) = run(studio, film, use("finish_draft", draft="rain"))
    assert finished["ok"] is True and fal_catalog.runs[-1] == (KLING_FINISH, {"draft_id": "draft-1"})
    assets = studio.client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    (entry,) = [row for row in assets if row["tag"] == "@rain"]
    assert [item["kind"] for item in entry["media"]] == ["video", "video"], "the draft stays as an earlier version"

    (again,) = run(studio, film, use("finish_draft", draft="@rain"))
    (unknown,) = run(studio, film, use("finish_draft", draft="@nothing"))
    assert again["ok"] is False and "already" in again["summary"] and unknown["ok"] is False
    assert [endpoint for endpoint, _ in fal_catalog.runs].count(KLING_FINISH) == 1
    assert "draft-1" not in json.dumps(events(studio.client, film["id"]))


def past_the_hour(studio: SimpleNamespace) -> None:
    """Put every draft's hour in the past."""
    rows = studio.store.tables["project_events"]
    for row in rows.values() if isinstance(rows, dict) else rows:
        if "draft" in row["data"]:
            row["data"]["draft"]["expires_at"] = 1


def test_a_draft_past_its_hour_is_enlarged_from_its_kept_file_once_and_the_agent_is_told(studio, fal_catalog):
    asking(studio, True)
    film = film_with_cast(studio)
    drafted(studio, film)
    past_the_hour(studio)
    (late,) = run(studio, film, use("finish_draft", draft="@rain"))
    assert late["ok"] is True, late["summary"]
    endpoint, sent = fal_catalog.runs[-1]
    assert endpoint == UPSCALE and sent["upscale_factor"] == 1080 / 480 and sent["H264_output"] is True
    assert KLING_FINISH not in [one for one, _ in fal_catalog.runs]
    assert "a little softer" in json.dumps(studio.model.requests[-1]["messages"])
    assets = studio.client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    (entry,) = [row for row in assets if row["tag"] == "@rain"]
    assert [item["kind"] for item in entry["media"]] == ["video", "video"], "the draft stays as an earlier version"
    record = studio.client.get(f"/v1/projects/{film['id']}/made-with/{entry['media'][0]['made_with']}", headers=auth("alice-token"))
    said = json.dumps(record.json())
    assert record.status_code == 200 and "draft-1" not in said and record.json()["model"] and "/" not in record.json()["model"]
    (again,) = run(studio, film, use("finish_draft", draft="@rain"))
    assert again["ok"] is False and [one for one, _ in fal_catalog.runs].count(UPSCALE) == 1


def test_last_finishes_the_newest_draft_of_a_clip_saved_nowhere(studio, fal_catalog):
    asking(studio, False)
    film = film_with_cast(studio)
    run(studio, film, use("generate_video", prompt="Rain", duration_seconds=5))
    assert 'finish_draft(draft=\\"last\\")' in json.dumps(studio.model.requests[-1]["messages"])
    run(studio, film, use("generate_video", prompt="Snow", duration_seconds=5))
    (finished,) = run(studio, film, use("finish_draft", draft="last"))
    assert finished["ok"] is True, finished["summary"]
    assert fal_catalog.runs[-1] == (KLING_FINISH, {"draft_id": "draft-2"})


def test_a_card_and_an_approval_from_before_the_film_route_had_models_are_made_on_happy_wan_as_they_were(studio, fal_catalog):
    old_take = rain(model="happy-wan", resolution="720p", aspect_ratio="9:16")
    asking(studio, True)
    film = film_with_cast(studio)
    studio.model.script(reply(use("show_take", title="Rain", takes=[old_take])))
    message(studio.client, film["id"], "The kitchen in the rain")
    # The card as it was written then: the route's name for its model, and no word of a film
    rows = studio.store.tables["project_events"]
    (row,) = [row for row in (rows.values() if isinstance(rows, dict) else rows) if row["data"].get("kind") == "take"]
    (kept,) = row["data"]["takes"]
    kept["model"] = "cinematic"
    kept.pop("film", None)
    kept["models"] = [{"id": "cinematic", "label": "Happy Wan (cinematic)", "seconds": [2, 45], "resolutions": ["480p", "720p", "1080p"]}]
    card = card_of(studio, film)
    value = generate({**card["takes"][0]})
    answer = takes.read_answer(value, card)
    assert (answer.takes[0].model, answer.takes[0].film) == ("happy-wan", True)

    studio.model.script(reply(use("generate_video", take="rain")), reply(say("Made.")))
    assert lock(studio, film, card, value).status_code == 202
    assert ended(studio.client, film["id"])[-1]["ok"] is True
    assert [endpoint for endpoint, _ in fal_catalog.runs] == [HAPPY_WAN]


def test_a_take_that_names_happy_wan_with_film_true_is_held_to_the_films_rules(studio, fal_catalog):
    asking(studio, True)
    film = film_with_cast(studio)
    named = rain(model="happy-wan", film=True, references=[{"tag": "@mara", "role": "character"}, {"tag": "@kitchen", "role": "place"}])
    face = next(row for row in studio.store.tables["assets"].values() if row["tag"] == "@mara")
    sheet = entry(studio, film, "@mara-sheet", "Mara, turnaround", {"variant_of": "@mara", "view": "sheet"})
    unplaced = {**named, "references": named["references"][:1], "beats": [{"start": 0, "end": 10, "action": "Rain runs down the glass.", "camera": "Wide shot", "sound": "Rain."}]}

    (refused,) = run(studio, film, use("show_take", title="Rain", takes=[unplaced]))
    assert refused["ok"] is False and "this one has none: add the place's tag with role place" in refused["summary"]

    studio.model.script(reply(use("show_take", title="Rain", takes=[named])))
    message(studio.client, film["id"], "A film on Happy Wan")
    card = card_of(studio, film)
    (take,) = card["takes"]
    assert (take["model"], take["film"], take["references"][0]["sends"]) == ("happy-wan", True, "@mara-sheet")
    studio.model.script(reply(use("generate_video", take="rain")), reply(say("Made.")))
    assert lock(studio, film, card, generate(take)).status_code == 202
    assert ended(studio.client, film["id"])[-1]["ok"] is True
    ((endpoint, sent),) = fal_catalog.runs
    sent_picture = sent["reference_image_urls"][0]
    assert endpoint == HAPPY_WAN and sheet["media"][0]["path"] in sent_picture and face["media"][0]["path"] not in sent_picture


@pytest.mark.parametrize("extra", ["voice", "clip", "pictures"])
def test_a_film_that_names_no_model_goes_to_happy_wan_for_what_kling_cannot_take_and_says_so(studio, fal_catalog, extra):
    asking(studio, False)
    film = film_with_cast(studio)
    if extra == "pictures":
        references = [f"@p{number}" for number in range(10)]
        for tag in references:
            picture_entry(studio, film["id"], tag, tag[1:])
    else:
        media_entry(studio, film["id"], "@given", "Given", {"voice": "audio", "clip": "video"}[extra], 5.0)
        references = ["@kitchen", "@given"]
    (made,) = run(studio, film, use("generate_video", prompt="Rain at the door", references=references, duration_seconds=5,
                                  model="cinematic"))
    assert made["ok"] is True, made["summary"]
    assert [endpoint for endpoint, _ in fal_catalog.runs] == [HAPPY_WAN]
    assert "so Happy Wan makes this one" in json.dumps(studio.model.requests[-1]["messages"])


def test_the_persons_own_models_make_the_video_and_the_picture_that_name_none(studio, fal_catalog):
    asking(studio, False)
    film = film_with_cast(studio)
    chosen = {"video_model": "happy-wan", "image_model": "best"}
    assert studio.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": chosen}).status_code == 200
    made = run(studio, film, use("generate_video", prompt="Mara at the door", duration_seconds=5),
               use("generate_image", prompt="The door"))
    assert [one["ok"] for one in made] == [True, True], [one["summary"] for one in made]
    assert sorted(endpoint for endpoint, _ in fal_catalog.runs) == sorted(["alibaba/happy-wan/text-to-video", "fal-ai/nano-banana-pro"])


def test_a_resolution_the_model_lacks_is_made_at_its_own_and_the_agent_is_told(studio, fal_catalog):
    asking(studio, False)
    film = film_with_cast(studio)
    (made,) = run(studio, film, use("generate_video", prompt="Rain", duration_seconds=5, resolution="1080p"))
    assert made["ok"] is True and fal_catalog.runs[-1][1]["resolution"] == "480p"
    assert "finish_draft makes it in 1080p" in json.dumps(studio.model.requests[-1]["messages"])


def test_no_line_a_model_tool_gives_the_page_names_the_provider_or_an_endpoint(studio, fal_catalog):
    asking(studio, False)
    film = film_with_cast(studio)
    calls = [
        use("fal_models", query="nothing like this at all"), use("fal_model", endpoint=KLING),
        use("fal_model", endpoint="fal-ai/nothing"), use("fal_run", endpoint=KLING, input={"prompt": "Rain", "duration": 5}),
        use("generate_video", prompt="Rain", model="fal-ai/nothing"), use("generate_image", prompt="Rain"),
        use("finish_draft", draft="@nothing"),
    ]
    run(studio, film, *calls)
    lines = [event["data"].get(key, "") for event in events(studio.client, film["id"])["events"]
             for key in ("title", "summary") if event["kind"] in ("tool_start", "tool_end")]
    assert len(lines) >= 2 * len(calls)
    for line in lines:
        assert "fal" not in line.lower() and "/" not in line, line


FEW = "someone/clip/text-to-video"


def test_a_model_of_a_few_lengths_is_made_at_the_next_one_up_and_a_take_is_sent_back_to_be_retimed(studio, fal_catalog, monkeypatch):
    monkeypatch.setitem(scripted_fal.ENDPOINTS, FEW, {
        "entry": ("Clip", "text-to-video", "", "active"), "price": (0.05, "seconds"),
        "schema": ({"prompt": scripted_fal.PROMPT, "duration": {"type": "string", "enum": ["4s", "6s", "8s"]}}, ["prompt"],
                   {"video": scripted_fal.FILE}),
    })
    asking(studio, False)
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    monkeypatch.setattr(studio.sessions, "fal", lambda: studio.agent.generator)
    chosen = studio.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": {"video_model": FEW}})
    assert chosen.status_code == 200, chosen.text
    (made,) = run(studio, film, use("generate_video", prompt="Rain", duration_seconds=7))
    assert made["ok"] is True, made["summary"]
    assert fal_catalog.runs[-1] == (FEW, {"prompt": "Rain", "duration": "8s"})

    short = rain(model="", duration_seconds=7, references=[], beats=[{**rain()["beats"][0], "end": 7, "action": "Rain runs."}])
    (shown,) = run(studio, film, use("show_take", title="Rain", takes=[short]))
    assert shown["ok"] is False and "to 8 seconds" in shown["summary"]


def test_a_draft_made_from_a_first_frame_through_fal_run_is_finished_too(studio, fal_catalog):
    asking(studio, False)
    film = film_with_cast(studio)
    (made,) = run(studio, film, use(
        "fal_run", endpoint=KLING_FRAME, input={"prompt": "Rain", "duration": 5, "resolution": "480p"},
        references={"start_image_url": ["@kitchen"]}, save_to={"section": "Shots", "name": "Pour", "tag": "@pour"},
    ))
    assert made["ok"] is True, made["summary"]
    assert 'finish_draft(draft=\\"@pour\\")' in json.dumps(studio.model.requests[-1]["messages"])
    (finished,) = run(studio, film, use("finish_draft", draft="@pour"))
    assert finished["ok"] is True, finished["summary"]
    assert fal_catalog.runs[-1] == (KLING_FINISH, {"draft_id": "draft-1"})


def test_a_draft_and_its_full_quality_film_are_cut_by_the_same_pictures_and_the_agent_is_told_a_film_came_shorter(
    studio, fal_catalog, monkeypatch,
):
    cuts: list[int] = []
    monkeypatch.setattr(board, "trimmed", lambda data, pictures: cuts.append(pictures) or (data, 2.0))
    asking(studio, False)
    film = film_with_cast(studio)
    run(studio, film, use("generate_video", prompt="Rain", references=["@mara", "@kitchen"], duration_seconds=5,
                          save_to={"section": "Shots", "name": "Rain", "tag": "@rain"}))
    assert "about 2 seconds shorter than asked" in json.dumps(studio.model.requests[-1]["messages"])
    run(studio, film, use("finish_draft", draft="@rain"))
    assert cuts == [2, 2]


def test_a_seedance_card_is_priced_by_its_tokens_and_not_where_a_reference_clip_changes_them():
    take = takes.read_take(rain(model="bytedance/seedance-2.6/reference-to-video", resolution="720p", aspect_ratio="9:16"))
    price = Price(0.01, "1000 token")
    assert takes.quote(take, lambda endpoint: price, 0.0, True)[2] == pytest.approx(0.01 * 216.0, rel=0.01)
    assert takes.quote(take, lambda endpoint: price, 3.0, True)[2] is None


def test_two_drafts_run_at_once_are_held_at_what_they_cost_not_at_the_price_of_full_quality(studio, fal_catalog):
    asking(studio, True)
    film = film_with_cast(studio)
    # Longer together than one generation, so they stay two takes
    long = {"duration_seconds": 25, "beats": [{**rain()["beats"][0], "end": 25}]}
    both = [rain(**long), rain(take_id="snow", title="Snow", save_to={"section": "Shots", "name": "Snow", "tag": "@snow"}, **long)]
    studio.model.script(reply(use("show_take", title="Weather", takes=both)))
    message(studio.client, film["id"], "The kitchen in two weathers")
    card = card_of(studio, film)
    studio.store.profiles[ALICE.id]["credits"] = int(card["takes"][0]["credits"] * 2.3)
    studio.model.script(reply(use("generate_video", take="rain"), use("generate_video", take="snow")), reply(say("Made.")))
    value = {"action": "generate", "takes": card["takes"], "approve": ["rain", "snow"]}
    assert lock(studio, film, card, value).status_code == 202
    assert [one["ok"] for one in ended(studio.client, film["id"])[-2:]] == [True, True]


def kling_film(**changed: Any) -> dict[str, Any]:
    """A take that names no model, on the film route, with the kitchen as its place."""
    return rain(**{"model": "", "film": True, **changed})


def test_a_six_second_film_on_kling_draft_with_no_staging_is_thin():
    written = rain(model="kling-draft", film=True, duration_seconds=6, references=[], beats=[
        {"start": 0, "end": 6, "action": "Rain runs down the glass.", "camera": "Wide shot", "sound": "Rain."},
    ])
    film = takes.thin(takes.read_take(written), [])
    plain = takes.thin(takes.read_take({**written, "film": False}), [])
    assert film is not None and "staging" in film
    assert "staging" not in (plain or ""), "a plain video of six seconds is judged by its shot alone"


@pytest.mark.parametrize("card", ["the same", "a later one"])
def test_a_take_like_a_kling_film_stays_a_film_on_kling_and_goes_to_happy_wan_for_a_recording(studio, card):
    asking(studio, True)
    film = film_with_cast(studio)
    media_entry(studio, film["id"], "@given", "Given", "audio", 5.0)
    chosen = {"video_model": "happy-wan"}
    # Long enough that the card's takes are not one take's worth together
    first = kling_film(model="kling-draft", resolution="480p", duration_seconds=30, beats=[{**rain()["beats"][0], "end": 30}])
    again = {"take_id": "again", "like": "rain"}
    voiced = {"take_id": "voiced", "like": "rain", "references": [{"tag": "@kitchen", "role": "place"}, {"tag": "@given", "role": "voice"}]}
    assert studio.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": chosen}).status_code == 200
    if card == "the same":
        calls = [use("show_take", title="Rain", takes=[first, again, voiced])]
    else:
        calls = [use("show_take", title="Rain", takes=[first]), use("show_take", title="Rain", takes=[again, voiced])]
    for call in calls:
        studio.model.script(reply(call))
        message(studio.client, film["id"], "The kitchen in the rain")
    shown = {take["take_id"]: take for take in card_of(studio, film)["takes"]}
    assert (shown["again"]["model"], shown["again"]["film"]) == ("kling-draft", True), "not on the person's own model"
    assert (shown["voiced"]["model"], shown["voiced"]["film"]) == ("happy-wan", True)
    studio.model.script(reply(say("Done.")))
    message(studio.client, film["id"], "Thanks")
    said = json.dumps(studio.model.requests[-1]["messages"])
    assert "A recorded voice needs it" in said or "so Happy Wan makes this one" in said
    assert "finish_draft" not in said and "has no 480p" not in said, "nothing about a resolution nobody asked for"


def test_a_45_second_film_on_kling_is_refused_once_and_shown_after_a_call_that_gives_only_what_changes(studio):
    asking(studio, True)
    film = film_with_cast(studio)
    shot = lambda start, end, action: {"start": start, "end": end, "action": action, "camera": "Wide shot, 24mm", "sound": "Rain."}
    long = kling_film(duration_seconds=45, beats=[
        shot(0, 15, "Rain runs down the glass."), shot(15, 30, "The lamp sways."), shot(30, 45, "The lamp goes out."),
    ])
    studio.model.script(
        reply(use("show_take", title="Rain", takes=[long])),
        reply(use("show_take", title="Rain", takes=[{"take_id": "rain", "duration_seconds": 43, "beats": [
            {"start": 30, "end": 43},
        ]}])),
    )
    message(studio.client, film["id"], "Forty five seconds of rain")
    refused, shown = ended(studio.client, film["id"])[-2:]
    assert refused["ok"] is False and "duration_seconds 43" in refused["summary"] and "take_id" in refused["summary"]
    assert shown["ok"] is True, shown["summary"]
    (take,) = card_of(studio, film)["takes"]
    assert (take["model"], take["duration_seconds"]) == ("kling-draft", 43)
    assert [(beat["start"], beat["end"], beat["action"]) for beat in take["beats"]] == [
        (0, 15, "Rain runs down the glass."), (15, 30, "The lamp sways."), (30, 43, "The lamp goes out."),
    ]


SHORT = "someone/short/reference-to-video"


def test_a_model_that_takes_2500_characters_refuses_a_long_take_says_so_and_refuses_the_cards_edit(studio, fal_catalog, monkeypatch):
    monkeypatch.setitem(scripted_fal.ENDPOINTS, SHORT, {
        "entry": ("Brief", "text-to-video", "", "active"), "price": (0.05, "seconds"),
        "schema": ({"prompt": {"type": "string", "maxLength": 2500}, "duration": {"type": "integer", "minimum": 2, "maximum": 15},
                    "image_urls": {"type": "array", "items": {"type": "string"}, "maxItems": 4}}, ["prompt"],
                   {"video": scripted_fal.FILE}),
    })
    asking(studio, True)
    film = film_with_cast(studio)
    monkeypatch.setattr(studio.sessions, "fal", lambda: studio.agent.generator)
    made = media_models.described(studio.agent.generator, "video", SHORT)
    assert made.prompt_characters == 2500 and "prompts of up to 2,500 characters" in media_models.limits_said(made, "video")
    short = rain(model=SHORT, references=[{"tag": "@kitchen", "role": "place"}])
    long = {**short, "beats": [{**short["beats"][0], "action": "Rain runs down the glass. " * 100}]}
    (refused,) = run(studio, film, use("show_take", title="Rain", takes=[long]))
    assert refused["ok"] is False and "2,500" in refused["summary"] and "Shorten" in refused["summary"]
    studio.model.script(reply(use("show_take", title="Rain", takes=[short])))
    message(studio.client, film["id"], "Short then")
    card = card_of(studio, film)
    (take,) = card["takes"]
    edited = {**take, "beats": [{**take["beats"][0], "action": "Rain runs down the glass. " * 100}]}
    told = studio.client.post(f"/v1/projects/{film['id']}/takes/preview", headers=auth("alice-token"),
                              json={"ui_id": card["ui_id"], "take": edited}).json()
    assert "2,500" in told["problem"]


def test_kling_counts_letters_outside_english_heavier():
    def sized(letter: str) -> takes.Take:
        return takes.read_take(rain(model="kling-draft", references=[], beats=[{**rain()["beats"][0], "action": letter * 23_000}]))

    assert media_models.counted_characters("kling-draft", "a" * 24_000) == 24_000
    assert sized("a")
    with pytest.raises(takes.Invalid, match="outside English"):
        sized("я")
    assert takes.read_take(rain(model="happy-wan", references=[], beats=[{**rain()["beats"][0], "action": "я" * 23_000}]))
