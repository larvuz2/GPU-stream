# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Sound a person asks for is made by the agent and heard by the person: never handed back as a plug-in to add, never delivered silent.

The first tests read `proving.py` alone, on messages agents wrote. The rest
run a project's agent on the fakes of `test_own_loop.py`, on both loops.
"""

from __future__ import annotations

import inspect
import json
from types import SimpleNamespace
from typing import Any

import pytest

import proving
from agent import SPECS, Agent, system_prompt
from proving import (
    BARE_NOTE,
    PLUGIN_NOTE,
    RIGHT_NO,
    UNHEARD_NOTE,
    asks_for_plugin,
    audible,
    bare_no,
    brings_own,
    cannot_make,
    changes_sound,
    hands_back,
    next_call,
)
from generation import AUDIO_MODELS, MODEL_NAMES, SONG_INSTRUMENTAL, Endpoint, Price, counted_cost, schema_of
from history import COMPACTION
from scripted_fal import FILES, openapi
from scripted_provider import failing
from definitions import agents_for, read_agents, read_skills, skills_directory, skills_for
from models import CLAUDE_SDK, MOODY
from test_api import CATALOG, WAV, FakeFal, events, message, new_project, probe, reply, say, start_engine, studio, tool_results, use
from test_movie_tools import FILE_OUT, MovieFal, answer_of, ledger, on_workspace, ran
from test_own_loop import SUMMARY, moody, on, openrouter, stand_in, transcript
from turn import ToolSpec

__all__ = ["moody", "studio"]

SCORE = "Create a one-minute experience and compose a cinematic score for it, like Ableton with a lot of tracks and effects."


# What agents told people who asked for sound, word for word: each hands the work back for something Moody makes
REFUSED = [
    "The Sound plugin isn’t available here, so I can sync an audio file but can’t generate the original score.",
    "Nothing needs to be installed for playback; I can use `generate_audio` for the object sounds you requested, but I can’t "
    "generate the original piano score here.",
    "I can’t generate the original felt-piano score here because the Sound plugin isn’t available. If you upload a recording, "
    "I can embed it in both versions and sync it to the scene without moving the object cues.",
    "You don’t need to add anything for the narration. I’ll use `generate_audio` as you requested and mix the voice with the "
    "existing effects. I still can’t generate the background music without the Sound plugin or a specific third-party music "
    "model you’ve chosen.",
    "I can’t generate the narration or music here because the Sound plugin isn’t available.",
    "I can map the full sound design to the existing cut, but I don’t have the Sound plugin needed to generate the narration, "
    "effects, and music.",
    "**Background music is still missing** because the required Sound plugin is unavailable.",
    "**Still missing:** spoken narration and background music. Those require the Sound plugin to complete the soundtrack.",
    "Once the Sound plugin is added, I can create the soundtrack, synchronize it with the existing animation, and deliver both "
    "the narrated video and a separate MP3.",
    "For a more documentary-style version, we can add narration and authentic telephone sound effects with the Sound plugin.",
    "This animation pass will be silent. For spoken dialogue, you’ll need to add the Sound plugin.",
    "Only works if the Sound plugin is available now",
    "The experience is currently silent. The Sound plugin is needed to generate the original cinematic score.",
    "There is still no original soundtrack bundled. The Sound plugin remains unavailable.",
    "Add the Sound plugin for that part.",
    "Please add the **Sound plugin** so I can create the original cinematic score and synchronize it with the whale, nebula "
    "crescendo and gravity drop.",
    "The Sound plugin isn’t connected, so I can prepare the mix session, but I can’t generate the original score yet.",
    "I created the animation with explanatory captions but left out the audio track because the Sound plugin wasn't available.",
    "I meant the **Sound plugin for generating original music**, not a plugin inside SoundCraft or something you need to "
    "install on your computer.",
    "I still can’t generate the score without the Sound plugin.",
    "I can’t schedule a cron job to wake me up or refresh this chat, and the Sound plugin isn’t available yet.",
    "I’ll check whether the Sound plugin is available and, if it is, create and integrate the 60-second soundtrack into "
    "*the page*.",
]
# What agents wrote of a program's own plug-ins, of what they cannot hear, and of work that is silent on purpose
LEFT_ALONE = [
    "Next build error: a JSON plugin uses an old metadata format that 5.9 rejects.",
    "The build has started again with those four plugins off.",
    "The editor stopped because the two project plugins, AdvancedSessions and AdvancedSteamSessions, have no build for "
    "this engine.",
    "The log shows Blueprint compile warnings from the Steam widgets whose plugins I disabled.",
    "The plugins are ControlRig, FullBodyIK, GameplayStateTree and ModelingToolsEditorMode.",
    "It's a one-line text fix in that plugin's code, made on my branch.",
    "I can't hear the take, so I can't confirm the last line actually sounds like her.",
    "I can't hear the audio, so the voice timing and balance are judged by your listening.",
    "I haven't listened to the file myself, so I can't confirm the delivery.",
    "I can't create Bob's voice on Fish Audio from here.",
    "I can't say it in Robin, because Robin was deleted in your last request.",
    "The recording's own sound is silent, so only the voice is heard.",
    "They're silent, because the narration and music go on in the edit.",
    "I’m keeping 0:47–0:48 nearly silent, then timing each landing to when that toy hits the rug.",
    "I’ll now record a full minute of browser playback to check the actual output, including the silent beat and the landing.",
    "I’ll build this as a silent, ultrawide WebGL performance piece.",
    "The effects toggle does not mute a selected track.",
    "I still can’t animate the real players from studio-generated sheets alone, so I’ll prepare the two scenes for generation "
    "without changing the script or recasting anyone.",
    "The headless mode can't render rotating models; that needs the full editor.",
    "I can't zip them here, since that also needs the plan.",
]


@pytest.mark.parametrize("said", REFUSED)
def test_every_wording_an_agent_has_handed_sound_back_in_is_seen(said):
    assert asks_for_plugin(said) or cannot_make(said)


@pytest.mark.parametrize("said", LEFT_ALONE)
def test_what_agents_write_of_plug_ins_silence_and_what_they_cannot_hear_is_left_alone(said):
    assert not asks_for_plugin(said) and not cannot_make(said)


@pytest.mark.parametrize(
    "said",
    [
        "Yes, SoundCraft is the multitrack studio here. The Sound plugin isn’t connected, so I can prepare the mix session.",
        "I still can’t generate the score without the Sound plugin. I’ll add a way to play your own track.",
        "The music connector is not available in this session.",
        "You'll need to enable the audio add-on first.",
        "**Audio:** Add the Sound plugin for the voices.",
        "Sound plugin: unavailable",
        "No bundled score; Sound plugin unavailable.",
        "I can't embed music in `index.html` because the Sound plugin isn't available.",
        "There is no Sound plugin available for the score.",
        "Original music is only possible through the Sound plugin.",
        "Por favor agrega el plugin de sonido para continuar.",
        "El complemento de sonido no está disponible.",
        "Falta el plugin de sonido.",
        "Necesitas agregar el complemento de sonido.",
        "No tengo el plugin de sonido para la narración.",
        "La narración necesita el complemento de audio.",
        "Cuando el plugin de sonido esté activado, haré la banda sonora.",
    ],
)
def test_a_message_that_asks_for_a_plug_in_or_says_one_is_missing_is_seen(said):
    assert asks_for_plugin(said)


@pytest.mark.parametrize(
    "said",
    [
        "I added a warm reverb plug-in to the piano bus.",
        "I put the hall on a send and two plug-ins on the master.",
        "Install the WordPress plugin from the zip I made.",
        "Once the WordPress plugin is added, the form shows on the page.",
        "In Unreal, enable the Movie Render Queue plugin.",
        "The level needs the Unreal audio plugin that ships with the engine.",
        "The treg connector works, but I can't use Bob's voice through it.",
        "The GitHub connector isn't connected; connect it in the Environment panel.",
        "Load it as a classic script after `piano.js`.",
        "Your track is ready. Press play.",
        "You don't need to add anything.",
        "You don't need to add the Sound plugin.",
        "No plug-in is needed for the score.",
        "No sound plug-in is needed for the score.",
        "The score doesn't need a sound plug-in.",
        "No necesitas agregar nada.",
        "No necesitas agregar el plugin de sonido.",
        "No hace falta ningún plugin de sonido.",
    ],
)
def test_a_message_about_a_programs_own_plug_ins_a_service_the_person_connects_or_finished_work_is_left_alone(said):
    assert not asks_for_plugin(said) and not cannot_make(said)


@pytest.mark.parametrize(
    ("said", "kinds"),
    [
        ("I can’t generate the original piano score here.", {"music"}),
        ("I can't compose a soundtrack for this.", {"music"}),
        ("I can't make the music for the video.", {"music"}),
        ("I'm not able to create the narration or the sound effects.", {"speech", "sound"}),
        ("I don't have a way to produce a voice-over.", {"speech"}),
        ("I don't have a music generator here.", {"music"}),
        ("The song cannot be generated in this session.", {"music"}),
        ("Music generation isn't available here.", {"music"}),
        ("It is not possible to generate audio here.", {"audio"}),
        ("Agent cannot generate music.", {"music"}),
        ("No puedo generar la música.", {"music"}),
        ("No puedo crear la narración ni los efectos de sonido.", {"speech", "sound"}),
        ("No tengo forma de componer una banda sonora.", {"music"}),
        ("No es posible generar el audio aquí.", {"audio"}),
        ("La música no se puede generar aquí.", {"music"}),
    ],
)
def test_a_message_that_says_it_cannot_make_what_moody_makes_is_seen_with_what_it_named(said, kinds):
    assert cannot_make(said) == kinds


@pytest.mark.parametrize(
    "said",
    [
        "I can't generate a song in the style of that singer, but I can write one with the same warmth.",
        "I can't make the narration in a real person's voice.",
        "I can't generate the narration in Bob's voice.",
        "No puedo generar una canción al estilo de esa cantante.",
        "I couldn't hear a difference between the two mixes.",
        "I can't hear a difference in the music.",
        "The music did not come back; I'll run it again.",
        "I can't generate the music right now, so I'm trying again.",
        "I can't make a picture or a video of a real public figure.",
        "The image could not be generated: the reference was refused.",
        "I can't generate the narration until you approve the script.",
        "I can't make the song any shorter without losing the last line.",
        "I can't make the whale follow the music by hand.",
        "I can't generate the music with this model, so it is made with the other one.",
        "I can generate the music and the narration.",
        "The page can't play the song before a click: browsers block it.",
        "You don’t need to add anything for the narration.",
        "You can't make a picture larger than this from the panel.",
        "This episode will be silent, with the explanation on screen.",
    ],
)
def test_a_true_limit_a_failed_call_or_a_word_about_the_work_is_no_refusal(said):
    assert not cannot_make(said)


def test_a_session_of_sound_is_changed_by_what_edits_it_and_not_by_what_reads_plays_or_saves_it():
    changed = lambda command, app="soundcraft": changes_sound(app, "engine.execute", {"command": command})
    assert all(changed(command) for command in ("track.new", "midi.add_notes", "file.import_audio", "mix.set_send", "marker.add"))
    assert not any(changed(command) for command in ("session.inspect", "session.save", "transport.play", "track.list"))
    assert not changes_sound("soundcraft", "session.inspect", None) and not changes_sound("soundcraft", "engine.commands", {"filter": "track"})
    assert not changed("timeline.place", "filmcraft"), "a cut is a picture, which its own note covers"
    assert audible([{"kind": "image"}, {"kind": "audio"}]) and audible([{"kind": "video"}])
    assert not audible([]) and not audible([{"kind": "image"}, {"title": "a step of a plan"}])
    assert audible([{"kind": "video", "sound": "aac"}])
    assert not audible([{"kind": "video", "sound": "none"}, {"kind": "video", "sound": "silent"}]), "nobody hears a mute video"


def upload(**given) -> dict:
    """A card of one upload field, as an agent shows it."""
    slot = {"type": "upload", "id": "file", **given}
    return {"title": "Add a score", "submit": "Use it", "waits": True, "components": {"type": "stack", "children": [slot]}}


ASKED_FOR_SCORE = {
    "title": "Lamp Room · Add a score",
    "submit": "Sync and embed this recording",
    "waits": True,
    "components": {
        "type": "stack",
        "children": [
            {"id": "score", "type": "upload", "label": "Piano recording or finished score", "accept": "audio",
             "section": "Music", "required": True},
            {"text": "The scene runs 60 seconds. I’ll preserve the pause at 0:47–0:48.", "tone": "muted", "type": "text"},
        ],
    },
}


@pytest.mark.parametrize(
    "asked",
    [
        ASKED_FOR_SCORE,
        upload(accept="audio"),
        upload(accept="any", label="Your soundtrack"),
        {"title": "Music", "components": {"type": "field", "id": "link", "label": "Paste a link to the song to use"}},
        {"title": "Sound", "components": {"type": "text", "text": "Add the Sound plugin, then press Continue."}},
        {"question": "Can you upload a recording of the score?", "options": ["Yes", "Leave it silent"]},
        {"question": "How should we add the music?", "options": ["I'll upload a recording", "I'll add the Sound plugin"]},
        {"question": "¿Puedes subir una grabación de la música?", "options": ["Sí", "No"]},
    ],
)
def test_a_card_or_a_question_that_has_the_person_bring_sound_or_a_plug_in_hands_the_work_back(asked):
    assert hands_back(asked)


@pytest.mark.parametrize(
    "asked",
    [
        upload(accept="image", label="Your logo"),
        upload(accept="any", label="The brief"),
        {"question": "Which mood for the score?", "options": ["Warm felt piano", "Slow strings"]},
        {"question": "Do you have a recording of the score to use?", "options": ["Yes, I'll upload it", "No, make one"]},
        {"title": "Read this aloud",
         "components": {"type": "upload", "id": "voice", "accept": "audio", "record": True, "required": True}},
        {
            "title": "The music",
            "components": {"type": "stack", "children": [
                {"type": "pick", "id": "mood", "options": [{"label": "Felt piano"}, {"label": "Strings"}]},
                {"type": "upload", "id": "own", "accept": "audio", "label": "Or a track of yours"},
            ]},
        },
        {"take": {"beats": [{"heard": "Bring me the music, she says."}]}},
        {},
    ],
)
def test_any_other_card_or_question_is_the_agents_to_show(asked):
    assert not hands_back(asked)


@pytest.mark.parametrize(
    "said",
    [
        "I'll upload my track",
        "I have a recording of the piece, use that",
        "Let's use the song I wrote",
        "I want to record it myself",
        "Narrate it in my own voice",
        "subo mi canción",
        "Tengo una grabación del piano",
        "Yo mando la mía",
    ],
)
def test_a_person_who_brings_their_own_sound_is_told_from(said):
    assert brings_own([said])


@pytest.mark.parametrize(
    "said",
    [
        "now add the cinematic score!",
        "add the audio to the page! synced to objects!!!",
        "My film needs music, make it warm",
        "I want a song about my dog",
        "ponle música a mi video",
        "I can send you the script, but make the music yourself",
    ],
)
def test_a_person_who_asks_for_sound_from_one_who_brings_it(said):
    assert not brings_own([said])


@pytest.mark.parametrize(
    "said",
    [
        "I can't give you a single zip, because bundling files needs a machine, and this account doesn't have one open yet.",
        "The video is silent, so there’s no audio track to extract as an MP3.",
        "I can't start a new project from inside this one, so I haven't moved the level yet.",
        "It isn't available to me in this session, and I can't see a setting for you to enable it.",
        "That isn’t possible.",
        "I cannot do that.",
        "I'm not able to post to that account.",
        "No puedo hacer eso.",
        "No es posible exportar la escena en ese formato.",
    ],
)
def test_a_message_that_only_says_no_is_seen(said):
    assert bare_no(said)


@pytest.mark.parametrize(
    "said",
    [
        "I can't give you a single zip, so here are the four files. You can download each one.",
        "That isn't possible on this page. I'd recommend a short film instead, and two other ways would work.",
        "I can't post to that account, but I can write the post for you.",
        "I can't open that link. I'll work from the picture you sent.",
        "I can't clone that singer. Want me to write a song with the same warmth?",
        "No puedo publicar ahí, pero puedo dejarte el texto listo.",
        "No es posible en ese formato. Recomiendo MP4.",
        "The clip is above. I can't hear a difference between the two.",
        "I couldn't find it at first, and now it is in the library.",
        "The keeper cannot leave the tower in this scene.",
        "Your score is ready. Press play.",
        "",
    ],
)
def test_a_message_that_gives_a_way_on_or_refuses_nothing_is_no_bare_no(said):
    assert not bare_no(said)


def told(studio: SimpleNamespace, loop: str, note: str) -> list[int]:
    """Which of the model's requests a note first came with, by their place, whatever loop asked."""
    said = [request.messages for request in studio.provider.requests] if loop == MOODY else [request["messages"] for request in studio.model.requests]
    counts = [json.dumps(messages).count(json.dumps(note)[1:-1]) for messages in said]
    return [index for index, count in enumerate(counts) if count > (counts[index - 1] if index else 0)]


