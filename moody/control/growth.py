# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A channel run toward a goal: its plan, what its posts did, and everything worked out of the numbers.

Everything here is a function of what it is given (STUDIO.md, Growth): the rows
are `Sessions`'s to read and write (`Sessions.growth_overview` and its
neighbors), the posts Upload-Post's (`uploadpost.UploadPost.post_analytics`),
and the runs the database's to claim. A figure shown is one a network gave or
one worked out of those here; a model supplies none.

**Normalizing** (`normalize`). Upload-Post's `post_metrics` is a different
object on each network, and any field of it may be missing, a string, or out of
range. What cannot be read as a number in its range is `None`, never 0, since a
0 says nobody did and `None` that the network said nothing. A network's field
is read only for what that network gives (the contract's table): a TikTok
`favorites` is a save and a YouTube one is not, TikTok alone gives profile
visits, new followers, the share who finished, the retention curve, and where
views came from, and Instagram alone the share of a Reel's plays skipped in its
first seconds, which it says in percent and everything here keeps as a part of
1. TikTok's curve is a list of `{second, percentage}` with the second as a
string and the percentage a part of 1.

**The drop** (`drop_of`). `opening` is the share still watching at second 3,
and the drop the second, from that one on, at which the largest part of those
still watching left, measured against the point before it. The first two seconds
are left out, since people swiping past would hide every other drop, and so is
the last, since everyone leaves as a video ends.

**Judging** (`judged_reading`, `ratios`, `shares`, `verdict`). A post is judged
by its reading nearest 72 hours old, once one is at least 48 hours old, so posts
are compared at the same age. Its ratio is its value of the plan's metric over
the median of the judged posts on its network, which takes an account's size out
of it. A lane's share of the next batch sums the logarithms of its posts'
ratios, each held to 1/8 to 8, over their number plus `SHARE_PRIOR`: the added
posts that did exactly the median are what keep one lucky video from moving
much, and the floor keeps every lane being tried. A theory's verdict compares
the median ratio of the posts that carry it with that of the others.

**Reading** (`next_read`). A post is read at `READ_AFTER` past the time it went
out; `next_read` is the first of those still to come.

**The week** (`week_of`) runs from Monday, in UTC, as the ads plan's does.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Any

from uploadpost import INSTAGRAM, NETWORKS, TIKTOK, X, YOUTUBE

# What a plan may be judged by, the metric keys a reading holds, and the modes a plan has
METRICS = ("views", "profile_visits", "followers", "shares", "saves", "comments")
METRIC_KEYS = (
    "views", "likes", "comments", "shares", "saves", "profile_visits", "followers", "watched_seconds", "finished", "skipped",
)
ASK, AUTO = "ask", "auto"
# When a post is read after it went out, in hours
READ_AFTER = tuple(timedelta(hours=hours) for hours in (1, 6, 24, 72, 7 * 24, 28 * 24))
# The second a curve's opening is read at, and the first its drop can stand at
OPENING_AT = 3
# A post is judged by the reading nearest this old, and not before one is at least `JUDGE_LEAST` old
JUDGE_AT, JUDGE_LEAST = timedelta(hours=72), timedelta(hours=48)
# The judged posts a network needs before a ratio means anything, and a lane before it is called enough
RATIO_LEAST, LANE_LEAST = 4, 3
# A ratio is held to this range before its logarithm, and a lane's sum of them is divided over its posts plus this
RATIO_LOW, RATIO_HIGH, SHARE_PRIOR, FLOOR = 1 / 8, 8.0, 3, 0.10
# The posts that carry a theory and the others it takes to judge it, and how far apart their medians must be
VERDICT_LEAST, VERDICT_MARGIN = 3, 1.15
PROGRESS_DAYS = 28
# How many of each the overview shows
POSTS_SHOWN, THEORIES_SHOWN, RUNS_SHOWN = 60, 40, 20
LANES_MOST, POSTS_A_WEEK_MOST, CREDITS_MOST, TARGET_MOST = 6, 50, 1_000_000, 10**12
OBJECTIVE_MOST, NOTES_MOST, LANE_MOST, LANE_NOTE_MOST = 1000, 2000, 60, 500
HOOK_MOST, CLAIM_MOST, BECAUSE_MOST, TEST_MOST, NOTE_MOST, SUMMARY_MOST = 300, 500, 1000, 500, 500, 500
THEORY_POSTS_MOST, SECOND_MOST, CURVE_MOST = 20, 3600, 1200
ID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
# What opens a run's turn. It is Moody's, never the person's: its event is marked `from: growth`
RUN_MESSAGE = (
    "This is a growth review that Moody started itself, on the plan the person set to auto. The person did not write it "
    "and is not watching. Read the channel's numbers, settle the theories they can settle, and make and post the next "
    "videos the plan calls for, within its week's posts and credits and on its networks, each with its lane. Then say in "
    "a few lines what you learned and what you did."
)


class PlanError(Exception):
    """A plan, a label, or a theory that cannot be kept, said in words for whoever sent it."""


def number(value: Any) -> float | None:
    """A network's figure as a number of at least 0, from a number or a string of one; `None` for anything else."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        found = float(value)
    except (ValueError, OverflowError):
        return None
    return found if math.isfinite(found) and 0 <= found <= 1e15 else None


def whole(value: Any) -> int | None:
    """A network's count: `number`, to the nearest whole."""
    found = number(value)
    return None if found is None else round(found)


def part(value: Any) -> float | None:
    """A network's part of 1: `number` of no more than 1."""
    found = number(value)
    return found if found is not None and found <= 1 else None


def _first(found: Mapping[str, Any], *keys: str) -> float | None:
    """The first of these fields that reads as a number."""
    return next((value for value in (number(found.get(key)) for key in keys) if value is not None), None)


def _curve(rows: Any) -> list[list[float]]:
    """TikTok's retention as `[[second, part], ...]` in order of seconds, each second once; points that do not read are left out."""
    points: dict[int, float] = {}
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict):
            second, share = whole(row.get("second")), part(row.get("percentage"))
            if second is not None and second <= SECOND_MOST and share is not None:
                points[second] = share
    return [[second, points[second]] for second in sorted(points)][:CURVE_MOST]


