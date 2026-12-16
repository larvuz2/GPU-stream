/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What Moody offers now: the plans, their prices on each interval, the running promotion, and the
 * perks, as the control plane's `GET /v1/offers` answers them, and the hook every page reads them
 * through.
 *
 * The control plane computes every figure a page shows: the price charged, the crossed-out
 * reference and what it is, the saving, the months an annual price saves, what is paid today and
 * after, and when a promotion ends. Nothing here or in a component works a price, a percent, or a
 * date out of another; a page only chooses which of the answer's figures to show and words them
 * (`lib/format.ts`). The answer is `unknown` where it is parsed and reaches {@link Offers} only
 * through {@link isOffers}, so a shape the page does not know is refused rather than half shown.
 *
 * The answer carries the control plane's time (`now`). A promotion's countdown is measured against
 * that clock, offset by the difference from this device's clock at receipt (`skew`), so a device
 * whose clock is wrong still counts to the real end; the control plane enforces the end whatever a
 * page counts. When a countdown reaches zero the page reads the offers again, and the promotion is
 * gone from the new answer.
 *
 * {@link useOffers} reads the answer through the source it is given: the studio's control plane
 * (signed in, the account's fields included), or on a public page {@link publicOffersSource}: the
 * demo's offers (`demoOffers.ts`) on a page opened with `?demo`, else the public route
 * ({@link fetchOffers}, signed in when the visitor is), else the demo's offers on the development
 * server without a control plane. On a build with none of these it reads nothing, and the public
 * page keeps the plans the build wrote ({@link catalogOffers}). The module reads no build setting
 * itself, so the checks that run under Node load it as they load `lib/api.ts`.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { demoOffers } from './demoOffers';
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, recordOf, type Guard } from './narrow';

/** A plan's billing interval. */
export type BillingInterval = 'month' | 'year';

/** The intervals, in the order a toggle offers them. */
export const BILLING_INTERVALS: readonly BillingInterval[] = ['month', 'year'];

/** What `GET /v1/offers` answers. */
export interface Offers {
  /** The control plane's time when it answered, which the countdown is measured from. */
  now: string;
  /** Whether payments are switched on; the plans are listed either way. */
  billing: boolean;
  /** Always `usd`. */
  currency: 'usd';
  /** The interval the page's toggle starts on. */
  default_interval: BillingInterval;
  /** The largest saving any plan shows on each interval, in whole percent. */
  max_saving_percent: Record<BillingInterval, number>;
  /** The running promotion with the largest saving, or `null`. */
  banner: OfferBanner | null;
  /** The plans on sale, in order. */
  plans: OfferPlan[];
  /** The perks whose claim window is open. */
  perks: OfferPerk[];
  /** Where the offer terms are, a path on the site. */
  terms_url: string;
  /** The caller's account, present only with a bearer. */
  account?: OfferAccount;
}

/** The promotion banner. */
export interface OfferBanner {
  /** The promotion's id. */
  promotion: string;
  /** Its public name. */
  headline: string;
  /** The largest saving it brings, in whole percent, against the price each card crosses out. */
  up_to_percent: number;
  /** When it ends. */
  ends_at: string;
}

/** A plan as offered now. */
export interface OfferPlan {
  /** The plan's id, which checkout takes. */
  id: string;
  /** Its display name. */
  name: string;
  /** Who it suits, in a line. */
  blurb: string;
  /** Whether it is the one offered first. */
  featured: boolean;
  /** The offer version a checkout would buy. */
  version: number;
  /** The credits its allowance gives each week, the same on either interval. */
  credits_per_week: number;
  /** The price on each interval; `year` is `null` where annual billing is not sold. */
  prices: { month: OfferPrice; year: OfferPrice | null };
  /** What a week's credits make with the showcase models. */
  examples: OfferExample[];
  /** The ids of the perks this plan qualifies for. */
  perks: string[];
  /** Whether this is the caller's plan, on either interval; present only with a bearer. */
  current?: boolean;
}

