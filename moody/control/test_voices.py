# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A person's own voice (`voices.py`, `voice_prepare.py`): cloned, spoken with, kept to its account, and deleted.

The workspace's preparation of recordings runs for real on sound made with
ffmpeg here (`voice_prepare.prepare`). Everything else runs the agent's tools
end to end over the API: treg, and Fish Audio behind it, is the scripted
stand-in (`scripted_treg.py`) the connector relay reaches, and the workspace
answers the preparation with what the test scripts it to have found, so
every check reads what Fish was sent, what the account's records hold, and
what the agent and the page were told.
"""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

import relay
import treg as treg_module
import voice_prepare
import agent_generation
import service as service_module
import voices
from agent import SPECS, Agent
from api import create_app
from definitions import operators, read_agents, read_skills
from scripted_treg import CLONE, FORGET, SPEAK, ScriptedTreg
from service import Sessions
from test_api import (
    ALICE,
    APP_CLIENT,
    BOB,
    CATALOG,
    SECRET,
    SECRETS,
    SLUG,
    FakeFal,
    FakeGitHub,
    FakeLauncher,
    FakeStore,
    InlineJobs,
    ScriptedLoop,
    auth,
    config,
    message,
    new_project,
    reply,
    say,
    tool_results,
    turn_state,
    use,
    write_definitions,
)
from treg import Treg

TREG_TOKEN = "treg-team-token"
SCRIPT = [
    "On the fourteenth of March, 2026, the river rose by three metres near Saint-Étienne.",
    "Look at that! Red, green, gold, and blue: every kite is up at once!",
    "Have you ever wondered... why the bakery smells best at dawn? \"Because we start early,\" said Noor.",
]
# Fish's id of the voice the stand-in makes, which nothing the person or a page sees may hold
MADE_ID = "voice-bob"


@pytest.fixture
def voiced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """The Studio's backend with treg connected through the relay to the stand-in, the agent running turns inline."""
    monkeypatch.setattr(treg_module, "POLL_LEAST_SECONDS", 0.0)
    skills_folder, agents_folder = write_definitions(tmp_path)
    store, launcher, jobs, model = FakeStore(), FakeLauncher(), InlineJobs(), ScriptedLoop()
    store.tables["connector_orphans"] = {}
    model.stop_hooks = False
    settings = config(anthropic_key="sk-ant-test", fal_key="fal-test", github_app_client_id=APP_CLIENT,
                      github_app_client_secret=SECRETS[APP_CLIENT], github_app_slug=SLUG, secret_key=SECRET,
                      api_url="https://api.moody.test", treg_token=TREG_TOKEN, loop_root=str(tmp_path / "loop"),
                      loop_cli="/bin/true")
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, FakeGitHub())
    jobs.sessions = sessions
    scripted = ScriptedTreg()
    sessions.relayer = relay.Relay({"treg": TREG_TOKEN}, transport=scripted.transport)
    skills, agents = read_skills(skills_folder), read_agents(agents_folder)
    derived = operators(agents_folder, CATALOG, skills)
    agent = Agent(sessions, model, FakeFal(), skills, agents, derived)
    agent.treg = Treg(TREG_TOKEN, transport=scripted.transport, resolve=scripted.resolve)
    agent.heartbeat_seconds = 3600
    agent.approval_poll_seconds = 0.01
    jobs.agent = agent
    with TestClient(create_app(sessions, settings, CATALOG, skills, agents, derived)) as client:
        yield SimpleNamespace(client=client, sessions=sessions, store=store, launcher=launcher, model=model, agent=agent, treg=scripted)


def told(voiced: Any, step: int, call: dict[str, Any]) -> dict[str, Any]:
    """What the agent was told a call answered, at the model request `step`."""
    return tool_results(voiced.model.requests[step])[call["id"]]


def answer_of(voiced: Any, step: int, call: dict[str, Any]) -> dict[str, Any]:
    """A call's answer as JSON, where it worked."""
    result = told(voiced, step, call)
    assert not result.get("is_error"), result["content"]
    return json.loads(result["content"])


def recording(voiced: Any, project_id: str, tag: str, user_id: str = ALICE.id, section: str = "Voices") -> None:
    """A recording the person gave, as a card's slot or an attachment leaves one in the library."""
    path = f"{user_id}/{project_id}/{tag.lstrip('@')}.m4a"
    voiced.store.files[path] = (b"ftyp M4A a person reading", "audio/mp4")
    voiced.store.insert("assets", {"project_id": project_id, "user_id": user_id, "section": section, "name": tag.lstrip("@"),
                                   "tag": tag, "media": [{"kind": "audio", "path": path, "name": f"{tag.lstrip('@')}.m4a"}]})


