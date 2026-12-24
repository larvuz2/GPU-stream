# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A project's ads plan, the figures kept of its campaigns, and what is worked out of them.

Everything here is a function of what it is given: the rows are `Sessions`'s to
read and write (`Sessions.ads_overview` and its neighbors), and the calls and
approvals the agent's (`Agent.tool_ads`).

**The plan** (`plan_of`) is what the person wants of their ads: an objective in
their words, a budget for each calendar week or month, up to four metrics
(`METRICS`), the first of which decides, and notes. No strategy is kept or
implied here.

**The period** (`period_of`) is the calendar month, or the week from Monday to
Sunday, that holds today's date in UTC: an ad account's own time zone is not
known to Moody, so for a few hours around midnight the period may be the one
before or after the account's own.

**A reading** (`reading_of`) is what a platform said of one account over one
span of days, by campaign. A model hands it over, so a figure is taken only
where the platform said it: the reading cites platform reads made earlier in
the same turn, whose answers `Answers` keeps, and gives for each figure the
digits as they stand in the answer and the unit they are in (1, or 100 for
cents, or 1000000 for micros). The digits are looked for among the answer's
whole numbers (`numbers_in`), so `38` is not found in `1380`, `38.5`, `act_38`,
or a date, and the division by the unit is made here. A campaign's id has to be
in the read its figures come from, or in that read's arguments. What this does
not show is that a figure is its campaign's own rather than its neighbor's in
the same answer, or that the span is the one the platform was asked for.
Names and statuses are the model's to give, and so is that an account has no
campaigns: such a reading holds no figure to look for, so each read it cites has
to be of that very account.