/** A plan's price on one interval. */
export interface OfferPrice {
  /** The interval. */
  interval: BillingInterval;
  /** What each invoice of this interval is without promotion, in cents: the monthly or the annual price. */
  list_cents: number;
  /** `list_cents` per month, in cents. */
  per_month_cents: number;
  /** The price shown large, per month, in cents: with the promotion where one applies. */
  display_per_month_cents: number;
  /** The crossed-out price per month and what it is, or `null` for none. */
  compare_at: CompareAt | null;
  /** `display_per_month_cents` against `compare_at`, in whole percent; 0 without one. */
  saving_percent: number;
  /** Months the annual price saves against twelve monthly ones; `null` on monthly. */
  months_free: number | null;
  /** What the first invoice is before tax, in cents. */
  pay_now_cents: number;
  /** The promotion that applies, or `null`. */
  promotion: OfferPromotion | null;
  /** What it costs once the promotion's discount ends, or `null`. */
  then: OfferThen | null;
  /** Whether this is the caller's exact plan and interval; present only with a bearer. */
  current?: boolean;
  /** When a change of the caller's plan to this takes effect; `null` without a plan or for the current one. */
  switch?: 'now' | 'period_end' | null;
}

/** A crossed-out price, and which real price it is. */
export interface CompareAt {
  /** The price per month, in cents. */
  cents: number;
  /**
   * `monthly_price`: the plan's monthly-billing price, against annual billing. `regular_price`: the
   * regular price charged after a promotion's discounted months, against the promoted price.
   */
  kind: 'monthly_price' | 'regular_price';
}

/** A promotion as one price shows it. */
export interface OfferPromotion {
  /** Its id, which checkout echoes. */
  id: string;
  /** Its public name. */
  headline: string;
  /** Its discount, in percent, or `null` for a promotion that sets a price on each plan instead. */
  percent_off: number | null;
  /**
   * The promotional monthly price of each plan it covers, in cents by plan id, or `null` for a
   * percent off. Exactly one of this and `percent_off` is set. A control plane that predates fixed
   * prices leaves the field out, which means `null`.
   */
  prices?: Record<string, number> | null;
  /** Whether it discounts the first months of monthly billing or the first year of annual billing. */
  applies: 'first_months' | 'first_year';
  /** The discounted months, for `first_months`; `null` otherwise. */
  months: number | null;
  /**
   * The regular price charged after the promotion, in cents per invoice of this interval: the list
   * price of the plan's current version, which a monthly card crosses out.
   */
  reference_cents: number;
  /** When it started. */
  starts_at: string;
  /** When it ends; the countdown's target. */
  ends_at: string;
  /** Whether it is for new subscribers only. */
  new_subscribers_only: boolean;
  /** Whether the caller may have it: `null` when anonymous. */
  eligible: boolean | null;
}

/** The price after a promotion's discount ends. */
export interface OfferThen {
  /** The price of each later invoice, in cents. */
  cents: number;
  /** Its interval. */
  interval: BillingInterval;
  /** `months`: after `months` discounted months; `first_year`: from the second year. */
  after: 'months' | 'first_year';
  /** The discounted months, for `months`; `null` otherwise. */
  months: number | null;
}

/** What a week's credits make with one model, at today's prices. */
export interface OfferExample {
  /** The model's id in the cost study. */
  model: string;
  /** Its display name. */
  label: string;
  /** What it makes. */
  kind: 'image' | 'video';
  /** What `count` counts. */
  unit: 'image' | 'second';
  /** The exact number, rounded down. */
  count: number;
  /** `count` rounded down to two significant figures, the number the page shows as "about". */
  about: number;
}

