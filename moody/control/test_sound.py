# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Sound a person asks for is made by the agent and heard by the person: never handed back as a plug-in to add, never delivered silent.

The first tests read `proving.py` alone, on messages agents wrote. The rest
run a project's agent on the fakes of `test_own_loop.py`, on both loops.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

import proving
from generation import AUDIO_MODELS, SONG_INSTRUMENTAL, Endpoint, Price, counted_cost, schema_of
from proving import PLUGIN_NOTE, UNHEARD_NOTE, asks_for_plugin, audible, changes_sound
from definitions import agents_for, read_agents, read_skills, skills_directory, skills_for
from models import CLAUDE_SDK, MOODY
from scripted_fal import FILES, openapi
from test_api import CATALOG, WAV, FakeFal, events, message, new_project, probe, reply, say, start_engine, studio, tool_results, use
from test_movie_tools import FILE_OUT, MovieFal, answer_of, ledger, on_workspace, ran
from test_own_loop import moody, on, stand_in

__all__ = ["moody", "studio"]

SCORE = "Create a one-minute experience and compose a cinematic score for it, like Ableton with a lot of tracks and effects."


@pytest.mark.parametrize(
    "said",
    [
        "Yes, SoundCraft is the multitrack studio here. The Sound plugin isn’t connected, so I can prepare the mix session.",
        "I can’t generate the original score yet. Add the Sound plugin for that part.",
        "Please add the **Sound plugin** so I can create the original cinematic score and synchronize it with the whale.",
        "I still can’t generate the score without the Sound plugin. I’ll add a way to play your own track.",
        "The music connector is not available in this session.",
        "You'll need to enable the audio add-on first.",
        "Por favor agrega el plugin de sonido para continuar.",
        "El complemento de sonido no está disponible.",
    ],
)
def test_a_message_that_asks_for_a_plug_in_or_says_one_is_missing_is_seen(said):
    assert asks_for_plugin(said)


@pytest.mark.parametrize(
    "said",
    [
        "I added a warm reverb plug-in to the piano bus.",
        "I put the hall on a send and two plug-ins on the master.",
        "The editor stopped because the two project plugins, AdvancedSessions and AdvancedSteamSessions, have no build for this engine.",
        "The build has started again with those four plugins off.",
        "Next build error: a JSON plugin uses an old metadata format that 5.9 rejects.",
        "Install the WordPress plugin from the zip I made.",
        "In Unreal, enable the Movie Render Queue plugin.",
        "The treg connector works, but I can't use Bob's voice through it.",
        "The GitHub connector isn't connected; connect it in the Environment panel.",
        "Load it as a classic script after `piano.js`.",
        "Your track is ready. Press play.",
    ],
)
def test_a_message_about_a_programs_own_plug_ins_a_service_the_person_connects_or_finished_work_is_left_alone(said):
    assert not asks_for_plugin(said)


def test_a_session_of_sound_is_changed_by_what_edits_it_and_not_by_what_reads_plays_or_saves_it():
    changed = lambda command, app="soundcraft": changes_sound(app, "engine.execute", {"command": command})
    assert all(changed(command) for command in ("track.new", "midi.add_notes", "file.import_audio", "mix.set_send", "marker.add"))
    assert not any(changed(command) for command in ("session.inspect", "session.save", "transport.play", "track.list"))
    assert not changes_sound("soundcraft", "session.inspect", None) and not changes_sound("soundcraft", "engine.commands", {"filter": "track"})
    assert not changed("timeline.place", "filmcraft"), "a cut is a picture, which its own note covers"
    assert audible([{"kind": "image"}, {"kind": "audio"}]) and audible([{"kind": "video"}])
    assert not audible([]) and not audible([{"kind": "image"}, {"title": "a step of a plan"}])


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


def test_an_agent_that_goes_on_without_the_sound_it_was_asked_for_is_set_right_at_its_next_step_and_only_once(moody):
    project = new_project(moody.client, discipline="games", format="Three.js game")
    moody.provider.script(
        reply(say("The Sound plugin isn't connected. Add the Sound plugin for that part."), use("library_list")),
        reply(say("I still can't write it without the Sound plugin."), use("library_list")),
        reply(say("The picture is done.")),
    )
    message(moody.client, project["id"], SCORE)
    assert told(moody, MOODY, PLUGIN_NOTE) == [1], "with the results of the step that said it"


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
    assert "Generation: available for pictures, video, and sound (music, effects, and voices); nothing has to be added or turned on" in state
    flat = " ".join(request.system.split())
    assert "nor ask them for a plug-in or for what you can make (music, a voice)" in flat
    assert "Work that should have sound is not ready until it is heard" in flat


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
