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

- Each plan of the catalog is a Product of its own, with the fixed id
  `moody-plan-<id>` (`plan_product`), made the first time it is needed and
  retrieved after. Its monthly Price is found by a lookup key that names the
  plan and its amount in cents (`plan_lookup_key`), so a price the catalog
  changes is a new Price under a new key, made on its first use, while the
  subscriptions on the old one keep it. The Price carries the plan's id in its
  metadata, which is how a subscription's plan is read from its price
  (`plan_state`), whichever Price of the plan it is on.
- Each account's Stripe customer is made by the server before its first
  checkout (`Sessions.billing_customer`), with an `Idempotency-Key` named for
  the account, so two first checkouts at once make one customer.
- The customer portal runs on a configuration of its own, made through the API
  (`portal_configuration`): updating the payment method, the invoice history,
  canceling at the end of the period, and switching between the plans' current
  prices, a switch up at once with its proration invoiced, a switch down at the
  end of the period. Its metadata holds a fingerprint of everything it is made
  with (`PORTAL_MARK`, `portal_mark`), and it is found again by listing the
  active configurations and matching that fingerprint, so every container
  finds the same one and a new one is made whenever a plan's price or a
  feature changes. Each portal session names it explicitly, so the account's
  default portal settings are never what a person sees.

A plan gives its account credits by the week, not into the balance: its
weekly allowance is its monthly credits times 12 over 52, rounded to a whole
credit (`week_credits`), which the control plane writes on the profile while
the subscription is under one of `PLAN_STATUSES` and the database spends
before the balance (`Sessions.usage`). So a plan's invoice grants nothing, and
no invoice is settled; only a top-up adds credits, once per checkout. The
weeks are counted from when the subscription began (`plan_state`'s
`plan_started_at`, Stripe's `start_date`). A refund or a dispute made in
Stripe takes no credits back; the operator adjusts the balance.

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
from datetime import datetime, timezone
from typing import Any

import httpx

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
# The weeks of a year and the months they are counted against, which a plan's weekly allowance is its monthly credits over
MONTHS_PER_YEAR = 12
WEEKS_PER_YEAR = 52
# The days of an allowance's week, which the database counts its weeks in as well (`moody_week_start`)
WEEK_DAYS = 7
# What the webhook settles, each by the path its object is retrieved from; Stripe's endpoint sends these and no others
EVENT_OBJECTS = {
    "checkout.session.completed": "/v1/checkout/sessions",
    "checkout.session.async_payment_succeeded": "/v1/checkout/sessions",
    "customer.subscription.created": "/v1/subscriptions",
    "customer.subscription.updated": "/v1/subscriptions",
    "customer.subscription.deleted": "/v1/subscriptions",
}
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


def plan_product(plan: dict[str, Any]) -> str:
    """The id of a plan's Product, the same in every container and every deploy."""
    return f"moody-plan-{plan['id']}"


def plan_cents(plan: dict[str, Any]) -> int:
    """A plan's monthly price in cents."""
    return round(plan["usd"] * 100)


def plan_lookup_key(plan: dict[str, Any]) -> str:
    """The lookup key of a plan's Price at its current amount, which changes when the catalog's price does."""
    return f"moody-plan-{plan['id']}-{plan_cents(plan)}-usd-month"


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


def week_credits(plan: dict[str, Any]) -> int:
    """The credits a plan gives each week: its monthly credits times 12 over 52, to the nearest whole credit.

    This is the one place the allowance is derived. The catalog carries the
    result on each plan as `week_credits` for the site, which imports the
    catalog at its build and never derives it a second time; a test holds
    that copy to this rule. The product of whole credits and 12 is never an
    odd multiple of 26, so the rounding never meets a half.
    """
    return round(plan["credits"] * MONTHS_PER_YEAR / WEEKS_PER_YEAR)


def plan_state(subscription: dict[str, Any]) -> dict[str, Any]:
    """What a profile keeps of a subscription: its plan's id, status, period end, whether it ends there, and when it began.

    The plan is the one its first item's price names in its metadata. A
    subscription whose status is not one under which the account has its plan
    clears all of it, as does one on a price that names no plan. When it
    began is Stripe's `start_date`, which a switch of plans keeps, so the
    account's weeks reset at the same moment whichever plan it is on.
    """
    items = subscription.get("items", {}).get("data", [])
    plan = (
        (items[0].get("price") or {}).get("metadata", {}).get("plan") if items else None
    )
    if subscription.get("status") not in PLAN_STATUSES or not plan:
        return {
            "plan": None,
            "plan_status": None,
            "plan_renews_at": None,
            "plan_ends": False,
            "plan_started_at": None,
        }
    ends = [
        item["current_period_end"] for item in items if item.get("current_period_end")
    ]
    return {
        "plan": plan,
        "plan_status": subscription["status"],
        "plan_renews_at": stamp(min(ends) if ends else None),
        "plan_ends": bool(
            subscription.get("cancel_at_period_end") or subscription.get("cancel_at")
        ),
        "plan_started_at": stamp(subscription.get("start_date")),
    }


def portal_mark(data: dict[str, Any]) -> str:
    """The fingerprint of a portal configuration: a short hash of every field it is made with but its metadata.

    The fields are hashed in a canonical order, so the same configuration
    has the same mark in every container, and any change to a feature, a
    product, or a price makes another.
    """
    fields = {name: value for name, value in data.items() if not name.startswith("metadata[")}
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:32]