/** A perk on offer. */
export interface OfferPerk {
  /** Its id. */
  id: string;
  /** Its public name, such as "Nano Banana 3 Unlimited". */
  headline: string;
  /** The model's id in the cost study. */
  model: string;
  /** The model's display name. */
  model_label: string;
  /** What the model makes. */
  kind: 'image' | 'video';
  /** The unit of the caps. */
  unit: 'image' | 'second';
  /** The plans it is for. */
  plans: string[];
  /** How many days it lasts from the first covered generation. */
  days: number;
  /** The fair-use cap a UTC day, in `unit`. */
  day_cap: number;
  /** The fair-use cap over the whole perk, in `unit`. */
  period_cap: number;
  /** When its window opened. */
  starts_at: string;
  /** When its window closes; a perk claimed before then still runs its days. */
  ends_at: string;
  /** Whether it is for new subscribers only. */
  new_subscribers_only: boolean;
}

/** One claimed perk's use, as the offers report it for the caller. */
export interface OfferAccountPerk {
  /** The perk's id. */
  id: string;
  /** When the caller's claim ends. */
  ends_at: string;
  /** Units used today (UTC). */
  used_today: number;
  /** Units used over the claim. */
  used_period: number;
}

/** The caller's account, as the offers see it. */
export interface OfferAccount {
  /** The plan's id, or `null`. */
  plan: string | null;
  /** The plan's interval, or `null`. */
  interval: BillingInterval | null;
  /** The plan's version, or `null`. */
  version: number | null;
  /** Whether a new-subscriber promotion is open to it. */
  new_subscriber: boolean;
  /** Its claimed perks' use. */
  perks: OfferAccountPerk[];
}

/** What a plan's checkout names: the offer the page showed. */
export interface PlanOrder {
  /** The plan. */
  plan: string;
  /** The interval. */
  interval: BillingInterval;
  /** The version the page showed. */
  version: number;
  /** The promotion the page showed, or `null` for none. */
  promotion: string | null;
}

/**
 * Builds a guard for one of a fixed set of strings.
 *
 * @param values The strings allowed.
 * @returns The guard.
 */
function oneOf<T extends string>(values: readonly T[]): Guard<T> {
  return (value: unknown): value is T => typeof value === 'string' && values.some((allowed) => allowed === value);
}

/**
 * Widens a guard to accept a field that is absent.
 *
 * @param guard The guard for the field when present.
 * @returns A guard for that type or `undefined`.
 */
function optional<T>(guard: Guard<T>): Guard<T | undefined> {
  return (value: unknown): value is T | undefined => value === undefined || guard(value);
}

/** Checks a value into a {@link BillingInterval}. */
export const isBillingInterval: Guard<BillingInterval> = oneOf(BILLING_INTERVALS);

/** Checks a value into a list of strings. */
const isStrings = arrayOf(isString);

/** Checks a value into a {@link CompareAt}. */
const isCompareAt: Guard<CompareAt> = (value): value is CompareAt =>
  isRecord(value) && isNumber(value.cents) && oneOf(['monthly_price', 'regular_price'] as const)(value.kind);

/**
 * Checks a promotion's money as the wire carries it: a percent off or a price per plan, exactly one
 * of them set, where a missing `prices` (a control plane that predates fixed prices) counts as `null`.
 *
 * @param value The promotion's fields.
 * @returns Whether its money is one of the two shapes.
 */
export function isPromotionMoney(value: Record<string, unknown>): boolean {
  const prices = value.prices ?? null;
  return (
    nullable(isNumber)(value.percent_off) &&
    nullable(recordOf(isNumber))(prices) &&
    (value.percent_off === null) !== (prices === null)
  );
}

/** Checks a value into an {@link OfferPromotion}. */
const isOfferPromotion: Guard<OfferPromotion> = (value): value is OfferPromotion =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.headline) &&
  isPromotionMoney(value) &&
  oneOf(['first_months', 'first_year'] as const)(value.applies) &&
  nullable(isNumber)(value.months) &&
  isNumber(value.reference_cents) &&
  isString(value.starts_at) &&
  isString(value.ends_at) &&
  isBoolean(value.new_subscribers_only) &&
  nullable(isBoolean)(value.eligible);

/** Checks a value into an {@link OfferThen}. */
const isOfferThen: Guard<OfferThen> = (value): value is OfferThen =>
  isRecord(value) &&
  isNumber(value.cents) &&
  isBillingInterval(value.interval) &&
  oneOf(['months', 'first_year'] as const)(value.after) &&
  nullable(isNumber)(value.months);

