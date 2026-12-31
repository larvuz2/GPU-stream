# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A video is made with its sound unless there is a reason, its plan and its facts say so, and a mute one is caught.

The first tests read `soundtrack.py` and `reading.py` alone. The rest run a
project's agent on the fakes of `test_api.py` and `test_own_loop.py`: what the
tools refuse, on one loop, and what the turn's end tells the agent, on both.
"""

from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace
from typing import Any

import pytest

import away
import reading
import soundtrack
from agent_base import SILENCE_HELD
from generation import MODEL_NAMES
from models import CLAUDE_SDK
from proving import UNHEARD_NOTE
from soundtrack import MUTE_NOTE
from test_api import (
    ALICE, H264, MB, ended, events, fal_catalog, looks, media_entry, message, new_project, picture_entry, probe, reply,
    say, start_engine, studio, tool_results, use,
)
from test_away import LEAD, TAKE, WRITER, lead, logged, piece, said as answered, setting, visit, written
from test_own_loop import moody
from test_sound import looped, told
from test_takes import card_of, generate, lock

__all__ = ["fal_catalog", "looped", "moody", "studio"]

MUTE_H264 = {**H264, "streams": H264["streams"][:1]}


# How the person's words are read


@pytest.mark.parametrize("said", [
    "no sound please", "Make a 45-second scene, no sound please.", "Can you make it without any audio?", "Please keep it silent",
    "a silent loop for the hero", "I want a video that has no sound", "make sure it has no audio", "remove the sound",
    "no music and no sound", "without music or audio", "it's for a lobby screen, no sound", "Make it again without sound",
    "I'll add the music myself, export it without sound", "I don't need sound",
    "Quiero un video sin sonido", "sin sonido, por favor", "hazlo mudo", "quítale el sonido", "¿puedes hacerlo sin audio?",
    "Sin sonido porque lo pongo yo", "No quiero que tenga sonido", "Um vídeo sem áudio", "une vidéo sans son", "音なしで",
])
def test_a_wish_for_no_sound_is_read_as_one(said):
    assert soundtrack.wishes([said])


@pytest.mark.parametrize("said", [
    "why is the video silent?", "Why is there no sound?", "I can't hear anything", "it has no sound!!", "no sound?", "No sound!",
    "still no sound", "the video came out silent", "you made it without sound", "you sent me a silent video",
    "I opened it and no sound", "don't make it silent", "never deliver a video without sound",
    "I didn't ask for a silent video", "What if there's no sound?", "no pedí un video mudo",
    "no sound effects, just the music", "no music", "no sound until the drop", "add music to this silent video",
    "a silent film about a clown", "muted colors, soft light", "A 45-second scene of two friends talking",
    "¿Por qué el video está mudo?", "el video no tiene sonido", "salió sin sonido", "me hiciste un video sin sonido",
    "no quiero un video sin sonido", "no se escucha nada", "sin música",
])
def test_a_question_a_complaint_and_a_word_about_part_of_the_sound_are_no_wish_for_silence(said):
    assert not soundtrack.wishes([said])


def test_a_wish_for_silence_stands_until_the_person_asks_for_sound_or_misses_it():
    wish = "A loop of the tide, no sound please"
    assert soundtrack.wishes([wish, "Make it warmer", "Slower at the end"])
    assert soundtrack.wishes([wish, "¿Por qué son tan oscuras las olas?"]), "a question about the picture lifts nothing"
    assert not soundtrack.wishes([wish, "Now add some music to it"]) and not soundtrack.wishes([wish, "Why is it silent?"])
    assert soundtrack.wishes(["Add a voice-over", "No, make it silent"])
    assert soundtrack.unasked("no sound please", [wish]) is None
    assert soundtrack.unasked("without audio", [wish]) == '"without audio" is not in any message the person sent.'
    assert "is a wish for sound" in str(soundtrack.unasked("silent", [wish, "Why is it silent?"]))


# What a file's facts say


@pytest.fixture(scope="module")
def clips(tmp_path_factory: pytest.TempPathFactory) -> dict[str, bytes]:
    """Three one-second videos, as bytes: one with a tone, one with a track of silence, and one with no track."""
    folder, made = tmp_path_factory.mktemp("clips"), {}
    tracks = {"tone": ["-f", "lavfi", "-i", "sine=duration=1"], "hush": ["-f", "lavfi", "-i", "anullsrc=duration=1"], "mute": []}
    for name, sound in tracks.items():
        picture = ["-f", "lavfi", "-i", "testsrc=size=160x90:duration=1"]
        path = folder / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", *picture, *sound, "-pix_fmt", "yuv420p", "-shortest", str(path)], check=True)
        made[name] = path.read_bytes()
    return made


@looks
def test_a_videos_facts_say_its_sounds_codec_that_it_has_none_or_that_its_track_is_silent_throughout(clips):
    said = {name: reading.facts(data, f"{name}.mp4", "video/mp4", "video") for name, data in clips.items()}
    assert {name: facts["sound"] for name, facts in said.items()} == {"tone": "aac", "hush": "silent", "mute": "none"}
    assert all(facts["seconds"] == 1.0 for facts in said.values())
    assert reading.facts(b"not a video", "cut.mp4", "video/mp4", "video") == {}, "one nothing can measure is not called mute"


# What the tools let be made


def scene(**changed: Any) -> dict[str, Any]:
    """A 45-second dialogue scene of two people on a pier, as an agent writes it."""
    return {
        "take_id": "pier", "title": "What the letter said", "model": "vendor/scenes", "duration_seconds": 45,
        "aspect_ratio": "16:9",
        "beats": [
            {"start": 0, "end": 20, "action": "Two friends face each other on a pier; one holds a letter.",
             "camera": "Two shot, locked off",
             "sound": 'Waves under the pier. The one with the letter, low: "She knew the whole time."'},
            {"start": 20, "end": 45, "action": "The other reads it and folds it away.", "camera": "Close-up, slow push-in",
             "sound": 'After a breath: "Then why did she stay?"'},
        ],
        **changed,
    }


def film_of(studio: SimpleNamespace, **settings: Any) -> dict[str, Any]:
    """A film project whose look is chosen, on an account with credits, its videos shown as takes first."""
    film = new_project(studio.client, style="mf-hyperreal", **settings)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    studio.agent.takes_first = True
    return film


def asked(studio: SimpleNamespace, film: dict[str, Any], words: str, call: dict[str, Any]) -> tuple[bool, str]:
    """Whether a message's one call went through, and what the agent was told of it where it did not."""
    studio.model.script(reply(call), reply(say("Done.")))
    message(studio.client, film["id"], words)
    end = ended(studio.client, film["id"])[-1]
    if end["ok"]:
        studio.model.steps.clear()
        return True, ""
    return False, str(tool_results(studio.model.requests[-1])[call["id"]]["content"])