def workspace_finds(voiced: Any, sources: list[dict[str, Any]], clips: list[dict[str, Any]] | None = None, transcribed: bool = True) -> None:
    """Script what the workspace's preparation finds (`voice_prepare.prepare`), as its last line prints it."""
    if clips is None:
        clips = [{"path": f"/w/clip-{n:02d}.wav", "seconds": 25.0, "sources": [n - 1], "whole": True} for n in range(1, len(sources) + 1)]
    found = {"sources": [{"index": n, "seconds": 26.0, "speech_seconds": 24.0, "level_db": -14.0, "floor_db": -60.0,
                          "silent": False, "noisy": False, **source} for n, source in enumerate(sources)],
             "clips": clips, "language": "en", "transcribed": transcribed, "why_not": "" if transcribed else "faster-whisper is not installed"}
    voiced.launcher.answers = [("MOODY_VOICE_PREPARE", (0, "noise from ffmpeg\n" + voices.MARK + json.dumps(found) + "\n"))]


def fish_calls(voiced: Any, tool: str) -> list[httpx.Request]:
    """The requests that reached Fish's tool through treg."""
    return [request for called, request in voiced.treg.calls if called == tool]


def clone_mara(voiced: Any, project_id: str) -> dict[str, Any]:
    """Alice's three readings of the script, cloned as Mara; the call's answer."""
    for n in (1, 2, 3):
        recording(voiced, project_id, f"@para-{n}")
    workspace_finds(voiced, [{"heard": paragraph} for paragraph in SCRIPT])
    cloned = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    voiced.model.script(reply(cloned), reply(say("Your voice is ready.")))
    message(voiced.client, project_id, "Here are my recordings")
    return answer_of(voiced, 1, cloned)


def cleared_workspace(voiced: Any) -> bool:
    """Whether the folder the preparation worked in was removed from the workspace after it ran."""
    commands = [command for _, command in voiced.launcher.commands]
    prepared = next(at for at, command in enumerate(commands) if "MOODY_VOICE_PREPARE" in command)
    return any(command.startswith("rm -rf ") and "/.voice/" in command for command in commands[prepared + 1 :])


def log_text(voiced: Any) -> str:
    """Every event of every project's log, as text."""
    return json.dumps(list(voiced.store.tables["project_events"].values()), default=str)


# The workspace's preparation, on real sound


def tone(path: Path, seconds: float, noise: float = 0.002, silent: bool = False) -> Path:
    """A recording made with ffmpeg: a voice-like tone in bursts with pauses, over a hiss of `noise`, or silence."""
    source = "anullsrc=r=44100:cl=mono" if silent else (
        f"aevalsrc='0.3*sin(2*PI*190*t)*sin(2*PI*3*t)*gt(mod(t\\,1.2)\\,0.25)+{noise}*(random(0)-0.5)':s=44100"
    )
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", source, "-t", str(seconds), str(path)], check=True)
    return path


def test_recordings_are_judged_cleaned_and_cut_into_clips_the_service_takes(tmp_path):
    files = [tone(tmp_path / "one.m4a", 26), tone(tmp_path / "short.wav", 6), tone(tmp_path / "long.wav", 70),
             tone(tmp_path / "quiet.wav", 12, silent=True)]
    job = {"folder": str(tmp_path / "work"), "language": "en",
           "sources": [*({"kind": "file", "path": str(path)} for path in files), {"kind": "file", "path": str(tmp_path / "gone.wav")}]}
    found = voice_prepare.prepare(job)
    one, short, long, quiet, gone = found["sources"]
    assert not one["silent"] and not one["noisy"] and 15 < one["speech_seconds"] < one["seconds"], "the pauses are not speech"
    assert quiet["silent"] and "error" in gone
    assert found["transcribed"] is False and found["why_not"], "a workspace without faster-whisper says why nothing was heard"
    clips = found["clips"]
    assert all(voice_prepare.CLIP_LEAST_SECONDS <= clip["seconds"] <= voice_prepare.CLIP_MOST_SECONDS for clip in clips), clips
    assert clips[0]["sources"] == [0] and clips[0]["whole"], "a recording of the right length is a clip of its own, whole"
    assert clips[1]["sources"] == [1, 2] and not clips[1]["whole"], "a short recording is joined to the next"
    assert sum(1 for clip in clips if 2 in clip["sources"]) >= 2, "a long recording is cut"
    assert all(3 not in clip["sources"] for clip in clips), "silence is in no clip"
    with wave.open(clips[0]["path"]) as read:
        assert (read.getnchannels(), read.getframerate(), read.getsampwidth()) == (1, 44100, 2)
        assert read.getnframes() / 44100 < 26, "the silence at its ends is trimmed"