def _sources(rows: Any) -> list[dict[str, Any]]:
    """TikTok's impression sources as `[{name, share}]`, the largest first."""
    found = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict):
            name, share = row.get("impression_source"), part(row.get("percentage"))
            if isinstance(name, str) and name.strip() and share is not None:
                found.append({"name": name.strip()[:60], "share": share})
    return sorted(found, key=lambda one: -one["share"])[:20]


def normalize(network: str, post_metrics: Any) -> dict[str, Any]:
    """A network's `post_metrics` as `{metrics, curve, sources}`, with every key of `METRIC_KEYS` and `None` where not given."""
    found = post_metrics if isinstance(post_metrics, dict) else {}
    metrics: dict[str, Any] = dict.fromkeys(METRIC_KEYS)
    curve: list[list[float]] = []
    sources: list[dict[str, Any]] = []
    read: dict[str, tuple[str, ...]] = {"views": ("views",), "likes": ("likes",), "comments": ("comments",)}
    if network == INSTAGRAM:
        read |= {"likes": ("likes", "total_like_count"), "comments": ("comments", "total_comments_count"),
                 "views": ("views", "total_views_count"), "shares": ("shares", "shares_count"), "saves": ("saves", "saved_count")}
    elif network == TIKTOK:
        read |= {"shares": ("shares",), "saves": ("favorites",), "profile_visits": ("profile_views",), "followers": ("new_followers",)}
    elif network == X:
        read |= {"views": ("views", "impressions"), "comments": ("comments", "replies"), "shares": ("shares", "reposts", "retweets"),
                 "saves": ("saves", "bookmarks")}
    for key, names in read.items():
        value = _first(found, *names)
        metrics[key] = None if value is None else round(value)
    if network == TIKTOK:
        metrics["watched_seconds"] = number(found.get("average_time_watched"))
        metrics["finished"] = part(found.get("full_video_watched_rate"))
        curve, sources = _curve(found.get("retention")), _sources(found.get("impression_sources"))
    elif network == YOUTUBE:
        metrics["watched_seconds"] = number(found.get("average_view_duration_seconds"))
    elif network == INSTAGRAM:
        metrics["watched_seconds"] = number(found.get("average_time_watched"))
        skipped = number(found.get("reels_skip_rate"))
        metrics["skipped"] = None if skipped is None or skipped > 100 else round(skipped / 100, 6)
    return {"metrics": metrics, "curve": curve, "sources": sources}


