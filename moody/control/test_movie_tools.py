# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A movie's tools on the fakes of `test_api.py`: a sound's stems, a shot made again, and the timeline on the page.

fal is stood in for by `MovieFal`, which knows the endpoints the two tools
run (their schemas as `scripted_fal.openapi` writes them, their prices as fal
gives them) and answers each run from a queue a test fills. The workspace is
`FakeLauncher`, answering the Cut Room editor's verbs by the text of the
command line; what the tools asked of it is in `launcher.commands`, in order.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import pytest

import agent as agent_module
import agent_base
import agent_editing
import movie
from generation import Endpoint, GenerationStopped, Price, call_cost, schema_of, video_kilotokens
from scripted_fal import FILES, openapi
from test_api import (
    ALICE, H264, MB, auth, ended, events, media_entry, new_project, picture_entry, previews, probe, reply, said, say,
    studio, tool_results, use,
)
from test_timeline import shot, written

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

TEXT = {"type": "string"}
URLS = {"type": "array", "items": {"type": "string"}}
SECONDS = {"type": "integer", "minimum": 2, "maximum": 45}
TIERS = {"type": "string", "enum": ["480p", "720p", "1080p"]}
SHAPES = {"type": "string", "enum": ["adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]}
SOUND = {"type": "boolean"}
FILE_OUT = {"$ref": "#/components/schemas/File"}
# Each endpoint the tools run: its category, its inputs, the inputs it requires, and its price as fal gives it
ENDPOINTS: dict[str, tuple[str, dict[str, Any], list[str], Price]] = {
    movie.STEMS_ENDPOINT: (
        "audio-to-audio",
        {"audio_url": TEXT, "prompt": TEXT, "output_format": {"type": "string", "enum": ["wav", "mp3", "pcm", "ogg_opus"]},
         "sample_rate": {"type": "integer", "enum": [8000, 16000, 24000, 44100, 48000]}},
        ["audio_url"],
        Price(0.05, "minute"),
    ),
    movie.STEMS_FALLBACK: (
        "audio-to-audio",
        {"audio_url": TEXT, "prompt": TEXT, "output_format": {"type": "string", "enum": ["wav", "mp3"]}},
        ["audio_url", "prompt"],
        Price(0.05, "units"),
    ),
    movie.REDO_ENDPOINTS["change"]: (
        "video-to-video",
        {"prompt": TEXT, "video_url": TEXT, "reference_image_urls": URLS, "reference_audio_urls": URLS, "resolution": TIERS, "audio": SOUND},
        ["prompt", "video_url"],
        Price(0.025, "second"),
    ),
    movie.REDO_ENDPOINTS["new"]: (
        "image-to-video",
        {"prompt": TEXT, "reference_image_urls": URLS, "reference_audio_urls": URLS, "reference_video_urls": URLS,
         "duration": SECONDS, "aspect_ratio": SHAPES, "resolution": TIERS, "audio": SOUND},
        ["prompt"],
        Price(0.025, "second"),
    ),
    movie.REDO_ENDPOINTS["extend"]: (
        "video-to-video",
        {"prompt": TEXT, "video_url": TEXT, "duration": SECONDS, "resolution": TIERS, "audio": SOUND},
        ["prompt", "video_url"],
        Price(0.025, "second"),
    ),
    movie.REDO_ENDPOINTS["between"]: (
        "image-to-video",
        {"prompt": TEXT, "start_image_url": TEXT, "end_image_url": TEXT, "duration": SECONDS, "aspect_ratio": SHAPES,
         "resolution": TIERS, "audio": SOUND},
        ["prompt", "start_image_url"],
        Price(0.025, "second"),
    ),
}


class MovieFal:
    """fal, as far as the movie tools reach it: the endpoints they run, and a queue of answers for each."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        # What the next runs of each endpoint answer, in order; an exception is raised in place of an answer
        self.answers: dict[str, list[Any]] = {}
        # Endpoints the catalog does not have
        self.absent: set[str] = set()

    def endpoint(self, endpoint: str) -> Endpoint | None:
        if endpoint in self.absent or endpoint not in ENDPOINTS:
            return None
        return Endpoint(endpoint, endpoint, ENDPOINTS[endpoint][0], "", "active")

    def schema(self, endpoint: str) -> Any:
        _, inputs, required, _ = ENDPOINTS[endpoint]
        return schema_of(endpoint, openapi(endpoint, inputs, required, {"video": FILE_OUT, "target": FILE_OUT, "residual": FILE_OUT}))

    def models(self, query: str | None, category: str | None, limit: int) -> list[Endpoint]:
        return []

    def prices(self, endpoints: Any) -> dict[str, Price]:
        return {one: ENDPOINTS[one][3] for one in endpoints if one in ENDPOINTS}

    def price(self, endpoint: str) -> Price | None:
        return self.prices([endpoint]).get(endpoint)

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        price = ENDPOINTS[model][3]
        return round(price.usd * units[price.unit], 6) if price.unit in units else None

    def run(self, model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
        self.calls.append((model, arguments))
        answer = self.answers[model].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer, None

    def download(self, url: str, limit_bytes: int) -> tuple[bytes, str]:
        raise AssertionError("the movie tools leave fal's files to the machine")


def stem(kind: str, n: int) -> dict[str, Any]:
    """A stem as Seed Audio answers one."""
    return {"audio": {"url": f"{FILES}/{kind}-{n}.wav"}, "type": kind, "description": f"{kind} {n}"}


def cut_out(
    pad: float, previous: bool = True, size: tuple[int, int] = (1080, 1920), seconds: float = 4.0, source_seconds: float = 4.0
) -> dict[str, Any]:
    """What `cutroom edit movie shot 2 --pad PAD` prints of shot c7: four seconds on screen, and of its source, unless given."""
    there = "edits/movie/shots/c7"
    return {
        "edit": "movie", "shot": "c7", "n": 2, "label": "s02", "chunk": "c01", "folder": there, "clip": f"{there}/clip.mp4",
        "first": f"{there}/first.png", "last": f"{there}/last.png", "previous": f"{there}/previous.png" if previous else None,
        "next": f"{there}/next.png", "dialogue": f"{there}/dialogue.wav", "seconds": seconds, "source_seconds": source_seconds,
        "starts_at": pad, "pad": [pad, pad], "frames": round((4 + 2 * pad) * 24), "fps": "24", "size": list(size), "token": "a" * 64,
    }


def on_workspace(studio: SimpleNamespace, project_id: str, take_seconds: float = 5.0, at: dict[str, Any] | None = None) -> MovieFal:
    """A project whose workspace holds the edit `movie`, its editor answering each verb, and fal for the movie tools."""
    fal = MovieFal()
    studio.agent.generator = fal
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    line = json.dumps(written())
    found = at or {"edit": "movie", "at": 5.0, "frame": 120, "shot": {**shot("c7", 2, 96, 96), "seconds": [4.0, 8.0]}, "previous": "c1", "next": "c3"}
    studio.launcher.answers = [
        ("-map 0:a:0", (0, "12.5\n2400000\n")),
        ("edit movie show --json", (0, f"{line}\n")),
        ("edit movie at ", (0, json.dumps(found) + "\n")),
        ("edit movie shot 2 --pad 0.5", (0, json.dumps(cut_out(0.5)) + "\n")),
        ("edit movie shot 2 --pad 0", (0, json.dumps(cut_out(0.0)) + "\n")),
        ("concat=n=2", (0, f"{take_seconds}\n")),
        ("csv=p=0 edits/movie/shots/c7/take-", (0, f"{take_seconds}\n")),
        ("edit movie replace ", (0, "takes the new take as take 1, chunks/c01.mp4 kept as take 0\n | 1 | c1 |\n")),
        ("edit movie glimpse", (0, '{"glimpse": "edits/movie-glimpse.mp4"}\n')),
        probe("edits/movie-glimpse.mp4", 2 * MB, H264),
        ("timeline.json", (0, line)),
        ("\nstat -c %s ./", (0, "4000000\n")),
    ]
    return fal


def commands(studio: SimpleNamespace) -> list[str]:
    """Every command the workspace ran, in order."""
    return [command for _, command in studio.launcher.commands]


def ran(studio: SimpleNamespace, text: str) -> list[str]:
    """The commands the workspace ran that hold a text."""
    return [command for command in commands(studio) if text in command]


def answer_of(result: dict[str, Any]) -> dict[str, Any]:
    """The JSON a movie tool answers after its line of prose."""
    return json.loads(result["content"].split("\n", 1)[1])


def ledger(studio: SimpleNamespace) -> list[dict[str, Any]]:
    """The ledger's rows of tool calls' charges, in order."""
    return [row for row in studio.store.tables["credit_ledger"].values() if (row["reference"] or "").startswith("tool:")]


def seed_answer(*kinds: str) -> dict[str, Any]:
    return {"stems": [stem(kind, n) for n, kind in enumerate(kinds)]}


def test_a_shot_from_a_720p_chunk_is_made_again_at_720p_though_the_edit_is_larger(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    studio.launcher.answers.insert(0, ("edit movie shot 2 --pad 0.5", (0, json.dumps(cut_out(0.5, size=(720, 1280))) + "\n")))
    fal.answers = {
        movie.REDO_ENDPOINTS["change"]: [{"video": {"url": f"{FILES}/take.mp4"}}],
        movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")],
    }
    model.script(reply(use("shot_redo", edit="movie", at=5.0, how="change", prompt="Make her coat red.")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Red coat"})
    assert fal.calls[0][1]["resolution"] == "720p", "the take is as sharp as the shots beside it, not as the edit's frame"


def test_a_shot_named_by_the_playhead_is_changed_trimmed_to_its_slot_given_stems_and_swapped_in(studio):
    client, model, store = studio.client, studio.model, studio.store
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {
        movie.REDO_ENDPOINTS["change"]: [{"video": {"url": f"{FILES}/take.mp4"}}],
        movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")],
    }
    redo = use("shot_redo", edit="movie", at=5.0, how="change", prompt="Make her coat red.")
    model.script(reply(redo), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Red coat"})
    result = tool_results(model.requests[-1])[redo["id"]]
    answer = answer_of(result)
    assert [called for called, _ in fal.calls] == [movie.REDO_ENDPOINTS["change"], movie.STEMS_ENDPOINT]
    sent = fal.calls[0][1]
    assert sent["resolution"] == "1080p" and sent["prompt"] == "Make her coat red." and "/sent/" in sent["video_url"]
    assert not any("/sent/" in path for path in store.files), "what went to fal is removed once it answered"
    (replaced,) = ran(studio, "edit movie replace ")
    assert "--in 0.500 --out 4.500" in replaced, "the five seconds back are cut to the four-second slot past the pad"
    assert f"--expect-shot c7 --expect {'a' * 64}" in replaced
    assert re.search(r"--dialogue stems/movie-c7-[0-9a-f]{6}-dialogue\.wav --effects stems/movie-c7-[0-9a-f]{6}-effects\.wav", replaced)
    order = commands(studio)
    (fetched,) = ran(studio, "csv=p=0 edits/movie/shots/c7/take-")
    (extracted,) = ran(studio, "sound.wav' -vn") or ran(studio, "/sound.wav")[:1]
    assert order.index(fetched) < order.index(extracted) < order.index(replaced), "the edit changes only once the take is whole"
    assert answer["shot"]["id"] == "c7" and "source" not in answer["shot"] and answer["file"].startswith("edits/movie/shots/c7/take-")
    assert answer["glimpse"] == "edits/movie-glimpse.mp4" and answer["kept_dialogue"] is False
    (shown,) = previews(client, film["id"])
    assert shown["items"][0]["timeline"]["edit"] == "movie" and shown["items"][0]["timeline"]["shown"] == "glimpse"
    (end,) = ended(client, film["id"])
    rows = ledger(studio)
    assert [(row["reason"], row["reference"].count(":")) for row in rows] == [("videos", 2), ("sound", 3)], "each fal call once"
    assert end["credits"] == -sum(row["delta"] for row in rows) and "credits" not in answer, "the page line says the charge, the agent is told none"
    assert rows[0]["cost_usd"] == call_cost(fal, movie.REDO_ENDPOINTS["change"], None, {"second": (5.0 + 5.0) * 4}), (
        "the clip sent and the take made, at 1080p's four times the price fal quotes"
    )


def test_a_shot_that_fal_could_not_make_leaves_the_edit_as_it_was_and_costs_nothing(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.REDO_ENDPOINTS["change"]: [RuntimeError("the queue gave up")]}
    model.script(reply(use("shot_redo", edit="movie", shot="c7", how="change", prompt="Red coat.")), reply(say("It failed.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Red coat"})
    (end,) = ended(client, film["id"])
    assert not end["ok"] and end["summary"].startswith(f"Making the shot on {movie.REDO_ENDPOINTS['change']} failed")
    assert "The edit is unchanged" in end["summary"] and not ran(studio, "edit movie replace ") and not ledger(studio)


def test_a_shot_made_anew_is_given_its_frames_and_the_cast_and_made_a_handle_longer_than_its_slot(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@mara", "Mara")
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.REDO_ENDPOINTS["new"]: [{"video": {"url": f"{FILES}/take.mp4"}}], movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    model.script(reply(use("shot_redo", edit="movie", shot="c7", how="new", prompt="@mara runs to the pier.", references=["@mara"])), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Again"})
    sent = fal.calls[0][1]
    assert sent["duration"] == 5 and sent["aspect_ratio"] == "9:16" and sent["resolution"] == "1080p"
    assert len(sent["reference_image_urls"]) == 4, "Mara, then the shot's first frame and both neighbors' frames"
    assert sent["prompt"].startswith("Image 1 runs to the pier.") and "Image 2 is the shot's first frame as it was." in sent["prompt"]
    (replaced,) = ran(studio, "edit movie replace ")
    assert "--in 0.500 --out 4.500" in replaced, "the handle is spread over both ends"


def test_a_shot_made_again_keeps_its_frames_where_its_out_falls_between_two_of_its_sources_frames(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"], take_seconds=9.0)
    # 191 frames on screen at 24 fps, cut from a source whose frames it touches number 192, as `cutroom edit shot` says
    shown = cut_out(0.0, seconds=7.9583, source_seconds=8.0)
    studio.launcher.answers.insert(0, ("edit movie shot 2 --pad 0", (0, json.dumps(shown) + "\n")))
    fal.answers = {movie.REDO_ENDPOINTS["new"]: [{"video": {"url": f"{FILES}/take.mp4"}}], movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    model.script(reply(use("shot_redo", edit="movie", shot="c7", how="new", prompt="She turns.")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Again"})
    (replaced,) = ran(studio, "edit movie replace ")
    cut_in, cut_end = (float(found) for found in re.search(r"--in (\S+) --out (\S+)", replaced).groups())
    assert round((cut_end - cut_in) * 24) == 191, "the new take fills the frames the shot played, not those its source touched"


def test_a_take_made_before_the_turn_stopped_is_named_with_the_line_that_swaps_it_in_so_the_next_turn_keeps_it(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.REDO_ENDPOINTS["new"]: [{"video": {"url": f"{FILES}/take.mp4"}}], movie.STEMS_ENDPOINT: [GenerationStopped()]}
    redo = use("shot_redo", edit="movie", shot="c7", how="new", prompt="She turns.")
    model.script(reply(redo), reply(say("Stopped.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Again"})
    (told,) = ended(client, film["id"])
    assert not told["ok"] and told["summary"] == agent_module.STOPPED, "the page shows a stop, as any stop"
    answer = tool_results(model.requests[-1])[redo["id"]]["content"]
    assert answer.startswith("Stopped by the person.") and re.search(r"edits/movie/shots/c7/take-\w+\.mp4", answer), (
        "the stop says so, and names the take on the machine"
    )
    assert "edit movie replace 2" in answer, (
        "the take made and paid for is named with the line that swaps it in, so the next turn need not make it again"
    )
    assert not ran(studio, "edit movie replace "), "and the edit is unchanged"


def test_an_extended_shot_is_joined_to_its_clip_and_charged_the_seconds_sent_beside_those_made(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"], take_seconds=7.0)
    fal.answers = {movie.REDO_ENDPOINTS["extend"]: [{"video": {"url": f"{FILES}/more.mp4"}}], movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    model.script(reply(use("shot_redo", edit="movie", shot="c7", how="extend", seconds=3, prompt="She keeps running.")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Longer"})
    sent = fal.calls[0][1]
    assert sent["duration"] == 3 and "/sent/" in sent["video_url"]
    (cut,) = ran(studio, "edit movie shot 2")
    assert cut.endswith("--pad 0"), "the clip is the shot alone, with nothing past its ends"
    (joined,) = ran(studio, "concat=n=2")
    assert "edits/movie/shots/c7/clip.mp4" in joined
    (replaced,) = ran(studio, "edit movie replace ")
    assert "--in 0.000 --out 7.000" in replaced, "the whole of the shot and what follows it"
    assert ledger(studio)[0]["cost_usd"] == call_cost(fal, movie.REDO_ENDPOINTS["extend"], None, {"second": (3 + 4) * 4})


def test_a_shot_between_two_is_made_from_the_frames_at_its_cuts_and_refused_at_an_end_of_the_edit(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.REDO_ENDPOINTS["between"]: [{"video": {"url": f"{FILES}/take.mp4"}}], movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    model.script(
        reply(use("shot_redo", edit="movie", shot="c1", how="between", prompt="She turns.")),
        reply(use("shot_redo", edit="movie", shot="c7", how="between", prompt="She turns.")),
        reply(say("Done.")),
    )
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Bridge them"})
    refused, made = ended(client, film["id"])
    assert not refused["ok"] and "use new" in refused["summary"] and made["ok"]
    ((called, sent),) = fal.calls[:1]
    assert called == movie.REDO_ENDPOINTS["between"] and sent["duration"] == 4 and sent["aspect_ratio"] == "9:16"
    assert sent["start_image_url"] != sent["end_image_url"] and all("/sent/" in sent[key] for key in ("start_image_url", "end_image_url"))


def test_a_shot_keeping_its_dialogue_brings_only_its_effects_and_one_without_a_dialogue_stem_is_refused_first(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.REDO_ENDPOINTS["change"]: [{"video": {"url": f"{FILES}/take.mp4"}}], movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    model.script(
        reply(use("shot_redo", edit="movie", shot="c1", how="change", prompt="Rain.", keep_dialogue=True)),
        reply(use("shot_redo", edit="movie", shot="c7", how="change", prompt="Rain.", keep_dialogue=True)),
        reply(say("Done.")),
    )
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Rain"})
    refused, made = ended(client, film["id"])
    assert not refused["ok"] and "no dialogue stem to keep" in refused["summary"] and made["ok"]
    (replaced,) = ran(studio, "edit movie replace ")
    assert "--keep-dialogue" in replaced and "--effects stems/" in replaced and "--dialogue " not in replaced


def test_the_same_shot_made_again_by_two_calls_at_once_is_refused_to_the_second(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    on_workspace(studio, film["id"])
    agent_editing.REDOING.add((film["id"], "movie", "c7"))
    try:
        model.script(reply(use("shot_redo", edit="movie", shot="c7", how="change", prompt="Rain.")), reply(say("Waiting.")))
        client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Rain"})
    finally:
        agent_editing.REDOING.discard((film["id"], "movie", "c7"))
    (end,) = ended(client, film["id"])
    assert not end["ok"] and "is being made again by another call" in end["summary"] and not ran(studio, "edit movie shot ")


def test_a_shot_redo_whose_arguments_do_not_fit_its_way_is_refused_before_the_machine_is_asked(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    on_workspace(studio, film["id"])
    calls = [
        use("shot_redo", edit="movie", how="change", prompt="x"),
        use("shot_redo", edit="movie", shot="c7", at=3.0, how="change", prompt="x"),
        use("shot_redo", edit="movie", shot="c7", how="extend", prompt="x"),
        use("shot_redo", edit="movie", shot="c7", how="new", seconds=3, prompt="x"),
        use("shot_redo", edit="movie", shot="c7", how="between", prompt="x", references=["@mara"]),
        use("shot_redo", edit="../movie-glimpse", shot="c7", how="change", prompt="x"),
    ]
    model.script(*(reply(call) for call in calls), reply(say("None ran.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Try"})
    assert [end["ok"] for end in ended(client, film["id"])] == [False] * len(calls)
    assert not ran(studio, "cutroom"), "nothing reached the editor"


def test_a_sounds_stems_are_separated_by_seed_audio_and_several_speakers_mixed_into_one_dialogue_stem(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.STEMS_ENDPOINT: [seed_answer("speaker", "speaker", "sfx", "bgm")]}
    call = use("audio_stems", path="chunks/c02.mp4")
    model.script(reply(call), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Stems"})
    answer = answer_of(tool_results(model.requests[-1])[call["id"]])
    assert answer["stems"] == {"dialogue": "stems/c02-dialogue.wav", "effects": "stems/c02-effects.wav"} and answer["missing"] == []
    assert answer["model"] == movie.STEMS_ENDPOINT and "fell_back" not in answer and answer["seconds"] == 12.5
    sent = fal.calls[0][1]
    assert sent["output_format"] == "wav" and sent["sample_rate"] == 48000 and "/sent/" in sent["audio_url"]
    (extracted,) = ran(studio, "-map 0:a:0")
    assert "./chunks/c02.mp4" in extracted and "-vn" in extracted, "only the sound goes"
    (saved,) = ran(studio, "stems/c02-dialogue.wav")
    assert saved.count("amix=inputs=2") == 2, "two speakers in the dialogue, the effects and the music in the effects"
    assert "--dialogue stems/c02-dialogue.wav --effects stems/c02-effects.wav" in answer["next"]
    (row,) = ledger(studio)
    assert row["reason"] == "sound" and row["cost_usd"] == call_cost(fal, movie.STEMS_ENDPOINT, None, {"minute": 12.5 / 60})


def test_stems_fall_back_to_sam_audio_where_seed_audio_is_not_there_taking_music_out_of_the_rest(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.absent.add(movie.STEMS_ENDPOINT)
    fal.answers = {
        movie.STEMS_FALLBACK: [
            {"target": {"url": f"{FILES}/speech.wav"}, "residual": {"url": f"{FILES}/rest.wav"}},
            {"target": {"url": f"{FILES}/music.wav"}, "residual": {"url": f"{FILES}/effects.wav"}},
        ]
    }
    call = use("audio_stems", path="chunks/c02.mp4", music=True)
    model.script(reply(call), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Stems"})
    answer = answer_of(tool_results(model.requests[-1])[call["id"]])
    assert answer["model"] == movie.STEMS_FALLBACK and "fal has no endpoint" in answer["fell_back"]
    assert set(answer["stems"]) == {"dialogue", "effects", "music"}
    assert [sent["prompt"] for _, sent in fal.calls] == ["speech", "music"]
    assert fal.calls[1][1]["audio_url"] == f"{FILES}/rest.wav", "the music is taken out of what was left"
    (saved,) = ran(studio, "stems/c02-music.wav")
    assert f"{FILES}/effects.wav" in saved and f"{FILES}/rest.wav" not in saved
    rows = ledger(studio)
    assert len(rows) == 2 and len({row["reference"] for row in rows}) == 2
    (end,) = ended(client, film["id"])
    assert end["credits"] == -sum(row["delta"] for row in rows)


def test_stems_fall_back_where_seed_audio_fails_and_it_is_not_charged(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    fal.answers = {
        movie.STEMS_ENDPOINT: [RuntimeError("seed fell over")],
        movie.STEMS_FALLBACK: [{"target": {"url": f"{FILES}/speech.wav"}, "residual": {"url": f"{FILES}/rest.wav"}}],
    }
    call = use("audio_stems", path="chunks/c02.mp4")
    model.script(reply(call), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Stems"})
    answer = answer_of(tool_results(model.requests[-1])[call["id"]])
    assert answer["fell_back"].startswith("Seed Audio failed: seed fell over")
    assert [row["cost_usd"] for row in ledger(studio)] == [0.05], "SAM Audio's one call alone"


@pytest.mark.skipif(shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="ffmpeg is not installed")
def test_only_a_file_that_was_read_and_has_no_audio_stream_is_said_to_have_no_sound(tmp_path: Path):
    picture = ["-f", "lavfi", "-i", "testsrc=size=32x32:rate=10:duration=1"]
    for name, sound in (("loud.mp4", ["-f", "lavfi", "-i", "sine=duration=1", "-shortest"]), ("silent.mp4", [])):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *picture, *sound, str(tmp_path / name)], check=True)
    (tmp_path / "words.mp4").write_text("not media")

    def ran(source: str, *before: str, path: str | None = None) -> tuple[int, str]:
        script = "\n".join([*before, *movie.extract_lines(source, "work/sound.wav")])
        done = subprocess.run(
            [shutil.which("bash"), "-c", script], cwd=tmp_path, capture_output=True, text=True,
            env=None if path is None else {"PATH": path},
        )
        return done.returncode, done.stdout + done.stderr

    failed_fetch = movie.fetch_lines((tmp_path / "gone.mp4").as_uri(), "work/fetched.mp4")
    for strict in ((), ("set -e",)):
        status, output = ran("./loud.mp4", *strict)
        seconds, size = movie.measured(output)
        assert status == 0 and seconds > 0 and size > 0, output
        assert ran("./silent.mp4", *strict)[0] == movie.NO_SOUND
        for source, before in (("./gone.mp4", ()), ("./words.mp4", ()), ("work/fetched.mp4", failed_fetch)):
            status, output = ran(source, *strict, *before)
            assert status not in (0, movie.NO_SOUND) and output.strip(), (source, strict, status)
    (tmp_path / "work" / "bin").mkdir()
    (tmp_path / "work" / "bin" / "mkdir").symlink_to(shutil.which("mkdir"))
    status, output = ran("./loud.mp4", path=str(tmp_path / "work" / "bin"))
    assert status == 127 and "ffprobe" in output


def test_stems_of_a_file_with_no_sound_or_none_there_are_refused_and_cost_nothing(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    studio.launcher.answers.insert(0, ("-i ./silent.mp4 -vn", (movie.NO_SOUND, "")))
    studio.launcher.answers.insert(0, ("[ -e ./gone.mp4 ]", (agent_base.NO_SUCH_PATH, "")))
    model.script(
        reply(use("audio_stems", path="silent.mp4")),
        reply(use("audio_stems", path="gone.mp4")),
        reply(use("audio_stems", path="a.mp4", tag="@a")),
        reply(say("None.")),
    )
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Stems"})
    silent, gone, both = ended(client, film["id"])
    assert silent["summary"] == "silent.mp4 has no sound to separate." and "There is no gone.mp4" in gone["summary"]
    assert not both["ok"] and not fal.calls and not ledger(studio)


def test_stems_of_a_library_entry_are_fetched_to_the_machine_by_a_signed_link(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    media_entry(studio, film["id"], "@c02", "Chunk two", "video", 12.5)
    fal = on_workspace(studio, film["id"])
    fal.answers = {movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    call = use("audio_stems", tag="@c02")
    model.script(reply(call), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Stems"})
    answer = answer_of(tool_results(model.requests[-1])[call["id"]])
    assert answer["stems"]["dialogue"] == "stems/c02-dialogue.wav"
    (extracted,) = ran(studio, "-map 0:a:0")
    assert "curl -fsSL" in extracted and "/source.mp4" in extracted


def test_the_screen_a_person_looked_at_is_kept_on_their_message_and_read_by_the_agent_as_one_line(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(reply(say("I see it.")))
    looked = {"timeline": "movie", "at": 43.2, "shot": "c7"}
    sent = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Replace this", "screen": looked})
    assert sent.status_code == 202, sent.text
    (spoken,) = [event for event in events(client, film["id"])["events"] if event["kind"] == "user_message"]
    assert spoken["data"]["screen"] == looked
    words, _ = said(model.requests[-1])
    assert words == 'Replace this\n\n[On the Screen as they wrote: the movie "movie", playhead 0:43.2, shot c7]'
    for wrong in ({"timeline": "movie", "at": "43"}, {"timeline": "movie", "at": 1, "zoom": 2}, {"timeline": "Movie", "at": 1}):
        refused = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "x", "screen": wrong})
        assert refused.status_code == 400 and refused.json()["detail"].startswith("screen")
    assert len([event for event in events(client, film["id"])["events"] if event["kind"] == "user_message"]) == 1


def test_a_preview_of_an_edits_render_carries_its_timeline_and_one_whose_timeline_is_malformed_still_shows(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    on_workspace(studio, film["id"])
    studio.launcher.answers.insert(0, probe("edits/movie.mp4", 2 * MB, H264))
    studio.launcher.answers.insert(0, probe("edits/broken.mp4", 2 * MB, H264))
    studio.launcher.answers.insert(0, ("./edits/broken/timeline.json", (0, '{"schema": 1, "edit": "broken"')))
    model.script(
        reply(use("preview", engine_id="workspace", path="edits/movie.mp4", caption="The cut")),
        reply(use("preview", engine_id="workspace", path="edits/broken.mp4", caption="The other cut")),
        reply(say("Shown.")),
    )
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Show me"})
    good, broken = previews(client, film["id"])
    drawn = good["items"][0]["timeline"]
    assert drawn["shown"] == "render" and drawn["current"] is False and [one["id"] for one in drawn["shots"]] == ["c1", "c7", "c3"]
    assert "source" not in json.dumps(drawn)
    assert "timeline" not in broken["items"][0] and broken["items"][0]["kind"] == "video"


def test_seedance_makes_thirty_second_clips_at_4k_on_the_standard_model(studio):
    client, model, fal = studio.client, studio.model, studio.fal
    film = new_project(client)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    model.script(reply(use("generate_video", prompt="A coast.", duration_seconds=30, resolution="4k", model="standard")),
                 reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Long"})
    (end,) = ended(client, film["id"])
    assert end["ok"], end["summary"]
    ((_, sent),) = fal.calls
    assert sent["resolution"] == "4k" and str(sent["duration"]) == "30"
    assert video_kilotokens("4k", "16:9", 1) == 4 * video_kilotokens("1080p", "16:9", 1), "4k is twice 1080p's lines each way"
