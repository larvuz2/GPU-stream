# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A video shown as a take before it is made: the take's checks, its prompt per family, and the rule that holds the tools to it.

The first tests read `takes.py` alone. The rest run on the fakes of
`test_api.py` and `test_own_loop.py`: the agent shows a take card, the person
answers it as the page does (a message that locks the card in with the edited
takes), and the video tools are held to what was approved, on both loops.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Any

import pytest

import takes
from agent import MADE_ITEMS, TAKE_FIRST, TAKE_SETTING, credits_said, replace_tags
from generation import KLING, VIDEO_MODELS, VIDEO_PRESETS
from test_api import ALICE, auth, ended, events, fal_catalog, message, new_project, picture_entry, reply, said, say, studio, use
from test_own_loop import moody, on, stand_in
from models import CLAUDE_SDK, MOODY

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["fal_catalog", "moody", "studio"]

NAMES = {"@mara": "Mara", "@kitchen": "Mara's kitchen at night"}


def door(**changed: Any) -> dict[str, Any]:
    """A ten-second take of Mara at the kitchen door, in three beats, as the agent writes one."""
    return {
        "take_id": "door",
        "title": "Mara hears the knock",
        "model": "standard",
        "duration_seconds": 10,
        "aspect_ratio": "9:16",
        "references": [{"tag": "@mara", "role": "character"}, {"tag": "@kitchen", "role": "place"}],
        "beats": [
            {"start": 0, "end": 3, "action": "@mara freezes at the counter of @kitchen, her thumb on the locket.",
             "camera": "Insert, 100mm macro, locked off", "sound": "A hard knock at the door."},
            {"start": 3, "end": 7, "action": "She turns her head toward the door; her hand closes on the locket.",
             "camera": "Medium close-up, 50mm, slow push-in", "sound": ""},
            {"start": 7, "end": 10, "action": "@mara crosses the kitchen to the door and stops with her hand on the latch.",
             "camera": "Wide shot, 24mm, slow pan right", "sound": 'Mara, quietly: "Who is it?"'},
        ],
        "standing": {"look": "Painterly 2D animation, thick gouache, warm lamplight against a cold blue window."},
        **changed,
    }


def test_a_take_is_held_to_a_timeline_that_covers_its_length_with_no_gap_or_overlap():
    assert takes.read_take(door()).duration_seconds == 10
    beats = door()["beats"]

    def refused(**changed: Any) -> str:
        with pytest.raises(takes.Invalid) as invalid:
            takes.read_take(door(**changed))
        return invalid.value.message

    gap = copy.deepcopy(beats)
    gap[1]["start"] = 3.5
    assert refused(beats=gap) == "There is a gap from 3s to 3.5s before beat 2."
    overlap = copy.deepcopy(beats)
    overlap[2]["start"] = 6
    assert refused(beats=overlap) == "Beat 3 starts at 6s, inside beat 2, which ends at 7s."
    short = copy.deepcopy(beats)
    short[2]["end"] = 9
    assert refused(beats=short) == "The beats end at 9s and the take runs 10s: the last beat ends at 10s."
    late = copy.deepcopy(beats)
    late[0]["start"] = 1
    assert refused(beats=late) == "The first beat starts at 0, not 1s."
    assert refused(beats=[]) == "A take has at least one beat."
    assert "a beat is at least 0.5s" in refused(beats=[{**beats[0], "end": 0.2}, {**beats[1], "start": 0.2, "end": 10}])
    stranger = copy.deepcopy(beats)
    stranger[1]["action"] = "@jonas waits outside."
    assert "names @jonas, which is not among the take's references" in refused(beats=stranger)
    assert "runs a whole number of seconds, 4 to 30 on Seedance 2.5" in refused(duration_seconds=40)
    assert "runs a whole number of seconds, 2 to 45 on cinematic" not in refused(duration_seconds=40, model="cinematic", beats=beats)
    assert takes.read_take(door()).standing_text("avoid") == takes.STANDING_DEFAULTS["avoid"], "a paragraph left out is the house's"


