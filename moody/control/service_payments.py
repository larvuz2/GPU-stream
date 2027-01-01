# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Credits, plans, offers, and Stripe: the part of `Sessions` that takes and settles money.

Payments are Stripe's, reached through `billing.py`. An account takes a
monthly or annual plan through Stripe Checkout (`checkout`), at the Price of
the plan's current version and the Coupon of the promotion live then, both
chosen here (`offers.py`); switches it and manages its payment method and
invoices in Stripe's customer portal (`change_plan`, `portal`); and buys
top-ups only beside a plan. What Stripe holds is settled into the account by
one path (`settle_checkout`, `settle_subscription`), which both Stripe's
webhook (`stripe_event`) and the page's return from Stripe (`sync`) take: an
event is a hint that names an object, which is read from Stripe again. A plan
gives a weekly allowance while its subscription holds it, its version's
credits a week (`week_credits`), never credits into the balance, so no
invoice is settled; a top-up's credits are granted once per checkout once it
is paid, by the ledger's unique reference, however often it is reported.
Every checkout is on the account's one Stripe customer, made before its first
(`billing_customer`), and is allowed or refused on the subscriptions Stripe
holds for it then. A refund or a dispute made in Stripe moves no credits: it
is recorded and logged for the operator (`settle_payment_reversal`).

Moody mails a customer four times, through Resend (`mail.py`), only where the
deployment set Resend's key, the sender, and the site (`Config.mail`): a
welcome on the first reading of a new profile whose sign-in address the auth
server says was confirmed (`profile`, `welcome`), a receipt for an invoice
Stripe holds paid for more than nothing (a plan's first payment, a renewal,
or a plan change, `settle_invoice`) and for a paid top-up, which makes no
invoice (`mail_top_up`), and a note for a renewal or a plan change whose
payment failed (`settle_invoice`), and a note when a scheduled task paused itself
or a one-off did not go out (`schedule.notify`). Each goes to the account's own
address, never one a request names, and at most once for its template and key
(`mail_once`, `public.mail_sends`), however often its moment comes round.
"""

from __future__ import annotations

import json
import math
import re
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

import httpx
import billing
import free
import offers
import mail
from guest import inbox_key, network_key
from turn import PLAN_STOPPED
from service_base import Refused, Taken, is_id, log, now

if TYPE_CHECKING:
    from typing import Any, Callable, Iterator
    from service_socials import User

# How long a container goes on charging at the margins it last read before it reads them again (`Sessions.margin`)
MARGIN_SECONDS = 30
# What a checkout says where the page named a version or a promotion that no longer applies (412)
OFFER_CHANGED = "This offer changed. Look at the plans again."
# What a checkout says where Stripe holds the promotion's Coupon spent, which is never replaced by a fresh one (409)
OFFER_SPENT = "That offer has run out. Look at the plans again."


class Missing:
    """The type of `MISSING`: a checkout's promotion the page left out, which is not the `None` it may assert."""


# A promotion a checkout's body did not name: whatever applies now, unlike `None`, which says none was shown
MISSING = Missing()
# What an account granted no sign-up credits for its address is told (`free.throwaway`)
THROWAWAY_MAIL = "Throwaway email addresses get no free credits."
# What the page is told where a cloud engine or a video needs a plan, or credits bought or granted, that the account
# does not have: the words the conversation shows of the same refusal
PLAN_NEEDED = PLAN_STOPPED["message"]
# The ledger's reasons for credits that were paid for or given to an account (`Sessions.funded`): a credit pack, a
# plan's invoice from before the weekly allowance, and an operator's grant. The free sign-up credits (`signup`) are
# not among them, and neither is a refund, which gives back credits a charge took
FUNDED = ("purchase", "plan", "grant")
# What a Stripe object's id looks like, which is what makes one safe in a request's path, and a Checkout's in particular
STRIPE_ID = re.compile(r"[A-Za-z0-9_]{1,255}")
CHECKOUT_ID = re.compile(r"cs_[A-Za-z0-9_]{1,250}")
# The send log of the mail Moody sends (`mail_once`), and how long a claim on a mail may stand before another try takes
# it over: far past a send's bound (`mail.TIMEOUT_SECONDS`), so only a container that ended mid-send leaves one that old
MAIL_SENDS = "mail_sends"
MAIL_CLAIM_SECONDS = 600


class PlanNeeded(Refused):
    """A refusal of a cloud engine or a video to an account without a plan or credits bought or granted (`Sessions.paid_for`).

    It is a 402, the status the page pairs with its way on (choosing a plan
    where the account has none), and the agent is told it apart from a
    refusal at a balance of nothing (`PLAN_NEEDED_CALL`).
    """

    def __init__(self) -> None:
        super().__init__(402, PLAN_NEEDED)


