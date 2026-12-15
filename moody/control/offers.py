# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What is on offer, and its rules: plans and their versions, promotions, perks, and every number a pricing page shows.

The database holds what is on offer (the offers migration); Stripe holds what
was paid. This module reads the offer tables into one `OfferBook` at a moment
(`read_book`) and computes from it everything a page shows (`public_offers`),
so the public pricing page, the in-app billing, and Checkout read one source:
Checkout recomputes the same quote (`quote`) and refuses one that changed.

Plans and versions. A plan's money is an immutable version: a monthly price,
an annual price or none, and its credits a month. The current version is the
newest whose `effective_at` has come; one scheduled later takes over at its
time. Version 1 of each catalog plan keeps the legacy lookup key
(`moody-plan-<id>-<cents>-usd-month`), every other key is
`moody-plan-<id>-v<n>-<interval>`, so the subscriptions sold before versions
existed resolve to version 1 with no change in Stripe. An empty or missing
`plans` table reads as `catalog.json`'s plans at version 1 (`seed_book`), as
margins fall back to the catalog: a deployment whose migration has not run, or
the tests' store, sells exactly what it sold before. The first admin write
seeds the table from the catalog before it writes (`seeded`), so a plan added
by hand never hides the plans today's subscribers are on.

Honest reference prices. A crossed-out price is always one Moody charges: on
annual billing, the plan's real monthly price, labeled as such; on monthly
billing during a promotion, the regular price the subscriber is charged once
the discounted months are over, which is the plan's current version's price
for that interval (`regular_price`, said with what follows it in `then`,
never as a price the plan "was"). A promotion is an introductory offer
measured against the price that really follows it, so a new version at a
higher list price and a promotion starting with it show the new price crossed
out from their first moment; what keeps that honest is the rest of the rules:
every promotion ends, within `MOST_DAYS`, at least `PROMOTION_GAP_DAYS` after
the last on the same plan and interval, enforced at Checkout, and its Coupon
stops being redeemable an hour after it ends. A reference that is not above
the price shown is no saving, and nothing is crossed out. Every saving, every "months free", and the
banner's "up to N%" are computed here, never typed by the operator.

