/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One plan as it is offered on an interval: the card the pricing page, the Billing tab, and the
 * credits dialog all show.
 *
 * From the top: the plan's name and blurb; the price charged per month, large, with the price it is
 * compared with crossed out beside it where the offers give one; what is charged today and after
 * (the first year then the yearly price, or the first months then the monthly price, or the price
 * billed each period); the action, carrying the saving badge; the credits a week, the same on either
 * interval, and what they make with the showcase models; the perks; and, on the pricing page, what every plan includes.
 *
 * Every figure is the offers' own (`lib/offers.ts`): the card chooses which to show and words them,
 * and works none out. A crossed-out price is shown only where the price has `compare_at`, and is
 * labeled under the card as what it is: the plan's monthly-billing price, or the regular price
 * before a promotion. It is struck visually and hidden from screen readers, which read that label
 * as a sentence instead, since a struck number alone reads as a plain price. The badge says the
 * saving and, on annual billing, the months free; a promotion's own percent is in the banner.
 *
 * A promotion the caller is not eligible for leaves the price at its regular figure (the control
 * plane priced it without the promotion) and says why. For a signed-in caller the card marks the
 * plan it is on, and says when a switch to this price takes effect: now, prorated, or at the next
 * renewal. A plan not sold annually shows its monthly price under the annual toggle and says so.
 * @module
 */
import { ArrowRight, Check } from 'lucide-react';
import { cx } from '../../lib/cx';
import { centsUsd, countOf, creditCount, dayText, perMonthText } from '../../lib/format';
import { priceOn, promoted, type BillingInterval, type OfferPerk, type OfferPlan, type OfferPrice } from '../../lib/offers';
import { PerkChip } from './PerkChip';

/** What a card's button does. */
export interface OfferAction {
  /** Its words. */
  label: string;
  /** What a screen reader hears instead, where the words lean on the card around them. */
  ariaLabel?: string;
  /** The address it leads to, for a link. */
  href?: string;
  /** What it does, for a button. */
  onClick?: () => void;
  /** Whether it is off. */
  disabled?: boolean;
}

/** Props of {@link OfferCard}. */
interface OfferCardProps {
  /** The plan. */
  plan: OfferPlan;
  /** The interval the toggle is on. */
  interval: BillingInterval;
  /** The perks the plan qualifies for, as the offers list them. */
  perks: readonly OfferPerk[];
  /** Where the offer terms are. */
  termsUrl: string;
  /** The density: the pricing page's, or the studio's smaller one. */
  size: 'page' | 'compact';
  /** The heading each plan's name is. */
  heading: 'h3' | 'h4' | 'h5';
  /** What its button does. */
  action: OfferAction;
  /** When the caller's plan renews, which a switch at the period's end names; `null` or absent where unknown. */
  renewsAt?: string | null;
  /** What every plan includes, listed at the card's foot on the pricing page. */
  included?: readonly string[];
  /** Whether the visitor picked this plan on the public page before signing up, which leads the card instead of the featured one. */
  picked?: boolean;
}

/**
 * Writes the saving badge: the saving against the crossed-out price, and the months free on annual
 * billing, or the discounted months of a monthly promotion.
 *
 * @param price The price.
 * @returns Text such as `-60% · 6 months free`, or `null` for no saving.
 */
function badgeText(price: OfferPrice): string | null {
  if (price.saving_percent <= 0) {
    return null;
  }
  const saving = `-${price.saving_percent}%`;
  if (price.interval === 'year' && price.months_free !== null && price.months_free > 0) {
    return `${saving} · ${countOf(price.months_free, 'month')} free`;
  }
  if (price.then?.after === 'months' && price.then.months !== null) {
    return `${saving} · first ${price.then.months === 1 ? 'month' : countOf(price.then.months, 'month')}`;
  }
  return saving;
}

/**
 * Words what is charged today and after.
 *
 * @param price The price.
 * @returns The sentence.
 */
function chargeText(price: OfferPrice): string {
  const { then } = price;
  if (promoted(price) && then !== null) {
    if (then.after === 'first_year') {
      return `${centsUsd(price.pay_now_cents)} today for your first year, then ${perMonthText(then.cents, 'year')}.`;
    }
    const later = perMonthText(then.cents);
    return then.months === null || then.months === 1
      ? `${centsUsd(price.pay_now_cents)} today for your first month, then ${later}.`
      : `${centsUsd(price.pay_now_cents)} today and each month for your first ${then.months} months, then ${later}.`;
  }
  return price.interval === 'year'
    ? `${centsUsd(price.pay_now_cents)} billed once a year.`
    : `${centsUsd(price.pay_now_cents)} billed each month.`;
}

/**
 * Words the crossed-out price, as the label under the card and the sentence a screen reader hears.
 *
 * @param price The price, which has a `compare_at`.
 * @returns Text such as `Compared with $100/month billed monthly.`
 */
function compareText(price: OfferPrice & { compare_at: NonNullable<OfferPrice['compare_at']> }): string {
  return price.compare_at.kind === 'monthly_price'
    ? `Compared with ${perMonthText(price.compare_at.cents)} billed monthly.`
    : `Compared with the regular price, ${perMonthText(price.compare_at.cents)}.`;
}