**The overview** (`chosen`, `overview`) is what the page shows. Its figures are
one reading for each connected account: under a plan, the latest of those that
start on the period's first day; where no account has one, the latest reading of
the newest span any account was read for. The span before it, of as many days,
is there to compare with only where every account counted has a reading of it.
Metrics that are ratios (`metrics`) are worked out of the sums each time, never
kept, and one with nothing to divide by is `None`, as is a sum no campaign gave
a figure for: `None` is "not known", and never 0. A reading with no campaigns
is known: nothing ran, so nothing was spent, shown, clicked, or got, and its
sums and counts are 0 while its ratios, with nothing to divide by, are `None`.
Sums never cross currencies: under a plan they are the plan's currency's alone,
and without one there are none where the accounts differ. A connected account
with no reading among those shown is named (`unread_accounts`), because until
the list is empty the sums are of a part of what the project spends.
"""

from __future__ import annotations

import json
import re
import threading
from calendar import monthrange
from collections import OrderedDict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

# The metrics a plan is judged by, each by its id and as a person reads it
METRICS = {
    "spend": "spend", "results": "results", "cost_per_result": "cost per result", "roas": "return on ad spend (ROAS)",
    "clicks": "clicks", "ctr": "click-through rate (CTR)", "cpc": "cost per click (CPC)", "impressions": "impressions",
    "cpm": "cost per thousand impressions (CPM)",
}
# The same metrics as the page names them (`METRIC_NAMES` in `web/src/studio/ads/figures.ts`), for a sentence the person reads
METRIC_LABELS = {
    "spend": "Spend", "results": "Results", "cost_per_result": "Cost per result", "roas": "Return on ad spend", "clicks": "Clicks",
    "ctr": "Click-through rate", "cpc": "Cost per click", "impressions": "Impressions", "cpm": "Cost per 1,000 views",
}
KPIS_MOST = 4
PERIODS = ("week", "month")
OBJECTIVE_MOST = 1_000
NOTES_MOST = 2_000
BUDGET_MOST = 1_000_000_000
CURRENCY = re.compile(r"[A-Z]{3}")
# The longest reason of a change, one sentence, and how much is kept of its plain line, of what its card said, and of a platform's error
REASON_MOST = 300
CHANGE_MOST = 500
DETAIL_MOST = 4_000
ERROR_MOST = 1_000
# The figures a reading holds of a campaign: those in the account's currency, and those that count
MONEY_FIGURES = ("spend", "result_value")
COUNT_FIGURES = ("impressions", "clicks", "results")
FIGURES = (*MONEY_FIGURES, *COUNT_FIGURES)
# How many of the unit a figure is given in make one: whole units, cents, a thousandth, and Google's micros
UNITS = (1, 100, 1_000, 1_000_000)
MICROS = 1_000_000
STATUSES = ("active", "paused", "ended", "other")
CAMPAIGNS_MOST = 200
CAMPAIGN_ID_MOST = 100
NAME_MOST = 200
RESULT_NAME_MOST = 100
# The longest span of days one reading covers
SPAN_MOST = 366
# The platform reads of a turn whose answers are kept, the oldest given up first
ANSWERS_MOST = 12
# The largest page of decisions, and how many of them, and of the newest readings, an overview looks at
DECISIONS_MOST = 50
DECISIONS_SHOWN = 5
READINGS_READ = 500
# How much of the objective the project's state says
OBJECTIVE_SAID = 120

# A number as an answer writes one, whole: with or without a thousands separator, and a decimal point
NUMBER = re.compile(r"-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?")
# What a number is written among: a run of these is one word, so a number inside an id, a date, or a time is no number
RUN = re.compile(r"[\w.,:%+\-]+")
# The name a value follows in a text: `"spend": "`, `spend=`
KEYED = re.compile(r"([A-Za-z_][\w.]*)[\"']?\s*[:=]\s*[\"']?$")
KEYED_PIECE = re.compile(r"([A-Za-z_][\w.]*):(.+)")


class AdsError(ValueError):
    """What is wrong with a plan, a reason, or a reading, as a sentence that names the field or the figure.

    The sentence is worded for the agent. `person` is the same refusal for
    the person who filled in the page's form: the same sentence, unless a
    rule gives one of its own, so a rule is checked in one place whoever is
    told.
    """

    def __init__(self, message: str, person: str | None = None) -> None:
        super().__init__(message)
        self.person = person or message


# The plan


def plan_of(given: dict[str, Any]) -> dict[str, Any]:
    """A plan's fields as they are kept, from what the page or the agent gave; a field that is no plan's is left out.

    Raises:
        AdsError: A field is missing or out of its range, named in the sentence.
    """
    objective = _words(given.get("objective"), "objective", OBJECTIVE_MOST)
    if not objective:
        raise AdsError("objective: say what the ads are for, in the person's words.", "objective: say what your ads are for.")
    budget = given.get("budget")
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or not 0 < budget <= BUDGET_MOST:
        raise AdsError(f"budget: give a number greater than 0 and at most {BUDGET_MOST:,}.")
    currency = given.get("currency")
    currency = currency.strip().upper() if isinstance(currency, str) else ""
    if not CURRENCY.fullmatch(currency):
        raise AdsError("currency: give its three-letter code, such as USD.")
    period = given.get("period")
    if period not in PERIODS:
        raise AdsError("period: the budget is for each week or each month.")
    kpis = given.get("kpis")
    if (
        not isinstance(kpis, list)
        or not 1 <= len(kpis) <= KPIS_MOST
        or any(not isinstance(kpi, str) or kpi not in METRICS for kpi in kpis)
        or len(set(kpis)) != len(kpis)
    ):
        raise AdsError(
            f"kpis: give one to {KPIS_MOST} different metrics, the deciding one first, of {', '.join(METRICS)}.",
            f"kpis: pick one to {KPIS_MOST} different ones, the one that decides first, of {', '.join(METRIC_LABELS.values())}.",
        )
    notes = given.get("notes")
    return {
        "objective": objective, "budget": budget, "currency": currency, "period": period, "kpis": list(kpis),
        "notes": "" if notes is None else _words(notes, "notes", NOTES_MOST),
    }


def _words(value: Any, field: str, most: int) -> str:
    """A text field without the space around it, refused where it is no text or is too long."""
    if value is None:
        return ""
    if not isinstance(value, str):
        raise AdsError(f"{field}: give it as text.")
    # Postgres takes no NUL in a text
    words = value.replace("\0", "").strip()
    if len(words) > most:
        raise AdsError(f"{field}: keep it to {most:,} characters.")
    return words


def plan_view(row: dict[str, Any] | None) -> dict[str, Any] | None:
    """A plan as the page and the agent see it, or nothing."""
    if row is None:
        return None
    return {
        **{key: row[key] for key in ("objective", "budget", "currency", "period", "kpis", "notes")},
        "created_at": stamp(row["created_at"]), "updated_at": stamp(row["updated_at"]),
    }


def amount(value: float, currency: str) -> str:
    """An amount of money as a person reads it: `1,500 USD`, `412.50 USD`."""
    said = f"{Decimal(str(value)):,.2f}"
    return f"{said.removesuffix('.00')} {currency}"


def plan_card(plan: dict[str, Any]) -> str:
    """What the person is asked to approve of a plan: every field of it, in plain words."""
    first, *others = (METRICS[kpi] for kpi in plan["kpis"])
    parts = [
        f"Sets this project's ads plan. Objective: {plan['objective'].rstrip('.')}.",
        f"Budget: {amount(plan['budget'], plan['currency'])} each {plan['period']}.",
        f"Judged by: {first}" + (f", then {', '.join(others)}." if others else "."),
    ]
    if plan["notes"]:
        parts.append(f"Notes: {plan['notes'].rstrip('.')}.")
    parts.append("This changes nothing on the ad platforms and spends nothing; every change there still asks you.")
    return " ".join(parts)


def plan_line(plan: dict[str, Any], read_at: str | None) -> str:
    """The plan in one line, for the project's state."""
    objective = " ".join(plan["objective"].split())
    if len(objective) > OBJECTIVE_SAID:
        objective = objective[: OBJECTIVE_SAID - 1].rstrip() + "…"
    return (
        f"Ads plan: {objective} | {amount(plan['budget'], plan['currency'])} each {plan['period']} | judged by "
        f"{METRICS[plan['kpis'][0]]} | figures {f'last read {read_at[:16]}Z' if read_at else 'never read'}"
    )


