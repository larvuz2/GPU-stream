# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A file kept whatever its size: the fit to storage's cap, and a save storage refuses said in plain words.

The fit runs ffmpeg on a small file made here, with a cap made to match it,
so it reads what a long take meets at the real cap in a fraction of the time.
The rest run on the fakes of `test_api.py`, fal stood in for by its catalog.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import fitting
from service import NotKept
from test_api import ALICE, ended, fal_catalog, message, new_project, reply, say, studio, tool_results, use

# The fixtures the tests run on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio"]

looks = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")


def probe(tmp_path: Path, data: bytes) -> dict[str, Any]:
    """What ffprobe reads of a file: its streams and its format."""
    source = tmp_path / f"probed-{len(data)}"
    source.write_bytes(data)
    ran = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(source)],
                         capture_output=True, check=True)
    return json.loads(ran.stdout)


@looks
def test_a_video_over_the_storage_cap_is_encoded_under_it_keeping_its_frame_size_rate_length_and_sound(tmp_path):
    source = tmp_path / "take.mp4"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=24:duration=6",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=6", "-vf", "noise=all_strength=40:all_flags=t",
         "-c:v", "libx264", "-preset", "ultrafast", "-b:v", "6M", "-c:a", "aac", "-b:a", "192k", "-shortest", str(source)],
        check=True,
    )
    data = source.read_bytes()
    cap = len(data) // 3
    fitted = fitting.fit(data, "video/mp4", "take.mov", cap)
    assert len(fitted.data) <= cap < len(data) and fitted.original_bytes == len(data)
    assert (fitted.content_type, fitted.name) == ("video/mp4", "take.mp4")
    before, after = probe(tmp_path, data), probe(tmp_path, fitted.data)
    picture = lambda read: next(stream for stream in read["streams"] if stream["codec_type"] == "video")
    sound = lambda read: [stream for stream in read["streams"] if stream["codec_type"] == "audio"]
    for field in ("width", "height", "r_frame_rate", "nb_read_frames"):
        assert picture(after)[field] == picture(before)[field], field
    assert float(after["format"]["duration"]) == pytest.approx(float(before["format"]["duration"]), abs=0.1)
    assert len(sound(after)) == 1 and sound(after)[0]["sample_rate"] == sound(before)[0]["sample_rate"], "the sound is kept"
    assert fitted.data.index(b"moov") < fitted.data.index(b"mdat"), "it starts playing before it has all arrived"
    small = fitting.fit(fitted.data, "video/mp4", "take.mp4", cap)
    assert small.data == fitted.data and small.original_bytes is None, "a file that fits is kept as it came"


def test_a_file_over_the_cap_that_cannot_be_fitted_is_refused_in_plain_words(studio):
    studio.sessions.config = dataclasses.replace(studio.sessions.config, storage_file_limit_bytes=1000)
    with pytest.raises(NotKept) as refused:
        studio.sessions.fitted(b"\x89PNG" + b"0" * 4000, "image/png", "board.png")
    assert refused.value.status == 413
    assert "board.png is" in refused.value.message and "so it was not kept" in refused.value.message


def test_a_generation_storage_refuses_ends_in_plain_words_without_its_address_and_a_retry_fetches_it_again_charged_once(
    studio: SimpleNamespace, fal_catalog,
):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    studio.store.profiles[ALICE.id]["credits"] = 100_000
    fal_catalog.files[".mp4"] = b"a long take " * 400
    studio.store.file_cap = 1000
    take = use("generate_video", prompt="A quiet coast at dawn", model="happy-wan", duration_seconds=4,
               save_to={"section": "Shots", "name": "The coast", "tag": "@coast"})
    model.script(reply(take), reply(say("Saving failed.")))
    message(client, film["id"], "The coast at dawn")
    (failed,) = ended(client, film["id"])
    told = tool_results(model.requests[-1])[take["id"]]["content"]
    assert failed["ok"] is False and "could not be saved to the library" in told and "call the tool again" in told
    assert "http" not in told and "supabase" not in told and "storage/v1" not in failed["summary"], "no address reaches anyone"
    videos = lambda: [row for row in studio.store.tables["credit_ledger"].values() if row["reason"] == "videos"]
    assert len(videos()) == 1, "what fal made is charged once it is made"

    studio.store.file_cap = None
    again = use("generate_video", prompt="A quiet coast at dawn", model="happy-wan", duration_seconds=4,
                save_to={"section": "Shots", "name": "The coast", "tag": "@coast"})
    model.script(reply(again), reply(say("Saved.")))
    message(client, film["id"], "Try again")
    assert ended(client, film["id"])[-1]["ok"] is True
    assert len(fal_catalog.runs) == 1, "the result was fetched again, not made again"
    assert len(videos()) == 1, "and not charged again"