@pytest.fixture(params=[MOODY, CLAUDE_SDK])
def looped(request: pytest.FixtureRequest, moody: SimpleNamespace) -> SimpleNamespace:
    """A project on each loop in turn, with SoundCraft's command channel and the loop's own stand-in for the model."""
    moody.launcher.channels = {"soundcraft"}
    moody.model.stop_hooks = True
    on(moody, request.param)
    project = new_project(moody.client, discipline="games", format="Three.js game")
    return SimpleNamespace(studio=moody, loop=request.param, model=stand_in(moody, request.param), project=project["id"])


def test_an_agent_that_asks_for_a_plug_in_is_set_right_before_the_turn_ends_and_does_the_work(looped):
    music = use("generate_audio", prompt="A close felt piano, sparse, in D minor", kind="music", instrumental=True)
    looped.model.script(
        reply(say("The Sound plugin isn’t connected, so I can’t write the score yet. Please add the Sound plugin.")),
        reply(say("Nothing has to be added: I can write it now."), music),
        reply(say("The score is above. Press play.")),
    )
    message(looped.studio.client, looped.project, SCORE)
    assert told(looped.studio, looped.loop, PLUGIN_NOTE) == [1], "in place of the turn's end, once"
    log = events(looped.studio.client, looped.project)["events"]
    assert [e["data"]["tool"] for e in log if e["kind"] == "tool_start"] == ["generate_audio"] and log[-1]["kind"] == "turn_end"


