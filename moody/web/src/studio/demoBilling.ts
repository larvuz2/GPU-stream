/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's money: its balance, its plan, its own Claude key, and a checkout that pays at once.
 *
 * The demo has no payment provider, so a checkout here "pays" locally: it records what was bought
 * and sends the browser straight back through the same return the real one uses
 * (`/app/?demo&billing=plan&session_id=...`), where the studio settles it with `syncBilling` and
 * celebrates. The page reloads on the way, as it does coming back from a real checkout, so this
 * state is kept in the tab's session storage, one entry per scene, and survives the trip. A
 * change of plan and the page that manages a plan come back the same way. Storage that is refused
 * keeps the state in memory, and a checkout then comes back to a fresh demo, which only loses the
 * count.
 *
 * Every operation reads the state afresh from that storage before it acts, as the control plane
 * reads its database, so what changes it from outside the page (a test standing in for another
 * tab or the payment provider) is what the page's next request finds.
 *
 * The rules are the control plane's: a plan for an account that has one, or a top-up for one
 * without, is refused with 409 in its words; a plan's checkout names the offer the page showed, and
 * one whose version or promotion is no longer the demo's offer (`lib/demoOffers.ts`) is refused with
 * 412; a plan's credits a month are granted when it is paid, on either interval, an upgrade's share
 * of the new plan's credits when it changes now, and a switch the offers time for the period's end
 * is scheduled rather than made; a top-up's credits are granted when it is paid. The
 * balance starts small and with no plan (`plans` path), at nothing in the `broke` scene, at the
 * free credits of a new account in the `guest` scenes, and on a
 * plan with a full balance in `subscribed`. In the `slow` scene a payment's credits are held back
 * for {@link SLOW_PAYMENT_MS} after the checkout, as when the payment provider is slow to confirm
 * it, so the return finds the payment not yet on the account and has to settle it again. Machine
 * rates are the catalog's costs under its default compute margin, rounded to whole credits an
 * hour, as the control plane prices them.
 * @module
 */
import { ApiError, type AccountPerk, type AccountPlan, type CheckoutOrder, type OwnKey, type PlanChangeAnswer } from '../lib/api';
import { catalog } from '../lib/catalog';
import { demoOffers, type DemoOfferAccount } from '../lib/demoOffers';
import { isNumber, isRecord, isString } from '../lib/narrow';
import { isBillingInterval, orderOf, priceOn, type BillingInterval, type Offers } from '../lib/offers';
import { OFFER_CHANGED } from './messages';

/** What the demo's account holds. */
interface DemoMoney {
  /** The balance, to a thousandth of a credit. */
  credits: number;
  /** The plan, or `null`. */
  plan: AccountPlan | null;
  /** The ending of the Claude key the person gave, or `null`. */
  key: string | null;
  /** What was bought and is waiting to be settled, or `null`. */
  pending: { plan: string; interval: BillingInterval } | { pack: string } | null;
  /** When what was bought can be settled, in milliseconds since the epoch; absent for at once. */
  due?: number;
  /** How many checkouts have been made, which names the next one. */
  checkouts: number;
}

/** How long the `slow` scene holds a payment's credits back, in milliseconds. */
const SLOW_PAYMENT_MS = 4000;

/** A month, in milliseconds, as a plan's renewal is set. */
const MONTH_MS = 30 * 24 * 60 * 60 * 1000;

/** A year, in milliseconds, as an annual plan's renewal is set. */
const YEAR_MS = 365 * 24 * 60 * 60 * 1000;

/** The compute margin the demo prices machines at, in percent: the catalog's default. */
const COMPUTE_PERCENT = catalog.margins.find((margin) => margin.id === 'compute')?.percent ?? 0;

/**
 * What each machine costs an hour in the demo, as the control plane's health reports it.
 *
 * @returns Whole credits an hour, by tier identifier.
 */
export function demoRates(): Record<string, number> {
  return Object.fromEntries(
    catalog.tiers.map((tier) => [
      tier.id,
      Math.round((tier.cost_usd_hour * (1 + COMPUTE_PERCENT / 100)) / catalog.credit_usd),
    ]),
  );
}

/** The agent margin the demo charges a turn at, in percent: the catalog's default. */
const AGENT_PERCENT = catalog.margins.find((margin) => margin.id === 'agent')?.percent ?? 0;

/**
 * What a turn's model work is charged in the demo.
 *
 * @param costUsd What the model's work cost, in US dollars.
 * @returns The credits, as a `usage` event reports them.
 */
export function demoTurnCredits(costUsd: number): number {
  return (costUsd * (1 + AGENT_PERCENT / 100)) / catalog.credit_usd;
}

/**
 * What a machine costs an hour in the demo.
 *
 * @param tier The tier's identifier.
 * @returns Whole credits an hour, or zero for a tier the catalog does not list.
 */
export function demoRate(tier: string): number {
  return demoRates()[tier] ?? 0;
}

/**
 * Checks a value read back from storage into the demo's money.
 *
 * @param value What was stored.
 * @returns Whether it is the shape kept.
 */
