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
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import styles
import takes
from agent_base import MADE_ITEMS, TAKE_FIRST
from agent_generation import replace_tags
from agent_prompt import CLIP_STANDARD, TAKE_STANDARD
from agent_video import DETAIL_HELD, TAKE_MADE
from gates import TAKE_SETTING
from generation import KLING, VIDEO_MODELS, VIDEO_PRESETS
from guide_spec import WRITTEN_CAMERA
from test_api import ALICE, auth, ended, events, fal_catalog, message, new_project, picture_entry, reply, said, say, studio, tool_results, use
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


# A take as it was stored before a beat had a frame and a world and before staging and music: every standing paragraph
# it was shown with in full
STORED_STANDING = {
    "look": "Painterly 2D animation, thick gouache, warm lamplight against a cold blue window.",
    "camera": "One camera move a shot, named after its size and lens and done once, smoothly, at the speed written; a shot "
    "with no move is locked off. Cut only where a beat begins, as a hard cut with no dissolve, and keep the camera on one "
    "side of the line between the characters.",
    "acting": "Natural, motivated movement with weight and follow-through: the eyes lead each turn, eyelines match across "
    "cuts, and each beat is one clear action with its start and its end. Lips move only on a spoken line, in sync with it.",
    "continuity": "The same faces, bodies, costumes, props, and place as the references in every shot. Each character keeps "
    "their side of the frame, and the light stays the place's.",
    "avoid": "No music. No text, subtitles, logos, or watermarks. No morphing, melting, extra limbs or fingers, flicker, or "
    "warping. No one speaks but the characters named, and nothing happens that the beats do not say.",
}


def test_a_take_stored_before_frames_worlds_staging_and_music_assembles_to_the_same_text_so_its_approval_stands():
    stored = door(standing=STORED_STANDING)
    take = takes.read_take(stored)
    assert takes.assemble(take, NAMES) == (
        "[MARA HEARS THE KNOCK - 10s - 3 SHOTS]\n\n"
        "REFERENCES\n@mara - Mara (character).\n@kitchen - Mara's kitchen at night (place).\n\n"
        f"LOOK\n{STORED_STANDING['look']}\n\n"
        f"CAMERA\n{STORED_STANDING['camera']}\n\n"
        f"ACTING\n{STORED_STANDING['acting']}\n\n"
        "SHOTS\n"
        "1. [0-3s] Insert, 100mm macro, locked off. @mara freezes at the counter of @kitchen, her thumb on the locket.\n"
        "2. [3-7s] Medium close-up, 50mm, slow push-in. She turns her head toward the door; her hand closes on the locket.\n"
        "3. [7-10s] Wide shot, 24mm, slow pan right. @mara crosses the kitchen to the door and stops with her hand on the latch.\n\n"
        'SOUND\n[0-3s] A hard knock at the door.\n[7-10s] Mara, quietly: "Who is it?"\n\n'
        f"CONSTRAINTS\n{STORED_STANDING['continuity']} {STORED_STANDING['avoid']}"
    )
    assert takes.content_hash(take, NAMES) == "8ee83fd2f98e9043e765f2344634b61db5b6992ee0c02fb76c4a9761aec0de98"
    assert takes.content_hash(takes.read_take(take.as_data()), NAMES) == takes.content_hash(take, NAMES)


STAGING = "The kitchen: the window frame left, the door frame right, the counter between them, the lamp the key light from the left"
LIGHTING = "The key is a low warm lamp frame left; the window fills cold from the back right"
MUSIC = "0-7s: one low cello note, slow. 7-10s: it stops dead on the latch."