def reason_of(given: Any) -> str:
    """The reason of a change, on one line.

    Raises:
        AdsError: There is none, or it is longer than a sentence.
    """
    reason = " ".join(given.replace("\0", "").split()) if isinstance(given, str) else ""
    if not reason:
        raise AdsError(
            "This changes the person's ads, so give `reason`: one sentence they understand, saying why. It is on the card "
            "they approve and in the log of changes."
        )
    if len(reason) > REASON_MOST:
        raise AdsError(f"`reason` is one sentence of at most {REASON_MOST} characters.")
    return reason


# Days


def period_of(period: str, today: date) -> tuple[date, date]:
    """The first and the last day of the calendar month, or of the week from Monday, that holds a day."""
    if period == "week":
        monday = today - timedelta(days=today.weekday())
        return monday, monday + timedelta(days=6)
    return today.replace(day=1), today.replace(day=monthrange(today.year, today.month)[1])


def previous_span(since: date, until: date) -> tuple[date, date]:
    """The span of as many days that ends the day before one begins."""
    return since - (until - since) - timedelta(days=1), since - timedelta(days=1)


def stamp(value: str) -> str:
    """A time of the database's in UTC with a `Z`, to the microsecond, so an address can carry it as it is."""
    return moment(value).isoformat().replace("+00:00", "Z")


def moment(value: str) -> datetime:
    """The time a text says, in UTC, which one that names no zone is in.

    Raises:
        ValueError: It says none.
    """
    found = datetime.fromisoformat(value)
    return (found if found.tzinfo else found.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)


# What a turn's platform reads answered, and the numbers in it


@dataclass(frozen=True)
class Answer:
    """One platform read of a turn: its platform, the account it named (empty where it named none), and what it asked and answered."""

    platform: str
    account: str
    arguments: str
    text: str


