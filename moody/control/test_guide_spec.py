# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The written camera and blocking against projections worked by hand.

Most cases use a camera 5 m from the origin looking straight at it with a
36 mm lens on a 16:9 frame, where the focal length is 1 and a point 1 m to the
viewer's right at the origin's depth falls at 0.5 + 1/5 = 0.7 of the frame.
"""

from __future__ import annotations

import re
from typing import Any

import pytest

import guide_spec
from takes import PROMPT_CHARACTERS

Json = dict[str, Any]


def key(frame: int, eye: tuple[float, float, float] = (0, 1.6, 5), target: tuple[float, float, float] = (0, 1.6, 0)) -> Json:
    """A camera key on a 36 mm lens."""
    return {"frame": frame, "eye": list(eye), "target": list(target), "lens": 36, "roll": 0}


def person(name: str, *positions: tuple[int, float, float], turn: float = 0, pose: str = "stand") -> Json:
    """A person at `(frame, x, z)` keys."""
    return {
        "id": name, "shape": "person", "color": "#808080", "size": [0.55, 1.7, 0.35],
        "keys": [{"frame": f, "position": [x, 0, z], "rotation": [0, turn, 0], "pose": pose, "visible": True} for f, x, z in positions],
    }


def shot(name: str, objects: list[Json], camera: list[Json] | None = None, frames: int = 72) -> Json:
    """A shot of the plan."""
    return {"id": name, "frames": frames, "action": f"Action of {name}.", "reveal": f"Reveal of {name}.", "movement": "Hold",
            "camera": camera or [key(0)], "objects": objects}


def plan(*shots: Json) -> Json:
    """A plan of these shots."""
    return {"title": "Worked by hand", "fps": 24, "aspect_ratio": "16:9", "shots": list(shots), "references": [], "style": "",
            "continuity": "", "audio": "", "exclusions": ""}


def test_a_thing_to_the_viewers_right_projects_to_the_right_third_and_from_behind_to_the_left() -> None:
    body = guide_spec.body_at(person("a", (0, 1, 0)), 0)
    front = guide_spec.seen(guide_spec.camera_at(shot("s", []), 0), body, guide_spec.frame_shape("16:9"))
    behind = guide_spec.seen(guide_spec.camera_at(shot("s", [], [key(0, (0, 1.6, -5))]), 0), body, guide_spec.frame_shape("16:9"))
    assert front.across == pytest.approx(0.7, abs=0.01)
    assert behind.across == pytest.approx(0.3, abs=0.01)
    # A 1.7 m person 5 m off, eyes of the lens at 1.6 m: the head's top sits just above the middle
    assert front.box[1] == pytest.approx(0.5 - 0.1 / 4.825 / 0.5625, abs=0.01)
    assert "right third" in guide_spec.spec(plan(shot("s", [person("woman", (0, 1.2, 0))])))


def test_a_person_facing_the_lens_and_one_turned_to_frame_right_are_said_so() -> None:
    written = guide_spec.spec(plan(shot("s", [person("woman", (0, -1, 0)), person("man", (0, 1, 0), turn=90)])))
    woman, man = (next(line for line in written.splitlines() if line.startswith(f"- The {name}")) for name in ("woman", "man"))
    assert "facing camera" in woman and "left third" in woman
    assert "facing frame right" in man


def test_a_push_in_is_written_with_its_travel_and_distances() -> None:
    written = guide_spec.spec(plan(shot("s", [person("woman", (0, 0, 0))], [key(0, (0, 1.5, 6), (0, 1.2, 0)), key(71, (0, 1.5, 3), (0, 1.2, 0))])))
    assert "the camera dollies forward through the whole shot, from its first frame to its last, 3.0 m (6.0 to 3.0 m)" in written
    assert "pan" not in written


def test_a_push_through_the_whole_shot_says_so_and_what_grows_and_one_that_stops_midway_how_it_ends() -> None:
    def camera(last: int) -> str:
        path = [key(0, (0, 1.5, 6), (0, 1.2, 0)), key(last, (0, 1.5, 4), (0, 1.2, 0))]
        written = guide_spec.spec(plan(shot("s", [person("woman", (0, 0, 0))], path)))
        return next(line for line in written.splitlines() if line.startswith("Camera:"))

    whole, part = camera(71), camera(40)
    assert "through the whole shot" in whole and "easing" not in whole
    assert "easing" in part and "through the whole shot" not in part
    for line in (whole, part):
        before, after = (int(share) for share in re.search(r"the woman grows from (\d+)% to (\d+)% of the frame's height", line).groups())
        # 1.7 m seen from 6 m and from 4 m
        assert after / before == pytest.approx(6 / 4, abs=0.15)
        assert "spreads toward the edges of the frame; ends on a full shot, no closer" in line


def test_a_push_that_drifts_a_little_is_one_move_and_one_that_circles_the_subject_two() -> None:
    def camera(x: float) -> str:
        path = [key(0, (0, 1.5, 6), (0, 1.2, 0)), key(71, (x, 1.5, 4), (0, 1.2, 0))]
        written = guide_spec.spec(plan(shot("s", [person("woman", (0, 0, 0))], path)))
        return next(line for line in written.splitlines() if line.startswith("Camera:"))

    slight, wide = camera(0.2), camera(1.5)
    assert slight.startswith("Camera: the camera dollies forward") and " while " not in slight
    assert "arc toward frame" in wide and "dollies forward" in wide


def test_a_pull_back_says_what_shrinks_and_a_push_that_a_walker_keeps_ahead_of_says_no_growth() -> None:
    back = guide_spec.spec(plan(shot("s", [person("woman", (0, 0, 0))], [key(0, (0, 1.5, 4), (0, 1.2, 0)), key(71, (0, 1.5, 6), (0, 1.2, 0))])))
    assert "the woman shrinks from" in back and "draws in from the edges of the frame" in back
    follow = [key(0, (0, 1.5, 6), (0, 1.2, 0)), key(71, (0, 1.5, 3), (0, 1.2, -3))]
    kept = guide_spec.spec(plan(shot("s", [person("woman", (0, 0, 0), (71, 0, -3), turn=180, pose="walk")], follow)))
    assert "dollies forward" in kept and "grows" not in kept


def test_a_pan_is_written_with_its_side_and_angle_and_which_way_the_picture_slides() -> None:
    written = guide_spec.spec(plan(shot("s", [person("woman", (0, 2, 0))], [key(0), key(71, target=(2, 1.6, 0))])))
    # atan(2 / 5) is 21.8 degrees
    assert "pan right 22°" in written and "the picture slides left" in written


def test_a_still_camera_says_so_and_a_walker_enters_by_the_edge_at_its_time() -> None:
    written = guide_spec.spec(plan(shot("s", [person("man", (0, -6, 0), (71, 0, 0), turn=90, pose="walk")])))
    assert "Camera: completely still" in written
    line = next(line for line in written.splitlines() if line.startswith("- The man"))
    assert line.startswith("- The man: out of frame;") and "walks toward frame right, 6.0 m" in line
    at = float(line.split("enters from the left edge of the frame at ")[1].split(" s")[0])
    # The box is half in when its middle is at the edge, x = -2.5, a little past halfway along the eased path
    assert 1.2 < at < 2.2


def test_a_camera_straight_above_glides_toward_an_edge_of_its_frame_and_never_reads_as_still_or_panning() -> None:
    above = [key(0, (0, 9, 2), (0, 0, 2)), key(71, (0, 9, -3), (0, 0, -3))]
    written = guide_spec.spec(plan(shot("s", [person("woman", (0, 0, 2), (71, 0, -3), turn=180, pose="walk")], above)))
    assert "looking straight down" in written
    assert "glide over the ground toward the top of the frame, 5.0 m" in written
    assert not any(wrong in written for wrong in ("completely still", "push-in", "pan "))
    assert "facing the top of the frame; walks toward the top of the frame, 5.0 m; same place in frame at the end" in written


def test_later_shots_count_their_time_from_the_start_of_the_film() -> None:
    two = plan(shot("one", [person("woman", (0, 0, 0))], frames=48), shot("two", [person("woman", (0, 0, 0))], frames=60))
    written = guide_spec.spec(two, actions=True, names={"woman": "Ana (@Image1)"})
    assert "SHOT 2 | 2.0-4.5 s" in written
    assert "Action: Action of two. Reveal: Reveal of two." in written
    assert "Ana (@Image1)" in written and "woman" not in written
    assert "Action:" not in guide_spec.spec(two)


def test_six_shots_of_thirty_seconds_with_two_people_stay_compact() -> None:
    shots = [
        shot(f"s{i}", [person("woman", (0, -1, 0), (119, -0.4, 0.4), pose="walk"), person("man", (0, 1, 0))],
             [key(0, (0, 1.5, 6), (0, 1.2, 0)), key(119, (1, 1.5, 4), (0.4, 1.2, 0))], frames=120)
        for i in range(6)
    ]
    # Most of a take's prompt is left for the look, the pictures, the actions, and the lines
    assert len(guide_spec.spec(plan(*shots))) <= PROMPT_CHARACTERS // 5


def test_a_floor_slab_is_setting_and_not_blocked() -> None:
    floor = {"id": "floor", "shape": "box", "color": "#808080", "size": [20, 0.1, 20],
             "keys": [{"frame": 0, "position": [0, -0.1, 0], "rotation": [0, 0, 0], "pose": "idle", "visible": True}]}
    assert "floor" not in guide_spec.spec(plan(shot("s", [floor, person("woman", (0, 0, 0))])))


def test_a_plan_that_is_not_one_is_refused() -> None:
    with pytest.raises(ValueError):
        guide_spec.spec({"title": "no shots"})
