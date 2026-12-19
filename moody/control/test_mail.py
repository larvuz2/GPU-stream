# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The mail Moody sends: the welcome, the receipt, and the failed payment's note, each once, and what each says.

The deployment here sends mail (`mailing`): Stripe is scripted behind a real
`billing.Stripe` (`scripted_stripe.py`) and Resend behind a real
`mail.Resend` (`scripted_resend.py`), and the welcome's thread runs in place,
so what a test reads is what Resend was asked to send. Stripe's events reach
the webhook signed, as `test_api.py` delivers them.
"""

from __future__ import annotations

import dataclasses
import json
import logging
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

import billing
import mail
import test_api
from api import create_app
from scripted_resend import KEY as RESEND_KEY, ScriptedResend
from scripted_stripe import KEY as STRIPE_KEY, WEBHOOK_SECRET, ScriptedStripe
from service import Sessions, Store, User
from test_api import (
    ALICE,
    CATALOG,
    SITE,
    FakeLauncher,
    FakeStore,
    InlineJobs,
    auth,
    config,
    deliver,
    subscribe,
)

SENDER = "Moody <hello@example.com>"
# A person who signed in with an address the auth server holds confirmed
CAROL = User(
    id="00000000-0000-0000-0000-00000000000c",
    email="carol@example.com",
    email_confirmed=True,
)


@pytest.fixture
def mailing(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """A deployment that takes payments and sends mail, with Stripe and Resend scripted and the welcome run in place."""
    monkeypatch.setitem(test_api.TOKENS, "carol-token", CAROL)
    store, launcher, jobs, stripe, resend = (
        FakeStore(),
        FakeLauncher(),
        InlineJobs(),
        ScriptedStripe(),
        ScriptedResend(),
    )
    settings = config(
        stripe_key=STRIPE_KEY,
        stripe_webhook_secret=WEBHOOK_SECRET,
        resend_key=RESEND_KEY,
        mail_from=SENDER,
    )
    sessions = Sessions(
        settings,
        CATALOG,
        store,
        launcher,
        jobs,
        stripe=billing.Stripe(STRIPE_KEY, transport=stripe.transport),
        resend=mail.Resend(RESEND_KEY, transport=resend.transport),
    )
    sessions.in_background = lambda work: work()
    jobs.sessions = sessions
    with TestClient(create_app(sessions, settings, CATALOG)) as client:
        yield SimpleNamespace(
            client=client, sessions=sessions, store=store, stripe=stripe, resend=resend
        )


def sent(mailing: SimpleNamespace, subject_word: str = "") -> list[dict]:
    """The mails Resend took, those whose subject has a word in it where one is given."""
    return [one for one in mailing.resend.sent if subject_word in one["subject"]]


def paid_invoice(mailing: SimpleNamespace) -> dict:
    """Alice subscribes to a plan; the paid first invoice of her subscription, as Stripe holds it."""
    subscribe(mailing, "plus")
    subscription = next(iter(mailing.stripe.subscriptions.values()))
    return mailing.stripe.invoices[subscription["latest_invoice"]]


# The welcome


def test_a_welcome_goes_out_once_however_often_the_profile_is_read(mailing):
    for _ in range(3):
        assert (
            mailing.client.get("/v1/me", headers=auth("carol-token")).status_code == 200
        )
    mailing.sessions.welcome(CAROL, "")
    (welcome,) = sent(mailing)
    assert len(mailing.resend.requests) == 1, (
        "the send log stops a second try before Resend is asked"
    )
    assert (
        welcome["to"] == [CAROL.email]
        and welcome["from"] == SENDER
        and welcome["subject"] == "Welcome to Moody"
    )
    assert welcome["idempotency_key"] == f"welcome/{CAROL.id}"
    assert f'href="{SITE}{mail.APP_PATH}"' in welcome["html"], (
        "its one button opens the studio"
    )
    (row,) = mailing.store.tables["mail_sends"].values()
    assert (row["template"], row["key"], row["status"], row["provider_id"]) == (
        "welcome",
        CAROL.id,
        "sent",
        welcome["id"],
    )


def test_the_welcome_is_handed_off_the_request_that_first_reads_the_profile(mailing):
    handed: list = []
    mailing.sessions.in_background = handed.append
    for _ in range(2):
        assert (
            mailing.client.get("/v1/me", headers=auth("carol-token")).status_code == 200
        )
    assert len(handed) == 1 and not mailing.resend.requests, (
        "Resend is asked by no request, and for the first reading alone"
    )
    handed[0]()
    assert len(sent(mailing)) == 1


def test_no_welcome_goes_to_an_unconfirmed_address_a_reading_without_one_or_while_mail_is_off(
    mailing,
):
    mailing.client.get("/v1/me", headers=auth("alice-token"))
    mailing.sessions.profile(
        User(id="00000000-0000-0000-0000-0000000000d1", email="", email_confirmed=True)
    )
    assert not sent(mailing), (
        "an address the auth server never confirmed, and a reading with none, get nothing"
    )
    mailing.sessions.config = dataclasses.replace(
        mailing.sessions.config, resend_key=""
    )
    mailing.client.get("/v1/me", headers=auth("carol-token"))
    assert (
        not sent(mailing)
        and not mailing.resend.requests
        and not mailing.store.tables["mail_sends"]
    )


def test_an_address_counts_as_confirmed_only_where_the_auth_server_stamped_it_and_the_user_is_not_anonymous():
    answers = {
        "confirmed": {
            "id": "u1",
            "email": "a@example.com",
            "email_confirmed_at": "2026-12-19T00:00:00Z",
        },
        "unconfirmed": {
            "id": "u2",
            "email": "b@example.com",
            "email_confirmed_at": None,
        },
        "anonymous": {
            "id": "u3",
            "email": "c@example.com",
            "email_confirmed_at": "2026-12-19T00:00:00Z",
            "is_anonymous": True,
        },
    }
    store = Store("https://project.example.com", "sb_secret_not_a_key")
    store.http = httpx.Client(
        base_url="https://project.example.com",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, json=answers[request.headers["authorization"][7:]]
            )
        ),
    )
    assert {token: store.user_of_token(token).email_confirmed for token in answers} == {
        "confirmed": True,
        "unconfirmed": False,
        "anonymous": False,
    }


def test_a_mail_failure_never_breaks_the_reading_of_the_profile(mailing):
    mailing.resend.fail_next(0)
    assert mailing.client.get("/v1/me", headers=auth("carol-token")).status_code == 200
    assert not sent(mailing) and not mailing.store.tables["mail_sends"], (
        "a failure worth trying again leaves no claim"
    )
    mailing.sessions.resend = None  # anything at all going wrong in the welcome
    mailing.store.profiles[CAROL.id]["signup_decided"] = False
    assert mailing.client.get("/v1/me", headers=auth("carol-token")).status_code == 200


def test_without_the_send_log_nothing_is_sent_and_nothing_breaks(mailing, caplog):
    mailing.store.absent.add("mail_sends")
    invoice = paid_invoice(mailing)
    with caplog.at_level(logging.WARNING, logger="service"):
        assert (
            mailing.client.get("/v1/me", headers=auth("carol-token")).status_code == 200
        )
        assert deliver(mailing, "invoice.paid", invoice) == 200
    assert not sent(mailing)
    assert any(
        "mail_sends migration" in record.getMessage() for record in caplog.records
    )


# The receipt and the failed payment's note


def test_a_paid_invoice_sends_one_receipt_however_often_stripe_delivers_it(mailing):
    invoice = paid_invoice(mailing)
    for _ in range(3):
        assert deliver(mailing, "invoice.paid", invoice) == 200
    (receipt,) = sent(mailing)
    assert len(mailing.resend.requests) == 1, (
        "the send log stops each later delivery before Resend is asked"
    )
    assert receipt["to"] == [ALICE.email] and receipt["subject"] == "Your Moody receipt"
    assert (
        mail.money(invoice["amount_paid"], "usd") in receipt["text"]
        and invoice["number"] in receipt["text"]
    )
    assert "Moody Plus" in receipt["text"], "it names the plan bought"
    assert f'href="{invoice["hosted_invoice_url"]}"' in receipt["html"], (
        "its button is Stripe's page of the invoice"
    )
    assert receipt["idempotency_key"] == f"payment_received/{invoice['id']}"


def test_an_invoice_of_nothing_sends_no_receipt(mailing):
    invoice = paid_invoice(mailing)
    mailing.stripe.invoices[invoice["id"]]["amount_paid"] = 0
    assert deliver(mailing, "invoice.paid", invoice) == 200
    assert not sent(mailing)


def test_a_failed_renewal_sends_one_note_across_stripes_retries_and_its_payment_later_a_receipt(
    mailing,
):
    invoice = paid_invoice(mailing)
    subscription = invoice["parent"]["subscription_details"]["subscription"]
    failed = mailing.stripe.fail(subscription)
    assert deliver(mailing, "invoice.payment_failed", failed) == 200
    for _ in range(2):
        mailing.stripe.retry(failed["id"])
        assert deliver(mailing, "invoice.payment_failed", failed) == 200
    (note,) = sent(mailing)
    assert len(mailing.resend.requests) == 1, (
        "the send log stops each retry's note before Resend is asked"
    )
    assert note["to"] == [ALICE.email] and "didn't go through" in note["subject"]
    assert f'href="{SITE}{mail.BILLING_PATH}"' in note["html"], (
        "its one button is the app's billing page"
    )
    mailing.stripe.retry(failed["id"], succeeds=True)
    assert deliver(mailing, "invoice.paid", failed) == 200
    assert [one["subject"] for one in sent(mailing)][1:] == ["Your Moody receipt"]


def test_a_declined_first_payment_sends_no_note(mailing):
    invoice = paid_invoice(mailing)
    subscription = invoice["parent"]["subscription_details"]["subscription"]
    price = mailing.stripe.subscriptions[subscription]["items"]["data"][0]["price"]
    first = mailing.stripe.invoice(
        subscription,
        "subscription_create",
        [mailing.stripe.line(price["id"], 2000, 0, 1)],
        "open",
    )
    assert first["attempt_count"] == 1
    assert deliver(mailing, "invoice.payment_failed", first) == 200
    assert not sent(mailing)


@pytest.mark.parametrize("status", [500, 429, 0])
def test_a_resend_failure_worth_trying_again_answers_stripe_502_leaves_no_claim_and_the_next_delivery_sends(
    mailing, status
):
    invoice = paid_invoice(mailing)
    mailing.resend.fail_next(status)
    assert deliver(mailing, "invoice.paid", invoice) == 502
    assert not mailing.store.tables["mail_sends"] and not sent(mailing)
    assert deliver(mailing, "invoice.paid", invoice) == 200
    assert len(sent(mailing)) == 1


def test_a_resend_refusal_marks_the_mail_failed_logs_an_error_and_acknowledges_the_event(
    mailing, caplog
):
    invoice = paid_invoice(mailing)
    mailing.resend.fail_next(403, "validation_error")
    with caplog.at_level(logging.ERROR, logger="service"):
        assert deliver(mailing, "invoice.paid", invoice) == 200
    (row,) = mailing.store.tables["mail_sends"].values()
    assert row["status"] == "failed" and row["error"].startswith("403 validation_error")
    assert [
        record.levelno for record in caplog.records if "refused" in record.getMessage()
    ] == [logging.ERROR]
    assert deliver(mailing, "invoice.paid", invoice) == 200
    assert not sent(mailing), "a refused mail is not tried again"


def test_a_claim_a_dead_container_left_is_taken_over_once_it_is_stale(mailing):
    invoice = paid_invoice(mailing)
    mailing.store.insert(
        "mail_sends",
        {"user_id": ALICE.id, "template": "payment_received", "key": invoice["id"]},
    )
    assert deliver(mailing, "invoice.paid", invoice) == 200
    assert not sent(mailing), "a fresh claim is another try's, under way"
    (row,) = mailing.store.tables["mail_sends"].values()
    row["created_at"] = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    assert deliver(mailing, "invoice.paid", invoice) == 200
    assert len(sent(mailing)) == 1 and [
        r["status"] for r in mailing.store.tables["mail_sends"].values()
    ] == ["sent"]


def test_invoice_events_read_nothing_from_stripe_while_mail_is_off(mailing):
    invoice = paid_invoice(mailing)
    mailing.sessions.config = dataclasses.replace(mailing.sessions.config, mail_from="")
    before = len(mailing.stripe.requests)
    assert deliver(mailing, "invoice.paid", invoice) == 200
    assert len(mailing.stripe.requests) == before and not sent(mailing)


def test_the_send_log_keeps_no_address_and_no_part_of_a_mail(mailing):
    mailing.client.get("/v1/me", headers=auth("carol-token"))
    deliver(mailing, "invoice.paid", paid_invoice(mailing))
    assert len(sent(mailing)) == 2
    kept = json.dumps(list(mailing.store.tables["mail_sends"].values()))
    assert "@" not in kept and not any(one["subject"] in kept for one in sent(mailing))


# Top-ups, which make no invoice


def top_up(mailing: SimpleNamespace, pack: str = "pack-25") -> dict:
    """Alice, on a plan, buys a top-up and pays it on Stripe's page; its Checkout as Stripe holds it."""
    subscribe(mailing, "plus")
    opened = mailing.client.post(
        "/v1/billing/checkout", headers=auth("alice-token"), json={"pack": pack}
    )
    assert opened.status_code == 200, opened.text
    return mailing.stripe.pay(list(mailing.stripe.checkouts)[-1])


