# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The offer rules: versions, quotes, reference prices, the banner, examples, the cost-study adapter, and admin bounds."""

from __future__ import annotations

import copy
import json
import logging
import math
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

import offers
from offers import OfferBook, OfferRefused, Promotion, Version

NOW = datetime(2026, 12, 20, 18, 4, 11, tzinfo=timezone.utc)
CATALOG_PLANS = [
    {"id": "lite", "name": "Lite", "usd": 20, "week_credits": 462, "blurb": "A real project or two each month."},
    {"id": "plus", "name": "Plus", "usd": 100, "week_credits": 2423, "blurb": "Steady work across your projects.", "featured": True},
    {"id": "ultra", "name": "Ultra", "usd": 200, "week_credits": 5077, "blurb": "Daily production, for a studio."},
]
CATALOG = SimpleNamespace(data={"plans": CATALOG_PLANS}, credit_usd=0.01)
MARGINS = {"agent": 20.0, "images": 40.0, "videos": 15.0}
STUDY = {
    "checked": "2026-12-14",
    "price_api": "https://api.fal.ai/v1/models/pricing",
    "models": [
        {"id": "fal-ai/nano-banana-3", "name": "Nano Banana 3", "item": "images", "unit": "images", "unit_price": 0.039,
         "job": "one 1024x1024 image", "job_units": 1, "job_usd": 0.039},
        {"id": "fal-ai/seedance-2/pro", "name": "Seedance 2 Pro", "item": "videos", "unit": "units", "unit_price": 0.0001,
         "job": "5 s 720p clip with sound", "job_units": None, "job_usd": 0.6},
        {"id": "fal-ai/kling/v3", "name": "Kling 3", "item": "videos", "unit": "seconds", "unit_price": 0.1,
         "job": "a clip", "job_units": 10, "job_usd": 1.0},
        {"id": "fal-ai/mystery-video", "name": "Mystery", "item": "videos", "unit": "units", "job": "a clip", "job_units": None,
         "job_usd": 0.5},
        {"id": "fal-ai/voice", "name": "Voice", "item": "sound", "unit": "1000 characters", "job": "a line", "job_usd": 0.02},
    ],
}


def seed_book() -> OfferBook:
    """The catalog's plans at version 1, as an empty plans table reads."""
    plans, versions = offers.seed_plans(CATALOG)
    return OfferBook(plans, versions, seeded=True)


def version(plan_id: str, number: int, monthly: int, week_credits: int, effective: datetime, annual: int | None = None) -> Version:
    """A version of a plan, on the lookup keys its number gives it."""
    return Version(
        plan_id, number, monthly, annual, week_credits, effective, offers.lookup_key(plan_id, number, "month", monthly),
        offers.lookup_key(plan_id, number, "year", monthly),
    )


def promotion(percent: float, intervals: tuple[str, ...], starts: datetime, ends: datetime, **fields: Any) -> Promotion:
    """A promotion on every plan, unless the fields say otherwise."""
    made = {
        "id": str(uuid.uuid4()), "name": "Holiday", "headline": "Holiday sale", "percent_off": percent, "intervals": intervals,
        "months": 3 if "month" in intervals else None, "plan_ids": None, "new_subscribers_only": False, "max_redemptions": None,
        "starts_at": starts, "ends_at": ends, "ended_at": None,
    }
    return Promotion(**{**made, **fields})


def plus_annual_book() -> OfferBook:
    """The seed with Plus's version 2 sold at $100 a month or $600 a year, effective a month ago."""
    book = seed_book()
    book.versions["plus"].append(version("plus", 2, 10000, 2423, NOW - timedelta(days=40), annual=60000))
    return book


def price(item: str, usd: float) -> float:
    """`Sessions.price` at the test margins: what a cost is in credits."""
    return round(usd * (1 + MARGINS[item] / 100) / CATALOG.credit_usd, 3)


def study_file(tmp_path: Path, study: Any = None) -> Path:
    """A cost study written where the adapter is pointed."""
    path = tmp_path / "fal_costs.json"
    path.write_text(json.dumps(STUDY if study is None else study))
    return path


