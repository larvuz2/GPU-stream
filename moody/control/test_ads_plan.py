# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The ads plan's bounds, a reading's check against what a platform answered, and the overview's arithmetic (`ads_plan.py`)."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from ads_plan import (
    ANSWERS_MOST,
    METRIC_LABELS,
    METRICS,
    AdsError,
    Answer,
    Answers,
    chosen,
    decision_view,
    metrics,
    numbers_in,
    overview,
    period_of,
    plan_card,
    plan_line,
    plan_of,
    previous_span,
    reading_of,
    reason_of,
)

GIVEN = {"objective": "Sell the spring line", "budget": 1500, "currency": "usd", "period": "month", "kpis": ["cost_per_result", "spend"]}
PLAN = {**plan_of(GIVEN), "created_at": "2027-01-01T00:00:00Z", "updated_at": "2027-01-01T00:00:00Z"}
TODAY = date(2027, 1, 20)


@pytest.mark.parametrize(("field", "value", "said"), [
    ("objective", "  ", "objective: say what the ads are for, in the person's words."),
    ("objective", 7, "objective: give it as text."),
    ("objective", "x" * 1001, "objective: keep it to 1,000 characters."),
    ("budget", 0, "budget: give a number greater than 0 and at most 1,000,000,000."),
    ("budget", True, "budget: give a number greater than 0 and at most 1,000,000,000."),
    ("budget", "1500", "budget: give a number greater than 0 and at most 1,000,000,000."),
    ("budget", float("nan"), "budget: give a number greater than 0 and at most 1,000,000,000."),
    ("budget", float("inf"), "budget: give a number greater than 0 and at most 1,000,000,000."),
    ("currency", "dollars", "currency: give its three-letter code, such as USD."),
    ("currency", None, "currency: give its three-letter code, such as USD."),
    ("period", "day", "period: the budget is for each week or each month."),
    ("kpis", [], "kpis: give one to 4 different metrics"),
    ("kpis", ["spend", "spend"], "kpis: give one to 4 different metrics"),
    ("kpis", ["reach"], "kpis: give one to 4 different metrics"),
    ("kpis", ["spend", "results", "clicks", "ctr", "cpc"], "kpis: give one to 4 different metrics"),
    ("kpis", [["spend"]], "kpis: give one to 4 different metrics"),
    ("notes", "x" * 2001, "notes: keep it to 2,000 characters."),
    ("notes", ["none"], "notes: give it as text."),
])
def test_a_plan_field_out_of_its_range_is_refused_in_a_sentence_that_names_it(field, value, said):
    with pytest.raises(AdsError) as refused:
        plan_of({**GIVEN, field: value})
    assert str(refused.value).startswith(said)


@pytest.mark.parametrize(("field", "value", "agent", "person"), [
    ("objective", "", "objective: say what the ads are for, in the person's words.", "objective: say what your ads are for."),
    ("kpis", [], "kpis: give one to 4 different metrics, the deciding one first, of spend, results, cost_per_result, roas, clicks, ctr, cpc, "
     "impressions, cpm.", "kpis: pick one to 4 different ones, the one that decides first, of Spend, Results, Cost per result, Return on ad "
     "spend, Clicks, Click-through rate, Cost per click, Impressions, Cost per 1,000 views."),
    ("budget", 0, "budget: give a number greater than 0 and at most 1,000,000,000.", "budget: give a number greater than 0 and at most 1,000,000,000."),
])
def test_a_refused_field_is_told_the_agent_and_the_person_each_in_their_own_words(field, value, agent, person):
    with pytest.raises(AdsError) as refused:
        plan_of({**GIVEN, field: value})
    assert (str(refused.value), refused.value.person) == (agent, person)


def test_the_person_is_told_the_metrics_by_the_names_the_page_has():
    page = (Path(__file__).parent.parent / "web/src/studio/ads/figures.ts").read_text()
    names = page.split("export const METRIC_NAMES", 1)[1].split("{", 1)[1].split("};", 1)[0]
    assert dict(re.findall(r"(\w+): '([^']+)'", names)) == METRIC_LABELS and list(METRIC_LABELS) == list(METRICS)


def test_a_plan_at_its_bounds_is_kept_with_its_currency_in_capitals_and_no_field_of_another_name():
    widest = {"objective": "x" * 1000, "budget": 1_000_000_000, "currency": " eur ", "period": "week",
              "kpis": ["roas", "ctr", "cpc", "cpm"], "notes": "n" * 2000, "strategy": "none"}
    assert plan_of(widest) == {**{key: value for key, value in widest.items() if key != "strategy"}, "currency": "EUR"}
    assert plan_of(GIVEN)["notes"] == ""


