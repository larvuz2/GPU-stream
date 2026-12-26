/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The socials of the open project: the places its agent posts to, and the actions over them.
 *
 * A social belongs to the one project it was connected in, so the list is read for the project
 * open, and read again when another opens. What is held is held with the project it was read for,
 * so the list of the project opened before is never shown while the new one loads: until its own
 * reading lands, the new project's list is empty and loading, and a reading that lands for a
 * project no longer open is dropped. Each action names the project it acts in, and keeps the list
 * as the control plane answered it only while that project's list is the one held.
 *
 * Connecting through Discord's page comes back to the address it left from, as connecting GitHub
 * does (`returnAddress`), so the project it was connected in is the one open on return; the
 * studio is loaded afresh then, and reads that project's list with the new social in it.
 *
 * Instagram, TikTok, YouTube, and X ({@link HostedNetwork}) connect through a hosted sign-in page that
 * comes back the same way, but says only which network it came back from: what the person
 * connected there is the control plane's to read again (`syncSocials`), so the return is finished
 * by a sync, and what it connected is told from what the project had as the page left. That is kept
 * for the tab (`sessionStorage`) as the page leaves: the ids of the network's accounts that were
 * posting then, so an account the sync adds, or one it no longer marks as needing a reconnect, is
 * what the person just connected. A page that kept nothing (storage refused) compares with the
 * list as it reads on return instead. Such accounts can also be connected, lapse, or go on the
 * network's side while nobody looks (a sign-in finished without coming back), so where the server
 * offers a hosted network, or the project has an account of one, the project is synced once more,
 * quietly, as its list is first read; a failure there leaves the list as read. One sync runs at a
 * time per project, so a return's and the quiet one share it.
 *
 * The socials the person connected in their other projects are read only when asked for
 * (`elsewhere`, as the connect dialog opens), and adding some of them takes the project's list as
 * the control plane answers it, so they show among its socials at once.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  isMissing,
  type ControlPlane,
  type HostedNetwork,
  type Social,
  type SocialOffer,
  type SocialTest,
} from '../lib/api';
import { arrayOf, isRecord, isString } from '../lib/narrow';
import { connected, returnAddress, type Availability } from './useAccount';

/** The network whose socials connect without the hosted sign-in page, and take no sync. */
const DISCORD = 'discord';

/** The `sessionStorage` key that holds what a project had as the page left for a hosted sign-in page. */
const LEAVING_KEY = 'moody.socials.leaving';

/** What a project had of a network as the page left for its hosted sign-in page. */
interface Leaving {
  /** The project. */
  project: string;
  /** The network. */
  network: string;
  /** The ids of the network's accounts in the project that were posting, none needing a reconnect. */
  settled: string[];
}

/**
 * Checks a value into a {@link Leaving}.
 *
 * @param value The value, as read back from storage.
 * @returns Whether it is one.
 */
function isLeaving(value: unknown): value is Leaving {
  return isRecord(value) && isString(value.project) && isString(value.network) && arrayOf(isString)(value.settled);
}

/**
 * The ids of a network's accounts that are posting.
 *
 * @param list A project's socials.
 * @param network The network.
 * @returns The ids of its accounts that need no reconnect.
 */
function settledOf(list: readonly Social[], network: string): string[] {
  return list.filter((social) => social.network === network && social.needs_reconnect !== true).map((social) => social.id);
}

/**
 * Keeps for the tab what a project has of a network, as the page leaves for its sign-in page.
 *
 * @param leaving What it has.
 */
function keepLeaving(leaving: Leaving): void {
  try {
    window.sessionStorage.setItem(LEAVING_KEY, JSON.stringify(leaving));
  } catch {
    // Storage refused: the return compares with the list as it reads then.
  }
}

/**
 * Takes back, once, what a project had of a network as the page left.
 *
 * @param project The project.
 * @param network The network.
 * @returns The ids of its accounts that were posting, or `null` where nothing was kept for them.
 */