class TableStore:
    """The Data API as far as the offers reach it: tables of rows, filters by equality, `is`, `gte`, and `in`."""

    def __init__(self, missing: bool = False) -> None:
        self.missing = missing
        self.tables: dict[str, list[dict[str, Any]]] = {
            table: [] for table in (
                "plans", "plan_versions", "promotions", "promotion_coupons", "promotion_redemptions", "perks", "perk_claims",
                "perk_usage", "plan_grants", "offer_settings", "profiles",
            )
        }

    def refuse(self, table: str) -> None:
        if self.missing and table != "profiles":
            raise httpx.HTTPStatusError(
                "missing", request=httpx.Request("GET", f"/rest/v1/{table}"),
                response=httpx.Response(404, json={"code": "PGRST205", "message": f"Could not find the table 'public.{table}'"}),
            )

    def selected(self, table: str, query: dict[str, str]) -> list[dict[str, Any]]:
        self.refuse(table)
        rows = self.tables[table]
        for column, condition in query.items():
            if column in ("order", "select", "limit", "offset"):
                continue
            operator, _, value = condition.partition(".")
            if operator == "eq":
                rows = [row for row in rows if str(row.get(column)) == value]
            elif operator == "is":
                rows = [row for row in rows if row.get(column) is None]
            elif operator == "gte":
                rows = [row for row in rows if offers.utc(row[column]) >= offers.utc(value)]
            elif operator == "in":
                rows = [row for row in rows if str(row.get(column)) in value.strip("()").split(",")]
            else:
                raise AssertionError(condition)
        return rows

    def rows(self, table: str, **query: str) -> list[dict[str, Any]]:
        return copy.deepcopy(self.selected(table, query))

    def every(self, table: str, **query: str) -> list[dict[str, Any]]:
        return self.rows(table, **query)

    def count(self, table: str, **query: str) -> int:
        return len(self.selected(table, query))

    def insert(self, table: str, row: dict[str, Any]) -> dict[str, Any]:
        self.refuse(table)
        self.tables[table].append(copy.deepcopy(row))
        return row

    def update(self, table: str, changes: dict[str, Any], **query: str) -> list[dict[str, Any]]:
        found = self.selected(table, query)
        for row in found:
            row.update(changes)
        return copy.deepcopy(found)

    def delete(self, table: str, **query: str) -> None:
        gone = self.selected(table, query)
        self.tables[table] = [row for row in self.tables[table] if row not in gone]

    def upsert(self, table: str, row: dict[str, Any], on_conflict: str) -> dict[str, Any]:
        self.refuse(table)
        self.tables[table] = [one for one in self.tables[table] if one.get(on_conflict) != row[on_conflict]] + [copy.deepcopy(row)]
        return row


# Offers and quotes


def test_the_seed_offers_match_the_catalog_when_the_plans_table_is_empty() -> None:
    book = offers.read_book(TableStore(), CATALOG)
    answer = offers.public_offers(book, NOW, price, [], None)
    assert book.seeded and book.migrated
    assert [(plan["id"], plan["version"], plan["credits_per_week"], plan["prices"]["month"]["list_cents"]) for plan in answer["plans"]] == [
        ("lite", 1, 462, 2000), ("plus", 1, 2423, 10000), ("ultra", 1, 5077, 20000),
    ]
    assert [plan["featured"] for plan in answer["plans"]] == [False, True, False]
    assert all(plan["prices"]["year"] is None for plan in answer["plans"])
    # Today's subscribers resolve through the legacy lookup keys their Prices carry
    assert [book.current(plan_id, NOW).month_lookup_key for plan_id in ("lite", "plus", "ultra")] == [
        "moody-plan-lite-2000-usd-month", "moody-plan-plus-10000-usd-month", "moody-plan-ultra-20000-usd-month",
    ]
    # With nothing sold annually, the toggle defaults to the interval every plan sells
    assert answer["default_interval"] == "month" and answer["banner"] is None
    assert answer["max_saving_percent"] == {"month": 0, "year": 0}


def test_a_missing_offers_table_reads_as_the_catalog_and_refuses_admin_writes_until_migrated() -> None:
    store = TableStore(missing=True)
    book = offers.read_book(store, CATALOG)
    assert not book.migrated and sorted(book.plans) == ["lite", "plus", "ultra"]
    with pytest.raises(OfferRefused) as refused:
        offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 9000, "week_credits": 2077}, NOW)
    assert (refused.value.status, refused.value.message) == (503, "Apply the pricing migration first.")


def test_a_plans_current_version_is_the_newest_effective_one_and_a_scheduled_version_takes_over_at_its_time() -> None:
    book = seed_book()
    later = NOW + timedelta(days=3)
    book.versions["plus"].append(version("plus", 2, 12000, 2885, later))
    assert book.current("plus", NOW).version == 1
    assert book.current("plus", later - timedelta(seconds=1)).version == 1
    assert book.current("plus", later).version == 2
    assert offers.quote(book, "plus", "month", later, None)["list_cents"] == 12000
    assert book.version("plus", 2).month_lookup_key == "moody-plan-plus-v2-month"


