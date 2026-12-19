# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Stripe, as Moody's plans and top-ups reach it: its API over plain HTTP, and what Moody reads of its objects.

There is no Stripe SDK here. Every request goes through `Stripe`, which sends
the secret key, a timeout (`TIMEOUT_SECONDS`), and one pinned API version
(`STRIPE_VERSION`) on every call, so an object reads the same whatever the
account's default version is and whatever version a webhook's event was
rendered in. An event is never read for its contents: the service takes only
the id of its object and retrieves that object here, in this version
(`Sessions.stripe_event`), so the fields below are read where this version
puts them: a subscription's period end on its items, and when it began as
its `start_date`.

Nothing is set up by hand in Stripe's dashboard beyond the keys and the
webhook endpoint:

- Each plan is a Product per interval, with the fixed ids `moody-plan-<id>`
  for its monthly Prices and `moody-annual-<id>` for its annual ones
  (`plan_product`), made the first time each is needed and retrieved after.
  Each version of its money (`offers.Version`) is a Price per interval it is
  sold on, on that interval's Product, found by its lookup key
  (`Version.lookup_key`: the legacy `moody-plan-<id>-<cents>-usd-month` for
  version 1 monthly, so today's subscribers' Prices and Products are the
  ones found, `moody-plan-<id>-v<n>-<interval>` for every other) and made on
  first use (`version_price`). A Price carries `plan`, `plan_version`, and
  `interval` in its metadata, which is what identifies it, never its
  Product, and is never archived, so a subscriber keeps the price they signed
  up at.
