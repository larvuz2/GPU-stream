/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's return from a payment page: `?billing=plan`, `topup`, or `changed`, with the
 * checkout's `session_id` where there was one.
 *
 * The page drops the parameters from the address at once, so a reload, even one while the return
 * is still settling, runs nothing again. It then settles what was paid ({@link ControlPlane.syncBilling})
 * rather than waiting for the payment provider to call the control plane, and takes the account it
 * returns.
 *
 * Only what this tab can show happened is celebrated. Before leaving, the tab remembered the
 * balance and the plan (`credits.ts`); a return finds that, once, and compares. A plan has arrived
 * once the account has one (a plan adds nothing to the balance: it gives a weekly allowance), a
 * top-up once the balance rose, and a change once the account's plan is another than the one
 * remembered. A return this tab did not leave for (a
 * shared link, another tab, a reload after the first) finds nothing remembered: it settles the
 * account and shows nothing.
 *
 * A checkout's plan or credits can reach the account after the page is back. Then the outcome says
 * the payment was received and they are on their way ({@link CheckoutOutcome}'s `arrived` is
 * `false`), and the account is settled again after waits that grow ({@link SETTLE_AGAIN_MS}), each
 * newer account handed to the page, until the payment shows; the outcome then turns into what is
 * celebrated. A change that does not show was not confirmed, as when the person left the change's
 * page without confirming it, so nothing is said about it, though the account is settled again
 * the same way in case the change is slow to show. The waits stop with the page.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import type { ControlPlane, Me } from '../../lib/api';
import { takeRememberedAccount, type RememberedAccount } from './credits';

/** What the person came back from. */
type CheckoutKind = 'plan' | 'topup' | 'changed';

/** What the return found. */
export interface CheckoutOutcome {
  /** What was paid for. */
  kind: CheckoutKind;
  /** Whether it has arrived in the account, which is what is celebrated. */
  arrived: boolean;
  /** Whether the account is still being settled again, waiting for it to arrive. */
  settling: boolean;
  /** The balance before, as remembered when the browser left. */
  before: number;
  /** The account after, or `null` where the settling failed. */
  me: Me | null;
}

/** The query parameter a payment page comes back with. */
export const BILLING_PARAMETER = 'billing';
/** The query parameter that names the checkout. */
const SESSION_PARAMETER = 'session_id';
/** How long to wait before each further settling of a payment that has not arrived, in milliseconds. */
const SETTLE_AGAIN_MS = [3000, 8000, 20_000] as const;

/**
 * Reads the return the address names.
 *
 * @returns What it came back from and the checkout, or `null` where the address names none.
 */
function returnInAddress(): { kind: CheckoutKind; session: string | undefined } | null {
  const parameters = new URLSearchParams(window.location.search);
  const kind = parameters.get(BILLING_PARAMETER);
  if (kind !== 'plan' && kind !== 'topup' && kind !== 'changed') {
    return null;
  }
  return { kind, session: parameters.get(SESSION_PARAMETER) ?? undefined };
}

/** Drops the return's parameters from the address. */
function cleanAddress(): void {
  const address = new URL(window.location.href);
  address.searchParams.delete(BILLING_PARAMETER);
  address.searchParams.delete(SESSION_PARAMETER);
  window.history.replaceState(null, '', address);
}

/**
 * Whether what was paid for shows in the account.
 *
 * @param kind What was paid for.
 * @param before The account as the browser left.
 * @param me The account after.
 * @returns `true` once it has arrived.
 */
function hasArrived(kind: CheckoutKind, before: RememberedAccount, me: Me): boolean {
  const plan = me.plan?.id ?? null;
  if (kind === 'changed') {
    return plan !== null && plan !== before.plan;
  }
  return kind === 'topup' ? me.credits > before.credits : plan !== null;
}

/**
 * Settles a return from a payment page, once, and gives what it found.
 *
 * @param client The control plane, or `null`.
 * @param accept Takes each account a settling returned, which updates every balance shown.
 * @returns What the return found, until it is dismissed, and the dismissal.
 */
export function useCheckoutReturn(
  client: ControlPlane | null,
  accept: (me: Me) => void,
): { outcome: CheckoutOutcome | null; dismiss: () => void } {
  const [outcome, setOutcome] = useState<CheckoutOutcome | null>(null);
  const started = useRef(false);
  // Whether the page is still there; a settling that answers after it is gone changes nothing.
  const mounted = useRef(true);
  // Whether the card has gone, after which a late arrival only updates the balance.
  const dismissed = useRef(false);
  const timer = useRef<number | null>(null);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      if (timer.current !== null) {
        window.clearTimeout(timer.current);
        timer.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const named = returnInAddress();
    if (client === null || named === null || started.current) {
      return;
    }
    started.current = true;
    cleanAddress();
    const before = takeRememberedAccount();

    /**
     * Settles the account and says what it found, then settles it again after the next wait while
     * the payment has not arrived.
     *
     * @param attempt How many settlings came before this one.
     */
    const settle = (attempt: number): void => {
      timer.current = null;
      client.syncBilling(named.session).then(
        (me) => {
          if (!mounted.current) {
            return;
          }
          accept(me);
          found(attempt, me);
        },
        () => {
          if (mounted.current) {
            found(attempt, null);
          }
        },
      );
    };

    /**
     * Says what a settling found and decides whether to settle again.
     *
     * @param attempt How many settlings came before this one.
     * @param me The account it returned, or `null` where it failed.
     */
    const found = (attempt: number, me: Me | null): void => {
      if (before === null) {
        // A return this tab did not leave for: the account is settled, and nothing is shown.
        return;
      }
      const arrived = me !== null && hasArrived(named.kind, before, me);
      const wait = arrived ? undefined : SETTLE_AGAIN_MS[attempt];
      // A change that has not shown was not confirmed, so only its arrival is ever said.
      if (!dismissed.current && (arrived || named.kind !== 'changed')) {
        setOutcome({ kind: named.kind, arrived, settling: wait !== undefined, before: before.credits, me });
      }
      if (wait !== undefined) {
        timer.current = window.setTimeout(() => {
          settle(attempt + 1);
        }, wait);
      }
    };

    settle(0);
  }, [client, accept]);

  const dismiss = useCallback((): void => {
    dismissed.current = true;
    setOutcome(null);
  }, []);
  return { outcome, dismiss };
}
