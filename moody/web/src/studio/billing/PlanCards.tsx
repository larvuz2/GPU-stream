/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The plans and the top-ups as cards, the same in Billing and in the dialog that opens when
 * credits run out.
 *
 * The plans are the offers block the public pricing page shows (`components/offers/OfferPlans.tsx`),
 * read from the control plane with the account's fields (`useStudioOffers.ts`): the promotion
 * and its countdown, the monthly and annual switch, each plan's price and what it is compared with,
 * the perks, the plan the account is on, and when a switch takes effect. A plan's button opens its
 * checkout naming the offer shown, or, on an account with a plan, the change to it; a checkout
 * refused because the offer changed (412) reads the offers again and says so over the new cards.
 * While the offers load the cards' outlines rest in place; a read that fails says so with a way to
 * try again.
 *
 * A top-up is one card that is itself the button: its price and the credits it adds. Every figure
 * is the offers' or the catalog's.
 * @module
 */
import { ArrowRight, RotateCw } from 'lucide-react';
import { useState } from 'react';
import { OfferPlans } from '../../components/offers/OfferPlans';
import type { OfferAction } from '../../components/offers/OfferCard';
import type { Me } from '../../lib/api';
import { catalog, type CreditPack } from '../../lib/catalog';
import { creditCount, usd } from '../../lib/format';
import { orderOf, type OfferPlan, type OfferPrice, type OffersState, type PlanChoice } from '../../lib/offers';
import { describeError } from '../messages';
import { Notice } from '../Notice';
import { offerChanged, type Checkout } from './useCheckout';

/** Props of {@link PlanOffers}. */
interface PlanOffersProps {
  /** The offers, as `useStudioOffers` reads them. */
  live: OffersState;
  /** The payment pages' actions, whose `busy` names the plan being opened. */
  pay: Checkout;
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** Whether every button is off: payments not switched on, or another one pressed. */
  disabled: boolean;
  /** The heading each plan's name is, one level under the heading the cards sit under. */
  heading: 'h3' | 'h4' | 'h5';
  /** The plan and interval picked on the public page before signing up, or `null`. */
  choice?: PlanChoice | null;
}

/**
 * Says what a plan's button does in the studio: a checkout for an account without a plan, a change
 * for one with a plan, nothing for the plan and interval it is on.
 *
 * @param plan The plan.
 * @param price Its price on the interval shown.
 * @param me The account.
 * @param pay The payment pages' actions.
 * @param disabled Whether every button is off.
 * @param onChanged Called when a checkout is refused because the offer changed.
 * @returns The button.
 */
function studioAction(
  plan: OfferPlan,
  price: OfferPrice,
  me: Me | null,
  pay: Checkout,
  disabled: boolean,
  onChanged: () => void,
): OfferAction {
  const held = me?.plan ?? null;
  const current = price.current ?? (held !== null && held.id === plan.id && (held.interval ?? 'month') === price.interval);
  const busy = pay.busy === plan.id;
  if (current) {
    return { label: 'Current plan', ariaLabel: `${plan.name} is your plan`, disabled: true };
  }
  if (held === null) {
    return {
      label: busy ? 'Opening…' : `Choose ${plan.name}`,
      disabled,
      onClick: () => {
        void pay.checkout(orderOf(plan, price)).then((failure) => {
          if (offerChanged(failure)) {
            onChanged();
          }
        });
      },
    };
  }
  const sameplan = held.id === plan.id;
  const label = sameplan
    ? `Switch to ${price.interval === 'year' ? 'annual' : 'monthly'}`
    : price.switch === 'period_end'
      ? `Switch at renewal`
      : `Switch now`;
  return {
    label: busy ? 'Opening…' : label,
    ariaLabel: busy ? undefined : `${label}: ${plan.name}, ${price.interval === 'year' ? 'annual' : 'monthly'}`,
    disabled,
    onClick: () => {
      void pay.change(plan.id, price.interval);
    },
  };
}

/**
 * Renders the plans as on offer to the account.
 *
 * @param props The component's props.
 * @returns The offers block, its outlines while it loads, or why it could not.
 */
export function PlanOffers({ live, pay, me, disabled, heading, choice = null }: PlanOffersProps) {
  const [changed, setChanged] = useState(false);
  if (live.offers === null) {
    if (live.error !== null && !live.loading) {
      return (
        <OffersFailure
          error={live.error}
          onRetry={() => {
            live.refresh();
          }}
        />
      );
    }
    return (
      <ul className="grid gap-3 md:grid-cols-3" aria-busy="true" aria-label="Loading the plans">
        {[0, 1, 2].map((slot) => (
          <li key={slot} className="offer-skeleton" />
        ))}
      </ul>
    );
  }
  return (
    <>
      {changed ? (
        <div className="mb-3">
          <Notice tone="info" title="This offer changed." announce>
            The plans below show what is on offer now.
          </Notice>
        </div>
      ) : null}
      <OfferPlans
        offers={live.offers}
        serverNow={live.serverNow}
        refresh={live.refresh}
        size="compact"
        heading={heading}
        renewsAt={me?.plan?.renews_at ?? null}
        choice={choice}
        actionFor={(plan, price) =>
          studioAction(plan, price, me, pay, disabled || !(live.offers?.billing ?? true), () => {
            pay.clear();
            setChanged(true);
            live.refresh();
          })
        }
      />
    </>
  );
}

/** Props of {@link OffersFailure}. */
interface OffersFailureProps {
  /** Why the offers could not be read. */
  error: unknown;
  /** Reads them again. */
  onRetry: () => void;
}

/**
 * Renders why the offers could not be read, with a way to try again.
 *
 * @param props The component's props.
 * @returns The notice.
 */
function OffersFailure({ error, onRetry }: OffersFailureProps) {
  return (
    <Notice
      tone="bad"
      title="The plans could not be loaded."
      action={
        <button type="button" className="btn btn-ghost btn-sm -my-1 flex-none" onClick={onRetry}>
          <RotateCw className="size-3.5" aria-hidden="true" />
          Try again
        </button>
      }
    >
      {describeError(error)}
    </Notice>
  );
}

/** Props of {@link PackCards}. */
interface PackCardsProps {
  /** The top-up being opened, whose card says so, or `null`. */
  busy: string | null;
  /** Whether every card is off. */
  disabled: boolean;
  /** Buys a top-up. */
  onBuy: (pack: CreditPack) => void;
}

/**
 * Renders the top-ups, each one tap.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function PackCards({ busy, disabled, onBuy }: PackCardsProps) {
  return (
    <ul className="grid grid-cols-3 gap-2 sm:gap-3">
      {catalog.credit_packs.map((pack) => (
        <li key={pack.id}>
          <button
            type="button"
            className="choice h-full w-full flex-col items-start p-3 text-left focus-visible:rounded-2xl sm:p-4"
            disabled={disabled}
            aria-label={`Add ${creditCount(pack.credits)} credits for ${usd(pack.usd)}`}
            onClick={() => {
              onBuy(pack);
            }}
          >
            <span className="display text-xl sm:text-2xl">{usd(pack.usd)}</span>
            <span className="mt-1 text-[0.8125rem] font-medium tabular-nums sm:text-sm">
              {creditCount(pack.credits)} credits
            </span>
            <span className="mt-3 flex items-center gap-1 text-[0.8125rem] font-semibold text-fg">
              {busy === pack.id ? 'Opening…' : 'Add'}
              {busy === pack.id ? null : <ArrowRight className="size-3.5" aria-hidden="true" />}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