def written_in_full(**changed: Any) -> dict[str, Any]:
    """The door's take with every shot written in its five parts, and with its general part."""
    take = door(standing={"staging": STAGING, "lighting": LIGHTING, "music": MUSIC})
    for beat, camera, frame, action, world in zip(
        take["beats"],
        ("Insert at counter height, 100mm macro, over her left shoulder, a slow push-in from her wrist to the locket, ending sharp on it",
         "Medium close-up at eye level, 50mm, a slow push-in from her shoulder to her face, the focus racking to her eyes",
         "Wide shot from the table, 24mm, low, a slow pan right that follows her and settles on the door frame right"),
        ("Foreground, soft, the rim of a cup at the bottom left; middle, her hand large in the center; background, the door "
         "small and dim at the top right",
         "Her face fills the right third, looking right; behind her the window at the top left, soft; the counter edge "
         "crosses the bottom",
         "Table corner soft in the foreground left; she walks through the middle from left to right; the door stands tall "
         "in the right third behind her"),
        ("@mara freezes at the counter of @kitchen, her thumb stopping on the locket, her breath held, then her fingers curl",
         "Her eyes move first to the door, then her head turns after them, her hand closes on the locket, her lips part",
         "@mara crosses the kitchen to the door with three careful steps and stops with her hand resting on the latch"),
        ("Rain slides down the window from the top to the bottom, the lamp flickers, steam curls slowly to the left",
         "The curtain breathes inward behind her, a moth circles the lamp, the clock's shadow swings at its own pace",
         "The lamp light slides across the floor, rain streaks the glass, a coat on its hook sways a beat late"),
        strict=True,
    ):
        beat.update(camera=camera, frame=frame, action=action, world=world)
    take.update(changed)
    return take


def written_out() -> dict[str, Any]:
    """The door's take long enough in every part to be shown without being sent back."""
    take = written_in_full()
    for beat in take["beats"]:
        beat["world"] += " and dust drifts through the lamp light" * 20
    return take


def test_a_shots_camera_frame_action_and_world_are_one_paragraph_in_that_order_with_staging_and_music_in_both_families():
    take = takes.read_take(written_in_full())
    beat = take.beats[0]
    assert list(take.as_data()["beats"][0]) == ["start", "end", *takes.BEAT_FIELDS]
    assert takes.BEAT_FIELDS == ("camera", "frame", "action", "world", "sound")
    assert takes.STANDING_KEYS == ("look", "staging", "lighting", "camera", "acting", "continuity", "music", "avoid")
    timed = takes.assemble(take, NAMES)
    assert f"1. [0-3s] {beat.camera}. {beat.frame}. {beat.action}. {beat.world}.\n" in timed
    headings = [part.split("\n", 1)[0] for part in timed.split("\n\n")[1:]]
    assert headings == ["REFERENCES", "LOOK", "STAGING", "LIGHTING", "CAMERA", "ACTING", "SHOTS", "SOUND", "MUSIC", "CONSTRAINTS"]
    assert f"STAGING\n{STAGING}\n\nLIGHTING\n{LIGHTING}\n\n" in timed and f"MUSIC\n{MUSIC}\n\n" in timed
    paragraph = takes.assemble(takes.read_take(written_in_full(model="kling/v4/text-to-video")), NAMES)
    assert f"({beat.camera}): {beat.frame}. {beat.action}. {beat.world}. Sound:" in paragraph
    assert paragraph.index(STAGING) < paragraph.index(LIGHTING) < paragraph.index(beat.frame) < paragraph.index(f"Music: {MUSIC}") < paragraph.index("Avoid:")
    stranger = written_in_full()
    stranger["beats"][0]["world"] = "@jonas passes the window."
    with pytest.raises(takes.Invalid, match="names @jonas"):
        takes.read_take(stranger)


def test_a_take_with_music_drops_no_music_from_its_avoid_default_and_is_refused_where_it_says_elsewhere_there_is_none():
    scored = takes.read_take(written_in_full())
    assert scored.standing_text("avoid") == takes.AVOID_SCORED and "music" not in takes.AVOID_SCORED.lower()
    assert takes.read_take(door()).standing_text("avoid") == takes.AVOID_QUIET
    # A card gives the default back as it was shown: written music is not contradicted by it, and emptied music restores it
    for music, avoid, expected in ((MUSIC, takes.AVOID_QUIET, takes.AVOID_SCORED), ("", takes.AVOID_SCORED, takes.AVOID_QUIET)):
        assert takes.read_take(door(standing={"music": music, "avoid": avoid})).standing_text("avoid") == expected
    for avoid in ("No music.", "No titles, captions, speech or music.", "Without any background music."):
        with pytest.raises(takes.Invalid, match="its Avoid paragraph says no music"):
            takes.read_take(door(standing={"music": MUSIC, "avoid": avoid}))
    quiet = door(standing={"music": MUSIC})
    quiet["beats"][1]["sound"] = "A clock ticks. No speech or music."
    with pytest.raises(takes.Invalid, match="beat 2's sound says no music"):
        takes.read_take(quiet)
    for sound in ('Mara: "No music tonight."', "No one speaks over the music.", "No music until the latch clicks."):
        quiet["beats"][1]["sound"] = sound
        assert takes.read_take(quiet).says_sound()
    # A long text of nothing but the list's own connectors is read at once
    assert takes.NO_MUSIC.search("no " + "and or no a, " * 1500) is None
    silent = door(standing={"music": MUSIC})
    for beat in silent["beats"]:
        beat["sound"] = ""
    assert takes.read_take(silent).says_sound(), "a score is something heard"