def settle_both_ways(mailing: SimpleNamespace, checkout: dict) -> None:
    """Stripe's webhook reports the paid top-up, and the person's return to the app settles it too."""
    assert deliver(mailing, "checkout.session.completed", checkout) == 200
    synced = mailing.client.post(
        "/v1/billing/sync",
        headers=auth("alice-token"),
        json={"session_id": checkout["id"]},
    )
    assert synced.status_code == 200, synced.text


def test_a_paid_top_up_sends_one_receipt_however_often_the_webhook_and_the_return_settle_it(
    mailing,
):
    checkout = top_up(mailing)
    for _ in range(2):
        settle_both_ways(mailing, checkout)
    (receipt,) = sent(mailing)
    assert len(mailing.resend.requests) == 1, (
        "the send log stops each later settle before Resend is asked"
    )
    pack = CATALOG.packs["pack-25"]
    assert receipt["to"] == [ALICE.email] and receipt["subject"] == "Your Moody receipt"
    assert mailing.sessions.pack_name(pack["credits"]) in receipt["text"], (
        "it names the top-up as its Checkout line does"
    )
    assert mail.money(checkout["amount_total"], checkout["currency"]) in receipt["text"]
    assert "Invoice" not in receipt["text"], "a top-up has no invoice number"
    assert f'href="{SITE}{mail.BILLING_PATH}"' in receipt["html"], (
        "with no hosted invoice, its button is the app's billing page"
    )
    assert receipt["idempotency_key"] == f"payment_received/{checkout['id']}"