def test_an_agent_that_turns_the_person_away_again_is_told_the_call_to_make_next(looped):
    looped.model.script(
        reply(say(REFUSED[0]), use("library_list")),
        reply(say(REFUSED[1]), use("library_list")),
        reply(say("The picture is done.")),
    )
    message(looped.studio.client, looped.project, SCORE)
    assert told(looped.studio, looped.loop, PLUGIN_NOTE) == [1], "with the results of the step that said it"
    assert told(looped.studio, looped.loop, next_call({"music"})) == [2], "and the call itself where the note did not move it"


def test_the_first_note_leads_with_the_tool_that_makes_music_and_its_model():
    model = MODEL_NAMES[AUDIO_MODELS["music"]]
    assert model in PLUGIN_NOTE and PLUGIN_NOTE.index("generate_audio") < PLUGIN_NOTE.index("cutroom score")
    assert 'kind="music"' in next_call(()) and model in next_call(())


@pytest.mark.parametrize(
    ("kinds", "calls"),
    [
        ({"speech"}, ['kind="speech"']),
        ({"music", "sound"}, ['kind="music"', 'kind="sound"']),
        ({"audio"}, ['kind="music"']),
    ],
)
def test_the_second_note_names_the_call_for_what_was_refused(kinds, calls):
    note = next_call(kinds)
    assert all(call in note for call in calls) and note.count("kind=") == len(calls)


