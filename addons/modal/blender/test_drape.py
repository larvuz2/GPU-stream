# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How loose clothes hang on a posed figure (`drape.py`), on points and bone turns alone."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="the drape is NumPy")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drape  # noqa: E402

# A 1.75 m figure facing -Y, its arms at its sides
BONES = {
    "hips": ((0, 0, 0.95), (0, 0, 1.1)), "spine": ((0, 0, 1.1), (0, 0, 1.25)), "chest": ((0, 0, 1.25), (0, 0, 1.45)),
    "neck": ((0, 0, 1.45), (0, 0, 1.52)), "head": ((0, 0, 1.52), (0, 0, 1.75)),
}
for side, sign in (("L", 1), ("R", -1)):
    BONES |= {f"thigh.{side}": ((sign * 0.1, 0, 0.92), (sign * 0.1, 0, 0.5)), f"shin.{side}": ((sign * 0.1, 0, 0.5), (sign * 0.1, 0, 0.1)),
              f"foot.{side}": ((sign * 0.1, 0, 0.1), (sign * 0.1, -0.1, 0.02)), f"hand.{side}": ((sign * 0.35, 0, 0.85), (sign * 0.38, 0, 0.75))}
BODY = drape.Body({name: (np.array(head, float), np.array(tail, float)) for name, (head, tail) in BONES.items()}, np.array([0.0, -1.0, 0.0]), 1.75)


def turn(degrees: float, about: tuple[float, float, float]) -> np.ndarray:
    """A 4x4 turn about an axis along x through a point."""
    angle = np.radians(degrees)
    matrix = np.eye(4)
    matrix[1:3, 1:3] = [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    matrix[:3, 3] = np.array(about) - matrix[:3, :3] @ np.array(about)
    return matrix


def rest_turns() -> dict:
    return {name: np.eye(4) for name in BONES}


def rings(radius: float, heights: list[float], around: int = 40) -> np.ndarray:
    angles = np.linspace(0, 2 * np.pi, around, endpoint=False)
    return np.array([(radius * np.cos(a), radius * np.sin(a), z) for z in heights for a in angles])


SKIRT = rings(0.3, [0.15, 0.35, 0.55, 0.72, 0.9, 1.0])


def test_soft_parts_are_told_by_material_name_shape_and_what_the_script_said() -> None:
    cape = np.array([(x, 0.2, z) for x in np.linspace(-0.3, 0.3, 9) for z in np.linspace(0.5, 1.45, 12)])
    beard = np.array([(x, -0.12, z) for x in np.linspace(-0.08, 0.08, 5) for z in np.linspace(1.15, 1.58, 12)])
    assert drape.rule({"skirt"}, "fabric", None, SKIRT, BODY) == "skirt"
    assert drape.rule({"part"}, "fabric", None, SKIRT, BODY) == "skirt", "a ring round both legs is a skirt whatever it is called"
    assert drape.rule({"cape"}, "leather", None, cape, BODY) == "hang"
    assert drape.rule({"beard"}, "fabric", None, beard, BODY) == "lie"
    assert drape.rule({"skirt"}, "fabric", False, SKIRT, BODY) is None, "k.hard keeps a part rigid"
    assert drape.rule({"skirt"}, "steel", True, SKIRT, BODY) == "skirt", "k.soft loosens one of any material"
    assert drape.rule({"plate"}, "steel", None, cape, BODY) is None


def test_a_skirt_lies_over_both_thighs_and_falls_from_the_knees_when_the_figure_sits() -> None:
    turns = rest_turns()
    for side, sign in (("L", 1), ("R", -1)):
        hip = (sign * 0.1, 0, 0.92)
        turns[f"thigh.{side}"] = turn(-90, hip)
        shin = np.eye(4)
        shin[:3, 3] = turns[f"thigh.{side}"][:3, :3] @ np.array([sign * 0.1, 0, 0.5]) + turns[f"thigh.{side}"][:3, 3] - np.array([sign * 0.1, 0, 0.5])
        turns[f"shin.{side}"] = shin
    out = drape.posed("skirt", SKIRT, BODY, turns, radius=0.09)
    # The front of the ring at knee height lies on the thighs, not a whole skirt radius above them
    front = out[(np.abs(SKIRT[:, 2] - 0.55) < 0.01) & (SKIRT[:, 1] < -0.28)]
    assert front[:, 2].max() < 0.92 + 0.14 and front[:, 1].mean() < -0.2
    hem = out[np.abs(SKIRT[:, 2] - 0.15) < 0.01]
    assert hem[:, 1].mean() < -0.3 and hem[:, 2].mean() < 0.6, "the hem hangs from the knees"
    assert np.ptp(out[:, 1]) < 1.3, "nothing stands out like a horn"


def test_a_standing_skirt_stays_as_it_was_built() -> None:
    assert drape.posed("skirt", SKIRT, BODY, rest_turns(), radius=0.09) == pytest.approx(SKIRT, abs=0.015)


def test_a_beards_tip_stays_on_the_chest_when_the_head_bows() -> None:
    turns = rest_turns()
    turns["head"] = turn(30, (0, 0, 1.52))
    beard = np.array([(0.0, -0.12, 1.6), (0.0, -0.16, 1.15)])
    out = drape.posed("lie", beard, BODY, turns)
    assert out[1] == pytest.approx(beard[1], abs=1e-6) and np.linalg.norm(out[0] - beard[0]) > 0.02


def test_a_cape_streams_back_in_the_wind_and_hangs_without_it() -> None:
    cape = np.array([(x, 0.18, z) for x in (-0.2, 0.2) for z in (1.45, 0.45)])
    still = drape.posed("hang", cape, BODY, rest_turns())
    blown = drape.posed("hang", cape, BODY, rest_turns(), wind=60)
    assert still == pytest.approx(cape, abs=0.1)
    assert (blown[1::2, 1] - still[1::2, 1]).min() > 0.6 and blown[1::2, 2].min() > 0.7