def test_an_annual_price_shows_the_real_monthly_price_crossed_out_and_its_months_free() -> None:
    year = offers.quote(plus_annual_book(), "plus", "year", NOW, None)
    assert year == {
        "interval": "year", "list_cents": 60000, "per_month_cents": 5000, "display_per_month_cents": 5000,
        "compare_at": {"cents": 10000, "kind": "monthly_price"}, "saving_percent": 50, "months_free": 6,
        "pay_now_cents": 60000, "promotion": None, "then": None,
    }


def test_the_contracts_example_quote_is_reproduced() -> None:
    book = plus_annual_book()
    sale = promotion(20, ("year",), datetime(2026, 12, 18, tzinfo=timezone.utc), datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
                     new_subscribers_only=True)
    book.promotions.append(sale)
    year = offers.quote(book, "plus", "year", NOW, None)
    assert {key: year[key] for key in ("display_per_month_cents", "saving_percent", "months_free", "pay_now_cents", "then")} == {
        "display_per_month_cents": 4000, "saving_percent": 60, "months_free": 6, "pay_now_cents": 48000,
        "then": {"cents": 60000, "interval": "year", "after": "first_year", "months": None},
    }
    assert year["promotion"] == {
        "id": sale.id, "headline": "Holiday sale", "percent_off": 20, "prices": None, "applies": "first_year", "months": None,
        "reference_cents": 60000, "starts_at": "2026-12-18T00:00:00Z", "ends_at": "2026-12-31T23:59:59Z",
        "new_subscribers_only": True, "eligible": None,
    }


def test_a_promotion_on_monthly_billing_crosses_out_the_regular_price_that_follows_it() -> None:
    book = seed_book()
    # $90 for a week twenty days ago does not lower the crossed-out price: what follows the promotion is $100
    book.versions["plus"] += [
        version("plus", 2, 9000, 10500, NOW - timedelta(days=27)),
        version("plus", 3, 10000, 10500, NOW - timedelta(days=20)),
    ]
    book.promotions.append(promotion(25, ("month",), NOW - timedelta(days=1), NOW + timedelta(days=5)))
    month = offers.quote(book, "plus", "month", NOW, None)
    assert month["promotion"]["reference_cents"] == 10000
    assert month["compare_at"] == {"cents": 10000, "kind": "regular_price"}
    assert month["display_per_month_cents"] == 7500 and month["pay_now_cents"] == 7500
    assert month["saving_percent"] == 25
    assert month["then"] == {"cents": 10000, "interval": "month", "after": "months", "months": 3}


def test_a_raised_price_and_an_introductory_promotion_starting_together_cross_out_the_new_price_from_their_first_moment() -> None:
    book = seed_book()
    starts = NOW + timedelta(hours=1)
    raised = {"lite": (2500, 508), "plus": (12500, 2769), "ultra": (25000, 5769)}
    for plan_id, (cents, credits) in raised.items():
        book.versions[plan_id].append(version(plan_id, 2, cents, credits, starts))
    book.promotions.append(promotion(20, ("month",), starts, starts + timedelta(days=30), plan_ids=None))
    before = offers.public_offers(book, starts - timedelta(seconds=1), price, [], None)
    assert [(plan["version"], plan["prices"]["month"]["display_per_month_cents"], plan["prices"]["month"]["compare_at"]) for plan in before["plans"]] == [
        (1, 2000, None), (1, 10000, None), (1, 20000, None),
    ], "nothing is crossed out before the new price is the price"
    at = offers.public_offers(book, starts, price, [], None)
    assert [
        (plan["version"], plan["prices"]["month"]["display_per_month_cents"], plan["prices"]["month"]["compare_at"], plan["prices"]["month"]["then"]["cents"])
        for plan in at["plans"]
    ] == [
        (2, 2000, {"cents": 2500, "kind": "regular_price"}, 2500), (2, 10000, {"cents": 12500, "kind": "regular_price"}, 12500),
        (2, 20000, {"cents": 25000, "kind": "regular_price"}, 25000),
    ]
    assert at["banner"]["up_to_percent"] == 20


def test_the_banner_and_the_toggle_say_only_savings_some_plan_really_has() -> None:
    book = plus_annual_book()
    book.versions["ultra"].append(version("ultra", 2, 20000, 22000, NOW - timedelta(days=40), annual=144000))
    book.promotions.append(promotion(20, ("year",), NOW - timedelta(days=1), NOW + timedelta(days=5), plan_ids=("plus",)))
    book.settings = {"showcase": [], "default_interval": "year"}
    answer = offers.public_offers(book, NOW, price, [], None)
    savings = {
        interval: max(plan["prices"][interval]["saving_percent"] for plan in answer["plans"] if plan["prices"][interval])
        for interval in ("month", "year")
    }
    assert answer["max_saving_percent"] == savings == {"month": 0, "year": 60}
    assert answer["banner"]["up_to_percent"] == 60 and answer["banner"]["headline"] == "Holiday sale"
    assert answer["default_interval"] == "year"