/**
 * Words when a switch to this price takes effect, for a caller on another plan or interval.
 *
 * @param price The price.
 * @param renewsAt When the caller's plan renews, or `null` where unknown.
 * @returns The sentence, or `null` where there is no switch to speak of.
 */
function switchText(price: OfferPrice, renewsAt: string | null): string | null {
  if (price.switch === 'now') {
    return 'Starts now. You pay the difference for the rest of this period.';
  }
  if (price.switch === 'period_end') {
    return renewsAt === null ? 'Starts at your next renewal.' : `Starts at your next renewal, ${dayText(renewsAt)}.`;
  }
  return null;
}

/**
 * Renders the card.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function OfferCard({
  plan,
  interval,
  perks,
  termsUrl,
  size,
  heading: Heading,
  action,
  renewsAt = null,
  included,
  picked,
}: OfferCardProps) {
  const price = priceOn(plan, interval);
  const monthlyOnly = interval === 'year' && plan.prices.year === null;
  const theirs = price.current === true;
  const badge = theirs ? null : badgeText(price);
  const compare = price.compare_at === null ? null : { ...price, compare_at: price.compare_at };
  const refused = price.promotion !== null && price.promotion.eligible === false;
  const switching = theirs ? null : switchText(price, renewsAt);
  const titleId = `offer-${plan.id}-${size}`;
  const leads = picked ?? plan.featured;
  const primary = leads && !theirs;
  const ActionTag = action.href === undefined ? 'button' : 'a';
  return (
    <article
      aria-labelledby={titleId}
      className={cx(
        'offer glass',
        size === 'compact' ? 'offer-compact' : 'offer-page',
        leads && 'offer-featured',
        theirs && 'offer-theirs',
      )}
    >
      <div className="offer-head">
        <Heading id={titleId} className="offer-name">
          {plan.name}
        </Heading>
        {theirs ? (
          <span className="pill offer-tag">Your plan</span>
        ) : plan.current === true ? (
          <span className="pill offer-tag">Your plan, {price.interval === 'year' ? 'monthly' : 'annual'}</span>
        ) : leads ? (
          <span className="pill offer-tag offer-tag-featured">
            <span className="size-1.5 bg-lime" aria-hidden="true" />
            {picked === true ? 'Your pick' : 'Recommended'}
          </span>
        ) : null}
      </div>
      <p className="offer-blurb">{plan.blurb}</p>

      <div className="offer-price">
        {compare === null ? null : (
          <>
            <s className="offer-was" aria-hidden="true">
              {centsUsd(compare.compare_at.cents)}
            </s>
            <span className="sr-only">
              {compare.compare_at.kind === 'monthly_price' ? 'Monthly billing price' : 'Regular price'},{' '}
              {centsUsd(compare.compare_at.cents)} a month. Now
            </span>
          </>
        )}
        <span className="offer-now">{centsUsd(price.display_per_month_cents)}</span>
        <span className="offer-per">
          /month
          {price.interval === 'year' ? <span className="block">billed annually</span> : null}
        </span>
      </div>
      <p className="offer-charge">{chargeText(price)}</p>
      {compare === null ? null : (
        <p className="offer-compare" aria-hidden="true">
          {compareText(compare)}
        </p>
      )}
      {monthlyOnly ? <p className="offer-aside">{plan.name} is billed monthly only.</p> : null}
      {refused && price.promotion !== null ? (
        <p className="offer-aside">
          The {price.promotion.headline} is for new subscribers, so this is the regular price.
        </p>
      ) : null}

      <ActionTag
        {...(action.href === undefined
          ? { type: 'button' as const, disabled: action.disabled === true, onClick: action.onClick }
          : { href: action.href })}
        className={cx('btn offer-action', size === 'compact' && 'btn-sm', primary ? 'btn-primary' : 'btn-ghost')}
        aria-label={action.ariaLabel}
      >
        <span className="offer-action-label">
          {action.label}
          {action.href === undefined ? null : <ArrowRight className="size-4" aria-hidden="true" />}
        </span>
        {badge === null ? null : <span className="offer-badge">{badge}</span>}
      </ActionTag>
      {switching === null ? null : <p className="offer-switch">{switching}</p>}

      <ul className="offer-facts">
        <li className="offer-credits">
          <span className="tabular-nums">{creditCount(plan.credits_per_week)}</span> credits / week
        </li>
        {plan.examples.map((example) => (
          <li key={example.model} className="offer-example">
            about {creditCount(example.about)}{' '}
            {example.unit === 'image' ? 'images' : example.kind === 'video' ? 'seconds of video' : 'seconds'} with{' '}
            {example.label}
          </li>
        ))}
      </ul>
      {perks.length === 0 ? null : (
        <div className="offer-perks">
          {perks.map((perk) => (
            <PerkChip key={perk.id} perk={perk} termsUrl={termsUrl} />
          ))}
        </div>
      )}
      {included === undefined ? null : (
        <ul className="offer-included">
          {included.map((line) => (
            <li key={line}>
              <Check className="mt-0.5 size-4 flex-none text-fg" aria-hidden="true" />
              {line}
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}
