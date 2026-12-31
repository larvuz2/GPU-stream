/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Reading the offers in the studio: through its control plane, signed in, so the answer marks the
 * account's plan, says when a switch takes effect, and whether a promotion is open to it.
 *
 * A control plane from before the offers answers the route with 404; it sells the catalog's plans
 * monthly, so that is what is shown ({@link catalogOffers}), and a checkout of one still works
 * there, since such a control plane reads only the plan of the order.
 * @module
 */
import { useMemo } from 'react';
import { isMissing, type ControlPlane } from '../../lib/api';
import { catalog } from '../../lib/catalog';
import { catalogOffers, type OffersSource, type OffersState } from '../../lib/offers';
import { useOffers } from '../../lib/useOffers';

/**
 * Reads the offers through the studio's control plane, with the account's fields.
 *
 * @param client The control plane, or `null`.
 * @returns The offers and their state.
 */
export function useStudioOffers(client: ControlPlane | null): OffersState {
  const source = useMemo<OffersSource | null>(
    () =>
      client === null
        ? null
        : async () => {
            try {
              return await client.offers();
            } catch (failure) {
              if (isMissing(failure)) {
                return catalogOffers(catalog.plans, new Date().toISOString());
              }
              throw failure;
            }
          },
    [client],
  );
  return useOffers(source);
}