def test_the_card_and_the_state_line_say_the_plan_in_plain_words():
    card = plan_card({**PLAN, "notes": "No discounts."})
    assert card == (
        "Sets this project's ads plan. Objective: Sell the spring line. Budget: 1,500 USD each month. Judged by: cost per result, "
        "then spend. Notes: No discounts. This changes nothing on the ad platforms and spends nothing; every change there still asks you."
    )
    assert plan_line(PLAN, None) == "Ads plan: Sell the spring line | 1,500 USD each month | judged by cost per result | figures never read"
    long = plan_line({**PLAN, "objective": "sell\n" * 100}, "2027-01-20T09:30:11Z")
    assert "\n" not in long and len(long) < 260 and long.endswith("last read 2027-01-20T09:30Z")


def test_a_change_needs_a_reason_of_one_sentence():
    assert reason_of(" It costs\n more. ") == "It costs more."
    for missing in (None, "  ", 4):
        with pytest.raises(AdsError, match="give `reason`"):
            reason_of(missing)
    with pytest.raises(AdsError, match="at most 300"):
        reason_of("x" * 301)


def test_a_period_is_the_calendar_week_from_monday_or_the_month_and_the_span_before_has_as_many_days():
    assert period_of("week", date(2027, 1, 3)) == (date(2026, 12, 28), date(2027, 1, 3)), "a Sunday ends its week"
    assert period_of("month", date(2028, 2, 10)) == (date(2028, 2, 1), date(2028, 2, 29))
    assert previous_span(date(2027, 1, 1), date(2027, 1, 19)) == (date(2026, 12, 13), date(2026, 12, 31))
    assert previous_span(date(2027, 1, 1), date(2027, 1, 1)) == (date(2026, 12, 31), date(2026, 12, 31))


# A reading

ANSWER = {"data": [
    {"campaign_id": "555001", "spend": "412.50", "impressions": 15000, "clicks": "1,380", "date_start": "2027-01-01",
     "actions": [{"action_type": "purchase", "value": "38"}], "cost_micros": "412500000"},
]}


def answers(text: str, account: str = "act_1", arguments: str = "{}") -> Answers:
    kept = Answers()
    assert kept.add(Answer("meta", account, arguments, text)) == "r1"
    return kept


def record(kept: Answers, currency: str = "EUR", campaign: dict[str, Any] | None = None, **changes: Any) -> dict[str, Any]:
    reading = {
        "account": "act_1", "reads": ["r1"], "since": "2027-01-01", "until": "2027-01-19",
        "campaigns": [{"campaign": "555001", "name": "Spring", "status": "active", **(campaign or {})}], **changes,
    }
    return reading_of(reading, "meta", kept, "act_1", currency, TODAY)


def digits(number: str, unit: int = 1) -> dict[str, Any]:
    return {"digits": number, "unit": unit}


@pytest.mark.parametrize("text", [json.dumps(ANSWER), json.dumps(ANSWER, indent=2), json.dumps(ANSWER)[:-2] + "… (cut)"])
def test_a_figure_the_platform_answered_is_kept_in_whole_units_whether_the_answer_is_json_or_cut(text):
    kept = record(answers(text), campaign={
        "spend": digits("412500000", 1_000_000), "impressions": digits("15000"), "clicks": digits("1,380"), "results": digits("38"),
        "result_name": "purchases",
    })
    assert kept == {
        "platform": "meta", "account": "act_1", "currency": "EUR", "since": "2027-01-01", "until": "2027-01-19",
        "campaigns": [{"campaign": "555001", "name": "Spring", "status": "active", "spend": 412.5, "result_value": None,
                       "impressions": 15000, "clicks": 1380, "results": 38, "result_name": "purchases"}],
    }


@pytest.mark.parametrize(("figure", "given", "said"), [
    ("results", digits("39"), "results of 555001: 39 is not a number in the answer of r1"),
    ("results", digits("380"), "380 is not a number in the answer"),
    ("clicks", digits("138"), "138 is not a number in the answer"),
    ("clicks", digits("2027"), "2027 is not a number in the answer"),
    ("spend", digits("412"), "412 is not a number in the answer"),
    ("spend", digits("412500000"), "in micros, so its unit is 1000000"),
    ("spend", digits("412.50", 100), "has a decimal point, so it is in whole units"),
    ("clicks", digits("15000", 100), "it is a count, so its unit is 1"),
    ("spend", digits("412.50", 10), "give `digits`"),
    ("spend", {"digits": 412.5, "unit": 1}, "give `digits`"),
    ("spend", 412.5, "give `digits`"),
])
def test_a_figure_the_answer_does_not_hold_as_a_number_of_its_own_is_refused_by_name(figure, given, said):
    for text in (json.dumps(ANSWER), json.dumps(ANSWER) + " " * 3 + "cut"):
        with pytest.raises(AdsError) as refused:
            record(answers(text), campaign={figure: given})
        assert said in str(refused.value) and f"{figure} of 555001" in str(refused.value)