def drop_of(curve: Sequence[Sequence[float]]) -> tuple[float | None, dict[str, Any] | None]:
    """A curve's `opening` (the share still watching at second 3) and its largest drop from there on, or `None` for either."""
    opening = next((share for second, share in curve if second == OPENING_AT), None)
    drop = None
    for (_, before), (second, share) in zip(curve, curve[1:-1]):
        if second >= OPENING_AT and before > 0 and share < before:
            lost = (before - share) / before
            if drop is None or lost > drop["lost"]:
                drop = {"second": int(second), "lost": round(lost, 4)}
    return opening, drop


def moment(value: Any) -> datetime | None:
    """A time as the database writes it, in UTC where it names no zone; `None` for what is no time."""
    if isinstance(value, datetime):
        found = value
    else:
        try:
            found = datetime.fromisoformat(str(value))
        except ValueError:
            return None
    return found if found.tzinfo else found.replace(tzinfo=timezone.utc)


def judged_reading(readings: Iterable[Mapping[str, Any]], posted_at: Any) -> Mapping[str, Any] | None:
    """The reading a post is judged by: of those at least `JUDGE_LEAST` old, the one nearest `JUDGE_AT`; else none."""
    posted = moment(posted_at)
    if posted is None:
        return None
    old = [(at - posted, one) for one in readings if (at := moment(one.get("at"))) is not None and at - posted >= JUDGE_LEAST]
    return min(old, key=lambda pair: abs(pair[0] - JUDGE_AT))[1] if old else None


def next_read(posted_at: Any, now: datetime) -> datetime | None:
    """The first time of the reading schedule still to come for a post that went out at `posted_at`; `None` after the last."""
    posted = moment(posted_at)
    if posted is None:
        return None
    return next((posted + after for after in READ_AFTER if posted + after > now), None)


def week_of(today: date) -> tuple[date, date]:
    """The week, Monday to Sunday, that holds a date."""
    since = today - timedelta(days=today.weekday())
    return since, since + timedelta(days=6)


def ratios(posts: Iterable[tuple[str, str, float | None]]) -> dict[str, float | None]:
    """Each judged post's value over the median of its network's judged values, itself among them.

    Each post is `(id, network, value)`, the value of the plan's metric at its
    judging reading. A network with fewer than `RATIO_LEAST` values, a post
    with none, and a median of 0 give `None`.
    """
    listed = list(posts)
    by_network: dict[str, list[float]] = {}
    for _, network, value in listed:
        if value is not None:
            by_network.setdefault(network, []).append(value)
    middles = {network: median(values) for network, values in by_network.items() if len(values) >= RATIO_LEAST}
    return {
        post: value / middles[network] if value is not None and middles.get(network) else None
        for post, network, value in listed
    }