def test_a_file_with_no_sound_is_told_as_unreadable_not_silent_and_long_recordings_are_read_in_part(tmp_path):
    document = tmp_path / "notes.m4a"
    document.write_bytes(b"not a recording at all")
    long = tone(tmp_path / "talk.wav", voice_prepare.RECORDING_MOST_SECONDS + 20)
    found = voice_prepare.prepare({"folder": str(tmp_path / "work"),
                                   "sources": [{"kind": "file", "path": str(document)}, {"kind": "file", "path": str(long)}]})
    unreadable, talk = found["sources"]
    assert unreadable["error"] == "it holds no sound that could be read" and "silent" not in unreadable
    assert voices.judged_refusal(found, ["@notes", "@talk"]).startswith("@notes could not be used (it holds no sound")
    assert talk["seconds"] == voice_prepare.RECORDING_MOST_SECONDS, "only so much of a recording is read"


def test_a_recording_drowned_in_noise_is_judged_too_noisy(tmp_path):
    found = voice_prepare.prepare({"folder": str(tmp_path / "work"), "sources": [{"kind": "file", "path": str(tone(tmp_path / "loud.wav", 20, noise=0.9))}]})
    assert found["sources"][0]["noisy"] and not found["sources"][0]["silent"]


def test_text_written_without_spaces_matches_a_reading_that_pauses_elsewhere_and_not_another_text():
    shown = "旁白：保持灯亮着，玛拉，直到最后一条船回家。"
    assert voices.heard_share("保持灯亮着玛拉直到最后一条船回家", shown) >= voices.MATCHED_SHARE
    assert voices.heard_share("ひかりをともしてね、マラ。", "ひかりを ともしてね マラ") >= voices.MATCHED_SHARE
    assert voices.heard_share("今天我们聊面包", shown) < voices.MATCHED_SHARE


def test_a_reading_with_slips_matches_its_paragraph_and_another_text_does_not():
    slipped = "On the fourteenth of March 2026 the river rose by three meters near Saint Etienne"
    assert voices.heard_share(SCRIPT[0], slipped) >= voices.MATCHED_SHARE
    assert voices.heard_share(SCRIPT[0], "Welcome back to the podcast, today we talk about sourdough.") < 0.3
    checked = voices.script_check(SCRIPT, {"transcribed": True, "sources": [{"heard": slipped}, {"heard": SCRIPT[1]}, {"heard": "hello"}]})
    assert [entry["matches"] for entry in checked] == [True, True, False] and checked[2]["heard"] == "hello"
    whole = voices.script_check(SCRIPT, {"transcribed": True, "sources": [{"heard": " ".join(SCRIPT)}]})
    assert whole == [{"paragraph": "all", "heard_share": 1.0, "matches": True}], "one recording of every paragraph is held to the whole"


# Cloning


def test_the_persons_readings_become_a_voice_of_their_account_kept_in_voices_with_no_provider_id_shown(voiced):
    film = new_project(voiced.client)
    made = clone_mara(voiced, film["id"])
    assert made["voice"] == "@mara-voice" and made["ready"] and made["clips"] == 3
    assert [entry["matches"] for entry in made["script_check"]] == [True, True, True]
    (create,) = fish_calls(voiced, CLONE)
    body = create.content
    assert body.count(b'name="voices"; filename=') == 3 and b"bytes of clip-01.wav" in body, "the cleaned clips, as files"
    for field, value in (("visibility", b"private"), ("train_mode", b"fast"), ("type", b"tts"), ("title", b"Mara")):
        assert f'name="{field}"\r\n\r\n'.encode() + value in body
    assert body.count(b'name="texts"') == 3 and SCRIPT[1].encode() in body, "each clip goes with the paragraph it read"
    assert create.headers["x-treg-token"] == TREG_TOKEN, "Moody's credential, added by the relay"
    record = voiced.store.connector_resources[("treg", MADE_ID)]
    assert record["user_id"] == ALICE.id and record["kind"] == "voice" and record["name"] == "Mara"
    entry = next(row for row in voiced.store.tables["assets"].values() if row["tag"] == "@mara-voice")
    assert entry["section"] == "Voices" and record["asset_id"] == entry["id"] and len(entry["media"]) == 3
    assert entry["metadata"]["voice"]["provider"] == "fishaudio" and entry["metadata"]["voice"]["recordings"] == ["@para-1", "@para-2", "@para-3"]
    assert MADE_ID not in json.dumps(entry) and MADE_ID not in log_text(voiced), "the id is in no entry, event, or answer"
    assert MADE_ID not in told(voiced, 1, {"id": next(iter(tool_results(voiced.model.requests[1])))})["content"]
    library = voiced.client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()
    assert MADE_ID not in json.dumps(library), "nor in the library the page shows"
    assert cleared_workspace(voiced), "the copies of the recordings leave the workspace once the clips are read"


