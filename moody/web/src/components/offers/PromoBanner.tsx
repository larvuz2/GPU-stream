/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The running promotion over the plans: its name, what it takes off and on what, and the time left.
 *
 * Every figure is the offers': the largest saving is the banner's `up_to_percent`, which the
 * control plane computed against the prices the cards cross out, and the sentence under it is put
 * together from the promotion as each price carries it (`promotionSentence`: its percent off or
 * each plan's promotional price, whether it discounts the first months of monthly billing or the
 * first year of annual billing, which plans, and whether it is for new subscribers). An account the promotion is not open to is told so here, once, and its
 * cards show the regular prices. The banner links the offer terms and goes away when the countdown
 * reaches zero, since the offers read again at that moment carry no promotion.
 * @module
 */
import { promotionSentence } from '../../lib/format';
import type { OfferBanner, Offers, OffersState } from '../../lib/offers';
import { cx } from '../../lib/cx';
import { Countdown } from './Countdown';

/** Props of {@link PromoBanner}. */
interface PromoBannerProps {
  /** The offers, whose banner is shown. */
  offers: Offers & { banner: OfferBanner };
  /** The control plane's time now. */
  serverNow: OffersState['serverNow'];
  /** Reads the offers again, when the countdown reaches zero. */
  onExpire: () => void;
  /** The density: the pricing page's, or the studio's smaller one. */
  size: 'page' | 'compact';
}

/**
 * Renders the banner.
 *
 * @param props The component's props.
 * @returns The banner.
 */
export function PromoBanner({ offers, serverNow, onExpire, size }: PromoBannerProps) {
  const { banner } = offers;
  const { sentence, refused } = promotionSentence(offers, banner.promotion);
  return (
    <section className={cx('offer-banner', size === 'compact' && 'offer-banner-compact')} aria-label={banner.headline}>
      <div className="offer-banner-text">
        <p className="offer-banner-eyebrow">
          <span className="dot dot-live" aria-hidden="true" />
          {banner.headline}
        </p>
        <p className="offer-banner-title">
          {banner.up_to_percent > 0 ? `Save up to ${banner.up_to_percent}%` : banner.headline}
        </p>
        <p className="offer-banner-detail">
          {sentence}{' '}
          <a className="link whitespace-nowrap" href={offers.terms_url}>
            Offer terms
          </a>
        </p>
        {refused ? (
          <p className="offer-banner-refused">
            This offer is for new subscribers, and your account has had a plan, so your prices below are the
            regular ones.
          </p>
        ) : null}
      </div>
      <Countdown key={banner.ends_at} endsAt={banner.ends_at} serverNow={serverNow} onExpire={onExpire} />
    </section>
  );
}
