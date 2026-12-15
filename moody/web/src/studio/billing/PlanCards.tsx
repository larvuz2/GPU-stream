/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The plans and the top-ups as cards, the same in Billing and in the dialog that opens when
 * credits run out.
 *
 * A plan's card gives its name, its price a month, the credits it gives a week, and who it suits,
 * over one button; the catalog's featured plan is marked with a small tag and its button is the
 * lime one, so a choice of three reads at a glance without anything shouting. A top-up is one card
 * that is itself the button: its price and the credits it adds. Every figure is the catalog's.
 * @module
 */
import { ArrowRight } from 'lucide-react';
import { catalog, type CreditPack, type Plan } from '../../lib/catalog';
import { cx } from '../../lib/cx';
import { creditCount, usd } from '../../lib/format';

/** Props of {@link PlanCards}. */
interface PlanCardsProps {
  /** The plan being opened, whose button says so, or `null`. */
  busy: string | null;
  /** Whether every button is off: payments not switched on, or another one pressed. */
  disabled: boolean;
  /** The plan the account is on, which its card says instead of offering it; `null` for none. */
  current?: string | null;
  /** What a plan's button is labeled; "Choose" and the plan's name when left out. */
  verb?: (plan: Plan) => string;
  /** The heading each plan's name is, one level under the heading the cards sit under. */
  heading: 'h3' | 'h5';
  /** Chooses a plan. */
  onChoose: (plan: Plan) => void;
}

/**
 * Renders the three plans side by side, or one over another on a phone.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function PlanCards({ busy, disabled, current = null, verb, heading: Heading, onChoose }: PlanCardsProps) {
  return (
    <ul className="grid gap-3 md:grid-cols-3">
      {catalog.plans.map((plan) => {
        const featured = plan.featured === true;
        const theirs = plan.id === current;
        return (
          <li key={plan.id} className={cx('offer-card glass', featured && 'offer-card-featured')}>
            <div className="flex h-6 items-center justify-between gap-2">
              <Heading className="text-sm font-semibold">{plan.name}</Heading>
              {theirs ? (
                <span className="pill h-6 text-[0.6875rem] text-muted">Your plan</span>
              ) : featured ? (
                <span className="pill h-6 text-[0.6875rem] text-fg">
                  <span className="size-1.5 bg-lime" aria-hidden="true" />
                  Recommended
                </span>
              ) : null}
            </div>
            <p className="mt-3 flex items-baseline gap-1">
              <span className="display text-[1.75rem] sm:text-3xl">{usd(plan.usd)}</span>
              <span className="text-sm text-muted">a month</span>
            </p>
            <p className="mt-1 text-sm font-medium tabular-nums">{creditCount(plan.week_credits)} credits a week</p>
            <p className="lede mt-2 mb-4 text-[0.8125rem]">{plan.blurb}</p>
            <button
              type="button"
              className={cx('btn btn-sm mt-auto w-full', featured && !theirs ? 'btn-primary' : 'btn-ghost')}
              disabled={disabled || theirs}
              aria-label={theirs ? `${plan.name} is your plan` : undefined}
              onClick={() => {
                onChoose(plan);
              }}
            >
              {busy === plan.id ? 'Opening…' : theirs ? 'Current plan' : (verb?.(plan) ?? `Choose ${plan.name}`)}
            </button>
          </li>
        );
      })}
    </ul>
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