def test_a_recording_that_is_not_the_script_waits_for_the_persons_word_that_it_is_their_voice(voiced):
    film = new_project(voiced.client)
    recording(voiced, film["id"], "@memo", section="Attachments")
    workspace_finds(voiced, [{"speech_seconds": 70.0}], transcribed=False)
    unasked = use("voice_clone", name="Me", samples=["@memo"])
    asked = use("voice_clone", name="Me", samples=["@memo"], confirmed=True)
    voiced.model.script(reply(unasked), reply(asked), reply(say("Ready.")))
    message(voiced.client, film["id"], "Use this memo of mine")
    refused = told(voiced, 1, unasked)
    assert refused["is_error"] and "Is this your voice?" in refused["content"]
    made = answer_of(voiced, 2, asked)
    assert made["voice"] == "@me-voice" and "script_check" not in made
    assert len(fish_calls(voiced, CLONE)) == 1, "only the call with their word reached Fish"
    assert b'name="texts"' not in fish_calls(voiced, CLONE)[0].content, "nothing heard, so no transcript is sent"


@pytest.mark.parametrize(
    ("found", "said"),
    [
        ({"silent": True}, "@para-1 is silent"),
        ({"noisy": True}, "@para-1 is too noisy"),
        ({"speech_seconds": 8.0}, "about 24 seconds of speech; a voice needs at least 30"),
        ({"error": "its sound could not be read"}, "@para-1 could not be used (its sound could not be read)"),
    ],
)
def test_recordings_that_will_not_do_are_refused_in_a_sentence_saying_what_to_ask_for_and_nothing_is_cloned(voiced, found, said):
    film = new_project(voiced.client)
    recording(voiced, film["id"], "@para-1")
    recording(voiced, film["id"], "@para-2")
    workspace_finds(voiced, [found, {"speech_seconds": 16.0}])
    cloned = use("voice_clone", name="Mara", samples=["@para-1", "@para-2"], script=SCRIPT[:2])
    voiced.model.script(reply(cloned), reply(say("Please record again.")))
    message(voiced.client, film["id"], "Recorded")
    refused = told(voiced, 1, cloned)
    assert refused["is_error"] and said in refused["content"], refused["content"]
    assert not fish_calls(voiced, CLONE) and not voiced.store.connector_resources
    assert cleared_workspace(voiced), "nor do refused recordings stay there"


def test_a_reading_that_does_not_match_the_script_is_told_as_a_fact_and_the_voice_is_made(voiced):
    film = new_project(voiced.client)
    for n in (1, 2, 3):
        recording(voiced, film["id"], f"@para-{n}")
    stumbled = "Look at that! Red, green, gold and blue, every kite... wow, welcome back"
    workspace_finds(voiced, [{"heard": SCRIPT[0]}, {"heard": stumbled}, {"heard": SCRIPT[2]}])
    cloned = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    voiced.model.script(reply(cloned), reply(say("Ready.")))
    message(voiced.client, film["id"], "Done")
    made = answer_of(voiced, 1, cloned)
    assert made["ready"] and made["script_check"][1]["matches"] is False and "welcome back" in made["script_check"][1]["heard"]
    body = fish_calls(voiced, CLONE)[0].content
    assert b"welcome back" in body and SCRIPT[1].encode() not in body, "a clip goes with what was heard of it"