def shares(lanes: Mapping[str, Sequence[float]]) -> dict[str, float]:
    """How much of the next batch each lane gets, from its posts' ratios; the shares sum to 1 and none is under the floor."""
    if not lanes:
        return {}
    weights = {
        name: math.exp(2 * sum(math.log(min(max(one, RATIO_LOW), RATIO_HIGH)) for one in found) / (len(found) + SHARE_PRIOR))
        for name, found in lanes.items()
    }
    floor = min(FLOOR, 0.5 / len(lanes))
    floored: set[str] = set()
    while True:
        free = 1 - floor * len(floored)
        total = sum(weight for name, weight in weights.items() if name not in floored)
        found = {name: floor if name in floored else free * weight / total for name, weight in weights.items()}
        low = {name for name, share in found.items() if share < floor - 1e-12}
        if not low - floored:
            return found
        floored |= low


def verdict(carrying: Sequence[float], others: Sequence[float]) -> tuple[str, float | None]:
    """A theory's status from the ratios of the judged posts that carry it and of the others, and one median over the other."""
    if len(carrying) < VERDICT_LEAST or len(others) < VERDICT_LEAST:
        return "testing", None
    with_it, without = median(carrying), median(others)
    if without == 0:
        return ("held" if with_it > 0 else "unclear"), None
    ratio = with_it / without
    # The bounds themselves count, whatever the division rounds them to
    held = ratio >= VERDICT_MARGIN - 1e-9
    failed = ratio <= 1 / VERDICT_MARGIN + 1e-9
    return ("held" if held else "failed" if failed else "unclear"), ratio


def _text(value: Any, name: str, most: int, required: bool = False) -> str:
    """A field's words, trimmed and without NULs, which the database refuses.

    Raises:
        PlanError: Not text, longer than `most`, or empty where required.
    """
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise PlanError(f"{name}: write it as text.")
    found = value.replace("\0", "").strip()
    if required and not found:
        raise PlanError(f"{name}: this is needed.")
    if len(found) > most:
        raise PlanError(f"{name}: keep it to {most} characters; this has {len(found)}.")
    return found