def test_a_take_is_assembled_as_a_timed_shot_list_for_seedance_and_happy_wan_and_as_one_paragraph_for_another_endpoint():
    take = takes.read_take(door())
    defaults = takes.STANDING_DEFAULTS
    assert takes.family_for("standard") is takes.TIMED and takes.family_for("cinematic") is takes.TIMED
    assert takes.family_for(VIDEO_MODELS["fast"][1]) is takes.TIMED and takes.family_for("kling/v4/text-to-video") is takes.PARAGRAPH
    assert takes.assemble(take, NAMES) == (
        "[MARA HEARS THE KNOCK - 10s - 3 SHOTS]\n\n"
        "REFERENCES\n@mara - Mara (character).\n@kitchen - Mara's kitchen at night (place).\n\n"
        "LOOK\nPainterly 2D animation, thick gouache, warm lamplight against a cold blue window.\n\n"
        f"CAMERA\n{defaults['camera']}\n\n"
        f"ACTING\n{defaults['acting']}\n\n"
        "SHOTS\n"
        "1. [0-3s] Insert, 100mm macro, locked off. @mara freezes at the counter of @kitchen, her thumb on the locket.\n"
        "2. [3-7s] Medium close-up, 50mm, slow push-in. She turns her head toward the door; her hand closes on the locket.\n"
        "3. [7-10s] Wide shot, 24mm, slow pan right. @mara crosses the kitchen to the door and stops with her hand on the latch.\n\n"
        'SOUND\n[0-3s] A hard knock at the door.\n[7-10s] Mara, quietly: "Who is it?"\n\n'
        f"CONSTRAINTS\n{defaults['continuity']} {defaults['avoid']}"
    )
    other = takes.read_take(door(model="kling/v4/text-to-video"))
    assert takes.assemble(other, NAMES) == (
        f"Painterly 2D animation, thick gouache, warm lamplight against a cold blue window. {defaults['camera']} {defaults['acting']} "
        "From 0 to 3 seconds (Insert, 100mm macro, locked off): @mara freezes at the counter of @kitchen, her thumb on the "
        "locket. Sound: A hard knock at the door. "
        "Then, from 3 to 7 seconds (Medium close-up, 50mm, slow push-in): She turns her head toward the door; her hand "
        "closes on the locket. "
        "Then, from 7 to 10 seconds (Wide shot, 24mm, slow pan right): @mara crosses the kitchen to the door and stops "
        'with her hand on the latch. Sound: Mara, quietly: "Who is it?" '
        f"{defaults['continuity']} Avoid: {defaults['avoid']}\n\n"
        "@mara - Mara (character). @kitchen - Mara's kitchen at night (place)."
    )
    edited = door()
    edited["beats"][1]["action"] = "She turns her head slowly toward the door."
    assert takes.content_hash(takes.read_take(edited), NAMES) != takes.content_hash(take, NAMES), "a word changed is another take"
    assert takes.content_hash(takes.read_take(door(title="Another name")), NAMES) != takes.content_hash(take, NAMES)
    assert takes.content_hash(takes.read_take(door()), NAMES) == takes.content_hash(take, NAMES)
    noted = door(references=[{"tag": "@mara", "role": "character", "note": "Facial features only"}, {"tag": "@kitchen", "role": "place"}])
    assert "REFERENCES\n@mara - Mara (character). Facial features only.\n@kitchen" in takes.assemble(takes.read_take(noted), NAMES), (
        "what to take from a reference is said on its line"
    )


def film_with_cast(studio: SimpleNamespace) -> dict[str, Any]:
    """A film project with its look chosen, whose library has Mara and her kitchen, on an account with credits to spend."""
    film = new_project(studio.client, style="mf-hyperreal")
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    picture_entry(studio, film["id"], "@mara", "Mara")
    picture_entry(studio, film["id"], "@kitchen", "Mara's kitchen at night")
    return film


