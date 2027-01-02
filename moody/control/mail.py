# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's email to its customers: Resend's API over plain HTTP, and the mails it sends.

There is no Resend SDK here. Every mail goes through `Resend`, which posts it
to `https://api.resend.com/emails` with the deployment's key, a timeout of a
few seconds (`TIMEOUT_SECONDS`), and an `Idempotency-Key`, under which Resend
sends one mail however often the same request is repeated within a day
(https://resend.com/docs/api-reference/emails/send-email). A failure is one
exception, `MailError`, which says whether it is worth trying again: Resend's
429 (a rate or a quota) and its 5xx, a request that never got an answer, and
a 409 for another request still under way with the same key are; any other
refusal (a key that is wrong, a domain that is not verified, a field Resend
refuses) is not, since the same request would be refused again.

Which mail goes out, to whom, and once is the service's
(`Sessions.mail_once`, `public.mail_sends`); this module only writes and
sends. Each template is a function of its own (`welcome`,
`payment_received`, `payment_failed`, `scheduled_task`, and `storage_filling`, the
one that goes to the operator rather than to a customer, `storage_watch.py`)
returning a `Message`: a subject, an HTML part, and a plain-text part that
says the same. Every template is one
layout (`page`, `text_page`): Moody's wordmark at the head, one heading, a
few short lines, at most one button, and a footer that says why the person
got the mail, then the postal address (`POSTAL_ADDRESS`) and the site. The
HTML is built for mail clients rather than browsers: one centered column
(`WIDTH`) laid out with tables and inline styles, a system font stack (no web
font), a hidden preheader line, `lang` and `role="presentation"` set, and the
app's own colors (`moody/web/src/styles.css`: Obsidian, Chalk, and the lime
of its one primary action), which the mail declares under both color schemes
so that a client in dark mode leaves them as they are. The only image is the
wordmark (`LOGO_PATH`), a PNG served from the site with its size and `alt`
text, so a client that blocks images still shows the name; there is no
tracking pixel, no other remote image, and nothing that loads or runs.

