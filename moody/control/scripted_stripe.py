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
`cancel_at_period_end` and `end` cancel one, and `event` is the body of the
webhook event that reports an object, in test mode as `KEY` is unless said
otherwise, signed by `signature`. Every request is
kept (`requests`), each with its form (`form`).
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

from billing import STRIPE_VERSION

KEY = "sk_test_scripted"
WEBHOOK_SECRET = "whsec_scripted"
# When the first period of every subscription starts, and how long a period is
START = 1_796_083_200
MONTH = 30 * 24 * 3600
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
        # The customer each `Idempotency-Key` made
        self.idempotent: dict[str, str] = {}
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
            "client_reference_id": sent.get("client_reference_id"),
            "customer": sent.get("customer"),
            "customer_email": sent.get("customer_email"),
            "subscription": None,
            "invoice": None,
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
        if found_id is not None:
            return self.one(self.invoices, found_id, "invoice")
        rows = [
            one
            for one in reversed(self.invoices.values())
            if one["customer"] == sent.get("customer")
            and (sent.get("status") in (None, one["status"]))
        ]
        return self.listing(rows, sent.get("limit"))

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
            self.subscriptions[subscription_id] = {
                "id": subscription_id,
                "object": "subscription",
                "customer": customer,
                "status": "active",
                "start_date": START,
                "cancel_at_period_end": False,
                "cancel_at": None,
                "latest_invoice": None,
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
                            "current_period_end": START + MONTH,
                        }
                    ],
                },
            }
            checkout["subscription"] = subscription_id
            self.invoice(
                subscription_id,
                "subscription_create",
                [(price["id"], price["unit_amount"])],
            )
        return checkout

    def payment_clears(self, checkout_id: str) -> dict[str, Any]:
        """A top-up's delayed payment clears, and its Checkout is paid."""
        checkout = self.checkouts[checkout_id]
        checkout["payment_status"] = "paid"
        return checkout

    def invoice(
        self,
        subscription_id: str,
        reason: str,
        lines: list[tuple[str, int]],
        status: str = "paid",
    ) -> dict[str, Any]:
        """A subscription's invoice of these lines, paid unless said otherwise, which becomes its latest.

        A paid invoice is paid from the customer's balance first: a total
        below nothing is added to the balance, and a positive one takes what
        the balance holds before anything is collected.
        """
        subscription = self.subscriptions[subscription_id]
        customer = self.customers[subscription["customer"]]
        invoice_id = self.new_id("in")
        total = sum(amount for _, amount in lines)
        starting = customer["balance"]
        due = max(total + starting, 0) if total > 0 else 0
        if status == "paid":
            customer["balance"] = (
                starting + total if total <= 0 else min(starting + total, 0)
            )
        self.invoices[invoice_id] = {
            "id": invoice_id,
            "object": "invoice",
            "customer": subscription["customer"],
            "status": status,
            "billing_reason": reason,
            "total": total,
            "starting_balance": starting,
            "ending_balance": customer["balance"] if status == "paid" else starting,
            "amount_due": due,
            "amount_paid": due if status == "paid" else 0,
            "parent": {
                "type": "subscription_details",
                "quote_details": None,
                "subscription_details": {
                    "subscription": subscription_id,
                    "metadata": dict(subscription["metadata"]),
                },
            },
            "lines": {
                "object": "list",
                "has_more": False,
                "data": [
                    {
                        "id": self.new_id("il"),
                        "object": "line_item",
                        "amount": amount,
                        "pricing": {
                            "type": "price_details",
                            "price_details": {
                                "price": price,
                                "product": self.prices[price]["product"],
                            },
                        },
                    }
                    for price, amount in lines
                ],
            },
        }
        subscription["latest_invoice"] = invoice_id
        return self.invoices[invoice_id]

    def renew(self, subscription_id: str) -> dict[str, Any]:
        """The subscription starts its next period, on the price a switch scheduled for it where one did, and its invoice is paid."""
        subscription = self.subscriptions[subscription_id]
        item = subscription["items"]["data"][0]
        scheduled = subscription.pop("scheduled_price", None)
        if scheduled is not None:
            item["price"] = self.prices[scheduled]
        item["current_period_start"], item["current_period_end"] = (
            item["current_period_end"],
            item["current_period_end"] + MONTH,
        )
        return self.invoice(
            subscription_id,
            "subscription_cycle",
            [(item["price"]["id"], item["price"]["unit_amount"])],
        )

    def switch(
        self,
        subscription_id: str,
        price_id: str,
        used: float,
        at_once: bool | None = None,
    ) -> dict[str, Any] | None:
        """The subscription moves to another price `used` of the way through its period: its invoice, or `None` for none yet.

        Where `at_once` is `None` the move is the portal's, under the
        configuration of the customer's latest portal session: a decrease that
        configuration schedules at the period's end waits for the next renewal
        (`renew`) and is invoiced nothing now. Otherwise, and always with
        `at_once` true (a change made in Stripe's dashboard), the price changes
        now and the proration is invoiced at once.
        """
        subscription = self.subscriptions[subscription_id]
        item = subscription["items"]["data"][0]
        old, new = item["price"], self.prices[price_id]
        if at_once is None and new["unit_amount"] < old["unit_amount"]:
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
            if {"type": "decreasing_item_amount"} in conditions:
                subscription["scheduled_price"] = price_id
                return None
        item["price"] = new
        left = 1 - used
        return self.invoice(
            subscription_id,
            "subscription_update",
            [
                (old["id"], -round(old["unit_amount"] * left)),
                (new["id"], round(new["unit_amount"] * left)),
            ],
        )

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
