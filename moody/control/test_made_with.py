# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What was sent to fal for a generated file: the record (`made_with`), and its keeping and reading through the API.

The record's rules are held on `made_with.record` and `made_with.shown`
directly, with invented inputs; the rest runs a turn on the fakes of
`test_api.py`, fal standing in as its catalog (`fal_catalog`) or as the movie
tools' fal (`test_movie_tools.on_workspace`), or through the connector relay (`test_relay.connected`).
"""

from __future__ import annotations

import json
import threading
import uuid
from typing import Any

import pytest

import made_with
import movie
from agent import project_folder
from generation import SEEDREAM, image_arguments
from scripted_fal import FILES, MESH
from test_api import auth, ended, events, fal_catalog, new_project, picture_entry, previews, reply, say, studio, use
from test_movie_tools import on_workspace, seed_answer
from test_relay import connected

# The backend and fal a test runs on, which pytest finds by name in this module
__all__ = ["connected", "fal_catalog", "studio"]

LIBRARY_LINK = "https://storage.example.test/u/p/a1/mara.png?token=library-signature"
MACHINE_LINK = "https://storage.example.test/u/p/sent/ab12-previous.png?token=machine-signature"
SIGNED = {
    LIBRARY_LINK: {"source": "library", "kind": "image", "asset_id": "a1", "path": "u/p/a1/mara.png", "tag": "@mara", "name": "Mara",
                   "thumb": "u/p/a1/mara.png.thumb.jpg"},
    MACHINE_LINK: {"source": "machine", "kind": "image", "name": "edits/cut/shots/c7/previous.png", "thumb": "u/p/sent/ab12-previous.png.thumb.jpg"},
}
OUTSIDE = "https://bucket.s3.example.com/renders/ship.png?X-Amz-Signature=outside-signature&X-Amz-Credential=outside-key"
INLINE = "data:image/png;base64," + "QUJD" * 300
SECRET = "sk-own-key-0123456789"


def redact(text: str) -> str:
    """The account's one secret put as its name, as `Turn.redact` does."""
    return text.replace(SECRET, "[secret:OWN_KEY]")


def test_a_record_names_every_file_by_what_it_is_and_keeps_no_link_signature_inline_data_or_secret():
    arguments = {
        "prompt": f"@Image1 walks to the ship. Like {OUTSIDE} and {INLINE}.",
        "image_urls": [LIBRARY_LINK],
        "start_image_url": MACHINE_LINK,
        "mask_url": OUTSIDE,
        "style_image": INLINE,
        "extra": {"nested": [OUTSIDE, LIBRARY_LINK], "api_key": SECRET},
        "aspect_ratio": "16:9",
    }
    record = made_with.record("generate_video", "someone/video-maker", arguments, {"prompt": "@mara walks to the ship."}, SIGNED, redact=redact)
    stored = json.dumps(record)
    for kept_out in ("token=", "signature", "Signature", "X-Amz", "outside-key", "QUJDQUJD", "base64", SECRET, "storage.example.test"):
        assert kept_out not in stored, kept_out
    library, machine, outside, inline = record["references"]
    assert library == {"role": "reference", "label": "Image 1", "field": "image_urls", **SIGNED[LIBRARY_LINK]}
    assert machine == {"role": "first_frame", "label": "First frame", "field": "start_image_url", **SIGNED[MACHINE_LINK]}
    assert outside == {"role": "mask", "label": "Mask", "field": "mask_url", "kind": "url", "host": "bucket.s3.example.com", "name": "ship.png"}
    assert inline["kind"] == "inline" and inline["bytes"] == 900 and inline["field"] == "style_image"
    assert record["frames"] == {"first": 1}
    assert "bucket.s3.example.com/ship.png" in record["sent_prompt"] and "inline data, 900 bytes" in record["sent_prompt"]
    assert dict(record["other"])["extra"] == json.dumps(
        {"nested": ["bucket.s3.example.com/ship.png", "@mara"], "api_key": "[secret:OWN_KEY]"}, ensure_ascii=False
    ), "a file deeper in the input is reduced where it stands, and a secret is redacted"