Every value that came from a person or from Stripe (a name, a plan's name,
an invoice's number, a link) is escaped before it is put into the HTML, and
the plain text carries it stripped of control characters and cut to a bound
(`plain`). A link a mail carries is built from the site's own address and a
constant path, or is Stripe's hosted invoice taken only on Stripe's constant
prefix (`INVOICE_PREFIX`). No mail carries a secret, a token, or a credential:
the hosted invoice is Stripe's page for the person to see what they paid,
which Stripe's own receipts link the same way.

`write_samples` writes every template with invented data to a folder, for
looking at in a browser.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

import httpx

API = "https://api.resend.com"
# The longest one request to Resend may take, from connecting to the last byte of its answer
TIMEOUT_SECONDS = 5.0
# Resend's bound on an `Idempotency-Key`, which it keeps for 24 hours
IDEMPOTENCY_KEY_MOST = 256
# Anything shaped like an email address in Resend's error message, which can echo the recipient's
EMAIL_SHAPED = re.compile(r"[^\s'\"<>]+@[^\s'\"<>]+")
# The most of Resend's own words about a failure that is kept, for the log and the send log's `error`
DETAIL_MOST = 200
# The only prefix a hosted invoice's link is taken on: Stripe's own page for it
INVOICE_PREFIX = "https://invoice.stripe.com/"

# The owner's published postal address, which every mail's footer carries, line by line
POSTAL_ADDRESS = ("Moody Tools", "111 NE 1st St, 8th Floor, 88453", "Miami, FL 33132")
# The product's name as every mail says it
PRODUCT = "Moody"
# The wordmark at every mail's head: a PNG of `moody/web/public/logos/moody-white.svg` drawn at twice the size shown,
# so it is sharp on a dense screen (`moody/web/public/logos/README.md`)
LOGO_PATH = "/logos/moody-mail.png"
LOGO_WIDTH, LOGO_HEIGHT = 104, 32
# Where the studio opens, and where its Settings open on Billing (`moody/web/src/studio/settings/tabs.ts`)
APP_PATH = "/app/"
BILLING_PATH = "/app/?settings=billing"
# The column every mail is laid out in, in CSS pixels
WIDTH = 560
# The app's colors (`moody/web/src/styles.css`): Obsidian under everything, the elevated surface of a card, its line,
# Chalk for what is read, the muted and faint grays, and the lime of the one primary action with Obsidian words
INK = "#080808"
CARD = "#101010"
LINE = "#252525"
CHALK = "#f2f0e8"
MUTED = "#bbbbbb"
FAINT = "#999999"
LIME = "#d6fa72"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
# The most of a name a mail shows
NAME_MOST = 80
# The currencies whose amounts Stripe counts in whole units, and those it counts in thousandths
# (https://docs.stripe.com/currencies#zero-decimal, #three-decimal)
ZERO_DECIMAL = frozenset(
    {
        "bif",
        "clp",
        "djf",
        "gnf",
        "jpy",
        "kmf",
        "krw",
        "mga",
        "pyg",
        "rwf",
        "ugx",
        "vnd",
        "vuv",
        "xaf",
        "xof",
        "xpf",
    }
)
THREE_DECIMAL = frozenset({"bhd", "jod", "kwd", "omr", "tnd"})
# The currencies written with a symbol before the amount; any other is written with its code after it
SYMBOLS = {"usd": "$", "eur": "€", "gbp": "£", "jpy": "¥"}


class MailError(Exception):
    """A mail Resend refused or did not answer: its HTTP status (0 where none came back), and whether to try again.

    `retry` is whether the same request may succeed later: a rate or quota
    limit (429), Resend's own failure (5xx), no answer at all, or another
    request still under way with the same idempotency key (409
    `concurrent_idempotent_requests`). `detail` is Resend's error name and
    message, cut to `DETAIL_MOST` with anything shaped like an address
    masked, so it can be logged and kept.
    """

    def __init__(self, status: int, name: str, message: str = "") -> None:
        self.status = status
        self.name = name
        self.retry = (
            status == 0
            or status == 429
            or status >= 500
            or name == "concurrent_idempotent_requests"
        )
        self.detail = EMAIL_SHAPED.sub(
            "<email>", f"{status} {name}: {message}".strip(": ")
        )[:DETAIL_MOST]
        super().__init__(self.detail)


@dataclass(frozen=True)
class Message:
    """One mail as it is sent: its subject, its HTML, and its plain text."""

    subject: str
    html: str
    text: str


class Resend:
    """Resend's API, each request bounded by the timeout.

    `transport` stands in for the network in a test (`scripted_resend.py`).
    """

    def __init__(self, key: str, transport: httpx.BaseTransport | None = None) -> None:
        self.http = httpx.Client(
            base_url=API,
            headers={"Authorization": f"Bearer {key}"},
            timeout=TIMEOUT_SECONDS,
            transport=transport,
        )

    def send(self, sender: str, to: str, message: Message, idempotency_key: str) -> str:
        """Send one mail from `sender` to one address, once for its `idempotency_key`; Resend's id of it.

        Raises:
            MailError: Resend refused it, answered with something that is not its answer, or did not answer within
                the timeout.
            ValueError: The idempotency key is empty or longer than Resend takes.
        """
        if not 0 < len(idempotency_key) <= IDEMPOTENCY_KEY_MOST:
            raise ValueError(
                f"An idempotency key is 1 to {IDEMPOTENCY_KEY_MOST} characters"
            )
        body = {
            "from": sender,
            "to": [to],
            "subject": message.subject,
            "html": message.html,
            "text": message.text,
        }
        try:
            response = self.http.post(
                "/emails", json=body, headers={"Idempotency-Key": idempotency_key}
            )
        except httpx.HTTPError as failed:
            raise MailError(0, type(failed).__name__) from failed
        try:
            answer = response.json() if response.content else {}
        except ValueError:
            answer = None
        if (
            response.status_code >= 400
            or not isinstance(answer, dict)
            or not isinstance(answer.get("id"), str)
        ):
            found = answer if isinstance(answer, dict) else {}
            name, said = found.get("name"), found.get("message")
            raise MailError(
                response.status_code if response.status_code >= 400 else 502,
                name if isinstance(name, str) else "not a Resend answer",
                said if isinstance(said, str) else "",
            )
        return answer["id"]


def plain(value: Any, most: int = NAME_MOST) -> str:
    """A value from a person or from Stripe as a mail may show it: text without control characters, trimmed and bounded."""
    if not isinstance(value, str):
        return ""
    kept = "".join(" " if unicodedata.category(c).startswith("C") else c for c in value)
    return " ".join(kept.split())[:most]


def money(amount: int, currency: str) -> str:
    """An amount Stripe gives in the currency's smallest unit, written as a person reads it: `$20.00`, `¥500`, `5.250 KWD`."""
    code = currency.lower()
    places = 0 if code in ZERO_DECIMAL else 3 if code in THREE_DECIMAL else 2
    figure = f"{amount / 10**places:,.{places}f}"
    symbol = SYMBOLS.get(code)
    return f"{symbol}{figure}" if symbol else f"{figure} {code.upper()}"


def day(moment: datetime) -> str:
    """A day as the mails write it, in UTC: `December 19, 2026`."""
    moment = moment.astimezone(timezone.utc)
    return f"{moment:%B} {moment.day}, {moment.year}"


def invoice_link(url: Any) -> str | None:
    """Stripe's hosted page of an invoice, or `None` for a value that is not on Stripe's own prefix (`INVOICE_PREFIX`)."""
    if (
        isinstance(url, str)
        and url.startswith(INVOICE_PREFIX)
        and len(url) <= 2048
        and plain(url, 2048) == url
    ):
        return url
    return None


def greeting(name: str) -> str:
    """How a mail opens, by the person's name where the account has one."""
    first = plain(name).split(" ")[0] if plain(name) else ""
    return f"Hi {first}," if first else "Hi there,"


def button(label: str, href: str) -> str:
    """The mail's one button: a table cell of the app's lime, with Obsidian words, that every client draws."""
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:28px 0 4px">'
        f'<tr><td bgcolor="{LIME}" style="background:{LIME};border-radius:10px">'
        f'<a href="{escape(href)}" style="display:inline-block;padding:13px 22px;font-family:{FONT};font-size:15px;'
        f'font-weight:600;line-height:20px;color:{INK};text-decoration:none;border-radius:10px">{escape(label)}</a>'
        "</td></tr></table>"
    )