/** Checks a value into an {@link OfferPrice}. */
export const isOfferPrice: Guard<OfferPrice> = (value): value is OfferPrice =>
  isRecord(value) &&
  isBillingInterval(value.interval) &&
  isNumber(value.list_cents) &&
  isNumber(value.per_month_cents) &&
  isNumber(value.display_per_month_cents) &&
  nullable(isCompareAt)(value.compare_at) &&
  isNumber(value.saving_percent) &&
  nullable(isNumber)(value.months_free) &&
  isNumber(value.pay_now_cents) &&
  nullable(isOfferPromotion)(value.promotion) &&
  nullable(isOfferThen)(value.then) &&
  optional(isBoolean)(value.current) &&
  optional(nullable(oneOf(['now', 'period_end'] as const)))(value.switch);

/** Checks a value into an {@link OfferExample}. */
const isOfferExample: Guard<OfferExample> = (value): value is OfferExample =>
  isRecord(value) &&
  isString(value.model) &&
  isString(value.label) &&
  oneOf(['image', 'video'] as const)(value.kind) &&
  oneOf(['image', 'second'] as const)(value.unit) &&
  isNumber(value.count) &&
  isNumber(value.about);

/** Checks a value into an {@link OfferPlan}. */
const isOfferPlan: Guard<OfferPlan> = (value): value is OfferPlan =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.blurb) &&
  isBoolean(value.featured) &&
  isNumber(value.version) &&
  isNumber(value.credits_per_week) &&
  isRecord(value.prices) &&
  isOfferPrice(value.prices.month) &&
  value.prices.month.interval === 'month' &&
  nullable(isOfferPrice)(value.prices.year) &&
  (value.prices.year === null || value.prices.year.interval === 'year') &&
  arrayOf(isOfferExample)(value.examples) &&
  isStrings(value.perks) &&
  optional(isBoolean)(value.current);

/** Checks a value into an {@link OfferPerk}. */
const isOfferPerk: Guard<OfferPerk> = (value): value is OfferPerk =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.headline) &&
  isString(value.model) &&
  isString(value.model_label) &&
  oneOf(['image', 'video'] as const)(value.kind) &&
  oneOf(['image', 'second'] as const)(value.unit) &&
  isStrings(value.plans) &&
  isNumber(value.days) &&
  isNumber(value.day_cap) &&
  isNumber(value.period_cap) &&
  isString(value.starts_at) &&
  isString(value.ends_at) &&
  isBoolean(value.new_subscribers_only);

/** Checks a value into an {@link OfferBanner}. */
const isOfferBanner: Guard<OfferBanner> = (value): value is OfferBanner =>
  isRecord(value) &&
  isString(value.promotion) &&
  isString(value.headline) &&
  isNumber(value.up_to_percent) &&
  isString(value.ends_at);

/** Checks a value into an {@link OfferAccountPerk}. */
const isOfferAccountPerk: Guard<OfferAccountPerk> = (value): value is OfferAccountPerk =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.ends_at) &&
  isNumber(value.used_today) &&
  isNumber(value.used_period);

/** Checks a value into an {@link OfferAccount}. */
const isOfferAccount: Guard<OfferAccount> = (value): value is OfferAccount =>
  isRecord(value) &&
  nullable(isString)(value.plan) &&
  nullable(isBillingInterval)(value.interval) &&
  nullable(isNumber)(value.version) &&
  isBoolean(value.new_subscriber) &&
  arrayOf(isOfferAccountPerk)(value.perks);

/**
 * Checks a value into {@link Offers}: the whole answer, every plan, price, promotion, and perk.
 *
 * @param value The parsed body.
 * @returns Whether it is the answer's shape.
 */