class Answers:
    """The latest platform reads of one turn, by the ids the agent cites them by (`r1`, `r2`).

    Each text is what the model was shown, which the caller bounds, and at
    most `ANSWERS_MOST` are held, so a turn that reads all day holds no more
    than that. Calls run at once, so a read is numbered and kept under a lock.
    """

    def __init__(self) -> None:
        self._kept: OrderedDict[str, Answer] = OrderedDict()
        self._made = 0
        self._lock = threading.Lock()

    def add(self, answer: Answer) -> str:
        """Keep a read, giving up the oldest where there are too many, and return its id."""
        with self._lock:
            self._made += 1
            name = f"r{self._made}"
            self._kept[name] = answer
            while len(self._kept) > ANSWERS_MOST:
                self._kept.popitem(last=False)
            return name

    def of(self, platform: str) -> dict[str, Answer]:
        """The reads kept of one platform, by id."""
        with self._lock:
            return {name: answer for name, answer in self._kept.items() if answer.platform == platform}


class _Literal(str):
    """A number of a JSON text, as the text spells it."""


def _in_text(text: str) -> Iterator[tuple[str, str]]:
    """Each whole number of a text, as it is written, with the name just before it where there is one.

    A run of `RUN` that is no number is read by its comma-separated pieces,
    so a row of a table is; a comma and three digits are a thousands
    separator wherever they can be one.
    """
    for run in RUN.finditer(text):
        whole = run.group().strip(".,:")
        start = run.start() + run.group().index(whole)
        before = KEYED.search(text, max(0, start - 80), start)
        name = before.group(1) if before else ""
        if NUMBER.fullmatch(whole):
            yield whole, name
            continue
        for place, piece in enumerate(whole.split(",")):
            keyed = KEYED_PIECE.fullmatch(piece)
            named, number = keyed.groups() if keyed else (name if place == 0 else "", piece)
            if NUMBER.fullmatch(number):
                yield number, named


def _in_json(value: Any, name: str = "") -> Iterator[tuple[str, str]]:
    """Each whole number of a JSON value, its own and those in its strings, with the key it is under."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _in_json(item, key)
    elif isinstance(value, list):
        for item in value:
            yield from _in_json(item, name)
    elif isinstance(value, _Literal):
        yield str(value), name
    elif isinstance(value, str):
        for number, inner in _in_text(value):
            yield number, inner or name


def numbers_in(text: str) -> dict[str, set[str]]:
    """The whole numbers of an answer as it writes them, each with the names it stands under.

    An answer that is JSON is read as JSON, so a compact list's commas
    separate; any other, one cut for its length among them, is read as text.
    """
    try:
        found = _in_json(json.loads(text, parse_int=_Literal, parse_float=_Literal))
    except (ValueError, RecursionError):
        found = _in_text(text)
    numbers: dict[str, set[str]] = {}
    for number, name in found:
        numbers.setdefault(number, set()).add(name)
    return numbers


# A reading


def reading_of(given: Any, platform: str, answers: Answers, account: str, currency: str, today: date) -> dict[str, Any]:
    """A reading's row, from what the agent handed over and the turn's reads it cites.

    `account` and `currency` are those of the project's ad account the
    reading names; an account whose currency the platform's listing did not
    give takes the reading's, where one of the platform's answers says it.

    Raises:
        AdsError: The reading cites no read of the turn, or holds a figure its read does not, named in the sentence;
            or a field is missing or out of its range.
    """
    kept = answers.of(platform)
    names = given.get("reads")
    if not isinstance(names, list) or not names or not all(isinstance(name, str) for name in names):
        raise AdsError("reads: name the platform reads of this turn the figures come from, by the `read` id each answer carries.")
    missing = [name for name in names if name not in kept]
    if missing:
        raise AdsError(f"reads: {', '.join(missing)} is no read of this platform kept from this turn. Read the figures again, then record them.")
    cited = {name: kept[name] for name in names}
    other = [name for name, answer in cited.items() if answer.account and answer.account != account]
    if other:
        raise AdsError(f"reads: {', '.join(other)} read another account than {account}.")
    campaigns = given.get("campaigns")
    if campaigns == []:
        unnamed = [name for name, answer in cited.items() if not answer.account]
        if unnamed:
            raise AdsError(
                f"reads: {', '.join(unnamed)} named no account, so it does not show that {account} has no campaigns. Read that "
                "account by its id, then record it."
            )
    since, until = _day(given.get("since"), "since"), _day(given.get("until"), "until")
    if until < since or (until - since).days >= SPAN_MOST:
        raise AdsError(f"until: it is the last day read, from `since` on and within {SPAN_MOST} days of it.")
    # An account's day may be ahead of UTC's by one
    if until > today + timedelta(days=1):
        raise AdsError("until: it is the last day the figures cover, which is not in the future.")
    if not currency:
        currency = str(given.get("currency") or "").strip().upper()
        if not CURRENCY.fullmatch(currency) or not any(_names(answer.text, currency) for answer in kept.values()):
            raise AdsError("currency: Moody does not know this account's. Read the account's details, then give the code they say.")
    if not isinstance(campaigns, list) or len(campaigns) > CAMPAIGNS_MOST or not all(isinstance(one, dict) for one in campaigns):
        raise AdsError(
            f"campaigns: give one entry for each campaign of the span, at most {CAMPAIGNS_MOST}, or an empty list where the account has none."
        )
    numbers = {name: numbers_in(answer.text) for name, answer in cited.items()}
    rows = [_campaign(one, cited, numbers) for one in campaigns]
    ids = [row["campaign"] for row in rows]
    twice = next((one for one in ids if ids.count(one) > 1), None)
    if twice is not None:
        raise AdsError(f"campaigns: {twice} is there twice. Read each campaign's total over the span, not its days.")
    return {
        "platform": platform, "account": account, "currency": currency, "since": since.isoformat(), "until": until.isoformat(),
        "campaigns": rows,
    }


def _day(value: Any, field: str) -> date:
    """A day written as `2027-01-31`."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise AdsError(f"{field}: give the day as YYYY-MM-DD, in the account's time zone.") from None


