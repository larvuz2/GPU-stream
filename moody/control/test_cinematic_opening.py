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
from test_api import PRICE_TALK
from test_genui import checked, written_cards

REFERENCES = skills_directory() / "cinematic" / "references"
PAGE = REFERENCES / "development.md"
# The most lines of the page, which is read whole before a film's first card
PAGE_LINES = 230
LAST_REPLY = "\n## Reply 3"
# What every picture after the key picture says beside the style picture it attaches
DOUBLE_REFERENCE = ("Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its "
                    "framing.")
# The fields of `save_to` and `show_ui` that lock a picture and say what it is
SAVED = frozenset(SPECS["generate_image"]["input_schema"]["properties"]["save_to"]["properties"])
LOCKING = "approves" in SPECS["show_ui"]["input_schema"]["properties"]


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
    assert "Until the cast is locked, open nothing else" in flat and "under 45 seconds" in flat and "under 90 seconds" in flat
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
        kept = set(arguments.get("save_to", {}))
        assert kept - SAVED <= {"status", "metadata"}, f"{tool} keeps no {kept - SAVED}"


@pytest.mark.skipif(not {"status", "metadata"} <= SAVED, reason="save_to does not take a status and metadata in this tree")
def test_a_reference_is_kept_approved_with_what_it_is_in_the_call_that_makes_it():
    kept = {arguments["save_to"].get("tag"): arguments["save_to"]
            for _, arguments in whole_calls((REFERENCES / "casting.md").read_text(encoding="utf-8")) if "save_to" in arguments}
    sheets = [entry for entry in kept.values() if entry.get("metadata", {}).get("view") == "sheet"]
    assert sheets and all(entry["status"] == "approved" and entry["metadata"]["variant_of"] for entry in sheets)
    (emotions,) = (entry for entry in kept.values() if entry.get("metadata", {}).get("view") == "expression")
    assert emotions["tag"] == f"{emotions['metadata']['variant_of']}-emotions", "one picture holds every feeling"


def test_the_first_reply_is_a_brief_to_read_and_the_look_card_with_no_picture():
    text = page()
    first = text[text.index("## Reply 1") : text.index("## Reply 2")]
    assert not whole_calls(first), "nothing is made before the look is picked"
    brief, look, _ = written_cards(PAGE)
    assert not {"submit", "waits", "media"} & brief.keys(), "the brief is read and never asks"
    assert look["waits"] is True and look["submit"]
    picker = look["components"]
    assert picker["type"] == "look_picker" and picker["styles"][:2] == ["mf-hyperreal", "mf-3d"] and 5 <= len(picker["styles"]) <= 7
    for card in (brief, look):
        checked(card)


def test_the_film_card_shows_and_locks_what_the_calls_beside_it_make_on_quick():
    text = page()
    made = [arguments for tool, arguments in whole_calls(text) if tool == "generate_image"]
    assert made and all(one["model"] == "quick" and "count" not in one for one in made), "one of each, in seconds"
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


@pytest.mark.skipif(not LOCKING, reason="show_ui does not take the tags its button approves in this tree")
def test_the_cards_written_out_are_calls_show_ui_takes():
    for card in written_cards(PAGE):
        jsonschema.Draft202012Validator(SPECS["show_ui"]["input_schema"]).validate(card)
        assert set(card) <= set(SPECS["show_ui"]["input_schema"]["properties"])
