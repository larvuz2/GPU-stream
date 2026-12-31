/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The hook every page reads the offers through, apart from `offers.ts` so that what is offered and
 * its guards, which the control plane's client checks answers with, carry no React.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { Offers, OffersSource, OffersState } from './offers';

/**
 * Reads the offers for a page and keeps them current.
 *
 * The first render has nothing (so a prerendered page hydrates the markup it was written with), and
 * the read starts once the page is mounted. Each answer stamps the skew between the control plane's
 * clock and this device's, which {@link OffersState.serverNow} applies. A failed read keeps the
 * last answer and says why; {@link OffersState.refresh} reads again, which is also what a countdown
 * calls at zero and what a checkout refused with 412 calls.
 *
 * @param source How the page reads them: the studio's control plane (`ControlPlane.offers`), or
 *   `publicOffersSource` (`offers.ts`) on a public page; `null` reads nothing. It is read again whenever it
 *   changes, so a caller keeps it stable (`useMemo`).
 * @returns The offers and their state.
 */
export function useOffers(source: OffersSource | null): OffersState {
  const [offers, setOffers] = useState<Offers | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [reads, setReads] = useState(0);
  const request = useMemo(() => ({ source, reads }), [source, reads]);
  const [answered, setAnswered] = useState<object | null>(null);
  const skew = useRef(0);

  useEffect(() => {
    const read = request.source;
    if (read === null) {
      return;
    }
    let live = true;
    read().then(
      (answer) => {
        if (!live) {
          return;
        }
        skew.current = Date.parse(answer.now) - Date.now();
        setOffers(answer);
        setError(null);
        setAnswered(request);
      },
      (failure: unknown) => {
        if (!live) {
          return;
        }
        setError(failure);
        setAnswered(request);
      },
    );
    return () => {
      live = false;
    };
  }, [request]);

  const serverNow = useCallback(() => Date.now() + skew.current, []);
  const refresh = useCallback(() => {
    setReads((count) => count + 1);
  }, []);
  const loading = source !== null && answered !== request;

  return { offers, error, loading, serverNow, refresh };
}