function takeLeaving(project: string, network: string): string[] | null {
  try {
    const raw = window.sessionStorage.getItem(LEAVING_KEY);
    window.sessionStorage.removeItem(LEAVING_KEY);
    const kept: unknown = raw === null ? null : JSON.parse(raw);
    return isLeaving(kept) && kept.project === project && kept.network === network ? kept.settled : null;
  } catch {
    return null;
  }
}

/**
 * Whether a project's socials include an account of a hosted network, which a sync reads again.
 *
 * @param list The socials.
 * @returns Whether any is not Discord's.
 */
function hasHosted(list: readonly Social[]): boolean {
  return list.some((social) => social.network !== DISCORD);
}

/**
 * Names the account or channel a social posts to, as the person knows it.
 *
 * @param social The social.
 * @returns An account's handle with its `@`, else the social's name.
 */
export function postsAs(social: Pick<Social, 'handle' | 'name'>): string {
  const handle = social.handle?.trim();
  if (handle === undefined || handle === '') {
    return social.name;
  }
  return handle.startsWith('@') ? handle : `@${handle}`;
}

/** The places a project's agent posts to, and the actions over them. */
export interface Socials {
  /** The project's socials, oldest first. */
  list: Social[];
  /** How far they have come. */
  availability: Availability;
  /** Connects the Discord channel of a webhook the person pasted, and lists it. Rejects with an `ApiError`. */
  connectWebhook: (url: string, name?: string) => Promise<Social>;
  /**
   * Sends the browser to Discord's page to pick a server and a channel, returning to the address it
   * left from. Rejects with an `ApiError`.
   */
  connectDiscord: () => Promise<void>;
  /**
   * Sends the browser to a network's hosted sign-in page, returning to the address it left from
   * with `?social=returned&network=`. Rejects with an `ApiError`.
   */
  connectHosted: (network: HostedNetwork) => Promise<void>;
  /**
   * Finishes a return from a network's hosted sign-in page: syncs the project's socials and
   * answers the accounts of that network the person connected or reconnected there, none where
   * they did not finish. Rejects with an `ApiError` where the sync failed.
   */
  finishReturn: (network: HostedNetwork) => Promise<Social[]>;
  /** Renames a social. Rejects with an `ApiError`. */
  rename: (id: string, name: string) => Promise<Social>;
  /** Posts a line to a social's channel saying it is connected. Rejects with an `ApiError`. */
  test: (id: string) => Promise<SocialTest>;
  /** Disconnects a social. Rejects with an `ApiError`. */
  disconnect: (id: string) => Promise<void>;
  /** Reads the socials the person connected in their other projects that this one has none like. Rejects with an `ApiError`. */
  elsewhere: () => Promise<SocialOffer[]>;
  /** Adds some of those to this project, by their identifiers, and lists them among its socials. Rejects with an `ApiError`. */
  addFromElsewhere: (ids: readonly string[]) => Promise<void>;
}

/** A project's socials as read, by the project they were read for. */
interface Held {
  /** The project. */
  projectId: string;
  /** Its socials. */
  list: Social[];
  /** How far they have come. */
  availability: Availability;
}

/**
 * Loads a project's socials.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param projectId The open project.
 * @param offersHosted Whether the server connects any {@link HostedNetwork}, which has the list
 *   synced as it is read.
 * @returns The socials.
 */