def test_an_ended_promotion_is_gone_from_the_offers_and_from_checkout_at_its_end_time() -> None:
    book = plus_annual_book()
    ends = NOW + timedelta(hours=2)
    book.promotions.append(promotion(20, ("year",), NOW - timedelta(days=1), ends))
    assert offers.quote(book, "plus", "year", ends - timedelta(seconds=1), None)["promotion"] is not None
    assert offers.quote(book, "plus", "year", ends, None)["promotion"] is None
    assert offers.applied_promotion(book, "plus", "year", ends, True) is None
    # Ended early by the operator, it ends at that moment instead
    book.promotions[0] = promotion(20, ("year",), NOW - timedelta(days=1), ends, ended_at=NOW)
    assert offers.public_offers(book, NOW, price, [], None)["banner"] is None


def test_a_promotion_past_its_redemptions_is_no_longer_offered() -> None:
    book = plus_annual_book()
    sale = promotion(20, ("year",), NOW - timedelta(days=1), NOW + timedelta(days=5), max_redemptions=2)
    book.promotions.append(sale)
    book.redemptions[sale.id] = 1
    assert offers.quote(book, "plus", "year", NOW, None)["promotion"]["id"] == sale.id
    book.redemptions[sale.id] = 2
    assert offers.quote(book, "plus", "year", NOW, None)["promotion"] is None


def test_a_new_subscribers_promotion_is_shown_as_ineligible_to_an_account_that_had_a_plan_and_priced_without_it() -> None:
    book = plus_annual_book()
    book.promotions.append(promotion(20, ("year",), NOW - timedelta(days=1), NOW + timedelta(days=5), new_subscribers_only=True))
    shown = offers.quote(book, "plus", "year", NOW, False)
    assert shown["promotion"]["eligible"] is False
    assert (shown["display_per_month_cents"], shown["pay_now_cents"], shown["then"], shown["saving_percent"]) == (5000, 60000, None, 50)
    assert offers.quote(book, "plus", "year", NOW, True)["promotion"]["eligible"] is True
    assert offers.applied_promotion(book, "plus", "year", NOW, False) is None
    account = {"plan": None, "new_subscriber": False, "perks": []}
    assert offers.public_offers(book, NOW, price, [], account)["banner"] is None


def test_the_examples_count_a_weeks_credits_at_the_current_margin_and_round_down_to_two_figures(tmp_path: Path) -> None:
    book = seed_book()
    book.settings = {"showcase": ["fal-ai/nano-banana-3", "fal-ai/seedance-2/pro"], "default_interval": "year"}
    models = offers.cost_models(study_file(tmp_path))
    plus = offers.public_offers(book, NOW, price, models, None)["plans"][1]
    # 0.039 at 40% is 5.46 credits an image; 0.6 / 5 s at 15% is 13.8 credits a second
    assert plus["examples"] == [
        {"model": "fal-ai/nano-banana-3", "label": "Nano Banana 3", "kind": "image", "unit": "image", "count": 443, "about": 440},
        {"model": "fal-ai/seedance-2/pro", "label": "Seedance 2 Pro", "kind": "video", "unit": "second", "count": 175, "about": 170},
    ]
    assert [offers.two_figures(n) for n in (1923, 271, 88, 100, 0)] == [1900, 270, 88, 100, 0]