def card_of(studio: SimpleNamespace, film: dict[str, Any]) -> dict[str, Any]:
    """The newest take card of a project."""
    return [e["data"] for e in events(studio.client, film["id"])["events"] if e["kind"] == "ui" and e["data"]["kind"] == "take"][-1]


def lock(studio: SimpleNamespace, film: dict[str, Any], card: dict[str, Any], value: dict[str, Any], text: str = "") -> Any:
    """Answer a take card as the page does: a message that locks it in with the takes as the person left them."""
    return studio.client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"),
                              json={"text": text, "ui": {"ui_id": card["ui_id"], "value": value}})


def generate(take: dict[str, Any]) -> dict[str, Any]:
    """The answer of a card whose Generate was pressed with this take approved."""
    return {"action": "generate", "takes": [take], "approve": [take["take_id"]]}


def video_runs(studio: SimpleNamespace) -> list[dict[str, Any]]:
    """The arguments of every video run fal was asked for."""
    endpoints = {endpoint for pair in VIDEO_MODELS.values() for endpoint in pair}
    return [arguments for model, arguments in studio.fal.calls if model in endpoints]


def test_a_video_is_refused_before_its_take_is_approved_made_from_what_was_approved_once_and_refused_again_once_changed(studio):
    client, model, agent = studio.client, studio.model, studio.agent
    agent.takes_first = True
    film = film_with_cast(studio)

    # Asked for a video, the agent is refused until it shows the take, and nothing reaches fal
    model.script(reply(use("generate_video", prompt="Mara at the door", references=["@mara"], duration_seconds=10)), reply(say("Shown.")))
    message(client, film["id"], "Animate Mara hearing the knock")
    (refused,) = ended(client, film["id"])
    assert refused["ok"] is False and video_runs(studio) == []
    assert TAKE_FIRST in str(model.requests[-1]), "the agent is told to show the take first"

    # The card shows the take, its prompt, and its price, and ends the turn
    model.script(reply(use("show_take", title="The knock", takes=[door()])))
    message(client, film["id"], "Go on")
    card = card_of(studio, film)
    (shown,) = card["takes"]
    assert card["submit"] == "Generate" and card["waits"] is True and [item["name"] for item in card["media"]] == ["@mara", "@kitchen"]
    assert shown["headline"] == "A 10-second video on Seedance 2.5, 9:16 at 720p" and shown["family"] == "timed"
    assert shown["prompt"] == takes.assemble(takes.read_take(door()), NAMES)
    assert [reference["name"] for reference in shown["references"]] == ["Mara", "Mara's kitchen at night"]
    assert shown["credits"] == studio.sessions.price(MADE_ITEMS["video"], round(0.473 * 10, 4)), "the card's price is fal's for its units"
    assert events(client, film["id"])["events"][-1]["kind"] == "turn_end", "the card ends the turn"

    # An answer whose timeline has a gap starts nothing
    broken = door()
    broken["beats"][1]["start"] = 4
    answered = lock(studio, film, card, generate(broken))
    assert answered.status_code == 400 and "There is a gap from 3s to 4s before beat 2." in answered.json()["detail"]

    # The person edits a word and presses Generate: the turn is told to generate it, and the edited take is what is sent
    edited = door()
    edited["beats"][1]["action"] = "She turns her head slowly toward the door; her hand closes on the locket."
    model.script(reply(use("generate_video", take="door", save_to={"section": "Shots", "name": "The knock", "tag": "@knock"})),
                 reply(use("generate_video", take="door")), reply(say("Made.")))
    assert lock(studio, film, card, generate(edited)).status_code == 202
    words, _ = said(model.requests[-3])
    assert words.startswith('[The person approved the takes "door" on the card "The knock", as they edited them: call generate_video')
    (sent,) = video_runs(studio)
    labels = {"@mara": "@Image1", "@kitchen": "@Image2"}
    assert sent["prompt"] == replace_tags(takes.assemble(takes.read_take(edited), NAMES), labels) + (
        "\n\n@Image1 is Mara. @Image2 is Mara's kitchen at night."
    ), "the prompt sent is the approved take's, with the edit"
    assert (sent["duration"], sent["aspect_ratio"], sent["resolution"]) == ("10", "9:16", "720p")
    made, again = ended(client, film["id"])[-2:]
    assert made["ok"] is True and made["take"] == "door" and made["approval"]
    assert made["summary"].endswith(credits_said(shown["credits"])), "charged what the card said"
    assert again["ok"] is False and len(video_runs(studio)) == 1, "one approval makes one video"

    # The agent shows the take again changed: the old approval does not cover it
    changed = copy.deepcopy(edited)
    changed["beats"][2]["camera"] = "Wide shot, 24mm, handheld"
    model.script(reply(use("show_take", title="The knock, revised", takes=[changed])))
    message(client, film["id"], "Make the last shot handheld")
    model.script(reply(use("generate_video", take="door")), reply(say("Refused.")))
    message(client, film["id"], "Generate it")
    assert ended(client, film["id"])[-1]["ok"] is False and len(video_runs(studio)) == 1
    assert "is not approved as it stands" in str(model.requests[-1])

    # Shown again unchanged after the person approved it, it needs no second approval; pressing Generate again makes it again
    revised = card_of(studio, film)
    model.script(reply(use("generate_video", take="door")), reply(say("Made again.")))
    assert lock(studio, film, revised, generate(changed)).status_code == 202
    assert ended(client, film["id"])[-1]["ok"] is True and len(video_runs(studio)) == 2


