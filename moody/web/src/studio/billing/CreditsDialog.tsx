/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The dialog that opens when credits run out, or are about to: the plans for an account without
 * one, the top-ups for an account with one.
 *
 * It holds only the choice, the same offers as Billing and the public pricing page (`PlanCards.tsx`:
 * the promotion, the monthly and annual switch, and the plans), under a heading and a line on what
 * the choice does, so the way on is one tap from wherever the person was. It opens
 * with focus on its title, so a stray Enter starts no checkout. A top-up refused because the
 * account has no plan (409) turns the dialog to the plans, and any 409 reads the account again,
 * so every way on the page follows the plan the account really has. Where payments are not
 * switched on, it says so in the notice Billing uses and offers nothing to press. It also opens
 * on the plans when the person arrives from a plan's button on the public page, with that plan and
 * interval leading (`choice`, from the address the sign-up returned to).
 * @module
 */
import { useState } from 'react';
import { ApiError, type ControlPlane, type Health, type Me } from '../../lib/api';
import { Dialog } from '../../components/Dialog';
import { creditCount } from '../../lib/format';
import { NOT_CONFIGURED } from '../messages';
import { ErrorNotice, Notice } from '../Notice';
import type { PlanChoice } from '../../lib/offers';
import { isOut, spendable, type CreditsOffer } from './credits';
import { PackCards, PlanOffers } from './PlanCards';
import { useStudioOffers } from './useStudioOffers';
import { needsPlan, offerChanged, useCheckout } from './useCheckout';

/** Props of {@link CreditsDialog}. */
interface CreditsDialogProps {
  /** What the dialog offers, or `null` while it is closed. */
  offer: CreditsOffer | null;
  /** Closes it. */
  onClose: () => void;
  /** The control plane, or `null`. */
  client: ControlPlane | null;
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** What the control plane can do, or `null` until it answers. */
  health: Health | null;
  /** Reads the account again, after a refusal shows it is out of date. */
  onStale: () => void;
  /** The plan and interval picked on the public page before signing up, which the plans open on; `null` for none. */
  choice?: PlanChoice | null;
}

/**
 * Renders the dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function CreditsDialog({ offer, onClose, client, me, health, onStale, choice = null }: CreditsDialogProps) {
  return (
    <Dialog open={offer !== null} onClose={onClose} labelledBy="credits-dialog-title" wide focusTitle>
      {offer === null ? null : <CreditsChoice offer={offer} client={client} me={me} health={health} onStale={onStale} choice={choice} />}
    </Dialog>
  );
}

/** Props of {@link CreditsChoice}. */
interface CreditsChoiceProps {
  /** What the dialog opened on. */
  offer: CreditsOffer;
  /** The control plane, or `null`. */
  client: ControlPlane | null;
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** What the control plane can do, or `null` until it answers. */
  health: Health | null;
  /** Reads the account again, after a refusal shows it is out of date. */
  onStale: () => void;
  /** The plan and interval picked on the public page before signing up, which the plans open on; `null` for none. */
  choice?: PlanChoice | null;
}

/**
 * Renders the dialog's content, which starts afresh each time it opens.
 *
 * @param props The component's props.
 * @returns The heading, the line under it, and the cards.
 */
function CreditsChoice({ offer, client, me, health, onStale, choice = null }: CreditsChoiceProps) {
  const [shown, setShown] = useState<CreditsOffer>(offer);
  const pay = useCheckout(client, me, onStale);
  const live = useStudioOffers(client);
  const refused = pay.error instanceof ApiError && pay.error.status === NOT_CONFIGURED;
  const paymentsOff = health?.billing === false || live.offers?.billing === false || refused;
  const spent = isOut(me);
  const balance = me === null ? '—' : creditCount(spendable(me));
  const plans = shown === 'plans';
  return (
    <>
      <p className="eyebrow">{spent ? 'Out of credits' : `${balance} credits left`}</p>
      <h2 id="credits-dialog-title" tabIndex={-1} className="display mt-2 pr-8 text-3xl outline-none">
        {plans ? 'Choose a plan' : 'Top up'}
      </h2>
      <p className="lede mt-2 max-w-lg text-sm">
        {plans
          ? 'A plan gives you credits every week. The allowance resets each week.'
          : 'Extra credits, used after the week’s allowance. Your plan stays as it is.'}
      </p>
      {paymentsOff ? (
        <div className="mt-5">
          <Notice tone="info" title="Payments are not switched on here yet." announce={refused}>
            Your balance is unchanged.
          </Notice>
        </div>
      ) : null}
      <div className="mt-6">
        {plans ? (
          <PlanOffers live={live} pay={pay} me={me} heading="h3" disabled={pay.busy !== null || paymentsOff} choice={choice} />
        ) : (
          <PackCards
            busy={pay.busy}
            disabled={pay.busy !== null || paymentsOff}
            onBuy={(pack) => {
              void pay.checkout({ pack: pack.id }).then((failure) => {
                if (needsPlan(failure)) {
                  pay.clear();
                  setShown('plans');
                }
              });
            }}
          />
        )}
      </div>
      {refused || pay.error === null || offerChanged(pay.error) ? null : (
        <div className="mt-4">
          <ErrorNotice error={pay.error} />
        </div>
      )}
      <p className="mt-5 text-xs text-faint">
        {plans ? 'Prices before any tax. Cancel anytime in Billing.' : 'A single payment. Credits don’t expire.'}
      </p>
    </>
  );
}
