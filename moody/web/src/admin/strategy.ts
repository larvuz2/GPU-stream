/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pricing strategy's rules as the admin page knows them: the bounds the control plane enforces
 * on every offer write, the arithmetic of a price per credit and a promotion's reference price, and
 * how the page writes money, credits, windows, and times.
 *
 * The control plane decides: it checks every write itself and answers with its own sentence, which
 * the page shows as it is. These rules are what the dialogs show before a write is sent, so the
 * operator sees an end that is too far or a promotion too close to the last one while typing, and
 * what the demo (`demoOffers.ts`) refuses with, so the dialogs' refusals can be exercised with no
 * control plane. Each check returns the first rule a write breaks, as a {@link Refusal} with the
 * status the control plane answers it with (400 for a value out of bounds, 409 for a conflict with
 * what exists), or `null`.
 *
 * A version's credits are whole credits a week. Every comparison with a price a month (what a credit
 * sells for, the cost floor, the most a price may buy) reads the weekly figure over a month, times
 * 52 over 12 ({@link monthCredits}), as the control plane reckons it.
 *
 * Times are entered and shown in the operator's own time zone, and every one carries its UTC value
 * as well ({@link utcText}), since the control plane stores and enforces them in UTC.
 * @module
 */
import { monthCredits } from '../lib/catalog';
import { creditCount, usd } from '../lib/format';
import type {
  AdminModel,
  AdminPlan,
  AdminPlanVersion,
  AdminPromotion,
  BillingInterval,
  NewPerk,
  NewPromotion,
  OfferState,
  PerkUnit,
  WindowEdit,
} from './api';

/** A day, in milliseconds. */
export const DAY_MS = 86_400_000;

/** The largest discount a promotion may give, in percent. */
export const MOST_PERCENT_OFF = 90;

/** The longest window of a promotion or a perk, and the furthest a version may be scheduled, in days. */
export const MOST_DAYS = 90;

/** The fewest days between a promotion's end and the next one's start on the same plan and interval. */
export const PROMOTION_GAP_DAYS = 7;

/** The most plans on sale at once, the customer portal's product limit. */
export const MOST_PLANS_ON_SALE = 10;

/** The most credits a month a version may give per dollar of its monthly price, as a multiple of the base rate. */
export const CREDITS_PER_DOLLAR_MOST = 2;

/** The most showcase models. */
export const MOST_SHOWCASE = 4;

/** How far in the past a new window may start, for a form filled in a minute ago. */
export const START_GRACE_MS = 5 * 60_000;

/** A plan's id: a lowercase letter, then 1 to 23 lowercase letters, digits, or dashes. */
export const PLAN_ID = /^[a-z][a-z0-9-]{1,23}$/;

/** The monthly price's bounds, in cents. */
export const MONTHLY_CENTS = { least: 100, most: 1_000_000 } as const;

/** A perk's caps' bounds, by unit: the most a day and the most over the perk. */
export const CAPS: Record<PerkUnit, { day: number; period: number }> = {
  image: { day: 1000, period: 30_000 },
  second: { day: 3600, period: 108_000 },
};

/** A rule a write breaks: the status the control plane answers it with, and its sentence. */
export interface Refusal {
  /** 400 for a value out of bounds, 409 for a conflict with what exists. */
  status: 400 | 409;
  /** What the operator is told. */
  message: string;
}

/**
 * Makes a {@link Refusal} of a value out of bounds.
 *
 * @param message What the operator is told.
 * @returns The refusal.
 */
function bad(message: string): Refusal {
  return { status: 400, message };
}

/**
 * Makes a {@link Refusal} of a conflict with what exists.
 *
 * @param message What the operator is told.
 * @returns The refusal.
 */
function conflict(message: string): Refusal {
  return { status: 409, message };
}

/**
 * Writes an amount of cents as dollars, without cents where there are none.
 *
 * @param cents The amount, in cents.
 * @returns Text such as `$100` or `$49.50`.
 */
export function cents(cents: number): string {
  return usd(cents / 100);
}

/** Writes a price per credit, which is a fraction of a cent, to four decimals. */
const perCreditFormat = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  minimumFractionDigits: 4,
  maximumFractionDigits: 4,
});

/**
 * Writes what one credit sells for.
 *
 * @param usdPerCredit The price of a credit, in US dollars.
 * @returns Text such as `$0.0095`.
 */
export function perCreditText(usdPerCredit: number): string {
  return perCreditFormat.format(usdPerCredit);
}

/** A version's money: its prices and its credits a week. */
export interface VersionMoney {
  /** The monthly price, in cents. */
  monthly_cents: number;
  /** The annual price, in cents, or `null`. */
  annual_cents: number | null;
  /** Whole credits a week. */
  week_credits: number;
}

