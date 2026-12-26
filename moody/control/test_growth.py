# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Growth's arithmetic (`growth.py`): what a network's numbers become, and what is worked out of them."""

from datetime import date, datetime, timedelta, timezone

import pytest

import growth

POSTED = datetime(2027, 1, 4, 12, tzinfo=timezone.utc)


def test_a_figure_a_network_does_not_give_is_never_read_as_zero():
    for network in ("instagram", "tiktok", "youtube", "x"):
        said = growth.normalize(network, {"views": "n/a", "likes": None, "comments": -1, "shares": True})
        assert said["metrics"] == dict.fromkeys(growth.METRIC_KEYS), network
        assert said["curve"] == [] and said["sources"] == []
        assert growth.normalize(network, None)["metrics"] == dict.fromkeys(growth.METRIC_KEYS)
    assert growth.normalize("tiktok", {"views": 0})["metrics"]["views"] == 0


def test_each_network_gives_only_what_the_contract_says_it_does():
    said = {
        "views": "1200", "likes": 30, "comments": 4, "shares": 5, "favorites": 6, "saves": 7, "profile_views": 8,
        "new_followers": 9, "full_video_watched_rate": 0.25, "average_time_watched": "7.5", "reels_skip_rate": 40,
        "average_view_duration_seconds": 11,
        "retention": [{"second": "3", "percentage": 0.6}, {"second": "0", "percentage": 1}, {"second": "x", "percentage": 0.2},
                      {"second": "4", "percentage": 60}],
        "impression_sources": [{"impression_source": "Follow", "percentage": 0.1}, {"impression_source": "For You", "percentage": 0.9}],
    }
    tiktok = growth.normalize("tiktok", said)
    assert (tiktok["metrics"]["views"], tiktok["metrics"]["saves"], tiktok["metrics"]["profile_visits"]) == (1200, 6, 8)
    assert (tiktok["metrics"]["followers"], tiktok["metrics"]["finished"], tiktok["metrics"]["watched_seconds"]) == (9, 0.25, 7.5)
    assert tiktok["curve"] == [[0, 1.0], [3, 0.6]]
    assert [one["name"] for one in tiktok["sources"]] == ["For You", "Follow"]
    youtube = growth.normalize("youtube", said)["metrics"]
    assert (youtube["shares"], youtube["saves"], youtube["profile_visits"], youtube["watched_seconds"]) == (None, None, None, 11)
    instagram = growth.normalize("instagram", said)
    assert (instagram["metrics"]["saves"], instagram["metrics"]["skipped"], instagram["metrics"]["finished"]) == (7, 0.4, None)
    assert instagram["curve"] == [] and instagram["sources"] == []


def test_the_drop_is_the_largest_share_of_those_watching_that_left_from_the_third_second_on_and_not_at_the_end():
    curve = [[0, 1.0], [1, 0.5], [2, 0.45], [3, 0.4], [4, 0.36], [5, 0.18], [6, 0.17], [7, 0.01]]
    assert growth.drop_of(curve) == (0.4, {"second": 5, "lost": 0.5})
    slow = [[0, 1.0], [1, 0.9], [2, 0.8], [3, 0.4], [4, 0.36], [5, 0.3], [6, 0.29]]
    assert growth.drop_of(slow) == (0.4, {"second": 3, "lost": 0.5}), "an opening that loses them at second 3 is a drop"
    assert growth.drop_of([]) == (None, None)
    assert growth.drop_of([[0, 1.0], [1, 0.9]]) == (None, None)


def reading(hours: float, views: int = 0) -> dict:
    return {"at": (POSTED + timedelta(hours=hours)).isoformat(), "metrics": {"views": views}}


def test_a_post_is_judged_by_the_reading_nearest_three_days_and_not_before_two():
    assert growth.judged_reading([reading(1), reading(47)], POSTED) is None
    assert growth.judged_reading([reading(48), reading(70), reading(168)], POSTED) == reading(70)
    assert growth.judged_reading([reading(168)], POSTED) == reading(168)


def test_a_post_is_read_on_the_schedule_and_no_more_after_four_weeks():
    ages = []
    at = POSTED
    while (upcoming := growth.next_read(POSTED, at)) is not None:
        ages.append((upcoming - POSTED).total_seconds() / 3600)
        at = upcoming
    assert ages == [1, 6, 24, 72, 168, 672]
    assert growth.next_read(POSTED, POSTED + timedelta(hours=30)) == POSTED + timedelta(hours=72)
    assert growth.week_of(date(2027, 1, 10)) == (date(2027, 1, 4), date(2027, 1, 10))