def test_a_thin_take_is_told_every_shot_and_what_each_lacks_in_one_message():
    beats = [
        {"start": start, "end": start + 9, "action": "She waits.", "camera": "Medium, 50mm, locked off", "sound": "A clock."}
        for start in range(0, 45, 9)
    ]
    message = takes.thin(takes.read_take(door(model="cinematic", duration_seconds=45, beats=beats)))
    assert message is not None and message.startswith("Take door: the staging paragraph is missing")
    assert "5 shots are too few for 45 seconds: write at least 8" in message
    assert "5 of 5 shots are locked off, and at most 1 may be" in message
    for number in range(1, 6):
        assert f"shot {number} (" in message
    assert "shot 5 (36-45s) has no frame, no world, 6 words over camera, frame, action, and world where it needs at least 160" in message
    for lacked in ("the lighting paragraph is missing", "the acting paragraph is the house's",
                   "the note of @mara, @kitchen does not say who or what it is", "short of the 2065 it needs at least"):
        assert lacked in message
    assert takes.thin(takes.read_take(written_out())) is None
    assert takes.thin(takes.read_take(door(model="kling/v4/text-to-video"))) is None, "a model that reads no shot list is not held"
    moving = [{**beat, "camera": "Locked off for a second, then a slow push-in"} for beat in beats]
    assert "locked off, and" not in takes.thin(takes.read_take(door(model="cinematic", duration_seconds=45, beats=moving)))


def test_one_shot_is_one_beat_and_a_shot_of_three_seconds_needs_no_staging():
    one = [{"start": 0, "end": 3, "action": "The cat blinks.", "camera": "Close-up", "sound": "A purr."}]
    message = takes.thin(takes.read_take(door(model="cinematic", duration_seconds=3, beats=one)))
    assert message is not None and "staging" not in message and "whole prompt" not in message and "at least 72" in message


def test_a_shot_a_few_words_short_is_near_enough_and_one_well_short_is_not():
    def shot(words: int) -> takes.Take:
        written = {"camera": "Wide, 24mm, slow push-in", "frame": "A pier, near to far", "world": "Rain drifts across the lamps"}
        action = " ".join(["word"] * (words - sum(len(text.split()) for text in written.values())))
        return takes.read_take(door(model="cinematic", duration_seconds=3, beats=[{"start": 0, "end": 3, **written, "action": action, "sound": "Rain."}]))

    assert takes.thin(shot(68)) is None, "72 is the floor of three seconds"
    assert "50 words" in takes.thin(shot(50))


def test_a_take_made_of_the_persons_own_words_passes_as_it_is():
    words = " ".join(f"word{number}" for number in range(60))
    one = [{"start": 0, "end": 10, "action": words, "camera": "", "sound": "Rain."}]
    take = takes.read_take(door(beats=one))
    assert takes.thin(take) is not None
    assert takes.thin(take, [f"Make exactly this:\n{words}."]) is None
    assert takes.thin(take, ["Make me a video of a cat."]) is not None
    assert takes.thin(takes.read_take(door()), ["@mara freezes at the counter of @kitchen, her thumb on the locket."]) is not None


def test_a_take_with_a_written_camera_or_shots_that_say_it_all_in_their_action_passes():
    guide = door(model="long", standing={"camera": f"{WRITTEN_CAMERA}. Left and right are the viewer's."})
    assert takes.thin(takes.read_take(guide)) is None
    spelled = [{"start": 0, "end": 5, "action": "She turns slowly. " * 90, "camera": "Wide, 24mm, a slow push-in", "sound": "Rain."}]
    assert takes.thin(takes.read_take(door(duration_seconds=5, beats=spelled))) is None