function isDemoMoney(value: unknown): value is DemoMoney {
  return (
    isRecord(value) &&
    isNumber(value.credits) &&
    isNumber(value.checkouts) &&
    (value.key === null || isString(value.key)) &&
    (value.due === undefined || isNumber(value.due)) &&
    (value.plan === null || (isRecord(value.plan) && isString(value.plan.id))) &&
    (value.pending === null ||
      (isRecord(value.pending) &&
        ((isString(value.pending.plan) && isBillingInterval(value.pending.interval)) || isString(value.pending.pack))))
  );
}

/**
 * The money a scene starts with.
 *
 * @param scene The demo's scene.
 * @returns The state.
 */
function startingMoney(scene: string | null): DemoMoney {
  if (scene === 'subscribed') {
    return {
      credits: 7843.25,
      plan: {
        id: 'plus',
        status: 'active',
        renews_at: new Date(Date.now() + 18 * 24 * 3600 * 1000).toISOString(),
        ends: false,
        interval: 'month',
        version: 1,
        credits_per_month: 10_500,
        next_credits_at: null,
        change: null,
      },
      key: null,
      pending: null,
      checkouts: 0,
    };
  }
  // A visitor who has just signed up has the free credits every new account starts with.
  const fresh = scene === 'guest' || scene === 'guest-refused';
  return {
    credits: scene === 'broke' ? 0 : fresh ? catalog.signup_credits : 46.731,
    plan: null,
    key: null,
    pending: null,
    checkouts: 0,
  };
}

/** The demo's account money and what changes it. */
export interface DemoBilling {
  /** The balance. */
  credits: () => number;
  /** The plan, or `null`. */
  plan: () => AccountPlan | null;
  /** The person's own key, as the control plane admits to it, or `null`. */
  ownKey: () => OwnKey | null;
  /** The offers as the account sees them now. */
  offers: (options?: { stale?: boolean }) => Offers;
  /** The perks the account has claimed or its plan qualifies for. */
  perks: () => AccountPerk[];
  /** Opens a checkout and returns the address it comes back to, paid. */
  checkout: (order: CheckoutOrder) => string;
  /** Changes the plan, or schedules the change for the period's end, and returns the address it comes back to. */
  change: (plan: string, interval: BillingInterval) => PlanChangeAnswer;
  /** Returns the address the page that manages the plan comes back to. */
  portal: () => string;
  /** Settles what was bought. */
  sync: () => void;
  /** Keeps a key, as checked by Anthropic. */
  setKey: (key: string) => OwnKey;
  /** Forgets the key. */
  removeKey: () => void;
}

/**
 * Makes the demo's money for a scene, from what this tab kept of it.
 *
 * @param scene The demo's scene.
 * @returns The money and its operations.
 */