export function isOffers(value: unknown): value is Offers {
  return (
    isRecord(value) &&
    isString(value.now) &&
    !Number.isNaN(Date.parse(value.now)) &&
    isBoolean(value.billing) &&
    value.currency === 'usd' &&
    isBillingInterval(value.default_interval) &&
    isRecord(value.max_saving_percent) &&
    isNumber(value.max_saving_percent.month) &&
    isNumber(value.max_saving_percent.year) &&
    nullable(isOfferBanner)(value.banner) &&
    arrayOf(isOfferPlan)(value.plans) &&
    arrayOf(isOfferPerk)(value.perks) &&
    isString(value.terms_url) &&
    optional(isOfferAccount)(value.account)
  );
}

/** A failure to read the offers. */
export class OffersError extends Error {
  /** The HTTP status, or 0 where no answer arrived. */
  readonly status: number;

  /**
   * @param status The HTTP status, or 0.
   * @param message What went wrong, in a sentence.
   */
  constructor(status: number, message: string) {
    super(message);
    this.name = 'OffersError';
    this.status = status;
  }
}

/** How long reading the offers may take before the page gives up, in milliseconds. */
const OFFERS_TIMEOUT_MS = 15_000;

/**
 * Reads the offers from the control plane's public route, for a page with no studio client: the
 * public pricing page.
 *
 * @param baseUrl The control plane's base URL, with no trailing slash.
 * @param token The visitor's access token where signed in, which adds the account's fields; `null`
 *   reads the anonymous answer.
 * @returns The offers.
 * @throws OffersError Where no answer arrived, the answer is a refusal, or it is not the offers' shape.
 */
export async function fetchOffers(baseUrl: string, token: string | null = null): Promise<Offers> {
  let response: Response;
  try {
    response = await fetch(`${baseUrl}/v1/offers`, {
      headers: { Accept: 'application/json', ...(token === null ? {} : { Authorization: `Bearer ${token}` }) },
      signal: AbortSignal.timeout(OFFERS_TIMEOUT_MS),
    });
  } catch {
    throw new OffersError(0, 'Could not reach the server.');
  }
  if (!response.ok) {
    throw new OffersError(response.status, `The prices could not be read (status ${response.status}).`);
  }
  const body: unknown = await response.json().catch(() => null);
  if (!isOffers(body)) {
    throw new OffersError(502, 'The server sent prices this page does not understand.');
  }
  return body;
}

/**
 * The offers a build writes into the public page before any script runs: each plan at its monthly
 * list price, with no promotion, no annual price, and no perk, which is true at any moment and
 * complete without JavaScript.
 *
 * Nothing is worked out: the plans are the build's (`catalog.plans`, from the build's snapshot of
 * the offers where it had one), each price is its list price, and the answer says payments are on
 * and has no banner, so the page renders the same cards it hydrates into.
 *
 * @param plans The build's plans: id, name, blurb, featured, monthly price in dollars, credits a week.
 * @param now The time to stamp the answer with, an ISO 8601 timestamp.
 * @returns The offers.
 */
export function catalogOffers(
  plans: readonly { id: string; name: string; blurb: string; featured?: boolean; usd: number; week_credits: number }[],
  now: string,
): Offers {
  return {
    now,
    billing: true,
    currency: 'usd',
    default_interval: 'month',
    max_saving_percent: { month: 0, year: 0 },
    banner: null,
    plans: plans.map((plan) => {
      const cents = Math.round(plan.usd * 100);
      return {
        id: plan.id,
        name: plan.name,
        blurb: plan.blurb,
        featured: plan.featured === true,
        version: 0,
        credits_per_week: plan.week_credits,
        prices: {
          month: {
            interval: 'month',
            list_cents: cents,
            per_month_cents: cents,
            display_per_month_cents: cents,
            compare_at: null,
            saving_percent: 0,
            months_free: null,
            pay_now_cents: cents,
            promotion: null,
            then: null,
          },
          year: null,
        },
        examples: [],
        perks: [],
      };
    }),
    perks: [],
    terms_url: '/terms/#promotions',
  };
}

/**
 * The order a checkout of a plan's price names: the plan, the interval, the version shown, and the
 * promotion shown, `null` where the price showed none, which includes a promotion the account is
 * not eligible for (its price was shown without it).
 *
 * @param plan The plan.
 * @param price The price on the interval chosen.
 * @returns The order.
 */