def facts_table(rows: list[tuple[str, str]]) -> str:
    """A receipt's small table: each fact's label on the left and its value on the right, both escaped."""
    cells = "".join(
        f'<tr><td style="padding:10px 0;border-top:1px solid {LINE};font-family:{FONT};font-size:14px;line-height:20px;'
        f'color:{FAINT}">{escape(label)}</td>'
        f'<td align="right" style="padding:10px 0;border-top:1px solid {LINE};font-family:{FONT};font-size:14px;'
        f'line-height:20px;color:{CHALK};font-weight:600">{escape(value)}</td></tr>'
        for label, value in rows
    )
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="margin:20px 0 0;border-bottom:1px solid {LINE}">{cells}</table>'
    )


def page(
    site: str,
    preheader: str,
    heading: str,
    lines: list[str],
    reason: str,
    action: tuple[str, str] | None = None,
    extra: str = "",
) -> str:
    """A whole mail's HTML around its words: the wordmark, the heading, the lines, `extra`, the button, and the footer.

    `heading`, `lines`, `reason`, and the button's label are text, escaped
    here; `extra` is HTML a template built from escaped values (`facts_table`).
    """
    home = site.rstrip("/")
    body = "".join(
        f'<p style="margin:0 0 14px;font-family:{FONT};font-size:16px;line-height:24px;color:{CHALK}">{escape(line)}</p>'
        for line in lines
    )
    address = "<br>".join(escape(line) for line in POSTAL_ADDRESS)
    small = f"margin:0 0 10px;font-family:{FONT};font-size:12px;line-height:18px;color:{FAINT}"
    return (
        '<!DOCTYPE html><html lang="en" xmlns="http://www.w3.org/1999/xhtml"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">'
        f"<title>{escape(heading)}</title>"
        f"<style>:root{{color-scheme:light dark;supported-color-schemes:light dark}}"
        f"@media (max-width:600px){{.column{{width:100%!important}}.pad{{padding:28px 22px!important}}}}</style>"
        f'</head><body style="margin:0;padding:0;background:{INK}" bgcolor="{INK}">'
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all">{escape(preheader)}</div>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{INK}" '
        f'style="background:{INK}"><tr><td align="center" style="padding:32px 12px">'
        f'<table role="presentation" class="column" width="{WIDTH}" cellpadding="0" cellspacing="0" border="0" '
        f'style="width:{WIDTH}px;max-width:100%">'
        f'<tr><td style="padding:0 4px 20px"><a href="{escape(home)}{APP_PATH}" style="text-decoration:none;color:{CHALK}">'
        f'<img src="{escape(home)}{LOGO_PATH}" width="{LOGO_WIDTH}" height="{LOGO_HEIGHT}" alt="{PRODUCT}" '
        f'style="display:block;border:0;outline:none;width:{LOGO_WIDTH}px;height:{LOGO_HEIGHT}px;font-family:{FONT};'
        f'font-size:22px;font-weight:700;line-height:32px;color:{CHALK}"></a></td></tr>'
        f'<tr><td class="pad" bgcolor="{CARD}" style="background:{CARD};border:1px solid {LINE};border-radius:14px;'
        f'padding:36px 36px 32px">'
        f'<h1 style="margin:0 0 18px;font-family:{FONT};font-size:24px;line-height:30px;font-weight:700;'
        f'color:{CHALK}">{escape(heading)}</h1>{body}{extra}'
        f"{button(*action) if action else ''}"
        "</td></tr>"
        f'<tr><td style="padding:24px 4px 0"><p style="{small}">{escape(reason)}</p>'
        f'<p style="{small}">{address}</p>'
        f'<p style="{small}"><a href="{escape(home)}" style="color:{MUTED};text-decoration:underline">'
        f"{escape(home.split('://', 1)[-1])}</a></p></td></tr>"
        "</table></td></tr></table></body></html>"
    )


