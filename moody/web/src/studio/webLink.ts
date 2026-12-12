/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * An Unreal project's link for the browser as the studio holds it: one reading of the project's
 * link route (`GET /v1/projects/{id}/web`) shared by every view of it on the page, the Screen's
 * Share popover (`ShareGame.tsx`) and the Game view (`UnrealBoard.tsx`), so a publish started in
 * one shows in the other at once.
 *
 * The reading is kept per {@link WebLinkCalls} object, which the workspace makes once for its
 * project, so another project starts with nothing read. A view that wants it kept current watches
 * it ({@link useWebLink}): while a publish is under way it is read again every {@link POLL_MS},
 * and a view that shows the publish state at rest (the Game view) has it read every
 * {@link IDLE_POLL_MS} too, since the agent's turn publishes again on its own. Nothing is read
 * while the tab is out of sight, and a read asked for while another is in flight takes that one's
 * answer, so two views watching together read once. The times a view shows are counted on the
 * control plane's clock (`now`), whose distance from the page's is kept with the reading.
 *
 * A publish, and a link made again, take the game out of Moody, so they ask for the person's
 * agreement to Epic's license first ({@link runWebCall}); playing a link that exists asks nothing.
 * @module
 */
import { useCallback, useEffect, useSyncExternalStore } from 'react';
import { ApiError, TURN_RUNNING, type GameShare, type WebRead } from '../lib/api';
import { describeError } from './messages';
import type { UnrealGate } from './unrealGate';

/** How often an Unreal project's link is read again while a publish of it is under way. */
export const POLL_MS = 5000;

/** How often the Game view reads the link again while nothing is being published. */
const IDLE_POLL_MS = 30_000;

/**
 * How many times one call asks for the agreement to Epic's license after the control plane refused
 * it for want of that agreement; past that, the refusal's own sentence is shown.
 */
const LICENSE_ASKS = 2;

/** What an Unreal project's Share and Game view ask of the control plane, for the project on screen. */
export interface WebLinkCalls {
  /** Reads where the project's publish for the browser and its link stand. */
  read: () => Promise<WebRead>;
  /** Starts a publish, or leaves the one under way to run, and answers as `read` does. */
  publish: () => Promise<WebRead>;
  /** Makes the link again after it was stopped, for the publish there is. */
  share: () => Promise<GameShare>;
  /** Stops the link. */
  stop: () => Promise<void>;
}

/** The last answer of the link route, with how far the control plane's clock is ahead of this page's. */
export interface WebLinkRead {
  /** The answer. */
  web: WebRead;
  /** The control plane's clock less this page's, in milliseconds. */
  skew: number;
}

/** One project's reading, shared by the views of it. */
interface WebLinkStore {
  /** The last answer, or `null` before one arrived. */
  read: WebLinkRead | null;
  /** The read in flight, which a read asked for meanwhile waits on. */
  inFlight: Promise<void> | null;
  /** What is told of each change. */
  listeners: Set<() => void>;
}

/** The readings, by the calls of their project. */
const stores = new WeakMap<WebLinkCalls, WebLinkStore>();

/**
 * The reading of a project's link, made empty the first time its calls ask.
 *
 * @param calls The project's calls.
 * @returns Its store.
 */
function storeOf(calls: WebLinkCalls): WebLinkStore {
  let store = stores.get(calls);
  if (store === undefined) {
    store = { read: null, inFlight: null, listeners: new Set() };
    stores.set(calls, store);
  }
  return store;
}

/**
 * Keeps an answer as the reading, and tells the views.
 *
 * @param store The reading.
 * @param read The new reading.
 */
function keep(store: WebLinkStore, read: WebLinkRead | null): void {
  store.read = read;
  for (const listener of store.listeners) {
    listener();
  }
}

/**
 * Keeps an answer of the link route as a project's reading.
 *
 * @param calls The project's calls.
 * @param answer The answer.
 */
function keepAnswer(calls: WebLinkCalls, answer: WebRead): void {
  keep(storeOf(calls), { web: answer, skew: answer.now * 1000 - Date.now() });
}

/**
 * Reads a project's link again, or waits on the read in flight.
 *
 * @param calls The project's calls.
 * @returns When the reading is kept.
 * @throws What the read failed with.
 */