def _names(text: str, word: str) -> bool:
    """Whether a text holds a word that is no part of a longer one."""
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text) is not None


def _campaign(given: dict[str, Any], cited: dict[str, Answer], numbers: dict[str, dict[str, set[str]]]) -> dict[str, Any]:
    """One campaign of a reading: who it is, and each figure as the platform's answer has it, divided by its unit."""
    campaign = str(given.get("campaign") or "").strip()
    if not campaign or len(campaign) > CAMPAIGN_ID_MOST:
        raise AdsError("campaign: give each campaign's id, as the platform has it.")
    sources = [name for name, answer in cited.items() if _names(answer.text, campaign) or _names(answer.arguments, campaign)]
    if not sources:
        raise AdsError(f"campaign: {campaign} is in none of the reads cited ({', '.join(cited)}).")
    status = given.get("status")
    if status not in STATUSES:
        raise AdsError(f"status: {campaign}'s is one of {', '.join(STATUSES)}.")
    return {
        "campaign": campaign,
        "name": _line(given.get("name"), NAME_MOST),
        "status": status,
        **{figure: _figure(given.get(figure), figure, campaign, {name: numbers[name] for name in sources}) for figure in FIGURES},
        "result_name": _line(given.get("result_name"), RESULT_NAME_MOST),
    }


def _line(value: Any, most: int) -> str:
    """Words the model gave, on one line and cut to a length."""
    return " ".join(str(value).replace("\0", "").split())[:most] if value is not None else ""