/**
 * What a credit sells for at a monthly amount, over the month the weekly credits come to.
 *
 * @param centsPerMonth What a month costs, in cents.
 * @param weekCredits Credits a week.
 * @returns US dollars per credit.
 */
export function perCredit(centsPerMonth: number, weekCredits: number): number {
  return centsPerMonth / 100 / monthCredits({ week_credits: weekCredits });
}

/**
 * Reads an amount of dollars typed in a field into cents.
 *
 * @param text What was typed: `100`, `$1,200`, or `49.5`.
 * @returns The cents, or `null` where it is not an amount.
 */
export function parseDollars(text: string): number | null {
  const match = /^\$?\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?$/.exec(text.trim());
  if (match?.[1] === undefined) {
    return null;
  }
  const whole = Number(match[1].replaceAll(',', ''));
  const fraction = Number((match[2] ?? '0').padEnd(2, '0'));
  return whole * 100 + fraction;
}

/**
 * Writes cents as dollars for a field, without a sign or separators.
 *
 * @param amount The cents.
 * @returns Text such as `100` or `49.50`.
 */
export function dollarsField(amount: number): string {
  return amount % 100 === 0 ? String(amount / 100) : (amount / 100).toFixed(2);
}

/**
 * Reads a number typed in a field: whole, or with decimals where `decimals` allows.
 *
 * @param text What was typed, with or without thousands separators.
 * @param decimals The most decimals it may have.
 * @returns The number, or `null` where it is not one.
 */
export function parseNumber(text: string, decimals = 0): number | null {
  const typed = text.trim().replaceAll(',', '');
  const pattern = decimals === 0 ? /^\d+$/ : new RegExp(`^\\d+(?:\\.\\d{1,${String(decimals)}})?$`);
  return pattern.test(typed) ? Number(typed) : null;
}

/** Writes a moment in the operator's time zone, with the zone named. */
const localFormat = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
  timeZoneName: 'short',
});

/** Writes a moment briefly in the operator's time zone, for a table. */
const briefFormat = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });

/**
 * Writes a moment in the operator's time zone.
 *
 * @param at Milliseconds since the epoch, or an ISO 8601 timestamp.
 * @param brief Whether to leave out the year and the zone, for a table.
 * @returns Text such as `Dec 18, 2026, 1:00 AM GMT+1`, or a dash for an unreadable one.
 */
export function localText(at: number | string, brief = false): string {
  const moment = typeof at === 'number' ? at : Date.parse(at);
  if (Number.isNaN(moment)) {
    return '—';
  }
  return (brief ? briefFormat : localFormat).format(moment);
}

/**
 * Writes a moment in UTC, as the control plane stores it.
 *
 * @param at Milliseconds since the epoch, or an ISO 8601 timestamp.
 * @returns Text such as `2026-12-18 00:00 UTC`, or a dash for an unreadable one.
 */
export function utcText(at: number | string): string {
  const moment = typeof at === 'number' ? at : Date.parse(at);
  if (Number.isNaN(moment)) {
    return '—';
  }
  return `${new Date(moment).toISOString().slice(0, 16).replace('T', ' ')} UTC`;
}

/**
 * Writes a moment for a `datetime-local` field, in the operator's time zone.
 *
 * @param at Milliseconds since the epoch.
 * @returns Text such as `2026-12-18T01:00`.
 */
export function toLocalField(at: number): string {
  const moment = new Date(at);
  const pad = (value: number): string => String(value).padStart(2, '0');
  return `${String(moment.getFullYear())}-${pad(moment.getMonth() + 1)}-${pad(moment.getDate())}T${pad(moment.getHours())}:${pad(moment.getMinutes())}`;
}

/**
 * Reads a `datetime-local` field, which is in the operator's time zone.
 *
 * @param value The field's value.
 * @returns Milliseconds since the epoch, or `null` where it is empty or unreadable.
 */
export function fromLocalField(value: string): number | null {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$/.test(value)) {
    return null;
  }
  const moment = new Date(value).getTime();
  return Number.isNaN(moment) ? null : moment;
}

/**
 * Writes how long a window is.
 *
 * @param milliseconds Its length.
 * @returns Text such as `14 days`, `13.5 days`, or `6 hours`.
 */
export function lengthText(milliseconds: number): string {
  if (milliseconds < DAY_MS) {
    const hours = Math.round(milliseconds / 3_600_000);
    return `${String(hours)} ${hours === 1 ? 'hour' : 'hours'}`;
  }
  const days = Math.round((milliseconds / DAY_MS) * 10) / 10;
  return `${String(days)} ${days === 1 ? 'day' : 'days'}`;
}

/**
 * When a promotion or a perk ends: its end as set, or sooner where it was ended early.
 *
 * @param offer The promotion or perk.
 * @param offer.ends_at Its end as set.
 * @param offer.ended_at When it was ended early, or `null`.
 * @returns Milliseconds since the epoch.
 */
