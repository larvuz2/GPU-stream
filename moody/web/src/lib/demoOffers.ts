/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's offers: what `GET /v1/offers` would answer, made in memory, so the pricing page, the
 * Billing tab, and the credits dialog run before a control plane serves the route and on any page
 * opened with `?demo`.
 *
 * This module stands in for the control plane, so it alone in the web package works out prices: it
 * follows the control plane's quote rules (the contract's section 2.1, with the reference price the
 * regular price charged after a promotion). The demo is public, so what it shows unless a scene asks
 * for more is what the catalog sells: its plans at their monthly prices and nothing else. The scenes
 * that show an offer read an invented book instead: the three plans at a raised
 * second version (Lite $30, Plus $140, Ultra $300 a month, credits a week unchanged), each sold annually at
 * 15% off twelve monthly payments, one promotion, and one perk, every figure inside the cost floor
 * the fal cost study sets. The pages read its answer exactly as they read the server's, so nothing
 * they show is worked out by them.
 *
 * A scene (the page's `demo` parameter) chooses the state:
 * - any scene not named below: the catalog's plans and prices, with no annual price, promotion, or perk;
 * - `launch-offer`: a "Launch offer" of 20% off the first 3 months of monthly billing on
 *   every plan, for new subscribers, ending 14 days after the page opened, and the Seedream perk
 *   (unlimited Seedream 5.5 images for 30 days, 25 a day and 500 in total) on Plus and Ultra;
 * - `fixed-price`: `launch-offer` with "Launch prices" in place of the launch offer: Lite $20, Plus
 *   $100, and Ultra $200 a month for the first 3 months of monthly billing, for new subscribers;
 * - `no-promotion`: annual prices, no promotion, no perk;
 * - `promotion-ending`: the launch offer ending three minutes after the page opened, so its
 *   countdown can be watched to zero, after which the answer has no promotion;
 * - `annual-perk`: annual prices and the perk, no promotion;
 * - `subscribed`: `launch-offer` as a Plus subscriber on monthly billing sees it, which the
 *   new-subscriber promotion does not apply to;
 * - `offer-changed`: `launch-offer`, whose first answer names an older version of each plan, so the
 *   first checkout is refused as a changed offer (412);
 * - `offers-error`: no answer at all;
 * - `offline`: payments not switched on.
 * @module
 */
import raw from '../../../catalog.json';
import type {
  BillingInterval,
  OfferAccount,
  OfferExample,
  OfferPerk,
  OfferPlan,
  OfferPrice,
  OfferPromotion,
  Offers,
} from './offers';

/** A minute, in milliseconds. */
const MINUTE = 60_000;

/** An hour, in milliseconds. */
const HOUR = 60 * MINUTE;

/** A day, in milliseconds. */
const DAY = 24 * HOUR;

/** When this page opened, which every scene's times are set from, so they hold across reads. */
const OPENED = Date.now();

/** The scenes that show the invented book: raised and annual prices, and the promotion and perk each says. */
const OFFER_SCENES: ReadonlySet<string> = new Set([
  'launch-offer',
  'fixed-price',
  'no-promotion',
  'promotion-ending',
  'annual-perk',
  'subscribed',
  'offer-changed',
]);

/** The monthly price of each plan's current version in the invented book, in cents, by plan id. */
const MONTHLY_CENTS: Readonly<Record<string, number>> = { lite: 3_000, plus: 14_000, ultra: 30_000 };

/** The annual price the invented book sells each plan at, in cents, by plan id: 15% off twelve monthly payments. */
const ANNUAL_CENTS: Readonly<Record<string, number>> = { lite: 30_600, plus: 142_800, ultra: 306_000 };

/** The version a checkout buys in the demo. */
const CURRENT_VERSION = 2;

/** What one unit of each showcase model costs in credits at the demo's margin. */
const SHOWCASE: readonly (Omit<OfferExample, 'count' | 'about'> & { credits: number })[] = [
  { model: 'bytedance/seedream/v5.5/text-to-image', label: 'Seedream 5.5', kind: 'image', unit: 'image', credits: 4.2 },
  { model: 'google/nano-banana-3', label: 'Nano Banana 3', kind: 'image', unit: 'image', credits: 7.84 },
  { model: 'bytedance/seedance-2.5/image-to-video', label: 'Seedance 2.5', kind: 'video', unit: 'second', credits: 53.8 },
];

/** A promotion of the demo's book, before it is quoted on a price. */
interface DemoPromotion {
  /** Its id. */
  id: string;
  /** Its public name. */
  headline: string;
  /** Its discount, in percent, or `null` where it sets prices. */
  percent: number | null;
  /** Its promotional monthly price on each plan it covers, in cents by plan id, or `null` for a percent off. */
  prices: Readonly<Record<string, number>> | null;
  /** The intervals it covers. */
  intervals: readonly BillingInterval[];
  /** Discounted months of monthly billing, where it covers monthly billing. */
  months: number | null;
  /** Whether it is for new subscribers only. */
  newOnly: boolean;
  /** When it started, in milliseconds since the epoch. */
  starts: number;
  /** When it ends, in milliseconds since the epoch. */
  ends: number;
}

/** The caller's plan as the demo's account holds it, or `null` signed in without one. */
export interface DemoOfferAccount {
  /** The plan's id. */
  plan: string;
  /** Its interval. */
  interval: BillingInterval;
  /** Its version. */
  version: number;
}

/** What else a read of the demo's offers takes. */
export interface DemoOfferOptions {
  /** Answer as a page that read the offers before a version change: each plan's previous version. */
  stale?: boolean;
}

/**
 * The promotion a scene runs, if any is running now.
 *
 * @param scene The scene.
 * @param now The time, in milliseconds since the epoch.
 * @returns The promotion, or `null`.
 */
function promotionOf(scene: string, now: number): DemoPromotion | null {
  if (!OFFER_SCENES.has(scene) || scene === 'no-promotion' || scene === 'annual-perk') {
    return null;
  }
  const fixed = scene === 'fixed-price';
  const promotion: DemoPromotion = {
    id: '6f1c2c1e-0f7a-4c55-9e7e-2a1d1f5b7c10',
    headline: fixed ? 'Launch prices' : 'Launch offer',
    percent: fixed ? null : 20,
    prices: fixed ? { lite: 2_000, plus: 10_000, ultra: 20_000 } : null,
    intervals: ['month'],
    months: 3,
    newOnly: true,
    starts: OPENED - DAY,
    ends: scene === 'promotion-ending' ? OPENED + 3 * MINUTE : OPENED + 14 * DAY,
  };
  return now >= promotion.starts && now < promotion.ends ? promotion : null;
}

/**
 * The perk a scene offers, if its window is open.
 *
 * @param scene The scene.
 * @returns The perk, or `null`.
 */
function perkOf(scene: string): OfferPerk | null {
  if (!OFFER_SCENES.has(scene) || scene === 'no-promotion') {
    return null;
  }
  return {
    id: '0b9e5d0e-55c2-4f8e-a0b6-6a8a2a9b1e77',
    headline: 'Seedream 5.5 Unlimited',
    model: 'bytedance/seedream/v5.5/text-to-image',
    model_label: 'Seedream 5.5',
    kind: 'image',
    unit: 'image',
    plans: ['plus', 'ultra'],
    days: 30,
    day_cap: 25,
    period_cap: 500,
    starts_at: new Date(OPENED - DAY).toISOString(),
    ends_at: new Date(OPENED + 28 * DAY).toISOString(),
    new_subscribers_only: false,
  };
}

/**
 * Rounds a count down to two significant figures, as the control plane's `about` is.
 *
 * @param count The count.
 * @returns `1923` as `1900`, `271` as `270`, `88` as `88`.
 */
function aboutOf(count: number): number {
  if (count < 100) {
    return count;
  }
  const step = 10 ** (Math.floor(Math.log10(count)) - 1);
  return Math.floor(count / step) * step;
}

/** A plan of the demo's book. */
interface DemoPlan {
  /** Its id. */
  id: string;
  /** The monthly price, in cents. */
  monthly: number;
  /** The annual price, in cents, or `null` where it is not sold annually. */
  annual: number | null;
}

/**
 * Quotes one plan on one interval, by the control plane's rules.
 *
 * @param plan The plan.
 * @param interval The interval.
 * @param promotion The promotion running on it, or `null`.
 * @param eligible Whether the caller may have it: `null` anonymous.
 * @returns The price.
 */
function quote(plan: DemoPlan, interval: BillingInterval, promotion: DemoPromotion | null, eligible: boolean | null): OfferPrice {
  const list = interval === 'year' ? (plan.annual ?? plan.monthly) : plan.monthly;
  const months = interval === 'year' ? 12 : 1;
  const covers =
    promotion?.intervals.includes(interval) === true && (promotion.prices === null || plan.id in promotion.prices) ? promotion : null;
  const applied = covers !== null && eligible !== false;
  const fixed = applied ? covers.prices?.[plan.id] : undefined;
  const share = applied ? 1 - (covers.percent ?? 0) / 100 : 1;
  const display = fixed ?? Math.round((list * share) / months);
  const compare =
    interval === 'year'
      ? { cents: plan.monthly, kind: 'monthly_price' as const }
      : applied
        ? { cents: list, kind: 'regular_price' as const }
        : null;
  const offered: OfferPromotion | null =
    covers === null
      ? null
      : {
          id: covers.id,
          headline: covers.headline,
          percent_off: covers.percent,
          prices: covers.prices === null ? null : { ...covers.prices },
          applies: interval === 'year' ? 'first_year' : 'first_months',
          months: interval === 'year' ? null : covers.months,
          reference_cents: list,
          starts_at: new Date(covers.starts).toISOString(),
          ends_at: new Date(covers.ends).toISOString(),
          new_subscribers_only: covers.newOnly,
          eligible,
        };
  return {
    interval,
    list_cents: list,
    per_month_cents: Math.round(list / months),
    display_per_month_cents: display,
    compare_at: compare,
    saving_percent: compare === null ? 0 : Math.floor((100 * (compare.cents - display)) / compare.cents),
    months_free: interval === 'year' ? Math.floor((12 * plan.monthly - list) / plan.monthly) : null,
    pay_now_cents: fixed ?? Math.round(list * share),
    promotion: offered,
    then:
      !applied
        ? null
        : interval === 'year'
          ? { cents: list, interval: 'year', after: 'first_year', months: null }
          : { cents: plan.monthly, interval: 'month', after: 'months', months: covers.months },
  };
}

/**
 * When a change from the caller's price to another takes effect, by the control plane's rule.
 *
 * @param from The caller's price.
 * @param to The price changed to.
 * @returns `period_end` for a shorter interval or a cheaper or equal year, else `now`.
 */
function switchTiming(from: OfferPrice, to: OfferPrice): 'now' | 'period_end' {
  const yearly = (price: OfferPrice): number => (price.interval === 'year' ? price.list_cents : price.list_cents * 12);
  const shorter = from.interval === 'year' && to.interval === 'month';
  return shorter || yearly(to) <= yearly(from) ? 'period_end' : 'now';
}

/**
 * Answers `GET /v1/offers` for a demo scene.
 *
 * @param scene The page's `demo` parameter, or `null`.
 * @param account The signed-in caller's plan (`null` for none), or `undefined` for an anonymous
 *   page, which the `subscribed` scene answers as a Plus subscriber on monthly billing.
 * @param options What else the read takes.
 * @returns The offers.
 * @throws Error In the `offers-error` scene, as a read that got no answer.
 */
export function demoOffers(
  scene: string | null,
  account?: DemoOfferAccount | null,
  options: DemoOfferOptions = {},
): Offers {
  const name = scene ?? '';
  if (name === 'offers-error') {
    throw new Error('Could not reach the server.');
  }
  const now = Date.now();
  const caller =
    account !== undefined
      ? account
      : name === 'subscribed'
        ? { plan: 'plus', interval: 'month' as const, version: 1 }
        : undefined;
  const signedIn = caller !== undefined;
  const newSubscriber = caller === null || caller === undefined;
  const promotion = promotionOf(name, now);
  const perk = perkOf(name);
  const eligible = !signedIn ? null : promotion?.newOnly === true ? newSubscriber : true;
  const invented = OFFER_SCENES.has(name);
  const quoted = raw.plans.map((plan) => {
    const book: DemoPlan = {
      id: plan.id,
      monthly: (invented ? MONTHLY_CENTS[plan.id] : undefined) ?? Math.round(plan.usd * 100),
      annual: invented ? (ANNUAL_CENTS[plan.id] ?? null) : null,
    };
    return {
      plan,
      month: quote(book, 'month', promotion, eligible),
      year: book.annual === null ? null : quote(book, 'year', promotion, eligible),
    };
  });
  const held = caller === null || caller === undefined ? undefined : quoted.find((entry) => entry.plan.id === caller.plan);
  const heldPrice = held === undefined || caller === null || caller === undefined ? null : caller.interval === 'year' ? held.year : held.month;

  const plans: OfferPlan[] = quoted.map(({ plan, month, year }) => {
    const mark = (price: OfferPrice): OfferPrice => {
      if (!signedIn) {
        return price;
      }
      const current = caller !== null && caller.plan === plan.id && caller.interval === price.interval;
      return {
        ...price,
        current,
        switch: heldPrice === null || current ? null : switchTiming(heldPrice, price),
      };
    };
    return {
      id: plan.id,
      name: plan.name,
      blurb: plan.blurb,
      featured: plan.featured === true,
      version: options.stale === true ? CURRENT_VERSION - 1 : CURRENT_VERSION,
      credits_per_week: plan.week_credits,
      prices: { month: mark(month), year: year === null ? null : mark(year) },
      examples: SHOWCASE.map(({ credits, ...model }) => {
        const count = Math.floor(plan.week_credits / credits);
        return { ...model, count, about: aboutOf(count) };
      }),
      perks: perk?.plans.includes(plan.id) === true ? [perk.id] : [],
      ...(signedIn ? { current: caller !== null && caller.plan === plan.id } : {}),
    };
  });

  const savings = (interval: BillingInterval): number =>
    Math.max(0, ...plans.map((plan) => (interval === 'year' ? (plan.prices.year?.saving_percent ?? 0) : plan.prices.month.saving_percent)));
  const promotedSavings = plans.flatMap((plan) =>
    [plan.prices.month, plan.prices.year].flatMap((price) =>
      price !== null && price.promotion !== null ? [price.saving_percent] : [],
    ),
  );
  const offerAccount: OfferAccount | undefined = signedIn
    ? {
        plan: caller?.plan ?? null,
        interval: caller?.interval ?? null,
        version: caller?.version ?? null,
        new_subscriber: newSubscriber,
        perks: [],
      }
    : undefined;

  return {
    now: new Date(now).toISOString(),
    billing: name !== 'offline',
    currency: 'usd',
    default_interval: 'month',
    max_saving_percent: { month: savings('month'), year: savings('year') },
    banner:
      promotion === null
        ? null
        : {
            promotion: promotion.id,
            headline: promotion.headline,
            up_to_percent: Math.max(0, ...promotedSavings),
            ends_at: new Date(promotion.ends).toISOString(),
          },
    plans,
    perks: perk === null ? [] : [perk],
    terms_url: '/terms/#promotions',
    ...(offerAccount === undefined ? {} : { account: offerAccount }),
  };
}