def test_offers_answer_without_a_cost_study_with_no_examples(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    book = seed_book()
    book.settings = {"showcase": ["fal-ai/nano-banana-3"], "default_interval": "year"}
    with caplog.at_level(logging.WARNING, logger="offers"):
        models = offers.cost_models(tmp_path / "absent.json")
        offers.cost_models(tmp_path / "absent.json")
    assert models == []
    assert sum("cost study" in record.message for record in caplog.records) == 1
    assert all(plan["examples"] == [] for plan in offers.public_offers(book, NOW, price, models, None)["plans"])


def test_the_cost_study_adapter_reads_images_and_videos_by_their_job_and_leaves_out_what_it_cannot_price(tmp_path: Path) -> None:
    models = {model.id: model for model in offers.cost_models(study_file(tmp_path))}
    assert sorted(models) == ["fal-ai/kling/v3", "fal-ai/nano-banana-3", "fal-ai/seedance-2/pro"]
    assert (models["fal-ai/nano-banana-3"].category, models["fal-ai/nano-banana-3"].unit, models["fal-ai/nano-banana-3"].standard_job_units) == (
        "image", "image", 1.0,
    )
    assert models["fal-ai/seedance-2/pro"].standard_job_units == 5.0 and models["fal-ai/seedance-2/pro"].unit == "second"
    assert models["fal-ai/kling/v3"].standard_job_units == 10.0
    assert models["fal-ai/kling/v3"].endpoints == ("fal-ai/kling/v3",)
    (tmp_path / "bad").mkdir()
    assert offers.cost_models(study_file(tmp_path / "bad", {"models": "nothing"})) == []


def test_the_cost_study_beside_the_catalog_is_read_when_it_is_there() -> None:
    if not offers.COST_STUDY.exists():
        pytest.skip("the cost study has not been written")
    models = offers.cost_models()
    assert models and all(model.category in ("image", "video") and model.standard_job_usd > 0 for model in models)


def test_a_switch_takes_effect_now_only_where_it_costs_more_a_year_on_an_interval_no_shorter() -> None:
    book = plus_annual_book()
    plus = book.current("plus", NOW)
    lite = book.current("lite", NOW)
    ultra = book.current("ultra", NOW)
    assert offers.switch_timing(plus, "month", ultra, "month") == "now"
    assert offers.switch_timing(plus, "month", lite, "month") == "period_end"
    # Plus monthly is $1,200 a year and Plus annual $600: Stripe's long-term comparison schedules it
    assert offers.switch_timing(plus, "month", plus, "year") == "period_end"
    assert offers.switch_timing(plus, "year", ultra, "month") == "period_end"
    assert offers.switch_timing(lite, "month", plus, "year") == "now"


def test_offers_for_an_account_mark_its_plan_and_list_its_perks() -> None:
    book = plus_annual_book()
    answer = offers.public_offers(book, NOW, price, [], {"plan": "plus", "interval": "month", "version": 1, "new_subscriber": False,
                                                         "perks": []})
    plus = answer["plans"][1]
    assert plus["current"] and plus["prices"]["month"]["current"] and plus["prices"]["month"]["switch"] is None
    assert plus["prices"]["year"]["switch"] == "period_end" and not plus["prices"]["year"]["current"]
    assert answer["plans"][2]["prices"]["month"]["switch"] == "now"
    assert answer["account"] == {"plan": "plus", "interval": "month", "version": 1, "new_subscriber": False, "perks": []}


# Fixed-price promotions

# The list prices a fixed-price promotion is measured against, and the price it sets on each plan
LISTED = {"lite": (3000, 462), "plus": (14000, 2423), "ultra": (30000, 5077)}
FIXED = {"lite": 2000, "plus": 10000, "ultra": 20000}


def listed_book() -> OfferBook:
    """The seed with each plan's version 2 at $30, $140, and $300 a month, effective a week ago."""
    book = seed_book()
    for plan_id, (cents, credits) in LISTED.items():
        book.versions[plan_id].append(version(plan_id, 2, cents, credits, NOW - timedelta(days=7)))
    return book


def fixed_sale(**fields: Any) -> Promotion:
    """A fixed-price promotion on every plan for its first three months, running now."""
    return promotion(None, ("month",), NOW - timedelta(days=1), NOW + timedelta(days=5), plan_ids=tuple(FIXED), prices=dict(FIXED),
                     **fields)


def test_a_fixed_price_promotion_shows_each_plans_price_against_its_list_price_with_the_saving_it_really_makes() -> None:
    book = listed_book()
    sale = fixed_sale()
    book.promotions.append(sale)
    answer = offers.public_offers(book, NOW, price, [], None)
    months = {plan["id"]: plan["prices"]["month"] for plan in answer["plans"]}
    assert {plan_id: (one["list_cents"], one["display_per_month_cents"], one["pay_now_cents"], one["compare_at"], one["saving_percent"])
            for plan_id, one in months.items()} == {
        "lite": (3000, 2000, 2000, {"cents": 3000, "kind": "regular_price"}, 33),
        "plus": (14000, 10000, 10000, {"cents": 14000, "kind": "regular_price"}, 28),
        "ultra": (30000, 20000, 20000, {"cents": 30000, "kind": "regular_price"}, 33),
    }
    assert months["plus"]["then"] == {"cents": 14000, "interval": "month", "after": "months", "months": 3}
    assert months["plus"]["promotion"] == {
        "id": sale.id, "headline": "Holiday sale", "percent_off": None, "prices": FIXED, "applies": "first_months", "months": 3,
        "reference_cents": 14000, "starts_at": offers.iso(sale.starts_at), "ends_at": offers.iso(sale.end),
        "new_subscribers_only": False, "eligible": None,
    }
    assert answer["banner"]["up_to_percent"] == 33 and answer["max_saving_percent"]["month"] == 33
    assert all(plan["prices"]["year"] is None for plan in answer["plans"])


def test_a_plan_whose_list_price_falls_to_its_fixed_price_or_under_drops_out_of_the_promotion() -> None:
    book = listed_book()
    sale = fixed_sale()
    book.promotions.append(sale)
    book.versions["plus"].append(version("plus", 3, 10000, 2423, NOW - timedelta(hours=1)))
    book.versions["ultra"].append(version("ultra", 3, 19000, 5077, NOW - timedelta(hours=1)))
    book.versions["lite"].append(version("lite", 3, 3500, 462, NOW - timedelta(hours=1)))
    months = {plan["id"]: plan["prices"]["month"] for plan in offers.public_offers(book, NOW, price, [], None)["plans"]}
    assert (months["plus"]["promotion"], months["plus"]["display_per_month_cents"], months["plus"]["compare_at"]) == (None, 10000, None)
    assert (months["ultra"]["promotion"], months["ultra"]["display_per_month_cents"]) == (None, 19000)
    assert (months["lite"]["display_per_month_cents"], months["lite"]["compare_at"]["cents"]) == (2000, 3500), "the saving follows the list price"
    assert months["lite"]["promotion"]["prices"] == {"lite": 2000}, "the page is shown only the prices that discount a plan"
    assert offers.applied_promotion(book, "plus", "month", NOW, True) is None
    assert offers.applied_promotion(book, "lite", "month", NOW, True) is sale


def test_admin_makes_a_fixed_price_promotion_only_of_whole_cents_below_each_plans_list_price() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    for plan_id, (cents, credits) in LISTED.items():
        offers.create_version(store, CATALOG, book, MARGINS, plan_id, {"monthly_cents": cents, "week_credits": credits}, NOW)
        book = offers.read_book(store, CATALOG)
    body = {
        "name": "Launch", "headline": "Launch prices", "prices": dict(FIXED), "intervals": ["month"], "months": 3,
        "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=30)).isoformat(),
    }
    refusals = {
        "A promotion has percent_off or prices, one of the two.": ({**body, "percent_off": 20}, {**body, "prices": None}),
        "intervals is month alone for a promotion with prices: a fixed price discounts monthly billing.": (
            {**body, "intervals": ["month", "year"]}, {**body, "intervals": ["year"], "months": None},
        ),
        "months, from 1 to 12, is given exactly when month is among the intervals.": ({**body, "months": None},),
        "prices names plans on sale, each with its price a month in cents.": (
            {**body, "prices": {}}, {**body, "prices": {**FIXED, "studio": 1000}}, {**body, "prices": [2000]},
        ),
        "plan_ids, where given with prices, are exactly the plans prices names.": ({**body, "plan_ids": ["lite"]},),
        "prices.lite is a whole number of cents from 300 to 2,999: below its monthly price of 3,000 and at most 90% off it.": (
            {**body, "prices": {**FIXED, "lite": 3000}}, {**body, "prices": {**FIXED, "lite": 299}},
            {**body, "prices": {**FIXED, "lite": 2000.5}}, {**body, "prices": {**FIXED, "lite": "2000"}},
            {**body, "prices": {**FIXED, "lite": True}},
        ),
    }
    for message, bodies in refusals.items():
        for refused_body in bodies:
            with pytest.raises(OfferRefused) as refused:
                offers.create_promotion(store, CATALOG, book, MARGINS, refused_body, NOW)
            assert (refused.value.status, refused.value.message) == (400, message), refused_body
    with pytest.raises(OfferRefused) as refused:
        offers.create_promotion(store, CATALOG, book, MARGINS, {**body, "prices": {**FIXED, "lite": 1500}}, NOW)
    assert refused.value.status == 409 and refused.value.message.startswith("Below cost: lite monthly at $15.00 a month")
    made = offers.create_promotion(store, CATALOG, book, MARGINS, {**body, "plan_ids": ["ultra", "lite", "plus"]}, NOW)
    stored = offers.read_book(store, CATALOG).promotions[0]
    assert (stored.id, stored.percent_off, stored.prices, stored.plan_ids, stored.intervals, stored.months) == (
        made, None, FIXED, ("lite", "plus", "ultra"), ("month",), 3,
    )


def test_a_percent_promotion_is_written_without_the_fixed_price_columns() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    offers.create_promotion(store, CATALOG, book, MARGINS, {
        "name": "Sale", "headline": "Sale", "percent_off": 10, "prices": None, "intervals": ["month"], "months": 2,
        "plan_ids": ["lite"], "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=10)).isoformat(),
    }, NOW)
    (row,) = store.tables["promotions"]
    assert "prices" not in row and row["percent_off"] == 10


# Admin bounds


def test_a_plan_version_is_append_only_and_existing_subscribers_keep_their_price() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 12000, "week_credits": 2908, "annual_cents": 138000}, NOW)
    # The first write seeded the catalog's plans, so version 1 stays the Price today's subscribers pay
    book = offers.read_book(store, CATALOG)
    assert [(one.version, one.monthly_cents) for one in book.versions["plus"]] == [(1, 10000), (2, 12000)]
    assert book.version("plus", 1).month_lookup_key == "moody-plan-plus-10000-usd-month"
    assert book.version("plus", 2).year_lookup_key == "moody-plan-plus-v2-year"
    with pytest.raises(OfferRefused) as refused:
        offers.delete_version(store, book, "plus", 2, NOW)
    assert refused.value.status == 409
    with pytest.raises(OfferRefused) as refused:
        offers.set_annual(store, CATALOG, book, MARGINS, "plus", 2, {"annual_cents": 90000})
    assert refused.value.status == 409


