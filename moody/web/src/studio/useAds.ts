/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ad accounts of the open project: the Meta Ads and Google Ads accounts its agent reads and
 * manages campaigns on, and the actions over them.
 *
 * They are kept as the project's socials are (`useSocials.ts`), and apart from them: read for the
 * project open, held with the project they were read for, so another project's never show while
 * the new one loads, and changed by an action only while that project's list is the one held.
 *
 * Every platform connects through the ads service's hosted page (Pipeboard), where the person signs
 * in with Facebook or Google and picks the accounts to share. It opens in another tab, within the
 * press that asks for it, so no pop-up blocker takes it for a pop-up; what was connected there is
 * the control plane's to read (`syncAds`), and {@link Ads.finish} reads it for that platform alone.
 * What the person connected is told from what the project had as the sign-in began: the ids of the
 * platform's accounts that were reachable then, so an account the sync adds, or one it no longer
 * marks as needing a reconnect, is what they just connected. The page that waits holds those ids
 * (`useAdConnect.ts`), and they are kept for the tab too (`sessionStorage`), which the other tab
 * starts with a copy of, for where the ads service brings the person back to the studio
 * (`?ads=returned&platform=`); a page that has none compares with the list as it reads instead.
 *
 * An account can also lapse on the platform's side while nobody looks, so a project that has any is
 * synced once more, quietly, as its list is first read, which asks only the platforms it has
 * accounts of; a failure there leaves the list as read. A project with none is not: nothing there
 * can have lapsed. Nor is one whose return is being finished then. A sync runs after the one before
 * it, so an older answer never replaces a newer, and one asked for while the same is under way
 * shares it.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { isMissing, type AdAccount, type AdPlatform, type ControlPlane } from '../lib/api';
import { arrayOf, isRecord, isString } from '../lib/narrow';
import { ADS_SERVICE, freshOf, settledOf, type AdSignIn } from './adConnect';
import { openMintedTab } from './present';
import { connected, returnAddress, type Availability } from './useAccount';

/** The `sessionStorage` key that holds what a project had of a platform as its sign-in began. */
const LEAVING_KEY = 'moody.ads.leaving';

/** What a project had of a platform as its sign-in began. */
interface Leaving {
  /** The project. */
  project: string;
  /** The platform. */
  platform: string;
  /** The ids of the platform's accounts in the project that were reachable, none needing a reconnect. */
  settled: string[];
}

/**
 * Checks a value into a {@link Leaving}.
 *
 * @param value The value, as read back from storage.
 * @returns Whether it is one.
 */
function isLeaving(value: unknown): value is Leaving {
  return isRecord(value) && isString(value.project) && isString(value.platform) && arrayOf(isString)(value.settled);
}

/**
 * Takes back, once, what a project had of a platform as its sign-in began.
 *
 * @param project The project.
 * @param platform The platform.
 * @returns The ids of its accounts that were reachable, or `null` where nothing was kept for them.
 */
function takeLeaving(project: string, platform: AdPlatform): string[] | null {
  try {
    const raw = window.sessionStorage.getItem(LEAVING_KEY);
    window.sessionStorage.removeItem(LEAVING_KEY);
    const kept: unknown = raw === null ? null : JSON.parse(raw);
    return isLeaving(kept) && kept.project === project && kept.platform === platform ? kept.settled : null;
  } catch {
    return null;
  }
}

/** The ad accounts a project's agent manages, and the actions over them. */
export interface Ads {
  /** The project's ad accounts, oldest first. */
  list: AdAccount[];
  /** How far they have come. */
  availability: Availability;
  /**
   * Opens the ads service's hosted page for a platform in another tab, which has to be called within
   * a press, and answers the sign-in to wait on. Rejects with an `ApiError`, the tab closed.
   */
  connect: (platform: AdPlatform) => Promise<AdSignIn>;
  /**
   * Reads what the person connected on a platform: syncs it and answers its accounts connected or
   * reconnected since `settled`, or since what the tab kept where none is given; none where they did
   * not finish. Rejects with an `ApiError` where the sync failed.
   */
  finish: (platform: AdPlatform, settled?: readonly string[]) => Promise<AdAccount[]>;
  /** Forgets an ad account. Rejects with an `ApiError`. */
  disconnect: (id: string) => Promise<void>;
}