def test_a_number_is_whole_in_a_text_too_never_part_of_an_id_a_date_a_time_or_a_longer_number():
    found = numbers_in("act_38 on 2027-01-05 at 10:42, spend: 1,234.50 EUR; ctr 2.1%, 7,abc,9 and v3.2.1. Clicks=64. cost_micros:5000000")
    assert found == {"1,234.50": {"spend"}, "7": {""}, "9": {""}, "64": {"Clicks"}, "5000000": {"cost_micros"}}
    assert set(numbers_in("[1,234,38]")) == {"1", "234", "38"}, "a list's commas separate"
    assert set(numbers_in('{"a": "-3", "b": 1.50, "c": true}')) == {"-3", "1.50"}, "as the answer spells it"


def test_a_reading_cites_reads_of_this_turn_platform_and_account_and_names_campaigns_they_hold():
    kept = answers(json.dumps(ANSWER))
    for changes, said in (
        ({"reads": ["r2"]}, "reads: r2 is no read"), ({"reads": []}, "reads: name the platform reads"),
        ({"campaigns": None}, "campaigns: give one entry"), ({"campaigns": [{}] * 201}, "campaigns: give one entry"), ({"since": "January"}, "since: give the day"),
        ({"until": "2026-12-31"}, "until: it is the last day read"), ({"until": "2027-02-19"}, "not in the future"),
        ({"campaign": {"campaign": "555"}}, "campaign: 555 is in none of the reads"),
        ({"campaign": {"status": "live"}}, "status: 555001's is one of active, paused, ended, other"),
        ({"campaigns": [{"campaign": "555001", "status": "active"}] * 2}, "555001 is there twice"),
    ):
        with pytest.raises(AdsError, match=said):
            record(kept, **changes)
    with pytest.raises(AdsError, match="r1 is no read of this platform"):
        reading_of({"reads": ["r1"]}, "google", kept, "1", "USD", TODAY)
    with pytest.raises(AdsError, match="r1 read another account than act_1"):
        record(answers(json.dumps(ANSWER), account="act_2"))
    asked = answers('{"spend": "3.10"}', arguments='{"object_id": "555001"}')
    assert record(asked, campaign={"spend": digits("3.10")})["campaigns"][0]["spend"] == 3.1, "a read of the one campaign names it in what it asked"


def test_an_account_with_no_campaigns_is_a_reading_only_from_a_read_of_that_account():
    nothing = '{"data": []}'
    assert record(answers(nothing), campaigns=[]) == {
        "platform": "meta", "account": "act_1", "currency": "EUR", "since": "2027-01-01", "until": "2027-01-19", "campaigns": [],
    }
    with pytest.raises(AdsError, match="r1 named no account, so it does not show that act_1 has no campaigns"):
        record(answers(nothing, account=""), campaigns=[])
    with pytest.raises(AdsError, match="r1 read another account than act_1"):
        record(answers(nothing, account="act_2"), campaigns=[])
    with pytest.raises(AdsError, match="reads: r1 is no read"):
        record(Answers(), campaigns=[])


def test_an_account_of_unknown_currency_takes_the_one_an_answer_says():
    kept = answers(json.dumps({**ANSWER, "account_currency": "MXN"}))
    given = {"reads": ["r1"], "since": "2027-01-01", "until": "2027-01-19", "currency": "MXN",
             "campaigns": [{"campaign": "555001", "status": "active"}]}
    assert reading_of(given, "meta", kept, "act_1", "", TODAY)["currency"] == "MXN"
    with pytest.raises(AdsError, match="currency: Moody does not know"):
        reading_of({**given, "currency": "USD"}, "meta", kept, "act_1", "", TODAY)
    assert reading_of({**given, "currency": "USD"}, "meta", kept, "act_1", "EUR", TODAY)["currency"] == "EUR", "the account's own is not the model's to say"


