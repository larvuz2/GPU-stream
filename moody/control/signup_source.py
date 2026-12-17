# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Where an account came from: what its browser saw on arriving, and what the person answered when asked.

The operator wants to know where sign-ups come from, so two facts are kept
per account, each once, in a row of `signup_sources` (its migration,
`20261231000000_signup_source.sql`):

- The arrival: what the person's browser saw when it first landed on the
  site, which the page keeps and sends after sign-in (`POST /v1/me/source`):
  the referring site, the campaign tags of the address it landed on
  (`utm_source`, `utm_medium`, `utm_campaign`, `ref`), the path it landed on,
  and when. It is kept only where the browser recorded it before the account
  existed: its time parses and is no later than the account's making plus
  `SIGNUP_LEEWAY` (clock skew, and the sign-up itself). An account made
  before the page kept arrivals has none in its browser, so its next visit
  would send a fresh one, stamped then, that was never its first; that one,
  and one with no usable time, is left out without a word. The first arrival
  written stands; a later one, from another browser of the same account, is
  left out the same way.
- The answer: what the person picked when the page asked how they found
  Moody, one of the catalog's `signup_sources` ids (`Catalog.signup_sources`,
  the one list of them) with the few words they may add (`detail`), or that
  they skipped the question. Either is written once; a later answer or skip is
  left out the same way. Once either is kept the account counts as asked
  (`asked`), which `GET /v1/me` says so the page asks no more.

The browser is not trusted, so every value is cleaned here before it is
written (`arrival`, `plain`): stripped of control and format characters,
trimmed, and cut to the table's bounds, empty becoming nothing. The referrer
is kept only as a bare public host name (`brand.domain_of`, which takes a host
or a whole address), and left out where it is the site's own; the landing
place only as a path, without its query or fragment; and the whole arrival
only where its time parses, is no later than now plus `CLOCK_SKEW` nor than
the account's making plus `SIGNUP_LEEWAY`, and is at most `ARRIVAL_OLDEST`
before the account was made.

The rows are read by the operator alone (`admin.Reports.users`), which shows
each account's row (`view`) and how many accounts gave each answer
(`tally`). No value is logged at INFO.
"""

from __future__ import annotations

import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Collection, Mapping

from brand import ADDRESS_MOST, NotADomain, domain_of

TABLE = "signup_sources"
# The bounds the table's checks hold: a host name (RFC 1035), a campaign tag, a path, a detail, and an answer's id
REFERRER_MOST = 253
TAG_MOST = 100
LANDING_MOST = 200
DETAIL_MOST = 200
ANSWER_MOST = 40
# The campaign tags of an arrival, each kept as the column of its name
TAGS = ("utm_source", "utm_medium", "utm_campaign", "ref")
# The columns an arrival writes; a row with any of them set has its arrival
ARRIVAL_COLUMNS = ("referrer", *TAGS, "landing", "arrived_at")
# How long before the account was made an arrival's time may be and still be kept: a browser that kept an older one
# kept it too long
ARRIVAL_OLDEST = timedelta(days=90)
# How long after the account was made an arrival's time may be (clock skew, and the sign-up itself), and how far
# ahead of the control plane's clock a browser's may run
SIGNUP_LEEWAY = timedelta(minutes=10)
CLOCK_SKEW = timedelta(minutes=2)
# What the operator's page shows of a row (`view`)
VIEW_COLUMNS = ("referrer", *TAGS, "landing", "answer", "detail", "skipped")
# The tally's entries for an account that skipped the question and one that has not answered it, by id and name
SKIPPED = ("skipped", "Skipped")
UNASKED = ("unasked", "Not asked yet")


def plain(value: Any, most: int) -> str | None:
    """A text value as kept: without control or format characters, trimmed, at most `most` characters, or `None` where nothing is left.

    Anything but a string is nothing.
    """
    if not isinstance(value, str):
        return None
    text = "".join(character for character in value if unicodedata.category(character)[0] != "C").strip()
    return text[:most].strip() or None


def referrer_host(value: Any, own_host: str | None) -> str | None:
    """The bare lowercase public host of a referrer given as a host or a whole address, or `None`.

    `None` where it names no public site (`brand.domain_of`) or is the site's
    own host, `own_host`, which a visit inside the site would report.
    """
    text = plain(value, ADDRESS_MOST)
    if text is None:
        return None
    try:
        host = domain_of(text)
    except NotADomain:
        return None
    if host == own_host or len(host) > REFERRER_MOST:
        return None
    return host


def site_host(site_url: str) -> str | None:
    """The site's own host as a referrer would name it (`brand.domain_of`), or `None` where it names no public site."""
    try:
        return domain_of(site_url)
    except NotADomain:
        return None