def _ranged(value: Any, name: str, low: float, high: float, integral: bool = False) -> float:
    """A number in a range, from a JSON number.

    Raises:
        PlanError: Anything else.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high or (
        integral and value != int(value)
    ):
        raise PlanError(f"{name}: give a {'whole ' if integral else ''}number from {low:,.0f} to {high:,.0f}.")
    return int(value) if integral else value


def lane_of(given: Any) -> dict[str, str]:
    """One lane of a plan as it is kept.

    Raises:
        PlanError: No name, or a field too long.
    """
    if not isinstance(given, dict):
        raise PlanError("lanes: each lane is {name, note}.")
    return {
        "name": _text(given.get("name"), "lanes: a lane's name", LANE_MOST, required=True),
        "note": _text(given.get("note"), "lanes: a lane's note", LANE_NOTE_MOST),
    }


def plan_of(given: Mapping[str, Any]) -> dict[str, Any]:
    """The plan of these fields as the database keeps it, `mode` `ask` and not paused unless said.

    Raises:
        PlanError: The first field missing or out of its range, in a sentence that opens with its name.
    """
    objective = _text(given.get("objective"), "objective", OBJECTIVE_MOST, required=True)
    metric = given.get("metric")
    if metric not in METRICS:
        raise PlanError(f"metric: one of {', '.join(METRICS)}.")
    target = given.get("target")
    if target is not None:
        target = _ranged(target, "target", 1, TARGET_MOST)
    networks = given.get("networks")
    if not isinstance(networks, list) or not networks or not all(one in NETWORKS for one in networks):
        raise PlanError(f"networks: choose one or more of {', '.join(NETWORKS)}.")
    listed = given.get("lanes")
    if not isinstance(listed, list) or not 1 <= len(listed) <= LANES_MOST:
        raise PlanError(f"lanes: give 1 to {LANES_MOST} kinds of video.")
    lanes = [lane_of(one) for one in listed]
    if len({lane["name"].casefold() for lane in lanes}) != len(lanes):
        raise PlanError("lanes: give each lane a name of its own.")
    mode = given.get("mode") or ASK
    if mode not in (ASK, AUTO):
        raise PlanError(f"mode: {ASK} or {AUTO}.")
    paused = given.get("paused", False)
    if not isinstance(paused, bool):
        raise PlanError("paused: true or false.")
    return {
        "objective": objective,
        "metric": metric,
        "target": target,
        "networks": list(dict.fromkeys(networks)),
        "lanes": lanes,
        "posts_per_week": _ranged(given.get("posts_per_week"), "posts_per_week", 1, POSTS_A_WEEK_MOST, integral=True),
        "credits_per_week": _ranged(given.get("credits_per_week"), "credits_per_week", 0, CREDITS_MOST),
        "mode": mode,
        "paused": paused,
        "notes": _text(given.get("notes"), "notes", NOTES_MOST),
    }


def label_of(given: Mapping[str, Any]) -> dict[str, Any]:
    """A post's label: the fields of `lane`, `hook`, and `theory` (kept as `theory_id`) that are given.

    Raises:
        PlanError: A field too long, or a theory that is no id.
    """
    found: dict[str, Any] = {}
    if given.get("lane") is not None:
        found["lane"] = _text(given["lane"], "lane", LANE_MOST)
    if given.get("hook") is not None:
        found["hook"] = _text(given["hook"], "hook", HOOK_MOST)
    if given.get("theory") is not None:
        theory = given["theory"]
        if theory != "" and not (isinstance(theory, str) and ID.fullmatch(theory)):
            raise PlanError("theory: give a theory's id.")
        found["theory_id"] = theory or None
    return found


def theory_of(given: Mapping[str, Any]) -> dict[str, Any]:
    """A theory as the database keeps it, from `claim`, `because`, `post_ids`, `second`, and `test`.

    Raises:
        PlanError: A claim or a test missing, a field too long, more than `THEORY_POSTS_MOST` posts, or a second out of range.
    """
    posts = given.get("post_ids") or []
    if not isinstance(posts, list) or len(posts) > THEORY_POSTS_MOST or not all(isinstance(one, str) and ID.fullmatch(one) for one in posts):
        raise PlanError(f"post_ids: give up to {THEORY_POSTS_MOST} posts by their ids.")
    second = given.get("second")
    if second is not None:
        second = _ranged(second, "second", 0, SECOND_MOST, integral=True)
    return {
        "claim": _text(given.get("claim"), "claim", CLAIM_MOST, required=True),
        "because": _text(given.get("because"), "because", BECAUSE_MOST),
        "post_ids": list(dict.fromkeys(posts)),
        "second": second,
        "test": _text(given.get("test"), "test", TEST_MOST, required=True),
    }


def plan_view(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """A plan's row as the overview gives it."""
    if row is None:
        return None
    return {
        "objective": row["objective"], "metric": row["metric"],
        "target": None if row.get("target") is None else float(row["target"]),
        "networks": list(row["networks"]), "lanes": list(row["lanes"]), "posts_per_week": row["posts_per_week"],
        "credits_per_week": float(row["credits_per_week"]), "mode": row["mode"], "paused": bool(row["paused"]),
        "notes": row.get("notes") or "", "created_at": row["created_at"], "updated_at": row["updated_at"],
    }