def test_a_record_shows_what_was_sent_after_the_presets_defaults_and_both_prompts_where_they_differ():
    endpoint, arguments = image_arguments("best", "@Image1 on a hill\n\n@Image1 is Mara.", [LIBRARY_LINK], "9:16", 2)
    record = made_with.record("generate_image", endpoint, arguments, {"prompt": "@mara on a hill", "model": "best"}, SIGNED)
    assert record["model"] == "Nano Banana Pro" and record["preset"] == "best" and record["call"] == "image-to-image"
    assert record["prompt"] == "@mara on a hill" and record["sent_prompt"].startswith("@Image1 on a hill")
    assert record["settings"] == {"aspect_ratio": "9:16", "resolution": "2K", "count": 2}, "the resolution the agent left out, as sent"
    assert record["other"] == [["output_format", '"png"']] and record["cut"] is False

    same = made_with.record("fal_run", MESH, {"prompt": "a boat", "seed": 4}, {"endpoint": MESH, "input": {"prompt": "a boat"}}, {},
                            catalog_name="Mesh Maker", category="image-to-3d")
    assert same["prompt"] == "a boat" and "sent_prompt" not in same, "a prompt sent as given is kept once"
    assert (same["model"], same["call"], same["settings"]) == ("Mesh Maker", "image-to-3d", {"seed": 4})


def test_the_quick_image_preset_is_recorded_and_read_by_its_name_whatever_an_older_call_or_record_named_it():
    endpoint, arguments = image_arguments("quick", "a hill", [], "9:16", 1)
    for named in ("quick", "cheap", None):
        given = {"prompt": "a hill"} | ({"model": named} if named else {})
        assert made_with.record("generate_image", endpoint, arguments, given, {})["preset"] == "quick", named
    stored = made_with.record("generate_image", endpoint, arguments, {"prompt": "a hill", "model": "quick"}, {}) | {"preset": "cheap"}
    assert made_with.shown(stored, {})["preset"] == "quick", "a record kept under the older name reads as the preset is named now"


def test_a_picture_made_on_seedream_reads_as_seedreams_however_it_was_called():
    for endpoint in SEEDREAM:
        by_id = made_with.record("generate_image", endpoint, {"prompt": "a hill"}, {"prompt": "a hill", "model": endpoint}, {})
        assert by_id["model"] == "Seedream 5.5" and "preset" not in by_id
        quick = {**by_id, "preset": "quick", "settings": {"image_size": "portrait_16_9"}}
        shown = made_with.shown(quick, {})
        assert (shown["model"], shown["endpoint"]) == ("Seedream 5.5", endpoint), "a record kept while it was the quick preset"


def test_a_record_is_held_to_its_bounds_and_says_it_was_cut():
    arguments = {
        "prompt": "word " * 5000,
        "image_urls": [f"https://elsewhere.example.com/{n}.png" for n in range(120)],
        **{f"knob_{n}": "x" * 2000 for n in range(60)},
    }
    record = made_with.record("fal_run", "someone/big", arguments, {}, {})
    assert record["cut"] is True and len(json.dumps(record, ensure_ascii=False).encode()) <= made_with.RECORD_BYTES
    assert len(record["references"]) <= made_with.REFERENCES and len(record["prompt"]) < len(arguments["prompt"])
    assert record["prompt"].endswith(made_with.CUT)


def test_a_record_as_the_page_reads_it_has_links_for_its_files_and_no_paths():
    record = made_with.record("generate_video", "someone/video-maker", {"prompt": "go", "image_urls": [LIBRARY_LINK],
                              "start_image_url": MACHINE_LINK, "mask_url": OUTSIDE}, {}, SIGNED)
    links = {"u/p/a1/mara.png": "https://read/mara", "u/p/a1/mara.png.thumb.jpg": "https://read/mara-thumb"}
    library, machine, outside = made_with.shown(record, links)["references"]
    assert library["url"] == "https://read/mara" and library["thumb_url"] == "https://read/mara-thumb" and "gone" not in library
    assert machine["gone"] is True and "url" not in machine, "a machine's file was removed, and its picture is gone too here"
    assert "gone" not in outside and "url" not in outside, "a file from elsewhere is text"
    for one in (library, machine, outside):
        assert "path" not in one and "thumb" not in one
    gone = made_with.shown(record, {})["references"][0]
    assert gone["gone"] is True and gone["tag"] == "@mara", "a reference whose file was replaced keeps its label"