def test_a_thin_take_is_sent_back_once_in_a_turn_and_then_shown_as_given(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = studio.agent.takes_in_full = True
    film = film_with_cast(studio)
    model.script(reply(use("show_take", title="The knock", takes=[door()])), reply(use("show_take", title="The knock", takes=[door()])))
    message(client, film["id"], "Animate Mara hearing the knock")
    first, second = ended(client, film["id"])
    assert (first["ok"], first["summary"], second["ok"]) == (False, DETAIL_HELD, True)
    told = str(model.requests[-1])
    assert "shot 1 (0-3s) has no frame, no world" in told and "shot 3 (7-10s)" in told
    assert card_of(studio, film)["takes"][0]["beats"][0]["frame"] == ""
    # Shown again with its shots unchanged, it is not judged; with a shot rewritten thin, it is held again
    model.script(reply(use("show_take", title="The knock", takes=[door(title="The knock again")])))
    message(client, film["id"], "Call it that")
    assert ended(client, film["id"])[-1]["ok"] is True
    changed = door()
    changed["beats"][0]["action"] = "@mara waits."
    model.script(reply(use("show_take", title="The knock", takes=[changed])), reply(say("Rewriting.")))
    message(client, film["id"], "Change the first shot")
    assert ended(client, film["id"])[-1]["summary"] == DETAIL_HELD


def test_what_a_take_leaves_out_comes_from_the_one_it_is_like_and_what_it_gives_empty_is_emptied():
    earlier = takes.read_take(written_in_full()).as_data()
    kept = {key: value for key, value in earlier.items() if value is not None and key != "model"}
    assert takes.filled({"take_id": "door"}, earlier) == kept, "the model is settled, not copied"
    revised = takes.filled({"take_id": "door", "standing": {"music": "", "staging": None}, "references": [{"tag": "Mara"}],
                            "beats": [{"start": 3, "sound": ""}]}, earlier)
    assert revised["standing"]["music"] == "" and revised["standing"]["staging"] == STAGING
    assert revised["references"] == [{"tag": "Mara", "role": "character", "note": ""}]
    assert [beat["sound"] for beat in revised["beats"]] == ["A hard knock at the door.", "", 'Mara, quietly: "Who is it?"']
    assert revised["beats"][1]["frame"] == earlier["beats"][1]["frame"]
    whole = [{"start": 0, "end": 10, "action": "She waits.", "camera": "Close-up"}]
    assert len(takes.filled({"take_id": "door", "beats": whole}, earlier)["beats"]) == 1, "beats that cover it are all it has"
    other = takes.filled({"take_id": "next", "beats": [{"start": 3, "action": "He waits."}]}, earlier)
    assert other["beats"] == [{"start": 3, "action": "He waits."}] and other["standing"]["lighting"] == LIGHTING
    assert "resolution" not in takes.filled({"take_id": "next", "model": "draft"}, earlier)


def test_a_revision_gives_one_shot_and_keeps_the_persons_edit_and_the_next_episode_takes_the_general_part(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = True
    film = film_with_cast(studio)
    model.script(reply(use("show_take", title="The knock", takes=[written_in_full()])))
    message(client, film["id"], "Animate Mara hearing the knock")
    edited = written_in_full(standing={"staging": STAGING, "lighting": LIGHTING, "music": ""})
    edited["beats"][2]["action"] = "@mara stays where she is."
    model.script(reply(say("Revising.")))
    answer = {"action": "revise", "takes": [edited], "approve": [], "note": "Change the first shot."}
    assert lock(studio, film, card_of(studio, film), answer).status_code == 202

    model.script(reply(use("show_take", title="The knock", takes=[{"take_id": "door", "beats": [{"start": 0, "action": "@mara looks up."}]}])))
    message(client, film["id"], "Go on")
    (shown,) = card_of(studio, film)["takes"]
    assert [beat["action"] for beat in shown["beats"]][::2] == ["@mara looks up.", "@mara stays where she is."]
    assert shown["beats"][0]["camera"] == edited["beats"][0]["camera"]
    assert shown["standing"]["music"] == "" and shown["standing"]["staging"] == STAGING, "what the person emptied stays empty"

    # The next episode and a take after it on the same card
    next_one = {"take_id": "latch", "like": "door", "title": "The latch", "beats": written_in_full()["beats"]}
    last = {"take_id": "open", "like": "latch", "title": "The door opens"}
    model.script(reply(use("show_take", title="Episode two", takes=[next_one, last])))
    message(client, film["id"], "Make the next episode")
    latch, opened = card_of(studio, film)["takes"]
    assert latch["standing"] == shown["standing"] and latch["references"] == shown["references"]
    assert opened["beats"] == latch["beats"] and opened["title"] == "The door opens" and opened["duration_seconds"] == 10

    model.script(reply(use("show_take", title="Lost", takes=[{"take_id": "new", "like": "nothing"}])), reply(say("In full then.")))
    message(client, film["id"], "Another")
    assert ended(client, film["id"])[-1]["ok"] is False and "There is no take 'nothing'" in str(model.requests[-1])


def test_after_a_thin_refusal_the_rewrite_gives_only_what_was_lacking(studio):
    client, model = studio.client, studio.model
    studio.agent.takes_first = studio.agent.takes_in_full = True
    film = film_with_cast(studio)
    lacking = {"take_id": "door", "beats": [{"start": beat["start"], "frame": "The table soft in the foreground"} for beat in door()["beats"]]}
    model.script(reply(use("show_take", title="The knock", takes=[door()])), reply(use("show_take", title="The knock", takes=[lacking])))
    message(client, film["id"], "Animate Mara hearing the knock")
    first, second = ended(client, film["id"])
    assert (first["summary"], second["ok"]) == (DETAIL_HELD, True)
    (shown,) = card_of(studio, film)["takes"]
    assert [beat["action"] for beat in shown["beats"]] == [beat["action"] for beat in door()["beats"]]
    assert shown["beats"][1]["frame"] == "The table soft in the foreground" and shown["title"] == "Mara hears the knock"


SKILL_EXAMPLES = (
    "cinematic/references/shot-writing.md",
    "cinematic/references/prompt.md",
    "storytelling/references/packed-stories.md",
)


def takes_within(value: Any) -> list[dict[str, Any]]:
    """Every object with beats in a JSON value."""
    if isinstance(value, dict):
        return [value] if "beats" in value else [take for item in value.values() for take in takes_within(item)]
    return [take for item in value for take in takes_within(item)] if isinstance(value, list) else []


def test_every_take_written_out_in_the_skills_reads_is_written_in_full_and_says_what_is_heard():
    skills = Path(__file__).resolve().parent.parent / "skills"
    missing = []
    for name in SKILL_EXAMPLES:
        path = skills / name
        if not path.is_file():
            missing.append(name)
            continue
        for block in re.findall(r"^```json\n(.*?)^```", path.read_text(encoding="utf-8"), re.DOTALL | re.MULTILINE):
            for raw in takes_within(json.loads(block)):
                take = takes.read_take(raw)
                assert takes.thin(take) is None, f"{name}: {takes.thin(take)}"
                assert take.says_sound(), f"{name}: {take.take_id} says nothing of what is heard"
                # As the default model makes it where a take names none: a film on Kling's draft, at its lengths
                film = takes.read_take({**raw, "model": raw.get("model") or "kling-draft", "film": True})
                assert takes.thin(film) is None, f"{name}: {takes.thin(film)}"
    assert not missing, f"missing: {', '.join(missing)}"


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


def test_a_video_is_refused_before_its_take_is_approved_shown_with_the_cards_look_line_made_once_and_refused_once_changed(studio):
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
    # The card names the project's look, so the prompt opens its look paragraph on that style's line
    assert card["look"]["id"] == "mf-hyperreal"
    assert shown["prompt"] == takes.assemble(takes.in_art_look(takes.read_take(door()), "mf-hyperreal"), NAMES)
    assert styles.by_id("mf-hyperreal")["look"] in shown["prompt"]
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
    assert made["credits"] == shown["credits"], "charged what the card's take was priced at"
    assert "credit" not in made["summary"] and "credits" not in json.dumps(tool_results(model.requests[1])), "and neither the page nor the agent is told"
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
        message(client, film["id"], "The kitchen in the rain, in Full HD")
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
          facts: dict[str, Any] | None = None, kind: str = "image") -> dict[str, Any]:
    """A library entry with one picture, or one video, and the metadata given, as a generation kept with `save_to` leaves one."""
    project = studio.store.tables["projects"][film["id"]]
    row, _ = studio.sessions.upsert_asset(project, "References", name, tag, "", metadata)
    content_type, extension = ("image/png", "png") if kind == "image" else ("video/mp4", "mp4")
    return studio.sessions.store_media(project, row, b"\x89PNG picture", content_type, f"{tag.lstrip('@')}.{extension}", facts)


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
    assert unplaced and "add the place's tag with role place" in unplaced
    assert "make one picture of it, in the film's style" in unplaced and "options only where the person asks" in unplaced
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


# How long a take takes, and what is offered beside a long one


def acted(seconds: int, **changed: Any) -> dict[str, Any]:
    """A take on the cinematic preset of this length, in two shots of the empty kitchen."""
    half = seconds / 2
    return door(**{
        "model": "cinematic", "duration_seconds": seconds, "references": [{"tag": "@kitchen", "role": "place"}],
        "beats": [
            {"start": 0, "end": half, "action": "Rain runs down the window of @kitchen.", "camera": "Wide shot, 24mm", "sound": "Rain."},
            {"start": half, "end": seconds, "action": "The lamp goes out.", "camera": "Close-up, 85mm", "sound": "A click."},
        ],
        **changed,
    })


def long_acted(**changed: Any) -> dict[str, Any]:
    """A 45-second film take on Happy Wan, named: Kling makes at most 43."""
    return acted(45, model="happy-wan", film=True, **changed)


def previewed(studio: SimpleNamespace, film: dict[str, Any], card: dict[str, Any], take: dict[str, Any]) -> dict[str, Any]:
    """What the card is told of a take as the person edits it."""
    return studio.client.post(f"/v1/projects/{film['id']}/takes/preview", headers=auth("alice-token"),
                              json={"ui_id": card["ui_id"], "take": take}).json()


def shown_card(studio: SimpleNamespace, film: dict[str, Any], words: str, *proposed: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The card the agent shows of these takes in answer to `words`, and what its call was answered."""
    call = use("show_take", title="The window", takes=list(proposed))
    studio.model.script(reply(call))
    message(studio.client, film["id"], words)
    studio.model.script(reply(say("Yes.")))
    card = card_of(studio, film)
    message(studio.client, film["id"], "Thanks")
    results = [
        block for request in studio.model.requests[-1]["messages"] if request["role"] == "user" and isinstance(request["content"], list)
        for block in request["content"] if block.get("type") == "tool_result" and block["tool_use_id"] == call["id"]
    ]
    return card, json.loads(results[0]["content"] if isinstance(results[0]["content"], str) else results[0]["content"][0]["text"])


@pytest.fixture
def pacing(studio, fal_catalog) -> SimpleNamespace:
    """The studio with takes shown first, fal's catalog priced for the preview, and Muse Video 2 in it."""
    studio.agent.takes_first = True
    studio.sessions.fal_client = studio.agent.generator
    return studio


def test_the_card_says_how_long_a_take_takes_and_follows_the_length_the_resolution_and_the_model(pacing):
    film = film_with_cast(pacing)
    card, _ = shown_card(pacing, film, "The kitchen in the rain", long_acted(), door(take_id="knock"))
    paced, unmeasured = card["takes"]
    assert paced["expected_minutes"] == 26 and "expected_minutes" not in unmeasured, "a model nobody measured says nothing"
    asked = lambda **changed: previewed(pacing, film, card, acted(**{"seconds": 45, **changed})).get("expected_minutes")
    assert (asked(), asked(resolution="1080p"), asked(seconds=10), asked(seconds=10, model="long")) == (26, 46, 9, 2)
    assert asked(seconds=10, model="standard") is None
    assert takes.expected_time(takes.read_take(acted(45))) == "about 26 minutes", "the agent is told the same"


def test_a_long_acted_take_is_offered_as_a_fast_first_version_the_card_switches_to_or_the_agent_writes_in_parts(pacing):
    film = film_with_cast(pacing)
    entry(pacing, film, "@walk", "The walk", kind="video")
    card, _ = shown_card(pacing, film, "The kitchen in the rain", long_acted())
    assert card["takes"][0]["fast"] == {"model": "long", "takes": 2, "expected_minutes": 2, "switch": False}, "two takes, which the agent writes"
    offered = lambda **changed: previewed(pacing, film, card, acted(**{"seconds": 20, **changed})).get("fast")
    assert offered() == {"model": "long", "takes": 1, "expected_minutes": 2, "switch": True}
    assert offered(seconds=10) is None, "a take of nine minutes is not long to wait for"
    assert offered(seconds=10, resolution="1080p") and offered(model="long") is None and offered(model="standard") is None
    clip = [*acted(20)["references"], {"tag": "@walk", "role": "other"}]
    for cannot in ({"references": clip}, {"audio": False}, {"aspect_ratio": "auto"}):
        assert offered(**cannot)["switch"] is False, f"Muse Video 2 cannot be sent {cannot} as it stands"


def test_a_take_on_the_long_preset_says_what_it_cannot_take_before_it_is_approved(pacing):
    film = film_with_cast(pacing)
    entry(pacing, film, "@walk", "The walk", kind="video")
    card, _ = shown_card(pacing, film, "The kitchen in the rain", acted(20))
    clip = acted(20, model="long", references=[*acted(20)["references"], {"tag": "@walk", "role": "other"}])
    assert "@walk is a video" in previewed(pacing, film, card, clip)["problem"]
    assert "always has sound" in previewed(pacing, film, card, acted(20, model="long", audio=False))["problem"]
    assert "9:16" in previewed(pacing, film, card, acted(20, model="long", aspect_ratio="auto"))["problem"]
    assert "problem" not in previewed(pacing, film, card, acted(20, model="long", audio=True))
    pacing.model.script(reply(use("show_take", title="The walk", takes=[clip])), reply(say("Without the clip.")))
    message(pacing.client, film["id"], "Use the walk")
    refused = ended(pacing.client, film["id"])[-1]
    assert refused["ok"] is False and "@walk is a video" in refused["summary"], "nor is it shown to approve"


def test_a_fast_version_switched_to_on_the_card_is_told_to_the_agent_as_one_and_the_full_one_as_still_to_offer(pacing):
    film = film_with_cast(pacing)
    chosen = pacing.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": {"video_model": "happy-wan"}})
    assert chosen.status_code == 200
    card, _ = shown_card(pacing, film, "The kitchen in the rain", acted(20))
    assert card["takes"][0]["model"] == "happy-wan" and card["takes"][0]["fast"]["switch"] is True
    pacing.model.script(reply(say("Making it.")))
    assert lock(pacing, film, card, generate(acted(20, model="long"))).status_code == 202
    words, _ = said(pacing.model.requests[-1])
    assert "door is a fast first version of the take you showed on happy-wan" in words and "offer the full version" in words
    assert "door about 2 minutes" in words
    pacing.model.script(reply(say("Making it.")))
    lock(pacing, film, card, generate(acted(20)))
    assert "fast first version" not in said(pacing.model.requests[-1])[0]


def test_a_resolution_nobody_asked_for_comes_down_to_720p_where_it_makes_a_take_long_and_the_agent_is_told(pacing):
    film = film_with_cast(pacing)
    card, answer = shown_card(pacing, film, "The kitchen in the rain", long_acted(resolution="1080p"), door(take_id="knock", resolution="1080p"))
    assert [take["resolution"] for take in card["takes"]] == ["720p", "1080p"], "a model nobody measured is left as it is"
    assert answer["lowered"] == {"door": "1080p"} and "They can raise it on the card" in answer["lowered_note"]
    assert answer["expected_time"] == {"door": "about 26 minutes"}

    # The person raises it on the card and asks for changes: the next card keeps what they chose
    raised = card["takes"][0] | {"resolution": "1080p"}
    pacing.model.script(reply(say("Revising.")))
    lock(pacing, film, card, {"action": "revise", "takes": [raised], "approve": [], "note": "Slower."})
    card, answer = shown_card(pacing, film, "Go on", long_acted(resolution="1080p"))
    assert card["takes"][0]["resolution"] == "1080p" and "lowered" not in answer


def test_a_kling_film_takes_card_says_its_wait_over_the_seconds_sent_and_offers_no_fast_version(pacing):
    film = film_with_cast(pacing)
    card, answer = shown_card(pacing, film, "The kitchen in the rain", acted(25))
    (take,) = card["takes"]
    assert (take["model"], take["film"]) == ("kling-draft", True)
    assert take["expected_minutes"] == 8 and answer["expected_time"] == {"door": "about 8 minutes"}, "26 s are sent: the board's one too"
    assert "fast" not in take


def test_a_kling_take_is_never_brought_down_to_a_resolution_it_does_not_make(pacing, monkeypatch):
    monkeypatch.setattr(takes, "LONG_WAIT", 0)
    film = film_with_cast(pacing)
    card, answer = shown_card(pacing, film, "The kitchen in the rain", acted(20, model="kling", resolution="1080p"))
    assert card["takes"][0]["resolution"] == "1080p" and "lowered" not in answer


def test_a_resolution_the_person_asked_for_or_that_costs_no_long_wait_stays(pacing):
    film = film_with_cast(pacing)
    card, answer = shown_card(pacing, film, "The kitchen in the rain", acted(6, model="happy-wan", resolution="1080p"))
    assert card["takes"][0]["resolution"] == "1080p" and "lowered" not in answer, "eight minutes is no long wait"
    pacing.model.script(reply(say("Claro.")))
    message(pacing.client, film["id"], "Hazla en alta resolución")
    card, answer = shown_card(pacing, film, "Go on", long_acted(resolution="1080p"))
    assert card["takes"][0]["resolution"] == "1080p" and "lowered" not in answer


@pytest.mark.parametrize("words", [
    "in 1080p please", "1920x1080", "Make it Full HD", "en 4K", "4k!", "in high resolution", "the highest quality you have",
    "alta resolución", "Máxima calidad", "con la mejor calidad", "em alta resolução", "en haute définition", "in hoher Auflösung",
    "massima qualità", "в высоком качестве", "高画質で", "高清",
])
def test_words_that_ask_for_a_sharper_video_are_heard(words):
    assert takes.asks_sharper(["A film about a lighthouse", words])


@pytest.mark.parametrize("words", ["720p is fine", "a film in 45 seconds", "a high tower at night", "10800 lights", "she resolves to leave", "calidad normal"])
def test_words_that_ask_for_nothing_sharper_are_not(words):
    assert not takes.asks_sharper([words])


def test_a_finished_video_comes_back_with_what_to_do_now_show_it_name_one_flaw_and_repair_what_is_asked(pacing):
    film = film_with_cast(pacing)
    card, _ = shown_card(pacing, film, "The kitchen in the rain", acted(20))
    pacing.model.script(reply(use("generate_video", take="door")), reply(say("Here it is.")))
    assert lock(pacing, film, card, generate(acted(20))).status_code == 202
    assert ended(pacing.client, film["id"])[-1]["ok"] is True
    told = str(pacing.model.requests[-1])
    assert told.count(TAKE_MADE) == 1 and "at most one flaw" in TAKE_MADE and "only what they ask for" in TAKE_MADE


def test_a_long_film_is_offered_a_fast_first_version_unless_it_is_already_a_draft():
    def offered(model: str) -> dict[str, Any] | None:
        take = takes.read_take(acted(43, model=model, film=True))
        assert takes.long_to_make(take, 1), "long enough to be offered one"
        return takes.fast_first(take, [])

    assert offered("kling-draft") is None
    assert offered("kling") is not None and offered("happy-wan") is not None


def test_a_thin_clip_is_sent_back_with_the_short_standard_and_a_thin_staged_film_take_with_the_long_one(studio):
    studio.agent.takes_first = studio.agent.takes_in_full = True
    film = film_with_cast(studio)
    clip = door()
    clip.update(duration_seconds=5, model="standard", beats=[{"start": 0, "end": 5, "action": "She waits.", "camera": "Close", "sound": "A clock."}])
    long = {**door(), "model": "cinematic", "duration_seconds": 15,
            "beats": [{"start": 0, "end": 15, "action": "She waits.", "camera": "Close", "sound": "A clock."}]}
    assert not takes.staged(takes.read_take(clip)) and takes.staged(takes.read_take(long))
    for take, standard in ((clip, CLIP_STANDARD), (long, TAKE_STANDARD)):
        call = use("show_take", title="The knock", takes=[take])
        studio.model.script(reply(call), reply(say("Rewriting.")))
        message(studio.client, film["id"], "Animate it")
        told = tool_results(studio.model.requests[-1])[call["id"]]["content"]
        assert "too thin to film well" in told and standard in told, told


def test_the_card_names_one_art_style_and_the_prompt_says_that_one_alone():
    watercolor, clay = styles.by_id("mf-watercolor"), styles.by_id("mf-clay")
    written = takes.read_take({**door(), "standing": {"look": f"{watercolor['look']} A cold blue window."}})
    made = takes.in_art_look(written, "mf-clay").standing_text("look")
    assert made.startswith(clay["look"]) and watercolor["look"] not in made and "A cold blue window." in made
    assert takes.in_art_look(written, "") == written and takes.in_art_look(written, "mo-map") == written


def test_a_look_in_an_answer_is_an_art_style_or_a_line_of_their_own():
    assert takes.read_look(None) is None
    assert takes.read_look({"id": "mf-3d", "name": "made up"}) == {"id": "mf-3d", "name": "3D animated"}
    assert takes.read_look({"own": "  like an old   home video "}) == {"own": "like an old home video"}
    for wrong in ({"id": "mo-map"}, {"own": " "}, "mf-3d"):
        with pytest.raises(takes.Invalid):
            takes.read_look(wrong)