class Judged:
    """The posts that did not fail, each with its latest and judging readings and its ratio on the plan's metric."""

    def __init__(self, posts: Sequence[Mapping[str, Any]], readings: Iterable[Mapping[str, Any]], metric: str | None) -> None:
        by_post: dict[str, list[Mapping[str, Any]]] = {}
        for reading in readings:
            by_post.setdefault(reading["post_id"], []).append(reading)
        self.posts = [post for post in posts if post["status"] != "failed"]
        self.metric = metric
        self.latest = {
            post: max(found, key=lambda one: moment(one["at"]) or datetime.min.replace(tzinfo=timezone.utc))
            for post, found in by_post.items()
        }
        self.judging = {
            post["id"]: found for post in self.posts
            if (found := judged_reading(by_post.get(post["id"], []), post["posted_at"])) is not None
        }
        self.ratios = self.ratios_of(self.judging)

    def value(self, reading: Mapping[str, Any] | None) -> float | None:
        """A reading's figure of the plan's metric."""
        return number((reading or {}).get("metrics", {}).get(self.metric)) if self.metric else None

    def ratios_of(self, judging: Mapping[str, Mapping[str, Any]]) -> dict[str, float | None]:
        """The ratios of the posts judged by these readings (`ratios`)."""
        return ratios((post["id"], post["network"], self.value(judging[post["id"]])) for post in self.posts if post["id"] in judging)

    def lane_ratios(self, names: Sequence[str], found: Mapping[str, float | None]) -> dict[str, list[float]]:
        """Each named lane's posts' ratios."""
        return {
            name: [ratio for post in self.posts if post.get("lane") == name and (ratio := found.get(post["id"])) is not None]
            for name in names
        }

    def verdict_of(self, theory: Mapping[str, Any]) -> tuple[str, int, int, float | None]:
        """A theory's status, how many judged posts carry it and do not, and the ratio of their medians.

        A dropped theory stays dropped whatever its posts did.
        """
        carrying = [r for post in self.posts if post.get("theory_id") == theory["id"] and (r := self.ratios.get(post["id"])) is not None]
        others = [r for post in self.posts if post.get("theory_id") != theory["id"] and (r := self.ratios.get(post["id"])) is not None]
        status, ratio = verdict(carrying, others)
        if theory["status"] == "dropped":
            status = "dropped"
        return status, len(carrying), len(others), ratio


def _rounded(value: float | None, places: int = 4) -> float | None:
    """A figure to a few places, for the page."""
    return None if value is None else round(value, places)


def post_view(post: Mapping[str, Any], judged: Judged) -> dict[str, Any]:
    """A kept post as the overview gives it, with what its latest reading said of it."""
    reading = judged.latest.get(post["id"]) or {}
    curve = reading.get("curve") or []
    opening, drop = drop_of(curve)
    metrics = reading.get("metrics") or {}
    return {
        "id": post["id"], "network": post["network"], "url": post.get("url"), "posted_at": post["posted_at"],
        "title": post.get("title") or "", "caption": post.get("caption") or "", "asset_id": post.get("asset_id"),
        "tag": post.get("tag"), "seconds": None if post.get("seconds") is None else float(post["seconds"]),
        "lane": post.get("lane") or "", "hook": post.get("hook") or "", "theory_id": post.get("theory_id"),
        "status": post["status"], "read_at": reading.get("at"), "judged": post["id"] in judged.judging,
        "ratio": _rounded(judged.ratios.get(post["id"])),
        "metrics": {key: metrics.get(key) for key in METRIC_KEYS}, "curve": curve, "opening": opening, "drop": drop,
        "sources": reading.get("sources") or [],
    }