def test_asking_for_changes_tells_the_agent_what_to_revise_and_the_takes_as_the_person_left_them(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = True
    film = film_with_cast(studio)
    model.script(reply(use("show_take", title="The knock", takes=[door()])))
    message(client, film["id"], "Animate Mara hearing the knock")
    card = card_of(studio, film)
    edited = door(duration_seconds=12)
    edited["beats"][2]["end"] = 12
    model.script(reply(say("Revising.")))
    answer = {"action": "revise", "takes": [edited], "approve": [], "note": "Slower: let her wait before she moves."}
    assert lock(studio, film, card, answer, "Slower: let her wait before she moves.").status_code == 202
    words, _ = said(model.requests[-1])
    assert '[The person asks for changes to the takes on the card "The knock": "Slower: let her wait before she moves."' in words
    assert '"duration_seconds": 12' in words and "show them again with show_take, the same take_ids" in words
    model.script(reply(use("generate_video", take="door")), reply(say("Refused.")))
    message(client, film["id"], "Go")
    assert ended(client, film["id"])[-1]["ok"] is False, "changes asked for are no approval"


def test_the_person_who_turned_asking_off_gets_videos_without_a_take_and_a_video_endpoint_through_fal_run_is_held_like_the_rest(studio, fal_catalog):
    client, model = studio.client, studio.model
    studio.agent.takes_first = True
    film = film_with_cast(studio)
    model.script(reply(use("fal_run", endpoint=VIDEO_MODELS["standard"][0], input={"prompt": "Mara", "duration": "5"})), reply(say("Refused.")))
    message(client, film["id"], "Animate Mara")
    assert ended(client, film["id"])[-1]["ok"] is False and video_runs(studio) == []

    assert client.patch("/v1/me", headers=auth("alice-token"), json={"settings": {TAKE_SETTING: True}}).status_code == 200
    model.script(reply(use("generate_video", prompt="Mara at the door", references=["@mara"], duration_seconds=5)), reply(say("Made.")))
    message(client, film["id"], "Animate Mara")
    assert ended(client, film["id"])[-1]["ok"] is True
    assert [body["image_urls"] for endpoint, body in fal_catalog.runs if endpoint == KLING], "made on the default model"


def test_the_card_previews_an_edited_take_with_the_prompt_and_price_it_would_be_sent_and_charged_at(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = True
    studio.sessions.fal_client = studio.fal
    film = film_with_cast(studio)
    model.script(reply(use("show_take", title="The knock", takes=[door()])))
    message(client, film["id"], "Animate Mara hearing the knock")
    card = card_of(studio, film)
    preview = lambda take: client.post(f"/v1/projects/{film['id']}/takes/preview", headers=auth("alice-token"),
                                       json={"ui_id": card["ui_id"], "take": take})
    longer = door(duration_seconds=12)
    longer["beats"][2]["end"] = 12
    longer["beats"][0]["action"] = "@mara freezes, the locket cold in her palm."
    answered = preview(longer).json()
    assert "1. [0-3s] Insert, 100mm macro, locked off. @mara freezes, the locket cold in her palm." in answered["prompt"]
    assert answered["credits"] == studio.sessions.price(MADE_ITEMS["video"], round(0.473 * 12, 4)) != card["takes"][0]["credits"]
    assert answered["headline"] == "A 12-second video on Seedance 2.5, 9:16 at 720p"
    assert preview(door(duration_seconds=12)).json() == {"problem": "The beats end at 10s and the take runs 12s: the last beat ends at 12s."}
    assert client.post(f"/v1/projects/{film['id']}/takes/preview", headers=auth("bob-token"),
                       json={"ui_id": card["ui_id"], "take": door()}).status_code == 404, "another person's card is not found"


def test_a_long_text_a_person_wrote_fits_whole_in_one_beat_up_to_what_the_model_takes_as_a_prompt(studio):
    written = "She crosses the wet deck, one hand on the rail, and looks back at the harbor lights. " * 90
    whole = door(duration_seconds=21, model="cinematic", resolution="1080p", references=[{"tag": "@kitchen", "role": "place"}],
                 beats=[{"start": 0, "end": 21, "action": written}])
    assert len(written) > 7000 and written.strip() in takes.assemble(takes.read_take(whole), NAMES)

    beats = door()["beats"]
    for beat in beats:
        beat["action"] = "@mara waits. " + "x" * 9000
    with pytest.raises(takes.Invalid) as refused:
        takes.read_take(door(beats=beats))
    room = takes.PROMPT_CHARACTERS - 2 * takes.REFERENCE_CHARACTERS
    assert f"may be at most {room}" in refused.value.message, "each beat is within the limit and the prompt they make is not"
    with pytest.raises(takes.Invalid) as refused:
        takes.read_takes([{**whole, "take_id": f"t{number}", "beats": [{"start": 0, "end": 21, "action": "y" * 20_000}]} for number in range(8)])
    assert str(takes.CARD_CHARACTERS) in refused.value.message

    # A card of long takes, each letter four bytes, is answered whole
    client, model = studio.client, studio.model
    film = film_with_cast(studio)
    waves = {"start": 0, "end": 21, "action": "\U0001f30a" * 20_000, "camera": "Wide shot, 24mm, locked off", "sound": "Surf."}
    long = [{**whole, "take_id": f"t{number}", "beats": [waves]} for number in range(5)]
    model.script(reply(use("show_take", title="The deck", takes=long)))
    message(client, film["id"], "Five takes")
    model.script(reply(say("Revising.")))
    answer = {"action": "revise", "takes": long, "approve": [], "note": "Slower."}
    assert lock(studio, film, card_of(studio, film), answer).status_code == 202


def test_an_approved_take_is_waited_for_by_its_pace_and_the_agent_is_told_how_long_before_it_speaks(studio, fal_catalog, monkeypatch):
    client, model, agent = studio.client, studio.model, studio.agent
    agent.takes_first = True
    film = film_with_cast(studio)
    waits: list[float] = []
    running = agent.generator.resume

    def run(handle: Any, alive: Any, limit_seconds: float) -> Any:
        waits.append(limit_seconds)
        return running(handle, alive, limit_seconds)

    monkeypatch.setattr(agent.generator, "resume", run)
    for made_by in ("happy-wan", VIDEO_PRESETS["happy-wan"].referenced):
        sharp = door(model=made_by, duration_seconds=21, resolution="1080p", references=[{"tag": "@kitchen", "role": "place"}],
                     beats=[{"start": 0, "end": 21, "action": "Rain runs down the window of @kitchen.",
                             "camera": "Wide shot, 24mm, locked off", "sound": "Rain on the glass."}])
        shown, made = use("show_take", title="The window", takes=[sharp]), use("generate_video", take="door")
        model.script(reply(shown))
        message(client, film["id"], "The kitchen in the rain")
        card = card_of(studio, film)
        model.script(reply(made), reply(say("Made.")))
        assert lock(studio, film, card, generate(sharp)).status_code == 202
        words, _ = said(model.requests[-2])
        assert "Expected to take, from when it is sent: door about 24 minutes." in words
        assert "about 24 minutes" in str(model.requests[-2]["messages"][:-1]), "the card's own answer says it too"
        started = {e["data"]["call_id"]: e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"}
        # Two such takes were measured at 1,210 to 1,370 s
        assert 1370 <= started[made["id"]]["expected_seconds"] <= 1370 * 1.2
    assert len(waits) == 2 and min(waits) > 1.9 * 1370, "both ways to name the model wait well past what was measured"


def test_a_takes_references_lead_with_the_approved_entries_and_keep_a_rejected_one_last():
    take = takes.read_take(door(references=[
        {"tag": "@mara", "role": "character"}, {"tag": "@kitchen", "role": "place"}, {"tag": "@paint", "role": "style"},
    ]))
    ordered = takes.approved_first(take, {"@mara": "rejected", "@paint": "selected"})
    assert ordered.tags() == ["@paint", "@kitchen", "@mara"], "approved, then unmarked, then rejected, a synonym read as its status"
    assert takes.approved_first(take, {}).tags() == take.tags(), "with no statuses the agent's order stands"


def test_the_card_shows_each_references_library_status_with_the_approved_first_and_names_a_rejected_one(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = True
    film = film_with_cast(studio)
    base = f"/v1/projects/{film['id']}/library"
    entries = {row["tag"]: row for row in client.get(base, headers=auth("alice-token")).json()["assets"]}
    for tag, status in (("@mara", "rejected"), ("@kitchen", "approved")):
        assert client.patch(f"{base}/{entries[tag]['id']}", headers=auth("alice-token"), json={"status": status}).status_code == 200
    model.script(reply(use("show_take", title="The knock", takes=[door()])))
    message(client, film["id"], "Animate Mara hearing the knock")
    (shown,) = card_of(studio, film)["takes"]
    assert [(reference["tag"], reference["status"]) for reference in shown["references"]] == [("@kitchen", "approved"), ("@mara", "rejected")]
    assert shown["prompt"].index("@kitchen - ") < shown["prompt"].index("@mara - "), "the prompt is sent in the card's order"
    model.script(reply(say("Noted.")))
    message(client, film["id"], "Why is Mara last?")
    assert "library entries the person rejected" in str(model.requests[-1]), "the agent is told a reference was rejected"


@pytest.mark.parametrize("loop", [CLAUDE_SDK, MOODY])
def test_a_video_waits_for_its_approved_take_on_either_loop(moody, loop):
    moody.agent.takes_first = True
    on(moody, loop)
    talk = stand_in(moody, loop)
    film = film_with_cast(moody)
    talk.script(reply(use("generate_video", prompt="Mara", references=["@mara"], duration_seconds=10)), reply(use("show_take", title="The knock", takes=[door()])))
    message(moody.client, film["id"], "Animate Mara hearing the knock")
    assert ended(moody.client, film["id"])[0]["ok"] is False and video_runs(moody) == []
    card = card_of(moody, film)
    talk.script(reply(use("generate_video", take="door")), reply(say("Made.")))
    assert lock(moody, film, card, generate(door())).status_code == 202
    assert ended(moody.client, film["id"])[-1]["ok"] is True and len(video_runs(moody)) == 1


def entry(studio: SimpleNamespace, film: dict[str, Any], tag: str, name: str, metadata: dict[str, Any] | None = None,
          facts: dict[str, Any] | None = None) -> dict[str, Any]:
    """A library entry with one picture and the metadata given, as a generation kept with `save_to` leaves one."""
    project = studio.store.tables["projects"][film["id"]]
    row, _ = studio.sessions.upsert_asset(project, "References", name, tag, "", metadata)
    return studio.sessions.store_media(project, row, b"\x89PNG picture", "image/png", f"{tag.lstrip('@')}.png", facts)


def sheet(tag: str, status: str | None = None, at: str = "2026-01-01") -> dict[str, Any]:
    """A library row that is the character sheet of `tag`, as `takes` reads one."""
    metadata = {"variant_of": tag, "view": "sheet", **({"status": status} if status else {})}
    return {"tag": f"{tag}-sheet-{at}", "metadata": metadata, "updated_at": at, "media": [{"kind": "image", "path": "p"}]}


def test_a_characters_sheet_is_the_approved_one_or_else_the_newest_and_never_a_rejected_one():
    face = {"tag": "@mara", "metadata": {}, "media": [{"kind": "image", "path": "face"}]}
    older, newer = sheet("@mara", at="2026-01-01"), sheet("@mara", at="2026-02-01")
    assert takes.sheet_of("@mara", [face]) is None, "a face alone is no sheet"
    assert takes.sheet_of("@mara", [face, older, newer]) is newer
    approved = sheet("@mara", "approved", at="2026-01-15")
    assert takes.sheet_of("@mara", [face, older, approved, newer]) is approved
    assert takes.sheet_of("@mara", [face, sheet("@mara", "rejected")]) is None
    own = {"tag": "@jonas", "metadata": {"view": "sheet"}, "media": [{"kind": "image", "path": "sheet"}]}
    assert takes.sheet_of("@jonas", [own]) is own and takes.stand_ins(["@jonas"], [own]) == {}, "a sheet that is its own entry is sent as it is"
    assert takes.stand_ins(["mara"], [face, newer]) == {"@mara": newer}, "a tag is read as the library writes it"


def test_a_cinematic_take_is_refused_a_character_without_a_sheet_a_storyboard_panel_and_no_place_and_takes_its_props_and_one_frame_it_continues_from():
    face = {"tag": "@mara", "metadata": {}, "media": [{"kind": "image", "path": "face"}]}
    kitchen = {"tag": "@kitchen", "metadata": {}, "media": [{"kind": "image", "path": "kitchen"}]}
    board = {"tag": "@board", "metadata": {}, "media": [{"kind": "image", "path": "board"}]}
    last = {"tag": "@last", "metadata": {}, "media": [{"kind": "image", "path": "last", "video_frame": {"of": "@take-1", "seconds": 9.9}}]}
    locket = {"tag": "@locket", "metadata": {}, "media": [{"kind": "image", "path": "locket"}]}
    library = [face, kitchen, board, last, locket, sheet("@mara")]
    refusal = lambda **changed: takes.cinematic_refusal(takes.read_take(door(model="cinematic", **changed)), library)
    assert refusal() is None
    assert takes.cinematic_refusal(takes.read_take(door()), [face]) is None, "another model is held to none of it"
    unsheeted = takes.cinematic_refusal(takes.read_take(door(model="cinematic")), [face, kitchen])
    assert unsheeted and "@mara has no character sheet" in unsheeted and '"variant_of": "@mara", "view": "sheet"' in unsheeted
    character, place = door()["references"]
    panel = refusal(references=[character, place, {"tag": "@board", "role": "frame"}])
    assert panel and "never sent to the video model" in panel and "into the beats" in panel
    assert refusal(references=[character, place, {"tag": "@last", "role": "frame"}]) is None, "the frame a take continues from is sent"
    assert refusal(references=[character, place, {"tag": "@locket", "role": "prop"}]) is None, "a prop's picture is sent"
    other = refusal(references=[character, place, {"tag": "@locket", "role": "other"}])
    assert other and "into the beats" in other
    nowhere = copy.deepcopy(door()["beats"])
    nowhere[0]["action"] = "@mara freezes at the counter, her thumb on the locket."
    unplaced = refusal(references=[character], beats=nowhere)
    assert unplaced and "add the place's tag with role place" in unplaced and "development.md" in unplaced
    untagged = [{**beat, "action": "She waits by the door."} for beat in door()["beats"]]
    named = refusal(references=[{"tag": "@mara-sheet-2026-01-01", "role": "character"}, place], beats=untagged)
    assert named and "name the character, @mara" in named
    assert "role character" in (refusal(references=[{"tag": "@mara", "role": "prop"}, place]) or "")


def test_a_card_of_cinematic_takes_one_generation_could_make_is_refused_as_several():
    first = takes.read_take(door(model="cinematic"))
    second = takes.read_take(door(model="cinematic", take_id="door-2"))
    refused = takes.card_refusal([first, second])
    assert refused and "show them as one take of 20 seconds" in refused
    assert takes.card_refusal([first]) is None and takes.card_refusal([takes.read_take(door()), takes.read_take(door(take_id="door-2"))]) is None
    long_first = door(model="cinematic", duration_seconds=40)
    long_first["beats"][2]["end"] = 40
    assert takes.card_refusal([takes.read_take(long_first), second]) is None, "past one generation, a film is several takes"


def test_a_cinematic_take_shows_the_character_and_sends_their_sheet_once_one_is_made(studio, fal_catalog):
    client, model = studio.client, studio.model
    studio.agent.takes_first = True
    film = film_with_cast(studio)
    face = next(row for row in studio.store.tables["assets"].values() if row["tag"] == "@mara")
    locket = entry(studio, film, "@locket", "The locket")
    cinematic = door(model="cinematic", references=[*door()["references"], {"tag": "@locket", "role": "prop"}])

    model.script(reply(use("show_take", title="The knock", takes=[cinematic])), reply(say("Making the sheet.")))
    message(client, film["id"], "Animate Mara hearing the knock")
    (refused,) = ended(client, film["id"])
    assert refused["ok"] is False and "@mara has no character sheet" in refused["summary"]
    assert not [e for e in events(client, film["id"])["events"] if e["kind"] == "ui"], "no card is shown"

    made = entry(studio, film, "@mara-sheet", "Mara, turnaround", {"variant_of": "@mara", "view": "sheet"})
    model.script(reply(use("show_take", title="The knock", takes=[cinematic])))
    message(client, film["id"], "Go on")
    card = card_of(studio, film)
    (shown,) = card["takes"]
    mara = shown["references"][0]
    assert (mara["tag"], mara["name"], mara["sends"]) == ("@mara", "Mara", "@mara-sheet"), "the card shows Mara and says her sheet is sent"
    assert all("sends" not in reference for reference in shown["references"][1:])

    model.script(reply(use("generate_video", take="door")), reply(say("Made.")))
    assert lock(studio, film, card, generate(cinematic)).status_code == 202
    assert ended(client, film["id"])[-1]["ok"] is True
    ((_, sent),) = fal_catalog.runs
    (sheet_url, place_url, prop_url) = sent["reference_image_urls"]
    assert made["media"][0]["path"] in sheet_url and face["media"][0]["path"] not in sheet_url, "the sheet is sent, never the face"
    assert "Image 1 is Mara." in sent["prompt"], "named as the character"
    assert locket["media"][0]["path"] in prop_url, "a prop is sent as itself"