export function endOf({ ends_at, ended_at }: { ends_at: string; ended_at: string | null }): number {
  const set = Date.parse(ends_at);
  return ended_at === null ? set : Math.min(set, Date.parse(ended_at));
}

/**
 * Where a window stands at a moment.
 *
 * @param offer The promotion or perk.
 * @param offer.starts_at When it starts.
 * @param offer.ends_at Its end as set.
 * @param offer.ended_at When it was ended early, or `null`.
 * @param now The moment, in milliseconds since the epoch.
 * @returns `scheduled` before its start, `running` until its end, `ended` after.
 */
export function stateAt(offer: { starts_at: string; ends_at: string; ended_at: string | null }, now: number): OfferState {
  if (now < Date.parse(offer.starts_at)) {
    return 'scheduled';
  }
  return now < endOf(offer) ? 'running' : 'ended';
}

/**
 * The version of a plan in effect at a moment: the highest whose time has come.
 *
 * @param plan The plan.
 * @param at The moment, in milliseconds since the epoch.
 * @returns The version, or `undefined` where none had come by then.
 */
export function versionAt(plan: AdminPlan, at: number): AdminPlanVersion | undefined {
  return plan.versions
    .filter((version) => Date.parse(version.effective_at) <= at)
    .reduce<AdminPlanVersion | undefined>((best, version) => (best === undefined || version.version > best.version ? version : best), undefined);
}

/**
 * The plan's versions not yet in effect, soonest first.
 *
 * @param plan The plan.
 * @param now The moment, in milliseconds since the epoch.
 * @returns The scheduled versions.
 */
export function scheduledVersions(plan: AdminPlan, now: number): AdminPlanVersion[] {
  return plan.versions
    .filter((version) => Date.parse(version.effective_at) > now)
    .sort((a, b) => Date.parse(a.effective_at) - Date.parse(b.effective_at));
}

/**
 * What each invoice of an interval is on a version, without promotion.
 *
 * @param version The version.
 * @param interval The interval.
 * @returns The cents, or `null` where the version does not sell the interval.
 */
export function listCents(version: AdminPlanVersion, interval: BillingInterval): number | null {
  return interval === 'month' ? version.monthly_cents : version.annual_cents;
}

/**
 * The plan and interval pairs a promotion covers.
 *
 * @param promotion The promotion's plans and intervals.
 * @param promotion.plan_ids Its plans, or `null` for every plan on sale.
 * @param promotion.intervals Its intervals.
 * @param plans Every plan.
 * @returns Keys such as `plus:year`.
 */
export function pairsOf(
  promotion: { plan_ids: string[] | null; intervals: BillingInterval[] },
  plans: AdminPlan[],
): string[] {
  const ids = promotion.plan_ids ?? plans.filter((plan) => plan.on_sale).map((plan) => plan.id);
  return ids.flatMap((id) => promotion.intervals.map((interval) => `${id}:${interval}`));
}

/**
 * The first bound a version's money breaks.
 *
 * @param money The version's money.
 * @param creditUsd What a credit is worth.
 * @returns The refusal, or `null`.
 */
export function versionProblem(money: VersionMoney, creditUsd: number): Refusal | null {
  const { monthly_cents: monthly, annual_cents: annual, week_credits: credits } = money;
  if (!Number.isInteger(monthly) || monthly < MONTHLY_CENTS.least || monthly > MONTHLY_CENTS.most) {
    return bad(`The monthly price is from ${cents(MONTHLY_CENTS.least)} to ${cents(MONTHLY_CENTS.most)}.`);
  }
  if (annual !== null && (!Number.isInteger(annual) || annual < 100 || annual > monthly * 12 - 1)) {
    return bad(`The annual price is from $1 to ${cents(monthly * 12 - 1)}: less than twelve monthly payments.`);
  }
  const most = mostWeekCredits(monthly, creditUsd);
  if (!Number.isInteger(credits) || credits < 1 || credits > most) {
    return bad(`Credits a week are from 1 to ${creditCount(most)}: over a month, at most twice what the monthly price buys.`);
  }
  return null;
}

/**
 * The most credits a week a monthly price may give: the most whose month, times 52 over 12, stays
 * within {@link CREDITS_PER_DOLLAR_MOST} times what the price buys at the base rate.
 *
 * @param monthlyCents The monthly price, in cents.
 * @param creditUsd What a credit is worth.
 * @returns Whole credits.
 */
export function mostWeekCredits(monthlyCents: number, creditUsd: number): number {
  return Math.floor((CREDITS_PER_DOLLAR_MOST * monthlyCents) / 100 / creditUsd / monthCredits({ week_credits: 1 }));
}