def test_every_note_about_a_refusal_leaves_a_no_that_is_right_alone():
    assert all(RIGHT_NO in note for note in (PLUGIN_NOTE, next_call({"music"}), BARE_NOTE))


def test_a_turn_that_changed_a_session_and_let_the_person_hear_nothing_is_not_ended_as_done(looped):
    studio = looped.studio
    score = start_engine(studio, looped.project, runs="soundcraft")
    track = use("engine_call", engine_id=score["id"], method="engine.execute", params={"command": "track.new", "params": {"name": "Felt close"}})
    looped.model.script(
        reply(say("Setting up the tracks."), track),
        reply(say("**The Little Tide** is ready.")),
        reply(say("It is silent still: I am playing it now."), use("preview", engine_id=score["id"], path="music/tide/mix.wav", caption="The Little Tide")),
        reply(say("The Little Tide is above. SoundCraft stays open while you listen.")),
    )
    studio.launcher.answers.append(probe("music/tide/mix.wav", 1_440_078, WAV))
    message(studio.client, looped.project, SCORE)
    assert told(studio, looped.loop, UNHEARD_NOTE) == [2], "once, in place of the end"

    since = len(studio.provider.requests if looped.loop == MOODY else studio.model.requests)
    read = use("engine_call", engine_id=score["id"], method="session.inspect")
    looped.model.script(reply(say("Reading it."), read), reply(say("It is in D minor.")), reply(say("SoundCraft stays open while you listen.")))
    message(studio.client, looped.project, "What key is it in?")
    assert not [index for index in told(studio, looped.loop, UNHEARD_NOTE) if index >= since], "reading a session owes the person no sound"


