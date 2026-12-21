/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The reading of the socials the person connected in their other projects, as the connect dialog
 * offers them to this one (`ControlPlane.socialsElsewhere`).
 *
 * A Discord channel is added as it is (`copy`), so the dialog adds it in one press and adds every
 * such channel with one more; an account of a hosted network is signed in to again for this project
 * (`sign-in`), so it is never among those Add all adds. An offer added leaves the list at once, and
 * an account signed in to leaves with the page.
 * @module
 */
import type { SocialOffer } from '../lib/api';

/**
 * The offers the dialog adds in one press, without leaving the page.
 *
 * @param offers The offers.
 * @returns The Discord channels among them, in their order.
 */
export function copyable(offers: readonly SocialOffer[]): SocialOffer[] {
  return offers.filter((offer) => offer.way === 'copy');
}

/**
 * The offers left once some were added.
 *
 * @param offers The offers.
 * @param added The identifiers of those added.
 * @returns The others, in their order.
 */
export function withoutAdded(offers: readonly SocialOffer[], added: readonly string[]): SocialOffer[] {
  return offers.filter((offer) => !added.includes(offer.id));
}

/**
 * What an offer's row says: what it posts as, and where.
 *
 * @param offer The offer.
 * @returns Its title (an account's handle with its `@`, else the person's name for it) and the
 *   line under it: a Discord channel's server where Discord named it, else `null`.
 */
export function offerLines(offer: SocialOffer): { title: string; detail: string | null } {
  const handle = offer.handle?.trim() ?? '';
  if (handle !== '') {
    return { title: handle.startsWith('@') ? handle : `@${handle}`, detail: null };
  }
  const server = offer.server?.trim() ?? '';
  return { title: offer.name, detail: server === '' || server === offer.name ? null : server };
}