function reread(calls: WebLinkCalls): Promise<void> {
  const store = storeOf(calls);
  store.inFlight ??= calls
    .read()
    .then((answer) => {
      keepAnswer(calls, answer);
    })
    .finally(() => {
      store.inFlight = null;
    });
  return store.inFlight;
}

/** What a view of an Unreal project's link holds and can do. */
export interface WebLink {
  /** The last answer, or `null` before one arrived. */
  read: WebLinkRead | null;
  /**
   * Reads the link again, or waits on the read in flight.
   *
   * @throws What the read failed with.
   */
  refresh: () => Promise<void>;
  /** Keeps an answer a call returned as the reading. */
  take: (answer: WebRead) => void;
  /** Changes the link the reading holds, keeping the rest: a new identifier, or `null` once stopped. */
  withShare: (share: string | null) => void;
}

/**
 * Follows whether the tab is seen.
 *
 * @returns Whether the document is visible now.
 */
export function usePageVisible(): boolean {
  return useSyncExternalStore(
    (changed) => {
      document.addEventListener('visibilitychange', changed);
      return () => {
        document.removeEventListener('visibilitychange', changed);
      };
    },
    () => document.visibilityState === 'visible',
  );
}

/**
 * Reads a project's link, shared with every other view of it, and keeps it current while watched.
 *
 * @param calls The project's calls, one object for the project.
 * @param watch `never` for a view that reads only when asked, `building` for one that reads again
 *   while a publish is under way, and `always` for one that also reads at rest, every
 *   {@link IDLE_POLL_MS}.
 * @returns The reading and what changes it.
 */
export function useWebLink(calls: WebLinkCalls, watch: 'never' | 'building' | 'always'): WebLink {
  const store = storeOf(calls);
  const read = useSyncExternalStore(
    (changed) => {
      store.listeners.add(changed);
      return () => {
        store.listeners.delete(changed);
      };
    },
    () => store.read,
  );
  const visible = usePageVisible();
  const building = read?.web.build?.state === 'building';

  const take = useCallback(
    (answer: WebRead): void => {
      keepAnswer(calls, answer);
    },
    [calls],
  );
  const refresh = useCallback((): Promise<void> => reread(calls), [calls]);
  const withShare = useCallback(
    (share: string | null): void => {
      const reading = storeOf(calls);
      const last = reading.read;
      if (last !== null) {
        keep(reading, { ...last, web: { ...last.web, share } });
      }
    },
    [calls],
  );

  const every = !visible || watch === 'never' ? null : building ? POLL_MS : watch === 'always' ? IDLE_POLL_MS : null;
  useEffect(() => {
    if (every === null) {
      return;
    }
    const timer = window.setInterval(() => {
      refresh().catch(() => {
        // A read that fails while watched leaves the last one shown; the next tick tries again.
      });
    }, every);
    return () => {
      window.clearInterval(timer);
    };
  }, [every, refresh]);

  return { read, refresh, take, withShare };
}

/**
 * Words why a call of the link failed.
 *
 * @param failure What the call threw.
 * @returns The control plane's own sentence for a refusal of the state the project is in (its
 *   machine is off, say), else the studio's usual words.
 */
export function refusal(failure: unknown): string {
  return failure instanceof ApiError && failure.status === TURN_RUNNING ? failure.message : describeError(failure);
}

/**
 * Runs one call of the link, asking for the agreement to Epic's license first where it needs it.
 *
 * @param gate The studio's gate for the steps that need Epic's license.
 * @param call The call, which answers what the views show next, or `null` for nothing new.
 * @param licensed Whether the call takes the game out of Moody (a publish, or the link made
 *   again), which asks for the agreement first where the person has not given it, and again where
 *   the control plane refuses the call for want of it, up to {@link LICENSE_ASKS} times.
 * @returns The call's answer, `null` where it answered nothing, or `undefined` where the person
 *   declined the agreement and nothing ran.
 * @throws What the call failed with, past the asks.
 */
export async function runWebCall(
  gate: UnrealGate,
  call: () => Promise<WebRead | null>,
  licensed: boolean,
): Promise<WebRead | null | undefined> {
  if (licensed && !(await gate.agree())) {
    return undefined;
  }
  for (let asked = 0; ; asked += 1) {
    try {
      return await call();
    } catch (failure) {
      if (!(licensed && asked < LICENSE_ASKS && (await gate.refused(failure)))) {
        throw failure;
      }
    }
  }
}
