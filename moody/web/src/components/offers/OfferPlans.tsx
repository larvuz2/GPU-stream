/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The offers as a whole: the promotion banner, the monthly and annual switch, and a card per plan,
 * the one block the pricing page, the Billing tab, and the credits dialog each show, so the three
 * cannot drift apart.
 *
 * The switch starts on the offers' `default_interval` and is offered only where some plan is sold
 * annually. The banner shows while a promotion runs; when its countdown reaches zero it is taken
 * down at once and the offers are read again, so the cards follow within a moment. What each card's
 * button does is the page's to say (`actionFor`): the pricing page links to sign-up or Billing, the
 * studio opens a checkout or a change of plan. The look of everything under
 * `components/offers/` is in `offers.css`, loaded here.
 * @module
 */
import { useState } from 'react';
import { cx } from '../../lib/cx';
import {
  perkOf,
  priceOn,
  sellsAnnually,
  type BillingInterval,
  type OfferBanner,
  type OfferPlan,
  type OfferPrice,
  type Offers,
  type OffersState,
  type PlanChoice,
} from '../../lib/offers';
import { IntervalToggle } from './IntervalToggle';
import { OfferCard, type OfferAction } from './OfferCard';
import { PromoBanner } from './PromoBanner';
import './offers.css';

/** Props of {@link OfferPlans}. */
interface OfferPlansProps {
  /** The offers. */
  offers: Offers;
  /** The control plane's time now. */
  serverNow: OffersState['serverNow'];
  /** Reads the offers again. */
  refresh: () => void;
  /** The density: the pricing page's, or the studio's smaller one. */
  size: 'page' | 'compact';
  /** The heading each plan's name is. */
  heading: 'h3' | 'h4' | 'h5';
  /** What a plan's button does on the interval shown. */
  actionFor: (plan: OfferPlan, price: OfferPrice) => OfferAction;
  /** When the caller's plan renews, which a switch at the period's end names. */
  renewsAt?: string | null;
  /** What every plan includes, listed on each card on the pricing page. */
  included?: readonly string[];
  /** The plan and interval the visitor picked on the public page, which the toggle opens on and the cards lead with. */
  choice?: PlanChoice | null;
}

/**
 * Renders the banner, the switch, and the cards.
 *
 * @param props The component's props.
 * @returns The block.
 */
export function OfferPlans({
  offers,
  serverNow,
  refresh,
  size,
  heading,
  actionFor,
  renewsAt = null,
  included,
  choice = null,
}: OfferPlansProps) {
  const [chosen, setChosen] = useState<BillingInterval | null>(choice?.interval ?? null);
  const picked = choice !== null && offers.plans.some((plan) => plan.id === choice.plan) ? choice.plan : null;
  const [ended, setEnded] = useState<string | null>(null);
  const annual = sellsAnnually(offers);
  const interval: BillingInterval = annual ? (chosen ?? offers.default_interval) : 'month';
  const banner: OfferBanner | null =
    offers.banner !== null && offers.banner.promotion !== ended ? offers.banner : null;

  return (
    <div className={cx('offer-plans', size === 'compact' && 'offer-plans-compact')}>
      {banner === null ? null : (
        <PromoBanner
          offers={{ ...offers, banner }}
          serverNow={serverNow}
          size={size}
          onExpire={() => {
            setEnded(banner.promotion);
            refresh();
          }}
        />
      )}
      {annual ? (
        <div className="offer-toggle-row">
          <IntervalToggle value={interval} onChange={setChosen} savings={offers.max_saving_percent} />
        </div>
      ) : null}
      <ul className="offer-grid">
        {offers.plans.map((plan) => (
          <li key={plan.id} className="flex">
            <OfferCard
              plan={plan}
              interval={interval}
              perks={plan.perks.flatMap((id) => perkOf(offers, id) ?? [])}
              termsUrl={offers.terms_url}
              size={size}
              heading={heading}
              action={actionFor(plan, priceOn(plan, interval))}
              renewsAt={renewsAt}
              included={included}
              picked={picked === null ? undefined : plan.id === picked}
            />
          </li>
        ))}
      </ul>
    </div>
  );
}