def test_a_ratio_is_over_the_median_of_the_same_network_and_needs_four_posts():
    found = growth.ratios([("a", "tiktok", 100), ("b", "tiktok", 200), ("c", "tiktok", 300), ("d", "tiktok", 400),
                           ("e", "youtube", 5), ("f", "tiktok", None)])
    assert found == {"a": 0.4, "b": 0.8, "c": 1.2, "d": 1.6, "e": None, "f": None}
    assert growth.ratios([("a", "tiktok", 1), ("b", "tiktok", 2), ("c", "tiktok", 3)]) == {"a": None, "b": None, "c": None}


def test_one_lucky_post_moves_a_lane_less_than_a_run_of_good_ones():
    lucky = growth.shares({"a": [2.0], "b": []})["a"]
    steady = growth.shares({"a": [2.0] * 9, "b": []})["a"]
    assert 0.5 < lucky < 0.6 < 0.7 < steady
    assert growth.shares({"a": [100.0], "b": []}) == growth.shares({"a": [8.0], "b": []}), "a ratio counts as 8 at most"
    assert growth.shares({"a": [1.0], "b": []}) == {"a": 0.5, "b": 0.5}


@pytest.mark.parametrize("count", [1, 2, 3, 6])
def test_shares_sum_to_one_and_every_lane_keeps_the_floor(count):
    lanes = {str(number): [8.0] * 20 if number == 0 else [0.125] * 20 for number in range(count)}
    found = growth.shares(lanes)
    assert sum(found.values()) == pytest.approx(1)
    assert min(found.values()) >= min(0.10, 0.5 / count) - 1e-9


def test_a_theory_is_judged_only_with_three_posts_each_way_and_held_or_failed_from_fifteen_percent():
    assert growth.verdict([2, 2], [1, 1, 1]) == ("testing", None)
    assert growth.verdict([2, 2, 2], [1, 1]) == ("testing", None)
    assert growth.verdict([1.15] * 3, [1.0] * 3)[0] == "held"
    assert growth.verdict([1.0] * 3, [1.15] * 3)[0] == "failed"
    assert growth.verdict([1.1] * 3, [1.0] * 3)[0] == "unclear"


PLAN = {"objective": "More views", "metric": "views", "networks": ["tiktok"], "lanes": [{"name": "Suspense"}],
        "posts_per_week": 3, "credits_per_week": 500}


def test_a_plan_is_kept_asking_and_running_unless_said():
    plan = growth.plan_of(PLAN)
    assert (plan["mode"], plan["paused"], plan["target"], plan["notes"]) == ("ask", False, None, "")


@pytest.mark.parametrize("change", [
    {"objective": " "}, {"metric": "likes"}, {"networks": []}, {"networks": ["discord"]}, {"lanes": []},
    {"lanes": [{"name": "a"}, {"name": "A"}]}, {"lanes": [{"name": str(n)} for n in range(7)]}, {"posts_per_week": 0},
    {"posts_per_week": 51}, {"posts_per_week": "3"}, {"posts_per_week": 1.5}, {"credits_per_week": -1},
    {"mode": "always"}, {"paused": "yes"}, {"target": 0},
])
def test_a_plan_out_of_range_is_refused_naming_the_field(change):
    with pytest.raises(growth.PlanError, match=f"^{next(iter(change))}"):
        growth.plan_of({**PLAN, **change})


def test_a_label_and_a_theory_are_kept_as_given_or_refused():
    theory = "0" * 8 + "-0000-0000-0000-" + "0" * 12
    assert growth.label_of({"lane": " a ", "theory": theory, "hook": None}) == {"lane": "a", "theory_id": theory}
    assert growth.label_of({"theory": ""}) == {"theory_id": None}
    with pytest.raises(growth.PlanError):
        growth.label_of({"theory": "the first one"})
    with pytest.raises(growth.PlanError):
        growth.theory_of({"claim": "Something", "post_ids": []})


def test_the_overview_of_nothing_has_no_figures_and_no_zeros_for_them():
    found = growth.overview(
        plan=None, posts=[], readings=[], theories=[], runs=[], connected=[], auto_open=False, week_credits=0, now=POSTED,
    )
    assert found["plan"] is None and found["lanes"] == []
    assert (found["progress"]["value"], found["progress"]["typical"], found["progress"]["typical_before"]) == (None, None, None)