def _figure(given: Any, figure: str, campaign: str, numbers: dict[str, dict[str, set[str]]]) -> float | int | None:
    """A figure in whole units, or nothing where the reading gives none.

    Two units that cannot be are refused beside digits that are not there:
    digits with a decimal point are whole units already, and digits an
    answer has only under names that end in `micros` are micros.
    """
    if given is None:
        return None
    digits, unit = (given.get("digits"), given.get("unit")) if isinstance(given, dict) else (None, None)
    if not isinstance(digits, str) or not NUMBER.fullmatch(digits) or isinstance(unit, bool) or unit not in UNITS:
        raise AdsError(
            f"{figure} of {campaign}: give `digits`, a string exactly as the answer writes the number, and `unit`, one of "
            f"{', '.join(map(str, UNITS))}. Leave out a figure the platform did not give."
        )
    named = [found[digits] for found in numbers.values() if digits in found]
    if not named:
        raise AdsError(
            f"{figure} of {campaign}: {digits} is not a number in the answer of {', '.join(numbers)}. Give the digits exactly as "
            "the platform's answer writes them, never one you worked out, and leave the figure out where the answer has none."
        )
    if figure in COUNT_FIGURES and unit != 1:
        raise AdsError(f"{figure} of {campaign}: it is a count, so its unit is 1.")
    if unit != 1 and "." in digits:
        raise AdsError(f"{figure} of {campaign}: {digits} has a decimal point, so it is in whole units and its unit is 1.")
    if unit != MICROS and all(name.lower().endswith("micros") for names in named for name in names):
        raise AdsError(f"{figure} of {campaign}: the answer gives {digits} in micros, so its unit is {MICROS}.")
    value = Decimal(digits.replace(",", "")) / unit
    if not 0 <= value <= 10**15:
        raise AdsError(f"{figure} of {campaign}: {digits} is no figure a campaign can have.")
    return _number(value)


# The overview


def _number(value: Decimal) -> float | int:
    """A decimal as JSON has it, whole where it is whole."""
    return int(value) if value == value.to_integral_value() else float(value)


def _sum(rows: list[dict[str, Any]], figure: str) -> Decimal | None:
    """A figure's sum over the campaigns that have it: nothing where none of them does, and 0 where there are no campaigns at all."""
    found = [Decimal(str(row[figure])) for row in rows if row.get(figure) is not None]
    return sum(found, Decimal(0)) if found or not rows else None


def _ratio(above: Decimal | None, below: Decimal | None, times: int = 1) -> float | int | None:
    """One sum over another to four decimals, or nothing where either is not known or there is nothing to divide by."""
    return _number(round(above * times / below, 4)) if above is not None and below else None


def metrics(rows: list[dict[str, Any]]) -> dict[str, float | int | None]:
    """Every metric (`METRICS`) of some campaigns taken together, from the sums of their figures.

    The campaigns are those of readings that were made, so of none the sums
    are 0; a caller with no reading has no metrics to ask for.
    """
    sums = {figure: _sum(rows, figure) for figure in FIGURES}
    spend, impressions, clicks, results = (sums[figure] for figure in ("spend", "impressions", "clicks", "results"))
    return {
        **{figure: None if sums[figure] is None else _number(sums[figure]) for figure in ("spend", "results", "clicks", "impressions")},
        "cost_per_result": _ratio(spend, results),
        "roas": _ratio(sums["result_value"], spend),
        "ctr": _ratio(clicks, impressions),
        "cpc": _ratio(spend, clicks),
        "cpm": _ratio(spend, impressions, 1_000),
    }


def _span(reading: dict[str, Any]) -> tuple[date, date]:
    """The first and the last day of a reading."""
    return date.fromisoformat(reading["since"]), date.fromisoformat(reading["until"])


def _account(reading: dict[str, Any]) -> tuple[str, str]:
    """The ad account of a reading."""
    return reading["platform"], reading["account"]


