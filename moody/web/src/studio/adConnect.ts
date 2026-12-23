/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What connecting an ad platform comes to, apart from the page that draws it (`useAdConnect.ts`,
 * `AdArrival.tsx`): which platforms the person can connect, the sign-in the page waits on, what it found, which accounts the person just
 * connected, and when they are back from the other tab.
 *
 * The sign-in is on a page of the ads service's in a tab of its own, and nothing tells this page
 * how it went, so the page asks the control plane to look once the person is back. A look may count
 * against the few the ads service allows a week, so nothing looks on a timer: {@link whenBack} calls
 * once, the first time the page is in front again after it was left, and after that the person's own
 * press does.
 * @module
 */
import type { AdAccount, AdPlatform, Health, Me } from '../lib/api';

/** The ads service whose hosted page connects an ad platform, as the person is told its name. */
export const ADS_SERVICE = 'Pipeboard';

/**
 * The ways the person can connect each ad platform: the deployment's, where ads are for their
 * account.
 *
 * A deployment may keep ads to its own team, which its health, the same for everyone, cannot say
 * and the account does. Until both are read there are none, so a person ads are not for never sees
 * a platform offered and taken away.
 *
 * @param health What the control plane can do, or `null` until it answers.
 * @param me The person's account, or `null` until it is read.
 * @returns The ways, by platform; none where ads are not for the person.
 */
export function adWaysFor(health: Pick<Health, 'ads'> | null, me: Pick<Me, 'ads_open'> | null): Health['ads'] {
  return health !== null && me?.ads_open === true ? health.ads : {};
}

/** A sign-in to an ad platform under way in another tab. */
export interface AdSignIn {
  /** The platform. */
  platform: AdPlatform;
  /** The ids of the platform's accounts the project could reach as the sign-in began. */
  settled: readonly string[];
  /** The sign-in page, where the browser kept its tab from opening and the person has yet to follow it, else `null`. */
  blocked: string | null;
}

/** Where connecting an ad platform has come to. `signIn` is `null` where the ads service brought the person back to this page. */
export type AdArrival =
  /** The person is signing in, in another tab. */
  | { platform: AdPlatform; phase: 'waiting'; signIn: AdSignIn }
  /** The platform's accounts are being read. */
  | { platform: AdPlatform; phase: 'checking'; signIn: AdSignIn | null }
  /** These accounts were connected or reconnected, `first` among them. */
  | { platform: AdPlatform; phase: 'connected'; first: AdAccount; fresh: AdAccount[] }
  /** The platform was read, and has no account the project did not. */
  | { platform: AdPlatform; phase: 'nothing'; signIn: AdSignIn | null }
  /** The platform could not be read, for this reason. */
  | { platform: AdPlatform; phase: 'failed'; error: unknown; signIn: AdSignIn | null };

/**
 * The ids of a platform's accounts that are reachable.
 *
 * @param list A project's ad accounts.
 * @param platform The platform.
 * @returns The ids of its accounts that need no reconnect.
 */
export function settledOf(list: readonly AdAccount[], platform: AdPlatform): string[] {
  return list.filter((account) => account.platform === platform && !account.needs_reconnect).map((account) => account.id);
}

/**
 * The accounts of a platform the person just connected or reconnected.
 *
 * @param list A project's ad accounts, as synced.
 * @param platform The platform.
 * @param settled The ids of its accounts that were reachable before.
 * @returns Those reachable now that were not.
 */
export function freshOf(list: readonly AdAccount[], platform: AdPlatform, settled: readonly string[]): AdAccount[] {
  return list.filter(
    (account) => account.platform === platform && !account.needs_reconnect && !settled.includes(account.id),
  );
}

/**
 * What a sync came to.
 *
 * @param platform The platform synced.
 * @param fresh The accounts of it just connected.
 * @param signIn The sign-in the page waited on, if any.
 * @returns The outcome.
 */
export function arrivedWith(platform: AdPlatform, fresh: AdAccount[], signIn: AdSignIn | null): AdArrival {
  const [first] = fresh;
  return first === undefined ? { platform, phase: 'nothing', signIn } : { platform, phase: 'connected', first, fresh };
}

/**
 * What an ad account is called: its name on the platform, else its id there.
 *
 * @param account The ad account.
 * @returns The name.
 */
export function adName(account: AdAccount): string {
  return account.name.trim() === '' ? account.external_id : account.name;
}

/** Whether a page is in front of the person, and word of when that changes. */
export interface Presence {
  /** Whether the page is shown and has the focus. */
  present: () => boolean;
  /** Calls back whenever that may have changed; the function returned stops it. */
  watch: (changed: () => void) => () => void;
}

/** This page's {@link Presence}: its visibility, which a phone's tabs change, and its window's focus, which a second window takes. */
export const thisPage: Presence = {
  present: () => !document.hidden && document.hasFocus(),
  watch: (changed) => {
    window.addEventListener('focus', changed);
    window.addEventListener('blur', changed);
    document.addEventListener('visibilitychange', changed);
    return () => {
      window.removeEventListener('focus', changed);
      window.removeEventListener('blur', changed);
      document.removeEventListener('visibilitychange', changed);
    };
  },
};

/**
 * Calls once, the first time a page is in front again after it was left. A page already left as this
 * is called counts as left.
 *
 * @param page The page.
 * @param back What to call.
 * @returns Stops waiting.
 */
export function whenBack(page: Presence, back: () => void): () => void {
  let left = !page.present();
  const stop = page.watch(() => {
    if (!page.present()) {
      left = true;
    } else if (left) {
      stop();
      back();
    }
  });
  return stop;
}