class Payments:
    """Credits, plans, top-ups, offers, margins, and what Stripe holds settled into an account."""

    @staticmethod
    def held_plan(profile: dict[str, Any]) -> str | None:
        """The plan an account's subscription gives it now, or `None`: what every gate on a plan reads."""
        if not profile.get("plan") or profile.get("plan_status") not in billing.PLAN_STATUSES:
            return None
        return str(profile["plan"])

    def public_plan(self, profile: dict[str, Any]) -> dict[str, Any] | None:
        """The account's plan as the API shows it, or `None` where its subscription gives it none.

        Beside the subscription's state it says which version and interval of
        the plan the subscription is on (version 1 monthly for a profile
        settled before versions existed), that version's credits a week
        (`plan_version`), and the change Stripe has scheduled for the
        period's end, if any.
        """
        plan_id = self.held_plan(profile)
        if plan_id is None:
            return None
        version = self.plan_version(profile)
        change = profile.get("plan_change") if isinstance(profile.get("plan_change"), dict) else None
        return {
            "id": plan_id,
            "status": profile["plan_status"],
            "renews_at": profile.get("plan_renews_at"),
            "ends": bool(profile.get("plan_ends")),
            "interval": profile.get("plan_interval") or "month",
            "version": int(profile.get("plan_version") or 1),
            "credits_per_week": version.week_credits if version else 0,
            "change": None if change is None else {key: change.get(key) for key in ("plan", "interval", "at")},
        }

    def plan_version(self, profile: dict[str, Any]) -> offers.Version | None:
        """The version of its plan an account's subscription is on now, or `None` where its subscription gives it no plan.

        It is the version the subscription's Price belongs to (`plan_version`,
        version 1 for a profile settled before versions existed), read
        through the offers book, which is the catalog's plans at version 1
        where the plans table is empty or not migrated; a version the book
        no longer holds reads as the plan's current one.
        """
        plan_id = self.held_plan(profile)
        if plan_id is None:
            return None
        book = self.offers()
        return book.version(plan_id, int(profile.get("plan_version") or 1)) or book.current(plan_id, self.clock())

    def week_credits(self, profile: dict[str, Any]) -> int:
        """The credits an account's plan gives each week: its version's `week_credits`, or none without a plan.

        An account has its plan's allowance while its subscription is under
        one of `billing.PLAN_STATUSES` (active, trialing, or past due),
        monthly or annual alike, and none otherwise; an account exempt from
        the plan (`plan_free`, a team address) has no allowance, only its
        extra credits. The version is the subscription's (`plan_version`), so
        a switch of plans changes the allowance at once, and the database
        keeps what the week already used (`moody_week`).
        """
        version = self.plan_version(profile)
        return version.week_credits if version is not None else 0

    def usage(self, profile: dict[str, Any]) -> dict[str, Any]:
        """The account's credits as a plan's usage: its plan, its week of the plan's allowance, and its extra credits.

        `plan` names the plan as the offers book does, and `week` says
        what of its allowance this week used (`used`, never more than
        `limit`), as a whole percent that reaches 100 only once it is spent,
        and when the week began and resets, in UTC; both are `None` without
        an allowance. The database works the week out (`moody_week`): seven
        days counted from when the subscription began, else from when the
        account was made, and what of it is used is the ledger's sum. `extra`
        holds the extra credits, the balance, spent once the week's
        allowance is.
        """
        extra = float(profile["credits"])
        plan = self.public_plan(profile)
        if plan is None or not float(profile.get("week_credits") or 0) > 0:
            return {"plan": None, "week": None, "extra": {"credits": extra}}
        week = self.store.rpc("moody_week", p_user=profile["id"])
        limit = float(week["limit"])
        if not week.get("starts_at") or not limit > 0:
            return {"plan": None, "week": None, "extra": {"credits": float(week["extra"])}}
        used = round(min(max(float(week["used"]), 0.0), limit), 3)
        starts = datetime.fromisoformat(week["starts_at"]).astimezone(timezone.utc)
        named = self.offers().plans.get(plan["id"]) or {}
        return {
            "plan": {"id": plan["id"], "name": named.get("name", plan["id"])},
            "week": {
                "used": used,
                "limit": int(limit) if limit.is_integer() else limit,
                "percent": 100 if used >= limit else math.floor(used * 100 / limit),
                "starts_at": starts.isoformat(),
                "resets_at": (starts + timedelta(days=billing.WEEK_DAYS)).isoformat(),
            },
            "extra": {"credits": float(week["extra"])},
        }

    @staticmethod
    def spendable(usage: dict[str, Any]) -> float:
        """What an account may spend now, from its `usage`: what is left of the week's allowance and its extra credits."""
        week = usage["week"]
        return usage["extra"]["credits"] + (week["limit"] - week["used"] if week else 0.0)

    def new_subscriber(self, profile: dict[str, Any]) -> bool:
        """Whether an account counts as new for a new-subscribers promotion: no subscription ever, and no plan's credits.

        Every subscription is kept on the profile once settled, ended or not,
        so `stripe_subscription` is the sign; a `plan` row of the ledger is
        that of an account from before it was kept, whose invoices granted
        credits.
        """
        if profile.get("stripe_subscription"):
            return False
        return not self.store.rows("credit_ledger", user_id=f"eq.{profile['id']}", reason="eq.plan", select="id", limit="1")

    def perk_use(self, user_id: str, book: offers.OfferBook, now: datetime) -> list[dict[str, Any]]:
        """An account's live perk claims, each with its end and the units it used today (UTC) and in its claim."""
        if not book.migrated:
            return []
        claims = [row for row in self.store.rows("perk_claims", user_id=f"eq.{user_id}") if offers.utc(row["ends_at"]) > now]
        if not claims:
            return []
        since = min(offers.utc(row["started_at"]) for row in claims)
        used = self.store.every(
            "perk_usage", user_id=f"eq.{user_id}", created_at=f"gte.{since.isoformat()}", select="perk_id,units,created_at", order="id.asc",
        )
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        found = []
        for claim in claims:
            started = offers.utc(claim["started_at"])
            mine = [row for row in used if str(row["perk_id"]) == str(claim["perk_id"]) and offers.utc(row["created_at"]) >= started]
            found.append({
                "id": str(claim["perk_id"]),
                "ends_at": offers.iso(offers.utc(claim["ends_at"])),
                "used_today": offers.number(round(sum(float(row["units"]) for row in mine if offers.utc(row["created_at"]) >= today), 3)),
                "used_period": offers.number(round(sum(float(row["units"]) for row in mine), 3)),
            })
        return found

    def account_perks(self, profile: dict[str, Any]) -> list[dict[str, Any]]:
        """The perks `me` lists: the account's live claims, and the open perks its plan qualifies it to claim."""
        book, now = self.offers(), self.clock()
        if not book.migrated:
            return []
        claimed = {one["id"]: one for one in self.perk_use(profile["id"], book, now)}
        plan_id = self.held_plan(profile) if profile.get("plan_status") in billing.TOP_UP_STATUSES else None
        listed = []
        for perk in book.perks:
            use = claimed.get(perk.id)
            if use is None and not (plan_id and perk.open(now) and plan_id in perk.plan_ids):
                continue
            listed.append({
                "id": perk.id, "headline": perk.headline, "model_label": perk.model_label, "unit": perk.unit,
                "claimed": use is not None, "ends_at": use["ends_at"] if use else offers.iso(perk.end),
                "used_today": use["used_today"] if use else 0, "day_cap": offers.number(perk.day_cap),
                "used_period": use["used_period"] if use else 0, "period_cap": offers.number(perk.period_cap),
            })
        return listed

    def on_team(self, profile: dict[str, Any]) -> bool:
        """Whether an account is one of the deployment's own team: its address is one of `Config.team_emails`."""
        return str(profile.get("email") or "").lower() in self.config.team_emails

    def has_plan(self, profile: dict[str, Any]) -> bool:
        """Whether an account has a plan, or is exempt from needing one, for what a plan opens (`paid_for`).

        It has with a plan (`held_plan`), and is exempt with a team address
        (`on_team`), or one an operator marked `plan_free`. A
        deployment that cannot sell a plan (`Config.billing` is off: no Stripe
        keys, or no site to return to) asks for none, since nobody could get
        one; an account's credits still pay for what it runs.
        """
        return (
            not self.config.billing
            or self.held_plan(profile) is not None
            or bool(profile.get("plan_free"))
            or self.on_team(profile)
        )

    def funded(self, user_id: str) -> bool:
        """Whether credits were bought for or granted to an account: its ledger's rows of `FUNDED` add up to more than nothing.

        The ledger keeps every grant under its reason, so the free sign-up
        credits (`signup`) are told apart from a credit pack (`purchase`), an
        operator's grant (`grant`, a negative one taking a grant back), and an
        old plan's invoice (`plan`). The balance is one pool, so which credits
        a charge spent is not kept: an account funded once stays funded, and
        what it may still run is the balance's to decide, as for any account.
        """
        rows = self.store.every(
            "credit_ledger", user_id=f"eq.{user_id}", reason=f"in.({','.join(FUNDED)})", select="delta", order="id.asc"
        )
        return sum(float(row["delta"]) for row in rows) > 0

    def paid_for(self, profile: dict[str, Any]) -> bool:
        """Whether cloud engines and video are open to an account: a plan or an exemption (`has_plan`), or credits bought or granted (`funded`).

        Credits are what open them, and the one thing kept from an account is
        spending only the free sign-up credits on them, since a throwaway
        account would otherwise run GPU machines and video on credits nobody
        paid for. The agent's own workspace, a machine without a GPU, needs
        none of this: any balance that pays a minute of it opens it
        (`workspace`). Engines in the person's own browser tab and the
        in-browser game need nothing, since they cost nothing; neither do
        pictures, writing, or the conversation, which the sign-up credits pay
        for.
        """
        return self.has_plan(profile) or self.funded(profile["id"])

    def paid_needed(self, user: User) -> None:
        """Refuse a cloud engine or a video to an account they are not open to (`paid_for`).

        Raises:
            PlanNeeded: The account has no plan, is not exempt, and was never bought or granted credits.
        """
        if not self.paid_for(self.profile(user)):
            raise PlanNeeded()

    # What the free sign-up credits open (`free.py`)

    def free_facts(self, profile: dict[str, Any]) -> dict[str, Any] | None:
        """What an account that is not paid for has open, for the page, or `None` for one that is.

        `clips_left` is the free videos still to make (`free.clips_left`),
        `engine_minutes` the whole minutes of each app's machine still open
        (`free.engine_left`), and `throwaway_mail` whether its address is at a
        disposable mail domain, which is why it was granted no credits.
        """
        if not self.config.billing or self.paid_for(profile):
            return None
        return {
            "clips_left": free.clips_left(self, profile["id"]),
            "engine_minutes": {app: free.engine_left(self, profile["id"], app) for app in self.catalog.free.engine_minutes},
            "throwaway_mail": free.throwaway(self, str(profile.get("email") or "")),
        }

    # What things cost

    def margins(self) -> dict[str, float]:
        """Every margin item's percent: the operator's, where the `margins` table has a row for it, else the catalog's.

        What is read is kept for `MARGIN_SECONDS`, so a charge costs no read of
        the database, and an operator's change reaches every container of the
        control plane within that time.
        """
        until, known = self._margins
        if until > time.monotonic():
            return known
        percents = {item: float(entry["percent"]) for item, entry in self.catalog.margins.items()}
        for row in self.store.rows("margins", select="item,percent"):
            if row["item"] in percents:
                percents[row["item"]] = float(row["percent"])
        self._margins = (time.monotonic() + MARGIN_SECONDS, percents)
        return percents

    def margin(self, item: str) -> float:
        """The percent a margin item is charged at now (`margins`).

        Raises:
            KeyError: For an item the catalog does not have.
        """
        return self.margins()[item]

    def forget_margins(self) -> None:
        """Read the margins afresh at their next use: this container's operator just changed one."""
        self._margins = (0.0, {})

    def offers(self) -> offers.OfferBook:
        """What is on offer: the offer tables as read in the last `offers.OFFERS_SECONDS`, as margins are kept.

        The book is kept, not an answer: every answer is computed from it at
        the time it is asked (`public_offers`), so a promotion ends on the
        second it ends in every container whatever was read when. Where the
        tables cannot be read again, the book read before stands, with a
        WARNING; with none read yet, the failure is raised to the caller, which
        on the path of a generation fails it before it runs (`perk_hold`) or
        charges it in full (`charge_generation`).
        """
        until, book = self._offers
        if book is not None and until > time.monotonic():
            return book
        try:
            fresh = offers.read_book(self.store, self.catalog)
        except Exception:
            if book is None:
                raise
            # The book last read stands until the tables answer again; it is at most a few refreshes old
            log.warning("the offer tables could not be read again; the offers read before stand", exc_info=True)
            self._offers = (time.monotonic() + offers.OFFERS_SECONDS, book)
            return book
        self._offers = (time.monotonic() + offers.OFFERS_SECONDS, fresh)
        return fresh

    def forget_offers(self) -> None:
        """Read the offer tables afresh at their next use: this container's operator just changed one.

        The book is dropped, not kept as a fallback: a read that follows a
        change must show the change or fail.
        """
        self._offers = (0.0, None)

    def cost_models(self) -> list[offers.CostModel]:
        """The fal cost study's models (`offers.cost_models`), read again after `offers.OFFERS_SECONDS`."""
        until, models = self._cost_models
        if until > time.monotonic():
            return models
        models = offers.cost_models()
        self._cost_models = (time.monotonic() + offers.OFFERS_SECONDS, models)
        return models

    def cost_floor(self) -> float:
        """What a credit costs Moody at the least, in dollars: `credit_usd` over one plus the lowest margin now."""
        return offers.cost_floor(self.catalog, self.margins())

    def public_offers(self, user: User | None) -> dict[str, Any]:
        """What is on offer now (`GET /v1/offers`), for anyone, or for one account with its plan, eligibility, and perks."""
        book, now = self.offers(), self.clock()
        account: dict[str, Any] | None = None
        if user is not None:
            profile = self.profile(user)
            plan_id = self.held_plan(profile)
            account = {
                "plan": plan_id,
                "interval": (profile.get("plan_interval") or "month") if plan_id else None,
                "version": int(profile.get("plan_version") or 1) if plan_id else None,
                "new_subscriber": self.new_subscriber(profile),
                "perks": self.perk_use(profile["id"], book, now),
            }
        return offers.public_offers(book, now, self.price, self.cost_models(), account, billing=self.config.billing)

    def perk_room(self, user_id: str, endpoint: str) -> tuple[str, str, float] | None:
        """The perk covering an endpoint that an account may generate under free now: its id, its unit, and its room.

        The room is the database's word, read in one call for every perk of
        the endpoint (`moody_perk_room`): the first with room, else the first
        that applies with none, less what the account's calls in flight hold
        of it (`perk_hold`). None where no perk covers the endpoint for the
        account, and no call at all where the offers name none for it.
        """
        book = self.offers()
        if not book.migrated or not book.perk_covering(endpoint, self.clock()):
            return None
        found = self.store.rpc("moody_perk_room", p_user=user_id, p_endpoint=endpoint)
        if not found:
            return None
        return str(found["perk"]), str(found["unit"]), float(found["room"])

    def perks_in_reach(self) -> bool:
        """Whether any perk may make a call free now, read from the offers alone: what lets a perk's tools past a balance of nothing.

        The call is then held to its own endpoint's room for its account
        where it reserves (`perk_hold`), which refuses it at a balance of
        nothing where the room does not cover it.
        """
        book = self.offers()
        now = self.clock()
        return book.migrated and any(perk.starts_at <= now < perk.end + timedelta(days=perk.days) for perk in book.perks)

    def perk_hold(
        self, user_id: str, endpoint: str, units: dict[str, float], cost_usd: float | None, reference: str,
    ) -> dict[str, Any] | None:
        """Hold perk room for a call before it runs, under the reference it will be charged under; what was held, or `None`.

        The database takes the room in one transaction under the account's
        profile lock (`moody_perk_hold`), so the calls of every turn and every
        container of an account hold room one after another and together never
        pass a cap. A call takes room by `units` in the perk's unit, or by
        `cost_usd` over the perk's standard unit cost where that is more. The
        hold lasts until the call is charged (`moody_perk_charge` takes it) or
        released (`perk_release`), or three hours at most. The answer's
        `wanted` is the room the call takes and `held` what it got. No call is
        made where the offers name no perk for the endpoint.

        Raises:
            Exception: The offers or the database could not be read; the call fails before it runs.
        """
        book = self.offers()
        if not book.migrated or not book.perk_covering(endpoint, self.clock()):
            return None
        held = self.store.rpc(
            "moody_perk_hold", p_user=user_id, p_endpoint=endpoint, p_units=units, p_cost_usd=cost_usd, p_reference=reference,
        )
        return held or None

    def perk_release(self, reference: str) -> None:
        """Give back the perk room a call held and was not charged for (`moody_perk_release`); a failure is logged, as the hold lapses."""
        try:
            self.store.rpc("moody_perk_release", p_reference=reference)
        except Exception:
            log.warning("the perk room held under %s could not be released; it lapses in three hours", reference, exc_info=True)

    def charge_generation(
        self, user_id: str, item: str, cost_usd: float, *, endpoint: str | None, units: dict[str, float],
        project_id: str | None = None, reference: str | None = None, durable: bool = False,
    ) -> tuple[float | None, float | None, str | None]:
        """Charge a generation, free under a perk that covers its endpoint as far as the perk's room allows.

        Where the offers name a perk covering the endpoint, the database
        charges the call in one transaction (`moody_perk_charge`): the room
        the call held under its reference (`perk_hold`), else the room of the
        first perk covering it with any, is spent by the room the call takes
        (its `units` in the perk's unit, or its cost over the perk's standard
        unit cost where that is more), within the room free and recorded with
        what it cost Moody, a first covered call in the perk's window starting
        the account's claim; the rest is charged at its share of the price
        under the same reference, from the week's allowance first and then
        the extra credits, as `charge` takes them, so what a perk covered
        never counts against the week. Otherwise, and wherever the offers
        cannot be read, it is charged in full as anything else is (`charge`),
        so a call is never left uncharged for a failed read.
        A durable fal job checks both settlement paths under the account's
        lock, so an earlier perk settlement also protects a replay after
        the perk ends.

        Returns:
            The credits charged (the database's count where a perk took part, never past what the allowance left
            and the extra credits hold), what is left to spend where read, and the perk whose room the call used.
            A durable replay already settled returns no new charge.
        """
        if not cost_usd > 0:
            return 0.0, None, None
        credits = self.price(item, cost_usd)
        try:
            book: offers.OfferBook | None = self.offers() if endpoint is not None else None
        except Exception:
            log.warning("the offers could not be read to charge %s for %s; it is charged in full", user_id, reference, exc_info=True)
            book = None
        perk_applies = bool(endpoint is not None and book is not None and book.migrated and book.perk_covering(endpoint, self.clock()))
        if durable:
            answer = self.store.rpc(
                "moody_settle_fal_job", p_user=user_id, p_credits=credits, p_reason=item, p_cost_usd=cost_usd, p_project=project_id,
                p_reference=reference, p_endpoint=endpoint, p_units=units, p_use_perk=perk_applies,
            )
            return (None if answer.get("duplicate") else round(float(answer["charged"]), 3),
                    float(answer["left"]) if "left" in answer else None, answer.get("perk"))
        if perk_applies:
            answer = self.store.rpc(
                "moody_perk_charge", p_user=user_id, p_endpoint=endpoint, p_units=units, p_credits=credits, p_reason=item,
                p_cost_usd=cost_usd, p_project=project_id, p_reference=reference,
            )
            used = answer.get("perk")
            return round(float(answer["charged"]), 3), float(answer["left"]), None if used is None else str(used)
        left = self.charge(user_id, item, cost_usd, project_id=project_id, reference=reference)
        return credits, left, None

    def hour_credits(self, tier_id: str) -> int:
        """A tier's price in whole credits an hour, at the margin of `compute` now."""
        return self.catalog.hour_credits(tier_id, self.margin("compute"))

    def minute_credits(self, tier_id: str) -> float:
        """What a minute of a tier's machine is charged: a sixtieth of its hourly price, to the database's four decimals."""
        return round(self.hour_credits(tier_id) / 60, 4)

    def charge(
        self, user_id: str, item: str, cost_usd: float, *, project_id: str | None = None, reference: str | None = None
    ) -> float | None:
        """Charge an account what something cost Moody plus its item's margin; what it has left to spend.

        The credits are `cost_usd * (1 + percent / 100) / credit_usd`, to three
        decimals, at the item's margin now (`margin`). The database takes them
        (`moody_charge`) in one transaction with the ledger's row, which keeps
        the item as its reason, the cost, the project where one is named, and
        which part came from the week's allowance and which from the extra
        credits (`usage`): the allowance first, and never more than the two
        hold, since what could not be paid is not owed and the next spend is
        refused instead, and nothing where `reference` is already in the
        ledger, so a charge retried after a lost answer is taken once.

        Returns:
            What the account has left to spend (`balance`), or nothing where the cost is not positive and so
            nothing was charged or read.

        Raises:
            KeyError: For an item the catalog does not have.
        """
        if not cost_usd > 0:
            return None
        credits = self.price(item, cost_usd)
        left = self.store.rpc(
            "moody_charge",
            p_user=user_id,
            p_credits=credits,
            p_reason=item,
            p_cost_usd=cost_usd,
            p_project=project_id,
            p_reference=reference,
        )
        return float(left)

    def price(self, item: str, cost_usd: float) -> float:
        """What something that cost Moody `cost_usd` costs the person, in credits to three decimals: the cost plus its item's margin.

        This is the one conversion from Moody's cost to the person's price:
        every charge (`charge`) and every price a person or the agent is told
        in credits is made by it.

        Raises:
            KeyError: For an item the catalog does not have.
        """
        return round(cost_usd * (1 + self.margin(item) / 100) / self.catalog.credit_usd, 3)

    def balance(self, user_id: str) -> float:
        """What an account may spend now, read afresh, as a spend about to be made is checked against it.

        It is what is left of the week's allowance and the extra credits
        together (`moody_week`), as a charge takes them; nothing for an
        account there is no profile of.
        """
        week = self.store.rpc("moody_week", p_user=user_id)
        return float(week["left"]) + float(week["extra"]) if week else 0.0

    def refund(self, user_id: str, reference: str) -> float:
        """Give back what the charge of a reference took, once, with the reason `refund`; the credits given back.

        What is given back is what the ledger's row of that charge says was
        taken (`moody_refund`), which is less than its price where the account
        could not pay all of it, so a refund never grants what was not paid:
        the part taken from the extra credits to the balance, and the part
        taken from the week's allowance to the allowance, where the week it
        was charged in is still running; a week gone is not given back, as
        an allowance unused is not carried over. The refund's own reference
        is the charge's under `refund:`, so a refund made again gives nothing
        twice.
        """
        return float(self.store.rpc("moody_refund", p_user=user_id, p_reference=reference) or 0)

    def out_of_credits(self, profile: dict[str, Any], then: str) -> Refused:
        """The refusal of an account at a balance of nothing, with its way on: a plan where it has none, else a top-up.

        Whether it has a plan is `held_plan`'s word, as the billing routes
        read it, so the way named is the one the page then offers. `then` is
        what the credits were for, the end of the sentence.
        """
        way = "Top up" if self.held_plan(profile) is not None else "Choose a plan"
        if self.config.billing and not self.paid_for(profile) and free.throwaway(self, str(profile.get("email") or "")):
            return Refused(402, f"{THROWAWAY_MAIL} Choose a plan to {then}.")
        return Refused(402, f"You are out of credits. {way} to {then}.")

    # Payments

    def billing_on(self) -> None:
        """Refuse a payment route on a deployment that takes no payments.

        Raises:
            Refused: 503 while `Config.billing` is off: either Stripe key, or the site's address, is unset.
        """
        if not self.config.billing:
            raise Refused(503, "Payments are not switched on yet.")

    @contextmanager
    def stripe_refusal(self) -> Iterator[None]:
        """Turn a Stripe call that fails into a refusal a person can read, which never repeats Stripe's own words.

        The failure is logged once, as a WARNING with what `billing.StripeError`
        keeps (the call, the status, Stripe's reasons, and its request id), so
        a missing permission of a restricted key or a refused parameter is
        found in the log rather than in Stripe's. A webhook refused this way is
        delivered again by Stripe later, which is what settles it once Stripe
        answers.
        """
        try:
            yield
        except billing.StripeError as failed:
            log.warning("Stripe failed: %s", failed)
            raise Refused(502, "Stripe did not answer as expected. Try again in a moment.") from failed

    def profile(self, user: User) -> dict[str, Any]:
        """The user's profile row, made first where it is not there yet, with its invite's credits or none, then its sign-up credits.

        Sign-up is open to everyone, so the free credits are decided once per
        person rather than once per account (`moody_signup_grant`): a new
        profile is made with nothing (or its invite's credits), and the first
        reading of it decides its sign-up credits, `Catalog.signup_credits`
        where its inbox was never granted (`guest.inbox_key`, which folds an
        address's aliases into one) and the network it signed up from has not
        had `Config.signup_grants_per_network` grants in the last day
        (`guest.network_key`), else none, and no word of it: the account works
        all the same. The decision is made once, so every later reading costs
        nothing more. A reading with no address (a job's, an API key's) leaves
        the network out of it. That one reading also sends the account's
        welcome (`welcome`), on a thread of its own so that Resend's answer
        holds neither this request nor any other.

        The weekly allowance the database spends (`profiles.week_credits`) is
        brought in line with the plan here as well (`week_credits`), where it
        differs: an account that was on a plan before the allowance was kept
        has it from its next reading on. A database without the allowance's
        migration has no such column, and nothing is written.
        """
        profile = self.store.rpc("moody_ensure_profile", p_user=user.id, p_email=user.email, p_signup_credits=0)
        if not profile.get("signup_decided", True):
            profile = self.signup_grant(user, profile)
            if self.config.mail and user.email and user.email_confirmed:
                name = str(profile.get("name") or "")
                self.in_background(lambda: self.welcome(user, name))
        week = self.week_credits(profile)
        if "week_credits" in profile and float(profile["week_credits"] or 0) != week:
            self.store.update("profiles", {"week_credits": week}, id=f"eq.{user.id}")
            profile = {**profile, "week_credits": week}
        return profile

    def signup_grant(self, user: User, profile: dict[str, Any]) -> dict[str, Any]:
        """Decide a new profile's sign-up credits once (`moody_signup_grant`, `profile`); the profile as it then stands.

        An address at a disposable mail domain (`free.throwaway`) is decided
        with nothing, the one place the grant is made.
        """
        secret = self.config.secret_key
        credits = 0 if free.throwaway(self, profile.get("email") or user.email) else self.catalog.signup_credits
        return self.store.rpc(
            "moody_signup_grant",
            p_user=user.id,
            p_inbox=inbox_key(secret, profile.get("email") or user.email),
            p_network=network_key(secret, user.address),
            p_credits=credits,
            p_network_day_cap=self.config.signup_grants_per_network,
        )

    def pack_name(self, credits: int) -> str:
        """What a top-up is called, on its Checkout line and on its receipt: "1,000 Moody credits"."""
        return f"{credits:,} {self.brand()} credits"

    def brand(self) -> str:
        """The name the plans' Products carry before each plan's name."""
        return str(self.catalog.data.get("brand", "Moody"))

    def version_price(self, version: offers.Version, interval: str) -> dict[str, Any]:
        """A version's Stripe Price for an interval (`billing.Stripe.version_price`), its id kept on the version once known.

        The id is written only where the version's row has none, which the
        migration's trigger allows once, so a stored id never changes and
        resolves the Prices of that version's subscriptions without asking
        Stripe. Before the migration, or for the catalog's seed, nothing is
        written.

        Raises:
            billing.StripeError: Stripe did not find or make it.
        """
        book = self.offers()
        name = book.plans.get(version.plan_id, {}).get("name", version.plan_id)
        price = self.stripe.version_price(version, interval, name, self.brand())
        if book.migrated and not book.seeded and version.stripe_price(interval) is None:
            column = "stripe_price_month" if interval == "month" else "stripe_price_year"
            try:
                self.store.update(
                    "plan_versions", {column: price["id"]}, plan_id=f"eq.{version.plan_id}", version=f"eq.{version.version}",
                    **{column: "is.null"},
                )
            except httpx.HTTPStatusError:
                log.warning("the Stripe Price %s of %s v%s could not be kept on the version", price["id"], version.plan_id, version.version,
                            exc_info=True)
        return price

    def plan_prices(self) -> dict[str, dict[str, Any]]:
        """Every plan on sale's current monthly Stripe Price, by plan id, each made on its first use (`version_price`)."""
        book, now = self.offers(), self.clock()
        found = {}
        for plan in book.on_sale():
            version = book.current(plan["id"], now)
            if version is not None:
                found[plan["id"]] = self.version_price(version, "month")
        return found

    def portal_products(self) -> list[tuple[str, list[str]]]:
        """What the portal lets a person switch between: each plan on sale's monthly Product with its current monthly Price, and its annual Product with its annual Price where it is sold so.

        The admin keeps the plans within the ten Products the portal lists
        (`offers.check_portal`); past them, the plans sorted last are left
        out rather than the configuration refused.
        """
        book, now = self.offers(), self.clock()
        products = []
        for plan in book.on_sale():
            version = book.current(plan["id"], now)
            if version is None:
                continue
            for interval in billing.INTERVALS:
                if version.period_cents(interval) is not None:
                    products.append((billing.plan_product(plan["id"], interval), [self.version_price(version, interval)["id"]]))
        return products[: offers.MOST_PORTAL_PRODUCTS]

    def promotion_coupon(self, promotion: offers.Promotion, interval: str, plan_id: str | None = None) -> str:
        """The Stripe Coupon a checkout of a promotion on a plan and interval carries: the one last recorded, else one made now.

        The Coupons Moody made are recorded in `promotion_coupons`, which is
        how settlement tells a promotion from a coupon an operator applied by
        hand. A percent promotion's Coupon applies to the interval's Products
        of the plans the promotion covers that are on sale now
        (`billing.plan_product`); a fixed-price promotion's, one per plan,
        to that plan's monthly Product alone, with its current list price less
        its promotional price off, recorded with its plan and that amount. One
        that applies to fewer (an every-plan promotion, and a plan put on sale
        since), that takes another amount off (the plan's list price changed),
        or that Stripe no longer has, is replaced under the next id with the
        redemptions the promotion's limit leaves, recorded, and logged at
        WARNING. One Stripe holds no longer valid is never replaced: its limit
        is spent, and the checkout is refused. A percent promotion's rows are
        read and written without the fixed-price migration's columns, so they
        are the same on a database without it.

        Raises:
            Refused: 409 for a promotion whose Coupon Stripe holds spent.
            billing.StripeError: Stripe did not read or make one.
            ValueError: A fixed-price promotion without a plan, or one it does not discount now (`offers.Promotion.discounts`).
        """
        book = self.offers()
        # A percent promotion's Coupon names no plan, so its rows are read and written as before fixed prices
        mine: dict[str, Any] = {}
        if promotion.prices is None:
            covered, amount_off = [plan["id"] for plan in book.on_sale() if promotion.covers(plan["id"], interval)], None
        else:
            version = None if plan_id is None else book.current(plan_id, self.clock())
            if plan_id is None or version is None or not promotion.discounts(plan_id, version):
                raise ValueError(f"promotion {promotion.id} does not discount {plan_id} now")
            covered, amount_off = [plan_id], version.monthly_cents - promotion.prices[plan_id]
            mine = {"plan_id": plan_id, "amount_off": amount_off}
        known = self.store.rows(
            "promotion_coupons", promotion_id=f"eq.{promotion.id}", interval=f"eq.{interval}", order="created_at.desc", limit="1",
            **({"plan_id": f"eq.{plan_id}"} if mine else {}),
        )
        recorded = known[0]["stripe_coupon"] if known else None
        products = [
            self.stripe.plan_product(one, book.plans.get(one, {}).get("name", one), self.brand(), interval) for one in covered
        ]
        remaining = book.left_to_redeem(promotion)
        try:
            coupon = self.stripe.promotion_coupon(
                promotion, interval, products, recorded, remaining, plan_id if mine else None, amount_off,
            )
        except billing.CouponSpent:
            log.warning("Stripe Coupon %s of promotion %s is no longer valid; its checkouts are refused", recorded, promotion.id)
            raise Refused(409, OFFER_SPENT) from None
        if coupon != recorded:
            if recorded is not None:
                log.warning("Stripe Coupon %s of promotion %s is gone, covers fewer plans, or takes another amount off; "
                            "checkouts now carry %s", recorded, promotion.id, coupon)
            self.store.upsert("promotion_coupons", {"stripe_coupon": coupon, "promotion_id": promotion.id, "interval": interval, **mine},
                              on_conflict="stripe_coupon")
            self.forget_offers()
        return coupon

    def offer_sentence(self, quoted: dict[str, Any], promotion: offers.Promotion) -> str:
        """The sentence a promoted Checkout shows above its button: the offer, the price after it, and where its terms are."""
        def dollars(cents: int) -> str:
            return f"${cents / 100:,.2f}"

        then = quoted["then"]
        if quoted["interval"] == "month":
            months = promotion.months or 1
            span = "month" if months == 1 else f"{months} months"
            if promotion.percent_off is None:
                said = f"{dollars(quoted['pay_now_cents'])} a month for your first {span}, then {dollars(then['cents'])} a month."
            else:
                said = (f"{promotion.percent_off:g}% off your first {span}: {dollars(quoted['pay_now_cents'])} a month, "
                        f"then {dollars(then['cents'])} a month.")
        else:
            said = f"{promotion.percent_off:g}% off your first year: {dollars(quoted['pay_now_cents'])}, then {dollars(then['cents'])} a year."
        return f"{said} Offer terms: {self.config.site_url}{offers.TERMS_URL}."[:1200]

    def checkout(
        self, user: User, plan_id: str | None = None, pack_id: str | None = None, interval: str = "month",
        version: int | None = None, promotion: str | None | Missing = MISSING,
    ) -> str:
        """The address of a Stripe Checkout page that subscribes the user to a plan, or sells them a top-up.

        Every checkout is on the account's one Stripe customer, which a plan's
        first checkout makes (`billing_customer`), so two checkouts opened at
        once, in two tabs or for two plans, are both the one customer's and
        both show in its portal. Before either kind opens, the customer's
        subscriptions are read from Stripe and the current one is settled into
        the profile (`current_subscriptions`), so what is allowed follows
        Stripe's state rather than a copy a missed webhook left stale: a plan
        is refused while any subscription is in `billing.HELD_STATUSES`, and a
        top-up, a one-time payment, is sold only to an account whose plan is
        active or trialing. A plan's checkout first expires the customer's other
        open plan checkouts (`expire_plan_checkouts`) and lasts
        `billing.CHECKOUT_LIFETIME_SECONDS`, so two opened together, in two
        tabs or by a double click, cannot both be paid into two subscriptions;
        a top-up's is left open. The user's id rides as the checkout's
        `client_reference_id` and in the subscription's metadata, so whatever
        Stripe reports first finds the account. Both come back to the app with
        the checkout's id, which the page hands to `sync`.

        A plan is sold at its current version's Price for the interval, and
        with the promotion the server finds applies now to this account
        (`offers.applied_promotion`; a new-subscribers promotion only to an
        account that never had a plan's credits or a subscription), carried as
        its Coupon (`promotion_coupon`), never one the page names. The page
        sends the `version` and `promotion` it showed; where either is not what
        applies now, read once more, nothing is opened and the page is told the
        offer changed. Eligibility is `new_subscriber`, the test `/v1/offers`
        shows, so the two never disagree. A promotion named with a redemption
        limit is held to the database's exact count of its redemptions before
        Stripe is asked for anything. A `promotion` left out means whatever
        applies.

        Raises:
            Refused: 503 without Stripe keys; 400 for neither or both of a plan and a pack, one not on offer, or an
                interval the plan is not sold on; 412 for a version or a promotion that is not the one that applies
                now or one whose redemption limit is reached; 409 for a second plan, a top-up without an active plan,
                or a promotion whose Coupon Stripe holds spent (`promotion_coupon`); 502 where Stripe fails.
        """
        self.billing_on()
        if (plan_id is None) == (pack_id is None):
            raise Refused(400, "Choose a plan or a top-up.")
        profile = self.profile(user)
        site = self.config.site_url
        data: dict[str, Any] = {
            "cancel_url": f"{site}/app/?settings=billing",
            "client_reference_id": user.id,
            "line_items[0][quantity]": "1",
            "metadata[user_id]": user.id,
        }
        if plan_id is not None:
            book, now = self.offers(), self.clock()
            plan = book.plans.get(plan_id)
            current = book.current(plan_id, now) if plan is not None and plan.get("on_sale", True) else None
            if current is None or interval not in billing.INTERVALS:
                raise Refused(400, "Unknown plan.")
            if current.period_cents(interval) is None:
                raise Refused(400, "That plan is not sold annually.")
            if version is not None and version != current.version:
                raise Refused(412, OFFER_CHANGED)
            named = next((one for one in book.promotions if promotion is not MISSING and one.id == promotion), None)
            if named is not None and named.max_redemptions is not None:
                # A limit is held to the database's exact count before Stripe is asked for anything
                book.redemptions[named.id] = offers.redemptions(self.store, named.id)
                if not book.left_to_redeem(named):
                    raise Refused(412, OFFER_CHANGED)
            with self.stripe_refusal():
                customer = self.billing_customer(user, profile)
                subscriptions = self.current_subscriptions(user.id, customer)
                if any(one.get("status") in billing.HELD_STATUSES for one in subscriptions):
                    raise Refused(409, "You already have a plan. Change it from Billing.")
                # The one test of eligibility `/v1/offers` shows, so a page never offers what Checkout then refuses
                eligible = self.new_subscriber(self.profile(user))
                applied = offers.applied_promotion(book, plan_id, interval, now, eligible)
                if promotion is not MISSING and promotion != (applied.id if applied else None):
                    # The book may be a refresh behind the page: read the offers once more before telling it they changed
                    self.forget_offers()
                    book = self.offers()
                    applied = offers.applied_promotion(book, plan_id, interval, now, eligible)
                    if promotion != (applied.id if applied else None):
                        raise Refused(412, OFFER_CHANGED)
                if applied is not None and applied.max_redemptions is not None and promotion is MISSING:
                    book.redemptions[applied.id] = offers.redemptions(self.store, applied.id)
                    applied = offers.applied_promotion(book, plan_id, interval, now, eligible)
                price = self.version_price(current, interval)
                coupon = self.promotion_coupon(applied, interval, plan_id) if applied else None
                self.expire_plan_checkouts(customer)
                data |= {
                    "mode": "subscription",
                    "customer": customer,
                    "expires_at": str(int(time.time()) + billing.CHECKOUT_LIFETIME_SECONDS),
                    "success_url": f"{site}/app/?billing=plan&session_id={{CHECKOUT_SESSION_ID}}",
                    "line_items[0][price]": price["id"],
                    "metadata[plan]": plan_id,
                    "metadata[plan_version]": str(current.version),
                    "metadata[interval]": interval,
                    "subscription_data[metadata][user_id]": user.id,
                    "subscription_data[metadata][plan]": plan_id,
                    "subscription_data[metadata][plan_version]": str(current.version),
                }
                if applied is not None and coupon is not None:
                    quoted = offers.quote(book, plan_id, interval, now, eligible)
                    data |= {
                        "discounts[0][coupon]": coupon,
                        "metadata[promotion]": applied.id,
                        "subscription_data[metadata][promotion]": applied.id,
                        "custom_text[submit][message]": self.offer_sentence(quoted or {}, applied),
                    }
                if self.config.checkout_terms:
                    data["consent_collection[terms_of_service]"] = "required"
                return self.stripe.post("/v1/checkout/sessions", data)["url"]
        pack = self.catalog.packs.get(pack_id or "")
        if pack is None:
            raise Refused(400, "Unknown credit pack.")
        customer = profile.get("stripe_customer")
        if not customer:
            raise Refused(409, "Choose a plan first. Top-ups come with a plan.")
        with self.stripe_refusal():
            self.current_subscriptions(user.id, customer)
            profile = self.profile(user)
            if profile.get("plan_status") not in billing.TOP_UP_STATUSES or self.held_plan(profile) is None:
                raise Refused(409, "Choose a plan first. Top-ups come with a plan.")
            data |= {
                "mode": "payment",
                "customer": customer,
                "success_url": f"{site}/app/?billing=topup&session_id={{CHECKOUT_SESSION_ID}}",
                "line_items[0][price_data][currency]": "usd",
                "line_items[0][price_data][unit_amount]": str(round(pack["usd"] * 100)),
                "line_items[0][price_data][product_data][name]": self.pack_name(int(pack["credits"])),
                "metadata[pack]": pack["id"],
                "metadata[credits]": str(pack["credits"]),
            }
            return self.stripe.post("/v1/checkout/sessions", data)["url"]

    def expire_plan_checkouts(self, customer: str) -> None:
        """Expire every open plan checkout of a customer, so that only the one about to be made can be paid.

        Stripe lists a customer's Checkout Sessions by status but not by mode,
        so the open ones are paged through and those in subscription mode
        expired; a top-up's is left as it is. One that completes between the
        list and its expiry is refused by Stripe and fails the checkout, whose
        retry then finds the plan held. Two checkouts made at the same moment
        in two containers can still both stay open, which `settle_checkout`
        reports and Stripe's "Limit customers to one subscription" setting
        guards against.

        Raises:
            billing.StripeError: Stripe did not list or expire them.
        """
        starting_after: str | None = None
        while True:
            query: dict[str, Any] = {"customer": customer, "status": "open", "limit": 100}
            if starting_after:
                query["starting_after"] = starting_after
            page = self.stripe.get("/v1/checkout/sessions", **query)
            for checkout in page["data"]:
                if checkout.get("mode") == "subscription" and CHECKOUT_ID.fullmatch(checkout.get("id") or ""):
                    self.stripe.post(f"/v1/checkout/sessions/{checkout['id']}/expire", {})
            if not page.get("has_more") or not page["data"]:
                return
            starting_after = page["data"][-1]["id"]

    def billing_customer(self, user: User, profile: dict[str, Any]) -> str:
        """The account's Stripe customer: the one its profile holds, else one made now and kept where none is yet.

        The customer is made with an `Idempotency-Key` named for the account,
        so two first checkouts at once, in two containers, are answered with
        the same customer for as long as Stripe keeps the key (a day). It is
        kept only on a profile that holds none (`stripe_customer=is.null`), and
        the profile is read again, so whichever customer the profile then
        holds is the one every checkout uses.

        Raises:
            billing.StripeError: Stripe did not make the customer.
        """
        if profile.get("stripe_customer"):
            return profile["stripe_customer"]
        data = {"metadata[user_id]": user.id}
        email = profile.get("email") or user.email
        if email:
            data["email"] = email
        made = self.stripe.post("/v1/customers", data, idempotency_key=f"moody-customer-{user.id}")["id"]
        self.store.update("profiles", {"stripe_customer": made}, id=f"eq.{user.id}", stripe_customer="is.null")
        rows = self.store.rows("profiles", id=f"eq.{user.id}", select="stripe_customer")
        return (rows[0].get("stripe_customer") if rows else None) or made

    def change_plan(self, user: User, plan_id: str, interval: str = "month") -> dict[str, Any]:
        """Stripe's customer portal, opened on confirming the switch of the user's plan to another plan or interval.

        The switch is the portal's own (`subscription_update_confirm`), on
        Moody's portal configuration (`billing.Stripe.portal_configuration`),
        to the current version's Price of the plan and interval: a switch up
        is made at once with its proration invoiced, and the new version's
        weekly allowance holds from the switch, what the week used kept
        (`settle_subscription`); a switch down or to a shorter interval waits
        for the end of the period, whose renewal is then the new plan's
        (`offers.switch_timing` says which to the page). The portal sends the
        person back to the app once they confirm. A subscription that already
        has a change scheduled cannot take a second in that flow, so the plain
        portal opens instead, where the person sees and can cancel the one
        scheduled, and `scheduled` says so.

        Raises:
            Refused: 503 without Stripe keys; 400 for a plan not on offer, an interval it is not sold on, or the plan
                and interval the account has; 409 without a plan; 502 where Stripe fails.
        """
        self.billing_on()
        book, now = self.offers(), self.clock()
        plan = book.plans.get(plan_id)
        target = book.current(plan_id, now) if plan is not None and plan.get("on_sale", True) else None
        if target is None or interval not in billing.INTERVALS:
            raise Refused(400, "Unknown plan.")
        if target.period_cents(interval) is None:
            raise Refused(400, "That plan is not sold annually.")
        profile = self.profile(user)
        current = self.held_plan(profile)
        if current is None or not profile.get("stripe_subscription") or not profile.get("stripe_customer"):
            raise Refused(409, "You have no plan to change yet. Choose one first.")
        if current == plan_id and (profile.get("plan_interval") or "month") == interval:
            raise Refused(400, "You already have this plan.")
        site = self.config.site_url
        with self.stripe_refusal():
            subscription = self.stripe.get(f"/v1/subscriptions/{profile['stripe_subscription']}")
            configuration = self.stripe.portal_configuration(self.portal_products(), f"{site}/app/?settings=billing")
            session = {
                "customer": profile["stripe_customer"],
                "configuration": configuration,
                "return_url": f"{site}/app/?settings=billing",
            }
            if subscription.get("schedule"):
                return {"url": self.stripe.post("/v1/billing_portal/sessions", session)["url"], "scheduled": True}
            price = self.version_price(target, interval)
            return {"url": self.stripe.post("/v1/billing_portal/sessions", session | {
                "flow_data[type]": "subscription_update_confirm",
                "flow_data[subscription_update_confirm][subscription]": subscription["id"],
                "flow_data[subscription_update_confirm][items][0][id]": subscription["items"]["data"][0]["id"],
                "flow_data[subscription_update_confirm][items][0][price]": price["id"],
                "flow_data[after_completion][type]": "redirect",
                "flow_data[after_completion][redirect][return_url]": f"{site}/app/?billing=changed",
            })["url"], "scheduled": False}

    def portal(self, user: User) -> str:
        """The address of Stripe's customer portal for the user: the payment method, invoices, and canceling.

        Raises:
            Refused: 503 without Stripe keys; 409 for an account with no Stripe customer; 502 where Stripe fails.
        """
        self.billing_on()
        profile = self.profile(user)
        if not profile.get("stripe_customer"):
            raise Refused(409, "There is no billing to show yet. Choose a plan first.")
        site = self.config.site_url
        with self.stripe_refusal():
            configuration = self.stripe.portal_configuration(self.portal_products(), f"{site}/app/?settings=billing")
            return self.stripe.post("/v1/billing_portal/sessions", {
                "customer": profile["stripe_customer"],
                "configuration": configuration,
                "return_url": f"{site}/app/?settings=billing",
            })["url"]

    def sync(self, user: User, session_id: str | None = None) -> dict[str, Any]:
        """Settle the user's billing from Stripe as it stands now, and answer as `me` does.

        This is the page's way back from Stripe, so it does not wait on a
        webhook: a checkout it names is settled where it is this user's own,
        and then the account's subscription is, which is how a plan changed in
        the portal shows without one. Everything it settles is settled the way
        a webhook settles it, once however often. Each call asks Stripe for a
        list or two, so an account may call it
        `SYNCS_PER_MINUTE` times a minute (`syncs`), well above the few retries
        the page makes after a payment.

        Raises:
            Refused: 503 without Stripe keys; 429 past the account's calls this minute; 404 for a checkout that is
                not this user's; 502 where Stripe fails.
        """
        self.billing_on()
        self.syncs.take(user.id)
        self.profile(user)
        with self.stripe_refusal():
            if session_id is not None:
                if not CHECKOUT_ID.fullmatch(session_id):
                    raise Refused(404, "No such checkout.")
                try:
                    checkout = self.stripe.get(f"/v1/checkout/sessions/{session_id}")
                except billing.StripeError as missing:
                    if missing.status == 404:
                        raise Refused(404, "No such checkout.") from missing
                    raise
                if checkout.get("client_reference_id") != user.id:
                    raise Refused(404, "No such checkout.")
                self.settle_checkout(checkout)
            self.settle_account(user.id)
        return self.me(user)

    def stripe_event(self, payload: bytes, signature: str) -> None:
        """Settle what a Stripe webhook reports, once however often it reports it.

        The event is taken only with Stripe's signature over the exact bytes
        received, made in the last five minutes (`billing.signed`), which is
        what keeps anyone else from reaching this. Even then it is only a hint:
        what it names is retrieved from Stripe and settled as it stands there,
        through what `sync` uses, by the kind of object it is; a checkout
        paid by a delayed method is settled again when its payment succeeds,
        and a refund or a dispute is recorded and logged for the operator,
        moving no credits (`settle_payment_reversal`). An invoice is settled
        only for the mail it may send (`settle_invoice`), so its events are
        taken and left unread while mail is off. An event not among
        `billing.EVENT_OBJECTS` is taken and left, and so is one naming an
        object Stripe does not find, with a WARNING.

        An event whose `livemode` is not the secret key's mode
        (`billing.key_livemode`) comes from an endpoint whose signing secret
        belongs to the other mode, whose objects this key can never read; it
        is logged as an ERROR and answered 500, so that Stripe keeps
        delivering it and its dashboard shows the endpoint failing, rather
        than every event being acknowledged and lost.

        Raises:
            Refused: 503 while billing is off; 413 for a body over `billing.WEBHOOK_LIMIT_BYTES`; 400 for a
                signature that does not verify; 500 for an event of the other mode than the key; 502 where Stripe
                fails, or an invoice's mail failed in a way a later delivery may not (`settle_invoice`). Stripe answers
                a 5xx by delivering the event again.
        """
        self.billing_on()
        if len(payload) > billing.WEBHOOK_LIMIT_BYTES:
            raise Refused(413, "A Stripe event can be up to 1 MB.")
        if not billing.signed(payload, signature, self.config.stripe_webhook_secret):
            raise Refused(400, "Bad signature.")
        try:
            event = json.loads(payload)
            kind, object_id = event["type"], event["data"]["object"]["id"]
        except (ValueError, KeyError, TypeError):
            raise Refused(400, "This is not a Stripe event.") from None
        key_live = billing.key_livemode(self.config.stripe_key)
        if isinstance(event.get("livemode"), bool) and key_live is not None and event["livemode"] != key_live:
            log.error(
                "Stripe event %s (%s) is from %s mode, but STRIPE_SECRET_KEY is a %s mode key: the webhook destination "
                "and the key are in different modes, so no event is settled until STRIPE_WEBHOOK_SECRET is the "
                "signing secret of the destination in the key's mode",
                event.get("id"), kind, "live" if event["livemode"] else "test", "live" if key_live else "test",
            )
            raise Refused(500, "This event is not from the mode of the account's key.")
        if kind not in billing.EVENT_OBJECTS or not isinstance(object_id, str) or not STRIPE_ID.fullmatch(object_id):
            return
        if billing.EVENT_OBJECTS[kind] == billing.INVOICES and not self.config.mail:
            return
        with self.stripe_refusal():
            try:
                found = self.stripe.get(f"{billing.EVENT_OBJECTS[kind]}/{object_id}")
            except billing.StripeError as missing:
                if missing.status == 404:
                    log.warning("Stripe event %s (%s) names %s, which Stripe does not find; nothing is settled: %s",
                                event.get("id"), kind, object_id, missing)
                    return
                raise
            settle = {
                "checkout.session": self.settle_checkout,
                "subscription": self.settle_subscription,
                "charge": self.settle_payment_reversal,
                "dispute": self.settle_payment_reversal,
                "invoice": self.settle_invoice,
            }.get(found.get("object", ""))
            if settle is not None:
                settle(found)

    def billing_profile(self, found: dict[str, Any], customer: str | None, user_id: str | None) -> dict[str, Any] | None:
        """The profile a Stripe object belongs to: the one that holds its customer, else the one its metadata names.

        A profile found by the metadata takes the customer only where it holds
        none (`stripe_customer=is.null`), so of two settles at once the first
        links it and the other reads that link. A profile that already holds
        another customer is not the object's: it settles nothing, and a
        WARNING names the object, its customer, the account, and the
        customer the account holds, for the operator to settle in Stripe.
        """
        if customer:
            rows = self.store.rows("profiles", stripe_customer=f"eq.{customer}")
            if rows:
                return rows[0]
        if not user_id or not is_id(user_id):
            return None
        rows = self.store.rows("profiles", id=f"eq.{user_id}")
        if not rows:
            return None
        if customer and rows[0].get("stripe_customer") is None:
            linked = self.store.update("profiles", {"stripe_customer": customer}, id=f"eq.{user_id}", stripe_customer="is.null")
            rows = linked or self.store.rows("profiles", id=f"eq.{user_id}")
        held = rows[0].get("stripe_customer") if rows else None
        if held not in (None, customer):
            log.warning(
                "Stripe %s %s is on customer %s, but account %s holds customer %s; nothing of it is settled",
                found.get("object"), found.get("id"), customer, user_id, held,
            )
            return None
        return rows[0] if rows else None

    def current_subscriptions(self, user_id: str, customer: str) -> list[dict[str, Any]]:
        """A customer's subscriptions as Stripe holds them now, newest first, with the account's current one settled.

        The current one is the newest under which the account has a plan,
        else the one its profile names, else there is none to settle. One list
        call answers both this and what the caller decides from it.
        """
        subscriptions = self.stripe.get("/v1/subscriptions", customer=customer, status="all", limit=10)["data"]
        followed = self.store.rows("profiles", id=f"eq.{user_id}", select="stripe_subscription")
        current = next((one for one in subscriptions if one.get("status") in billing.PLAN_STATUSES), None) or next(
            (one for one in subscriptions if followed and one["id"] == followed[0].get("stripe_subscription")), None
        )
        if current is not None:
            self.settle_subscription(current)
        return subscriptions

    def settle_account(self, user_id: str) -> None:
        """Settle an account's subscription from Stripe (`current_subscriptions`), where it has a Stripe customer."""
        rows = self.store.rows("profiles", id=f"eq.{user_id}", select="stripe_customer")
        customer = rows[0].get("stripe_customer") if rows else None
        if customer:
            self.current_subscriptions(user_id, customer)

    def settle_checkout(self, checkout: dict[str, Any]) -> None:
        """Settle a completed Checkout: a plan's subscription, or a top-up's credits.

        A top-up grants its pack's credits once per checkout, by the checkout's
        id, once it is paid: a delayed method (a bank debit) completes the
        checkout unpaid, and it is settled again when Stripe reports the
        payment succeeded. A checkout that is not complete, or names no
        account, settles nothing.

        A plan's checkout paid while its customer already has another
        subscription under which it has a plan (two checkouts that raced past
        `expire_plan_checkouts`) is settled all the same, since both were paid,
        and a WARNING names the account and both subscriptions for the
        operator, who decides in Stripe which to cancel and refund. A plan's
        checkout that carried a promotion is recorded once as its redemption,
        with what its first invoice was discounted (`promotion_redemptions`).

        A paid top-up for more than nothing then gets its receipt
        (`mail_top_up`), once by the checkout's id, after its credits are
        granted; a plan's checkout gets none, since its first invoice carries
        the plan's receipt (`settle_invoice`). The receipt never raises here:
        both the webhook and the page's return settle a checkout, so a failure
        worth trying again leaves no claim and the other of the two, or
        Stripe's next delivery, is the later try, and no failure of mail can
        stop or undo the credits.
        """
        if checkout.get("status") != "complete":
            return
        profile = self.billing_profile(checkout, checkout.get("customer"), checkout.get("client_reference_id"))
        if profile is None:
            return
        if checkout.get("mode") == "subscription" and checkout.get("subscription"):
            others = [
                one["id"]
                for one in self.stripe.get("/v1/subscriptions", customer=checkout["customer"], status="all", limit=10)["data"]
                if one.get("id") != checkout["subscription"] and one.get("status") in billing.PLAN_STATUSES
            ]
            if others:
                log.warning(
                    "Account %s already has Stripe subscription %s, and checkout %s started subscription %s beside it; "
                    "both bill until one is canceled in Stripe",
                    profile["id"], ", ".join(others), checkout["id"], checkout["subscription"],
                )
            self.record_redemption(checkout, profile["id"])
            self.settle_subscription(self.stripe.get(f"/v1/subscriptions/{checkout['subscription']}"))
        elif checkout.get("mode") == "payment" and checkout.get("payment_status") == "paid":
            credits = (checkout.get("metadata") or {}).get("credits", "")
            if credits.isdigit():
                self.store.rpc(
                    "moody_add_credits", p_user=profile["id"], p_delta=int(credits), p_reason="purchase", p_reference=checkout["id"]
                )
                self.mail_top_up(checkout, profile, int(credits))

    def mail_top_up(self, checkout: dict[str, Any], profile: dict[str, Any], credits: int) -> None:
        """Mail a paid top-up's receipt once, by its checkout's id; a failure is logged, never raised.

        The receipt names the pack as its Checkout line does (`pack_name`), the
        checkout's `amount_total` in its `currency`, and the day the checkout
        was opened (`created`), since a Checkout Session keeps no time of
        payment and a later try of the same mail has to say the same as the
        first, which Resend's idempotency key holds it to; it has no invoice
        number, and its button is the Billing page, as a top-up makes no
        invoice. One for nothing is not sent.
        """
        amount = int(checkout.get("amount_total") or 0)
        if not self.config.mail or amount <= 0:
            return
        message = mail.payment_received(self.config.site_url, str(profile.get("name") or ""), mail.Receipt(
            self.pack_name(credits), datetime.fromtimestamp(int(checkout.get("created") or time.time()), timezone.utc), amount,
            str(checkout.get("currency") or "usd"),
        ))
        try:
            self.mail_once("payment_received", str(checkout["id"]), profile["id"], str(profile.get("email") or ""), message)
        except Exception:
            log.exception("The receipt of top-up %s for account %s was not sent; a later settle tries again",
                          checkout.get("id"), profile.get("id"))

    def record_redemption(self, checkout: dict[str, Any], user_id: str) -> None:
        """Record a plan checkout's promotion once, by the checkout, with its first invoice's discount."""
        metadata = checkout.get("metadata") or {}
        promotion = metadata.get("promotion")
        if not promotion or not is_id(promotion) or not self.offers().migrated:
            return
        number = str(metadata.get("plan_version") or "1")
        self.store.upsert("promotion_redemptions", {
            "checkout": checkout["id"],
            "promotion_id": promotion,
            "user_id": user_id,
            "plan_id": metadata.get("plan") or "",
            "plan_version": int(number) if number.isdigit() else 1,
            "interval": metadata.get("interval") if metadata.get("interval") in billing.INTERVALS else "month",
            "subscription": checkout.get("subscription"),
            "discount_cents": max(int((checkout.get("total_details") or {}).get("amount_discount") or 0), 0),
        }, on_conflict="checkout")
        self.forget_offers()

    def offer_of_price(self, price: dict[str, Any]) -> billing.PriceOffer | None:
        """What a Stripe Price is among the offers: its plan's version and interval, or `None` for one of no plan.

        A Price is resolved by its id kept on a version, else its lookup key,
        else the plan and version its metadata names, else the plan alone,
        which is version 1: a Price made before versions existed.
        """
        book = self.offers()
        interval = (price.get("recurring") or {}).get("interval")
        amount = price.get("unit_amount")
        if interval not in billing.INTERVALS or not isinstance(amount, int):
            return None
        every = [one for versions in book.versions.values() for one in versions]
        found = next((one for one in every if price.get("id") and one.stripe_price(interval) == price.get("id")), None)
        if found is None and price.get("lookup_key"):
            found = next((one for one in every if one.lookup_key(interval) == price["lookup_key"]), None)
        metadata = price.get("metadata") or {}
        if found is None and metadata.get("plan"):
            number = str(metadata.get("plan_version") or "1")
            found = book.version(metadata["plan"], int(number) if number.isdigit() else 1)
        if found is None:
            return None
        return billing.PriceOffer(found.plan_id, found.version, interval, amount)

    def price_offer(self, price_id: str) -> billing.PriceOffer | None:
        """What a Price, by id, is among the offers (`offer_of_price`), read from Stripe once per process where its id is not kept."""
        if not STRIPE_ID.fullmatch(price_id):
            return None
        for versions in self.offers().versions.values():
            for one in versions:
                for interval in billing.INTERVALS:
                    if one.stripe_price(interval) == price_id and one.period_cents(interval) is not None:
                        return billing.PriceOffer(one.plan_id, one.version, interval, one.period_cents(interval) or 0)
        return self.offer_of_price(self.stripe.price_offer(price_id))

    def scheduled_change(self, subscription: dict[str, Any]) -> dict[str, Any] | None:
        """The change Stripe has scheduled on a subscription for its period's end: the plan, version, and interval, and when.

        It is read from the subscription's schedule: the first phase that
        starts later than now, by its first item's Price.
        """
        schedule = subscription.get("schedule")
        schedule_id = schedule.get("id") if isinstance(schedule, dict) else schedule
        if not schedule_id or not STRIPE_ID.fullmatch(schedule_id):
            return None
        phases = self.stripe.get(f"/v1/subscription_schedules/{schedule_id}").get("phases") or []
        now = time.time()
        for phase in phases:
            if int(phase.get("start_date") or 0) <= now or not phase.get("items"):
                continue
            price = phase["items"][0].get("price")
            offer = self.offer_of_price(price) if isinstance(price, dict) else self.price_offer(price or "")
            if offer is None:
                return None
            return {"plan": offer.plan, "version": offer.version, "interval": offer.interval, "at": billing.stamp(int(phase["start_date"]))}
        return None

    def settle_subscription(self, subscription: dict[str, Any]) -> None:
        """Bring an account's plan and its weekly allowance in line with its subscription (`billing.plan_state`).

        The plan is the version and interval of the subscription's Price
        (`offer_of_price`), and the change Stripe has scheduled for its
        period's end is kept beside it (`scheduled_change`). The allowance is
        that version's (`week_credits`), and none once the plan is cleared;
        the extra credits stay, and a switch of plans keeps what the week
        used, since the database counts the week from when the subscription
        began (`plan_started_at`), which a switch keeps. A subscription that
        ends clears the plan only where it is the one the profile follows, so
        an old subscription's last event does not clear a newer one's plan. A
        price that names a plan the offers do not have gives no plan. Before
        the pricing migration the profile has none of the version's or the
        week's columns, and only what it had before is written.
        """
        profile = self.billing_profile(
            subscription, subscription.get("customer"), (subscription.get("metadata") or {}).get("user_id")
        )
        if profile is None:
            return
        state = billing.plan_state(subscription)
        if state["plan"] is None and profile.get("stripe_subscription") not in (None, subscription["id"]):
            return
        book = self.offers()
        items = subscription.get("items", {}).get("data", [])
        price = (items[0].get("price") or {}) if items else {}
        offer = self.offer_of_price(price) if state["plan"] is not None and isinstance(price, dict) else None
        if state["plan"] is not None and offer is None:
            state = billing.plan_state({})
        if not book.migrated:
            self.store.update("profiles", {
                **{key: state[key] for key in ("plan", "plan_status", "plan_renews_at", "plan_ends")},
                "stripe_subscription": subscription["id"],
            }, id=f"eq.{profile['id']}")
            return
        change = self.scheduled_change(subscription) if state["plan"] is not None else None
        settled = {
            **state, "plan_version": offer.version if offer and state["plan"] else None, "plan_change": change,
            "stripe_subscription": subscription["id"],
        }
        settled["week_credits"] = self.week_credits(settled)
        self.store.update("profiles", settled, id=f"eq.{profile['id']}")

    def settle_payment_reversal(self, found: dict[str, Any]) -> None:
        """Log a refund or a dispute for the operator, and record a plan invoice's payment once it is lost; no credits move.

        No credits are taken back or given: a plan's invoice granted none (its
        allowance is weekly, `week_credits`), and a top-up's credits stay
        until the operator adjusts the balance by hand. A Charge counts as
        lost only where it is refunded in full (`refunded`, which Stripe
        leaves false for a partial refund,
        https://docs.stripe.com/api/charges/object.md); a partial refund is
        logged at WARNING with what was returned. A Dispute counts once it is
        closed `lost` (`charge.dispute.closed`); one still open is logged at
        WARNING, and one won is not logged. A lost payment's invoice is found
        through the invoice's payments
        (`billing.Stripe.invoice_of_payment_intent`), from the object's
        PaymentIntent, else its Charge's, and is recorded once in
        `payment_reversals`, where the pricing migration has made it; a
        WARNING names the payment and its invoice, or says no invoice made it
        (a top-up).
        """
        kind = found.get("object")
        if kind == "charge" and found.get("refunded") is not True:
            log.warning("Stripe charge %s was refunded in part (%s of %s cents); no credits move, so adjust the account by hand",
                        found.get("id"), found.get("amount_refunded"), found.get("amount"))
            return
        if kind == "dispute" and found.get("status") != "lost":
            if found.get("status") not in ("won", "warning_closed", "prevented"):
                log.warning("Stripe dispute %s of charge %s is %s; no credits move, so adjust the account by hand if it is lost",
                            found.get("id"), found.get("charge"), found.get("status"))
            return
        intent = found.get("payment_intent")
        intent = intent.get("id") if isinstance(intent, dict) else intent
        charge = found.get("charge")
        charge = charge.get("id") if isinstance(charge, dict) else charge
        if not intent and kind == "dispute" and isinstance(charge, str) and STRIPE_ID.fullmatch(charge):
            intent = self.stripe.get(f"/v1/charges/{charge}").get("payment_intent")
            intent = intent.get("id") if isinstance(intent, dict) else intent
        invoice_id = self.stripe.invoice_of_payment_intent(intent) if intent and STRIPE_ID.fullmatch(intent) else None
        if invoice_id and self.offers().migrated:
            try:
                self.store.insert(
                    "payment_reversals", {"invoice": invoice_id, "source": str(found.get("id")), "kind": "refund" if kind == "charge" else "dispute"},
                )
            except Taken:
                pass
        log.warning("Stripe %s %s reverses %s; no credits move, so adjust the account by hand", kind, found.get("id"),
                    f"invoice {invoice_id}" if invoice_id else "a payment no invoice made")

    # Mail (`mail.py`)

    def mail_once(self, template: str, key: str, user_id: str, to: str, message: mail.Message) -> bool:
        """Send a mail once for its template and key, to the account's address; whether this call sent it.

        The pair is claimed first, by inserting its row of `MAIL_SENDS`
        (`claim_mail`): a pair already claimed, sent, or failed sends nothing,
        so of two tries at once only one reaches Resend. The send carries
        `Idempotency-Key: <template>/<key>`, so a try that takes over a claim
        a dead container left (`claim_mail`) does not send a second copy of
        one Resend already took. Once sent, the row keeps Resend's id. A
        failure worth trying again (`mail.MailError.retry`) gives the claim
        back, so a later try takes it, and is raised for the caller to decide
        when that is; any other is kept on the row as `failed`, with its short
        reason, and logged as an ERROR, since the same mail would be refused
        again until the operator fixes what Resend said. Nothing is sent while
        mail is off, nor on a database without the send log's migration,
        which is logged as a WARNING for the operator. The row keeps no
        address and no part of the mail.

        Raises:
            mail.MailError: A failure worth trying again; nothing was sent and nothing is claimed.
        """
        if not self.config.mail or not to:
            return False
        try:
            claim = self.claim_mail(template, key, user_id)
        except httpx.HTTPStatusError as error:
            if not self.unmigrated(error):
                raise
            log.warning("Mail %s for account %s is not sent: the mail_sends migration has not run", template, user_id)
            return False
        if claim is None:
            return False
        try:
            sent = self.resend.send(self.config.mail_from, to, message, f"{template}/{key}")
        except mail.MailError as failed:
            if failed.retry:
                self.store.delete(MAIL_SENDS, id=f"eq.{claim['id']}", status="eq.claimed")
                log.warning("Mail %s for account %s (%s) failed and will be tried again: %s", template, user_id, key, failed)
                raise
            self.store.update(MAIL_SENDS, {"status": "failed", "error": failed.detail}, id=f"eq.{claim['id']}")
            log.error("Mail %s for account %s (%s) was refused and will not be sent: %s; fix the Resend setup it names",
                      template, user_id, key, failed)
            return False
        self.store.update(MAIL_SENDS, {"status": "sent", "provider_id": sent[:100], "sent_at": now()}, id=f"eq.{claim['id']}")
        log.info("Mail %s sent to account %s (%s)", template, user_id, key)
        return True

    def claim_mail(self, template: str, key: str, user_id: str) -> dict[str, Any] | None:
        """Claim a mail's template and key by inserting its row of `MAIL_SENDS`, or `None` where another holds them.

        A claim still `claimed` after `MAIL_CLAIM_SECONDS` was left by a try
        that never finished (its container ended mid-send): it is deleted, by
        its id and while still claimed, and the pair claimed afresh, so of two
        tries taking it over only one gets it.
        """
        row = {"user_id": user_id, "template": template, "key": key, "status": "claimed"}
        try:
            return self.store.insert(MAIL_SENDS, row)
        except Taken:
            pass
        held = self.store.rows(MAIL_SENDS, template=f"eq.{template}", key=f"eq.{key}", limit="1")
        if not held or held[0].get("status") != "claimed":
            return None
        since = datetime.now(timezone.utc) - datetime.fromisoformat(str(held[0]["created_at"]))
        if since < timedelta(seconds=MAIL_CLAIM_SECONDS):
            return None
        self.store.delete(MAIL_SENDS, id=f"eq.{held[0]['id']}", status="eq.claimed")
        try:
            return self.store.insert(MAIL_SENDS, row)
        except Taken:
            return None

    def welcome(self, user: User, name: str) -> None:
        """Send a new account its welcome (`mail.welcome`), once; a failure of any kind is logged and goes no further.

        It runs off the request that read the profile first (`profile`), so it
        never raises into one. A failure worth trying again leaves no claim,
        but nothing tries it again: the welcome belongs to the first reading,
        which is past.
        """
        try:
            self.mail_once("welcome", user.id, user.id, user.email, mail.welcome(self.config.site_url, name))
        except Exception:
            log.exception("The welcome of account %s was not sent", user.id)

    def invoice_item(self, invoice: dict[str, Any]) -> str:
        """What an invoice is for, as a mail names it: its plan's Product name (`billing.product_name`), else Moody's plan.

        The plan is the one the Price of its first line that charges something
        belongs to (`price_offer`); a plan change's invoice says so.
        """
        lines = (invoice.get("lines") or {}).get("data") or []
        charged = next((line for line in lines if int(line.get("amount") or 0) > 0), lines[0] if lines else {})
        price = ((charged.get("pricing") or {}).get("price_details") or {}).get("price")
        price_id = price.get("id") if isinstance(price, dict) else price
        offer = self.price_offer(price_id) if isinstance(price_id, str) else None
        plan = self.offers().plans.get(offer.plan) if offer is not None else None
        item = (
            billing.product_name(str(plan.get("name") or offer.plan), self.brand(), offer.interval)
            if plan is not None and offer is not None else f"your {self.brand()} plan"
        )
        return f"{item} (plan change)" if invoice.get("billing_reason") == "subscription_update" else item

    def settle_invoice(self, invoice: dict[str, Any]) -> None:
        """Mail an account what Stripe holds of an invoice: a receipt once it is paid, or a note once its payment failed.

        The invoice is as Stripe holds it now, never as the event said. A
        receipt (`payment_received`) goes for one `paid` for more than nothing
        (`amount_paid`); a note (`payment_failed`) for one still `open` after
        at least one failed attempt, except the first invoice of a
        subscription (`subscription_create`), whose payer is at the Checkout
        and sees its refusal there. Each is sent once per invoice
        (`mail_once`), however often Stripe reports it or retries the
        payment. The account is the one that holds the invoice's customer
        (`billing_profile`), and the mail goes to the address its profile
        keeps, which is its sign-in address; Stripe's `customer_email` is
        never used. Nothing else is settled from an invoice.

        Raises:
            Refused: 502 where the mail failed in a way a later delivery may not, so Stripe delivers the event again.
        """
        status, attempts = invoice.get("status"), int(invoice.get("attempt_count") or 0)
        if status == "paid" and int(invoice.get("amount_paid") or 0) > 0:
            template = "payment_received"
        elif status == "open" and attempts > 0 and invoice.get("billing_reason") != "subscription_create":
            template = "payment_failed"
        else:
            return
        parent = (invoice.get("parent") or {}).get("subscription_details") or {}
        profile = self.billing_profile(invoice, invoice.get("customer"), (parent.get("metadata") or {}).get("user_id"))
        if profile is None:
            return
        site, name, currency = self.config.site_url, str(profile.get("name") or ""), str(invoice.get("currency") or "usd")
        item = self.invoice_item(invoice)
        if template == "payment_received":
            paid_at = (invoice.get("status_transitions") or {}).get("paid_at") or invoice.get("created") or time.time()
            message = mail.payment_received(site, name, mail.Receipt(
                item, datetime.fromtimestamp(int(paid_at), timezone.utc), int(invoice["amount_paid"]), currency,
                invoice.get("number"), invoice.get("hosted_invoice_url"),
            ))
        else:
            message = mail.payment_failed(site, name, item, int(invoice.get("amount_due") or 0), currency)
        try:
            self.mail_once(template, str(invoice["id"]), profile["id"], str(profile.get("email") or ""), message)
        except mail.MailError as failed:
            raise Refused(502, "The mail of this invoice was not sent yet. Deliver the event again.") from failed

    def sync_stripe_offers(self) -> dict[str, Any]:
        """Make in Stripe everything the offers sell now, and report each: Products, Prices, Coupons, and the portal.

        Each plan's Product is made or renamed to its name; each plan on
        sale's current version gets its month and year Prices; each running
        promotion its Coupon per interval, keyed `<promotion>:<interval>`, or
        for a fixed price its Coupon per plan it discounts now, keyed
        `<promotion>:<plan>:month`; and the portal its configuration.
        Every object is reported with whether it was made or found, and
        Stripe's reason where it was not, so the operator sees a missing
        permission of a restricted key before a person's checkout does. Last,
        the account's webhook endpoints are read (`billing.Stripe.webhook_endpoints`)
        and reported as kind `webhook`, key `events`: ok where an enabled
        endpoint to Moody's route sends every event the webhook settles
        (`billing.EVENT_OBJECTS`), else the events missing, or why they could
        not be read.
        """
        self.billing_on()
        book, now = self.offers(), self.clock()
        report: list[dict[str, Any]] = []

        def attempt(kind: str, key: str, action: Callable[[], str]) -> None:
            try:
                report.append({"kind": kind, "key": key, "id": action(), "ok": True, "error": None})
            except (billing.StripeError, ValueError, httpx.HTTPStatusError) as failed:
                log.warning("Stripe sync of %s %s failed: %s", kind, key, failed)
                detail = (
                    str(failed) if type(failed) is ValueError
                    else getattr(failed, "detail", None) or getattr(failed, "code", None) or type(failed).__name__
                )
                report.append({"kind": kind, "key": key, "id": None, "ok": False, "error": str(detail)})

        def product(plan: dict[str, Any], interval: str) -> str:
            made = self.stripe.plan_product(plan["id"], plan["name"], self.brand(), interval)
            self.stripe.rename_product(plan["id"], plan["name"], self.brand(), interval)
            return made

        def webhook() -> str:
            endpoints = self.stripe.webhook_endpoints()
            if not endpoints:
                raise ValueError(f"no enabled webhook endpoint sends to {billing.WEBHOOK_PATH}")
            sent = {event for one in endpoints for event in one.get("enabled_events") or []}
            missing = [] if "*" in sent else [event for event in billing.EVENT_OBJECTS if event not in sent]
            if missing:
                raise ValueError(f"missing: {', '.join(missing)}")
            return ",".join(str(one.get("id")) for one in endpoints)

        for plan in book.on_sale():
            version = book.current(plan["id"], now)
            for interval in billing.INTERVALS:
                if interval == "month" or (version is not None and version.period_cents(interval) is not None):
                    attempt("product", billing.plan_product(plan["id"], interval), lambda plan=plan, interval=interval: product(plan, interval))
                if version is not None and version.period_cents(interval) is not None:
                    attempt("price", version.lookup_key(interval),
                            lambda version=version, interval=interval: self.version_price(version, interval)["id"])
        for promotion in book.promotions:
            if not promotion.running(now):
                continue
            if promotion.prices is not None:
                for plan_id in book.fixed_prices(promotion, now) or {}:
                    attempt("coupon", f"{promotion.id}:{plan_id}:month",
                            lambda promotion=promotion, plan_id=plan_id: self.promotion_coupon(promotion, "month", plan_id))
                continue
            for interval in promotion.intervals:
                attempt("coupon", f"{promotion.id}:{interval}",
                        lambda promotion=promotion, interval=interval: self.promotion_coupon(promotion, interval))
        site = self.config.site_url
        attempt("portal", "configuration",
                lambda: self.stripe.portal_configuration(self.portal_products(), f"{site}/app/?settings=billing"))
        attempt("webhook", "events", webhook)
        self.forget_offers()
        return {"objects": report}