def test_a_recording_passed_as_the_script_that_does_not_read_it_waits_for_the_persons_word(voiced):
    film = new_project(voiced.client)
    for n in (1, 2, 3):
        recording(voiced, film["id"], f"@para-{n}")
    workspace_finds(voiced, [{"heard": SCRIPT[0]}, {"heard": "Welcome back to my channel, friends."}, {"heard": SCRIPT[2]}])
    unasked = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    asked = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT, confirmed=True)
    voiced.model.script(reply(unasked), reply(asked), reply(say("Ready.")))
    message(voiced.client, film["id"], "Done")
    held = told(voiced, 1, unasked)
    assert held["is_error"] and held["content"].startswith("@para-2 does not read") and "Is this your voice?" in held["content"]
    assert answer_of(voiced, 2, asked)["ready"] and len(fish_calls(voiced, CLONE)) == 1, "only the call with their word reached Fish"


def test_a_voice_service_out_of_reach_is_one_sentence_that_sends_the_agent_to_a_stock_voice(voiced):
    film = new_project(voiced.client)
    voiced.treg.refusing[CLONE] = (503, {"message": "upstream unavailable"}, False)
    recording(voiced, film["id"], "@para-1")
    workspace_finds(voiced, [{"speech_seconds": 40.0, "heard": SCRIPT[0]}])
    cloned = use("voice_clone", name="Mara", samples=["@para-1"], script=SCRIPT[:1])
    voiced.model.script(reply(cloned), reply(say("I'll use a stock voice.")))
    message(voiced.client, film["id"], "Go")
    refused = told(voiced, 1, cloned)
    assert refused["is_error"] and refused["content"] == voices.NOT_MADE
    assert not voiced.store.connector_resources and not [row for row in voiced.store.tables["assets"].values() if row["section"] == "Voices" and row["tag"].endswith("-voice")]


def test_a_name_the_account_already_gave_a_voice_is_refused_before_any_work(voiced):
    film = new_project(voiced.client)
    clone_mara(voiced, film["id"])
    again = use("voice_clone", name="mara", samples=["@para-1"], script=SCRIPT[:1])
    voiced.model.script(reply(again), reply(say("Use it.")))
    message(voiced.client, film["id"], "Again")
    refused = told(voiced, 3, again)
    assert refused["is_error"] and "already has a voice named mara" in refused["content"]
    assert len(fish_calls(voiced, CLONE)) == 1


# Speaking


def test_speech_in_the_persons_own_voice_is_spoken_at_fish_and_kept_shown_and_charged_like_a_stock_voice(voiced):
    client, store = voiced.client, voiced.store
    film = new_project(client)
    clone_mara(voiced, film["id"])
    line = use("generate_audio", kind="speech", prompt="Welcome to the valley.", voice="@mara-voice",
               save_to={"section": "Voice-over", "name": "Opening", "tag": "@opening"})
    voiced.model.script(reply(line), reply(say("Here it is.")))
    message(client, film["id"], "Narrate the opening")
    result = told(voiced, 3, line)
    assert not result.get("is_error") and "Saved to @opening" in result["content"] and MADE_ID not in result["content"]
    (spoken,) = fish_calls(voiced, SPEAK)
    assert json.loads(spoken.content) == {"text": "Welcome to the valley.", "reference_id": MADE_ID, "format": "wav", "sample_rate": 44100}
    assert spoken.headers["model"] == "s2.1-pro"
    opening = next(row for row in store.tables["assets"].values() if row["tag"] == "@opening")
    assert opening["media"][0]["kind"] == "audio" and store.files[opening["media"][0]["path"]][0].startswith(b"RIFF")
    ended = [event for event in store.tables["project_events"].values() if event["kind"] == "tool_end" and event["data"].get("call_id") == line["id"]]
    assert ended and ended[0]["data"]["media"] and ended[0]["data"]["credits"] > 0, "shown with a player and charged"
    charges = [row for row in store.tables["credit_ledger"].values() if str(row.get("reference", "")).endswith(":take1")]
    assert len(charges) == 1 and charges[0]["reason"] == "sound"


def test_the_accounts_voice_is_named_in_its_other_projects_states_and_speaks_there_by_name(voiced):
    client = voiced.client
    film = new_project(client)
    clone_mara(voiced, film["id"])
    other = new_project(client, name="Ad")
    line = use("generate_audio", kind="speech", prompt="Hello.", voice="MARA")
    voiced.model.script(reply(line), reply(say("Done.")))
    message(client, other["id"], "Say hello in my voice")
    assert "Your own voices (generate_audio voice, by name): Mara" in turn_state(voiced.model.requests[2])
    assert not told(voiced, 3, line).get("is_error") and len(fish_calls(voiced, SPEAK)) == 1