def _latest(readings: Iterable[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    """Each account's reading that reaches furthest, and of those the one read last."""
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for reading in sorted(readings, key=lambda one: (one["until"], moment(one["read_at"]))):
        best[_account(reading)] = reading
    return best


def _of_period(reading: dict[str, Any], plan: dict[str, Any], today: date) -> bool:
    """Whether a reading starts on the first day of the plan's current period, and so says what the period spent so far."""
    since, last = period_of(plan["period"], today)
    return _span(reading)[0] == since and _span(reading)[1] <= last


def chosen(plan: dict[str, Any] | None, readings: list[dict[str, Any]], today: date) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The readings an overview shows, one for each account, and those of the span before (the module's docblock).

    Only a reading's account, span, time, and currency are looked at, so the
    caller reads the campaigns of the few chosen.
    """
    current = _latest(one for one in readings if plan is not None and _of_period(one, plan, today))
    if not current and readings:
        newest = max(readings, key=lambda one: (one["until"], moment(one["read_at"])))
        current = _latest(one for one in readings if _span(one) == _span(newest))
    before = {}
    for account, reading in current.items():
        span = previous_span(*_span(reading))
        before.update(_latest(one for one in readings if _account(one) == account and _span(one) == span))
    return list(current.values()), list(before.values())


def overview(
    plan: dict[str, Any] | None,
    current: list[dict[str, Any]],
    before: list[dict[str, Any]],
    decisions: list[dict[str, Any]],
    more_decisions: bool,
    today: date,
    connected: list[dict[str, Any]],
) -> dict[str, Any]:
    """A project's ads as the page shows them, from the readings `chosen` gave, with their campaigns.

    `connected` are the project's ad accounts, each by `platform`,
    `external_id`, and `name`; those no reading shown is of are the
    `unread_accounts`.

    `mixed_currencies` says that not everything read could be summed: the
    accounts differ in currency from one another, or from the plan. `read_at`
    is when the oldest of the readings shown was made, so no figure is older
    than it says. `reading` is the span of the figures shown, from the first
    day to the last day of any account's: under a plan, accounts read on
    different days start together and end apart.
    """
    currencies = {reading["currency"] for reading in current} | ({plan["currency"]} if plan and current else set())
    summed_in = plan["currency"] if plan else next(iter(currencies)) if len(currencies) == 1 else None
    counted = [reading for reading in current if reading["currency"] == summed_in]
    accounts = {_account(reading) for reading in counted}
    compared = [reading for reading in before if _account(reading) in accounts and reading["currency"] == summed_in]
    period = None
    if plan is not None:
        since, until = period_of(plan["period"], today)
        within = [reading for reading in counted if _of_period(reading, plan, today)]
        spent = _sum([row for reading in within for row in reading["campaigns"]], "spend") if within else None
        period = {
            "since": since.isoformat(), "until": until.isoformat(), "budget": plan["budget"], "currency": plan["currency"],
            "spent": None if spent is None else _number(spent), "share": _ratio(spent, Decimal(str(plan["budget"]))),
        }
    campaigns = [_campaign_view(reading, row) for reading in current for row in reading["campaigns"]]
    read = {_account(reading) for reading in current}
    return {
        "plan": plan,
        "read_at": stamp(min((reading["read_at"] for reading in current), key=moment)) if current else None,
        "reading": {
            "since": min(reading["since"] for reading in current), "until": max(reading["until"] for reading in current),
        } if current else None,
        "period": period,
        "totals": metrics([row for reading in counted for row in reading["campaigns"]]) if counted else None,
        "previous": metrics([row for reading in compared for row in reading["campaigns"]]) if counted and len(compared) == len(counted) else None,
        "campaigns": sorted(campaigns, key=lambda row: (row["spend"] is None, -(row["spend"] or 0))),
        "counts": {status: sum(row["status"] == status for row in campaigns) for status in ("active", "paused", "ended")},
        "decisions": decisions,
        "more_decisions": more_decisions,
        "mixed_currencies": len(currencies) > 1,
        "unread_accounts": [
            {"platform": one["platform"], "account": one["external_id"], "name": one["name"]}
            for one in connected if (one["platform"], one["external_id"]) not in read
        ],
    }


def _campaign_view(reading: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    """One campaign of an overview's table."""
    of = metrics([row])
    return {
        "platform": reading["platform"], "account": reading["account"], "campaign": row["campaign"], "name": row["name"],
        "status": row["status"], **{metric: of[metric] for metric in ("spend", "results", "cost_per_result", "clicks", "ctr", "impressions")},
        "result_name": row["result_name"] or None, "currency": reading["currency"],
    }


def decision_view(row: dict[str, Any]) -> dict[str, Any]:
    """A decision as the page sees it."""
    kept = ("id", "platform", "account", "tool", "summary", "change", "detail", "decided_by", "outcome", "error", "agent")
    return {**{key: row[key] for key in kept}, "at": stamp(row["at"])}