/** One price under the cost floor: what it is, and what a credit sells for at it. */
export interface BelowCostLine {
  /** What the price is, such as `Plus annual at 20% off`. */
  label: string;
  /** What a credit sells for at it, in US dollars. */
  usdPerCredit: number;
}

/**
 * The prices of a version, discounted or not, that sell a credit under the cost floor.
 *
 * @param label What the version is called, such as `Plus v2`.
 * @param money The version's money.
 * @param floor The cost floor, in US dollars a credit.
 * @param discount The discount, in percent, and the intervals it applies to, or a promotional
 *   monthly price in cents, which is monthly billing alone; none for list prices.
 * @returns One line per price under the floor.
 */
export function belowCost(
  label: string,
  money: VersionMoney,
  floor: number,
  discount: { percent: number; intervals: BillingInterval[] } | { cents: number } = { percent: 0, intervals: [] },
): BelowCostLine[] {
  if ('cents' in discount) {
    const usdPerCredit = money.week_credits > 0 ? perCredit(discount.cents, money.week_credits) : Infinity;
    return usdPerCredit < floor ? [{ label: `${label} monthly at ${cents(discount.cents)}`, usdPerCredit }] : [];
  }
  const lines: BelowCostLine[] = [];
  for (const interval of discount.intervals.length > 0 ? discount.intervals : (['month', 'year'] as const)) {
    const list = interval === 'month' ? money.monthly_cents : money.annual_cents;
    if (list === null || money.week_credits <= 0) {
      continue;
    }
    const factor = 1 - discount.percent / 100;
    const usdPerCredit = perCredit((list * factor) / (interval === 'year' ? 12 : 1), money.week_credits);
    if (usdPerCredit < floor) {
      const off = discount.percent > 0 ? ` at ${String(discount.percent)}% off` : '';
      lines.push({ label: `${label} ${interval === 'month' ? 'monthly' : 'annual'}${off}`, usdPerCredit });
    }
  }
  return lines;
}

/**
 * Words prices under the cost floor as the control plane's 409 does.
 *
 * @param lines The prices under it.
 * @param floor The floor, in US dollars a credit.
 * @returns The sentence, beginning `Below cost`.
 */
export function belowCostSentence(lines: BelowCostLine[], floor: number): string {
  const each = lines.map((line) => `${line.label} sells a credit for ${perCreditText(line.usdPerCredit)}`).join('; ');
  return `Below cost: ${each}, under the cost floor of ${perCreditText(floor)} a credit. Accept it to go ahead.`;
}

/**
 * The first bound a new plan breaks, its money aside.
 *
 * @param body The plan's details.
 * @param body.id Its id.
 * @param body.name Its name.
 * @param body.blurb Its line.
 * @param body.sort Its place.
 * @param plans Every plan.
 * @returns The refusal, or `null`.
 */
export function planProblem(
  body: { id: string; name: string; blurb: string; sort: number },
  plans: AdminPlan[],
): Refusal | null {
  if (!PLAN_ID.test(body.id)) {
    return bad('A plan id is a lowercase letter, then 1 to 23 lowercase letters, digits, or dashes.');
  }
  if (plans.some((plan) => plan.id === body.id)) {
    return conflict(`A plan with the id “${body.id}” exists already; an id is never used twice.`);
  }
  return detailsProblem(body) ?? onSaleProblem(true, null, plans);
}

/**
 * The first bound a plan's details break.
 *
 * @param details The details that are set.
 * @param details.name Its name.
 * @param details.blurb Its line.
 * @param details.sort Its place.
 * @returns The refusal, or `null`.
 */
export function detailsProblem(details: { name?: string; blurb?: string; sort?: number }): Refusal | null {
  if (details.name !== undefined && (details.name.trim().length < 1 || details.name.length > 40)) {
    return bad('A plan’s name is 1 to 40 characters.');
  }
  if (details.blurb !== undefined && details.blurb.length > 140) {
    return bad('A plan’s line is at most 140 characters.');
  }
  if (details.sort !== undefined && (!Number.isInteger(details.sort) || details.sort < 0 || details.sort > 1000)) {
    return bad('A plan’s place is a whole number from 0 to 1000.');
  }
  return null;
}

/**
 * Whether putting a plan on sale, or taking one off, breaks the limits on plans on sale.
 *
 * @param onSale Whether it would be on sale.
 * @param id The plan, or `null` for a new one.
 * @param plans Every plan.
 * @returns The refusal, or `null`.
 */
export function onSaleProblem(onSale: boolean, id: string | null, plans: AdminPlan[]): Refusal | null {
  const others = plans.filter((plan) => plan.on_sale && plan.id !== id).length;
  if (onSale && others >= MOST_PLANS_ON_SALE) {
    return conflict(`At most ${String(MOST_PLANS_ON_SALE)} plans are on sale at once, the customer portal’s limit. Retire one first.`);
  }
  if (!onSale && others === 0) {
    return conflict('The last plan on sale cannot be retired: the page would offer nothing.');
  }
  return null;
}