def test_admin_refuses_credits_above_twice_the_base_rate_and_more_than_ten_plans_on_sale() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    with pytest.raises(OfferRefused) as refused:
        offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 10000, "week_credits": 4616}, NOW)
    assert refused.value.status == 400
    for n in range(7):
        offers.create_plan(store, CATALOG, book, MARGINS, {"id": f"extra-{n}", "name": f"Extra {n}", "monthly_cents": 5000, "week_credits": 1154}, NOW)
        book = offers.read_book(store, CATALOG)
    assert len(book.on_sale()) == 10
    with pytest.raises(OfferRefused) as refused:
        offers.create_plan(store, CATALOG, book, MARGINS, {"id": "eleventh", "name": "Eleventh", "monthly_cents": 5000, "week_credits": 1154}, NOW)
    assert refused.value.status == 409


def test_admin_refuses_a_below_cost_offer_unless_it_is_accepted() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    # The floor is $0.01 / 1.15: $0.0087 a credit. $600 a year for 2,423 a week, 10,499.67 a month, is $0.0048.
    with pytest.raises(OfferRefused) as refused:
        offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 10000, "annual_cents": 60000, "week_credits": 2423}, NOW)
    assert refused.value.status == 409 and refused.value.message.startswith("Below cost")
    offers.create_version(
        store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 10000, "annual_cents": 60000, "week_credits": 2423, "accept_below_cost": True}, NOW,
    )
    book = offers.read_book(store, CATALOG)
    with pytest.raises(OfferRefused) as refused:
        offers.create_promotion(store, CATALOG, book, MARGINS, {
            "name": "Deep", "headline": "Deep", "percent_off": 50, "intervals": ["month"], "months": 1, "plan_ids": ["ultra"],
            "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=3)).isoformat(),
        }, NOW)
    assert refused.value.status == 409