def shown_as(**changed: Any) -> dict[str, Any]:
    """The call that shows the scene, changed, as a take."""
    return use("show_take", title="The letter", takes=[scene(**changed)])


def test_a_dialogue_scene_is_not_shown_with_its_sound_off_for_no_reason_and_the_agent_is_told_how_its_sound_is_made(studio):
    film = film_of(studio)
    shown, words = asked(studio, film, "A 45-second scene of two friends on a pier", shown_as(audio=False))
    assert not shown and ended(studio.client, film["id"])[-1]["summary"] == SILENCE_HELD
    assert "Leave `audio` out" in words and "generate_audio" in words and MODEL_NAMES["minimax/music-3"] in words
    assert not [e for e in events(studio.client, film["id"])["events"] if e["kind"] == "ui"], "nothing was put before the person"
    assert asked(studio, film, "Go on", shown_as())[0], "with its sound it is shown"


def test_the_persons_own_wish_for_silence_lets_a_take_be_silent_and_once_approved_it_is_made_so_without_being_asked_again(studio):
    film = film_of(studio)
    quiet = scene(model="standard", duration_seconds=20, audio=False, beats=[{**scene()["beats"][0], "sound": ""}])
    assert asked(studio, film, "Two friends on a pier, no sound please",
                 use("show_take", title="The letter", takes=[{**quiet, "silent_because": "no sound please"}]))[0]
    card = card_of(studio, film)
    assert card["takes"][0]["headline"].endswith("at 720p, with no sound of its own"), "the person reads it on the card"
    studio.model.script(reply(use("generate_video", take="pier")), reply(say("Made.")))
    assert lock(studio, film, card, generate(quiet)).status_code == 202
    assert ended(studio.client, film["id"])[-1]["ok"] is True, "what the person approved needs no reason again"
    ((_, sent),) = studio.fal.calls
    assert sent["generate_audio"] is False