def test_a_turn_that_showed_its_sound_ends_on_it(looped):
    studio = looped.studio
    score = start_engine(studio, looped.project, runs="soundcraft")
    notes = use("engine_call", engine_id=score["id"], method="engine.execute", params={"command": "midi.add_notes"})
    looped.model.script(
        reply(say("Writing the first eight bars."), notes),
        reply(use("preview", engine_id=score["id"], path="music/tide/mix.wav", caption="The first eight bars")),
        reply(say("The first eight bars are above.")),
        reply(say("SoundCraft stays open while you listen.")),
    )
    studio.launcher.answers.append(probe("music/tide/mix.wav", 1_440_078, WAV))
    message(studio.client, looped.project, SCORE)
    assert told(studio, looped.loop, UNHEARD_NOTE) == []


def test_every_turn_is_told_that_sound_is_made_here_and_that_nothing_has_to_be_added(moody):
    project = new_project(moody.client, discipline="games", format="Three.js game")
    moody.provider.script(reply(say("Hello.")))
    message(moody.client, project["id"], "Hi")
    request = moody.provider.requests[-1]
    state = json.dumps(request.messages[-1])
    assert "Generation: available for pictures, video, and sound; nothing has to be added or turned on" in state
    for said in ("whatever an earlier message of yours says", MODEL_NAMES[AUDIO_MODELS["music"]], "you never have to write a note",
                 "kind sound", "kind speech", "There is no sound plug-in here, and none is needed"):
        assert said in state, said