def text_page(
    site: str,
    heading: str,
    lines: list[str],
    reason: str,
    action: tuple[str, str] | None = None,
    facts: list[tuple[str, str]] | None = None,
) -> str:
    """A whole mail's plain text: the heading, the lines, the facts, the button as a link, and the same footer."""
    parts = [heading, "", *[line + "\n" for line in lines]]
    if facts:
        parts += [f"{label}: {value}" for label, value in facts] + [""]
    if action:
        parts += [f"{action[0]}: {action[1]}", ""]
    parts += ["--", reason, "", *POSTAL_ADDRESS, site.rstrip("/"), ""]
    return "\n".join(parts)


def welcome(site: str, name: str) -> Message:
    """The mail a new account gets once: what Moody is, and one button to open the studio and start a project."""
    home = site.rstrip("/")
    heading = f"Welcome to {PRODUCT}"
    lines = [
        greeting(name),
        f"{PRODUCT} is your creative agent. Describe a film, a game, a song, or a 3D world, and {PRODUCT} builds it "
        "with you, step by step.",
        "Your first project is one sentence away.",
    ]
    action = ("Start a project", f"{home}{APP_PATH}")
    reason = f"You're getting this because you just made a {PRODUCT} account with this address."
    return Message(
        subject=f"Welcome to {PRODUCT}",
        html=page(
            site,
            "Your creative agent is ready. Start your first project.",
            heading,
            lines,
            reason,
            action,
        ),
        text=text_page(site, heading, lines, reason, action),
    )


@dataclass(frozen=True)
class Receipt:
    """What a receipt says of a paid invoice: what was bought, when, how much, its number, and Stripe's page of it."""

    item: str
    paid_at: datetime
    amount: int
    currency: str
    number: str | None = None
    link: str | None = None


def payment_received(site: str, name: str, receipt: Receipt) -> Message:
    """The receipt for an invoice paid for more than nothing: a small table of it, and its page on Stripe."""
    home = site.rstrip("/")
    total = money(receipt.amount, receipt.currency)
    heading = "Thanks, your payment went through"
    lines = [
        greeting(name),
        f"We received {total} for {plain(receipt.item)}. Here are the details.",
    ]
    facts = [("For", plain(receipt.item)), ("Date", day(receipt.paid_at))]
    if receipt.number:
        facts.append(("Invoice", plain(receipt.number, 40)))
    facts.append(("Amount paid", total))
    link = invoice_link(receipt.link)
    action = (
        ("View invoice", link) if link else ("Open Billing", f"{home}{BILLING_PATH}")
    )
    reason = f"You're getting this because of a payment on your {PRODUCT} account."
    return Message(
        subject=f"Your {PRODUCT} receipt",
        html=page(
            site,
            f"{total} received for {plain(receipt.item)}.",
            heading,
            lines,
            reason,
            action,
            facts_table(facts),
        ),
        text=text_page(site, heading, lines, reason, action, facts),
    )


def payment_failed(
    site: str, name: str, item: str, amount: int, currency: str
) -> Message:
    """The mail for a renewal or a plan change whose payment failed: what happened, and one button to Billing."""
    home = site.rstrip("/")
    total = money(amount, currency)
    heading = "Your payment didn't go through"
    lines = [
        greeting(name),
        f"We tried to take {total} for {plain(item)}, and the payment was declined.",
        "Update your card in Billing to keep your plan going. It only takes a minute.",
    ]
    action = ("Update your card", f"{home}{BILLING_PATH}")
    reason = f"You're getting this because a payment on your {PRODUCT} account failed."
    return Message(
        subject=f"Your {PRODUCT} payment didn't go through",
        html=page(
            site,
            f"Update your card to keep your {PRODUCT} plan.",
            heading,
            lines,
            reason,
            action,
        ),
        text=text_page(site, heading, lines, reason, action),
    )


