# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The frame `video_frame` takes of a video: past a fade and black, at full size, kept as an image, and free.

The clips are made here by this machine's ffmpeg (a take that fades to black,
one that ends lit, one black throughout, one that fades in), and the wiring
runs on the fakes of `test_api.py`: the video uploaded to an entry as a person
uploads one, and the tool called by the scripted model.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

import pytest

import frames
import thumbs
from test_api import ALICE, auth, bring_key, events, handed, jpeg_size, kinds, looks, message, new_project, reply, say, studio, tool_results, use
from test_thumbs import brightness, made

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]


def png_size(data: bytes) -> tuple[int, int]:
    """A PNG's width and height, from its header."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", data[16:24])


def fading_out(tmp_path: Path) -> bytes:
    """A five-second take at 24 frames a second whose last second and a half fades to black from 3.5 s."""
    return made(tmp_path, ".mp4", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=24:duration=5", "-vf", "fade=out:st=3.5:d=1",
                "-pix_fmt", "yuv420p")


def black(tmp_path: Path) -> bytes:
    """A take black from its first frame to its last."""
    return made(tmp_path, ".mp4", "-f", "lavfi", "-i", "color=black:size=640x360:rate=24:duration=3", "-pix_fmt", "yuv420p")


@looks
def test_the_last_frame_is_the_last_one_lit_before_a_fade_to_black_at_the_takes_full_size(tmp_path):
    film = fading_out(tmp_path)
    assert brightness(tmp_path, frames.take(film, 4.9).picture) < thumbs.BLACK_LEVEL, "the literal end is black"
    end = frames.take(film, "last")
    assert 3.0 < end.seconds <= 3.5 and end.length == pytest.approx(5.0), "the frame before the fade starts, not one in it"
    assert end.why == "the last 1.5 s fade to black"
    assert png_size(end.picture) == (1280, 720), "a reference at the take's own size, not a thumbnail"
    assert brightness(tmp_path, end.picture) > 0.9 * brightness(tmp_path, frames.take(film, 1.0).picture), "fully lit"
    assert max(jpeg_size(end.look)) <= 1280, "and small for the model to look at"

    lit = made(tmp_path, ".mp4", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=4", "-pix_fmt", "yuv420p")
    kept = frames.take(lit, "last")
    assert kept.seconds > 3.9 and kept.why == "it ends fully lit, so its very last frame", "a take that ends lit keeps its last frame"


@looks
def test_the_first_frame_is_the_first_one_lit_after_a_fade_in(tmp_path):
    film = made(tmp_path, ".mp4", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=4", "-vf", "fade=in:st=0.5:d=1",
                "-pix_fmt", "yuv420p")
    opening = frames.take(film, "first")
    assert 1.5 <= opening.seconds < 2.0 and opening.why == "the first 1.5 s fade in from black"
    assert brightness(tmp_path, film) < thumbs.BLACK_LEVEL < brightness(tmp_path, opening.picture)
    assert frames.take(film, 1.0).seconds == 1.0, "a time takes the frame there as it is, mid-fade or not"


def test_a_cut_to_a_darker_shot_is_kept_and_a_flicker_is_not_walked_back_over():
    second = 1 / 24
    assert frames.lit_frame([120.0] * 24 + [60.0] * 24, second) == (47, 0, 0), "a darker shot held a second is the picture"
    assert frames.lit_frame([120.0, 122.0, 118.0, 121.0, 117.0], second) == (4, 0, 0), "a picture that moves is not a fade"
    assert frames.lit_frame([120.0] * 24 + [100.0, 70.0, 40.0, 16.0, 16.0], second) == (23, 3, 2)
    assert frames.lit_frame([16.0, 20.0], second) is None


@looks
def test_a_video_black_throughout_or_not_a_video_or_too_short_is_said_in_words(tmp_path):
    with pytest.raises(frames.NoFrame, match="black throughout"):
        frames.take(black(tmp_path), "last")
    with pytest.raises(frames.NoFrame, match="could not be read as a video"):
        frames.take(b"not a video at all", "first")
    with pytest.raises(frames.NoFrame, match="plays for 5.00 s"):
        frames.take(fading_out(tmp_path), 9.0)


def uploaded(client: Any, project: dict[str, Any], section: str, tag: str, video: bytes) -> None:
    """An entry the person made with a video they uploaded to it."""
    base = f"/v1/projects/{project['id']}/library"
    entry = client.post(base, headers=auth("alice-token"), json={"section": section, "name": tag, "tag": tag}).json()["asset"]
    sent = client.post(f"{base}/{entry['id']}/media", headers=auth("alice-token"), files={"file": ("take.mp4", video, "video/mp4")})
    assert sent.status_code == 200, sent.text


@looks
def test_the_agent_keeps_a_takes_end_frame_as_a_tagged_image_for_free_and_is_told_why_in_words(studio, tmp_path):
    client, model, store = studio.client, studio.model, studio.store
    bring_key(studio)
    store.profiles[ALICE.id]["credits"] = 0
    film = new_project(client, asks=True)
    uploaded(client, film, "Finals", "@p1-c01-final", fading_out(tmp_path))
    uploaded(client, film, "Takes", "@dark", black(tmp_path))
    end = use("video_frame", tag="@p1-c01-final", save_to={"section": "Frames", "name": "P1 C01 end", "tag": "@p1-c01-end"})
    dark = use("video_frame", tag="@dark", save_to={"tag": "@p1-c01-end"})
    middle = use("video_frame", tag="@p1-c01-final", at="middle", save_to={"tag": "@p1-c01-end"})
    nothing = use("video_frame", save_to={"tag": "@p1-c01-end"})
    untagged = use("video_frame", tag="@p1-c01-final", save_to={"section": "Frames", "name": "Loose"})
    model.script(reply(end), reply(dark, middle, nothing, untagged), reply(say("Kept.")))
    assert message(client, film["id"], "Continue from the end of chunk one").status_code == 202
    assert "approval" not in kinds(client, film["id"]), "it spends nothing, so it runs at a balance of nothing and asks no one"

    told = handed(tool_results(model.requests[1])[end["id"]]["content"])
    assert [kind for kind, _ in told] == ["text", "picture", "text"]
    assert told[0][1] == "@p1-c01-final: take.mp4, the frame at 3.50 s of 5.00 s: the last 1.5 s fade to black"
    answer = json.loads(told[2][1])
    assert answer["seconds"] < 3.55 and answer["tag"] == "@p1-c01-end" and answer["section"] == "Frames"
    frame = next(row for row in store.tables["assets"].values() if row["tag"] == "@p1-c01-end")
    (image,) = frame["media"]  # the calls refused below kept nothing beside it
    assert (image["kind"], image["content_type"]) == ("image", "image/png") and image["name"].startswith("take-3.50s")
    assert image["video_frame"]["seconds"] == answer["seconds"], "marked as a video's frame, which a take may continue from"
    picture, _ = store.files[image["path"]]
    assert png_size(picture) == (1280, 720) and brightness(tmp_path, picture) > thumbs.BLACK_LEVEL
    started = next(e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start" and e["data"]["tool"] == "video_frame")
    assert started["title"] == "Taking the last frame of @p1-c01-final"

    results = tool_results(model.requests[2])
    for call, said in ((dark, "black throughout"), (middle, 'at is "last", "first", or a time'), (nothing, "Name the video"),
                       (untagged, "A new entry needs a tag")):
        assert results[call["id"]]["is_error"] and said in results[call["id"]]["content"], results[call["id"]]["content"]
        assert isinstance(results[call["id"]]["content"], str), "a sentence, never a picture"
    assert not store.tables["credit_ledger"], "nothing was charged"
