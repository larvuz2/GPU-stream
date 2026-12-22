/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Connecting an ad platform, from the press that opens the sign-in to what it connected: one state
 * for the open project ({@link AdArrival}), which the connect dialog draws while it is open and the
 * Socials panel once it is closed (`AdArrival.tsx`), so closing the dialog loses nothing.
 *
 * The sign-in opens in another tab and this page waits. It checks once by itself when the person is
 * back (`whenBack` in `adConnect.ts`) and otherwise on their press. Where the ads service brings
 * them back to the studio instead (`?ads=returned&platform=`), that page starts out checking. A
 * check that could not be made keeps the server's reason, apart from one that found nothing new.
 * @module
 */
import { useCallback, useEffect, useState } from 'react';
import type { AdPlatform } from '../lib/api';
import { arrivedWith, thisPage, whenBack, type AdArrival } from './adConnect';
import type { Ads } from './useAds';

/** Connecting an ad platform, and the actions over it. */
export interface AdConnect {
  /** Where it has come to, or `null` where nothing is being connected. */
  arrival: AdArrival | null;
  /** Opens a platform's sign-in in another tab, which has to be called within a press, and waits for it. Rejects with an `ApiError`. */
  open: (platform: AdPlatform) => Promise<void>;
  /** Says the person followed the sign-in page's link, where the browser had kept its tab from opening. */
  followed: () => void;
  /** Reads what was connected. */
  check: () => void;
  /** Puts it away. */
  dismiss: () => void;
}

/**
 * Follows the connecting of an ad platform in the open project.
 *
 * @param ads The project's ad accounts.
 * @param returned The platform the ads service brought the person back from as the page opened, if any.
 * @returns Where it has come to, and the actions.
 */
export function useAdConnect(ads: Ads, returned: AdPlatform | null): AdConnect {
  const [arrival, setArrival] = useState<AdArrival | null>(() =>
    returned === null ? null : { platform: returned, phase: 'checking', signIn: null },
  );
  const { connect, finish } = ads;
  const ready = ads.availability === 'ready';

  useEffect(() => {
    if (arrival?.phase !== 'checking' || !ready) {
      return;
    }
    const { platform, signIn } = arrival;
    /**
     * Shows what the check came to, unless it was put away or begun again meanwhile.
     *
     * @param next The outcome.
     */
    const land = (next: AdArrival): void => {
      setArrival((previous) => (previous === arrival ? next : previous));
    };
    finish(platform, signIn?.settled).then(
      (fresh) => {
        land(arrivedWith(platform, fresh, signIn));
      },
      (error: unknown) => {
        land({ platform, phase: 'failed', error, signIn });
      },
    );
  }, [arrival, ready, finish]);

  const check = useCallback((): void => {
    setArrival((previous) =>
      previous === null || previous.phase === 'connected' || previous.phase === 'checking'
        ? previous
        : { platform: previous.platform, phase: 'checking', signIn: previous.signIn },
    );
  }, []);

  const away = arrival?.phase === 'waiting' && arrival.signIn.blocked === null;
  useEffect(() => (away ? whenBack(thisPage, check) : undefined), [away, check]);

  const open = useCallback(
    async (platform: AdPlatform): Promise<void> => {
      const signIn = await connect(platform);
      setArrival({ platform, phase: 'waiting', signIn });
    },
    [connect],
  );

  const followed = useCallback((): void => {
    setArrival((previous) =>
      previous?.phase === 'waiting' ? { ...previous, signIn: { ...previous.signIn, blocked: null } } : previous,
    );
  }, []);

  const dismiss = useCallback((): void => {
    setArrival(null);
  }, []);

  return { arrival, open, followed, check, dismiss };
}