/**
 * The first bound a version's time of effect breaks.
 *
 * @param at When it takes over, or `null` for now.
 * @param now The moment, in milliseconds since the epoch.
 * @returns The refusal, or `null`.
 */
export function effectiveProblem(at: number | null, now: number): Refusal | null {
  if (at !== null && (at < now - START_GRACE_MS || at > now + MOST_DAYS * DAY_MS)) {
    return bad(`A version takes over now or at a time within ${String(MOST_DAYS)} days.`);
  }
  return null;
}

/**
 * The first bound a new window breaks: a start not in the past, an end after it, and at most
 * {@link MOST_DAYS} days.
 *
 * @param start When it starts.
 * @param end When it ends.
 * @param now The moment, in milliseconds since the epoch.
 * @returns The refusal, or `null`.
 */
export function windowProblem(start: number, end: number, now: number): Refusal | null {
  if (Number.isNaN(start) || Number.isNaN(end)) {
    return bad('A start and an end are required.');
  }
  if (start < now - START_GRACE_MS) {
    return bad('The start is in the past; start it now or later.');
  }
  if (end <= start) {
    return bad('The end is after the start.');
  }
  if (end > start + MOST_DAYS * DAY_MS) {
    return bad(`It lasts at most ${String(MOST_DAYS)} days; this one would last ${lengthText(end - start)}.`);
  }
  return null;
}

/**
 * The first bound a new promotion breaks, its conflicts with the other promotions included.
 *
 * @param body The promotion.
 * @param plans Every plan.
 * @param promotions Every promotion.
 * @param now The moment, in milliseconds since the epoch.
 * @returns The refusal, or `null`.
 */
export function promotionProblem(
  body: NewPromotion,
  plans: AdminPlan[],
  promotions: AdminPromotion[],
  now: number,
): Refusal | null {
  if (body.name.trim().length < 1 || body.name.length > 80) {
    return bad('A promotion’s name is 1 to 80 characters.');
  }
  if (body.headline.trim().length < 1 || body.headline.length > 40) {
    return bad('A promotion’s headline is 1 to 40 characters.');
  }
  const money = promotionMoneyProblem(body, plans, now);
  if (money !== null) {
    return money;
  }
  if (body.intervals.length === 0 || new Set(body.intervals).size !== body.intervals.length) {
    return bad('A promotion discounts monthly billing, annual billing, or both.');
  }
  const monthly = body.intervals.includes('month');
  if (monthly !== (body.months !== null) || (body.months !== null && (!Number.isInteger(body.months) || body.months < 1 || body.months > 12))) {
    return bad('Monthly billing is discounted for 1 to 12 months, and only where the promotion covers it.');
  }
  if (body.plan_ids !== null && (body.plan_ids.length === 0 || body.plan_ids.some((id) => !plans.some((plan) => plan.id === id)))) {
    return bad('Pick at least one existing plan, or every plan on sale.');
  }
  if (body.max_redemptions !== null && (!Number.isInteger(body.max_redemptions) || body.max_redemptions < 1)) {
    return bad('The most redemptions is a whole number above 0, or none.');
  }
  const start = Date.parse(body.starts_at);
  const end = Date.parse(body.ends_at);
  const window = windowProblem(start, end, now);
  if (window !== null) {
    return window;
  }
  return promotionConflict(body, start, end, plans, promotions, now, null);
}

/**
 * The first bound a new promotion's money breaks: a percent off, or a price on each plan it covers.
 *
 * A promotion sets one or the other. A percent is above 0 and at most {@link MOST_PERCENT_OFF}, to
 * two decimals. Prices are for monthly billing alone, on exactly the plans they price, each held to
 * {@link fixedPriceProblem} against the monthly price of the plan's version in effect now, as the
 * control plane holds it.
 *
 * @param body The promotion.
 * @param plans Every plan.
 * @param now The moment, in milliseconds since the epoch.
 * @returns The refusal, or `null`.
 */
