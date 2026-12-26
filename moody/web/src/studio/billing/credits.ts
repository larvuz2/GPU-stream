/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The way on when credits run low, as every part of the studio offers it.
 *
 * Only one thing is ever offered, and it follows from the account: with no plan it is a plan
 * ("Choose a plan"), and with one that is paid up it is a top-up ("Top up"), since top-ups come
 * with a plan. A plan whose last payment was refused offers neither: the way on is the payment, so
 * it leads to Billing, which says so. The studio puts the action that opens the matching dialog in
 * a context ({@link CreditsWayContext}), so an out-of-credits notice anywhere, a turn that stopped
 * for want of credits, and the sidebar's balance all offer the same thing without it being handed
 * down to each of them.
 *
 * What an account can still spend ({@link spendable}) is its extra credits plus what is left of
 * the week's allowance, where its plan gives one: the allowance is spent first, then the credits.
 * That is low once it would not keep the cheapest machine running for an hour at the live rates,
 * or, before the rates are known, once it is spent; the sidebar then shows the way on quietly
 * beside it. Before leaving for a checkout or a change of plan the page remembers the
 * balance and the plan in this tab's session storage ({@link rememberBeforeCheckout}), so the page
 * that comes back can tell what changed since, and counts up from it. Nothing else does: a return
 * this tab did not leave for finds nothing remembered, and celebrates nothing.
 * @module
 */
import { createContext, useContext } from 'react';
import type { Health, Me } from '../../lib/api';
import { catalog, findApp, minutesOn } from '../../lib/catalog';
import { minutesText } from '../../lib/format';
import { isNumber, isRecord, isString } from '../../lib/narrow';

/** Which dialog opens: the plans, or the top-ups. */
export type CreditsOffer = 'plans' | 'packs';

/** The way on for an account, and what it is called. */
export interface CreditsWay {
  /** What the dialog offers, or `billing` for a plan whose payment needs fixing first. */
  offer: CreditsOffer | 'billing';
  /** What the action is labeled. */
  label: string;
  /** Opens it. */
  open: () => void;
}

/**
 * The way on the studio offers; `null` outside a studio, or where no control plane sells credits,
 * which leaves a notice without an action.
 */
export const CreditsWayContext = createContext<CreditsWay | null>(null);

/**
 * Reads the way on the studio offers.
 *
 * @returns The way on, or `null` where there is none.
 */
export function useCreditsWay(): CreditsWay | null {
  return useContext(CreditsWayContext);
}

/**
 * Whether an account may top up now: it has a plan that is paid up or on trial.
 *
 * @param me The account, or `null` while it loads.
 * @returns `true` where a top-up is offered.
 */
export function canTopUp(me: Me | null): boolean {
  const status = me?.plan?.status;
  return status === 'active' || status === 'trialing';
}

/**
 * What the way on is for an account, without the action.
 *
 * @param me The account, or `null` while it loads, which is treated as one without a plan.
 * @returns The offer and its label.
 */
export function wayFor(me: Me | null): Omit<CreditsWay, 'open'> {
  if (canTopUp(me)) {
    return { offer: 'packs', label: 'Top up' };
  }
  return (me?.plan ?? null) === null ? { offer: 'plans', label: 'Choose a plan' } : { offer: 'billing', label: 'Fix payment' };
}

/**
 * What an account can still spend: its credits, plus what is left of the week's allowance where it
 * has one. A control plane without weekly allowances reports none, which leaves the credits alone.
 *
 * @param me The account.
 * @returns Credits, to a thousandth.
 */
export function spendable(me: Me): number {
  const week = me.usage?.week ?? null;
  return me.credits + (week === null ? 0 : Math.max(0, week.limit - week.used));
}

/**
 * Whether what an account can spend is low enough for the way on to show beside it.
 *
 * @param me The account, or `null` while it loads, which is never low.
 * @param health The control plane's health, whose rates price an hour of the cheapest machine.
 * @returns `true` at or below zero, or under an hour of the cheapest machine where rates are known.
 */
export function isLow(me: Me | null, health: Health | null): boolean {
  if (me === null) {
    return false;
  }
  const rates = Object.values(health?.rates ?? {}).filter((rate) => rate > 0);
  const hour = rates.length === 0 ? 0 : Math.min(...rates);
  const left = spendable(me);
  return left <= 0 || left < hour;
}