def test_only_the_latest_answers_of_a_turn_are_kept():
    kept = Answers()
    for turn in range(ANSWERS_MOST + 3):
        kept.add(Answer("meta", "", "", str(turn)))
    assert list(kept.of("meta")) == [f"r{at}" for at in range(4, ANSWERS_MOST + 4)] and kept.of("google") == {}


# The overview


def row(campaign: str = "c1", status: str = "active", **figures: Any) -> dict[str, Any]:
    empty = dict.fromkeys(("spend", "result_value", "impressions", "clicks", "results"))
    return {"campaign": campaign, "name": campaign.upper(), "status": status, "result_name": "", **empty, **figures}


def reading(since: str, until: str, *rows: dict[str, Any], account: str = "act_1", currency: str = "USD", at: str = "2027-01-20T09:00:00+00:00") -> dict[str, Any]:
    return {"id": f"{account}-{since}-{until}-{at}", "platform": "meta", "account": account, "currency": currency, "since": since,
            "until": until, "read_at": at, "campaigns": list(rows)}


CONNECTED = [{"platform": "meta", "external_id": account, "name": account.upper()} for account in ("act_1", "act_2")]


def shown(plan: dict[str, Any] | None, *readings: dict[str, Any]) -> dict[str, Any]:
    return overview(plan, *chosen(plan, list(readings), TODAY), [], False, TODAY, CONNECTED)


def test_metrics_are_worked_out_of_the_sums_and_null_where_nothing_is_known_or_there_is_nothing_to_divide_by():
    both = metrics([row(spend=300, results=10, result_value=900, clicks=60, impressions=10_000), row(spend=100.1, clicks=20, impressions=10_000)])
    assert both == {"spend": 400.1, "results": 10, "cost_per_result": 40.01, "roas": 2.2494, "clicks": 80, "ctr": 0.004,
                    "cpc": 5.0012, "impressions": 20000, "cpm": 20.005}
    assert metrics([row(spend=0, results=0, clicks=0, impressions=0)]) == {
        "spend": 0, "results": 0, "cost_per_result": None, "roas": None, "clicks": 0, "ctr": None, "cpc": None, "impressions": 0, "cpm": None,
    }
    assert set(metrics([row()]).values()) == {None}
    assert metrics([row(spend=0.1), row(spend=0.2)])["spend"] == 0.3, "money is summed exactly"


def test_the_overview_shows_the_periods_latest_reading_against_the_span_before():
    page = shown(
        PLAN,
        reading("2027-01-01", "2027-01-19", row(spend=300, results=10), row("c2", "paused", spend=75), row("c3", "other")),
        reading("2027-01-01", "2027-01-18", row(spend=999)),
        reading("2027-01-01", "2027-01-19", row(spend=1), at="2027-01-19T23:00:00+00:00"),
        reading("2026-12-13", "2026-12-31", row(spend=200, results=5)),
        reading("2026-12-01", "2026-12-31", row(spend=5000)),
    )
    assert page["period"] == {"since": "2027-01-01", "until": "2027-01-31", "budget": 1500, "currency": "USD", "spent": 375, "share": 0.25}
    assert (page["totals"]["spend"], page["totals"]["cost_per_result"]) == (375, 37.5)
    assert (page["previous"]["spend"], page["previous"]["cost_per_result"]) == (200, 40)
    assert page["counts"] == {"active": 1, "paused": 1, "ended": 0} and page["mixed_currencies"] is False
    assert page["read_at"] == "2027-01-20T09:00:00Z" and page["reading"] == {"since": "2027-01-01", "until": "2027-01-19"}
    assert [one["campaign"] for one in page["campaigns"]] == ["c1", "c2", "c3"]
    assert page["campaigns"][0] == {"platform": "meta", "account": "act_1", "campaign": "c1", "name": "C1", "status": "active", "spend": 300,
                                    "results": 10, "cost_per_result": 30, "clicks": None, "ctr": None, "impressions": None,
                                    "result_name": None, "currency": "USD"}


def test_a_period_no_account_was_read_in_shows_the_newest_reading_and_no_spend_of_the_period():
    page = shown(PLAN, reading("2026-12-01", "2026-12-31", row(spend=90)), reading("2026-11-01", "2026-11-30", row(spend=10)))
    assert page["totals"]["spend"] == 90 and page["previous"] is None
    assert page["period"]["spent"] is None and page["period"]["share"] is None
    assert page["reading"] == {"since": "2026-12-01", "until": "2026-12-31"}, "whose figures they are is said"
    empty = shown(PLAN)
    assert (empty["reading"], empty["period"]["share"]) == (None, None)
    assert (empty["read_at"], empty["totals"], empty["previous"], empty["campaigns"], empty["period"]["spent"]) == (None, None, None, [], None)
    assert shown(None)["period"] is None and shown(None, reading("2026-12-01", "2026-12-31", row(spend=90)))["totals"]["spend"] == 90


