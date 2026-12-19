# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A stand-in for Stripe, for tests: products, prices, customers, Checkout, subscriptions, invoices, and the portal.

A real `billing.Stripe` is handed it as its transport (`ScriptedStripe.transport`),
so what is tested is the client's own requests and its reading of Stripe's
answers. It keeps every object in memory and answers the calls the control
plane makes, shaped as the pinned API version (`billing.STRIPE_VERSION`) shapes
them: a subscription's period on its items, an invoice's subscription under
`parent.subscription_details`, and a line's price under
`pricing.price_details`. A request in any other version, or without the key,
is refused as Stripe refuses it, and so are the shapes Stripe's reference
refuses: Checkout given both `customer` and `customer_email`, or
`customer_creation` in subscription mode; a lookup key already taken; a portal
configuration whose plans' updates are not prices of their own products; and a
portal flow that confirms a price its configuration does not offer; and a
Checkout whose `expires_at` is less than 30 minutes or more than a day out. A
customer made with an `Idempotency-Key` is made once for that key, and the
same customer is the answer to every later request carrying it. Checkout
Sessions are listed by customer and status, and an open one can be expired,
after which it can no longer be paid. Every answer carries a `Request-Id`
header, as Stripe's do.

A customer has a balance, in cents, as Stripe keeps one: an invoice whose
total is below nothing is paid and leaves what it owes the customer on the
balance, and a later invoice is paid from that balance first, so its
`amount_paid` is what was collected beyond it (`invoice`).

What a person does on Stripe's pages, and what Stripe does on its own, are
the test's to drive: `pay` completes a Checkout (making the customer where it
names none, and for a plan the subscription and its paid first invoice; a
top-up paid by a delayed method completes unpaid, and `payment_clears` then
pays it), `renew` starts a subscription's next period with a paid invoice,
`switch` moves a subscription to another price as the portal's configuration
says (a decrease waits for the period's end where the configuration schedules
one there, and anything else is invoiced at once with its proration),
`cancel_at_period_end` and `end` cancel one, `fail` renews one on a declined
card into an `open` invoice after one attempt and `retry` attempts that
invoice again, and `event` is the body of the
webhook event that reports an object, in test mode as `KEY` is unless said
otherwise, signed by `signature`. Every request is
kept (`requests`), each with its form (`form`).