export function useSocials(client: ControlPlane | null, projectId: string, offersHosted: boolean): Socials {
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
  // The sync under way, shared by whoever asks for one of the same project meanwhile
  const syncing = useRef<{ projectId: string; run: Promise<Social[]> } | null>(null);

  /**
   * Syncs the open project's socials with the hosted networks, and holds the answer while that
   * project is the one shown.
   *
   * @returns The project's socials as synced.
   */
  const sync = useCallback((): Promise<Social[]> => {
    const running = syncing.current;
    if (running !== null && running.projectId === projectId) {
      return running.run;
    }
    const run = (async (): Promise<Social[]> => {
      const next = await connected(client).syncSocials(projectId);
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
    syncing.current = { projectId, run };
    return run;
  }, [client, projectId]);

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .socials(projectId)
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
  const read = held.projectId === projectId && held.availability === 'ready';
  const wantsSync = read && (offersHosted || hasHosted(held.list));
  useEffect(() => {
    if (!wantsSync || quietlySynced.current === projectId) {
      return;
    }
    quietlySynced.current = projectId;
    // Quietly: the list as read stays where the networks cannot be asked.
    sync().catch(() => undefined);
  }, [wantsSync, projectId, sync]);

  /**
   * Changes the list of a project, where it is still the one shown.
   *
   * @param of The project the change is for.
   * @param change What becomes of its list.
   */
  const amend = useCallback((of: string, change: (list: Social[]) => Social[]): void => {
    setHeld((previous) => (previous.projectId === of ? { ...previous, list: change(previous.list) } : previous));
  }, []);

  /**
   * Takes a social as the control plane answered it, in place of the one held, or last.
   *
   * @param of The project it was answered for.
   * @param social The social.
   */
  const keep = useCallback(
    (of: string, social: Social): void => {
      amend(of, (list) =>
        list.some((other) => other.id === social.id)
          ? list.map((other) => (other.id === social.id ? social : other))
          : [...list, social],
      );
    },
    [amend],
  );

  const connectWebhook = useCallback(
    async (url: string, name?: string): Promise<Social> => {
      const social = await connected(client).connectDiscordWebhook(projectId, url, name);
      keep(projectId, social);
      return social;
    },
    [client, projectId, keep],
  );

  const connectDiscord = useCallback(async (): Promise<void> => {
    window.location.assign(await connected(client).connectDiscord(projectId, returnAddress()));
  }, [client, projectId]);

  const connectHosted = useCallback(
    async (network: HostedNetwork): Promise<void> => {
      const url = await connected(client).connectHostedSocial(projectId, network, returnAddress());
      const shown = latest.current;
      keepLeaving({
        project: projectId,
        network,
        settled: shown.projectId === projectId ? settledOf(shown.list, network) : [],
      });
      window.location.assign(url);
    },
    [client, projectId],
  );

  const finishReturn = useCallback(
    async (network: HostedNetwork): Promise<Social[]> => {
      const shown = latest.current;
      const settled =
        takeLeaving(projectId, network) ?? (shown.projectId === projectId ? settledOf(shown.list, network) : []);
      const next = await sync();
      return next.filter(
        (social) => social.network === network && social.needs_reconnect !== true && !settled.includes(social.id),
      );
    },
    [projectId, sync],
  );

  const rename = useCallback(
    async (id: string, name: string): Promise<Social> => {
      const social = await connected(client).renameSocial(projectId, id, name);
      keep(projectId, social);
      return social;
    },
    [client, projectId, keep],
  );

  const test = useCallback(
    async (id: string): Promise<SocialTest> => {
      const tested = await connected(client).testSocial(projectId, id);
      keep(projectId, tested.social);
      return tested;
    },
    [client, projectId, keep],
  );

  const disconnect = useCallback(
    async (id: string): Promise<void> => {
      await connected(client).disconnectSocial(projectId, id);
      amend(projectId, (list) => list.filter((social) => social.id !== id));
    },
    [client, projectId, amend],
  );

  const elsewhere = useCallback(
    (): Promise<SocialOffer[]> => connected(client).socialsElsewhere(projectId),
    [client, projectId],
  );

  const addFromElsewhere = useCallback(
    async (ids: readonly string[]): Promise<void> => {
      const { socials } = await connected(client).addSocialsFromElsewhere(projectId, ids);
      setHeld((previous) => (previous.projectId === projectId ? { projectId, list: socials, availability: 'ready' } : previous));
    },
    [client, projectId],
  );

  const mine = held.projectId === projectId;
  return {
    list: mine ? held.list : [],
    availability: mine ? held.availability : client === null ? 'offline' : 'loading',
    connectWebhook,
    connectDiscord,
    connectHosted,
    finishReturn,
    rename,
    test,
    disconnect,
    elsewhere,
    addFromElsewhere,
  };
}