class Stripe:
    """Stripe's API, each request in the pinned version and bounded by the timeout.

    `transport` stands in for the network in a test (`scripted_stripe.py`).
    What it learns that does not change (a plan's Price and the portal's
    configuration) it keeps for the life of the process.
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

    def plan_price(self, plan: dict[str, Any], brand: str) -> dict[str, Any]:
        """A plan's monthly Price at its current amount, found by its lookup key or made with its Product."""
        key = plan_lookup_key(plan)
        if key in self._prices:
            return self._prices[key]
        found = self.get("/v1/prices", **{"lookup_keys[]": [key], "limit": 1})["data"]
        if not found:
            product = self.plan_product(plan, brand)
            data = {
                "product": product,
                "currency": "usd",
                "unit_amount": plan_cents(plan),
                "recurring[interval]": "month",
                "lookup_key": key,
                "metadata[plan]": plan["id"],
                "nickname": plan["name"],
            }
            try:
                found = [self.post("/v1/prices", data)]
            except StripeError:
                # Another container made it first, and the lookup key is taken by its Price
                found = self.get("/v1/prices", **{"lookup_keys[]": [key], "limit": 1})[
                    "data"
                ]
                if not found:
                    raise
        self._prices[key] = found[0]
        return found[0]

    def plan_product(self, plan: dict[str, Any], brand: str) -> str:
        """The id of a plan's Product, made with that id where Stripe has none yet."""
        product = plan_product(plan)
        try:
            return self.get(f"/v1/products/{product}")["id"]
        except StripeError as missing:
            if missing.status != 404:
                raise
        try:
            return self.post(
                "/v1/products",
                {
                    "id": product,
                    "name": f"{brand} {plan['name']}",
                    "metadata[plan]": plan["id"],
                },
            )["id"]
        except StripeError:
            # Another container made it between the two calls
            return self.get(f"/v1/products/{product}")["id"]

    def portal_configuration(
        self, prices: list[dict[str, Any]], return_url: str
    ) -> str:
        """The id of the portal configuration Moody uses for these plan prices, found by its fingerprint or made.

        A switch to a cheaper plan waits for the end of the period
        (`decreasing_item_amount`), so a switch down never leaves the unused
        part of a dearer plan as a balance that pays the cheaper one's
        renewals; a switch up is invoiced at once.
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
        }
        for index, price in enumerate(prices):
            data[f"features[subscription_update][products][{index}][product]"] = price[
                "product"
            ]
            data[f"features[subscription_update][products][{index}][prices][]"] = [
                price["id"]
            ]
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
