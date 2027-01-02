/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Leaving for a payment page: a plan, a top-up, a change of plan, or the page that manages a plan.
 *
 * A plan's checkout names the offer the page showed (`PlanOrder`: the plan, the interval, the
 * version, and the promotion), and a control plane whose offer has changed since refuses it with 412
 * ({@link offerChanged}), which the page answers by reading the offers again. A change of plan whose
 * account already has a change scheduled is sent to the page that manages the plan instead, where
 * the scheduled one can be seen and canceled.
 *
 * Each asks the control plane for the page's address and sends the browser there. A checkout and a
 * change of plan first keep the account in this tab ({@link rememberBeforeCheckout}), which is what
 * lets the return tell that something was paid and count up from the balance before; the page
 * that manages a plan comes back to Billing and keeps nothing. While the address is on its way the
 * action's identifier is `busy`, which its button says, and every other button waits. A page the
 * browser shows again from its back/forward cache, after leaving, is the one that was left, still
 * waiting; its `pageshow` clears `busy` so its buttons work again.
 *
 * A refusal is kept as `error` for the caller to show, and also returned, so a caller can act on
 * its status: a top-up refused for want of a plan (409) opens the plans instead. A 409 means the
 * page's account is not the control plane's (a plan bought or ended in another tab), so the
 * account is read again ({@link useCheckout}'s `onConflict`), and the page stops offering what was
 * refused.
 * @module
 */
import { useEffect, useState } from 'react';
import { ApiError, type CheckoutOrder, type ControlPlane, type Me } from '../../lib/api';
import type { BillingInterval } from '../../lib/offers';
import { OFFER_CHANGED } from '../messages';
import { connected } from '../useAccount';
import { PROJECT_PARAMETER } from '../useAccount';
import { rememberBeforeCheckout } from './credits';

/** What {@link useCheckout} gives its caller. */
export interface Checkout {
  /** The plan or top-up whose page is being opened, `manage` for the portal, or `null`. */
  busy: string | null;
  /** Why the last attempt failed, or `null`. */
  error: unknown;
  /** Clears the error. */
  clear: () => void;
  /** Opens the checkout of a plan or a top-up; resolves with the refusal, or never once the browser leaves. */
  checkout: (order: CheckoutOrder) => Promise<unknown>;
  /** Opens the page that confirms a change to another plan or interval, or the page that manages a change already scheduled. */
  change: (plan: string, interval: BillingInterval) => Promise<unknown>;
  /** Opens the page that manages the plan. */
  manage: () => Promise<unknown>;
}

/** The status of a checkout the account's plan does not allow: a plan it already has, or a top-up without one. */
const PLAN_CONFLICT = 409;

/**
 * Whether a refusal says the offer the page showed is no longer the one on sale (412): the page
 * reads the offers again and shows the new one.
 *
 * @param error What the checkout rejected with.
 * @returns `true` for a 412.
 */
export function offerChanged(error: unknown): boolean {
  return error instanceof ApiError && error.status === OFFER_CHANGED;
}

/**
 * Whether a refusal says the account's plan does not allow what was asked.
 *
 * @param error What the checkout rejected with.
 * @returns `true` for a 409.
 */
export function needsPlan(error: unknown): boolean {
  return error instanceof ApiError && error.status === PLAN_CONFLICT;
}

/**
 * Gives the actions that leave for a payment page.
 *
 * @param client The control plane, or `null`.
 * @param me The account, kept as the browser leaves for a checkout or a change of plan.
 * @param onConflict Reads the account again, after a 409 shows the page's is out of date.
 * @returns The actions and their state.
 */
export function useCheckout(client: ControlPlane | null, me: Me | null, onConflict: () => void): Checkout {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    /**
     * Frees the buttons of a page shown again from the back/forward cache.
     *
     * @param event The page being shown.
     */
    const onShow = (event: PageTransitionEvent): void => {
      if (event.persisted) {
        setBusy(null);
      }
    };
    window.addEventListener('pageshow', onShow);
    return () => {
      window.removeEventListener('pageshow', onShow);
    };
  }, []);

  /**
   * Asks for a page and goes to it.
   *
   * @param id What is being opened, for its button.
   * @param page Asks the control plane for the page's address.
   * @param remember Whether the return compares the account with this one.
   * @returns The refusal, where there was one.
   */
  async function leave(id: string, page: (plane: ControlPlane) => Promise<string>, remember: boolean): Promise<unknown> {
    setBusy(id);
    setError(null);
    try {
      const url = await page(connected(client));
      if (remember && me !== null) {
        rememberBeforeCheckout(me, new URLSearchParams(window.location.search).get(PROJECT_PARAMETER));
      }
      window.location.assign(url);
      return null;
    } catch (failure) {
      setError(failure);
      setBusy(null);
      if (needsPlan(failure)) {
        onConflict();
      }
      return failure;
    }
  }

  return {
    busy,
    error,
    clear: () => {
      setError(null);
    },
    checkout: (order) => leave('plan' in order ? order.plan : order.pack, (plane) => plane.checkout(order), true),
    change: (plan, interval) =>
      leave(plan, async (plane) => (await plane.changePlan(plan, interval)).url, true),
    manage: () => leave('manage', (plane) => plane.billingPortal(), false),
  };
}