def test_the_below_cost_check_weighs_a_weeks_credits_as_a_year_of_weeks_over_its_months() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    floor = offers.cost_floor(CATALOG, MARGINS)
    # $100 a month at the floor buys 11,500 credits a month: 2,653.8 a week at 52 / 12, where four weeks would allow 2,875
    most_week = math.floor(10000 / 100 / floor / offers.month_credits(1))
    assert offers.month_credits(12) == 52 and most_week < 10000 / 100 / floor / 4
    offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 10000, "week_credits": most_week}, NOW)
    for body in ({"monthly_cents": 10000, "week_credits": most_week + 1},
                 {"monthly_cents": 20000, "annual_cents": 120000, "week_credits": most_week + 1}):
        with pytest.raises(OfferRefused) as refused:
            offers.create_version(store, CATALOG, book, MARGINS, "lite", body, NOW)
        assert refused.value.status == 409 and refused.value.message.startswith("Below cost"), body
    book = offers.read_book(store, CATALOG)
    sale = {"name": "Sale", "headline": "Sale", "intervals": ["month"], "months": 1, "plan_ids": ["plus"],
            "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=3)).isoformat()}
    with pytest.raises(OfferRefused) as refused:
        offers.create_promotion(store, CATALOG, book, MARGINS, {**sale, "percent_off": 1}, NOW)
    assert refused.value.status == 409, "a percent off the version at the floor is below it, on the month a week's credits make"
    with pytest.raises(OfferRefused) as refused:
        offers.create_promotion(store, CATALOG, book, MARGINS, {**sale, "percent_off": None, "prices": {"plus": 9990}}, NOW)
    assert refused.value.status == 409, "so is a fixed price a dime under it"


def test_a_version_takes_its_credits_a_week_and_writes_their_month_for_the_release_before() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    with pytest.raises(OfferRefused) as refused:
        offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 10000, "credits": 10500}, NOW)
    assert refused.value.status == 400 and refused.value.message.startswith("week_credits is a whole number")
    offers.create_version(store, CATALOG, book, MARGINS, "plus", {"monthly_cents": 10000, "week_credits": 2423}, NOW)
    written = {(row["plan_id"], row["version"]): (row["week_credits"], row["credits"]) for row in store.tables["plan_versions"]}
    assert written[("plus", 2)] == (2423, 10500) and written[("lite", 1)] == (462, 2002)
    plus = offers.read_book(store, CATALOG).version("plus", 2)
    assert plus is not None and plus.week_credits == 2423