export function orderOf(plan: OfferPlan, price: OfferPrice): PlanOrder {
  const promotion = price.promotion !== null && price.promotion.eligible !== false ? price.promotion.id : null;
  return { plan: plan.id, interval: price.interval, version: plan.version, promotion };
}

/**
 * Whether a price is discounted by a promotion for the caller.
 *
 * @param price The price.
 * @returns `true` where it carries a promotion the caller is not refused.
 */
export function promoted(price: OfferPrice): boolean {
  return price.promotion !== null && price.promotion.eligible !== false;
}

/**
 * The price a plan shows on an interval: that interval's, or the monthly one where the plan is not
 * sold annually.
 *
 * @param plan The plan.
 * @param interval The interval chosen.
 * @returns The price.
 */
export function priceOn(plan: OfferPlan, interval: BillingInterval): OfferPrice {
  return interval === 'year' ? (plan.prices.year ?? plan.prices.month) : plan.prices.month;
}

/**
 * Whether any plan is sold annually, which is when a page offers the interval toggle.
 *
 * @param offers The offers.
 * @returns `true` where some plan has a yearly price.
 */
export function sellsAnnually(offers: Offers): boolean {
  return offers.plans.some((plan) => plan.prices.year !== null);
}

/**
 * Finds a perk the offers list by its id.
 *
 * @param offers The offers.
 * @param id The perk's id.
 * @returns The perk, or `undefined` where the answer does not list it.
 */
export function perkOf(offers: Offers, id: string): OfferPerk | undefined {
  return offers.perks.find((perk) => perk.id === id);
}

/** The query parameter that names the plan a visitor picked on the public page. */
const PLAN_PARAMETER = 'plan';

/** The query parameter that names the interval a visitor picked with that plan. */
const INTERVAL_PARAMETER = 'interval';

/** A plan and interval a visitor picked on the public page, which the studio offers once they are in. */
export interface PlanChoice {
  /** The plan's id. */
  plan: string;
  /** The interval shown when it was picked. */
  interval: BillingInterval;
}

/**
 * Adds a plan choice to an address, as the public page's buttons and the sign-up's return carry it.
 *
 * The choice travels in the query of every hop (the landing page with its sign-up dialog, the
 * address a provider or an email link returns to, and the studio), so a visitor who signs up from
 * a plan's button lands in the studio with that plan's checkout offered. It is only a choice: the
 * studio shows the plans as the control plane offers them then, and the checkout names the offer
 * shown there.
 *
 * @param address The address, absolute or a path with or without a query.
 * @param choice The choice, or `null` to leave the address as it is.
 * @returns The address with the choice in its query.
 */
export function withPlanChoice(address: string, choice: PlanChoice | null): string {
  if (choice === null) {
    return address;
  }
  const [beforeHash, hash = ''] = address.split('#', 2);
  const [path = '', query = ''] = (beforeHash ?? '').split('?', 2);
  const parameters = new URLSearchParams(query);
  parameters.set(PLAN_PARAMETER, choice.plan);
  parameters.set(INTERVAL_PARAMETER, choice.interval);
  return `${path}?${parameters.toString()}${hash === '' ? '' : `#${hash}`}`;
}

/**
 * Reads the plan choice an address's query carries.
 *
 * @param search The query, with or without its leading `?`.
 * @returns The choice, or `null` where it names no plan or an interval that is not one.
 */
export function planChoiceIn(search: string): PlanChoice | null {
  const parameters = new URLSearchParams(search);
  const plan = parameters.get(PLAN_PARAMETER);
  const interval = parameters.get(INTERVAL_PARAMETER) ?? 'month';
  return plan === null || plan === '' || !isBillingInterval(interval) ? null : { plan, interval };
}

/**
 * Drops a plan choice from an address's query.
 *
 * @param address The address.
 * @returns The address without the choice.
 */