@pytest.mark.parametrize(("words", "because"), [
    ("Why is the video silent?", "Why is the video silent?"), ("I can't hear anything", "I can't hear anything"),
    ("It has no sound!!", "no sound"), ("Two friends on a pier", "the person wants it silent"),
])
def test_a_complaint_about_silence_and_words_nobody_wrote_do_not_let_a_take_be_silent(studio, words, because):
    film = film_of(studio)
    shown, said = asked(studio, film, words, shown_as(audio=False, silent_because=because))
    assert not shown and ("is a wish for sound" in said or "is not in any message the person sent" in said)


def test_the_recording_a_clip_is_cut_to_lets_it_be_silent_and_a_voice_a_picture_or_a_missing_entry_does_not(studio):
    film = film_of(studio)
    media_entry(studio, film["id"], "@score", "The score", "audio", 45.0)
    picture_entry(studio, film["id"], "@pier", "The pier")
    project = studio.store.tables["projects"][film["id"]]
    voice, _ = studio.sessions.upsert_asset(project, "Voices", "Mara", "@mara-voice", "", None)
    studio.sessions.store_media(project, voice, b"voice", "audio/mpeg", "mara.mp3")
    problems = {"@mara-voice": "a voice to speak in", "@pier": "holds no recording", "@nothing": "No library entry is tagged"}
    for tag, problem in problems.items():
        shown, said = asked(studio, film, "Go", shown_as(audio=False, silent_because=tag))
        assert not shown and problem in said
    assert asked(studio, film, "Go", shown_as(audio=False, silent_because="@Score"))[0]


def test_a_take_none_of_whose_beats_says_what_is_heard_is_not_shown_unless_the_person_took_the_sound_out(studio):
    film = film_of(studio)
    hushed = scene(beats=[{**beat, "sound": ""} for beat in scene()["beats"]])
    shown, said = asked(studio, film, "Two friends on a pier", shown_as(beats=hushed["beats"]))
    assert not shown and "no beat of pier says what is heard" in said
    assert asked(studio, film, "Go on", shown_as())[0]
    studio.model.script(reply(shown_as(beats=hushed["beats"])))
    answer = {"action": "revise", "takes": [hushed], "approve": [], "note": "Slower."}
    assert lock(studio, film, card_of(studio, film), answer, "Slower.").status_code == 202
    assert ended(studio.client, film["id"])[-1]["ok"] is True, "what the person took out is not put back"


def test_a_video_made_without_a_take_needs_the_same_reason_however_its_sound_is_turned_off(studio):
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    given = {"prompt": "The tide comes in", "duration_seconds": 6, "model": "standard"}
    for off in ({"audio": False}, {"input": {"generate_audio": False}}):
        made, said = asked(studio, film, "The tide, six seconds", use("generate_video", **given, **off))
        assert not made and "no reason for that holds" in said
    assert studio.fal.calls == []
    call = use("generate_video", **given, audio=False, silent_because="without sound")
    assert asked(studio, film, "Six seconds of the tide without sound", call)[0]


def test_a_take_made_while_the_person_is_away_always_has_its_sound(studio):
    offered = json.loads(away.take_schema())["properties"]
    assert "beats" in offered and not {"audio", "silent_because"} & set(offered)
    there = setting(studio, {"away_budget": "5"})
    there.provider.script_agent(LEAD, lead(piece("take", "The letter")))
    quiet = scene(model="standard", duration_seconds=20, audio=False, silent_because="no sound", beats=scene()["beats"][:1])
    there.provider.script_agent(TAKE, answered({"title": "The letter", "takes": [quiet]}))
    there.provider.script_agent(WRITER, written([1]))
    visit(there)
    (card,) = logged(there, "ui")
    assert card["data"]["takes"][0]["audio"] is None


