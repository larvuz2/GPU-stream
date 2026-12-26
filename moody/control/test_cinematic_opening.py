# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The page a film opens with (the cinematic skill's `development.md`): short, whole in itself, and made of calls that run.

An agent copies this page's calls and cards while a person waits, so each is
held to the schema of the tool it is for, each card is built as `show_ui`
builds it, and what the last card shows and locks is what the calls beside it
make. The page is the only one an opening reads, so it stays short and sends
the agent nowhere else before the cast is locked.
"""

from __future__ import annotations

import ast
import json
import re
from typing import Any

import jsonschema
import pytest

from agent import SPECS
from definitions import skills_directory
from media_route import STYLE_TAG, resolve
from test_api import PRICE_TALK, ended, events, fal_catalog, message, new_project, reply, say, studio, tool_results, use
from test_free import free_account
from test_genui import checked, written_cards
from test_takes import door, film_with_cast, generate, lock

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio"]

REFERENCES = skills_directory() / "cinematic" / "references"
PAGE = REFERENCES / "development.md"
# The most lines of the page, which is read whole before a film's first card
PAGE_LINES = 255
LAST_REPLY = "\n## Reply 3"
# What every picture after the key picture says beside the style picture it attaches
DOUBLE_REFERENCE = ("Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its "
                    "framing.")


def whole_calls(text: str) -> list[tuple[str, dict[str, Any]]]:
    """Every call the page writes out in a ```text block, as its tool and its arguments, however many lines it runs over."""
    calls = []
    for block in re.findall(r"```text\n(.*?)```", text, re.S):
        for written in re.split(r"\n(?=[a-z_]+\()", block):
            if not re.match(r"[a-z_]+\(", written):
                continue
            call = ast.parse(re.sub(r"=true\b", "=True", " ".join(written.split())), mode="eval").body
            assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and not call.args, written
            calls.append((call.func.id, {str(keyword.arg): ast.literal_eval(keyword.value) for keyword in call.keywords}))
    return calls


def page() -> str:
    """The page as it is written."""
    return PAGE.read_text(encoding="utf-8")


def test_the_page_is_short_and_opens_nothing_else_until_the_cast_is_locked():
    text = page()
    assert len(text.splitlines()) <= PAGE_LINES, f"an opening reads this page whole: keep it to {PAGE_LINES} lines"
    before = text[: text.index(LAST_REPLY)]
    assert not re.search(r"\b[a-z][a-z-]*\.md\b", before), "no other page is named before the references are made"
    flat = " ".join(before.split())
    assert "Until the cast is locked, open nothing else" in flat and "under a minute" in flat and "under 90 seconds" in flat
    never = flat[flat.index("never makes or does any of this unasked") : flat.index("## Reply 1")]
    for held in ("second candidate", "emotions", "props", "places", "voices", "music", "storyboards", "plan card", "subagent"):
        assert held in never, held
    assert not re.search(PRICE_TALK, text, re.I)


@pytest.mark.parametrize("name", ["development.md", "casting.md"])
def test_every_call_written_out_fits_its_tools_schema(name):
    calls = whole_calls((REFERENCES / name).read_text(encoding="utf-8"))
    assert "generate_image" in {tool for tool, _ in calls}
    for tool, arguments in calls:
        schema = SPECS[tool]["input_schema"]
        assert set(arguments) <= set(schema["properties"]), f"{tool} takes no {set(arguments) - set(schema['properties'])}"
        jsonschema.Draft202012Validator(schema).validate(arguments)
        assert set(arguments.get("save_to", {})) <= set(SPECS["generate_image"]["input_schema"]["properties"]["save_to"]["properties"])


def test_a_reference_is_kept_approved_with_what_it_is_in_the_call_that_makes_it():
    kept = {arguments["save_to"].get("tag"): arguments["save_to"]
            for _, arguments in whole_calls((REFERENCES / "casting.md").read_text(encoding="utf-8")) if "save_to" in arguments}
    sheets = [entry for entry in kept.values() if entry.get("metadata", {}).get("view") == "sheet"]
    assert sheets and all(entry["status"] == "approved" and entry["metadata"]["variant_of"] for entry in sheets)
    (emotions,) = (entry for entry in kept.values() if entry.get("metadata", {}).get("view") == "expression")
    assert emotions["tag"] == f"{emotions['metadata']['variant_of']}-emotions", "one picture holds every feeling"


def test_the_first_reply_reads_what_is_trending_then_shows_the_key_picture_beside_the_brief_and_the_look_card():
    text = page()
    first = text[text.index("## Reply 1") : text.index("## Reply 2")]
    *reads, (tool, key) = whole_calls(first)
    assert {read for read, _ in reads} == {"treg_call"}, "nothing else is called before the picture"
    assert tool == "generate_image" and key["save_to"]["tag"] == STYLE_TAG and key["resolution"] == "1K", "one quick picture, no more"
    assert first.index("generate_image(") < first.index('"look_picker"'), "shown before it is asked"
    brief, look, _ = written_cards(PAGE)
    assert not {"submit", "waits", "media"} & brief.keys(), "the brief is read and never asks"
    assert look["waits"] is True and look["submit"]
    picker = look["components"]
    assert picker["type"] == "look_picker" and picker["styles"][:2] == ["mf-hyperreal", "mf-3d"] and 5 <= len(picker["styles"]) <= 7
    assert key["save_to"]["description"].startswith("Hyper-realistic"), "the picture is in the style the card opens on"
    for card in (brief, look):
        checked(card)


def test_the_film_card_shows_and_locks_what_the_calls_beside_it_make_at_1k():
    text = page()
    made = [arguments for tool, arguments in whole_calls(text) if tool == "generate_image"]
    assert made and all("model" not in one and one["resolution"] == "1K" and "count" not in one for one in made), "one of each"
    key, *faces = made
    look_line = key["save_to"]["description"]
    assert key["save_to"]["tag"] == STYLE_TAG and "references" not in key and look_line in key["prompt"]
    for face in faces:
        assert face["references"] == [STYLE_TAG] and face["scene"] == "none"
        assert DOUBLE_REFERENCE in face["prompt"] and look_line in face["prompt"], "the style is attached and said"

    brief, _, film = written_cards(PAGE)
    checked(film)
    shown = [one["tag"] for one in film["media"]]
    assert film["approves"] == shown and film["waits"] is True, "the button locks every picture the card shows"
    others = set(re.findall(r"`(@[a-z-]+)`", text[text.index("calls go beside them") : text.index("**The card** is")]))
    assert set(shown) == {one["save_to"]["tag"] for one in made} | others, "every picture shown is made in the same message"
    parts, asked = brief["components"]["children"][-1]["children"], json.dumps(film["components"])
    assert 3 <= len(parts) <= 5 and all(json.dumps(part) in asked for part in parts), "the story is told again in the same lines"

    (again,) = (arguments for tool, arguments in whole_calls(text) if tool == "media_route")
    plan = resolve(**{key: value for key, value in again.items() if key != "intent"}, intent=again["intent"])
    assert again["developed"] is True and set(again["media"]["cast"]) | {again["media"]["style"]} == set(shown)
    assert plan["route"] != "development" and "places" in plan, "nothing is approved between the lock and the take"


def test_only_a_held_video_is_a_clip_from_the_key_picture_and_every_other_film_goes_straight_to_its_references():
    third = page()[page().index(LAST_REPLY) :]
    usual, held = third.split("Where the state says one short clip with sound is held for them")
    assert "a character sheet for" in " ".join(usual.split()) and "show_take(" not in usual, "no separate first shot"
    ((tool, shot),) = whole_calls(held)
    (take,) = shot["takes"]
    assert tool == "show_take" and "model" not in take and "film" not in take
    assert take["references"] == [{"tag": STYLE_TAG, "role": "frame", "note": "The first frame"}]
    assert take["duration_seconds"] == 10 and len(take["beats"]) == 1 and take["beats"][0]["sound"]
    assert "before any sheet, place, or score" in " ".join(held.split()) and "with no more video" in " ".join(held.split())


def test_the_cards_written_out_are_calls_show_ui_takes():
    for card in written_cards(PAGE):
        jsonschema.Draft202012Validator(SPECS["show_ui"]["input_schema"]).validate(card)
        assert set(card) <= set(SPECS["show_ui"]["input_schema"]["properties"])


def test_a_held_video_is_the_key_picture_moving_with_no_sheet_or_place(studio):
    film = new_project(studio.client, style="mf-photoreal")["id"]
    calls = whole_calls(page())
    key = next(arguments for tool, arguments in calls if tool == "generate_image")
    shot = next(arguments for tool, arguments in calls if tool == "show_take")
    plan, picture, shown = use("media_route", intent="film", seconds=90), use("generate_image", **key), use("show_take", **shot)
    studio.agent.takes_first = True
    studio.model.script(reply(plan), reply(picture), reply(say("1. A storm.\n2. A dog.\n3. A boat."), shown))
    message(studio.client, film, "A short drama about a lighthouse keeper")
    told = tool_results(studio.model.requests[-1])
    assert not told[picture["id"]].get("is_error"), told[picture["id"]]
    cards = [event["data"] for event in events(studio.client, film)["events"] if event["kind"] == "ui"]
    (take,) = cards[-1]["takes"]
    assert take["take_id"] == "first-shot" and take["duration_seconds"] == 10 and take["references"][0]["role"] == "frame"

    before = len(studio.fal.calls)
    made = use("generate_video", take="first-shot")
    studio.model.script(reply(made), reply(say("It moves.")))
    assert lock(studio, {"id": film}, cards[-1], generate(shot["takes"][0])).status_code == 202
    ended(studio.client, film)
    told = tool_results(studio.model.requests[-1])[made["id"]]
    ((_, sent),) = studio.fal.calls[before:]
    assert not told.get("is_error") and sent["duration"] in (10, "10") and any("url" in name for name in sent), (told, sent)


@pytest.mark.parametrize("planned", [{"developed": True}, {"direct": True}], ids=["after the lock", "a ready script"])
def test_a_film_with_no_held_video_goes_from_its_sheets_to_the_films_take_with_no_first_shot(studio, planned):
    studio.agent.takes_first = True
    film = film_with_cast(studio)["id"]
    plan = use("media_route", intent="film", seconds=10, **planned)
    sheet = use("generate_image", prompt="Mara's character sheet, three views on a plain ground.", resolution="1K",
                save_to={"section": "Cast", "name": "Mara sheet", "tag": "@mara-sheet",
                         "metadata": {"variant_of": "@mara", "view": "sheet"}})
    shown = use("show_take", title="The knock", takes=[door(model="cinematic")])
    studio.model.script(reply(plan), reply(sheet), reply(say("1. A knock.\n2. She opens the door."), shown), reply(say("Done.")))
    message(studio.client, film, "Mara hears a knock at night in her kitchen: 10 seconds, painterly 2D, vertical.")
    told = tool_results(studio.model.requests[-1])
    cards = [event["data"] for event in events(studio.client, film)["events"] if event["kind"] == "ui"]
    assert not told[sheet["id"]].get("is_error") and [[take["take_id"] for take in card["takes"]] for card in cards] == [["door"]], (told, cards)


def test_a_new_free_account_goes_from_an_idea_to_its_moving_shot_and_then_to_the_plans(studio, fal_catalog):
    """The first visit in one piece: the picture, the shot made from it with sound, and the card that offers what comes next."""
    free_account(studio)
    film = new_project(studio.client, style="mf-photoreal")["id"]
    studio.agent.takes_first = True
    calls = whole_calls(page())
    key = next(arguments for tool, arguments in calls if tool == "generate_image")
    shot = next(arguments for tool, arguments in calls if tool == "show_take")
    plan, picture, shown = use("media_route", intent="film", seconds=90), use("generate_image", **key), use("show_take", **shot)
    studio.model.script(reply(plan), reply(picture), reply(say("1. A storm.\n2. A dog.\n3. A boat."), shown))
    message(studio.client, film, "A short drama about a lighthouse keeper")
    assert "one short clip with sound" in json.dumps(studio.model.requests[0]["messages"]), "the state says what is held"
    cards = [event["data"] for event in events(studio.client, film)["events"] if event["kind"] == "ui"]
    (take,) = cards[-1]["takes"]
    assert (take["model"], take["resolution"], take["duration_seconds"]) == ("kling-draft", "480p", 10)

    made = use("generate_video", take="first-shot")
    studio.model.script(reply(made), reply(say("It moves.")))
    assert lock(studio, {"id": film}, cards[-1], generate(take)).status_code == 202
    ended(studio.client, film)
    told = tool_results(studio.model.requests[-1])[made["id"]]
    assert not told.get("is_error"), told
    endpoint, sent = fal_catalog.runs[-1]
    assert "kling" in endpoint and sent["resolution"] == "480p" and any("image" in name for name in sent), (endpoint, sent)

    more = use("generate_video", prompt="The next scene, the boat in the storm.", duration_seconds=5)
    studio.model.script(reply(more), reply(say("The next scene opens with a plan.")))
    message(studio.client, film, "Now the next scene")
    ended(studio.client, film)
    stopped = [event["data"] for event in events(studio.client, film)["events"] if event["kind"] == "error"]
    assert stopped and stopped[-1]["limit"] == "plan", stopped