/** A project's ad accounts as read, by the project they were read for. */
interface Held {
  /** The project. */
  projectId: string;
  /** Its ad accounts. */
  list: AdAccount[];
  /** How far they have come. */
  availability: Availability;
}

/**
 * Loads a project's ad accounts.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param projectId The open project.
 * @returns The ad accounts.
 */
export function useAds(client: ControlPlane | null, projectId: string): Ads {
  const [held, setHeld] = useState<Held>(() => ({
    projectId,
    list: [],
    availability: client === null ? 'offline' : 'loading',
  }));

  // The list as last drawn, which a return without a kept list compares with
  const latest = useRef(held);
  useEffect(() => {
    latest.current = held;
  }, [held]);
  // The last sync asked for, while it is under way
  const syncing = useRef<{ projectId: string; platform: AdPlatform | undefined; run: Promise<AdAccount[]> } | null>(null);

  /**
   * Syncs the open project's ad accounts with the ads service, and holds the answer while that
   * project is the one shown.
   *
   * @param platform The platform just connected, or none for every one the project has accounts of.
   * @returns The project's ad accounts as synced.
   */
  const sync = useCallback((platform?: AdPlatform): Promise<AdAccount[]> => {
    const running = syncing.current;
    if (running !== null && running.projectId === projectId && running.platform === platform) {
      return running.run;
    }
    const run = (async (): Promise<AdAccount[]> => {
      await running?.run.catch(() => undefined);
      const next = await connected(client).syncAds(projectId, platform);
      setHeld((previous) =>
        previous.projectId === projectId ? { projectId, list: next, availability: 'ready' } : previous,
      );
      return next;
    })();
    /** Lets the next sync run, once this one has landed either way. */
    const settle = (): void => {
      if (syncing.current?.run === run) {
        syncing.current = null;
      }
    };
    run.then(settle, settle);
    syncing.current = { projectId, platform, run };
    return run;
  }, [client, projectId]);

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .ads(projectId)
      .then((next) => {
        if (current) {
          setHeld({ projectId, list: next, availability: 'ready' });
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setHeld({ projectId, list: [], availability: isMissing(failure) ? 'missing' : 'failed' });
        }
      });
    return () => {
      current = false;
    };
  }, [client, projectId]);

  // The project whose list was last synced quietly as it was read
  const quietlySynced = useRef<string | null>(null);
  const wantsSync = held.projectId === projectId && held.availability === 'ready' && held.list.length > 0;
  useEffect(() => {
    if (!wantsSync || quietlySynced.current === projectId) {
      return;
    }
    quietlySynced.current = projectId;
    if (syncing.current?.projectId === projectId) {
      return;
    }
    // Quietly: the list as read stays where the ads service cannot be asked.
    sync().catch(() => undefined);
  }, [wantsSync, projectId, sync]);

  const connect = useCallback(
    async (platform: AdPlatform): Promise<AdSignIn> => {
      const shown = latest.current;
      const settled = shown.projectId === projectId ? settledOf(shown.list, platform) : [];
      const leaving: Leaving = { project: projectId, platform, settled };
      try {
        // Before the tab opens, which starts with a copy of this one's storage.
        window.sessionStorage.setItem(LEAVING_KEY, JSON.stringify(leaving));
      } catch {
        // Storage refused: a return there compares with the list as it reads then.
      }
      const blocked = await openMintedTab(
        () => connected(client).connectAd(projectId, platform, returnAddress()),
        ADS_SERVICE,
      );
      return { platform, settled, blocked };
    },
    [client, projectId],
  );

  const finish = useCallback(
    async (platform: AdPlatform, settled?: readonly string[]): Promise<AdAccount[]> => {
      const shown = latest.current;
      const kept = takeLeaving(projectId, platform);
      const before = settled ?? kept ?? (shown.projectId === projectId ? settledOf(shown.list, platform) : []);
      return freshOf(await sync(platform), platform, before);
    },
    [projectId, sync],
  );

  const disconnect = useCallback(
    async (id: string): Promise<void> => {
      await connected(client).disconnectAd(projectId, id);
      setHeld((previous) =>
        previous.projectId === projectId
          ? { ...previous, list: previous.list.filter((account) => account.id !== id) }
          : previous,
      );
    },
    [client, projectId],
  );

  const mine = held.projectId === projectId;
  return {
    list: mine ? held.list : [],
    availability: mine ? held.availability : client === null ? 'offline' : 'loading',
    connect,
    finish,
    disconnect,
  };
}
