# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise shot dialogue repair through the agent with mocked Cut Room and fal calls."""

from __future__ import annotations

import json
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from agent_base import REDOING_LOCK
from agent_editing import REDOING
from fal_queue import QueueError
from generation import Price
from scripted_fal import FILES
from shot_dialogue import ENDPOINT
from test_api import auth, ended, media_entry, new_project, previews, reply, say, tool_results, use
from test_movie_tools import ENDPOINTS, TEXT, MovieFal, answer_of, ledger, on_workspace, ran, studio

__all__ = ["studio"]

TOKEN = "a" * 64


@pytest.fixture
def dialogue_job(studio: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> tuple[str, MovieFal]:
    """Mock a four-second shot, an approved line, and the lip-sync endpoint's explicit roles and minute price."""
    film = new_project(studio.client)
    media_entry(studio, film["id"], "@new-line", "New line", "audio", 2.0)
    monkeypatch.setitem(ENDPOINTS, ENDPOINT, (
        "video-to-video", {"video_url": TEXT, "audio_url": TEXT, "sync_mode": {"type": "string", "enum": ["cut_off"]}},
        ["video_url", "audio_url"], Price(8.0, "minute"),
    ))
    fal = on_workspace(studio, film["id"])
    fal.answers[ENDPOINT] = [{"video": {"url": f"{FILES}/repair.mp4"}}]
    studio.launcher.answers[:0] = [
        ("edit movie dialogue-input c7", (0, json.dumps({"shot": "c7", "frames": 96, "fps": "24", "token": TOKEN}))),
        ("-map 0:a:0", (0, "2.0\n384044\n")),
        ("edit movie dialogue-replace c7", (0, json.dumps({"edit": "movie", "shot": "c7", "n": 2, "take": 1, "previous_take": 0,
                                                        "start": 96, "frames": 96, "kept_stems": ["effects", "music"]}))),
    ]
    return film["id"], fal


def repair(studio: SimpleNamespace, project: str, **target: object) -> dict:
    """Send a dialogue repair request and read its tool response."""
    target.setdefault("confirmed", True)
    call = use("shot_dialogue", edit="movie", audio="@new-line", **target)
    studio.model.script(reply(call), reply(say("Reviewed.")))
    studio.client.post(f"/v1/projects/{project}/messages", headers=auth("alice-token"), json={"text": "Replace the dialogue here."})
    return tool_results(studio.model.requests[-1])[call["id"]]


def test_dialogue_uses_the_approved_recording_in_the_exact_shot_and_previews_the_take(studio, dialogue_job):
    project, fal = dialogue_job
    result = answer_of(repair(studio, project, at=5.0, offset=0.75))
    assert result["shot"] == "c7" and result["previous_take"] == 0 and result["take"] == 1
    assert result["kept_stems"] == ["effects", "music"] and result["audio"] == "@new-line"
    assert result["glimpse"] == "edits/movie-glimpse.mp4"
    ((endpoint, arguments),) = fal.calls
    assert endpoint == ENDPOINT and arguments["sync_mode"] == "cut_off"
    assert urlsplit(arguments["video_url"]).path.endswith("-shot.mp4")
    assert urlsplit(arguments["audio_url"]).path.endswith("-dialogue.wav")
    assert "--at 5.0" in ran(studio, "edit movie dialogue-input c7")[0]
    assert ran(studio, "adelay=delays=36000S:all=1,apad=whole_len=192000")
    assert ran(studio, f"--expect {TOKEN}")
    assert not any("/sent/" in path for path in studio.store.files)
    (row,) = ledger(studio)
    assert row["reason"] == "videos" and row["cost_usd"] == pytest.approx(8.0 * 4 / 60, abs=1e-6)
    assert previews(studio.client, project)[0]["items"][0]["timeline"]["edit"] == "movie"


def test_dialogue_refuses_a_line_that_runs_over_the_cut_before_spending(studio, dialogue_job):
    project, fal = dialogue_job
    repair(studio, project, shot="c7", offset=2.1)
    (end,) = ended(studio.client, project)
    assert not end["ok"] and "does not fit" in end["summary"]
    assert not fal.calls and not ran(studio, "edit movie dialogue-replace") and not ledger(studio)


def test_dialogue_and_redo_share_the_same_shot_guard(studio, dialogue_job):
    project, fal = dialogue_job
    held = (project, "movie", "c7")
    with REDOING_LOCK:
        REDOING.add(held)
    try:
        repair(studio, project, shot="c7")
    finally:
        with REDOING_LOCK:
            REDOING.discard(held)
    (end,) = ended(studio.client, project)
    assert not end["ok"] and "already being revised" in end["summary"]
    assert not fal.calls and not ran(studio, "edit movie dialogue-input")


def test_dialogue_paid_take_survives_a_stale_shot_refusal(studio, dialogue_job):
    project, fal = dialogue_job
    studio.launcher.answers.insert(0, ("edit movie dialogue-replace", (1, "Shot c7 changed while lip sync ran.")))
    repair(studio, project, shot="c7")
    (end,) = ended(studio.client, project)
    assert not end["ok"] and "changed while lip sync ran" in end["summary"]
    assert "take.mp4" in end["summary"] and len(fal.calls) == len(ledger(studio)) == 1
    assert not ran(studio, "edit movie glimpse")
    assert not any("/line-" in command for command in ran(studio, "rm -rf --"))


def test_dialogue_returns_the_existing_queue_recovery_without_committing_or_resubmitting(studio, dialogue_job):
    project, fal = dialogue_job
    fal.answers[ENDPOINT] = [QueueError("poll_unavailable", "acknowledged", "resume_existing", "Resume the existing job.")]
    repair(studio, project, shot="c7")
    (end,) = ended(studio.client, project)
    assert not end["ok"] and end["summary"] == "Resume the existing job."
    assert end["recovery"] == {"category": "poll_unavailable", "job_state": "acknowledged", "next_action": "resume_existing"}
    assert len(fal.calls) == 1 and not ledger(studio) and not ran(studio, "edit movie dialogue-replace")


def test_unconfirmed_dialogue_never_exports_or_submits_a_shot(studio, dialogue_job):
    project, fal = dialogue_job
    repair(studio, project, shot="c7", confirmed=False)
    (end,) = ended(studio.client, project)
    assert not end["ok"] and "permission" in end["summary"]
    assert not fal.calls and not ran(studio, "edit movie dialogue-input") and not ledger(studio)