def test_a_top_up_paid_for_nothing_sends_no_receipt(mailing):
    checkout = top_up(mailing)
    mailing.stripe.checkouts[checkout["id"]]["amount_total"] = 0
    settle_both_ways(mailing, checkout)
    assert not sent(mailing)


@pytest.mark.parametrize("status", [500, 0, 403])
def test_a_mail_failure_on_a_top_up_leaves_its_credits_granted_and_raises_nothing(
    mailing, status
):
    checkout = top_up(mailing)
    before = test_api.credits(mailing)
    mailing.resend.fail_next(status)
    settle_both_ways(mailing, checkout)
    assert test_api.credits(mailing) == before + CATALOG.packs["pack-25"]["credits"]
    if status == 403:
        assert not sent(mailing), "a refusal is not tried again"
    else:
        assert len(sent(mailing)) == 1, (
            "the claim was given back, so the other settle sent it"
        )


def test_a_plans_first_payment_gets_its_one_receipt_from_its_invoice_and_none_from_its_checkout(
    mailing,
):
    invoice = paid_invoice(mailing)
    checkout = next(iter(mailing.stripe.checkouts.values()))
    assert checkout["mode"] == "subscription" and checkout["amount_total"] > 0
    assert deliver(mailing, "checkout.session.completed", checkout) == 200
    assert deliver(mailing, "invoice.paid", invoice) == 200
    (receipt,) = sent(mailing)
    assert receipt["idempotency_key"] == f"payment_received/{invoice['id']}"