function promotionMoneyProblem(body: NewPromotion, plans: AdminPlan[], now: number): Refusal | null {
  const { percent_off: percent, prices } = body;
  if ((percent === undefined) === (prices === undefined)) {
    return bad('A promotion takes a percent off or a price for each plan, not both.');
  }
  if (percent !== undefined) {
    if (!(percent > 0) || percent > MOST_PERCENT_OFF || Math.round(percent * 100) !== percent * 100) {
      return bad(`The discount is above 0 and at most ${String(MOST_PERCENT_OFF)} percent, to two decimals.`);
    }
    return null;
  }
  const ids = Object.keys(prices ?? {});
  if (ids.length === 0) {
    return bad('Set a price for at least one plan.');
  }
  if (body.intervals.length !== 1 || body.intervals[0] !== 'month' || body.months === null) {
    return bad('A promotion that sets prices discounts the first months of monthly billing only.');
  }
  const covered = new Set(body.plan_ids ?? []);
  if (body.plan_ids?.length !== ids.length || ids.some((id) => !covered.has(id))) {
    return bad('A promotion that sets prices covers exactly the plans it prices.');
  }
  for (const id of ids) {
    const plan = plans.find((candidate) => candidate.id === id);
    const version = plan === undefined ? undefined : versionAt(plan, now);
    if (plan === undefined || version === undefined) {
      return bad('Set prices on existing plans only.');
    }
    const problem = fixedPriceProblem(plan.name, prices?.[id] ?? 0, version.monthly_cents);
    if (problem !== null) {
      return bad(problem);
    }
  }
  return null;
}

/**
 * The first bound one plan's promotional monthly price breaks: whole cents, at least $1, under the
 * list price, and at most {@link MOST_PERCENT_OFF} percent off it.
 *
 * @param name The plan's name, which the sentence opens with.
 * @param price The promotional price, in cents.
 * @param list The plan's monthly list price, in cents.
 * @returns The sentence, or `null`.
 */
export function fixedPriceProblem(name: string, price: number, list: number): string | null {
  if (!Number.isInteger(price) || price < MONTHLY_CENTS.least) {
    return `${name}’s price is at least ${cents(MONTHLY_CENTS.least)}, in whole cents.`;
  }
  if (price >= list) {
    return `${name}’s price must be under its list price, ${cents(list)} a month.`;
  }
  if ((list - price) * 100 > MOST_PERCENT_OFF * list) {
    return `${name}’s price is at most ${String(MOST_PERCENT_OFF)}% off its list price: at least ${cents(Math.ceil((list * (100 - MOST_PERCENT_OFF)) / 100))} a month.`;
  }
  return null;
}

/**
 * The saving a promotional price shows against the list price, as the control plane works it out.
 *
 * @param price The promotional price, in cents.
 * @param list The list price it is compared with, in cents.
 * @returns Whole percent, rounded down, so a saving is never overstated.
 */
export function savingPercent(price: number, list: number): number {
  return list <= price ? 0 : Math.floor((100 * (list - price)) / list);
}

/**
 * Whether a promotion's window conflicts with another promotion on a plan and interval they share:
 * overlapping one that has not ended, or starting within {@link PROMOTION_GAP_DAYS} of one's end.
 *
 * @param promotion The promotion's plans and intervals.
 * @param promotion.plan_ids Its plans, or `null` for every plan on sale.
 * @param promotion.intervals Its intervals.
 * @param start When it starts.
 * @param end When it ends.
 * @param plans Every plan.
 * @param promotions Every promotion.
 * @param now The moment, in milliseconds since the epoch.
 * @param self The promotion's own id where it exists, which is not compared with itself.
 * @returns The refusal, or `null`.
 */
export function promotionConflict(
  promotion: { plan_ids: string[] | null; intervals: BillingInterval[] },
  start: number,
  end: number,
  plans: AdminPlan[],
  promotions: AdminPromotion[],
  now: number,
  self: string | null,
): Refusal | null {
  const pairs = new Set(pairsOf(promotion, plans));
  for (const other of promotions) {
    if (other.id === self) {
      continue;
    }
    const shared = pairsOf(other, plans).filter((pair) => pairs.has(pair));
    if (shared.length === 0) {
      continue;
    }
    const otherEnd = endOf(other);
    const otherStart = Date.parse(other.starts_at);
    const pair = pairText(shared[0] ?? '', plans);
    if (otherEnd > now && start < otherEnd && otherStart < end) {
      return conflict(`It overlaps “${other.name}” on ${pair}, which runs until ${localText(otherEnd)}.`);
    }
    if (otherEnd <= start && start - otherEnd < PROMOTION_GAP_DAYS * DAY_MS) {
      return conflict(
        `“${other.name}” ended on ${pair} at ${localText(otherEnd)}; the next one there starts at least ${String(PROMOTION_GAP_DAYS)} days later, from ${localText(otherEnd + PROMOTION_GAP_DAYS * DAY_MS)}.`,
      );
    }
  }
  return null;
}

/**
 * Names a plan and interval pair.
 *
 * @param pair A key such as `plus:year`.
 * @param plans Every plan.
 * @returns Text such as `Plus annual`.
 */
export function pairText(pair: string, plans: AdminPlan[]): string {
  const [id = '', interval = ''] = pair.split(':');
  const name = plans.find((plan) => plan.id === id)?.name ?? id;
  return `${name} ${interval === 'year' ? 'annual' : 'monthly'}`;
}