Percent and fixed prices. A promotion is a percent off each plan it covers,
or a fixed monthly price on each (`Promotion.prices`: "Lite $20, Plus $100
for the first three months"), which discounts the first `months` of monthly
billing alone and covers exactly the plans it prices. A fixed price's saving
is its plan's list price less the price, so it moves with the list price: a
plan whose current list price is not above its promotional price is not
discounted at all (`Promotion.discounts`), never by nothing or less, and its
Stripe Coupon, one per plan, is that difference off, made again whenever the
difference changes (`Sessions.promotion_coupon`). A Coupon made before such a
change is still Moody's own for the invoices it discounts (`OfferBook.promoted`).
A database without the fixed-price migration reads as one holding percent
promotions alone, and a fixed price written to it is the 503 that asks for the
migration (`write`).

Bounded operator writes. Every admin write is range-checked here before
anything is written (`create_plan` and the rest): at most `MOST_PERCENT_OFF`
off, as a percent or as a fixed price below the list price, a promotion
or a perk window of at most `MOST_DAYS`, perks with mandatory caps, a version of at most `CREDITS_PER_DOLLAR_MOST` times the base credits a
dollar buys, an offer below Moody's cost floor only with `accept_below_cost`,
no overlapping promotions on a plan and interval, and none starting within
`PROMOTION_GAP_DAYS` of the last one's end. A running promotion can only end
sooner, and its money is never edited: it is ended and another made. Nothing
here edits a version an existing subscriber pays, so a leaked admin password
sells new subscriptions at a bounded discount for a bounded time and changes
nothing anyone already pays.

The fal cost study (`moody/catalog/fal_costs.json`) is read only through
`cost_models`, the one place that knows its field names; without it the
"about N images" lines are left out and no perk can be made.
"""

from __future__ import annotations

import json
import logging
import math
import re
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Literal

import httpx

log = logging.getLogger("offers")

# How long a container keeps the book it read, as margins are kept (`Sessions.offers`)
OFFERS_SECONDS = 30
# The least time between the end of one promotion on a plan and interval and the start of the next there
PROMOTION_GAP_DAYS = 7
MOST_PERCENT_OFF = 90
# The longest a promotion's or a perk's window runs, and a perk's days
MOST_DAYS = 90
# How long past its end a promotion is still read: its Coupon, taken on its last day, discounts invoices for up to 12
# months (a promotion's most), and its lines count as paid for as long (`OfferBook.promoted`)
PROMOTION_REACH = timedelta(days=13 * 31)
# The customer portal lists at most ten products: each plan on sale's monthly Product, and its annual one apart where
# it is sold by the year (`billing.plan_product`)
MOST_PLANS_ON_SALE = 10
MOST_PORTAL_PRODUCTS = 10
# The most credits a version may give a month, in multiples of what its monthly price buys at `credit_usd`
CREDITS_PER_DOLLAR_MOST = 2.0
# How far in the past a promotion or a perk may be said to start, for a page's clock and the request's time
START_SLACK = timedelta(minutes=5)
INTERVALS = ("month", "year")
MONTHS = {"month": 1, "year": 12}
PLAN_ID = re.compile(r"[a-z][a-z0-9-]{1,23}")
# The fal cost study, owned by its own module (`moody/catalog/fal_costs.py`): beside this module on the deployed image
# (`app.carried`), else beside the catalog in the repository
COST_STUDY = next(
    (where for where in (Path(__file__).resolve().parent / "fal_costs.json",) if where.exists()),
    Path(__file__).resolve().parent.parent / "catalog" / "fal_costs.json",
)
# The cost study's margin items this module offers examples and perks for, and what each makes
STUDY_ITEMS = {"images": ("image", "image"), "videos": ("video", "second")}
# A standard job's length in seconds, where the study says it only in words ("5 s 720p clip")
JOB_SECONDS = re.compile(r"(\d+(?:\.\d+)?)\s*s\b")
# When the catalog's plans were first sold, which their version 1 is effective from
SEED_EFFECTIVE = datetime(2026, 12, 7, tzinfo=timezone.utc)
# PostgREST's codes for a table that does not exist: the database's own and the schema cache's
MISSING_TABLE = ("42P01", "PGRST205")
# PostgREST's codes for a column a table does not have: the schema cache's, and the database's own
MISSING_COLUMN = ("PGRST204", "42703")
NOT_MIGRATED = "Apply the pricing migration first."
TERMS_URL = "/terms/#promotions"


class OfferRefused(Exception):
    """An admin write or a checkout the rules refuse, with the HTTP status and the sentence the page shows."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def utc(value: Any) -> datetime | None:
    """A time the database or a request gives, as an aware UTC datetime, or `None` for none."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        found = value
    else:
        found = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return (found if found.tzinfo else found.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


def iso(moment: datetime) -> str:
    """A time as the offers' JSON states it: ISO 8601 in UTC to the second, with `Z`."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def number(value: float) -> float | int:
    """A numeric column as JSON states it: a whole number as an integer, else the number."""
    found = float(value)
    return int(found) if found.is_integer() else found


def two_figures(count: int) -> int:
    """A count rounded down to two significant figures: 1923 is 1900, 271 is 270, and 88 stays 88."""
    if count < 100:
        return max(count, 0)
    scale = 10 ** (len(str(count)) - 2)
    return count // scale * scale


def lookup_key(plan_id: str, version: int, interval: str, monthly_cents: int) -> str:
    """The lookup key of a version's Price: the legacy key for version 1 monthly, else `moody-plan-<id>-v<n>-<interval>`."""
    if version == 1 and interval == "month":
        return f"moody-plan-{plan_id}-{monthly_cents}-usd-month"
    return f"moody-plan-{plan_id}-v{version}-{interval}"


@dataclass(frozen=True)
class Version:
    """One immutable version of a plan's money, as `plan_versions` holds it."""

    plan_id: str
    version: int
    monthly_cents: int
    # The price of a year billed annually, or `None` where annual billing is not sold
    annual_cents: int | None
    # Credits a month, on either interval
    credits: int
    effective_at: datetime
    month_lookup_key: str
    year_lookup_key: str
    stripe_price_month: str | None = None
    stripe_price_year: str | None = None

    def period_cents(self, interval: str) -> int | None:
        """What one invoice of an interval is without promotion: the monthly or the annual price, `None` where not sold."""
        return self.monthly_cents if interval == "month" else self.annual_cents

    def period_credits(self, interval: str) -> int:
        """The credits one paid period of an interval brings: a month's, or twelve months' for a year."""
        return self.credits * MONTHS[interval]

    def lookup_key(self, interval: str) -> str:
        """The lookup key of this version's Price for an interval."""
        return self.month_lookup_key if interval == "month" else self.year_lookup_key

    def stripe_price(self, interval: str) -> str | None:
        """The id of this version's Stripe Price for an interval, where it is known."""
        return self.stripe_price_month if interval == "month" else self.stripe_price_year

    def annualized(self, interval: str) -> int:
        """What a year on an interval costs: twelve monthly prices, or the annual one (twelve monthly where none)."""
        cents = self.period_cents(interval)
        return self.monthly_cents * 12 if cents is None else cents * (12 // MONTHS[interval])


@dataclass(frozen=True)
class Promotion:
    """A time-limited discount on new subscriptions through Checkout, as `promotions` holds it.

    Its discount is one of two: `percent_off` off each plan it covers, or
    `prices`, the promotional monthly price of each plan it covers, whose
    keys are then its `plan_ids` and whose interval is the month alone.
    """

    id: str
    name: str
    headline: str
    # Percent off each plan it covers, or `None` for a fixed-price promotion
    percent_off: float | None
    intervals: tuple[str, ...]
    # Discounted months of monthly billing, where monthly billing is covered
    months: int | None
    # The plans it covers, or `None` for every plan on sale
    plan_ids: tuple[str, ...] | None
    new_subscribers_only: bool
    max_redemptions: int | None
    starts_at: datetime
    ends_at: datetime
    ended_at: datetime | None
    accepted_below_cost: bool = False
    # The promotional monthly price of each plan it covers, in cents by plan id, or `None` for a percent off
    prices: dict[str, int] | None = None

    @property
    def end(self) -> datetime:
        """When it really ends: its `ends_at`, or earlier where the operator ended it."""
        return min(self.ends_at, self.ended_at) if self.ended_at else self.ends_at

    def running(self, at: datetime) -> bool:
        """Whether it is on at a moment."""
        return self.starts_at <= at < self.end

    def discounts(self, plan_id: str, version: Version | None) -> bool:
        """Whether it takes anything off a plan's version: always for a percent off, and for a fixed price only below the list price."""
        if self.prices is None:
            return True
        return version is not None and plan_id in self.prices and self.prices[plan_id] < version.monthly_cents

    def promoted_cents(self, plan_id: str, list_cents: int) -> float:
        """What the first discounted invoice of a plan costs: its fixed price, or the list price less the percent."""
        if self.prices is not None:
            return self.prices[plan_id]
        return list_cents * (1 - (self.percent_off or 0) / 100)

    def covers(self, plan_id: str, interval: str) -> bool:
        """Whether it discounts a plan on an interval."""
        return interval in self.intervals and (self.plan_ids is None or plan_id in self.plan_ids)


@dataclass(frozen=True)
class Perk:
    """An "unlimited model for D days" offer with its fair-use caps, as `perks` holds it."""

    id: str
    name: str
    headline: str
    model: str
    model_label: str
    endpoints: tuple[str, ...]
    unit: str
    plan_ids: tuple[str, ...]
    new_subscribers_only: bool
    days: int
    day_cap: float
    period_cap: float
    starts_at: datetime
    ends_at: datetime
    ended_at: datetime | None
    # What one unit of the model's standard job costs Moody, in dollars: a call takes room by its units, or by its
    # cost over this where that is more, so a dearer call of a covered endpoint spends the caps faster
    unit_usd: float = 0.0

    @property
    def worst_case_usd(self) -> float:
        """The most the perk can cost Moody for one account: its period's cap at the standard unit cost (`unit_usd`)."""
        return round(self.period_cap * self.unit_usd, 6)

    @property
    def end(self) -> datetime:
        """When its claim window closes: its `ends_at`, or earlier where the operator ended it."""
        return min(self.ends_at, self.ended_at) if self.ended_at else self.ends_at

    def open(self, at: datetime) -> bool:
        """Whether an account may claim it at a moment."""
        return self.starts_at <= at < self.end


@dataclass(frozen=True)
class CostModel:
    """One model of the fal cost study as the offers read it: what it makes, and what a standard job of it costs."""

    id: str
    name: str
    # `image` or `video`
    category: str
    # What a job's units count: `image`, or `second` of video
    unit: str
    standard_job_usd: float
    standard_job_units: float
    endpoints: tuple[str, ...]


@dataclass(frozen=True)
class CouponRecord:
    """A Stripe Coupon Moody made for a promotion, as `promotion_coupons` holds it.

    A percent promotion's Coupon covers its interval's Products of every plan
    it covers, and names no plan; a fixed-price promotion's covers one plan's
    monthly Product, with the cents it takes off (`amount_off`).
    """

    promotion_id: str
    interval: str
    plan_id: str | None = None
    amount_off: int | None = None


@dataclass
class OfferBook:
    """Every offer table read at one moment, with the catalog's seed where the tables are empty or missing.

    `plans` are by id, each the row as stored; `versions` are by plan, in
    version order; `coupons` maps each Stripe Coupon Moody made to what it
    was made for (`CouponRecord`); `redemptions` counts Checkouts per promotion
    that has a `max_redemptions`. `migrated` is false where the tables do not
    exist, which makes every admin write a 503.
    """

    plans: dict[str, dict[str, Any]]
    versions: dict[str, list[Version]]
    promotions: list[Promotion] = field(default_factory=list)
    perks: list[Perk] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=lambda: {"showcase": [], "default_interval": "month"})
    coupons: dict[str, CouponRecord] = field(default_factory=dict)
    redemptions: Counter[str] = field(default_factory=Counter)
    migrated: bool = True
    seeded: bool = False

    def on_sale(self) -> list[dict[str, Any]]:
        """The plans on sale, by `sort` then id."""
        return sorted((plan for plan in self.plans.values() if plan.get("on_sale", True)), key=lambda p: (p.get("sort", 0), p["id"]))

    def current(self, plan_id: str, at: datetime) -> Version | None:
        """A plan's current version: the newest effective at `at`, or `None` for a plan with none yet."""
        effective = [one for one in self.versions.get(plan_id, []) if one.effective_at <= at]
        return max(effective, key=lambda one: one.version) if effective else None

    def version(self, plan_id: str, number: int) -> Version | None:
        """One version of a plan, by its number."""
        return next((one for one in self.versions.get(plan_id, []) if one.version == number), None)

    def promotion_for(self, plan_id: str, interval: str, at: datetime) -> Promotion | None:
        """The promotion running at `at` that discounts a plan and interval and has redemptions left, or `None`.

        A fixed-price promotion discounts a plan only while the plan's current
        list price is above its promotional price (`Promotion.discounts`):
        a list price lowered to it or under leaves that plan without the
        promotion rather than discounted by nothing or less.
        """
        for promotion in self.promotions:
            if not (promotion.running(at) and promotion.covers(plan_id, interval)):
                continue
            if not promotion.discounts(plan_id, self.current(plan_id, at)):
                continue
            if promotion.max_redemptions is not None and self.redemptions[promotion.id] >= promotion.max_redemptions:
                continue
            return promotion
        return None

    def perks_for(self, plan_id: str, at: datetime) -> list[Perk]:
        """The perks open at `at` that a plan qualifies for."""
        return [perk for perk in self.perks if perk.open(at) and plan_id in perk.plan_ids]

    def perk_covering(self, endpoint: str, at: datetime) -> list[Perk]:
        """The perks that may make a call of an endpoint free: covering it, and open or with a claim that may still run."""
        return [
            perk for perk in self.perks
            if endpoint in perk.endpoints and perk.starts_at <= at < perk.end + timedelta(days=perk.days)
        ]

    def promoted(self, coupon: str, plan_id: str, interval: str) -> bool:
        """Whether a Stripe Coupon is a Moody promotion's for a plan on an interval.

        It is one recorded in `promotion_coupons` (an id under Moody's prefix
        alone is anyone's to make in the dashboard), made for that interval
        and, where it names a plan (a fixed price's), for that plan, of a
        promotion that covers that plan on it. A fixed price's Coupon made
        before its plan's list price changed is still one, so the invoices
        it discounts keep counting as paid.
        """
        found = self.coupons.get(coupon)
        if found is None or found.interval != interval or found.plan_id not in (None, plan_id):
            return False
        promotion = next((one for one in self.promotions if one.id == found.promotion_id), None)
        return promotion is not None and promotion.covers(plan_id, interval)

    def fixed_prices(self, promotion: Promotion, at: datetime) -> dict[str, int] | None:
        """A fixed-price promotion's prices on the plans on sale it discounts at `at`; `None` for a percent off."""
        if promotion.prices is None:
            return None
        on_sale = {plan["id"] for plan in self.on_sale()}
        return {
            plan_id: cents for plan_id, cents in promotion.prices.items()
            if plan_id in on_sale and promotion.discounts(plan_id, self.current(plan_id, at))
        }

    def left_to_redeem(self, promotion: Promotion) -> int | None:
        """How many more Checkouts a promotion may be redeemed in, by its limit and its recorded redemptions; `None` for no limit."""
        if promotion.max_redemptions is None:
            return None
        return max(promotion.max_redemptions - self.redemptions[promotion.id], 0)


def missing_table(error: httpx.HTTPStatusError) -> bool:
    """Whether the Data API refused a request because its table does not exist (the migration has not run)."""
    return refused_for(error, MISSING_TABLE)


def refused_for(error: httpx.HTTPStatusError, codes: tuple[str, ...]) -> bool:
    """Whether the Data API refused a request with one of `codes`."""
    try:
        body = error.response.json()
    except ValueError:
        return False
    return isinstance(body, dict) and body.get("code") in codes


def seed_plans(catalog: Any) -> tuple[dict[str, dict[str, Any]], dict[str, list[Version]]]:
    """`catalog.json`'s plans as the plans table and version 1 of each, on the legacy lookup keys.

    The order is the catalog's, ten apart, as the migration seeds it.
    """
    plans: dict[str, dict[str, Any]] = {}
    versions: dict[str, list[Version]] = {}
    for index, plan in enumerate(catalog.data.get("plans", [])):
        cents = round(plan["usd"] * 100)
        plans[plan["id"]] = {
            "id": plan["id"], "name": plan["name"], "blurb": plan.get("blurb", ""), "featured": bool(plan.get("featured")),
            "sort": (index + 1) * 10, "on_sale": True,
        }
        versions[plan["id"]] = [
            Version(
                plan["id"], 1, cents, None, int(plan["credits"]), SEED_EFFECTIVE,
                lookup_key(plan["id"], 1, "month", cents), lookup_key(plan["id"], 1, "year", cents),
            )
        ]
    return plans, versions


def version_of(row: dict[str, Any]) -> Version:
    """A `plan_versions` row as a `Version`."""
    return Version(
        plan_id=row["plan_id"], version=int(row["version"]), monthly_cents=int(row["monthly_cents"]),
        annual_cents=None if row.get("annual_cents") is None else int(row["annual_cents"]), credits=int(row["credits"]),
        effective_at=utc(row["effective_at"]) or SEED_EFFECTIVE, month_lookup_key=row["month_lookup_key"],
        year_lookup_key=row["year_lookup_key"], stripe_price_month=row.get("stripe_price_month"),
        stripe_price_year=row.get("stripe_price_year"),
    )


def promotion_of(row: dict[str, Any]) -> Promotion:
    """A `promotions` row as a `Promotion`."""
    return Promotion(
        id=str(row["id"]), name=row["name"], headline=row["headline"],
        percent_off=None if row.get("percent_off") is None else float(row["percent_off"]),
        intervals=tuple(row["intervals"]), months=row.get("months"),
        plan_ids=None if row.get("plan_ids") is None else tuple(row["plan_ids"]),
        new_subscribers_only=bool(row.get("new_subscribers_only")), max_redemptions=row.get("max_redemptions"),
        starts_at=utc(row["starts_at"]) or SEED_EFFECTIVE, ends_at=utc(row["ends_at"]) or SEED_EFFECTIVE,
        ended_at=utc(row.get("ended_at")), accepted_below_cost=bool(row.get("accepted_below_cost")),
        prices=None if row.get("prices") is None else {plan_id: int(cents) for plan_id, cents in row["prices"].items()},
    )


def coupon_of(row: dict[str, Any]) -> CouponRecord:
    """A `promotion_coupons` row as a `CouponRecord`; a row from before fixed prices names no plan."""
    amount = row.get("amount_off")
    return CouponRecord(str(row["promotion_id"]), row["interval"], row.get("plan_id"), None if amount is None else int(amount))


def perk_of(row: dict[str, Any]) -> Perk:
    """A `perks` row as a `Perk`."""
    return Perk(
        id=str(row["id"]), name=row["name"], headline=row["headline"], model=row["model"], model_label=row["model_label"],
        endpoints=tuple(row["endpoints"]), unit=row["unit"], plan_ids=tuple(row["plan_ids"]),
        new_subscribers_only=bool(row.get("new_subscribers_only")), days=int(row["days"]), day_cap=float(row["day_cap"]),
        period_cap=float(row["period_cap"]), starts_at=utc(row["starts_at"]) or SEED_EFFECTIVE,
        ends_at=utc(row["ends_at"]) or SEED_EFFECTIVE, ended_at=utc(row.get("ended_at")),
        unit_usd=float(row.get("unit_usd") or 0),
    )


def read_book(store: Any, catalog: Any) -> OfferBook:
    """Every offer table, read now: the catalog's seed where `plans` is empty, and `migrated=False` where it is missing.

    Promotions that ended more than `PROMOTION_REACH` ago are not read: a
    repeating Coupon discounts a subscription's invoices for up to its
    months, and a promotion's line counts as paid (`OfferBook.promoted`)
    only while the promotion is read. Perks that ended more than twice their
    longest reach ago are not read, as a perk's claims run at most
    `MOST_DAYS` past its window. Redemptions are counted exactly, by the
    Data API's count (`count`), never by a page of rows.
    """
    try:
        plan_rows = store.rows("plans", order="id.asc")
    except httpx.HTTPStatusError as error:
        if not missing_table(error):
            raise
        plans, versions = seed_plans(catalog)
        return OfferBook(plans, versions, migrated=False, seeded=True)
    if not plan_rows:
        plans, versions = seed_plans(catalog)
        book = OfferBook(plans, versions, seeded=True)
    else:
        versions = {}
        for row in store.rows("plan_versions", order="version.asc"):
            versions.setdefault(row["plan_id"], []).append(version_of(row))
        book = OfferBook({row["id"]: row for row in plan_rows}, versions)
    now = datetime.now(timezone.utc)
    since = iso(now - timedelta(days=2 * MOST_DAYS))
    reach = iso(now - PROMOTION_REACH)
    book.promotions = [promotion_of(row) for row in store.rows("promotions", ends_at=f"gte.{reach}", order="starts_at.asc")]
    book.perks = [perk_of(row) for row in store.rows("perks", ends_at=f"gte.{since}", order="starts_at.asc")]
    for row in store.rows("offer_settings", select="showcase,default_interval"):
        book.settings = {"showcase": list(row.get("showcase") or []), "default_interval": row.get("default_interval") or "month"}
    book.coupons = {row["stripe_coupon"]: coupon_of(row) for row in store.rows("promotion_coupons")}
    for promotion in book.promotions:
        if promotion.max_redemptions is not None:
            book.redemptions[promotion.id] = redemptions(store, promotion.id)
    return book


def redemptions(store: Any, promotion_id: str) -> int:
    """How many Checkouts have redeemed a promotion, counted by the database."""
    return store.count("promotion_redemptions", promotion_id=f"eq.{promotion_id}")


def cost_models(path: Path | None = None) -> list[CostModel]:
    """The image and video models of the fal cost study, as the offers read them; none where it is missing or malformed.

    This adapter is the only code that knows the study's fields: each model's
    `id`, `name`, `item` (`images` or `videos`; any other is not offered),
    `job_usd` (a standard job's cost to Moody), and a job's units. An image
    job is one image unless the study counts images (`unit` `images` with
    `job_units`); a video job's seconds are `job_units` where its unit is
    seconds, else read from its description ("5 s 720p clip"), and a video
    whose length cannot be read is left out. The study prices one endpoint per
    model, so a model's endpoints are its id, or its `endpoints` where it
    lists them. A failure to read it is logged once, at WARNING.
    """
    where = path or COST_STUDY
    try:
        data = json.loads(where.read_text())
        rows = data["models"] if isinstance(data, dict) else data
        if not isinstance(rows, list):
            raise ValueError("no list of models")
    except (OSError, ValueError, KeyError, TypeError) as failed:
        if where not in _UNREAD:
            _UNREAD.add(where)
            log.warning("the fal cost study %s cannot be read, so the offers show no examples: %s", where, failed)
        return []
    found: list[CostModel] = []
    for row in rows:
        if not isinstance(row, dict) or row.get("item") not in STUDY_ITEMS:
            continue
        category, unit = STUDY_ITEMS[row["item"]]
        try:
            usd = float(row["job_usd"])
            units = job_units(row, category)
        except (KeyError, TypeError, ValueError):
            continue
        if units is None or not usd > 0 or not units > 0:
            continue
        endpoints = row.get("endpoints") or [row["id"]]
        found.append(CostModel(str(row["id"]), str(row.get("name") or row["id"]), category, unit, usd, units, tuple(map(str, endpoints))))
    return found


# The cost studies already reported unreadable in this process, so each is logged once
_UNREAD: set[Path] = set()


def job_units(row: dict[str, Any], category: str) -> float | None:
    """How many images or seconds a cost-study model's standard job makes, or `None` where it cannot be told."""
    if category == "image":
        return float(row["job_units"]) if row.get("unit") == "images" and row.get("job_units") else 1.0
    if row.get("unit") == "seconds" and row.get("job_units"):
        return float(row["job_units"])
    said = JOB_SECONDS.search(str(row.get("job") or ""))
    return float(said.group(1)) if said else None


def promotion_json(
    interval: str, promotion: Promotion, reference: int, eligible: bool | None, prices: dict[str, int] | None
) -> dict[str, Any]:
    """A promotion as one price shows it (`OfferPromotion`), against the regular price that follows it (`reference`).

    Exactly one of `percent_off` and `prices` is set: `prices` is a fixed
    price's, on the plans it discounts now (`OfferBook.fixed_prices`).
    """
    return {
        "id": promotion.id,
        "headline": promotion.headline,
        "percent_off": None if promotion.percent_off is None else number(promotion.percent_off),
        "prices": prices,
        "applies": "first_months" if interval == "month" else "first_year",
        "months": promotion.months if interval == "month" else None,
        "reference_cents": reference,
        "starts_at": iso(promotion.starts_at),
        "ends_at": iso(promotion.end),
        "new_subscribers_only": promotion.new_subscribers_only,
        "eligible": eligible,
    }


def quote(book: OfferBook, plan_id: str, interval: str, at: datetime, eligible: bool | None) -> dict[str, Any] | None:
    """One plan's price on one interval at a moment (`OfferPrice`), or `None` where that interval is not sold.

    `eligible` is the account's eligibility for a new-subscribers promotion,
    `None` for an anonymous reader, who is shown the promotion. Where it is
    false the promotion is listed, so the page can say why, and every figure
    is computed without it. A fixed-price promotion's figures are its price
    for the plan, against the list price that follows it; its saving, as
    every saving here, is the whole percent the price really saves, rounded
    down.
    """
    version = book.current(plan_id, at)
    if version is None:
        return None
    list_cents = version.period_cents(interval)
    if list_cents is None:
        return None
    months = MONTHS[interval]
    per_month = round(list_cents / months)
    promotion = book.promotion_for(plan_id, interval, at)
    applied = promotion is not None and (eligible is not False or not promotion.new_subscribers_only)
    shown_eligible = None if promotion is None else (eligible if promotion.new_subscribers_only else (None if eligible is None else True))
    promoted = promotion.promoted_cents(plan_id, list_cents) if applied and promotion else list_cents
    display = round(promoted / months) if applied else per_month
    pay_now = round(promoted)
    compare: dict[str, Any] | None = None
    if interval == "year":
        compare = {"cents": version.monthly_cents, "kind": "monthly_price"}
    elif applied and promotion:
        compare = {"cents": list_cents, "kind": "regular_price"}
    if compare is not None and compare["cents"] <= display:
        # A crossed-out price at or below the one shown would claim a saving there is none of
        compare = None
    saving = 100 * (compare["cents"] - display) // compare["cents"] if compare else 0
    then: dict[str, Any] | None = None
    if applied and promotion:
        then = (
            {"cents": version.monthly_cents, "interval": "month", "after": "months", "months": promotion.months}
            if interval == "month"
            else {"cents": version.annual_cents, "interval": "year", "after": "first_year", "months": None}
        )
    return {
        "interval": interval,
        "list_cents": list_cents,
        "per_month_cents": per_month,
        "display_per_month_cents": display,
        "compare_at": compare,
        "saving_percent": int(saving),
        "months_free": (12 * version.monthly_cents - list_cents) // version.monthly_cents if interval == "year" else None,
        "pay_now_cents": pay_now,
        "promotion": None if promotion is None else promotion_json(
            interval, promotion, list_cents, shown_eligible, book.fixed_prices(promotion, at),
        ),
        "then": then,
    }


def applied_promotion(book: OfferBook, plan_id: str, interval: str, at: datetime, eligible: bool) -> Promotion | None:
    """The promotion a checkout of a plan and interval gets at a moment for an account of that eligibility, or none."""
    promotion = book.promotion_for(plan_id, interval, at)
    if promotion is None or (promotion.new_subscribers_only and not eligible):
        return None
    return promotion


def switch_timing(current: Version, current_interval: str, target: Version, target_interval: str) -> Literal["now", "period_end"]:
    """When a switch from one price to another takes effect in the portal Moody configures.

    The portal schedules a change at the period's end where the interval
    gets shorter (`shortening_interval`) or the price does not rise per year
    (`decreasing_item_amount`, which Stripe compares in the long term); any
    other change is applied at once, its proration invoiced.
    """
    if MONTHS[target_interval] < MONTHS[current_interval]:
        return "period_end"
    if target.annualized(target_interval) <= current.annualized(current_interval):
        return "period_end"
    return "now"


def below_cost(cents_per_month: float, credits: int, floor: float) -> bool:
    """Whether a price a month buys its credits below Moody's cost floor, in dollars a credit."""
    return cents_per_month / 100 / credits < floor


def perk_json(perk: Perk) -> dict[str, Any]:
    """A perk on offer (`OfferPerk`)."""
    return {
        "id": perk.id,
        "headline": perk.headline,
        "model": perk.model,
        "model_label": perk.model_label,
        "kind": "image" if perk.unit == "image" else "video",
        "unit": perk.unit,
        "plans": list(perk.plan_ids),
        "days": perk.days,
        "day_cap": number(perk.day_cap),
        "period_cap": number(perk.period_cap),
        "starts_at": iso(perk.starts_at),
        "ends_at": iso(perk.end),
        "new_subscribers_only": perk.new_subscribers_only,
    }


def examples(book: OfferBook, credits: int, price: Callable[[str, float], float], models: list[CostModel]) -> list[dict[str, Any]]:
    """What a month's credits make with each showcase model at the current margins, rounded down (`OfferExample`)."""
    by_id = {model.id: model for model in models}
    shown = []
    for model_id in book.settings.get("showcase", []):
        model = by_id.get(model_id)
        if model is None:
            continue
        per_unit = price("images" if model.category == "image" else "videos", model.standard_job_usd / model.standard_job_units)
        if not per_unit > 0:
            continue
        count = math.floor(credits / per_unit)
        shown.append({
            "model": model.id, "label": model.name, "kind": model.category, "unit": model.unit, "count": count,
            "about": two_figures(count),
        })
    return shown


def public_offers(
    book: OfferBook,
    at: datetime,
    price: Callable[[str, float], float],
    models: list[CostModel],
    account: dict[str, Any] | None,
    billing: bool = True,
) -> dict[str, Any]:
    """The whole `GET /v1/offers` answer at a moment, for anyone or for one account.

    `price` is `Sessions.price`. `account` is `None` for an anonymous reader;
    for an account it holds `plan`, `interval`, `version` (its subscription's,
    each `None` without one), `new_subscriber`, and `perks` (its claims'
    use), and adds `current`, `switch`, and `account` to the answer. The
    banner and "save up to N%" are the largest savings of the prices this
    reader is shown, so neither is ever larger than a card's.
    """
    eligible = None if account is None else bool(account.get("new_subscriber"))
    current_version: Version | None = None
    if account and account.get("plan"):
        current_version = book.version(account["plan"], account.get("version") or 1) or book.current(account["plan"], at)
    plans, savings, banner = [], {"month": 0, "year": 0}, None
    for plan in book.on_sale():
        version = book.current(plan["id"], at)
        if version is None:
            continue
        prices: dict[str, Any] = {}
        for interval in INTERVALS:
            offered = quote(book, plan["id"], interval, at, eligible)
            if offered is not None and account is not None:
                offered["current"] = bool(account.get("plan") == plan["id"] and (account.get("interval") or "month") == interval)
                offered["switch"] = (
                    None if current_version is None or offered["current"]
                    else switch_timing(current_version, account.get("interval") or "month", version, interval)
                )
            prices[interval] = offered
            if offered is None:
                continue
            savings[interval] = max(savings[interval], offered["saving_percent"])
            promoted = offered["promotion"]
            if promoted and offered["then"] is not None and (banner is None or offered["saving_percent"] > banner["up_to_percent"]):
                banner = {"promotion": promoted["id"], "headline": promoted["headline"], "up_to_percent": offered["saving_percent"],
                          "ends_at": promoted["ends_at"]}
        shown = {
            "id": plan["id"], "name": plan["name"], "blurb": plan.get("blurb", ""), "featured": bool(plan.get("featured")),
            "version": version.version, "credits_per_month": version.credits, "prices": prices,
            "examples": examples(book, version.credits, price, models),
            "perks": [perk.id for perk in book.perks_for(plan["id"], at)],
        }
        if account is not None:
            shown["current"] = account.get("plan") == plan["id"]
        plans.append(shown)
    sold = {interval for plan in plans for interval in INTERVALS if plan["prices"][interval] is not None}
    default = book.settings.get("default_interval", "month")
    answer: dict[str, Any] = {
        "now": iso(at),
        "billing": billing,
        "currency": "usd",
        # The operator's choice where some plan sells it, else the interval every plan sells
        "default_interval": default if default in sold else "month",
        "max_saving_percent": savings,
        "banner": banner,
        "plans": plans,
        "perks": [perk_json(perk) for perk in book.perks if perk.open(at)],
        "terms_url": TERMS_URL,
    }
    if account is not None:
        answer["account"] = {
            "plan": account.get("plan"),
            "interval": (account.get("interval") or "month") if account.get("plan") else None,
            "version": (account.get("version") or 1) if account.get("plan") else None,
            "new_subscriber": bool(account.get("new_subscriber")),
            "perks": account.get("perks", []),
        }
    return answer


# Admin writes


def refuse(status: int, message: str) -> OfferRefused:
    """A refusal of the rules, to raise."""
    return OfferRefused(status, message)


def migrated(book: OfferBook) -> None:
    """Refuse a write where the offer tables do not exist.

    Raises:
        OfferRefused: 503 before the migration has run.
    """
    if not book.migrated:
        raise refuse(503, NOT_MIGRATED)


def write(action: Callable[[], Any]) -> Any:
    """Run a write, turning a missing table or column into the 503 that asks for the migration.

    A missing column is a write the later migration of the offers made
    possible, a fixed-price promotion's `prices`, on a database that has
    only the first.

    Raises:
        OfferRefused: 503 where the Data API says the table, or a column the write names, does not exist.
    """
    try:
        return action()
    except httpx.HTTPStatusError as error:
        if missing_table(error) or refused_for(error, MISSING_COLUMN):
            raise refuse(503, NOT_MIGRATED) from error
        raise


def seeded(store: Any, catalog: Any, book: OfferBook) -> None:
    """Write the catalog's seed into an empty plans table before the first admin write, as the migration does."""
    if not book.seeded:
        return
    plans, versions = seed_plans(catalog)
    for plan in plans.values():
        write(lambda plan=plan: store.insert("plans", dict(plan)))
    for (one,) in versions.values():
        write(lambda one=one: store.insert("plan_versions", version_row(one)))


def version_row(one: Version) -> dict[str, Any]:
    """A `Version` as the row `plan_versions` takes."""
    return {
        "plan_id": one.plan_id, "version": one.version, "monthly_cents": one.monthly_cents, "annual_cents": one.annual_cents,
        "credits": one.credits, "effective_at": one.effective_at.isoformat(), "month_lookup_key": one.month_lookup_key,
        "year_lookup_key": one.year_lookup_key,
    }


def text_field(body: dict[str, Any], name: str, least: int, most: int) -> str:
    """A text field of an admin body, its length checked.

    Raises:
        OfferRefused: 400 for one missing or of another length.
    """
    value = body.get(name)
    if not isinstance(value, str) or not least <= len(value.strip()) <= most:
        raise refuse(400, f"{name.capitalize()} is {least} to {most} characters.")
    return value.strip()


def whole(body: dict[str, Any], name: str, least: int, most: int, optional: bool = False) -> int | None:
    """A whole-number field of an admin body, its range checked.

    Raises:
        OfferRefused: 400 for one missing (unless optional), not whole, or out of range.
    """
    value = body.get(name)
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not float(value).is_integer() or not least <= value <= most:
        raise refuse(400, f"{name} is a whole number from {least:,} to {most:,}.")
    return int(value)


def moment_field(body: dict[str, Any], name: str) -> datetime:
    """A time field of an admin body, in UTC.

    Raises:
        OfferRefused: 400 for one missing or not an ISO 8601 time.
    """
    try:
        found = utc(body.get(name))
    except (TypeError, ValueError):
        found = None
    if found is None:
        raise refuse(400, f"{name} is a time, such as 2027-01-01T00:00:00Z.")
    return found


def cost_floor(catalog: Any, margins: dict[str, float]) -> float:
    """What a credit costs Moody at the least, in dollars: `credit_usd` over one plus the lowest margin."""
    return catalog.credit_usd / (1 + min(margins.values()) / 100)


def check_money(catalog: Any, margins: dict[str, float], monthly: int, annual: int | None, credits: int, accept: bool) -> None:
    """Check a version's money: its credits bound, its annual price below twelve months, and its cost floor.

    Raises:
        OfferRefused: 400 for credits above `CREDITS_PER_DOLLAR_MOST` times the base rate or an annual price
            not below twelve monthly ones; 409 for a price below the cost floor without `accept`.
    """
    most = math.floor(CREDITS_PER_DOLLAR_MOST * monthly / 100 / catalog.credit_usd)
    if not 1 <= credits <= most:
        raise refuse(400, f"credits is a whole number from 1 to {most:,} for that monthly price.")
    if annual is not None and not 100 <= annual <= 12 * monthly - 1:
        raise refuse(400, f"annual_cents is from 100 to {12 * monthly - 1:,}, below twelve monthly prices.")
    floor = cost_floor(catalog, margins)
    cheapest = min(monthly, annual / 12) if annual is not None else monthly
    if below_cost(cheapest, credits, floor) and not accept:
        raise refuse(
            409,
            f"Below cost: ${cheapest / 100 / credits:.5f} a credit is under Moody's floor of ${floor:.5f}. "
            "Send accept_below_cost to sell it anyway.",
        )


def window(body: dict[str, Any], now: datetime) -> tuple[datetime, datetime]:
    """A promotion's or a perk's window: from now (or a few minutes before) to at most `MOST_DAYS` after its start.

    Raises:
        OfferRefused: 400 for a start in the past or an end not after the start or past `MOST_DAYS`.
    """
    starts, ends = moment_field(body, "starts_at"), moment_field(body, "ends_at")
    if starts < now - START_SLACK:
        raise refuse(400, "starts_at is now or later.")
    if not starts < ends <= starts + timedelta(days=MOST_DAYS):
        raise refuse(400, f"ends_at is after starts_at, by at most {MOST_DAYS} days.")
    return starts, ends


def known_plans(book: OfferBook, ids: Any, required: bool) -> tuple[str, ...] | None:
    """A list of plan ids, each a plan the book has.

    Raises:
        OfferRefused: 400 for a list that is empty where one is required, not a list, or naming another plan.
    """
    if ids is None and not required:
        return None
    if not isinstance(ids, list) or not ids or not all(isinstance(one, str) and one in book.plans for one in ids):
        raise refuse(400, "plan_ids lists plans there are.")
    return tuple(dict.fromkeys(ids))


def sold_annually(book: OfferBook, plan_id: str, now: datetime) -> bool:
    """Whether a plan's current version, or one that takes effect later, is sold by the year: its annual Product is in the portal."""
    current = book.current(plan_id, now)
    floor = current.version if current is not None else 0
    return any(one.annual_cents is not None for one in book.versions.get(plan_id, []) if one.version >= floor)


def check_portal(book: OfferBook, now: datetime, selling: set[str], annual: set[str]) -> None:
    """Refuse a change that would leave the portal more Products than it lists: a plan on sale, and its annual one apart.

    `selling` and `annual` are the plans that would be on sale and sold
    annually after the change, where it adds to what the book holds.

    Raises:
        OfferRefused: 409 past `MOST_PORTAL_PRODUCTS`.
    """
    on_sale = {plan["id"] for plan in book.on_sale()} | selling
    yearly = {plan_id for plan_id in on_sale if plan_id in annual or sold_annually(book, plan_id, now)}
    if len(on_sale) + len(yearly) > MOST_PORTAL_PRODUCTS:
        raise refuse(409, f"Stripe's billing portal lists at most {MOST_PORTAL_PRODUCTS} products: each plan on sale, and its "
                          "annual billing apart. Take a plan off sale, or sell one by the month alone.")


def create_plan(store: Any, catalog: Any, book: OfferBook, margins: dict[str, float], body: dict[str, Any], now: datetime) -> str:
    """Add a plan with its version 1, effective now; its id.

    Raises:
        OfferRefused: 400 for a field out of bounds, 409 for an id taken, a price below cost, an eleventh plan
            on sale, or more Products than the portal lists (`check_portal`); 503 before the migration.
    """
    migrated(book)
    plan_id = body.get("id")
    if not isinstance(plan_id, str) or not PLAN_ID.fullmatch(plan_id):
        raise refuse(400, "id is 2 to 24 lowercase letters, digits, and hyphens, starting with a letter.")
    if plan_id in book.plans:
        raise refuse(409, "That plan id is taken.")
    name = text_field(body, "name", 1, 40)
    blurb = body.get("blurb") or ""
    if not isinstance(blurb, str) or len(blurb) > 140:
        raise refuse(400, "Blurb is 0 to 140 characters.")
    sort = whole(body, "sort", 0, 1000, optional=True) or 0
    monthly = whole(body, "monthly_cents", 100, 1_000_000)
    annual = whole(body, "annual_cents", 100, 12_000_000, optional=True)
    credits = whole(body, "credits", 1, 10_000_000)
    assert monthly is not None and credits is not None
    check_money(catalog, margins, monthly, annual, credits, bool(body.get("accept_below_cost")))
    if len(book.on_sale()) >= MOST_PLANS_ON_SALE:
        raise refuse(409, f"At most {MOST_PLANS_ON_SALE} plans are on sale at once; take one off sale first.")
    check_portal(book, now, {plan_id}, {plan_id} if annual is not None else set())
    seeded(store, catalog, book)
    write(lambda: store.insert("plans", {
        "id": plan_id, "name": name, "blurb": blurb, "featured": bool(body.get("featured")), "sort": sort, "on_sale": True,
    }))
    one = Version(plan_id, 1, monthly, annual, credits, now, lookup_key(plan_id, 1, "month", monthly), lookup_key(plan_id, 1, "year", monthly))
    write(lambda: store.insert("plan_versions", version_row(one)))
    return plan_id


def update_plan(store: Any, catalog: Any, book: OfferBook, plan_id: str, body: dict[str, Any], now: datetime) -> str:
    """Change a plan's face: its name, line, order, whether it is featured or on sale; never its money.

    Raises:
        OfferRefused: 404 for no such plan; 400 for a field out of bounds; 409 for an eleventh plan on sale, more
            Products than the portal lists (`check_portal`), or the last one taken off; 503 before the migration.
    """
    migrated(book)
    if plan_id not in book.plans:
        raise refuse(404, "No such plan.")
    changes: dict[str, Any] = {}
    if "name" in body:
        changes["name"] = text_field(body, "name", 1, 40)
    if "blurb" in body:
        if not isinstance(body["blurb"], str) or len(body["blurb"]) > 140:
            raise refuse(400, "Blurb is 0 to 140 characters.")
        changes["blurb"] = body["blurb"]
    if "featured" in body:
        changes["featured"] = bool(body["featured"])
    if "sort" in body:
        changes["sort"] = whole(body, "sort", 0, 1000)
    if "on_sale" in body:
        selling = [plan["id"] for plan in book.on_sale()]
        if body["on_sale"] and plan_id not in selling and len(selling) >= MOST_PLANS_ON_SALE:
            raise refuse(409, f"At most {MOST_PLANS_ON_SALE} plans are on sale at once; take one off sale first.")
        if body["on_sale"] and plan_id not in selling:
            check_portal(book, now, {plan_id}, set())
        if not body["on_sale"] and selling == [plan_id]:
            raise refuse(409, "One plan at least stays on sale.")
        changes["on_sale"] = bool(body["on_sale"])
    seeded(store, catalog, book)
    if changes:
        write(lambda: store.update("plans", {**changes, "updated_at": now.isoformat()}, id=f"eq.{plan_id}"))
    return plan_id


def create_version(
    store: Any, catalog: Any, book: OfferBook, margins: dict[str, float], plan_id: str, body: dict[str, Any], now: datetime
) -> str:
    """Add the next version of a plan's money, effective now or at a time within `MOST_DAYS`.

    Raises:
        OfferRefused: 404 for no such plan; 400 for money or a time out of bounds; 409 below cost without
            `accept_below_cost`, or for an annual price that would give the portal more Products than it lists
            (`check_portal`); 503 before the migration.
    """
    migrated(book)
    if plan_id not in book.plans:
        raise refuse(404, "No such plan.")
    monthly = whole(body, "monthly_cents", 100, 1_000_000)
    annual = whole(body, "annual_cents", 100, 12_000_000, optional=True)
    credits = whole(body, "credits", 1, 10_000_000)
    assert monthly is not None and credits is not None
    check_money(catalog, margins, monthly, annual, credits, bool(body.get("accept_below_cost")))
    effective = now if body.get("effective_at") is None else moment_field(body, "effective_at")
    if not now - START_SLACK <= effective <= now + timedelta(days=MOST_DAYS):
        raise refuse(400, f"effective_at is from now to {MOST_DAYS} days ahead.")
    effective = max(effective, now)
    if annual is not None:
        check_portal(book, now, set(), {plan_id})
    seeded(store, catalog, book)
    number_ = max((one.version for one in book.versions.get(plan_id, [])), default=0) + 1
    one = Version(plan_id, number_, monthly, annual, credits, effective, lookup_key(plan_id, number_, "month", monthly),
                  lookup_key(plan_id, number_, "year", monthly))
    write(lambda: store.insert("plan_versions", version_row(one)))
    return plan_id


def set_annual(
    store: Any, catalog: Any, book: OfferBook, margins: dict[str, float], plan_id: str, number_: int, body: dict[str, Any]
) -> str:
    """Sell a version annually: set its annual price, once, where it has none.

    Raises:
        OfferRefused: 404 for no such version; 409 for one that has an annual price, below cost, or past the
            portal's Products (`check_portal`); 400 for a price out of bounds; 503 before the migration.
    """
    migrated(book)
    one = book.version(plan_id, number_)
    if one is None:
        raise refuse(404, "No such version.")
    if one.annual_cents is not None:
        raise refuse(409, "That version's annual price is set; make a new version to change it.")
    annual = whole(body, "annual_cents", 100, 12_000_000)
    check_money(catalog, margins, one.monthly_cents, annual, one.credits, bool(body.get("accept_below_cost")))
    check_portal(book, datetime.now(timezone.utc), set(), {plan_id})
    seeded(store, catalog, book)
    write(lambda: store.update("plan_versions", {"annual_cents": annual}, plan_id=f"eq.{plan_id}", version=f"eq.{number_}",
                               annual_cents="is.null"))
    return plan_id


def delete_version(store: Any, book: OfferBook, plan_id: str, number_: int, now: datetime) -> None:
    """Withdraw a version that has not become effective; one that has is never deleted.

    Raises:
        OfferRefused: 404 for no such version; 409 for one already effective; 503 before the migration.
    """
    migrated(book)
    one = book.version(plan_id, number_)
    if one is None or book.seeded:
        raise refuse(404, "No such version.")
    if one.effective_at <= now:
        raise refuse(409, "A version in effect is never deleted; subscribers may be on it.")
    write(lambda: store.delete("plan_versions", plan_id=f"eq.{plan_id}", version=f"eq.{number_}"))


def pairs(book: OfferBook, plan_ids: tuple[str, ...] | None, intervals: tuple[str, ...]) -> set[tuple[str, str]]:
    """The plan and interval pairs a promotion covers; every plan's where it names none."""
    covered = plan_ids if plan_ids is not None else tuple(book.plans)
    return {(plan_id, interval) for plan_id in covered for interval in intervals}


def check_promotion_place(
    book: OfferBook, plan_ids: tuple[str, ...] | None, intervals: tuple[str, ...], starts: datetime, ends: datetime, other_than: str | None
) -> None:
    """Refuse a promotion window that overlaps another on a pair it covers, or starts too soon after one there ended.

    Raises:
        OfferRefused: 409 for an overlap or a gap shorter than `PROMOTION_GAP_DAYS`.
    """
    mine = pairs(book, plan_ids, intervals)
    for other in book.promotions:
        if other.id == other_than or not mine & pairs(book, other.plan_ids, other.intervals):
            continue
        if other.starts_at < ends and starts < other.end:
            raise refuse(409, f"It overlaps the promotion {other.name!r} on a plan and interval it covers.")
        if other.end <= starts < other.end + timedelta(days=PROMOTION_GAP_DAYS):
            raise refuse(409, f"It starts less than {PROMOTION_GAP_DAYS} days after {other.name!r} ended on a plan and interval.")


def fixed_prices(book: OfferBook, body: dict[str, Any], starts: datetime, now: datetime) -> dict[str, int]:
    """A fixed-price promotion's `prices`, each checked against its plan's monthly list price when it starts.

    Every key is a plan on sale, and every value a whole number of cents of
    at least 100, below the plan's monthly price, and at most
    `MOST_PERCENT_OFF` off it, the same ceiling a percent off has. The
    prices are returned in the order the plans are listed.

    Raises:
        OfferRefused: 400 for prices naming no plan or another than one on sale, `plan_ids` naming other
            plans than the prices, or a price out of those bounds.
    """
    prices = body.get("prices")
    listed = [plan["id"] for plan in book.on_sale() if book.current(plan["id"], starts) or book.current(plan["id"], now)]
    if not isinstance(prices, dict) or not prices or not all(isinstance(one, str) and one in listed for one in prices):
        raise refuse(400, "prices names plans on sale, each with its price a month in cents.")
    given = body.get("plan_ids")
    if given is not None and (not isinstance(given, list) or set(given) != set(prices)):
        raise refuse(400, "plan_ids, where given with prices, are exactly the plans prices names.")
    fixed: dict[str, int] = {}
    for plan_id in (one for one in listed if one in prices):
        version = book.current(plan_id, starts) or book.current(plan_id, now)
        assert version is not None
        list_cents = version.monthly_cents
        least = max(100, -(-list_cents * (100 - MOST_PERCENT_OFF) // 100))
        cents = prices[plan_id]
        if (
            isinstance(cents, bool) or not isinstance(cents, (int, float)) or not float(cents).is_integer()
            or not least <= cents <= list_cents - 1
        ):
            raise refuse(
                400,
                f"prices.{plan_id} is a whole number of cents from {least:,} to {list_cents - 1:,}: below its monthly price of "
                f"{list_cents:,} and at most {MOST_PERCENT_OFF}% off it.",
            )
        fixed[plan_id] = int(cents)
    return fixed


def create_promotion(
    store: Any, catalog: Any, book: OfferBook, margins: dict[str, float], body: dict[str, Any], now: datetime
) -> str:
    """Make a promotion, a percent off (`percent_off`) or a fixed monthly price on each plan (`prices`); its id.

    A fixed-price promotion discounts the first `months` of monthly billing
    alone (`intervals` is `["month"]`), covers exactly the plans its prices
    name (`fixed_prices`), and is held to the cost floor at those prices. A
    percent promotion's row names no `prices`, so it is written as before on
    a database without them.

    Raises:
        OfferRefused: 400 for a field out of bounds, or neither or both of `percent_off` and `prices`; 409 for
            an overlap, a gap too short, or below cost without `accept_below_cost`; 503 before the migration, or
            for a fixed price before the fixed-price migration.
    """
    migrated(book)
    name = text_field(body, "name", 1, 80)
    headline = text_field(body, "headline", 1, 40)
    percent = body.get("percent_off")
    if (percent is None) == (body.get("prices") is None):
        raise refuse(400, "A promotion has percent_off or prices, one of the two.")
    if percent is not None:
        if isinstance(percent, bool) or not isinstance(percent, (int, float)) or not 0 < percent <= MOST_PERCENT_OFF:
            raise refuse(400, f"percent_off is above 0 and at most {MOST_PERCENT_OFF}.")
        percent = round(float(percent), 2)
    intervals = body.get("intervals")
    if not isinstance(intervals, list) or not intervals or not set(intervals) <= set(INTERVALS) or len(set(intervals)) != len(intervals):
        raise refuse(400, "intervals is month, year, or both.")
    intervals_ = tuple(one for one in INTERVALS if one in intervals)
    if percent is None and intervals_ != ("month",):
        raise refuse(400, "intervals is month alone for a promotion with prices: a fixed price discounts monthly billing.")
    months = whole(body, "months", 1, 12, optional=True)
    if ("month" in intervals_) != (months is not None):
        raise refuse(400, "months, from 1 to 12, is given exactly when month is among the intervals.")
    plan_ids = known_plans(book, body.get("plan_ids"), required=False) if percent is not None else None
    most = whole(body, "max_redemptions", 1, 10_000_000, optional=True)
    starts, ends = window(body, now)
    prices = None if percent is not None else fixed_prices(book, body, starts, now)
    if prices is not None:
        plan_ids = tuple(prices)
    check_promotion_place(book, plan_ids, intervals_, starts, ends, None)
    accept = bool(body.get("accept_below_cost"))
    floor = cost_floor(catalog, margins)
    for plan_id, interval in sorted(pairs(book, plan_ids, intervals_)):
        version = book.current(plan_id, starts) or book.current(plan_id, now)
        cents = version.period_cents(interval) if version else None
        if version is None or cents is None or (plan_ids is None and not book.plans[plan_id].get("on_sale", True)):
            continue
        per_month = (cents * (1 - percent / 100) if prices is None else prices[plan_id]) / MONTHS[interval]
        if below_cost(per_month, version.credits, floor) and not accept:
            offer = f"{percent:g}% off" if prices is None else f"${prices[plan_id] / 100:,.2f} a month"
            raise refuse(
                409,
                f"Below cost: {plan_id} {interval}ly at {offer} is ${per_month / 100 / version.credits:.5f} a credit, "
                f"under Moody's floor of ${floor:.5f}. Send accept_below_cost to sell it anyway.",
            )
    promotion_id = str(uuid.uuid4())
    seeded(store, catalog, book)
    discount = {"percent_off": percent} if prices is None else {"percent_off": None, "prices": prices}
    write(lambda: store.insert("promotions", {
        "id": promotion_id, "name": name, "headline": headline, **discount, "intervals": list(intervals_),
        "months": months, "plan_ids": None if plan_ids is None else list(plan_ids),
        "new_subscribers_only": bool(body.get("new_subscribers_only")), "max_redemptions": most,
        "starts_at": starts.isoformat(), "ends_at": ends.isoformat(), "ended_at": None, "accepted_below_cost": accept,
    }))
    return promotion_id


def find(items: list[Any], found_id: str, what: str) -> Any:
    """A promotion or a perk of the book by id.

    Raises:
        OfferRefused: 404 for none.
    """
    found = next((one for one in items if one.id == found_id), None)
    if found is None:
        raise refuse(404, f"No such {what}.")
    return found


def moved_window(item: Promotion | Perk, body: dict[str, Any], now: datetime, what: str) -> dict[str, Any]:
    """The `starts_at` and `ends_at` changes a PATCH may make to a promotion's or a perk's window.

    Before it starts, either may move within the creation rules. Once it has
    started, only `ends_at` may move, and only sooner and not into the past.

    Raises:
        OfferRefused: 400 for a time out of bounds; 409 for a start moved once started, or an end moved later.
    """
    changes: dict[str, Any] = {}
    started = item.starts_at <= now
    starts, ends = item.starts_at, item.ends_at
    if "starts_at" in body:
        if started:
            raise refuse(409, f"A {what} that started keeps its start.")
        starts = moment_field(body, "starts_at")
        if starts < now - START_SLACK:
            raise refuse(400, "starts_at is now or later.")
        changes["starts_at"] = starts.isoformat()
    if "ends_at" in body:
        ends = moment_field(body, "ends_at")
        if started and not now <= ends < item.end:
            raise refuse(409, f"A running {what} can only end sooner.")
        changes["ends_at"] = ends.isoformat()
    if not starts < ends <= starts + timedelta(days=MOST_DAYS):
        raise refuse(400, f"ends_at is after starts_at, by at most {MOST_DAYS} days.")
    return changes


def update_promotion(store: Any, book: OfferBook, promotion_id: str, body: dict[str, Any], now: datetime) -> str:
    """Rename a promotion or move its window as `moved_window` allows; its money never changes.

    Raises:
        OfferRefused: 404 for no such promotion; 400 and 409 as `moved_window` and `check_promotion_place`; 503 before the migration.
    """
    migrated(book)
    promotion = find(book.promotions, promotion_id, "promotion")
    changes = moved_window(promotion, body, now, "promotion")
    if "name" in body:
        changes["name"] = text_field(body, "name", 1, 80)
    if "headline" in body:
        changes["headline"] = text_field(body, "headline", 1, 40)
    if "starts_at" in changes or "ends_at" in changes:
        check_promotion_place(
            book, promotion.plan_ids, promotion.intervals, utc(changes.get("starts_at")) or promotion.starts_at,
            utc(changes.get("ends_at")) or promotion.ends_at, promotion.id,
        )
    if changes:
        write(lambda: store.update("promotions", {**changes, "updated_at": now.isoformat()}, id=f"eq.{promotion_id}"))
    return promotion_id


def end_promotion(store: Any, book: OfferBook, promotion_id: str, now: datetime) -> str:
    """End a promotion now: no checkout after this gets it, and every subscription that did keeps it.

    Raises:
        OfferRefused: 404 for no such promotion; 503 before the migration.
    """
    migrated(book)
    promotion = find(book.promotions, promotion_id, "promotion")
    if promotion.end > now:
        write(lambda: store.update("promotions", {"ended_at": now.isoformat(), "updated_at": now.isoformat()}, id=f"eq.{promotion_id}"))
    return promotion_id


def create_perk(store: Any, catalog: Any, book: OfferBook, models: list[CostModel], body: dict[str, Any], now: datetime) -> str:
    """Make a perk on a cost-study model, with its caps; its id.

    The model's endpoints, unit, and label come from the cost study and are
    frozen on the row, with what a unit of its standard job costs Moody
    (`unit_usd`), which keeps the caps cost-aware: a call takes room by its
    units or its cost over that, whichever is more, so the most one account
    can cost is the period's cap at the standard unit cost
    (`Perk.worst_case_usd`).

    Raises:
        OfferRefused: 400 for a model with no cost data or a field out of bounds; 503 before the migration.
    """
    migrated(book)
    name = text_field(body, "name", 1, 80)
    headline = text_field(body, "headline", 1, 48)
    model = next((one for one in models if one.id == body.get("model")), None)
    if model is None:
        raise refuse(400, "No cost data for that model.")
    plan_ids = known_plans(book, body.get("plan_ids"), required=True)
    days = whole(body, "days", 1, MOST_DAYS)
    day_most, period_most = (1000, 30000) if model.unit == "image" else (3600, 108000)
    caps = []
    for cap, most in (("day_cap", day_most), ("period_cap", period_most)):
        value = body.get(cap)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= most:
            raise refuse(400, f"{cap} is above 0 and at most {most:,} {model.unit}s.")
        caps.append(round(float(value), 3))
    if caps[1] < caps[0]:
        raise refuse(400, "period_cap is at least day_cap.")
    starts, ends = window(body, now)
    perk_id = str(uuid.uuid4())
    seeded(store, catalog, book)
    write(lambda: store.insert("perks", {
        "id": perk_id, "name": name, "headline": headline, "model": model.id, "model_label": model.name[:60],
        "endpoints": list(model.endpoints)[:20], "unit": model.unit, "plan_ids": list(plan_ids or ()),
        "new_subscribers_only": bool(body.get("new_subscribers_only")), "days": days, "day_cap": caps[0], "period_cap": caps[1],
        "starts_at": starts.isoformat(), "ends_at": ends.isoformat(), "ended_at": None,
        "unit_usd": max(round(model.standard_job_usd / model.standard_job_units, 6), 0.000001),
    }))
    return perk_id


def update_perk(store: Any, book: OfferBook, perk_id: str, body: dict[str, Any], now: datetime) -> str:
    """Rename a perk or move its claim window as `moved_window` allows.

    Raises:
        OfferRefused: 404 for no such perk; 400 and 409 as `moved_window`; 503 before the migration.
    """
    migrated(book)
    perk = find(book.perks, perk_id, "perk")
    changes = moved_window(perk, body, now, "perk")
    if "name" in body:
        changes["name"] = text_field(body, "name", 1, 80)
    if "headline" in body:
        changes["headline"] = text_field(body, "headline", 1, 48)
    if changes:
        write(lambda: store.update("perks", {**changes, "updated_at": now.isoformat()}, id=f"eq.{perk_id}"))
    return perk_id


def end_perk(store: Any, book: OfferBook, perk_id: str, now: datetime) -> str:
    """Stop a perk's new claims now; a claim made before runs its days, as the page promised.

    Raises:
        OfferRefused: 404 for no such perk; 503 before the migration.
    """
    migrated(book)
    perk = find(book.perks, perk_id, "perk")
    if perk.end > now:
        write(lambda: store.update("perks", {"ended_at": now.isoformat(), "updated_at": now.isoformat()}, id=f"eq.{perk_id}"))
    return perk_id


def save_settings(store: Any, book: OfferBook, models: list[CostModel], body: dict[str, Any], now: datetime) -> dict[str, Any]:
    """Set the showcase models and the pricing page's default interval; the settings as saved.

    Raises:
        OfferRefused: 400 for more than four models, one the cost study does not have, or another interval; 503
            before the migration.
    """
    migrated(book)
    showcase = body.get("showcase")
    known = {model.id for model in models}
    if not isinstance(showcase, list) or len(showcase) > 4 or not all(isinstance(one, str) and one in known for one in showcase):
        raise refuse(400, "showcase lists up to 4 models of the cost study.")
    interval = body.get("default_interval")
    if interval not in INTERVALS:
        raise refuse(400, "default_interval is month or year.")
    saved = {"showcase": list(dict.fromkeys(showcase)), "default_interval": interval}
    write(lambda: store.upsert("offer_settings", {"id": True, **saved, "updated_at": now.isoformat()}, on_conflict="id"))
    return saved


# The admin report


def state_of(item: Promotion | Perk, now: datetime) -> str:
    """Whether a promotion or a perk is `scheduled`, `running`, or `ended`."""
    if now < item.starts_at:
        return "scheduled"
    return "running" if now < item.end else "ended"


def subscribers(store: Any) -> Counter[tuple[str, int, str]]:
    """How many accounts hold each plan, version, and interval now, counting paid, trialing, and past-due plans."""
    try:
        rows = store.every(
            "profiles", plan_status="in.(active,trialing,past_due)", select="plan,plan_version,plan_interval", order="id.asc"
        )
    except httpx.HTTPStatusError:
        return Counter()
    return Counter((row["plan"], row.get("plan_version") or 1, row.get("plan_interval") or "month") for row in rows if row.get("plan"))


def admin_plan(book: OfferBook, plan: dict[str, Any], held: Counter[tuple[str, int, str]], now: datetime) -> dict[str, Any]:
    """A plan with its versions and subscribers, as the admin shows it (`AdminPlan`)."""
    current = book.current(plan["id"], now)
    versions = [
        {
            "version": one.version, "monthly_cents": one.monthly_cents, "annual_cents": one.annual_cents, "credits": one.credits,
            "effective_at": iso(one.effective_at), "stripe": {"month": one.stripe_price_month, "year": one.stripe_price_year},
            "subscribers": held[(plan["id"], one.version, "month")] + held[(plan["id"], one.version, "year")],
        }
        for one in book.versions.get(plan["id"], [])
    ]
    return {
        "id": plan["id"], "name": plan["name"], "blurb": plan.get("blurb", ""), "featured": bool(plan.get("featured")),
        "sort": plan.get("sort", 0), "on_sale": bool(plan.get("on_sale", True)),
        "current_version": current.version if current else None, "versions": versions,
        "subscribers": {
            interval: sum(count for (plan_id, _, held_interval), count in held.items() if plan_id == plan["id"] and held_interval == interval)
            for interval in INTERVALS
        },
    }


def admin_promotion(book: OfferBook, promotion: Promotion, redeemed: list[dict[str, Any]], now: datetime) -> dict[str, Any]:
    """A promotion with its coupons and its redemptions in the period, as the admin shows it (`AdminPromotion`).

    Exactly one of `percent_off` and `prices` is set; `prices` is every price
    the operator gave, including a plan's that no longer discounts it. Each
    Coupon names its plan and its `amount_off` where it is a fixed price's.
    """
    mine = [row for row in redeemed if str(row["promotion_id"]) == promotion.id]
    return {
        "id": promotion.id, "name": promotion.name, "headline": promotion.headline,
        "percent_off": None if promotion.percent_off is None else number(promotion.percent_off),
        "prices": None if promotion.prices is None else dict(promotion.prices),
        "intervals": list(promotion.intervals), "months": promotion.months,
        "plan_ids": None if promotion.plan_ids is None else list(promotion.plan_ids),
        "new_subscribers_only": promotion.new_subscribers_only, "max_redemptions": promotion.max_redemptions,
        "starts_at": iso(promotion.starts_at), "ends_at": iso(promotion.ends_at),
        "ended_at": iso(promotion.ended_at) if promotion.ended_at else None, "accepted_below_cost": promotion.accepted_below_cost,
        "state": state_of(promotion, now),
        "coupons": [
            {"interval": made.interval, "id": coupon, "plan_id": made.plan_id, "amount_off": made.amount_off}
            for coupon, made in book.coupons.items() if made.promotion_id == promotion.id
        ],
        "redemptions": len(mine),
        "discount_cents": sum(int(row.get("discount_cents") or 0) for row in mine),
    }


def admin_perk(perk: Perk, used: list[dict[str, Any]], claims: Counter[str], now: datetime) -> dict[str, Any]:
    """A perk with what it gave in the period, as the admin shows it (`AdminPerk`).

    An account counts as capped where its free units in one UTC day of the
    period reached the day's cap, or its free units in the period reached
    the period's. `worst_case_usd_per_account` is the most one account's
    claim can cost Moody (`Perk.worst_case_usd`).
    """
    mine = [row for row in used if str(row["perk_id"]) == perk.id]
    by_day: Counter[tuple[str, str]] = Counter()
    by_user: Counter[str] = Counter()
    for row in mine:
        units = float(row["units"])
        by_day[(row["user_id"], str(utc(row["created_at"]).date()))] += units  # type: ignore[union-attr]
        by_user[row["user_id"]] += units
    capped = {user for (user, _), units in by_day.items() if units >= perk.day_cap - 1e-9}
    capped |= {user for user, units in by_user.items() if units >= perk.period_cap - 1e-9}
    return {
        "id": perk.id, "name": perk.name, "headline": perk.headline, "model": perk.model, "model_label": perk.model_label,
        "endpoints": list(perk.endpoints), "unit": perk.unit, "plan_ids": list(perk.plan_ids),
        "new_subscribers_only": perk.new_subscribers_only, "days": perk.days, "day_cap": number(perk.day_cap),
        "period_cap": number(perk.period_cap), "starts_at": iso(perk.starts_at), "ends_at": iso(perk.ends_at),
        "ended_at": iso(perk.ended_at) if perk.ended_at else None, "state": state_of(perk, now),
        "claims": claims[perk.id], "uses": len(mine), "units": number(round(sum(by_user.values()), 3)),
        "cost_usd": round(sum(float(row.get("cost_usd") or 0) for row in mine), 6),
        "credits_waived": number(round(sum(float(row.get("credits") or 0) for row in mine), 3)),
        "capped_accounts": len(capped), "unit_usd": perk.unit_usd,
        "worst_case_usd_per_account": perk.worst_case_usd,
    }


def admin_offers(
    store: Any, catalog: Any, book: OfferBook, days: int, now: datetime, preview: dict[str, Any], models: list[CostModel],
    margins: dict[str, float],
) -> dict[str, Any]:
    """The admin's whole view of the offers, with the report figures read over the last `days` (`AdminOffers`)."""
    since = iso(now - timedelta(days=days))

    def period_rows(table: str, **query: str) -> list[dict[str, Any]]:
        try:
            return store.every(table, created_at=f"gte.{since}", order="created_at.asc", **query)
        except httpx.HTTPStatusError as error:
            if missing_table(error):
                return []
            raise

    held = subscribers(store)
    redeemed = period_rows("promotion_redemptions")
    used = period_rows("perk_usage")
    try:
        claimed = store.every("perk_claims", started_at=f"gte.{since}", select="perk_id,started_at", order="started_at.asc")
    except httpx.HTTPStatusError as error:
        if not missing_table(error):
            raise
        claimed = []
    claims = Counter(str(row["perk_id"]) for row in claimed)
    try:
        pending = store.every("plan_grants", granted_at="is.null", voided_at="is.null", select="credits", order="id.asc")
        granted = store.every("plan_grants", granted_at=f"gte.{since}", select="credits", order="id.asc")
    except httpx.HTTPStatusError as error:
        if not missing_table(error):
            raise
        pending, granted = [], []
    return {
        "days": days,
        "now": iso(now),
        "migrated": book.migrated,
        "credit_usd": catalog.credit_usd,
        "cost_floor_usd_per_credit": round(cost_floor(catalog, margins), 6),
        "plans": [admin_plan(book, plan, held, now) for plan in sorted(book.plans.values(), key=lambda p: (p.get("sort", 0), p["id"]))],
        "promotions": [admin_promotion(book, promotion, redeemed, now) for promotion in reversed(book.promotions)],
        "perks": [admin_perk(perk, used, claims, now) for perk in reversed(book.perks)],
        "settings": {"showcase": list(book.settings.get("showcase", [])), "default_interval": book.settings.get("default_interval", "month")},
        "models": [
            {"id": model.id, "name": model.name, "category": model.category, "unit": model.unit,
             "standard_job_usd": model.standard_job_usd, "standard_job_units": model.standard_job_units, "endpoints": list(model.endpoints)}
            for model in models
        ],
        "annual": {
            "pending_credits": number(round(sum(float(row["credits"]) for row in pending), 3)),
            "granted_credits": number(round(sum(float(row["credits"]) for row in granted), 3)),
        },
        "preview": preview,
    }