def landing_path(value: Any) -> str | None:
    """The path a browser landed on, starting with `/`, without its query or fragment, at most `LANDING_MOST` characters, or `None`."""
    text = plain(value, ADDRESS_MOST)
    if text is None:
        return None
    path = text.split("?", 1)[0].split("#", 1)[0]
    if not path.startswith("/"):
        return None
    return path[:LANDING_MOST]


def arrival_time(value: Any, now: datetime, made: datetime) -> str | None:
    """An arrival's time as ISO 8601 in UTC, or `None` where it does not show the browser arrived before the account was made.

    `None` where it does not parse, is later than `now` plus `CLOCK_SKEW` or
    than `made` (the account's making) plus `SIGNUP_LEEWAY`, or is more than
    `ARRIVAL_OLDEST` before `made`. A time without a zone is read as UTC.
    """
    if not isinstance(value, str):
        return None
    try:
        when = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    if when > now + CLOCK_SKEW or when > made + SIGNUP_LEEWAY or when < made - ARRIVAL_OLDEST:
        return None
    return when.astimezone(timezone.utc).isoformat()


def arrival(given: Mapping[str, Any], own_host: str | None, now: datetime, made: datetime) -> dict[str, str]:
    """The columns an arrival the browser sent writes, each cleaned, with those left empty left out; none where its time is not usable.

    `given` is the request's `arrival` object, whose `at` becomes
    `arrived_at`; a field it does not name, or names with anything but a
    string, is nothing. `made` is when the account was made: an arrival
    whose `at` does not show it came before then (`arrival_time`) writes
    nothing at all.
    """
    at = arrival_time(given.get("at"), now, made)
    if at is None:
        return {}
    found = {
        "referrer": referrer_host(given.get("referrer"), own_host),
        **{tag: plain(given.get(tag), TAG_MOST) for tag in TAGS},
        "landing": landing_path(given.get("landing")),
        "arrived_at": at,
    }
    return {column: value for column, value in found.items() if value is not None}


def has_arrival(row: Mapping[str, Any]) -> bool:
    """Whether a row holds its arrival: any of its columns set."""
    return any(row.get(column) is not None for column in ARRIVAL_COLUMNS)


def asked(row: Mapping[str, Any] | None) -> bool:
    """Whether an account was asked how it found Moody: its row holds an answer or a skip."""
    return row is not None and (row.get("answer") is not None or bool(row.get("skipped")))


def view(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """An account's row as the operator's page shows it (`VIEW_COLUMNS`), or `None` where it has none."""
    if row is None:
        return None
    return {column: bool(row.get(column)) if column == "skipped" else row.get(column) for column in VIEW_COLUMNS}


def tally(rows: Mapping[str, Mapping[str, Any]], users: Collection[str], names: Mapping[str, str]) -> list[dict[str, Any]]:
    """How many of `users` gave each answer, skipped, or were not asked yet, most frequent first.

    `rows` are the accounts' rows by their id, and `names` the catalog's
    answers' names by id; an answer the catalog no longer lists is named by
    its id. Entries of one count keep the catalog's order, then skipped, then
    not asked, then any other.
    """
    counts: Counter[str] = Counter()
    for user in users:
        row = rows.get(user)
        if row is not None and row.get("answer") is not None:
            counts[str(row["answer"])] += 1
        elif row is not None and row.get("skipped"):
            counts[SKIPPED[0]] += 1
        else:
            counts[UNASKED[0]] += 1
    labels = {**names, SKIPPED[0]: SKIPPED[1], UNASKED[0]: UNASKED[1]}
    order = {answer: index for index, answer in enumerate(labels)}
    ranked = sorted(counts.items(), key=lambda item: (-item[1], order.get(item[0], len(order)), item[0]))
    return [{"id": answer, "name": labels.get(answer, answer), "count": count} for answer, count in ranked]