export function withoutPlanChoice(address: URL): URL {
  const next = new URL(address);
  next.searchParams.delete(PLAN_PARAMETER);
  next.searchParams.delete(INTERVAL_PARAMETER);
  return next;
}

/** Reads the offers once: what {@link useOffers} is given to read them with. */
export type OffersSource = () => Promise<Offers>;

/** What {@link useOffers} gives a page. */
export interface OffersState {
  /** The offers, or `null` until the first answer. */
  offers: Offers | null;
  /** Why the last read failed, or `null`. */
  error: unknown;
  /** Whether a read is on its way. */
  loading: boolean;
  /** The control plane's time now, in milliseconds since the epoch: this device's clock plus the skew at receipt. */
  serverNow: () => number;
  /** Reads the offers again. */
  refresh: () => void;
}

/** The query parameter that opens a page as the demo, as the studio and the admin page read it. */
const DEMO_PARAMETER = 'demo';

/**
 * The demo scene the page's address asks for.
 *
 * @returns The scene (the empty string for `?demo` alone), or `null` where the page is not a demo.
 */
export function demoScene(): string | null {
  if (typeof window === 'undefined') {
    return null;
  }
  return new URLSearchParams(window.location.search).get(DEMO_PARAMETER);
}

/**
 * Chooses where a page with no studio client reads the offers from: the demo's offers on a page
 * opened with `?demo`, else the control plane's public route, else the demo's offers on the
 * development server.
 *
 * @param baseUrl The control plane's base URL (`lib/env.ts`), or `null` on a build without one.
 * @param development Whether this is the development server, where a build without a control plane
 *   shows the demo's offers.
 * @param token Reads the visitor's access token, or `null` signed out; a token that cannot be read
 *   reads the anonymous answer.
 * @returns The source, or `null` on a build with nowhere to read them, which keeps the build's plans.
 */
export function publicOffersSource(
  baseUrl: string | null,
  development: boolean,
  token: () => Promise<string | null>,
): OffersSource | null {
  const scene = demoScene();
  if (scene !== null) {
    return () => Promise.resolve().then(() => demoOffers(scene));
  }
  if (baseUrl !== null) {
    return async () => fetchOffers(baseUrl, await token().catch(() => null));
  }
  return development ? () => Promise.resolve().then(() => demoOffers(null)) : null;
}

/**
 * Reads the offers for a page and keeps them current.
 *
 * The first render has nothing (so a prerendered page hydrates the markup it was written with), and
 * the read starts once the page is mounted. Each answer stamps the skew between the control plane's
 * clock and this device's, which {@link OffersState.serverNow} applies. A failed read keeps the
 * last answer and says why; {@link OffersState.refresh} reads again, which is also what a countdown
 * calls at zero and what a checkout refused with 412 calls.
 *
 * @param source How the page reads them: the studio's control plane (`ControlPlane.offers`), or
 *   {@link publicOffersSource} on a public page; `null` reads nothing. It is read again whenever it
 *   changes, so a caller keeps it stable (`useMemo`).
 * @returns The offers and their state.
 */
export function useOffers(source: OffersSource | null): OffersState {
  const [offers, setOffers] = useState<Offers | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [reads, setReads] = useState(0);
  const request = useMemo(() => ({ source, reads }), [source, reads]);
  const [answered, setAnswered] = useState<object | null>(null);
  const skew = useRef(0);

  useEffect(() => {
    const read = request.source;
    if (read === null) {
      return;
    }
    let live = true;
    read().then(
      (answer) => {
        if (!live) {
          return;
        }
        skew.current = Date.parse(answer.now) - Date.now();
        setOffers(answer);
        setError(null);
        setAnswered(request);
      },
      (failure: unknown) => {
        if (!live) {
          return;
        }
        setError(failure);
        setAnswered(request);
      },
    );
    return () => {
      live = false;
    };
  }, [request]);

  const serverNow = useCallback(() => Date.now() + skew.current, []);
  const refresh = useCallback(() => {
    setReads((count) => count + 1);
  }, []);
  const loading = source !== null && answered !== request;

  return { offers, error, loading, serverNow, refresh };
}
