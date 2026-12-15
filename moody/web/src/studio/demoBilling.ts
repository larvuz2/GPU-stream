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
 * without, is refused with 409 in its words; a plan adds nothing to the balance, which holds the
 * extra credits alone, since it gives a weekly allowance instead (`demoUsage.ts`); a top-up's
 * credits are added when it is paid. The
 * balance starts small and with no plan (`plans` path), at nothing in the `broke` scene, at the
 * free credits of a new account in the `guest` scenes, and on a
 * plan with a full balance in `subscribed`, and as its state picks in `usage` (`demoUsage.ts`). In the `slow` scene a payment's credits are held back
 * for {@link SLOW_PAYMENT_MS} after the checkout, as when the payment provider is slow to confirm
 * it, so the return finds the payment not yet on the account and has to settle it again. Machine
 * rates are the catalog's costs under its default compute margin, rounded to whole credits an
 * hour, as the control plane prices them.
 * @module
 */
import { ApiError, type AccountPlan, type CheckoutOrder, type OwnKey } from '../lib/api';
import { catalog, findPlan } from '../lib/catalog';
import { isNumber, isRecord, isString } from '../lib/narrow';
import { USAGE_SCENE, usageStart, usageState } from './demoUsage';

/** What the demo's account holds. */
interface DemoMoney {
  /** The balance, to a thousandth of a credit. */
  credits: number;
  /** The plan, or `null`. */
  plan: AccountPlan | null;
  /** The ending of the Claude key the person gave, or `null`. */
  key: string | null;
  /** What was bought and is waiting to be settled, or `null`. */
  pending: { plan: string } | { pack: string } | null;
  /** When what was bought can be settled, in milliseconds since the epoch; absent for at once. */
  due?: number;
  /** How many checkouts have been made, which names the next one. */
  checkouts: number;
}

/** How long the `slow` scene holds a payment's credits back, in milliseconds. */
const SLOW_PAYMENT_MS = 4000;

/** A month, in milliseconds, as a plan's renewal is set. */
const MONTH_MS = 30 * 24 * 60 * 60 * 1000;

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
    (value.pending === null || (isRecord(value.pending) && (isString(value.pending.plan) || isString(value.pending.pack))))
  );
}

/**
 * The money a scene starts with.
 *
 * @param scene The demo's scene.
 * @returns The state.
 */
function startingMoney(scene: string | null): DemoMoney {
  if (scene === USAGE_SCENE) {
    const { credits, plan } = usageStart(usageState(), Date.now());
    return { credits, plan, key: null, pending: null, checkouts: 0 };
  }
  if (scene === 'subscribed') {
    return {
      credits: 7843.25,
      plan: { id: 'plus', status: 'active', renews_at: new Date(Date.now() + 18 * 24 * 3600 * 1000).toISOString(), ends: false },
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
  /** Opens a checkout and returns the address it comes back to, paid. */
  checkout: (order: CheckoutOrder) => string;
  /** Changes the plan and returns the address it comes back to. */
  change: (plan: string) => string;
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
  // Each state of the `usage` scene keeps its own money, so a tab that moves between them starts each afresh.
  const kept = scene === USAGE_SCENE ? `${scene}-${usageState()}` : scene;
  const storageKey = `moody.demo-billing.${kept === null || kept === '' ? 'film' : kept}`;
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

  return {
    credits: () => load().credits,
    plan: () => load().plan,
    ownKey: () => {
      const { key } = load();
      return key === null ? null : { hint: key };
    },
    checkout: (order) => {
      load();
      if ('plan' in order) {
        if (findPlan(order.plan) === undefined) {
          throw new ApiError(400, `There is no plan ${order.plan}.`);
        }
        if (money.plan !== null) {
          throw new ApiError(409, 'You already have a plan. Change it from Billing.');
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
    change: (id) => {
      load();
      const next = findPlan(id);
      const current = money.plan === null ? undefined : findPlan(money.plan.id);
      if (money.plan === null || current === undefined) {
        throw new ApiError(409, 'Choose a plan first.');
      }
      if (next === undefined || next.id === current.id) {
        throw new ApiError(400, 'That is already your plan.');
      }
      money.plan = { ...money.plan, id: next.id };
      keep();
      return back({ billing: 'changed' });
    },
    portal: () => back({ settings: 'billing' }),
    sync: () => {
      const order = load().pending;
      if (order === null || (money.due ?? 0) > Date.now()) {
        return;
      }
      if ('plan' in order) {
        money.plan = { id: order.plan, status: 'active', renews_at: nextMonth(), ends: false };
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