def test_a_voice_of_another_account_is_refused_by_name_and_through_treg_call_and_one_made_there_is_recorded(voiced):
    client, store = voiced.client, voiced.store
    film = new_project(client)
    store.moody_connector_own("treg", "voice-of-noor", BOB.id, None, "voice")
    store.connector_resources[("treg", "voice-of-noor")]["name"] = "Noor"
    by_name = use("generate_audio", kind="speech", prompt="Hi.", voice="Noor")
    direct = use("treg_call", tool=SPEAK, input={"text": "Hi.", "reference_id": "voice-of-noor"}, headers={"model": "s2.1-pro"})
    blended = use("treg_call", tool=SPEAK, input={"text": "Hi.", "reference_id": ["voice-alice-own", "voice-of-noor"]})
    forget = use("treg_call", tool=FORGET, input={"id": "voice-of-noor"})
    forget_listed = use("treg_call", tool=FORGET, input={"id": ["voice-alice-own", "voice-of-noor"]})
    shouted = use("treg_call", tool=SPEAK.upper(), input={"text": "Hi.", "reference_id": "voice-of-noor"})
    made = use("treg_call", tool=CLONE, input={"type": "tts", "title": "Me"}, files=[{"field": "voices", "tag": "@para-1"}])
    relayed = use("connector_call", connector="treg", method="POST", path=f"call/{CLONE}", body={"type": "tts", "title": "Me"})
    recording(voiced, film["id"], "@para-1")
    voiced.model.script(reply(by_name), reply(direct), reply(blended), reply(forget), reply(shouted), reply(made), reply(relayed),
                        reply(forget_listed), reply(say("Done.")))
    message(client, film["id"], "Speak as Noor")
    assert told(voiced, 1, by_name)["is_error"] and "Noor is no voice of this account" in told(voiced, 1, by_name)["content"]
    for step, call in ((2, direct), (3, blended), (5, shouted)):
        refused = told(voiced, step, call)
        assert refused["is_error"] and "no voice voice-of-noor" in refused["content"], refused["content"]
    assert told(voiced, 4, forget)["is_error"] and told(voiced, 8, forget_listed)["is_error"], "only its maker deletes a voice"
    for step, call in ((6, made), (7, relayed)):
        refused = told(voiced, step, call)
        assert refused["is_error"] and "only with the agent's voice.clone" in refused["content"], "a voice is cloned with its checks alone"
    assert not fish_calls(voiced, SPEAK) and not fish_calls(voiced, FORGET) and not fish_calls(voiced, CLONE), "none of them reached Fish"


def test_the_voice_tools_are_the_agents_own_and_say_whose_voice_it_may_be():
    clone = SPECS["voice_clone"]
    described = " ".join(clone["description"].split())
    assert clone["main_only"] and SPECS["voice_delete"]["main_only"], "a subagent cannot ask the person for their word"
    assert "never anyone else's, and never a public figure's" in described and "Is this your voice?" in described
    assert not any(word in described.lower() for word in ("credit", "price", "cost", "$"))
    assert "voice.clone" in SPECS["generate_audio"]["description"]
    assert "enum" not in SPECS["generate_audio"]["input_schema"]["properties"]["voice"]


# Deleting


def test_deleting_a_voice_removes_it_at_fish_with_its_entry_and_record_and_names_the_recordings_kept(voiced):
    client, store = voiced.client, voiced.store
    film = new_project(client)
    clone_mara(voiced, film["id"])
    entry = next(row for row in store.tables["assets"].values() if row["tag"] == "@mara-voice")
    clips = [item["path"] for item in entry["media"]]
    deleted = use("voice_delete", voice="Mara")
    voiced.model.script(reply(deleted), reply(say("Your voice is deleted.")))
    message(client, film["id"], "Delete my voice")
    said = answer_of(voiced, 3, deleted)
    assert said == {"deleted": "Mara", "recordings_kept": ["@para-1", "@para-2", "@para-3"]}
    (gone,) = fish_calls(voiced, FORGET)
    assert gone.method == "DELETE" and gone.url.params["id"] == MADE_ID, "deleted at Fish, at a balance of nothing"
    assert ("treg", MADE_ID) not in store.connector_resources
    assert not any(row["tag"] == "@mara-voice" for row in store.tables["assets"].values())
    assert not any(path in store.files for path in clips), "the cleaned clips go with it"