# The templates


def every_template(name: str = "Robin Example") -> dict[str, mail.Message]:
    """Each template as it is sent, for a person of this name."""
    paid = datetime(2026, 12, 19, tzinfo=timezone.utc)
    return {
        "welcome": mail.welcome(SITE, name),
        "payment_received": mail.payment_received(
            SITE, name, mail.Receipt("Moody Plus", paid, 2000, "usd", "INV-1", None)
        ),
        "payment_failed": mail.payment_failed(SITE, name, "Moody Plus", 2000, "usd"),
    }


def test_every_mail_carries_the_wordmark_and_the_postal_address_in_both_its_parts(
    mailing,
):
    for template, message in every_template().items():
        logo = f'<img src="{SITE}{mail.LOGO_PATH}" width="{mail.LOGO_WIDTH}" height="{mail.LOGO_HEIGHT}" alt="Moody"'
        assert logo in message.html, template
        for line in mail.POSTAL_ADDRESS:
            assert line in message.html and line in message.text, (template, line)
        assert "<img" not in message.html.replace(logo, ""), (
            "the wordmark is the only image"
        )


def test_every_value_from_a_person_or_stripe_is_escaped_in_the_html():
    hostile = '<script>alert(1)</script>"'
    for template, message in every_template(hostile).items():
        assert "<script>" not in message.html and "&lt;script&gt;" in message.html, (
            template
        )
    receipt = mail.payment_received(
        SITE,
        "",
        mail.Receipt(
            hostile,
            datetime(2026, 12, 19, tzinfo=timezone.utc),
            100,
            "usd",
            hostile,
            "javascript:alert(1)",
        ),
    )
    assert "<script>" not in receipt.html and "javascript:" not in receipt.html, (
        "a link off Stripe's own page is not taken"
    )
    assert f'href="{SITE}{mail.BILLING_PATH}"' in receipt.html