- A promotion is a Coupon per interval (`promotion_coupon`), made the first
  time a checkout needs it under an id that names it (`coupon_id`) and
  attached to that Checkout by the server alone; promotion codes are never
  allowed. A fixed-price promotion is a Coupon per plan instead, an amount off
  in US dollars (its plan's list price less its promotional price) on that
  plan's monthly Product alone. A Coupon applies to its interval's Products alone
  (`applies_to[products]`). That is what keeps a monthly promotion off an
  annual Price: Stripe keeps a subscription's discount across a switch of
  Price and, for a `repeating` Coupon, applies it to every invoice made
  within its months, "the entire year if the subscription renews within the
  window" (https://docs.stripe.com/billing/subscriptions/coupons.md), but only
  to lines of the Products it applies to. A subscriber who switches to the
  other interval, or to a plan the promotion does not cover, is billed that
  Price in full, and the discount resumes only on a covered Price within its
  months.
- Each account's Stripe customer is made by the server before its first
  checkout (`Sessions.billing_customer`), with an `Idempotency-Key` named for
  the account, so two first checkouts at once make one customer.
- The customer portal runs on a configuration of its own, made through the API
  (`portal_configuration`): updating the payment method, the invoice history,
  canceling at the end of the period, and switching between the plans'
  current month and year Prices, a switch up at once with its proration
  invoiced, a switch down or to a shorter interval at the end of the period.
  Its metadata holds a fingerprint of everything it is made with
  (`PORTAL_MARK`, `portal_mark`), and it is found again by listing the active
  configurations and matching that fingerprint, so every container finds the
  same one and a new one is made whenever a plan's price or a feature
  changes. Each portal session names it explicitly, so the account's default
  portal settings are never what a person sees.

A plan gives its account credits by the week, never into the balance: the
version of the plan its subscription's Price belongs to says how many
(`offers.Version.week_credits`), which the control plane writes on the
profile while the subscription is under one of `PLAN_STATUSES`
(`Sessions.week_credits`) and the database spends before the balance. So no
invoice grants credits, a monthly and an annual subscription of one version
get the same allowance, and a switch of plans changes it at once, the week's
use kept; only a top-up adds credits, once per checkout. The weeks are
counted from when the subscription began (`plan_state`'s `plan_started_at`,
Stripe's `start_date`). A refund or a dispute made in Stripe moves no credits:
it is recorded and logged for the operator, who adjusts the balance by hand
(`Sessions.settle_payment_reversal`).

A webhook's signature is checked as Stripe documents it (`signed`): the `t`
timestamp and every `v1` signature of the `Stripe-Signature` header, an
HMAC-SHA256 of `<t>.<body>` under the endpoint's secret, any `v1` matching
(two are sent while a rolled secret is still active), within five minutes.
Test and live mode are separate accounts as far as the API is concerned, and
an endpoint's signing secret belongs to one of them, so the secret key's mode,
read from its prefix (`key_livemode`), is what an event's `livemode` is held
against.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

import httpx

from offers import Promotion, Version

API = "https://api.stripe.com"
# The one API version every request is made in; the fields this module reads are where this version puts them
STRIPE_VERSION = "2026-11-18.endive"
# The longest one request to Stripe may take, from connecting to the last byte of its answer
TIMEOUT_SECONDS = 20.0
# How far a webhook's signed timestamp may be from now, as Stripe's own libraries allow by default
SIGNATURE_TOLERANCE_SECONDS = 300
# The subscription statuses under which an account has its plan, and those under which it may also top up
PLAN_STATUSES = ("active", "trialing", "past_due")
TOP_UP_STATUSES = ("active", "trialing")
# The subscription statuses under which an account may not check out another plan: its plan, or one awaiting payment
HELD_STATUSES = (*PLAN_STATUSES, "incomplete", "unpaid")
# The days of an allowance's week, which the database counts its weeks in as well (`moody_week_start`)
WEEK_DAYS = 7
# The billing intervals a plan is sold on
INTERVALS = ("month", "year")
# The prefix of every Coupon Moody makes for a promotion (`coupon_id`)
MOODY_COUPON_PREFIX = "moody-promo-"
# How long past a promotion's end its Coupon may still be redeemed: longer than a Checkout opened before the end lasts
COUPON_GRACE_SECONDS = 3600
# The path an invoice is retrieved from, whose events are read only for the mail they may send (`Sessions.settle_invoice`)
INVOICES = "/v1/invoices"
# What the webhook settles, each by the path its object is retrieved from: the events Stripe's endpoint must send, which
# the admin sync checks against the account's endpoints (`Sessions.sync_stripe_offers`), and the README lists
EVENT_OBJECTS = {
    "checkout.session.completed": "/v1/checkout/sessions",
    "checkout.session.async_payment_succeeded": "/v1/checkout/sessions",
    "customer.subscription.created": "/v1/subscriptions",
    "customer.subscription.updated": "/v1/subscriptions",
    "customer.subscription.deleted": "/v1/subscriptions",
    "charge.refunded": "/v1/charges",
    "charge.dispute.created": "/v1/disputes",
    "charge.dispute.closed": "/v1/disputes",
    "invoice.paid": INVOICES,
    "invoice.payment_failed": INVOICES,
}
# The path of Moody's webhook route, by which the sync knows its endpoint among the account's
WEBHOOK_PATH = "/v1/billing/webhook"
# The metadata key of the portal configuration Moody made, whose value fingerprints everything it was made with
PORTAL_MARK = "moody_plans"
# The largest webhook body taken; an event Stripe sends is a few kilobytes
WEBHOOK_LIMIT_BYTES = 1024 * 1024
# How long a plan's Checkout stays payable: Stripe's shortest, 30 minutes from when its clock makes the session, and a
# minute more so the request's time and a clock running behind Stripe's are not refused as too soon
CHECKOUT_LIFETIME_SECONDS = 31 * 60
# The secret and restricted key prefixes of each mode; a publishable key is neither, and is never the secret key
LIVE_KEY_PREFIXES = ("sk_live_", "rk_live_")
TEST_KEY_PREFIXES = ("sk_test_", "rk_test_")
# Anything shaped like an email address in Stripe's error message, which can echo the customer's
EMAIL_SHAPED = re.compile(r"[^\s'\"<>]+@[^\s'\"<>]+")


class CouponSpent(Exception):
    """A promotion's Coupon that Stripe no longer holds valid: its redemption limit or its `redeem_by` is spent."""


def key_livemode(key: str) -> bool | None:
    """Whether a secret or restricted key is live mode's, test mode's (`False`), or neither (`None`)."""
    if key.startswith(LIVE_KEY_PREFIXES):
        return True
    if key.startswith(TEST_KEY_PREFIXES):
        return False
    return None


class StripeError(Exception):
    """A request Stripe refused or did not answer, with its HTTP status (0 where none came back).

    It keeps what the operator needs to find the request in Stripe's
    request log and to see why it failed: the method and path called (no
    query), and from Stripe's answer its `error.type`, `code`, `param`, and
    `message`, and the `Request-Id` header. None of these carries the key or
    the request's body; the message can quote a parameter's value, so
    anything in it shaped like an email address is masked. The message is
    for the operator's log (`Sessions.stripe_refusal` logs it once); what a
    person reads is the service's own sentence, never Stripe's body.
    """

    def __init__(
        self,
        status: int,
        method: str,
        path: str,
        reason: str,
        error: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> None:
        error = error or {}
        self.status = status
        self.method = method
        self.path = path
        self.type = error.get("type")
        self.code = error.get("code")
        self.param = error.get("param")
        message = error.get("message")
        self.detail = EMAIL_SHAPED.sub("<email>", message) if isinstance(message, str) else None
        self.request_id = request_id
        super().__init__(
            f"{method} {path}: {reason} (status {status}, type {self.type}, code {self.code}, "
            f"param {self.param}, request {request_id}): {self.detail}"
        )


def plan_product(plan_id: str, interval: str = "month") -> str:
    """The id of a plan's Product for an interval, the same in every container and every deploy.

    The monthly one keeps the id the Prices before versions are on, so they
    are never moved; the annual one is apart from it, so a Coupon can name
    one interval's Products alone (`Stripe.promotion_coupon`).
    """
    return f"moody-plan-{plan_id}" if interval == "month" else f"moody-annual-{plan_id}"


def signed(payload: bytes, header: str, secret: str, now: float | None = None) -> bool:
    """Whether a webhook's body carries a valid `v1` signature under the secret, made in the last five minutes."""
    stamp, signatures = "", []
    for part in header.split(","):
        key, _, value = part.strip().partition("=")
        if key == "t":
            stamp = value
        elif key == "v1":
            signatures.append(value)
    if not stamp.isdigit() or not secret:
        return False
    expected = hmac.new(
        secret.encode(), stamp.encode() + b"." + payload, hashlib.sha256
    ).hexdigest()
    if not any(hmac.compare_digest(expected, signature) for signature in signatures):
        return False
    return (
        abs((time.time() if now is None else now) - int(stamp))
        <= SIGNATURE_TOLERANCE_SECONDS
    )


def stamp(seconds: int | None) -> str | None:
    """A Unix time as Stripe gives one, as the ISO 8601 text the database and the page read."""
    return (
        None
        if seconds is None
        else datetime.fromtimestamp(seconds, timezone.utc).isoformat()
    )


def plan_state(subscription: dict[str, Any]) -> dict[str, Any]:
    """What a profile keeps of a subscription: its plan's id, status, period end, whether it ends there, its Price, and when it began.

    The plan is the one its first item's price names in its metadata, and
    `plan_price` and `plan_interval` are that Price's id and billing
    interval; the service adds the version the Price belongs to. A
    subscription whose status is not one under which the account has its plan
    clears all of it, as does one on a price that names no plan. When it
    began is Stripe's `start_date`, which a switch of plans keeps, so the
    account's weeks reset at the same moment whichever plan it is on.
    """
    items = subscription.get("items", {}).get("data", [])
    price = (items[0].get("price") or {}) if items else {}
    plan = price.get("metadata", {}).get("plan") if isinstance(price, dict) else None
    if subscription.get("status") not in PLAN_STATUSES or not plan:
        return {
            "plan": None,
            "plan_status": None,
            "plan_renews_at": None,
            "plan_ends": False,
            "plan_price": None,
            "plan_interval": None,
            "plan_started_at": None,
        }
    ends = [
        item["current_period_end"] for item in items if item.get("current_period_end")
    ]
    interval = (price.get("recurring") or {}).get("interval")
    return {
        "plan": plan,
        "plan_status": subscription["status"],
        "plan_renews_at": stamp(min(ends) if ends else None),
        "plan_ends": bool(
            subscription.get("cancel_at_period_end") or subscription.get("cancel_at")
        ),
        "plan_price": price.get("id"),
        "plan_interval": interval if interval in INTERVALS else "month",
        "plan_started_at": stamp(subscription.get("start_date")),
    }


@dataclass(frozen=True)
class PriceOffer:
    """What a Stripe Price of a plan is: its plan, version, interval, and amount."""

    plan: str
    version: int
    interval: str
    unit_amount: int


def portal_mark(data: dict[str, Any]) -> str:
    """The fingerprint of a portal configuration: a short hash of every field it is made with but its metadata.

    The fields are hashed in a canonical order, so the same configuration
    has the same mark in every container, and any change to a feature, a
    product, or a price makes another.
    """
    fields = {name: value for name, value in data.items() if not name.startswith("metadata[")}
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:32]


def product_name(name: str, brand: str, interval: str) -> str:
    """What a plan's Product for an interval is called in Checkout, on invoices, and in the portal."""
    return f"{brand} {name}" if interval == "month" else f"{brand} {name} (annual)"


def coupon_id(promotion_id: str, interval: str, attempt: int, plan_id: str | None = None) -> str:
    """The id of a promotion's Coupon for an interval: `moody-promo-<12 hex>-<interval>`, then `-2`, `-3` for replacements.

    A fixed-price promotion's Coupon is one per plan, `moody-promo-<12 hex>-<plan>-month`.
    """
    plan = f"{plan_id}-" if plan_id else ""
    base = f"{MOODY_COUPON_PREFIX}{promotion_id.replace('-', '')[:12]}-{plan}{interval}"
    return base if attempt <= 1 else f"{base}-{attempt}"


def coupon_attempt(known: str) -> int:
    """Which attempt a Coupon id is, by its suffix (`coupon_id`)."""
    tail = known.rsplit("-", 1)[-1]
    return int(tail) if tail.isdigit() else 1


class Stripe:
    """Stripe's API, each request in the pinned version and bounded by the timeout.

    `transport` stands in for the network in a test (`scripted_stripe.py`).
    What it learns that does not change (a version's Price, what a Price is,
    the portal's configuration) it keeps for the life of the process.
    """

    def __init__(self, key: str, transport: httpx.BaseTransport | None = None) -> None:
        self.http = httpx.Client(
            base_url=API,
            auth=(key, ""),
            headers={"Stripe-Version": STRIPE_VERSION},
            timeout=TIMEOUT_SECONDS,
            transport=transport,
        )
        self._prices: dict[str, dict[str, Any]] = {}
        self._price_objects: dict[str, dict[str, Any]] = {}
        self._portal: dict[str, str] = {}

    def request(
        self,
        method: str,
        path: str,
        data: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """One call, answered with its JSON object; a query for `GET`, a form body otherwise.

        `idempotency_key` goes in the `Idempotency-Key` header, under which
        Stripe answers every repeat of a request with what the first made.

        Raises:
            StripeError: Stripe answered with an error status or a body that is not JSON (a proxy's page), or did
                not answer within the timeout.
        """
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        try:
            if method == "GET":
                response = self.http.get(path, params=data)
            else:
                response = self.http.request(method, path, data=data, headers=headers)
        except httpx.HTTPError as failed:
            raise StripeError(0, method, path, type(failed).__name__) from failed
        try:
            body = response.json() if response.content else {}
        except ValueError:
            body = None
        if response.status_code >= 400 or not isinstance(body, dict):
            error = (body or {}).get("error")
            raise StripeError(
                response.status_code,
                method,
                path,
                "refused" if isinstance(error, dict) else "not a Stripe answer",
                error if isinstance(error, dict) else None,
                response.headers.get("request-id"),
            )
        return body

    def get(self, path: str, **query: Any) -> dict[str, Any]:
        """Retrieve an object or a list."""
        return self.request("GET", path, query or None)

    def post(
        self, path: str, data: dict[str, Any], idempotency_key: str | None = None
    ) -> dict[str, Any]:
        """Create or change an object, once however often it is sent where an `idempotency_key` is given."""
        return self.request("POST", path, data, idempotency_key)

    def price_offer(self, price_id: str) -> dict[str, Any]:
        """A Price as the offers resolve it: its `unit_amount`, `recurring`, `lookup_key`, and `metadata`, read once per process."""
        if price_id not in self._price_objects:
            found = self.get(f"/v1/prices/{price_id}")
            self._price_objects[price_id] = {
                name: found.get(name) for name in ("id", "unit_amount", "recurring", "lookup_key", "metadata", "product")
            }
        return self._price_objects[price_id]

    def version_price(self, version: Version, interval: str, plan_name: str, brand: str) -> dict[str, Any]:
        """A plan version's Price for an interval, found by its lookup key or made with its Product.

        A Price is made once for its key in every container: the create
        carries `Idempotency-Key: moody-price-<lookup key>`, and where another
        container made it first the lookup key is taken and the Price is
        listed again. Version 1 monthly keeps the legacy key, so the Price
        today's subscribers pay is the one found.

        Raises:
            StripeError: Stripe did not find or make it.
            ValueError: The version is not sold on that interval.
        """
        key = version.lookup_key(interval)
        if key in self._prices:
            return self._prices[key]
        amount = version.period_cents(interval)
        if amount is None:
            raise ValueError(f"{version.plan_id} v{version.version} is not sold by the {interval}")
        found = self.get("/v1/prices", **{"lookup_keys[]": [key], "limit": 1})["data"]
        if not found:
            product = self.plan_product(version.plan_id, plan_name, brand, interval)
            data = {
                "product": product,
                "currency": "usd",
                "unit_amount": amount,
                "recurring[interval]": interval,
                "lookup_key": key,
                "metadata[plan]": version.plan_id,
                "metadata[plan_version]": str(version.version),
                "metadata[interval]": interval,
                "nickname": f"{plan_name} v{version.version} {'annual' if interval == 'year' else 'monthly'}",
            }
            try:
                found = [self.post("/v1/prices", data, idempotency_key=f"moody-price-{key}")]
            except StripeError:
                # Another container made it first, and the lookup key is taken by its Price
                found = self.get("/v1/prices", **{"lookup_keys[]": [key], "limit": 1})["data"]
                if not found:
                    raise
        self._prices[key] = found[0]
        return found[0]

    def plan_product(self, plan_id: str, name: str, brand: str, interval: str = "month") -> str:
        """The id of a plan's Product for an interval (`plan_product`), made with that id where Stripe has none yet."""
        product = plan_product(plan_id, interval)
        try:
            return self.get(f"/v1/products/{product}")["id"]
        except StripeError as missing:
            if missing.status != 404:
                raise
        data = {"id": product, "name": product_name(name, brand, interval), "metadata[plan]": plan_id}
        if interval != "month":
            data["metadata[interval]"] = interval
        try:
            return self.post("/v1/products", data)["id"]
        except StripeError:
            # Another container made it between the two calls
            return self.get(f"/v1/products/{product}")["id"]

    def rename_product(self, plan_id: str, name: str, brand: str, interval: str = "month") -> None:
        """Rename a plan's Product for an interval to the plan's name, as Checkout, invoices, and the portal show it."""
        self.post(f"/v1/products/{plan_product(plan_id, interval)}", {"name": product_name(name, brand, interval)})

    def promotion_coupon(
        self, promotion: Promotion, interval: str, products: list[str], known: str | None, remaining: int | None,
        plan_id: str | None = None, amount_off: int | None = None,
    ) -> str:
        """The id of a Coupon for a promotion on an interval: the one last made, else a new one.

        Where `known` is given, Stripe holds it valid, and it applies to every
        Product in `products` (and, for a fixed price, takes `amount_off`
        off), it is the answer. One Stripe no longer holds valid is never
        replaced: its redemption limit or its `redeem_by` is spent, and a new
        Coupon would start a fresh limit, so `CouponSpent` is raised instead.
        A new Coupon is made where Stripe has no `known` (404: deleted in the
        dashboard), where it applies to fewer Products than the promotion now
        covers (a plan put on sale since), or where it takes another amount
        off than `amount_off` (its plan's list price changed), under the next
        id (`coupon_id`), with the promotion's percent, or `amount_off` cents
        in US dollars for a fixed price's on its `plan_id`, its duration (its
        months of monthly billing, or the first annual invoice), `products`,
        `redeem_by` an hour past the promotion's end (`COUPON_GRACE_SECONDS`,
        longer than an open Checkout lasts), and `remaining` as its redemption
        limit: what the promotion's limit leaves after the redemptions
        recorded so far. The create carries `Idempotency-Key:
        moody-coupon-<coupon id>`; an id already taken is read, used where it
        is valid, covers `products`, and takes `amount_off`, and passed over
        otherwise.

        Raises:
            CouponSpent: Stripe holds `known` and it is no longer valid.
            StripeError: Stripe did not read or make one.
        """
        attempt = 1
        wanted = set(products)

        def fits(found: dict[str, Any]) -> bool:
            covered = wanted <= set((found.get("applies_to") or {}).get("products") or [])
            return covered and (amount_off is None or (found.get("amount_off"), found.get("currency")) == (amount_off, "usd"))

        if known:
            try:
                found = self.get(f"/v1/coupons/{known}")
            except StripeError as missing:
                if missing.status != 404:
                    raise
            else:
                if not found.get("valid"):
                    raise CouponSpent(known)
                if fits(found):
                    return known
            attempt = coupon_attempt(known) + 1
        last: StripeError | None = None
        for tried in range(attempt, attempt + 5):
            made_id = coupon_id(promotion.id, interval, tried, plan_id)
            data: dict[str, Any] = {
                "id": made_id,
                "applies_to[products][]": products,
                "redeem_by": str(int(promotion.end.timestamp()) + COUPON_GRACE_SECONDS),
                "name": promotion.headline[:40],
                "metadata[moody_promotion]": promotion.id,
                "metadata[interval]": interval,
            }
            if amount_off is None:
                data["percent_off"] = f"{promotion.percent_off:g}"
            else:
                data |= {"amount_off": str(amount_off), "currency": "usd", "metadata[plan]": plan_id or ""}
            if interval == "month":
                data |= {"duration": "repeating", "duration_in_months": str(promotion.months or 1)}
            else:
                data["duration"] = "once"
            if remaining is not None:
                data["max_redemptions"] = str(max(remaining, 1))
            try:
                return self.post("/v1/coupons", data, idempotency_key=f"moody-coupon-{made_id}")["id"]
            except StripeError as failed:
                last = failed
                try:
                    found = self.get(f"/v1/coupons/{made_id}")
                except StripeError:
                    raise failed from None
                if found.get("valid") and fits(found):
                    return made_id
        assert last is not None
        raise last

    def webhook_endpoints(self) -> list[dict[str, Any]]:
        """The account's enabled webhook endpoints that send to Moody's route (`WEBHOOK_PATH`), each as Stripe lists it.

        Stripe lists an account's endpoints with the events each sends
        (`enabled_events`, `*` for every event) and whether it is `enabled`
        (https://docs.stripe.com/api/webhook_endpoints/list.md); the first
        hundred are read, more than an account keeps.

        Raises:
            StripeError: Stripe did not list them, as for a restricted key without the webhook endpoints' read.
        """
        listed = self.get("/v1/webhook_endpoints", limit=100)["data"]
        return [
            one for one in listed
            if one.get("status") == "enabled" and urlsplit(str(one.get("url") or "")).path.rstrip("/") == WEBHOOK_PATH
        ]

    def portal_configuration(self, products: list[tuple[str, list[str]]], return_url: str) -> str:
        """The id of the portal configuration Moody uses for these plans' Prices, found by its fingerprint or made.

        Each plan on sale is listed by its monthly Product with its current
        monthly Price and, where it is sold annually, its annual Product with
        its current annual Price: at most ten products, as the portal allows,
        which the offers' admin keeps the plans within
        (`offers.MOST_PORTAL_PRODUCTS`). A switch to a cheaper Price,
        including a longer interval that costs less in the long term
        (`decreasing_item_amount`), or to a shorter interval
        (`shortening_interval`), waits for the end of the period, so a
        switch down never leaves the unused part of a dearer plan as a balance
        that pays the cheaper one's renewals; any other is invoiced at once.
        """
        data: dict[str, Any] = {
            "name": "Moody plans",
            "default_return_url": return_url,
            "features[payment_method_update][enabled]": "true",
            "features[invoice_history][enabled]": "true",
            "features[subscription_cancel][enabled]": "true",
            "features[subscription_cancel][mode]": "at_period_end",
            "features[subscription_update][enabled]": "true",
            "features[subscription_update][default_allowed_updates][]": ["price"],
            "features[subscription_update][proration_behavior]": "always_invoice",
            "features[subscription_update][schedule_at_period_end][conditions][0][type]": "decreasing_item_amount",
            "features[subscription_update][schedule_at_period_end][conditions][1][type]": "shortening_interval",
        }
        for index, (product, prices) in enumerate(products[:10]):
            data[f"features[subscription_update][products][{index}][product]"] = product
            data[f"features[subscription_update][products][{index}][prices][]"] = prices
        mark = portal_mark(data)
        if mark in self._portal:
            return self._portal[mark]
        starting_after: str | None = None
        while True:
            query: dict[str, Any] = {"active": "true", "limit": 100}
            if starting_after:
                query["starting_after"] = starting_after
            page = self.get("/v1/billing_portal/configurations", **query)
            for configuration in page["data"]:
                if (configuration.get("metadata") or {}).get(PORTAL_MARK) == mark:
                    self._portal[mark] = configuration["id"]
                    return configuration["id"]
            if not page.get("has_more") or not page["data"]:
                break
            starting_after = page["data"][-1]["id"]
        data["metadata[" + PORTAL_MARK + "]"] = mark
        made = self.post("/v1/billing_portal/configurations", data)["id"]
        self._portal[mark] = made
        return made

    def invoice_of_payment_intent(self, payment_intent: str) -> str | None:
        """The invoice a PaymentIntent paid, through the invoice's payments, or `None` for a payment no invoice made."""
        found = self.get(
            "/v1/invoice_payments", **{"payment[type]": "payment_intent", "payment[payment_intent]": payment_intent}
        )["data"]
        if not found:
            return None
        invoice = found[0].get("invoice")
        return invoice.get("id") if isinstance(invoice, dict) else invoice
