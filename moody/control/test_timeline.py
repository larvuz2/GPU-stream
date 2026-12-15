# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the page is given of a Cut Room edit's timeline, and how the place a person looked at on it reaches the agent.

The timeline is the editor's own file, read from a machine anyone with the
project can run commands on, so it is held to the shape the page draws and
bounded; a file that is not that shape gives no timeline at all.
"""

from __future__ import annotations

import copy
import json
from typing import Any

import pytest

import timeline


def take(k: int, source: str) -> dict[str, Any]:
    """A take as the editor writes one."""
    return {"k": k, "note": f"take {k}", "when": "2026-12-01T10:00:00Z", "source": source}


def shot(shot_id: str, n: int, start: int, frames: int, stems: dict[str, bool] | None = None) -> dict[str, Any]:
    """A shot as the editor writes one, cut from a chunk on the machine."""
    return {
        "id": shot_id, "n": n, "label": f"s{n:02d}", "chunk": "c01", "start": start, "frames": frames,
        "source": "/home/user/projects/p/chunks/c01.mp4", "in": 4.0 * (n - 1), "out": 4.0 * n, "handles": [0.5, None],
        "dissolve": 0, "text": "", "note": "", "takes": [take(0, "chunks/c01.mp4")], "active": 0,
        "stems": stems or {"dialogue": False, "effects": False, "music": False},
    }


def written(**changes: Any) -> dict[str, Any]:
    """A timeline as the editor writes it beside an edit of three shots, its glimpse current."""
    found = {
        "schema": 1, "edit": "movie", "render": "edits/movie.mp4", "rendered": True, "current": False,
        "glimpse": "edits/movie-glimpse.mp4", "glimpse_current": True, "fps": "24", "size": [1080, 1920],
        "aspect": "9:16", "seconds": 12.0, "frames": 288, "fade": [0.0, 0.5],
        "shots": [shot("c1", 1, 0, 96), shot("c7", 2, 96, 96, {"dialogue": True, "effects": True, "music": False}), shot("c3", 3, 192, 96)],
        "audio": [
            {"lane": "footage", "start": 0, "frames": 96, "shot": "c1", "volume": 1.0},
            {"lane": "dialogue", "start": 96, "frames": 96, "shot": "c7", "volume": 1.0},
            {"lane": "music", "start": 0, "frames": 400, "shot": None, "volume": 0.6, "sound": "A", "source": "/home/user/music.wav"},
            {"lane": "effects", "start": 300, "frames": 20, "shot": None, "volume": 1.0, "sound": "B", "source": "x.wav"},
        ],
        "lanes": {"music": {"volume": 0.8, "muted": False}},
        "history": 3,
    }
    found.update(changes)
    return found


def test_a_glimpse_carries_its_edits_timeline_with_no_path_of_the_machine_in_it():
    drawn = timeline.timeline_of(json.dumps(written()), "edits/movie-glimpse.mp4")
    assert drawn is not None and drawn["shown"] == "glimpse" and drawn["current"] is True
    assert "/home/user" not in json.dumps(drawn) and "chunks/" not in json.dumps(drawn), "sources stay on the machine"
    assert [one["id"] for one in drawn["shots"]] == ["c1", "c7", "c3"]
    assert drawn["shots"][1]["stems"] == {"dialogue": True, "effects": True, "music": False}
    assert drawn["shots"][0]["takes"] == [{"k": 0, "note": "take 0", "when": "2026-12-01T10:00:00Z"}]
    assert [one["lane"] for one in drawn["audio"]] == ["footage", "dialogue", "music"], "a sound past the end is not drawn"
    assert drawn["audio"][2]["frames"] < 400, "a sound running past the end is cut at it"
    assert set(drawn["lanes"]) == set(timeline.LANES) and drawn["lanes"]["music"]["volume"] == 0.8


def test_each_stretch_of_sound_carries_its_own_bars_at_the_density_of_the_whole_files_and_bars_that_are_not_levels_are_left_out():
    given = written()
    # The editor's ten a second: the dialogue's four seconds loud then quiet, the footage's not levels at all
    given["audio"][1]["bars"] = [80] * 20 + [5] * 20
    given["audio"][0]["bars"] = ["/home/user/x.wav"] * 40
    given["audio"][2]["bars"] = [True] * 120
    drawn = timeline.timeline_of(json.dumps(given), "edits/movie-glimpse.mp4")
    footage, dialogue, music = drawn["audio"]
    assert len(dialogue["bars"]) == round(timeline.BARS * 96 / 288) == 80, "as many a second as the whole file's bars"
    assert dialogue["bars"] == [80] * 40 + [5] * 40, "each the loudest of those it spans"
    assert "bars" not in footage and "bars" not in music, "what is no level is left out, and the page draws the mix there"


def test_the_render_carries_the_timeline_as_stale_where_the_edit_changed_since():
    drawn = timeline.timeline_of(json.dumps(written()), "edits/movie.mp4")
    assert drawn is not None and drawn["shown"] == "render" and drawn["current"] is False


@pytest.mark.parametrize(
    "text, shown",
    [
        (json.dumps(written()), "edits/other.mp4"),
        (json.dumps(written()), "renders/movie.mp4"),
        (json.dumps(written(schema=2)), "edits/movie.mp4"),
        ("{not json", "edits/movie.mp4"),
        (json.dumps(written(fps="fast")), "edits/movie.mp4"),
        (json.dumps(written(size=[1080])), "edits/movie.mp4"),
        (json.dumps(written(edit="../etc")), "edits/movie.mp4"),
        (json.dumps(written(shots=[shot("c1", 1, 0, 500)])), "edits/movie.mp4"),
        (json.dumps(written(shots=[shot("../x", 1, 0, 96)])), "edits/movie.mp4"),
        (json.dumps(written(shots=[shot("c1", 1, 0, 96)] * (timeline.SHOTS + 1))), "edits/movie.mp4"),
        (json.dumps(written(audio=[{"lane": "speech", "start": 0, "frames": 1}])), "edits/movie.mp4"),
    ],
)
def test_a_timeline_that_is_not_the_files_or_not_whole_gives_none(text, shown):
    assert timeline.timeline_of(text, shown) is None


def test_a_take_in_play_must_be_one_the_shot_has():
    broken = written()
    broken["shots"][0]["active"] = 4
    assert timeline.timeline_of(json.dumps(broken), "edits/movie.mp4") is None


def test_only_a_render_or_glimpse_of_an_edit_is_asked_for_a_timeline():
    assert timeline.shown_edit("edits/movie.mp4") == "movie"
    assert timeline.shown_edit("edits/movie-glimpse.mp4") == "movie"
    assert timeline.shown_edit("edits/movie/shots/c7/clip.mp4") is None
    assert timeline.shown_edit("exports/movie.mp4") is None
    with pytest.raises(ValueError):
        timeline.timeline_command("/work", "../x")
    assert "./edits/movie/timeline.json" in timeline.timeline_command("/work", "movie")


def test_where_the_person_looked_is_kept_as_given_and_told_in_one_line():
    looked = timeline.screen_of({"timeline": "movie", "at": 43.2, "shot": "c7"})
    assert looked == {"timeline": "movie", "at": 43.2, "shot": "c7"}
    assert timeline.screen_line(looked) == '[On the Screen as they wrote: the movie "movie", playhead 0:43.2, shot c7]'
    assert timeline.screen_line({"timeline": "movie", "at": 3725.04, "shot": None}).endswith("playhead 1:02:05.0]")
    assert timeline.screen_line(None) == "" and timeline.screen_line({"timeline": "x", "at": -1}) == ""


@pytest.mark.parametrize(
    "given",
    [
        {"timeline": "movie", "at": 1, "shot": "c7", "extra": 1},
        {"timeline": "Movie!", "at": 1},
        {"timeline": "movie", "at": -0.1},
        {"timeline": "movie", "at": True},
        {"timeline": "movie", "at": float("inf")},
        {"timeline": "movie", "at": 1, "shot": "c7; rm -rf /"},
        "movie at 43",
    ],
)
def test_a_screen_that_is_not_one_is_refused_with_a_sentence(given):
    with pytest.raises(ValueError) as refused:
        timeline.screen_of(copy.deepcopy(given))
    assert str(refused.value).startswith("screen")