/**
 * The first rule a change to an existing window breaks: a start moves only before it, an end moves
 * freely before the start and only sooner after it, never into the past.
 *
 * @param current The promotion or perk as it is.
 * @param current.starts_at When it starts.
 * @param current.ends_at Its end as set.
 * @param current.ended_at When it was ended early, or `null`.
 * @param edit The change.
 * @param now The moment, in milliseconds since the epoch.
 * @param noun What it is, `promotion` or `perk`, for the sentences.
 * @returns The refusal, or `null`.
 */
export function editProblem(
  current: { starts_at: string; ends_at: string; ended_at: string | null },
  edit: WindowEdit,
  now: number,
  noun: 'promotion' | 'perk',
): Refusal | null {
  if (edit.name !== undefined && (edit.name.trim().length < 1 || edit.name.length > 80)) {
    return bad(`A ${noun}’s name is 1 to 80 characters.`);
  }
  const most = noun === 'promotion' ? 40 : 48;
  if (edit.headline !== undefined && (edit.headline.trim().length < 1 || edit.headline.length > most)) {
    return bad(`A ${noun}’s headline is 1 to ${String(most)} characters.`);
  }
  const startMoves = edit.starts_at !== undefined && Date.parse(edit.starts_at) !== Date.parse(current.starts_at);
  const endMoves = edit.ends_at !== undefined && Date.parse(edit.ends_at) !== Date.parse(current.ends_at);
  if (!startMoves && !endMoves) {
    return null;
  }
  const state = stateAt(current, now);
  if (state === 'ended') {
    return conflict(`An ended ${noun}’s window does not change.`);
  }
  const start = Date.parse(edit.starts_at ?? current.starts_at);
  const end = Date.parse(edit.ends_at ?? current.ends_at);
  if (startMoves && state === 'running') {
    return conflict(`A running ${noun}’s start does not move.`);
  }
  if (startMoves && start < now) {
    return bad('The start is in the past; start it now or later.');
  }
  if (state === 'running') {
    if (endMoves && (end >= Date.parse(current.ends_at) || end < now - START_GRACE_MS)) {
      return conflict(`A running ${noun} can only end sooner.`);
    }
    return null;
  }
  if (end <= start) {
    return bad('The end is after the start.');
  }
  if (end > start + MOST_DAYS * DAY_MS) {
    return bad(`It lasts at most ${String(MOST_DAYS)} days; this one would last ${lengthText(end - start)}.`);
  }
  return null;
}

/**
 * The first bound a new perk breaks.
 *
 * @param body The perk.
 * @param plans Every plan.
 * @param models The cost study's models.
 * @param now The moment, in milliseconds since the epoch.
 * @returns The refusal, or `null`.
 */
export function perkProblem(body: NewPerk, plans: AdminPlan[], models: AdminModel[], now: number): Refusal | null {
  if (body.name.trim().length < 1 || body.name.length > 80) {
    return bad('A perk’s name is 1 to 80 characters.');
  }
  if (body.headline.trim().length < 1 || body.headline.length > 48) {
    return bad('A perk’s headline is 1 to 48 characters.');
  }
  const model = models.find((candidate) => candidate.id === body.model);
  if (model === undefined) {
    return bad('No cost data for that model.');
  }
  if (body.plan_ids.length === 0 || body.plan_ids.some((id) => !plans.some((plan) => plan.id === id))) {
    return bad('Pick at least one existing plan.');
  }
  if (!Number.isInteger(body.days) || body.days < 1 || body.days > MOST_DAYS) {
    return bad(`A perk lasts 1 to ${String(MOST_DAYS)} days from an account’s first covered generation.`);
  }
  const caps = CAPS[model.unit];
  const unit = unitText(model.unit, 2);
  if (!(body.day_cap > 0) || body.day_cap > caps.day) {
    return bad(`The daily cap is above 0 and at most ${creditCount(caps.day)} ${unit}.`);
  }
  if (body.period_cap < body.day_cap || body.period_cap > caps.period) {
    return bad(`The total cap is at least the daily cap and at most ${creditCount(caps.period)} ${unit}.`);
  }
  return windowProblem(Date.parse(body.starts_at), Date.parse(body.ends_at), now);
}

/**
 * Names a perk's unit for a count.
 *
 * @param unit The unit.
 * @param amount The count, which picks one or many.
 * @returns Text such as `images` or `second`.
 */
export function unitText(unit: PerkUnit, amount: number): string {
  const word = unit === 'image' ? 'image' : 'second';
  return amount === 1 ? word : `${word}s`;
}

/**
 * Words the months an annual price saves against twelve monthly payments.
 *
 * @param count The whole months saved.
 * @returns Text such as `1 month free` or `6 months free`.
 */