Plans are billed by the month or the year, as their Price recurs. A Checkout
may carry a Coupon (`discounts[0][coupon]`), which its subscription keeps as
Stripe documents a coupon's duration
(https://docs.stripe.com/billing/subscriptions/coupons.md#coupon-duration):
`once` discounts the next invoice; `repeating` discounts every invoice made
within its months of the moment it was applied, whatever Price the
subscription is on by then, so a yearly Price that renews inside the window is
discounted for its whole year; `forever` discounts every one. On each invoice
it takes its percent off every line of a Product in its `applies_to`, or its
amount off those lines together, never more than they come to (`discounted`),
and off no other (https://docs.stripe.com/billing/subscriptions/coupons.md: "If you
configure a coupon to apply to specific products and a subscription doesn't
have any applicable products, no discount is applied"), which is the only
thing that keeps a discount on the Prices it was made for. A Checkout asking for terms of service consent is
refused unless the account has a terms URL (`terms_of_service`), as Stripe
refuses it. An invoice's lines carry `subtotal`, `period`, `discount_amounts`,
and `discounts`, a tax at `tax_percent` on top, and its discounts and its
lines' are ids unless the request expands them (`expand[]`). A Price or a
Coupon made with an `Idempotency-Key` is made once for that key. `switch`
follows both of the portal's conditions (`decreasing_item_amount`, by the
Prices' amounts over a year, and `shortening_interval`), a scheduled switch
holding a subscription schedule until the renewal carries it out, and a switch
of interval starts a new period at once. `refund` refunds an invoice's
payment in full, or the amount given, which leaves the Charge's `refunded`
false and says what was returned in `amount_refunded`, as a partial refund
does (https://docs.stripe.com/api/charges/object.md: `refunded` is "Whether the
charge has been fully refunded. If the charge is only partially refunded, this
attribute will still be false"); `dispute` opens a Dispute in
`needs_response`, and `close_dispute` closes it `won` or `lost`, the statuses
`charge.dispute.closed` reports (https://docs.stripe.com/api/disputes/object.md);
each is read back through the invoice's payments. The account's webhook
endpoints are listed with the events each sends (`webhook_events`, every event
Moody settles unless a test says otherwise), as
https://docs.stripe.com/api/webhook_endpoints/list.md lists them.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import itertools
import json
import time
from typing import Any
from urllib.parse import parse_qsl

import httpx

from billing import EVENT_OBJECTS, STRIPE_VERSION

KEY = "sk_test_scripted"
WEBHOOK_SECRET = "whsec_scripted"
# When the first period of every subscription starts, and how long a period is
START = 1_796_083_200
MONTH = 30 * 24 * 3600
YEAR = 365 * 24 * 3600
PERIODS = {"month": MONTH, "year": YEAR}
# How soon and how late a Checkout Session may expire, from when it is made
CHECKOUT_SHORTEST = 30 * 60
CHECKOUT_LONGEST = 24 * 3600


def form(request: httpx.Request) -> dict[str, Any]:
    """A request's parameters, from its query or its form body: `name[]` keys as lists, others as text."""
    pairs = parse_qsl(
        request.content.decode()
        if request.method != "GET"
        else request.url.query.decode(),
        keep_blank_values=True,
    )
    found: dict[str, Any] = {}
    for key, value in pairs:
        if key.endswith("[]"):
            found.setdefault(key, []).append(value)
        else:
            found[key] = value
    return found


def refusal(
    status: int, code: str, message: str, param: str | None = None
) -> httpx.Response:
    """An error as Stripe answers one, naming the parameter it is about where there is one."""
    error = {"type": "invalid_request_error", "code": code, "message": message}
    if param is not None:
        error["param"] = param
    return httpx.Response(status, json={"error": error})


class ScriptedStripe:
    """Stripe's objects and API as a transport, with what each call was sent kept for the test to read."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.products: dict[str, dict[str, Any]] = {}
        self.prices: dict[str, dict[str, Any]] = {}
        self.customers: dict[str, dict[str, Any]] = {}
        self.checkouts: dict[str, dict[str, Any]] = {}
        self.subscriptions: dict[str, dict[str, Any]] = {}
        self.invoices: dict[str, dict[str, Any]] = {}
        self.configurations: dict[str, dict[str, Any]] = {}
        self.portal_sessions: list[dict[str, Any]] = []
        self.coupons: dict[str, dict[str, Any]] = {}
        self.schedules: dict[str, dict[str, Any]] = {}
        self.charges: dict[str, dict[str, Any]] = {}
        self.disputes: dict[str, dict[str, Any]] = {}
        # The customer each `Idempotency-Key` made
        self.idempotent: dict[str, str] = {}
        # Each subscription's discount, and how many more invoices it takes (`None` for every one)
        self.discounts: dict[str, dict[str, Any]] = {}
        # The invoice each PaymentIntent paid
        self.payments: dict[str, str] = {}
        # The Price or Coupon each `Idempotency-Key` made
        self.made: dict[str, dict[str, Any]] = {}
        # Whether the account has a terms of service URL, without which Checkout takes no consent to terms
        self.terms_of_service = False
        # A tax on every invoice, in percent of what is left after discounts
        self.tax_percent = 0
        # The events the account's webhook endpoint sends, to Moody's webhook route
        self.webhook_events: list[str] = list(EVENT_OBJECTS)
        self.ids = itertools.count(1)
        self.transport = httpx.MockTransport(self.answer)

    def new_id(self, prefix: str) -> str:
        return f"{prefix}_{next(self.ids):06d}"

    def answer(self, request: httpx.Request) -> httpx.Response:
        response = self.route(request)
        response.headers.setdefault("Request-Id", f"req_{next(self.ids):06d}")
        return response

    def route(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("stripe-version") != STRIPE_VERSION:
            return refusal(
                400, "invalid_version", "Requests are made in the pinned version."
            )
        if (
            request.headers.get("authorization")
            != "Basic " + base64.b64encode(f"{KEY}:".encode()).decode()
        ):
            return refusal(401, "api_key_invalid", "Invalid API Key provided.")
        parts = request.url.path.strip("/").split("/")
        sent = form(request)
        route = (
            request.method,
            "/".join(parts[1:3])
            if parts[1] in ("checkout", "billing_portal")
            else parts[1],
        )
        if parts[-1] == "expire" and route[1] == "checkout/sessions":
            route = (request.method, "checkout/sessions/expire")
        depth = 3 if parts[1] in ("checkout", "billing_portal") else 2
        found_id = parts[depth] if len(parts) > depth else None
        handlers = {
            ("GET", "products"): self.get_product,
            ("POST", "products"): self.create_product,
            ("GET", "prices"): self.get_prices,
            ("POST", "prices"): self.create_price,
            ("GET", "coupons"): self.get_coupon,
            ("POST", "coupons"): self.create_coupon,
            ("GET", "subscription_schedules"): self.get_schedule,
            ("GET", "charges"): self.get_charge,
            ("GET", "disputes"): self.get_dispute,
            ("GET", "invoice_payments"): self.get_invoice_payments,
            ("GET", "webhook_endpoints"): self.get_webhook_endpoints,
            ("POST", "checkout/sessions"): self.create_checkout,
            ("GET", "checkout/sessions"): self.get_checkout,
            ("POST", "checkout/sessions/expire"): self.expire_checkout,
            ("GET", "subscriptions"): self.get_subscriptions,
            ("GET", "invoices"): self.get_invoices,
            ("GET", "billing_portal/configurations"): self.get_configurations,
            ("POST", "billing_portal/configurations"): self.create_configuration,
            ("POST", "billing_portal/sessions"): self.create_portal_session,
        }
        handler = handlers.get(route)
        if route == ("POST", "customers"):
            return self.create_customer(sent, request.headers.get("idempotency-key"))
        if route == ("POST", "products") and found_id is not None:
            handler = self.update_product
        key = request.headers.get("idempotency-key")
        if route in (("POST", "prices"), ("POST", "coupons")) and key:
            if key in self.made:
                return httpx.Response(200, json=self.made[key])
            response = handler(found_id, sent) if handler else refusal(404, "resource_missing", "No such route.")
            if response.status_code == 200:
                self.made[key] = response.json()
            return response
        if handler is None:
            return refusal(
                404,
                "resource_missing",
                f"Unrecognized request URL ({request.method}: {request.url.path}).",
            )
        return handler(found_id, sent)

    @staticmethod
    def listing(rows: list[dict[str, Any]], limit: str | None) -> httpx.Response:
        count = int(limit or 10)
        return httpx.Response(
            200,
            json={
                "object": "list",
                "data": rows[:count],
                "has_more": len(rows) > count,
            },
        )

    @staticmethod
    def one(
        table: dict[str, dict[str, Any]], found_id: str | None, kind: str
    ) -> httpx.Response:
        if found_id not in table:
            return refusal(404, "resource_missing", f"No such {kind}: '{found_id}'")
        return httpx.Response(200, json=table[found_id])

    # Products and prices

    def get_product(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        return self.one(self.products, found_id, "product")

    def create_product(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        product_id = sent.get("id") or self.new_id("prod")
        if product_id in self.products:
            return refusal(400, "resource_already_exists", "Product already exists.")
        if not sent.get("name"):
            return refusal(400, "parameter_missing", "Missing required param: name.")
        self.products[product_id] = {
            "id": product_id,
            "object": "product",
            "active": True,
            "name": sent["name"],
            "metadata": {
                key[9:-1]: value
                for key, value in sent.items()
                if key.startswith("metadata[")
            },
        }
        return httpx.Response(200, json=self.products[product_id])

    def update_product(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        if found_id not in self.products:
            return refusal(404, "resource_missing", f"No such product: '{found_id}'")
        if "name" in sent:
            self.products[found_id]["name"] = sent["name"]
        return httpx.Response(200, json=self.products[found_id])

    def get_prices(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        if found_id is not None:
            return self.one(self.prices, found_id, "price")
        keys = sent.get("lookup_keys[]", [])
        rows = [
            price
            for price in reversed(self.prices.values())
            if price["active"] and (not keys or price["lookup_key"] in keys)
        ]
        return self.listing(rows, sent.get("limit"))

    def create_price(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        if sent.get("product") not in self.products:
            return refusal(400, "resource_missing", "No such product.")
        if sent.get("recurring[interval]") not in PERIODS:
            return refusal(400, "parameter_invalid", "A plan's price recurs by the month or the year.")
        if sent.get("currency") != "usd" or not sent.get("unit_amount", "").isdigit():
            return refusal(
                400, "parameter_invalid", "A price has a currency and an amount."
            )
        key = sent.get("lookup_key")
        if key and any(price["lookup_key"] == key for price in self.prices.values()):
            return refusal(
                400,
                "lookup_key_already_exists",
                "A price with this lookup key already exists.",
            )
        price_id = self.new_id("price")
        self.prices[price_id] = {
            "id": price_id,
            "object": "price",
            "active": True,
            "currency": "usd",
            "lookup_key": key,
            "metadata": {
                name[9:-1]: value
                for name, value in sent.items()
                if name.startswith("metadata[")
            },
            "nickname": sent.get("nickname"),
            "product": sent["product"],
            "type": "recurring",
            "recurring": {
                "interval": sent.get("recurring[interval]"),
                "interval_count": 1,
                "usage_type": "licensed",
            },
            "unit_amount": int(sent["unit_amount"]),
        }
        return httpx.Response(200, json=self.prices[price_id])

    # Coupons

    def get_coupon(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        return self.one(self.coupons, found_id, "coupon")

    def create_coupon(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        """A Coupon, refused as Stripe refuses one.

        It has exactly one of a percent off, above 0 and at most 100, and an
        amount off, a positive whole number of cents that needs its
        `currency`; and a duration with its months exactly where it repeats.
        An id taken is refused too.
        """
        coupon_id = sent.get("id") or self.new_id("co")
        if coupon_id in self.coupons:
            return refusal(400, "resource_already_exists", "Coupon already exists.", param="id")
        if ("percent_off" in sent) == ("amount_off" in sent):
            return refusal(400, "parameter_missing", "A coupon has a percent or an amount off.")
        percent: float | None = None
        amount: int | None = None
        if "percent_off" in sent:
            try:
                percent = float(sent["percent_off"])
            except ValueError:
                return refusal(400, "parameter_invalid", "Invalid percent_off.", param="percent_off")
            if not 0 < percent <= 100:
                return refusal(400, "parameter_invalid", "Invalid coupon.", param="percent_off")
        else:
            if not sent["amount_off"].isdigit() or int(sent["amount_off"]) <= 0:
                return refusal(400, "parameter_invalid", "Invalid amount_off.", param="amount_off")
            if not sent.get("currency"):
                return refusal(400, "parameter_missing", "You must pass currency when passing amount_off.", param="currency")
            amount = int(sent["amount_off"])
        duration = sent.get("duration", "once")
        if duration not in ("once", "repeating", "forever"):
            return refusal(400, "parameter_invalid", "Invalid coupon.")
        months = sent.get("duration_in_months")
        if len(sent.get("name", "")) > 40:
            return refusal(400, "parameter_invalid", "A coupon's name is at most 40 characters.", param="name")
        if (duration == "repeating") != (months is not None):
            return refusal(400, "parameter_invalid", "duration_in_months goes with a repeating duration.", param="duration_in_months")
        self.coupons[coupon_id] = {
            "id": coupon_id,
            "object": "coupon",
            "percent_off": percent,
            "amount_off": amount,
            "currency": sent.get("currency") if amount is not None else None,
            "duration": duration,
            "duration_in_months": int(months) if months else None,
            "applies_to": {"products": sent.get("applies_to[products][]", [])},
            "redeem_by": int(sent["redeem_by"]) if sent.get("redeem_by") else None,
            "max_redemptions": int(sent["max_redemptions"]) if sent.get("max_redemptions") else None,
            "times_redeemed": 0,
            "valid": True,
            "name": sent.get("name"),
            "metadata": {
                name[9:-1]: value
                for name, value in sent.items()
                if name.startswith("metadata[")
            },
        }
        return httpx.Response(200, json=self.coupons[coupon_id])

    def delete_coupon(self, coupon_id: str) -> None:
        """The operator deletes a Coupon in Stripe's dashboard: it is no longer found, and no new checkout can carry it."""
        del self.coupons[coupon_id]

    # Customers

    def new_customer(self, email: str | None, metadata: dict[str, str]) -> str:
        """A customer, with nothing on its balance."""
        customer = self.new_id("cus")
        self.customers[customer] = {
            "id": customer,
            "object": "customer",
            "email": email,
            "balance": 0,
            "metadata": metadata,
        }
        return customer

    def create_customer(
        self, sent: dict[str, Any], idempotency_key: str | None
    ) -> httpx.Response:
        """A customer made, or the one an earlier request with the same `Idempotency-Key` made."""
        customer = self.idempotent.get(idempotency_key or "")
        if customer is None:
            customer = self.new_customer(
                sent.get("email"),
                {
                    name[9:-1]: value
                    for name, value in sent.items()
                    if name.startswith("metadata[")
                },
            )
            if idempotency_key:
                self.idempotent[idempotency_key] = customer
        return httpx.Response(200, json=self.customers[customer])

    # Checkout

    def create_checkout(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        mode = sent.get("mode")
        if mode not in ("payment", "subscription") or "success_url" not in sent:
            return refusal(
                400,
                "parameter_missing",
                "A Checkout Session has a mode and a success URL.",
            )
        if "customer" in sent and "customer_email" in sent:
            return refusal(
                400,
                "parameter_invalid",
                "You may only specify one of these parameters: customer, customer_email.",
            )
        if mode == "subscription" and "customer_creation" in sent:
            return refusal(
                400,
                "parameter_invalid",
                "customer_creation can only be used in payment and setup mode.",
            )
        if sent.get("customer") and sent["customer"] not in self.customers:
            return refusal(400, "resource_missing", "No such customer.")
        price = sent.get("line_items[0][price]")
        if mode == "subscription" and price not in self.prices:
            return refusal(400, "resource_missing", "No such price.")
        if (
            mode == "payment"
            and not sent.get("line_items[0][price_data][unit_amount]", "").isdigit()
        ):
            return refusal(400, "parameter_missing", "A payment's line has a price.")
        coupon_id = sent.get("discounts[0][coupon]")
        if coupon_id is not None:
            coupon = self.coupons.get(coupon_id)
            if coupon is None:
                return refusal(400, "resource_missing", f"No such coupon: '{coupon_id}'", param="discounts[0][coupon]")
            if not coupon["valid"]:
                return refusal(400, "coupon_expired", "This coupon is no longer valid.", param="discounts[0][coupon]")
            if sent.get("allow_promotion_codes") == "true":
                return refusal(400, "parameter_invalid", "You may only specify one of these parameters: allow_promotion_codes, discounts.")
        if "consent_collection[terms_of_service]" in sent and not self.terms_of_service:
            return refusal(
                400,
                "parameter_invalid",
                "You cannot collect consent to your terms of service unless a URL is set in the Stripe Dashboard.",
                param="consent_collection[terms_of_service]",
            )
        if len(sent.get("custom_text[submit][message]", "")) > 1200:
            return refusal(400, "parameter_invalid", "Custom text is at most 1200 characters.")
        now = int(time.time())
        expires_at = int(sent.get("expires_at") or now + CHECKOUT_LONGEST)
        if not now + CHECKOUT_SHORTEST <= expires_at <= now + CHECKOUT_LONGEST:
            return refusal(
                400,
                "parameter_invalid",
                "The Checkout Session's expires_at must be between 30 minutes and 24 hours from now.",
                param="expires_at",
            )
        checkout_id = self.new_id("cs_test")
        self.checkouts[checkout_id] = {
            "id": checkout_id,
            "object": "checkout.session",
            "mode": mode,
            "status": "open",
            "payment_status": "unpaid",
            "expires_at": expires_at,
            "created": now,
            "currency": sent.get("line_items[0][price_data][currency]")
            or (self.prices.get(price or "") or {}).get("currency", "usd"),
            "amount_total": int(
                sent.get("line_items[0][price_data][unit_amount]")
                or (self.prices.get(price or "") or {}).get("unit_amount", 0)
            ),
            "client_reference_id": sent.get("client_reference_id"),
            "customer": sent.get("customer"),
            "customer_email": sent.get("customer_email"),
            "subscription": None,
            "invoice": None,
            "total_details": {"amount_discount": 0, "amount_shipping": 0, "amount_tax": 0},
            "metadata": {
                name[9:-1]: value
                for name, value in sent.items()
                if name.startswith("metadata[")
            },
            "success_url": sent["success_url"],
            "cancel_url": sent.get("cancel_url"),
            "url": f"https://checkout.stripe.com/c/pay/{checkout_id}",
            "sent": sent,
        }
        return httpx.Response(200, json=self.public_checkout(checkout_id))

    def public_checkout(self, checkout_id: str) -> dict[str, Any]:
        return {
            key: value
            for key, value in self.checkouts[checkout_id].items()
            if key != "sent"
        }

    def get_checkout(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        if found_id is None:
            rows = [
                self.public_checkout(one["id"])
                for one in reversed(self.checkouts.values())
                if sent.get("customer") in (None, one["customer"])
                and sent.get("status") in (None, one["status"])
            ]
            return self.listing(rows, sent.get("limit"))
        if found_id not in self.checkouts:
            return refusal(
                404, "resource_missing", f"No such checkout.session: '{found_id}'"
            )
        return httpx.Response(200, json=self.public_checkout(found_id))

    def expire_checkout(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        """An open Checkout Session expired, as Stripe expires one; any other is refused."""
        if found_id not in self.checkouts:
            return refusal(
                404, "resource_missing", f"No such checkout.session: '{found_id}'"
            )
        checkout = self.checkouts[found_id]
        if checkout["status"] != "open":
            return refusal(
                400,
                "checkout_session_not_open",
                f"Only open Checkout Sessions can be expired; this one is {checkout['status']}.",
            )
        checkout["status"] = "expired"
        return httpx.Response(200, json=self.public_checkout(found_id))

    # Subscriptions and invoices

    def get_subscriptions(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        if found_id is not None:
            return self.one(self.subscriptions, found_id, "subscription")
        status = sent.get("status")
        rows = [
            one
            for one in reversed(self.subscriptions.values())
            if one["customer"] == sent.get("customer")
            and (
                status == "all"
                or one["status"] == status
                or (status is None and one["status"] != "canceled")
            )
        ]
        return self.listing(rows, sent.get("limit"))

    def get_invoices(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        expand = set(sent.get("expand[]", []))
        if found_id is not None:
            if found_id not in self.invoices:
                return refusal(404, "resource_missing", f"No such invoice: '{found_id}'")
            return httpx.Response(200, json=self.shown(self.invoices[found_id], expand))
        listed = {name[5:] for name in expand if name.startswith("data.")}
        rows = [
            self.shown(one, listed)
            for one in reversed(self.invoices.values())
            if one["customer"] == sent.get("customer")
            and (sent.get("status") in (None, one["status"]))
        ]
        return self.listing(rows, sent.get("limit"))

    def get_invoice_payments(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        """An invoice's payments, listed by the PaymentIntent that made one."""
        intent = sent.get("payment[payment_intent]")
        rows = [
            {
                "id": f"inpay_{pi}",
                "object": "invoice_payment",
                "invoice": invoice_id,
                "status": "paid",
                "payment": {"type": "payment_intent", "payment_intent": pi},
            }
            for pi, invoice_id in self.payments.items()
            if pi == intent
        ]
        return self.listing(rows, sent.get("limit"))

    def get_schedule(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        return self.one(self.schedules, found_id, "subscription_schedule")

    def get_charge(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        return self.one(self.charges, found_id, "charge")

    def get_dispute(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        return self.one(self.disputes, found_id, "dispute")

    def get_webhook_endpoints(self, found_id: str | None, sent: dict[str, Any]) -> httpx.Response:
        """The account's one webhook endpoint, at Moody's route, with the events it sends."""
        endpoint = {
            "id": "we_scripted", "object": "webhook_endpoint", "status": "enabled", "livemode": False,
            "url": "https://api.moody.example/v1/billing/webhook", "enabled_events": list(self.webhook_events),
        }
        return self.listing([endpoint], sent.get("limit"))

    # The customer portal

    def get_configurations(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        rows = [
            one
            for one in self.configurations.values()
            if sent.get("active") != "true" or one["active"]
        ]
        return self.listing(rows, sent.get("limit"))

    def create_configuration(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        products = []
        for index in itertools.count():
            product = sent.get(
                f"features[subscription_update][products][{index}][product]"
            )
            if product is None:
                break
            prices = sent.get(
                f"features[subscription_update][products][{index}][prices][]", []
            )
            if (
                product not in self.products
                or not prices
                or any(self.prices.get(p, {}).get("product") != product for p in prices)
            ):
                return refusal(
                    400,
                    "parameter_invalid",
                    "Each product's prices are prices of that product.",
                )
            products.append({"product": product, "prices": prices})
        if len(products) > 10:
            return refusal(400, "parameter_invalid", "A portal configuration offers at most 10 products.")
        update = sent.get("features[subscription_update][proration_behavior]", "none")
        if update not in ("none", "create_prorations", "always_invoice"):
            return refusal(400, "parameter_invalid", "Invalid proration_behavior.")
        conditions = []
        for index in itertools.count():
            condition = sent.get(
                f"features[subscription_update][schedule_at_period_end][conditions][{index}][type]"
            )
            if condition is None:
                break
            if condition not in ("decreasing_item_amount", "shortening_interval"):
                return refusal(400, "parameter_invalid", "Invalid condition type.")
            conditions.append({"type": condition})
        configuration_id = self.new_id("bpc")
        self.configurations[configuration_id] = {
            "id": configuration_id,
            "object": "billing_portal.configuration",
            "active": True,
            "is_default": False,
            "default_return_url": sent.get("default_return_url"),
            "metadata": {
                name[9:-1]: value
                for name, value in sent.items()
                if name.startswith("metadata[")
            },
            "features": {
                "payment_method_update": {
                    "enabled": sent.get("features[payment_method_update][enabled]")
                    == "true"
                },
                "invoice_history": {
                    "enabled": sent.get("features[invoice_history][enabled]") == "true"
                },
                "subscription_cancel": {
                    "enabled": sent.get("features[subscription_cancel][enabled]")
                    == "true",
                    "mode": sent.get(
                        "features[subscription_cancel][mode]", "at_period_end"
                    ),
                },
                "subscription_update": {
                    "enabled": sent.get("features[subscription_update][enabled]")
                    == "true",
                    "default_allowed_updates": sent.get(
                        "features[subscription_update][default_allowed_updates][]", []
                    ),
                    "proration_behavior": update,
                    "products": products,
                    "schedule_at_period_end": {"conditions": conditions},
                },
            },
        }
        return httpx.Response(200, json=self.configurations[configuration_id])

    def create_portal_session(
        self, found_id: str | None, sent: dict[str, Any]
    ) -> httpx.Response:
        if sent.get("customer") not in self.customers:
            return refusal(400, "resource_missing", "No such customer.")
        configuration = self.configurations.get(sent.get("configuration", ""))
        if configuration is None:
            return refusal(400, "resource_missing", "No such configuration.")
        if sent.get("flow_data[type]") == "subscription_update_confirm":
            subscription = self.subscriptions.get(
                sent.get("flow_data[subscription_update_confirm][subscription]", "")
            )
            update = configuration["features"]["subscription_update"]
            offered = [
                price for product in update["products"] for price in product["prices"]
            ]
            if (
                subscription is None
                or subscription["customer"] != sent["customer"]
                or sent.get("flow_data[subscription_update_confirm][items][0][id]")
                != subscription["items"]["data"][0]["id"]
                or not update["enabled"]
                or sent.get("flow_data[subscription_update_confirm][items][0][price]")
                not in offered
            ):
                return refusal(
                    400,
                    "parameter_invalid",
                    "This update cannot be confirmed in the portal.",
                )
        session = {
            "id": self.new_id("bps"),
            "object": "billing_portal.session",
            "customer": sent["customer"],
            "configuration": configuration["id"],
            "return_url": sent.get("return_url"),
            "url": f"https://billing.stripe.com/p/session/{next(self.ids)}",
            "sent": sent,
        }
        self.portal_sessions.append(session)
        return httpx.Response(
            200, json={key: value for key, value in session.items() if key != "sent"}
        )

    # What a person does on Stripe's pages, and Stripe on its own

    def pay(self, checkout_id: str, delayed: bool = False) -> dict[str, Any]:
        """The person pays a Checkout: its customer is made where it named none, and a plan's subscription starts paid.

        A plan's subscription keeps the Checkout's Coupon, and its first
        invoice's discount is the Checkout's `total_details.amount_discount`.
        A top-up paid by a delayed method (`delayed`), a bank debit, completes
        unpaid, and is paid once the payment clears (`payment_clears`).

        Raises:
            ValueError: the Checkout is not open (expired, or paid already), so Stripe's page takes no payment.
        """
        checkout = self.checkouts[checkout_id]
        if checkout["status"] != "open":
            raise ValueError(f"Checkout {checkout_id} is {checkout['status']}")
        customer = checkout["customer"]
        if customer is None:
            customer = self.new_customer(checkout["customer_email"], {})
        checkout.update(
            customer=customer,
            status="complete",
            payment_status="unpaid"
            if delayed and checkout["mode"] == "payment"
            else "paid",
        )
        if checkout["mode"] == "subscription":
            sent = checkout["sent"]
            subscription_id = self.new_id("sub")
            price = self.prices[sent["line_items[0][price]"]]
            length = PERIODS[price["recurring"]["interval"]]
            self.subscriptions[subscription_id] = {
                "id": subscription_id,
                "object": "subscription",
                "customer": customer,
                "status": "active",
                "start_date": START,
                "cancel_at_period_end": False,
                "cancel_at": None,
                "latest_invoice": None,
                "schedule": None,
                "discounts": [],
                "metadata": {
                    name[27:-1]: value
                    for name, value in sent.items()
                    if name.startswith("subscription_data[metadata][")
                },
                "items": {
                    "object": "list",
                    "data": [
                        {
                            "id": self.new_id("si"),
                            "object": "subscription_item",
                            "price": price,
                            "current_period_start": START,
                            "current_period_end": START + length,
                        }
                    ],
                },
            }
            coupon_id = sent.get("discounts[0][coupon]")
            if coupon_id is not None:
                self.apply_coupon(subscription_id, coupon_id)
            checkout["subscription"] = subscription_id
            first = self.invoice(
                subscription_id,
                "subscription_create",
                [self.line(price["id"], price["unit_amount"], START, START + length)],
            )
            checkout["invoice"] = first["id"]
            checkout["total_details"]["amount_discount"] = sum(
                one["amount"] for one in first["total_discount_amounts"]
            )
        return checkout

    def payment_clears(self, checkout_id: str) -> dict[str, Any]:
        """A top-up's delayed payment clears, and its Checkout is paid."""
        checkout = self.checkouts[checkout_id]
        checkout["payment_status"] = "paid"
        return checkout

    def apply_coupon(self, subscription_id: str, coupon_id: str) -> None:
        """A subscription takes a Coupon: once on its next invoice, on every invoice within its months, or forever.

        A `repeating` Coupon's months run from the start of the period it
        was applied in, and an invoice is inside them by when its first line
        starts, whatever Price that line is of.
        """
        coupon = self.coupons[coupon_id]
        coupon["times_redeemed"] += 1
        if coupon["max_redemptions"] is not None and coupon["times_redeemed"] >= coupon["max_redemptions"]:
            coupon["valid"] = False
        subscription = self.subscriptions[subscription_id]
        applied = subscription["items"]["data"][0]["current_period_start"]
        discount = {
            "id": self.new_id("di"),
            "object": "discount",
            "subscription": subscription_id,
            "source": {"type": "coupon", "coupon": coupon_id},
        }
        left = 1 if coupon["duration"] == "once" else None
        until = applied + MONTH * (coupon["duration_in_months"] or 1) if coupon["duration"] == "repeating" else None
        subscription["discounts"] = [discount["id"]]
        # A Coupon deleted later still discounts the subscriptions that took it
        self.discounts[subscription_id] = {"discount": discount, "coupon": dict(coupon), "left": left, "until": until}

    def line(
        self, price_id: str, amount: int, start: int, end: int, proration: bool = False
    ) -> dict[str, Any]:
        """An invoice line of a Price before its discounts, over its period, a proration's or not."""
        return {
            "price": price_id,
            "amount": amount,
            "period": {"start": start, "end": end},
            "proration": proration,
        }

    def invoice(
        self,
        subscription_id: str,
        reason: str,
        lines: list[dict[str, Any]],
        status: str = "paid",
    ) -> dict[str, Any]:
        """A subscription's invoice of these lines (`line`), paid unless said otherwise, which becomes its latest.

        The subscription's Coupon, while it lasts, takes its discount off the
        lines of a Product it applies to (`discounted`), and a creation
        or a renewal spends one of its invoices; the tax is added on what is
        left of each positive line. A paid invoice is paid from the
        customer's balance first: a total below nothing is added to the
        balance, and a positive one takes what the balance holds before
        anything is collected, by a payment the invoice's payments name.
        """
        subscription = self.subscriptions[subscription_id]
        customer = self.customers[subscription["customer"]]
        invoice_id = self.new_id("in")
        held = self.discounts.get(subscription_id)
        moment = lines[0]["period"]["start"] if lines else START
        active = held is not None and (held["left"] is None or held["left"] > 0) and (
            held["until"] is None or moment < held["until"]
        )
        coupon = held["coupon"] if active and held else None
        rows = []
        offs = self.discounted(coupon, lines)
        for one, off in zip(lines, offs):
            product = self.prices[one["price"]]["product"]
            tax = round(max(one["amount"] - off, 0) * self.tax_percent / 100)
            rows.append(
                {
                    "id": self.new_id("il"),
                    "object": "line_item",
                    "amount": one["amount"],
                    "subtotal": one["amount"],
                    "period": dict(one["period"]),
                    "discount_amounts": [{"amount": off, "discount": held["discount"]["id"]}] if off and held else [],
                    "discounts": [held["discount"]] if off and held else [],
                    "taxes": [{"amount": tax, "type": "tax_rate_details"}] if tax else [],
                    "parent": {
                        "type": "subscription_item_details",
                        "subscription_item_details": {
                            "subscription": subscription_id,
                            "subscription_item": subscription["items"]["data"][0]["id"],
                            "proration": one["proration"],
                        },
                    },
                    "pricing": {
                        "type": "price_details",
                        "price_details": {"price": one["price"], "product": product},
                    },
                }
            )
        if active and held and held["left"] is not None and reason in ("subscription_create", "subscription_cycle"):
            held["left"] -= 1
        subtotal = sum(row["subtotal"] for row in rows)
        discounted = sum(applied["amount"] for row in rows for applied in row["discount_amounts"])
        taxes = sum(tax["amount"] for row in rows for tax in row["taxes"])
        total = subtotal - discounted + taxes
        starting = customer["balance"]
        due = max(total + starting, 0) if total > 0 else 0
        if status == "paid":
            customer["balance"] = (
                starting + total if total <= 0 else min(starting + total, 0)
            )
            if due > 0:
                self.payments[self.new_id("pi")] = invoice_id
        self.invoices[invoice_id] = {
            "id": invoice_id,
            "object": "invoice",
            "customer": subscription["customer"],
            "status": status,
            "billing_reason": reason,
            "subtotal": subtotal,
            "total": total,
            "total_taxes": [{"amount": taxes, "type": "tax_rate_details"}] if taxes else [],
            "total_discount_amounts": [
                {"amount": discounted, "discount": held["discount"]["id"]}
            ] if discounted and held else [],
            "discounts": [held["discount"]] if discounted and held else [],
            "starting_balance": starting,
            "ending_balance": customer["balance"] if status == "paid" else starting,
            "amount_due": due,
            "amount_paid": due if status == "paid" else 0,
            "currency": "usd",
            "number": f"MOODY-{len(self.invoices) + 1:04d}",
            "hosted_invoice_url": f"https://invoice.stripe.com/i/acct_scripted/{invoice_id}",
            "created": moment,
            "status_transitions": {"paid_at": moment if status == "paid" else None},
            "attempt_count": 1 if status in ("paid", "open") and due > 0 else 0,
            "period_start": rows[0]["period"]["start"] if rows else START,
            "period_end": rows[0]["period"]["end"] if rows else START,
            "parent": {
                "type": "subscription_details",
                "quote_details": None,
                "subscription_details": {
                    "subscription": subscription_id,
                    "metadata": dict(subscription["metadata"]),
                },
            },
            "lines": {"object": "list", "has_more": False, "data": rows},
        }
        subscription["latest_invoice"] = invoice_id
        return self.shown(self.invoices[invoice_id], set())

    def fail(self, subscription_id: str) -> dict[str, Any]:
        """The subscription renews and its card is declined: its next period's invoice, `open` after one attempt."""
        item = self.subscriptions[subscription_id]["items"]["data"][0]
        start = item["current_period_end"]
        end = start + PERIODS[item["price"]["recurring"]["interval"]]
        return self.invoice(
            subscription_id, "subscription_cycle", [self.line(item["price"]["id"], item["price"]["unit_amount"], start, end)], "open",
        )

    def retry(self, invoice_id: str, succeeds: bool = False) -> dict[str, Any]:
        """Stripe tries an open invoice's payment again: one more attempt, which pays it where it `succeeds`."""
        invoice = self.invoices[invoice_id]
        invoice["attempt_count"] += 1
        if succeeds:
            invoice.update(status="paid", amount_paid=invoice["amount_due"])
            invoice["status_transitions"]["paid_at"] = invoice["created"]
            self.payments[self.new_id("pi")] = invoice_id
        return self.shown(invoice, set())

    def discounted(self, coupon: dict[str, Any] | None, lines: list[dict[str, Any]]) -> list[int]:
        """What a Coupon takes off each line of an invoice, in its order.

        Only lines of a Product in its `applies_to` are discounted, all of
        them where it names none. A percent off takes its percent of each
        such line, a credit line's too. An amount off is taken once from the
        invoice, never more than those lines come to and nothing where they
        come to nothing or less, spread over its positive lines in order, so
        no line is discounted below nothing.
        """
        if coupon is None:
            return [0] * len(lines)
        applies = [
            not coupon["applies_to"]["products"] or self.prices[one["price"]]["product"] in coupon["applies_to"]["products"]
            for one in lines
        ]
        if coupon["amount_off"] is None:
            return [round(one["amount"] * coupon["percent_off"] / 100) if hit else 0 for one, hit in zip(lines, applies)]
        left = min(coupon["amount_off"], max(sum(one["amount"] for one, hit in zip(lines, applies) if hit), 0))
        offs = []
        for one, hit in zip(lines, applies):
            off = min(left, one["amount"]) if hit and one["amount"] > 0 else 0
            offs.append(off)
            left -= off
        return offs

    @staticmethod
    def shown(invoice: dict[str, Any], expand: set[str]) -> dict[str, Any]:
        """An invoice as Stripe answers it: its discounts and its lines' as ids, unless `expand` names them."""
        found = json.loads(json.dumps(invoice))
        if "discounts" not in expand:
            found["discounts"] = [one["id"] for one in found["discounts"]]
        if "lines.data.discounts" not in expand:
            for row in found["lines"]["data"]:
                row["discounts"] = [one["id"] for one in row["discounts"]]
        return found

    def renew(self, subscription_id: str) -> dict[str, Any]:
        """The subscription starts its next period, on the Price its schedule holds next where it has one, and its invoice is paid.

        A schedule that carried out its switch is released, as one made by the
        portal is, and the subscription no longer names it.
        """
        subscription = self.subscriptions[subscription_id]
        item = subscription["items"]["data"][0]
        schedule = self.schedules.get(subscription.get("schedule") or "")
        if schedule is not None:
            item["price"] = self.prices[schedule["phases"][-1]["items"][0]["price"]]
            schedule["status"] = "released"
            subscription["schedule"] = None
        start = item["current_period_end"]
        end = start + PERIODS[item["price"]["recurring"]["interval"]]
        item["current_period_start"], item["current_period_end"] = start, end
        return self.invoice(
            subscription_id,
            "subscription_cycle",
            [self.line(item["price"]["id"], item["price"]["unit_amount"], start, end)],
        )

    @staticmethod
    def yearly(price: dict[str, Any]) -> int:
        """What a Price bills over a year, which is how a switch between intervals is told to be a decrease."""
        return price["unit_amount"] * (12 if price["recurring"]["interval"] == "month" else 1)

    def switch(
        self,
        subscription_id: str,
        price_id: str,
        used: float,
        at_once: bool | None = None,
    ) -> dict[str, Any] | None:
        """The subscription moves to another price `used` of the way through its period: its invoice, or `None` for none yet.

        Where `at_once` is `None` the move is the portal's, under the
        configuration of the customer's latest portal session: a decrease
        (`decreasing_item_amount`, by what each Price bills over a year) or a
        shorter interval (`shortening_interval`) that configuration schedules
        at the period's end is held by a subscription schedule until the next
        renewal (`renew`) and is invoiced nothing now. Otherwise, and always
        with `at_once` true (a change made in Stripe's dashboard), the price
        changes now and the proration is invoiced at once: the unused part of
        the old Price is credited, and the new one is charged for what is left
        of the period, or for a whole new period where the interval changes.
        """
        subscription = self.subscriptions[subscription_id]
        item = subscription["items"]["data"][0]
        old, new = item["price"], self.prices[price_id]
        old_length = PERIODS[old["recurring"]["interval"]]
        new_length = PERIODS[new["recurring"]["interval"]]
        if at_once is None:
            configuration = next(
                (
                    self.configurations[session["configuration"]]
                    for session in reversed(self.portal_sessions)
                    if session["customer"] == subscription["customer"]
                ),
                None,
            )
            conditions = (
                configuration["features"]["subscription_update"][
                    "schedule_at_period_end"
                ]["conditions"]
                if configuration
                else []
            )
            if (
                {"type": "decreasing_item_amount"} in conditions
                and self.yearly(new) < self.yearly(old)
            ) or (
                {"type": "shortening_interval"} in conditions
                and new_length < old_length
            ):
                end = item["current_period_end"]
                schedule_id = self.new_id("sub_sched")
                self.schedules[schedule_id] = {
                    "id": schedule_id,
                    "object": "subscription_schedule",
                    "subscription": subscription_id,
                    "status": "active",
                    "end_behavior": "release",
                    "phases": [
                        {
                            "start_date": item["current_period_start"],
                            "end_date": end,
                            "items": [{"price": old["id"], "quantity": 1}],
                        },
                        {
                            "start_date": end,
                            "end_date": end + new_length,
                            "items": [{"price": new["id"], "quantity": 1}],
                        },
                    ],
                }
                subscription["schedule"] = schedule_id
                return None
        now = item["current_period_start"] + round(old_length * used)
        left = 1 - used
        item["price"] = new
        if new_length != old_length:
            item["current_period_start"], item["current_period_end"] = now, now + new_length
            charged = self.line(new["id"], new["unit_amount"], now, now + new_length, proration=True)
        else:
            charged = self.line(new["id"], round(new["unit_amount"] * left), now, item["current_period_end"], proration=True)
        return self.invoice(
            subscription_id,
            "subscription_update",
            [
                self.line(old["id"], -round(old["unit_amount"] * left), now, item["current_period_end"], proration=True),
                charged,
            ],
        )

    def refund(self, invoice_id: str, amount: int | None = None) -> dict[str, Any]:
        """The operator refunds an invoice's payment, in full or `amount` cents of it: the Charge, naming its PaymentIntent."""
        paid = self.invoices[invoice_id]["amount_paid"]
        returned = paid if amount is None else min(amount, paid)
        return self.reverse(invoice_id, "ch", "charge", {"refunded": returned == paid, "amount_refunded": returned})

    def dispute(self, invoice_id: str) -> dict[str, Any]:
        """The person's bank disputes an invoice's payment: the Dispute, open and awaiting evidence, naming its PaymentIntent."""
        return self.reverse(invoice_id, "dp", "dispute", {"status": "needs_response", "reason": "fraudulent"})

    def close_dispute(self, dispute_id: str, status: str) -> dict[str, Any]:
        """The bank decides a Dispute, `won` or `lost`, as `charge.dispute.closed` reports it."""
        if status not in ("won", "lost"):
            raise ValueError(f"A dispute closes won or lost, not {status}")
        self.disputes[dispute_id]["status"] = status
        return self.disputes[dispute_id]

    def reverse(self, invoice_id: str, prefix: str, kind: str, fields: dict[str, Any]) -> dict[str, Any]:
        intent = next((pi for pi, paid in self.payments.items() if paid == invoice_id), None)
        if intent is None:
            raise ValueError(f"Invoice {invoice_id} collected no payment")
        found = {
            "id": self.new_id(prefix),
            "object": kind,
            "payment_intent": intent,
            "amount": self.invoices[invoice_id]["amount_paid"],
            **fields,
        }
        (self.charges if kind == "charge" else self.disputes)[found["id"]] = found
        return found

    def cancel_at_period_end(self, subscription_id: str) -> None:
        """The person cancels in the portal: the subscription ends with its period."""
        self.subscriptions[subscription_id]["cancel_at_period_end"] = True

    def end(self, subscription_id: str) -> None:
        """The subscription ends."""
        self.subscriptions[subscription_id]["status"] = "canceled"

    @staticmethod
    def event(kind: str, found: dict[str, Any], livemode: bool = False) -> bytes:
        """The body of the webhook event that reports an object, as Stripe sends it from the mode `livemode` names."""
        return json.dumps(
            {
                "id": f"evt_{found['id']}",
                "object": "event",
                "type": kind,
                "api_version": STRIPE_VERSION,
                "livemode": livemode,
                "data": {"object": found},
            }
        ).encode()

    @staticmethod
    def signature(
        payload: bytes, secret: str = WEBHOOK_SECRET, stamp: int | None = None
    ) -> str:
        """The `Stripe-Signature` header Stripe sends with a body: its time, and the HMAC of both under the secret."""
        stamp = int(time.time()) if stamp is None else stamp
        signed = hmac.new(
            secret.encode(), f"{stamp}.".encode() + payload, hashlib.sha256
        ).hexdigest()
        return f"t={stamp},v1={signed}"