def test_a_running_promotion_can_only_end_sooner() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    made = offers.create_promotion(store, CATALOG, book, MARGINS, {
        "name": "Sale", "headline": "Sale", "percent_off": 10, "intervals": ["month"], "months": 2, "plan_ids": ["lite"],
        "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=10)).isoformat(),
    }, NOW)
    later = NOW + timedelta(days=1)
    book = offers.read_book(store, CATALOG)
    for body in ({"ends_at": (NOW + timedelta(days=11)).isoformat()}, {"starts_at": (NOW + timedelta(days=2)).isoformat()},
                 {"ends_at": NOW.isoformat()}):
        with pytest.raises(OfferRefused) as refused:
            offers.update_promotion(store, book, made, body, later)
        assert refused.value.status == 409
    with pytest.raises(OfferRefused):
        offers.update_promotion(store, book, made, {"percent_off": 80, "ends_at": (NOW + timedelta(days=11)).isoformat()}, later)
    offers.update_promotion(store, book, made, {"ends_at": (NOW + timedelta(days=5)).isoformat()}, later)
    offers.end_promotion(store, offers.read_book(store, CATALOG), made, later)
    ended = offers.read_book(store, CATALOG).promotions[0]
    assert ended.end == later and ended.percent_off == 10


def test_admin_refuses_overlapping_promotions_and_one_too_soon_after_the_last() -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    first = {
        "name": "One", "headline": "One", "percent_off": 10, "intervals": ["month"], "months": 1, "plan_ids": ["lite"],
        "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=10)).isoformat(),
    }
    offers.create_promotion(store, CATALOG, book, MARGINS, first, NOW)
    book = offers.read_book(store, CATALOG)
    overlapping = {**first, "plan_ids": None, "starts_at": (NOW + timedelta(days=9)).isoformat(), "ends_at": (NOW + timedelta(days=12)).isoformat()}
    too_soon = {**first, "starts_at": (NOW + timedelta(days=16)).isoformat(), "ends_at": (NOW + timedelta(days=20)).isoformat()}
    for body in (overlapping, too_soon):
        with pytest.raises(OfferRefused) as refused:
            offers.create_promotion(store, CATALOG, book, MARGINS, body, NOW)
        assert refused.value.status == 409
    # Another interval, or a week after, is its own place
    offers.create_promotion(store, CATALOG, book, MARGINS, {**first, "intervals": ["year"], "months": None, "plan_ids": ["ultra"]}, NOW)
    offers.create_promotion(store, CATALOG, book, MARGINS, {**too_soon, "starts_at": (NOW + timedelta(days=17)).isoformat()}, NOW)


def test_admin_refuses_a_perk_without_caps_or_on_a_model_with_no_cost_data(tmp_path: Path) -> None:
    store = TableStore()
    book = offers.read_book(store, CATALOG)
    models = offers.cost_models(study_file(tmp_path))
    perk = {
        "name": "Banana", "headline": "Nano Banana 3 Unlimited", "model": "fal-ai/nano-banana-3", "plan_ids": ["plus", "ultra"],
        "days": 30, "day_cap": 200, "period_cap": 3000, "starts_at": NOW.isoformat(), "ends_at": (NOW + timedelta(days=28)).isoformat(),
    }
    for body in ({**perk, "day_cap": None}, {**perk, "period_cap": 100}, {**perk, "day_cap": 1001}, {**perk, "model": "fal-ai/voice"},
                 {**perk, "plan_ids": []}, {**perk, "days": 91}):
        with pytest.raises(OfferRefused) as refused:
            offers.create_perk(store, CATALOG, book, models, body, NOW)
        assert refused.value.status == 400
    made = offers.create_perk(store, CATALOG, book, models, perk, NOW)
    stored = offers.read_book(store, CATALOG).perks[0]
    assert (stored.id, stored.endpoints, stored.unit, stored.model_label) == (made, ("fal-ai/nano-banana-3",), "image", "Nano Banana 3")