def test_a_reading_with_no_campaigns_says_nothing_was_spent_and_adds_nothing_to_another():
    none = shown(PLAN, reading("2027-01-01", "2027-01-19"))
    assert none["totals"] == {"spend": 0, "results": 0, "clicks": 0, "impressions": 0, "cost_per_result": None, "roas": None, "ctr": None,
                              "cpc": None, "cpm": None}
    assert (none["period"]["spent"], none["period"]["share"], none["counts"]) == (0, 0, {"active": 0, "paused": 0, "ended": 0})
    beside = shown(PLAN, reading("2027-01-01", "2027-01-19"), reading("2027-01-01", "2027-01-19", row(spend=5), account="act_2"))
    assert beside["totals"]["spend"] == 5 and beside["totals"]["results"] is None, "a figure a campaign lacks is still not known"
    earlier = shown(PLAN, reading("2026-12-01", "2026-12-31"))
    assert earlier["period"]["spent"] is None and earlier["totals"]["spend"] == 0, "the period itself was not read"
    pesos = shown(PLAN, reading("2027-01-01", "2027-01-19", currency="MXN"))
    assert pesos["totals"] is None and pesos["period"]["spent"] is None


def test_a_connected_account_with_no_reading_among_those_shown_is_named():
    first, second = ({"platform": "meta", "account": account, "name": account.upper()} for account in ("act_1", "act_2"))
    assert shown(PLAN)["unread_accounts"] == [first, second]
    now, before = reading("2027-01-01", "2027-01-19", row(spend=1)), reading("2026-12-01", "2026-12-31", row(spend=2), account="act_2")
    assert shown(PLAN, now, before)["unread_accounts"] == [second], "its reading of another span is not among those shown"
    assert shown(PLAN, now, reading("2027-01-01", "2027-01-19", account="act_2"))["unread_accounts"] == []
    assert shown(PLAN, now, reading("2027-01-01", "2027-01-19", account="act_2", currency="MXN"))["unread_accounts"] == [], "read, and only not summed"


def test_accounts_read_through_different_days_of_the_period_show_the_span_they_cover_together():
    page = shown(PLAN, reading("2027-01-01", "2027-01-19", row(spend=1)), reading("2027-01-01", "2027-01-17", row(spend=2), account="act_2"))
    assert page["reading"] == {"since": "2027-01-01", "until": "2027-01-19"} and page["totals"]["spend"] == 3


def test_the_span_before_is_compared_only_where_every_account_counted_has_it():
    now = [reading("2027-01-01", "2027-01-19", row(spend=1), account=account) for account in ("act_1", "act_2")]
    before = [reading("2026-12-13", "2026-12-31", row(spend=2), account=account) for account in ("act_1", "act_2")]
    assert shown(PLAN, *now, before[0])["previous"] is None
    assert shown(PLAN, *now, *before)["previous"]["spend"] == 4 and shown(PLAN, *now, *before)["totals"]["spend"] == 2


def test_sums_never_cross_currencies():
    dollars, euros = reading("2027-01-01", "2027-01-19", row(spend=10)), reading("2027-01-01", "2027-01-19", row(spend=70), account="act_2", currency="EUR")
    page = shown(PLAN, dollars, euros)
    assert page["mixed_currencies"] is True and page["totals"]["spend"] == page["period"]["spent"] == 10
    assert [(one["currency"], one["spend"]) for one in page["campaigns"]] == [("EUR", 70), ("USD", 10)]
    without = shown(None, dollars, euros)
    assert without["mixed_currencies"] is True and without["totals"] is None and len(without["campaigns"]) == 2
    other = shown(PLAN, euros)
    assert other["mixed_currencies"] is True and other["totals"] is None and other["period"]["spent"] is None


def test_a_decision_is_shown_without_the_projects_id_and_its_time_in_utc():
    kept = {"id": "d", "platform": "meta", "account": "", "tool": "t", "summary": "s", "change": "t on Shop", "detail": "", "decided_by": "person",
            "outcome": "done", "error": "", "agent": "ads"}
    assert decision_view({**kept, "project_id": "p", "at": "2027-01-20T10:00:00.123456+01:00"}) == {**kept, "at": "2027-01-20T09:00:00.123456Z"}