def test_deleting_the_project_keeps_the_voice_and_deleting_the_account_deletes_it_at_fish(voiced):
    client, store, sessions = voiced.client, voiced.store, voiced.sessions
    film = new_project(client)
    clone_mara(voiced, film["id"])
    assert client.delete(f"/v1/projects/{film['id']}", headers=auth("alice-token")).status_code == 204
    assert store.connector_resources[("treg", MADE_ID)]["name"] == "Mara", "the account's voice outlives the project"
    # What the database's trigger leaves as the account is deleted (`20261223000000_voices.sql`)
    del store.connector_resources[("treg", MADE_ID)]
    store.tables["connector_orphans"][("treg", MADE_ID)] = {"connector": "treg", "resource_id": MADE_ID, "kind": "voice", "orphaned_at": "2026-12-14T00:00:00+00:00"}
    voiced.treg.refusing[FORGET] = (503, {"message": "upstream unavailable"}, False)
    assert sessions.forget_orphans() == 0 and store.tables["connector_orphans"], "a refusal is asked again next round"
    other = new_project(client, token="bob-token")
    taken = use("treg_call", tool=SPEAK, input={"text": "Hi.", "reference_id": MADE_ID})
    voiced.model.script(reply(taken), reply(say("No.")))
    message(client, other["id"], "Speak with that id", token="bob-token")
    refused = tool_results(voiced.model.requests[-1])[taken["id"]]
    assert refused["is_error"] and f"no voice {MADE_ID}" in refused["content"], refused["content"]
    assert not fish_calls(voiced, SPEAK), "a voice waiting to be deleted is no other account's to use"
    del voiced.treg.refusing[FORGET]
    assert sessions.reconcile()["orphans_forgotten"] == 1
    assert [request.url.params["id"] for request in fish_calls(voiced, FORGET)][-1] == MADE_ID
    assert not store.tables["connector_orphans"]


def test_deleting_a_voices_entry_from_the_library_deletes_the_voice_at_fish_at_a_balance_of_nothing(voiced):
    client, store = voiced.client, voiced.store
    film = new_project(client)
    clone_mara(voiced, film["id"])
    store.profiles[ALICE.id]["credits"] = 0
    entry = next(row for row in store.tables["assets"].values() if row["tag"] == "@mara-voice")
    route = f"/v1/projects/{film['id']}/library/{entry['id']}"
    assert client.delete(route, headers=auth("bob-token")).status_code == 404, "another account's delete reaches nothing"
    voiced.treg.refusing[FORGET] = (503, {"message": "upstream unavailable"}, False)
    kept = client.delete(route, headers=auth("alice-token"))
    assert kept.status_code == 503 and kept.json()["detail"] == service_module.VOICE_NOT_DELETED
    assert ("treg", MADE_ID) in store.connector_resources and entry["id"] in store.tables["assets"], (
        "a voice Fish still holds keeps its entry and its record"
    )
    del voiced.treg.refusing[FORGET]
    assert client.delete(route, headers=auth("alice-token")).status_code == 204
    assert [request.url.params["id"] for request in fish_calls(voiced, FORGET)][-1] == MADE_ID
    assert ("treg", MADE_ID) not in store.connector_resources and entry["id"] not in store.tables["assets"]
    assert store.profiles[ALICE.id]["credits"] == 0, "nothing was charged for it"


def test_a_voice_is_not_made_on_an_answer_the_pages_countdown_could_have_sent(voiced):
    client = voiced.client
    film = new_project(client)
    for n in (1, 2, 3):
        recording(voiced, film["id"], f"@para-{n}")
    defaulted = use("ask_user", question="Make your voice again?", options=["Yes", "No"], recommended="Yes")
    cloned = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    asked = use("ask_user", question="Make your voice again?", options=["Yes", "No"])
    again = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    voiced.model.script(reply(defaulted), reply(cloned), reply(asked), reply(again), reply(say("Your voice is ready.")))
    message(client, film["id"], "Narrate it")
    workspace_finds(voiced, [{"heard": paragraph} for paragraph in SCRIPT])
    message(client, film["id"], "Yes")
    refused = told(voiced, 2, cloned)
    assert refused.get("is_error") and not fish_calls(voiced, CLONE), "nothing was made on the recommendation"
    assert agent_generation.VOICE_ON_DEFAULT in refused["content"]
    message(client, film["id"], "Yes")
    assert answer_of(voiced, 4, again)["voice"] == "@mara-voice" and len(fish_calls(voiced, CLONE)) == 1, (
        "the person's own answer to a question that waited for them makes it"
    )