export function demoBilling(scene: string | null): DemoBilling {
  const storageKey = `moody.demo-billing.${scene === null || scene === '' ? 'film' : scene}`;
  let money = startingMoney(scene);

  /**
   * Reads the state this tab keeps, where it is readable, over what this page last had.
   *
   * @returns The state now.
   */
  function load(): DemoMoney {
    try {
      const kept: unknown = JSON.parse(window.sessionStorage.getItem(storageKey) ?? 'null');
      if (isDemoMoney(kept)) {
        money = kept;
      }
    } catch {
      // Unreadable or refused storage keeps what this page last had.
    }
    return money;
  }

  /** Keeps the state for the page the browser comes back to. */
  function keep(): void {
    try {
      window.sessionStorage.setItem(storageKey, JSON.stringify(money));
    } catch {
      // Refused storage keeps the state for this page alone.
    }
  }

  /**
   * The address a payment page comes back to.
   *
   * @param parameters The return's own parameters.
   * @returns The studio's address in this scene, with them.
   */
  function back(parameters: Record<string, string>): string {
    const address = new URL('/app/', window.location.origin);
    address.search = new URLSearchParams({ demo: scene ?? '', ...parameters }).toString().replace(/^demo=&/, 'demo&');
    return address.toString();
  }

  /** A month from now, as a plan's renewal. */
  const nextMonth = (): string => new Date(Date.now() + MONTH_MS).toISOString();

  /**
   * The account's plan as the offers read it.
   *
   * @returns The plan, its interval, and its version, or `null` without a plan.
   */
  function heldOffer(): DemoOfferAccount | null {
    const { plan } = load();
    return plan === null ? null : { plan: plan.id, interval: plan.interval ?? 'month', version: plan.version ?? 1 };
  }

  /**
   * The offers as the account sees them now.
   *
   * @param options Whether to answer as a page that read them before a version change.
   * @returns The offers.
   */
  function offersNow(options: { stale?: boolean } = {}): Offers {
    return demoOffers(scene, heldOffer(), options);
  }

  return {
    credits: () => load().credits,
    plan: () => load().plan,
    ownKey: () => {
      const { key } = load();
      return key === null ? null : { hint: key };
    },
    offers: (options) => offersNow(options),
    perks: () => {
      const { plan } = load();
      if (plan === null) {
        return [];
      }
      return offersNow()
        .perks.filter((perk) => perk.plans.includes(plan.id))
        .map((perk) => {
          const claimed = scene === 'subscribed';
          return {
            id: perk.id,
            headline: perk.headline,
            model_label: perk.model_label,
            unit: perk.unit,
            claimed,
            ends_at: claimed ? new Date(Date.now() + 19 * 24 * 3600 * 1000).toISOString() : perk.ends_at,
            used_today: claimed ? 12 : 0,
            day_cap: perk.day_cap,
            used_period: claimed ? 340 : 0,
            period_cap: perk.period_cap,
          };
        });
    },
    checkout: (order) => {
      load();
      if ('plan' in order) {
        const offers = offersNow();
        const plan = offers.plans.find((offered) => offered.id === order.plan);
        if (plan === undefined) {
          throw new ApiError(400, 'Unknown plan.');
        }
        if (order.interval === 'year' && plan.prices.year === null) {
          throw new ApiError(400, 'That plan is not sold annually.');
        }
        if (money.plan !== null) {
          throw new ApiError(409, 'You already have a plan. Change it from Billing.');
        }
        const offered = orderOf(plan, priceOn(plan, order.interval));
        if (order.version !== offered.version || order.promotion !== offered.promotion) {
          throw new ApiError(OFFER_CHANGED, 'This offer changed. Look at the plans again.');
        }
      } else if (money.plan?.status !== 'active' && money.plan?.status !== 'trialing') {
        throw new ApiError(409, 'Choose a plan first. Top-ups come with a plan.');
      }
      money.checkouts += 1;
      money.pending = order;
      money.due = scene === 'slow' ? Date.now() + SLOW_PAYMENT_MS : undefined;
      keep();
      return back({ billing: 'plan' in order ? 'plan' : 'topup', session_id: `cs_demo_${String(money.checkouts)}` });
    },
    change: (id, interval) => {
      load();
      const held = money.plan;
      if (held === null) {
        throw new ApiError(409, 'Choose a plan first.');
      }
      if ((held.change ?? null) !== null) {
        return { url: back({ settings: 'billing' }), scheduled: true };
      }
      const offers = offersNow();
      const next = offers.plans.find((plan) => plan.id === id);
      const from = offers.plans.find((plan) => plan.id === held.id);
      if (next === undefined || (interval === 'year' && next.prices.year === null)) {
        throw new ApiError(400, 'Unknown plan.');
      }
      const target = priceOn(next, interval);
      if (target.current === true || from === undefined) {
        throw new ApiError(400, 'That is already your plan.');
      }
      if (target.switch === 'period_end') {
        money.plan = { ...held, change: { plan: id, interval, at: held.renews_at ?? nextMonth() } };
        keep();
        return { url: back({ billing: 'changed' }), scheduled: false };
      }
      // A change made now pays the difference, which grants the same share of the new plan's credits.
      const was = priceOn(from, held.interval ?? 'month');
      const yearly = (cents: number, of: BillingInterval): number => (of === 'year' ? cents : cents * 12);
      const before = yearly(was.list_cents, was.interval);
      const after = yearly(target.list_cents, target.interval);
      if (after > before) {
        money.credits += Math.round((next.credits_per_month * (after - before)) / after);
      }
      money.plan = {
        ...held,
        id,
        interval,
        version: next.version,
        credits_per_month: next.credits_per_month,
        renews_at: new Date(Date.now() + (interval === 'year' ? YEAR_MS : MONTH_MS)).toISOString(),
        next_credits_at: interval === 'year' ? nextMonth() : null,
      };
      keep();
      return { url: back({ billing: 'changed' }), scheduled: false };
    },
    portal: () => back({ settings: 'billing' }),
    sync: () => {
      const order = load().pending;
      if (order === null || (money.due ?? 0) > Date.now()) {
        return;
      }
      if ('plan' in order) {
        const plan = offersNow().plans.find((offered) => offered.id === order.plan);
        const annual = order.interval === 'year';
        money.credits += plan?.credits_per_month ?? 0;
        money.plan = {
          id: order.plan,
          status: 'active',
          renews_at: new Date(Date.now() + (annual ? YEAR_MS : MONTH_MS)).toISOString(),
          ends: false,
          interval: order.interval,
          version: plan?.version ?? 1,
          credits_per_month: plan?.credits_per_month ?? 0,
          next_credits_at: annual ? nextMonth() : null,
          change: null,
        };
      } else {
        money.credits += catalog.credit_packs.find((pack) => pack.id === order.pack)?.credits ?? 0;
      }
      money.pending = null;
      money.due = undefined;
      keep();
    },
    setKey: (key) => {
      load();
      const trimmed = key.trim();
      if (!trimmed.startsWith('sk-ant-') || trimmed.length < 24) {
        throw new ApiError(400, 'Anthropic did not accept that key.');
      }
      money.key = trimmed.slice(-4);
      keep();
      return { hint: money.key };
    },
    removeKey: () => {
      load();
      money.key = null;
      keep();
    },
  };
}