def test_an_amount_is_written_in_its_currencys_own_units():
    assert mail.money(2000, "usd") == "$20.00"
    assert mail.money(500, "JPY") == "¥500", "the yen has no minor unit"
    assert mail.money(5250, "kwd") == "5.250 KWD"
    assert mail.money(123456, "eur") == "€1,234.56"


def test_resend_is_asked_with_the_key_the_idempotency_key_and_one_recipient():
    resend = ScriptedResend()
    client = mail.Resend(RESEND_KEY, transport=resend.transport)
    message = every_template()["welcome"]
    first = client.send(SENDER, "robin@example.com", message, "welcome/1")
    assert (
        client.send(SENDER, "robin@example.com", message, "welcome/1") == first
        and len(resend.sent) == 1
    )
    request = resend.requests[0]
    assert (
        request.headers["idempotency-key"] == "welcome/1"
        and request.url == "https://api.resend.com/emails"
    )
    assert json.loads(request.content)["to"] == ["robin@example.com"]
    for status, name, retry in (
        (409, "concurrent_idempotent_requests", True),
        (422, "invalid_parameter", False),
        (503, "service_unavailable", True),
        (401, "missing_api_key", False),
    ):
        resend.fail_next(status, name)
        with pytest.raises(mail.MailError) as failed:
            client.send(SENDER, "robin@example.com", message, "welcome/2")
        assert failed.value.retry is retry and "robin@example.com" not in str(
            failed.value
        ), (status, name)