def scheduled_task(site: str, name: str, title: str, status: str, reason: str | None, paused: bool) -> Message:
    """The mail for a scheduled task that paused itself, or a one-off that did not go out: which, why, and one button.

    `status` is its run's (`needs_you`, `failed`, or `missed`), or `paused` for a task paused with no run.
    """
    home = site.rstrip("/")
    task = plain(title)
    if paused:
        heading = "A scheduled task paused itself"
        said = f"{PRODUCT} paused \u201c{task}\u201d, so it will not run again until you resume it."
    elif status == "needs_you":
        heading = "A scheduled task needs you"
        said = f"{PRODUCT} could not finish \u201c{task}\u201d without you."
    else:
        heading = "A scheduled task did not go out"
        said = f"{PRODUCT} could not run \u201c{task}\u201d as planned."
    lines = [greeting(name), said]
    if why := plain(reason, 300):
        lines.append(f"Why: {why}")
    action = ("Open Moody", f"{home}{APP_PATH}")
    reason_line = f"You're getting this because you scheduled a task on your {PRODUCT} account."
    return Message(
        subject=heading,
        html=page(site, said, heading, lines, reason_line, action),
        text=text_page(site, heading, lines, reason_line, action),
    )


def storage_filling(
    site: str,
    by_size: bool,
    urgent: bool,
    share: float,
    used: int,
    most: int,
    folders: list[tuple[str, str]],
    test: bool = False,
) -> Message:
    """The operator's mail that the workspace Volume is filling up: how full, what happens when it is, and what holds the most.

    `used` and `most` are files and folders, or bytes where `by_size`, and
    then `most` is what Modal stores at no charge rather than a limit.
    `folders` are the fullest, each with what it holds. A `test` says so in
    its subject and its first line.
    """
    percent = f"{int(share * 100)}%"
    if by_size:
        heading = f"{PRODUCT}'s storage is at {percent} of Modal's free allowance"
        lines = [
            f"It holds {used / 2**30:,.0f} GiB of the {most / 2**30:,.0f} GiB a month Modal stores at no charge.",
            "Nothing stops working past that, but Modal bills for what is over it.",
        ]
    else:
        heading = f"{PRODUCT}'s storage is {percent} full"
        lines = [
            f"It holds {used:,} of the {most:,} files and folders it has room for.",
            "When it is full, no project can save a new file.",
        ]
    lines += [
        "What to do: free space, starting with what can be made again. That is Unreal's shader cache "
        "(.unreal/DerivedDataCache), and Git's downloaded assets (.git/lfs/objects) once GitHub is known to have them. "
        "Anything else may be someone's only copy.",
        "What holds the most:",
    ]
    if test:
        lines.insert(0, "This is a test. The figures are real, and nothing is wrong.")
    reason = f"You're getting this because you run {PRODUCT}. It goes to you alone; customers are never told."
    mark = "Test: " if test else "URGENT: " if urgent else ""
    facts = [(plain(name, 120), plain(held)) for name, held in folders]
    return Message(
        subject=mark + heading,
        html=page(site, lines[0], mark + heading, lines, reason, extra=facts_table(facts)),
        text=text_page(site, mark + heading, lines, reason, facts=facts),
    )


def write_samples(folder: str | Path, site: str = "https://moody.tools") -> list[Path]:
    """Write every template, with invented data, as `<template>.html` and `<template>.txt` in a folder; the HTML files.

    For looking at the mails in a browser or a mail client's preview, from
    `moody/control`: `python -c "import mail; mail.write_samples('/tmp/mail')"`.
    """
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    paid = datetime(2026, 12, 19, 15, 30, tzinfo=timezone.utc)
    samples = {
        "welcome": welcome(site, "Robin Example"),
        "payment_received": payment_received(
            site,
            "Robin Example",
            Receipt(
                "Moody Plus",
                paid,
                2000,
                "usd",
                "A1B2C3D4-0001",
                "https://invoice.stripe.com/i/acct_example/test_example",
            ),
        ),
        "payment_failed": payment_failed(
            site, "Robin Example", "Moody Plus", 2000, "usd"
        ),
        "scheduled_task": scheduled_task(
            site, "Robin Example", "Post the teaser", "missed", "Moody could not run it within 6 hours of its time.", False
        ),
        "storage_filling": storage_filling(
            site, False, True, 0.874, 437_012, 500_000, [("Example game", "143,701 files and folders, 35.4 GB"), ("shared/unreal", "3,899 files and folders, 90.9 GB")]
        ),
    }
    written = []
    for name, message in samples.items():
        (out / f"{name}.html").write_text(message.html)
        (out / f"{name}.txt").write_text(
            f"Subject: {message.subject}\n\n{message.text}"
        )
        written.append(out / f"{name}.html")
    return written