def stored_records(studio: Any) -> list[dict[str, Any]]:
    return list(studio.store.tables["generation_inputs"].values())


def read(client: Any, project_id: str, record_id: str, token: str = "alice-token") -> Any:
    return client.get(f"/v1/projects/{project_id}/made-with/{record_id}", headers=auth(token))


def test_a_generated_picture_carries_its_record_everywhere_the_page_shows_it_and_its_owner_alone_reads_it(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@mara", "Mara")
    model.script(
        reply(use("generate_image", prompt="@mara on a hill", references=["@mara"], aspect_ratio="9:16",
                  save_to={"section": "Shots", "name": "Hill", "tag": "@hill"})),
        reply(say("Done.")),
    )
    message = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Mara on a hill"})
    assert message.status_code == 202
    (end,) = ended(client, film["id"])
    (media,) = end["media"]
    (row,) = stored_records(studio)
    assert media["made_with"] == row["id"] and row["call_id"] and row["project_id"] == film["id"]
    assert "token=" not in json.dumps(row["record"]) and "storage.example.test" not in json.dumps(row["record"])
    library = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
    hill = next(asset for asset in library if asset["tag"] == "@hill")
    assert hill["media"][0]["made_with"] == row["id"]
    mara = next(asset for asset in library if asset["tag"] == "@mara")
    assert "made_with" not in mara["media"][0], "a file nothing generated, as every file from before, has none"

    answer = read(client, film["id"], row["id"])
    assert answer.status_code == 200 and answer.headers["cache-control"] == "no-store"
    shown = answer.json()
    assert (shown["tool"], shown["model"], shown["preset"], shown["prompt"]) == ("generate_image", "Nano Banana 2", "nano-banana-2", "@mara on a hill")
    assert shown["sent_prompt"] == "@Image1 on a hill\n\n@Image1 is Mara."
    assert shown["settings"]["aspect_ratio"] == "9:16" and shown["seed_out"] >= 1
    (reference,) = shown["references"]
    assert (reference["label"], reference["tag"], reference["kind"]) == ("Image 1", "@mara", "image")
    assert reference["url"].startswith("https://storage.example.test/") and "path" not in reference and "thumb" not in reference

    bob = new_project(client, token="bob-token")
    assert read(client, film["id"], row["id"], "bob-token").status_code == 404, "another account's record is no record"
    assert read(client, bob["id"], row["id"], "bob-token").status_code == 404, "nor through a project of its own"
    other = new_project(client)
    assert read(client, other["id"], row["id"]).status_code == 404, "a record is read through its own project only"
    assert read(client, film["id"], str(uuid.uuid4())).status_code == 404 and read(client, film["id"], "not-an-id").status_code == 404
    assert client.get(f"/v1/projects/{film['id']}/made-with/{row['id']}").status_code in (401, 403)
    logged = json.dumps(events(client, film["id"])["events"])
    assert "@Image1 on a hill" not in logged, "the log carries the record's id, never the record"


def test_a_record_that_cannot_be_made_or_kept_leaves_the_generation_as_it_is_with_no_made_with(studio, fal_catalog, monkeypatch):
    client, model = studio.client, studio.model
    film = new_project(client)

    def broken(*given: Any, **named: Any) -> dict[str, Any]:
        raise ValueError("no record")

    monkeypatch.setattr(made_with, "record", broken)
    model.script(reply(use("generate_image", prompt="A lamp")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "A lamp"})
    monkeypatch.undo()

    def refused(*given: Any, **named: Any) -> str:
        raise RuntimeError("the database is away")

    monkeypatch.setattr(studio.sessions, "keep_made_with", refused)
    model.script(reply(use("generate_image", prompt="A chair")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "A chair"})
    lamp, chair = ended(client, film["id"])
    for end in (lamp, chair):
        assert end["ok"] and end["media"] and all("made_with" not in item for item in end["media"])
    assert stored_records(studio) == [] and len(fal_catalog.runs) == 2


def test_a_fal_run_records_its_library_file_by_its_entry_and_a_later_call_in_the_turn_carries_no_record(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@render", "Courtyard render")
    mesh = use("fal_run", endpoint=MESH, input={}, references={"image_url": ["@render"]})
    model.script(reply(mesh), reply(use("generate_image", prompt="A lamp", model="someone/quick-picture")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "A mesh, then a lamp"})
    first, second = ended(client, film["id"])
    one, two = (end["media"][0]["made_with"] for end in (first, second))
    assert one != two, "each call carries its own run's record"
    shown = read(client, film["id"], one).json()
    assert (shown["tool"], shown["model"], shown["call"]) == ("fal_run", "Mesh Maker", "image-to-3d")
    (reference,) = shown["references"]
    assert (reference["role"], reference["label"], reference["tag"], reference["source"]) == ("input", "image_url", "@render", "library")


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="the pictures of the frames sent are made with ffmpeg")
def test_a_shot_made_between_two_records_its_frames_by_their_pictures_and_its_glimpse_carries_the_record(studio, media):
    client, model = studio.client, studio.model
    film = new_project(client)
    fal = on_workspace(studio, film["id"])
    there = f"{project_folder(film['id'])}/edits/movie/shots/c7"
    studio.launcher.files.update({f"{there}/previous.png": media[".png"], f"{there}/next.png": media[".png"]})
    fal.answers = {movie.REDO_ENDPOINTS["between"]: [{"video": {"url": f"{FILES}/take.mp4"}, "seed": 11}],
                   movie.STEMS_ENDPOINT: [seed_answer("speaker", "sfx")]}
    model.script(reply(use("shot_redo", edit="movie", shot="c7", how="between", prompt="She turns.")), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Bridge them"})
    (made,) = ended(client, film["id"])
    assert made["ok"]
    video, stems = sorted(stored_records(studio), key=lambda row: row["created_at"])
    assert stems["record"]["tool"] == "shot_redo" and stems["record"]["call"] == "audio-to-audio"
    (glimpse,) = previews(client, film["id"])[-1]["items"]
    assert glimpse["made_with"] == video["id"], "the glimpse carries the shot's own run, not its stems'"
    shown = read(client, film["id"], video["id"]).json()
    assert shown["frames"] == {"first": 0, "last": 1} and shown["seed_out"] == 11
    first, last = shown["references"]
    assert (first["label"], first["name"], first["source"]) == ("First frame", "edits/movie/shots/c7/previous.png", "machine")
    assert last["label"] == "Last frame" and first["thumb_url"] and last["thumb_url"] and "gone" not in first
    assert not any(path.endswith("previous.png") for path in studio.store.files), "the frame itself is removed once fal answered"


def test_a_run_through_the_fal_connector_records_what_it_sent_and_its_file_carries_it(connected):
    client, model, store = connected.client, connected.model, connected.store
    film = new_project(client)
    run = use("connector_call", connector="fal", method="POST", host="fal.run", path="fal-ai/big",
              body={"prompt": "a small house", "image_url": OUTSIDE})
    model.script(reply(run), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "A house"})
    (end,) = ended(client, film["id"])
    assert end["ok"], end
    (row,) = store.tables["generation_inputs"].values()
    assert end["media"][0]["made_with"] == row["id"]
    record = row["record"]
    assert (record["tool"], record["endpoint"], record["prompt"]) == ("connector_call", "fal-ai/big", "a small house")
    assert record["references"] == [
        {"role": "input", "label": "image_url", "field": "image_url", "kind": "url", "host": "bucket.s3.example.com", "name": "ship.png"}
    ]
    assert "Signature" not in json.dumps(record)


def test_a_library_picture_sent_as_a_frame_keeps_the_place_name_its_prompt_gave_it_and_its_frame_role():
    arguments = {"prompt": "@Image1 turns to the light\n\n@Image1 is Mara.", "image_url": LIBRARY_LINK, "duration": 5}
    record = made_with.record("generate_video", "someone/image-to-video", arguments, {"prompt": "@mara turns to the light"}, SIGNED,
                              category="image-to-video")
    (frame,) = record["references"]
    assert (frame["role"], frame["label"], frame["tag"]) == ("first_frame", "Image 1", "@mara"), "the prompt's @Image1 is this picture"
    assert record["frames"] == {"first": 0}
    clip = dict(SIGNED[LIBRARY_LINK], kind="video", path="u/p/a1/walk.mp4")
    changed = made_with.record("generate_video", "someone/video-to-video", {"prompt": "@Video1 at night", "video_url": LIBRARY_LINK},
                               {}, {LIBRARY_LINK: clip})
    assert [(one["role"], one["label"]) for one in changed["references"]] == [("source", "Video 1")]
    shot = made_with.record("shot_redo", movie.REDO_ENDPOINTS["change"], {"prompt": "Darker", "video_url": MACHINE_LINK},
                            {}, {MACHINE_LINK: dict(SIGNED[MACHINE_LINK], kind="video")})
    assert [(one["role"], one["label"]) for one in shot["references"]] == [("source", "Clip")], "a machine's clip is named by what it is"


def test_two_generations_running_at_once_in_one_step_each_carry_their_own_record(studio, fal_catalog, monkeypatch):
    client, model = studio.client, studio.model
    film = new_project(client)
    picture_entry(studio, film["id"], "@mara", "Mara")
    picture_entry(studio, film["id"], "@wren", "Wren")
    generator = studio.agent.generator
    both_running = threading.Barrier(2, timeout=20)
    run = generator.submit

    def in_step(endpoint: str, arguments: dict[str, Any]) -> Any:
        # Each run waits for the other, so the two calls are in flight together or the test fails
        both_running.wait()
        return run(endpoint, arguments)

    monkeypatch.setattr(generator, "submit", in_step)
    model.script(
        reply(use("generate_image", prompt="@mara on a hill", references=["@mara"]),
              use("generate_image", prompt="@wren by the sea", references=["@wren"])),
        reply(say("Done.")),
    )
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Both at once"})
    ends = ended(client, film["id"])
    assert len(ends) == 2 and all(end["ok"] for end in ends), ends
    rows = {row["id"]: row for row in stored_records(studio)}
    assert len(rows) == 2
    for end in ends:
        (media,) = end["media"]
        row = rows[media["made_with"]]
        record = row["record"]
        (reference,) = record["references"]
        assert row["call_id"] == end["call_id"], "a file carries the record of its own call"
        assert reference["tag"] in record["prompt"] and reference["name"] in record["sent_prompt"], record
    assert {rows[end["media"][0]["made_with"]]["record"]["prompt"] for end in ends} == {"@mara on a hill", "@wren by the sea"}


def test_takes_run_together_keep_one_record_that_every_take_carries(studio, fal_catalog):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(reply(use("generate_audio", prompt="Slow strings", kind="music", instrumental=True, count=3)), reply(say("Done.")))
    client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json={"text": "Three beds"})
    (end,) = ended(client, film["id"])
    assert end["ok"], end
    (row,) = stored_records(studio)
    assert [item["made_with"] for item in end["media"]] == [row["id"]] * 3
    record = row["record"]
    assert (record["model"], record["call"], record["prompt"]) == ("MiniMax Music 3", "text-to-audio", "Slow strings")
    assert "seed_out" not in record, "three takes answer three seeds, so the record names none"


def test_a_link_written_as_an_inputs_name_or_a_key_inside_it_is_reduced_too():
    arguments = {"prompt": "go", OUTSIDE: 1, "extra": {LIBRARY_LINK: True}}
    record = made_with.record("fal_run", "someone/odd", arguments, {}, SIGNED)
    stored = json.dumps(record)
    assert "signature" not in stored and "Signature" not in stored and "storage.example.test" not in stored, stored


def test_a_link_whose_last_segment_is_not_a_file_name_is_kept_as_its_host_alone():
    hook = "https://hooks.example.com/services/T01/B02/s3cr3tHookToken"
    record = made_with.record("fal_run", "someone/odd", {"prompt": f"send to {hook}", "image_url": hook}, {}, SIGNED)
    stored = json.dumps(record)
    assert "s3cr3tHookToken" not in stored and "hooks.example.com" in stored, stored