def test_recordings_sent_on_a_card_that_could_count_down_make_the_voice_and_its_untouched_lock_in_does_not(voiced):
    client, store = voiced.client, voiced.store
    film = new_project(client)
    for n in (1, 2, 3):
        recording(voiced, film["id"], f"@para-{n}")
    slots = {"type": "stack", "children": [
        {"type": "text", "text": paragraph} if index % 2 == 0 else
        {"type": "upload", "id": f"para_{index // 2 + 1}", "accept": "audio", "record": True, "section": "Voices"}
        for index, paragraph in enumerate(item for text in SCRIPT for item in (text, text))
    ]}
    card = use("show_ui", title="Read these aloud", components=slots, submit="Send", waits=True)
    cloned = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    voiced.model.script(reply(card), reply(cloned), reply(say("No recordings came back.")))
    message(client, film["id"], "Narrate it in my voice")
    (shown,) = [row["data"] for row in store.tables["project_events"].values() if row["kind"] == "ui"]
    assert "decide_seconds" in shown, "a card whose slots are all optional counts down"
    untouched = {"ui_id": shown["ui_id"], "value": {"para_1": None, "para_2": None, "para_3": None}}
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "", "ui": untouched})
    assert agent_generation.VOICE_ON_DEFAULT in told(voiced, 2, cloned)["content"], "a card locked in as it stood makes nothing"

    again = use("voice_clone", name="Mara", samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    voiced.model.script(reply(card), reply(again), reply(say("Your voice is ready.")))
    message(client, film["id"], "Try again")
    (_, shown) = [row["data"] for row in store.tables["project_events"].values() if row["kind"] == "ui"]
    sent = {f"para_{n}": {"tag": f"@para-{n}", "name": f"para-{n}.m4a", "kind": "audio"} for n in (1, 2, 3)}
    workspace_finds(voiced, [{"heard": paragraph} for paragraph in SCRIPT])
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"),
                json={"text": "", "ui": {"ui_id": shown["ui_id"], "value": sent}})
    assert answer_of(voiced, 5, again)["voice"] == "@mara-voice", "recordings the person sent are their own word"


@pytest.mark.parametrize(("name", "learned"), [("My voice", "Learned your voice from"), ("Robin", "Learned Robin's voice from")])
def test_a_voice_made_is_told_as_whose_it_is(voiced, name, learned):
    film = new_project(voiced.client)
    for n in (1, 2, 3):
        recording(voiced, film["id"], f"@para-{n}")
    workspace_finds(voiced, [{"heard": paragraph} for paragraph in SCRIPT])
    cloned = use("voice_clone", name=name, samples=["@para-1", "@para-2", "@para-3"], script=SCRIPT)
    voiced.model.script(reply(cloned), reply(say("Your voice is ready.")))
    message(voiced.client, film["id"], "Here are my recordings")
    (ended,) = [row["data"] for row in voiced.store.tables["project_events"].values()
                if row["kind"] == "tool_end" and row["data"].get("call_id") == cloned["id"]]
    assert ended["summary"].startswith(learned), ended["summary"]
    assert "voice's voice" not in log_text(voiced)


def test_the_least_speech_the_skill_and_the_tool_state_is_the_one_the_tool_counts():
    least = f"{voices.SPEECH_LEAST_SECONDS:g} seconds"
    guide = " ".join((Path(__file__).parent.parent / "skills/studio/references/own-voice.md").read_text().split())
    assert f"at least {least}" in guide and "Never judge a recording's length yourself" in guide
    assert f"{least} the least" in " ".join(SPECS["voice_clone"]["description"].split())
    assert f'else "{voices.DEFAULT_NAME}")' in guide, "the name the skill gives a voice is the one the tool reads as theirs"


def test_a_voice_is_found_wherever_a_request_could_name_it_and_a_body_that_names_two_is_refused():
    treg = relay.CONNECTORS["treg"]
    json_body = {"Content-Type": "application/json"}

    def ids(method: str, path: str, query: list[tuple[str, str]], body: bytes) -> list[str]:
        return [one for _, one, _ in relay.named(treg, method, path, query, json_body, body)]

    assert ids("POST", f"call/{SPEAK}", [("reference_id", "v-q")], b'{"text": "Hi."}') == ["v-q"], "in the query"
    assert ids("DELETE", f"call/{FORGET}", [], b'{"id": "v-b"}') == ["v-b"], "in a body"
    with pytest.raises(ValueError):
        relay.named(treg, "POST", f"call/{SPEAK}", [], json_body, b'{"reference\\u005fid": "v-1", "reference\\u005fid": "v-2"}')
    assert relay.cloning(treg, "POST", f"call/{CLONE}") and not relay.cloning(treg, "POST", f"call/{SPEAK}")