def test_a_plan_for_a_video_says_what_its_sound_is_and_one_the_person_wants_silent_says_the_opposite(studio):
    film = film_of(studio)
    plan = use("media_route", intent="film", seconds=45)
    studio.model.script(reply(plan), reply(say("Planned.")))
    message(studio.client, film["id"], "A 45-second scene of two friends on a pier")
    told_of = json.loads(tool_results(studio.model.requests[-1])[plan["id"]]["content"])
    assert told_of["sound"] == soundtrack.SOUND and "constraints" in told_of and "check" in told_of
    made, said = asked(studio, film, "Go on", use("media_route", intent="film", seconds=45, audio=False))
    assert not made and "no reason for that holds" in said
    quiet = use("media_route", intent="film", seconds=45, audio=False, silent_because="No sound please")
    studio.model.script(reply(quiet), reply(say("Planned.")))
    message(studio.client, film["id"], "No sound please, it plays in a lobby")
    told_of = json.loads(tool_results(studio.model.requests[-1])[quiet["id"]]["content"])
    assert told_of["sound"] == soundtrack.NO_SOUND and told_of["constraints"]["silent_because"] == "No sound please"


# What a turn that ends on a mute video is told


def test_a_turn_that_ends_on_a_mute_export_is_told_to_give_it_its_sound_and_does(looped):
    studio = looped.studio
    cut = start_engine(studio, looped.project)
    studio.launcher.answers += [probe("exports/cut.mp4", 3 * MB, MUTE_H264), probe("exports/scored.mp4", 3 * MB, H264)]
    looped.model.script(
        reply(say("Exporting it."), use("preview", engine_id=cut["id"], path="exports/cut.mp4", caption="The pier")),
        reply(say("The scene is ready.")),
        reply(say("It had no sound: here it is with its score."),
              use("preview", engine_id=cut["id"], path="exports/scored.mp4", caption="The pier, scored")),
        reply(say("The scene is above, with its score.")),
    )
    message(studio.client, looped.project, "A 45-second scene of two friends on a pier")
    assert told(studio, looped.loop, MUTE_NOTE) == [2], "once, in place of the end, and not again once it can be heard"
    assert told(studio, looped.loop, soundtrack.MUTE_SHOWN) == [1], "with the mute preview's own answer, and not with the scored one's"


def test_a_turn_that_ends_on_a_video_with_sound_a_step_or_one_asked_to_be_silent_is_left_to_end(looped):
    studio = looped.studio
    cut = start_engine(studio, looped.project)
    studio.launcher.answers += [probe("exports/cut.mp4", 3 * MB, H264), probe("exports/mute.mp4", 3 * MB, MUTE_H264)]
    for words, path, given in (
        ("A scene of two friends on a pier", "exports/cut.mp4", {}),
        ("Show me how it is going", "exports/mute.mp4", {"step": True}),
        ("Export the loop without sound", "exports/mute.mp4", {}),
    ):
        shown = use("preview", engine_id=cut["id"], path=path, caption="The pier", **given)
        looped.model.script(reply(say("One moment."), shown), reply(say("It is above.")), reply(say("The cut stays open.")))
        message(studio.client, looped.project, words)
    assert told(studio, looped.loop, MUTE_NOTE) == []


@looks
@pytest.mark.parametrize("model", ["standard", "cinematic"])
def test_clips_made_silent_for_the_recording_they_are_cut_to_bring_no_note_and_the_mute_cut_of_them_does(
    request, studio, clips, model,
):
    studio.model.stop_hooks = True
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    media_entry(studio, film["id"], "@score", "The score", "audio", 45.0)
    # The cinematic preset is an endpoint of fal's catalog, which has a stand-in of its own
    (request.getfixturevalue("fal_catalog") if model == "cinematic" else studio.fal).files[".mp4"] = clips["mute"]
    given = {"duration_seconds": 6, "audio": False, "silent_because": "@score", "model": model}
    shots = [use("generate_video", prompt=f"The tide, {frame}", **given) for frame in ("wide", "close")]
    studio.model.script(reply(*shots), reply(say("The clips are ready to be cut to the score.")))
    message(studio.client, film["id"], "The tide, in two shots")
    assert all('"sound": "none"' in str(result["content"]) for result in tool_results(studio.model.requests[-1]).values())
    assert told(studio, CLAUDE_SDK, MUTE_NOTE) == []

    cut = start_engine(studio, film["id"])
    studio.launcher.answers.append(probe("exports/cut.mp4", 3 * MB, MUTE_H264))
    shown = use("preview", engine_id=cut["id"], path="exports/cut.mp4", caption="The tide")
    studio.model.script(reply(shown), reply(say("The film is ready.")), reply(say("It has no sound yet.")))
    message(studio.client, film["id"], "Cut them together")
    assert len(told(studio, CLAUDE_SDK, MUTE_NOTE)) == 1