/**
 * Whether an account has nothing left to spend, the allowance and its credits both gone.
 *
 * @param me The account, or `null` while it loads, which is never out.
 * @returns `true` under one credit.
 */
export function isOut(me: Me | null): boolean {
  return me !== null && spendable(me) < 1;
}

/**
 * Writes how long a balance lasts, to the minute while that is short and in whole hours past ten.
 *
 * @param minutes Whole minutes.
 * @returns Text such as `45 min`, `3 hr 20 min`, or `214 hr`.
 */
function lastsText(minutes: number): string {
  return minutes >= 600 ? `${Math.floor(minutes / 60)} hr` : minutesText(minutes);
}

/**
 * How long what an account can spend ({@link spendable}) lasts on a machine.
 *
 * An account held to its free credits starts only the apps with free minutes, on the one tier they
 * run on, so there it reads those minutes, or fewer where the credits end first, and that every
 * other machine needs a plan.
 *
 * @param me The account.
 * @param tier The machine's tier.
 * @param hourCredits What the machine costs an hour, in credits.
 * @returns Text such as `3 hr 20 min`, `15 min of Blender`, or `Needs a plan`.
 */
export function machineTime(me: Me, tier: string, hourCredits: number): string {
  const minutes = minutesOn(spendable(me), hourCredits);
  if ((me.free ?? null) === null) {
    return lastsText(minutes);
  }
  const open =
    tier === catalog.free.engine_tier ? Object.entries(me.free?.engine_minutes ?? {}).filter(([, left]) => left > 0) : [];
  return open.length === 0
    ? 'Needs a plan'
    : open.map(([app, left]) => `${minutesText(Math.min(left, minutes))} of ${findApp(app)?.name ?? app}`).join(', ');
}

/** What the account was as the browser left for a checkout, as remembered in this tab. */
export interface RememberedAccount {
  /** The balance. */
  credits: number;
  /** The plan's identifier, or `null` for none. */
  plan: string | null;
}

/** The key the open project is kept under beside it, for the return to open the work the person paid to go on with. */
const PROJECT_KEY = 'moody.checkout-project';

/** The key the account before a checkout is kept under in this tab's session storage. */
const BEFORE_CHECKOUT_KEY = 'moody.before-checkout';

/**
 * Remembers the balance, the plan, and the open project as the browser leaves for a checkout or a
 * change of plan, for the return to compare with, count up from, and open. Storage that is refused
 * (a private window, a blocked site) loses the celebration and the place, never the payment.
 *
 * @param me The account now.
 * @param project The open project's identifier, or `null` for none.
 */
export function rememberBeforeCheckout(me: Me, project: string | null): void {
  const kept: RememberedAccount = { credits: me.credits, plan: me.plan?.id ?? null };
  try {
    window.sessionStorage.setItem(BEFORE_CHECKOUT_KEY, JSON.stringify(kept));
    if (project === null) {
      window.sessionStorage.removeItem(PROJECT_KEY);
    } else {
      window.sessionStorage.setItem(PROJECT_KEY, project);
    }
  } catch {
    // Without storage the return settles the account and shows nothing.
  }
}

/**
 * The project that was open as this tab left for a checkout.
 *
 * @returns The project's identifier, or `null` where none was remembered or storage is refused.
 */
export function projectBeforeCheckout(): string | null {
  try {
    return window.sessionStorage.getItem(PROJECT_KEY);
  } catch {
    return null;
  }
}

/**
 * Takes what was remembered before a checkout, once.
 *
 * @returns The account as it was, or `null` where nothing was remembered in this tab or storage is
 *   refused.
 */
export function takeRememberedAccount(): RememberedAccount | null {
  try {
    const raw = window.sessionStorage.getItem(BEFORE_CHECKOUT_KEY);
    window.sessionStorage.removeItem(BEFORE_CHECKOUT_KEY);
    const kept: unknown = raw === null ? null : JSON.parse(raw);
    if (!isRecord(kept) || !isNumber(kept.credits) || !Number.isFinite(kept.credits)) {
      return null;
    }
    return { credits: kept.credits, plan: isString(kept.plan) ? kept.plan : null };
  } catch {
    return null;
  }
}