export function monthsFreeText(count: number): string {
  return `${String(count)} ${count === 1 ? 'month' : 'months'} free`;
}

/**
 * Writes a perk as the public page states it.
 *
 * @param perk What it is.
 * @param perk.label The model's display name.
 * @param perk.unit What its caps count.
 * @param perk.days How many days it lasts.
 * @param perk.day_cap The daily cap.
 * @param perk.period_cap The total cap.
 * @returns Text such as `Unlimited Nano Banana 3 images for 30 days. Fair use: 200 a day, 3,000 in total.`
 */
export function perkSentence(perk: { label: string; unit: PerkUnit; days: number; day_cap: number; period_cap: number }): string {
  const what = perk.unit === 'image' ? `${perk.label} images` : `${perk.label} video`;
  const unit = perk.unit === 'image' ? '' : ' seconds';
  return `Unlimited ${what} for ${String(perk.days)} ${perk.days === 1 ? 'day' : 'days'}. Fair use: ${creditCount(perk.day_cap)}${unit} a day, ${creditCount(perk.period_cap)}${unit} in total.`;
}

/** What a promotion takes off one plan: a percent off its list price, or a promotional monthly price in cents. */
export type PromotionDiscount = { percent: number } | { cents: number };

/**
 * Writes what a public card says of one plan and interval under a promotion, before it exists.
 *
 * The control plane computes the real card when the promotion runs; this is the same rule applied
 * to the version in effect at the start, so the operator sees what will be crossed out and what
 * follows. A monthly card crosses out the regular price charged once the discounted months end, the
 * monthly price of the version in effect, beside the discounted price: the list price less the
 * percent, or the price the promotion sets; an annual card crosses out the monthly price, as it does
 * without a promotion.
 *
 * @param plan The plan.
 * @param interval The interval.
 * @param discount What the promotion takes off the plan.
 * @param months The discounted months of monthly billing.
 * @param start When the promotion starts.
 * @returns The line, or `null` where the plan does not sell the interval at the start.
 */
export function promotionCard(
  plan: AdminPlan,
  interval: BillingInterval,
  discount: PromotionDiscount,
  months: number | null,
  start: number,
): string | null {
  const version = versionAt(plan, start);
  const list = version === undefined ? null : listCents(version, interval);
  if (version === undefined || list === null) {
    return null;
  }
  const discounted = 'cents' in discount ? discount.cents : Math.round(list * (1 - discount.percent / 100));
  if (interval === 'month') {
    const span = months === 1 ? 'the first month' : `${String(months ?? 0)} months`;
    return `${plan.name} monthly: ${cents(list)} crossed out (the regular price), ${cents(discounted)}/month for ${span}, then ${cents(list)}/month.`;
  }
  const perMonth = Math.round(discounted / 12);
  const saving = savingPercent(perMonth, version.monthly_cents);
  return `${plan.name} annual: ${cents(version.monthly_cents)}/month crossed out (the monthly price), ${cents(perMonth)}/month billed annually, ${cents(discounted)} the first year, then ${cents(list)}/year · save ${String(saving)}%.`;
}

/**
 * Words a promotion's money: its percent or each plan's price, what it discounts, and for whom.
 *
 * @param promotion The promotion.
 * @param plans Every plan, which names the plans a promotion prices, in their order.
 * @returns Text such as `20% off the first year of annual billing, new subscribers only`, or
 *   `Lite $20, Plus $100, Ultra $200 a month for the first 3 months of monthly billing`.
 */
export function promotionTerms(
  promotion: {
    percent_off?: number | null;
    prices?: Record<string, number> | null;
    intervals: BillingInterval[];
    months: number | null;
    new_subscribers_only: boolean;
  },
  plans: AdminPlan[],
): string {
  const parts = [
    promotion.intervals.includes('month')
      ? `the first ${promotion.months === 1 ? 'month' : `${String(promotion.months ?? 0)} months`} of monthly billing`
      : null,
    promotion.intervals.includes('year') ? 'the first year of annual billing' : null,
  ].filter((part) => part !== null);
  const prices = promotion.prices ?? null;
  const order = (id: string): number => {
    const index = plans.findIndex((plan) => plan.id === id);
    return index < 0 ? plans.length : index;
  };
  const money =
    prices === null
      ? `${String(promotion.percent_off ?? 0)}% off`
      : `${Object.keys(prices)
          .sort((a, b) => order(a) - order(b))
          .map((id) => `${plans.find((plan) => plan.id === id)?.name ?? id} ${cents(prices[id] ?? 0)}`)
          .join(', ')} a month for`;
  return `${money} ${parts.join(' and ')}${promotion.new_subscribers_only ? ', new subscribers only' : ''}`;
}