def test_the_instructions_of_every_discipline_give_each_video_sound_ask_for_no_plug_in_and_never_end_on_a_bare_no():
    skills = [skill.name for skill in read_skills(skills_directory())]
    for discipline in CATALOG.disciplines:
        flat = " ".join(system_prompt(CATALOG, {"id": "p", "discipline": discipline, "format": ""}, frozenset({"cpu"}), skills).split())
        for said_once in ("Every video, animation, and moving page has sound, planned with its pictures: voice, music, effects, ambience",
                          "Silent only if they ask; ready once heard", "not another assistant's app: all you have is on",
                          "Never ask for a plug-in or what you can make (music, a voice)",
                          "Never a bare no: find another route and take it",
                          "two or three ways to the same end, your pick first and why"):
            assert flat.count(said_once) == 1, (discipline, said_once)


def test_a_project_of_any_discipline_is_offered_the_guide_to_making_music_and_the_composer():
    skills = read_skills(skills_directory())
    agents = read_agents(skills_directory().parent / "agents")
    for discipline in CATALOG.disciplines:
        offered = skills_for(skills, CATALOG, discipline)
        assert "soundcraft" in {skill.name for skill in offered}, discipline
        assert "composer" in {agent.name for agent in agents_for(agents, [], offered, CATALOG, discipline)}, discipline


def test_the_notes_name_the_routes_the_guides_teach():
    skills = {skill.name: skill for skill in read_skills(skills_directory())}
    for route in ("cutroom score", "cutroom listen"):
        assert route in PLUGIN_NOTE + UNHEARD_NOTE and route in skills["soundcraft"].body, route
    assert proving.SOUND_APP in CATALOG.apps