def overview(
    *, plan: Mapping[str, Any] | None, posts: Sequence[Mapping[str, Any]], readings: Sequence[Mapping[str, Any]],
    theories: Sequence[Mapping[str, Any]], runs: Sequence[Mapping[str, Any]], connected: Sequence[str], auto_open: bool,
    week_credits: float, now: datetime,
) -> dict[str, Any]:
    """The answer of `GET /v1/projects/{id}/growth` (STUDIO.md, Growth).

    `posts`, `theories`, and `runs` come newest first; `posts` are all that are
    judged among, of which the newest `POSTS_SHOWN` are listed. `plan` is
    `plan_view`'s, and `week_credits` what this week's runs have charged.
    A lane's `share_before` is its share as the judged posts stood when this
    week began, and `None` where none was judged then.
    """
    metric = plan["metric"] if plan else None
    judged = Judged(posts, readings, metric)
    today = now.astimezone(timezone.utc).date()
    since, until = week_of(today)
    week_start = datetime.combine(since, datetime.min.time(), timezone.utc)

    def posted_on(post: Mapping[str, Any]) -> date | None:
        at = moment(post["posted_at"])
        return None if at is None else at.astimezone(timezone.utc).date()

    start = today - timedelta(days=PROGRESS_DAYS - 1)
    earlier = start - timedelta(days=PROGRESS_DAYS)
    window = [post for post in judged.posts if (on := posted_on(post)) and start <= on <= today]
    before = [post for post in judged.posts if (on := posted_on(post)) and earlier <= on < start]
    values = [value for post in window if (value := judged.value(judged.latest.get(post["id"]))) is not None]

    def typical(listed: Sequence[Mapping[str, Any]]) -> float | None:
        found = [value for post in listed if (value := judged.value(judged.judging.get(post["id"]))) is not None]
        return median(found) if found else None

    names = [lane["name"] for lane in plan["lanes"]] if plan else []
    by_lane = judged.lane_ratios(names, judged.ratios)
    now_shares = shares(by_lane)
    then = {
        post: reading for post, reading in judged.judging.items()
        if (at := moment(reading["at"])) is not None and at < week_start
    }
    then_lanes = judged.lane_ratios(names, judged.ratios_of(then))
    then_shares = shares(then_lanes) if any(then_lanes.values()) else {}
    lanes = [
        {
            "name": lane["name"], "note": lane.get("note", ""),
            "posts": sum(post.get("lane") == lane["name"] for post in judged.posts),
            "judged": sum(post.get("lane") == lane["name"] and post["id"] in judged.judging for post in judged.posts),
            "ratio": _rounded(median(by_lane[lane["name"]])) if by_lane[lane["name"]] else None,
            "share": _rounded(now_shares[lane["name"]]),
            "share_before": _rounded(then_shares.get(lane["name"])),
            "enough": sum(post.get("lane") == lane["name"] and post["id"] in judged.judging for post in judged.posts) >= LANE_LEAST,
        }
        for lane in (plan["lanes"] if plan else [])
    ]
    listed_theories = []
    for theory in theories[:THEORIES_SHOWN]:
        status, carrying, others, ratio = judged.verdict_of(theory)
        listed_theories.append({
            "id": theory["id"], "claim": theory["claim"], "because": theory.get("because") or "",
            "post_ids": list(theory.get("post_ids") or []), "second": theory.get("second"), "test": theory.get("test") or "",
            "status": status, "with": carrying, "without": others, "ratio": _rounded(ratio),
            "made_at": theory["made_at"], "closed_at": theory.get("closed_at"), "note": theory.get("note") or "",
        })
    return {
        "auto_open": auto_open,
        "connected": list(connected),
        "plan": dict(plan) if plan else None,
        "week": {
            "since": since.isoformat(), "until": until.isoformat(),
            "posts": sum(bool(on := posted_on(post)) and since <= on <= until for post in judged.posts),
            "credits": round(week_credits, 3),
        },
        "progress": {
            "since": start.isoformat(), "until": today.isoformat(), "posts": len(window),
            "read": sum(post["id"] in judged.latest for post in window),
            "value": sum(values) if values else None, "typical": typical(window), "typical_before": typical(before),
        },
        "posts": [post_view(post, judged) for post in posts[:POSTS_SHOWN]],
        "lanes": lanes,
        "theories": listed_theories,
        "runs": [
            {"id": run["id"], "at": run["at"], "turn_id": run.get("turn_id"), "status": run["status"],
             "credits": float(run.get("credits") or 0), "summary": run.get("summary") or ""}
            for run in runs[:RUNS_SHOWN]
        ],
    }