@pytest.mark.parametrize(("streams", "noted"), [(MUTE_H264, True), (H264, False)])
def test_a_mute_video_does_not_count_as_hearing_the_session_of_sound_the_turn_worked_on(looped, streams, noted):
    studio = looped.studio
    score = start_engine(studio, looped.project, runs="soundcraft")
    studio.launcher.answers.append(probe("exports/cut.mp4", 3 * MB, streams))
    new = {"command": "track.new", "params": {"name": "Felt"}}
    track = use("engine_call", engine_id=score["id"], method="engine.execute", params=new)
    looped.model.script(
        reply(say("Setting up the tracks."), track),
        reply(use("preview", engine_id=score["id"], path="exports/cut.mp4", caption="The pier")),
        reply(say("The scene is ready.")),
        reply(say("Nothing can be heard yet: the score is still to be bounced.")),
    )
    message(studio.client, looped.project, "Score the scene on the pier")
    assert bool(told(studio, looped.loop, UNHEARD_NOTE)) is noted


@looks
def test_a_mute_video_kept_or_generated_is_caught_too_and_every_answer_says_whether_there_is_sound(studio, clips):
    studio.model.stop_hooks = True
    film = new_project(studio.client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    cut = start_engine(studio, film["id"])
    folder = f"/home/ubuntu/workspace/projects/{film['id']}"
    studio.launcher.files[f"{folder}/exports/hush.mp4"] = clips["hush"]
    studio.launcher.files[f"{folder}/exports/tone.mp4"] = clips["tone"]
    studio.launcher.answers += [(f"./exports/{name}.mp4", (0, f"{len(clips[name])}\n")) for name in ("hush", "tone")]
    studio.fal.files = {".mp4": clips["mute"]}

    def kept(name: str) -> dict[str, Any]:
        entry = {"section": "Cuts", "name": name, "tag": f"@{name}"}
        return use("library_keep", engine_id=cut["id"], path=f"exports/{name}.mp4", save_to=entry)

    made = use("generate_video", prompt="The tide", duration_seconds=6, model="standard")
    hush, tone, look = kept("hush"), kept("tone"), use("library_look", tags=["@hush", "@tone"])
    for calls, words in (((made,), "Generated."), ((tone, hush), "Kept."), ((hush, tone, look), "All kept.")):
        studio.model.script(reply(*calls), reply(say(words)), reply(say("It has no sound yet.")))
        message(studio.client, film["id"], "The tide")
        studio.model.steps.clear()
    noted = [index for index, request in enumerate(studio.model.requests)
             if json.dumps(MUTE_NOTE)[1:-1] in json.dumps(request["messages"][-1])]
    assert noted == [2, 5], "after the one generated, and after the one kept last"
    results = {call: result for request in studio.model.requests if isinstance(request["messages"][-1]["content"], list)
               for call, result in tool_results(request).items()}
    assert '"sound": "none"' in str(results[made["id"]]["content"])
    assert json.loads(results[hush["id"]]["content"])["kept"]["sound"] == "silent"
    assert json.loads(results[tone["id"]]["content"])["kept"]["sound"] == "aac"
    seen = json.loads(results[look["id"]]["content"][-1]["text"])["sound"]
    assert sorted(seen.values()) == ["aac", "silent"] and all(label.startswith("@") for label in seen)


def test_a_preview_says_whether_a_video_has_sound_and_that_a_track_with_nothing_in_it_is_silent(studio):
    film = new_project(studio.client)
    cut = start_engine(studio, film["id"])
    silence = ("ebur128", (0, "    I:         -70.0 LUFS\n    Peak:       -inf dBFS\n"))
    studio.launcher.answers += [probe("exports/mute.mp4", 3 * MB, MUTE_H264), probe("exports/cut.mp4", 3 * MB, H264), silence]
    call = use("preview", engine_id=cut["id"], paths=["exports/mute.mp4", "exports/cut.mp4"], caption="Two cuts")
    studio.model.script(reply(call), reply(say("Shown.")))
    message(studio.client, film["id"], "Show me both")
    mute, hush = json.loads(tool_results(studio.model.requests[1])[call["id"]]["content"])["files"]
    assert (mute["sound"], hush["sound"]) == ("none", "silent") and hush["loudness_lufs"] == -70.0