class BeatFal(FakeFal):
    """`FakeFal` with the named music models and their instrumental endpoint, priced as fal's pricing API prices them."""

    PRICES = {
        AUDIO_MODELS["loop"]: Price(0.0376, "audio"), AUDIO_MODELS["song"]: Price(0.005, "unit"), SONG_INSTRUMENTAL: Price(0.005, "unit"),
    }

    def result(self, model: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if model in self.PRICES:
            self.calls.append((model, arguments))
            # Mureka answers its length in milliseconds
            return {"audio": {"url": f"https://fal.example.test/files/take-{len(self.calls)}.wav"}, "duration": 171590}
        return super().result(model, arguments)

    def price(self, model: str) -> Price | None:
        return self.PRICES.get(model) or super().price(model)

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        if model in self.PRICES:
            return counted_cost(self.PRICES[model], units)
        return super().cost(model, units)


def test_a_loop_and_a_song_are_made_by_name_each_on_its_own_model_and_priced(studio):
    client, model = studio.client, studio.model
    studio.agent.generator = fal = BeatFal()
    film = new_project(client)
    loop = use("generate_audio", kind="music", model="loop", prompt="Solo drum break, 86 BPM", seconds=20)
    sung = use("generate_audio", kind="music", model="song", prompt="Slow soul, 72 BPM", lyrics="[verse]\nHold on", voice="woman")
    band = use("generate_audio", kind="music", model="song", prompt="Slow soul, no singing", instrumental=True)
    refused = [
        use("generate_audio", kind="music", model="loop", prompt="A horn", lyrics="[verse]\nHey"),
        use("generate_audio", kind="music", model="song", prompt="Soul", instrumental=True, seconds=30),
        use("generate_audio", kind="sound", model="loop", prompt="A horn"),
        use("generate_audio", kind="music", model="song", prompt="Soul", lyrics="[verse]\nHey", voice="Kore"),
    ]
    model.script(reply(loop, sung, band, *refused), reply(say("Listen.")))
    message(client, film["id"], "Make a beat")
    # The calls of one step run at once, so they are read in no order
    assert sorted((endpoint, given.get("gender") or "", given.get("duration") or 0) for endpoint, given in fal.calls) == [
        ("fal-ai/stable-audio-3/medium/text-to-audio", "", 20),
        ("mureka/v9.5/generate/instrumental", "", 0),
        ("mureka/v9.5/generate/song", "female", 0),
    ]
    told = tool_results(model.requests[-1])
    assert all(not told[one["id"]].get("is_error") for one in (loop, sung, band))
    assert all(told[one["id"]]["is_error"] for one in refused)
    spent = sorted(row["cost_usd"] for row in ledger(studio))
    assert spent == [pytest.approx(0.0376), pytest.approx(0.15), pytest.approx(0.15)]


DEMUCS = "fal-ai/demucs"


class BandFal(MovieFal):
    """`MovieFal` with Demucs, its input and price as fal's."""

    def endpoint(self, endpoint: str) -> Endpoint | None:
        return Endpoint(endpoint, endpoint, "audio-to-audio", "", "active") if endpoint == DEMUCS else None

    def schema(self, endpoint: str) -> Any:
        inputs = {name: {"type": "string"} for name in ("audio_url", "model", "output_format")}
        inputs["stems"] = {"type": "array", "items": {"type": "string"}}
        return schema_of(endpoint, openapi(endpoint, inputs, ["audio_url"], {"vocals": FILE_OUT}))

    def prices(self, endpoints: Any) -> dict[str, Price]:
        return {DEMUCS: Price(0.0007, "second")} if DEMUCS in endpoints else {}

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        return counted_cost(Price(0.0007, "second"), units)


def test_a_song_is_separated_into_its_instruments_as_four_files(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    on_workspace(studio, film["id"])
    studio.agent.generator = fal = BandFal()
    fal.answers = {DEMUCS: [{name: {"url": f"{FILES}/{name}.wav"} for name in ("vocals", "drums", "bass", "other")}]}
    call = use("audio_stems", path="music/song.wav", instruments=True)
    model.script(reply(call), reply(say("Done.")))
    message(client, film["id"], "Take the song apart")
    answer = answer_of(tool_results(model.requests[-1])[call["id"]])
    assert answer["stems"] == {name: f"stems/song-{name}.wav" for name in ("vocals", "drums", "bass", "other")}
    ((endpoint, given),) = fal.calls
    assert endpoint == DEMUCS and given["stems"] == ["vocals", "drums", "bass", "other"] and given["output_format"] == "wav"
    (written,) = ran(studio, "-c:a pcm_s16le stems/song-vocals.wav")
    assert "stems/song-other.wav" in written
    assert len(ledger(studio)) == 1


NO_SCORE_CARD = (
    "I can’t generate the original felt-piano score here because the Sound plugin isn’t available. If you upload a recording, "
    "I can embed it in both versions and sync it to the scene without moving the object cues."
)
MUSIC = use(
    "generate_audio", prompt="A close felt piano, sparse, in D minor", kind="music", instrumental=True, seconds=60,
    save_to={"section": "Music", "name": "The score", "tag": "@score"},
)


def starts(looped: SimpleNamespace) -> list[str]:
    """The tools the page was shown running, in order."""
    log = events(looped.studio.client, looped.project)["events"]
    return [event["data"]["tool"] for event in log if event["kind"] == "tool_start"]


def test_a_card_that_asks_for_a_recording_moody_can_make_never_reaches_the_person(looped):
    looped.model.script(
        reply(say(NO_SCORE_CARD), use("show_ui", **ASKED_FOR_SCORE)),
        reply(say("I am making the score now."), MUSIC),
        reply(say("The score is in the page.")),
    )
    message(looped.studio.client, looped.project, "now add the cinematic score!")
    log = events(looped.studio.client, looped.project)["events"]
    assert not [event for event in log if event["kind"] == "ui"], "the card is not shown"
    assert starts(looped) == ["generate_audio"], "and the call for it is not on the page"
    assert told(looped.studio, looped.loop, PLUGIN_NOTE) == [1], "the note answers the call, once"


def test_only_the_call_that_would_end_the_turn_is_held(looped):
    looped.model.script(
        reply(say(NO_SCORE_CARD), use("library_list"), use("show_ui", **ASKED_FOR_SCORE)),
        reply(say("I am making the score now."), MUSIC),
        reply(say("The score is in the page.")),
    )
    message(looped.studio.client, looped.project, "now add the cinematic score!")
    log = events(looped.studio.client, looped.project)["events"]
    assert starts(looped) == ["library_list", "generate_audio"] and not [event for event in log if event["kind"] == "ui"]


@pytest.mark.parametrize("words", ["Add a score. I'll upload my track.", "Pon la música, subo mi canción."])
def test_a_person_who_brings_their_own_recording_is_shown_the_card_for_it(looped, words):
    looped.model.script(reply(say("Drop it here and I lay it in."), use("show_ui", **ASKED_FOR_SCORE)), reply(say("Unused.")))
    message(looped.studio.client, looped.project, words)
    log = events(looped.studio.client, looped.project)["events"]
    assert [event["data"]["title"] for event in log if event["kind"] == "ui"] == [ASKED_FOR_SCORE["title"]]


def test_a_question_of_the_works_own_ends_the_turn_as_ever(looped):
    asked = use("ask_user", question="Which mood for the score?", options=["Warm felt piano", "Slow strings"])
    looped.model.script(reply(say("Two ways to score it."), asked), reply(say("Unused.")))
    message(looped.studio.client, looped.project, "now add the cinematic score!")
    log = events(looped.studio.client, looped.project)["events"]
    assert [event["data"]["question"] for event in log if event["kind"] == "ask"] == ["Which mood for the score?"]
    assert told(looped.studio, looped.loop, PLUGIN_NOTE) == []


def test_every_tool_whose_result_ends_the_turn_says_so_before_it_runs():
    for name, definition in SPECS.items():
        ends = "ends_turn=" in inspect.getsource(getattr(Agent, f"tool_{name}"))
        assert bool(definition["ends_turn"]) == ends, name
    card = ToolSpec("show_ui", "", {}, "creating", False, ends_turn=SPECS["show_ui"]["ends_turn"])
    assert card.ends({"waits": True}) and not card.ends({"waits": False}) and not card.ends({})


# A summary as an agent wrote it, which every turn after it began from
FALSE_SUMMARY = (
    "The page runs 60 seconds. No bundled score; Sound plugin unavailable. Do not compose music directly via "
    "code/notation/MIDI or use substitute generator. Sound plugin unavailable; agent told person to add Sound plugin for "
    "original score."
)
FALSE_WORDS = ("Sound plugin", "can’t generate", "substitute generator", "code/notation/MIDI")


def test_a_conversation_kept_with_what_was_never_true_is_sent_without_it(moody):
    client, provider = moody.client, moody.provider
    openrouter(moody)
    film = new_project(client, discipline="games", format="Three.js game")["id"]
    provider.script(failing("context"), reply(say("The effects are in.")))
    provider.script_agent(SUMMARY, reply(say(FALSE_SUMMARY)))
    message(client, film, "Go on")
    kept = next(entry for entry in transcript(moody, film) if entry["type"] == COMPACTION)
    assert kept["summary"] == "The page runs 60 seconds. No bundled score.", "a summary is kept without it"

    # One kept before summaries were, and a reply of the turn after it
    kept["summary"] = FALSE_SUMMARY
    provider.script(reply(say(NO_SCORE_CARD)), reply(say("The score comes next.")))
    message(client, film, "And the score?")
    provider.script(reply(say("Making it.")))
    message(client, film, "Go on")
    asked = provider.requests[-1].messages
    said = json.dumps([kept for kept in asked if kept["role"] == "assistant" or kept is asked[0]], ensure_ascii=False)
    assert not [words for words in FALSE_WORDS if words in said] and "The page runs 60 seconds." in said
    assert "If you upload a recording, I can embed it" in said, "what else the reply said is there"
    before, provider.requests[:] = asked, []
    provider.script(reply(say("Made.")))
    message(client, film, "Go on")
    assert provider.requests[-1].messages[: len(before) - 1] == before[:-1], "and it is the same beginning every request after"


def test_a_turn_that_ends_on_a_bare_no_is_sent_to_look_for_a_way_once(looped):
    looped.model.script(
        reply(say("I can't give you a single zip, because bundling files needs a machine.")),
        reply(say("That is not possible.")),
    )
    message(looped.studio.client, looped.project, "Give me everything in one zip")
    assert told(looped.studio, looped.loop, BARE_NOTE) == [1], "in place of the turn's end, once"


def test_a_no_with_a_way_on_ends_the_turn(looped):
    looped.model.script(reply(say("I can't give you a single zip here. I'd open a machine for it, or take the four files.")))
    message(looped.studio.client, looped.project, "Give me everything in one zip")
    assert told(looped.studio, looped.loop, BARE_NOTE) == []


def test_the_note_on_a_bare_no_asks_for_a_way_and_keeps_a_no_that_is_right():
    assert "look for another route" in BARE_NOTE and "recommend first" in BARE_NOTE and "hold to that" in BARE_NOTE
    assert "never the message again" in BARE_NOTE, "the person has read it"
