/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Who may open each published page of a project, as the studio holds it for the viewer's button
 * (`SharePage.tsx`): one reading per page of `/v1/projects/{id}/pages/{name}/share`, and the changes
 * of it.
 *
 * The readings are kept per {@link PageShareCalls} object, which the workspace makes once for its
 * project, so a page opened again shows at once what is known of it, and another project starts
 * with nothing read. What is said of a page is never guessed: it is unknown until a read answers,
 * a read that failed is asked again while a view watches ({@link usePageShare}), and a 404 means
 * there is nothing to offer (a control plane from before public pages, or a page whose library
 * entry is gone).
 *
 * Each answer belongs to the page it was asked for, whatever the viewer shows by then. A change
 * settles the page's state by its own answer, so a read that was under way as it started is
 * dropped, and after one that failed, which may still have reached the control plane, the page is
 * read again.
 * @module
 */
import { useCallback, useEffect, useSyncExternalStore } from 'react';
import { isMissing, type PageShare } from '../lib/api';
import { usePageVisible } from './webLink';

/** How often a page whose read failed is read again while it is watched. */
const RETRY_MS = 5000;

/** What the viewer's button asks of the control plane, for the project on screen, by a page's name. */
export interface PageShareCalls {
  /** Reads whether the page is private or public. */
  read: (name: string) => Promise<PageShare>;
  /** Makes the page's link, or answers the one there is. */
  share: (name: string) => Promise<PageShare>;
  /** Ends the page's link. */
  stop: (name: string) => Promise<void>;
}

/**
 * Who may open a page, as far as it is known: not yet, not something this control plane offers for
 * it, or its link's identifier, `null` while it is private.
 */
export type PageSharing = { kind: 'unknown' } | { kind: 'unoffered' } | { kind: 'known'; share: string | null };

/** One page's state. */
export interface PageShareState {
  /** Who may open it. */
  sharing: PageSharing;
  /** Whether a change of it is under way. */
  changing: boolean;
  /** Whether the last read of it failed, so it is worth asking again. */
  failed: boolean;
}

/** One page's reading, shared by the views of it. */
interface Entry {
  /** What is shown of it. */
  state: PageShareState;
  /** Raised by each change, which makes the answers of earlier reads stale. */
  generation: number;
  /** The read under way, which a read asked for meanwhile waits on. */
  reading: Promise<void> | null;
  /** What is told of each change of the state. */
  listeners: Set<() => void>;
}

/** The readings, by the calls of their project and the page's name. */
const stores = new WeakMap<PageShareCalls, Map<string, Entry>>();

/**
 * The reading of a page, made unknown the first time it is asked for.
 *
 * @param calls The project's calls.
 * @param name The page's name.
 * @returns Its entry.
 */
function entryOf(calls: PageShareCalls, name: string): Entry {
  let pages = stores.get(calls);
  if (pages === undefined) {
    pages = new Map();
    stores.set(calls, pages);
  }
  let entry = pages.get(name);
  if (entry === undefined) {
    entry = { state: { sharing: { kind: 'unknown' }, changing: false, failed: false }, generation: 0, reading: null, listeners: new Set() };
    pages.set(name, entry);
  }
  return entry;
}

/**
 * Keeps a page's new state and tells its views.
 *
 * @param entry The page's reading.
 * @param changes What changed of its state.
 */
function keep(entry: Entry, changes: Partial<PageShareState>): void {
  entry.state = { ...entry.state, ...changes };
  for (const listener of entry.listeners) {
    listener();
  }
}

/**
 * A page's state now.
 *
 * @param calls The project's calls.
 * @param name The page's name.
 * @returns The state, the same object until it changes.
 */
export function pageShareState(calls: PageShareCalls, name: string): PageShareState {
  return entryOf(calls, name).state;
}

/**
 * Reads who may open a page, or waits on the read under way. Nothing is read while a change is
 * under way, whose own answer says it.
 *
 * @param calls The project's calls.
 * @param name The page's name.
 * @returns When the answer is kept; a read that failed is kept as such, never thrown.
 */
export function readPageSharing(calls: PageShareCalls, name: string): Promise<void> {
  const entry = entryOf(calls, name);
  if (entry.state.changing) {
    return Promise.resolve();
  }
  const { generation } = entry;
  entry.reading ??= (async (): Promise<void> => {
    let changes: Partial<PageShareState>;
    try {
      const { share } = await calls.read(name);
      changes = { sharing: { kind: 'known', share }, failed: false };
    } catch (failure) {
      changes = isMissing(failure) ? { sharing: { kind: 'unoffered' }, failed: false } : { failed: true };
    }
    if (entry.generation === generation) {
      entry.reading = null;
      keep(entry, changes);
    }
  })();
  return entry.reading;
}

/**
 * Makes a page public or private. A call while a change is under way does nothing.
 *
 * @param calls The project's calls.
 * @param name The page's name.
 * @param open Whether anyone with the link may open it.
 * @returns Whether this call made the change.
 * @throws What the change failed with; the page keeps the state it had, and is read again.
 */
export async function changePageSharing(calls: PageShareCalls, name: string, open: boolean): Promise<boolean> {
  const entry = entryOf(calls, name);
  if (entry.state.changing) {
    return false;
  }
  entry.generation += 1;
  entry.reading = null;
  keep(entry, { changing: true });
  try {
    let share: string | null = null;
    if (open) {
      ({ share } = await calls.share(name));
    } else {
      await calls.stop(name);
    }
    keep(entry, { sharing: { kind: 'known', share }, changing: false, failed: false });
  } catch (failure) {
    keep(entry, { changing: false });
    void readPageSharing(calls, name);
    throw failure;
  }
  return true;
}

/**
 * Follows a page's state: reads it as the view appears, and again every {@link RETRY_MS} while the
 * last read failed and the tab is seen.
 *
 * @param calls The project's calls, one object for the project.
 * @param name The page's name.
 * @returns The page's state.
 */
export function usePageShare(calls: PageShareCalls, name: string): PageShareState {
  const subscribe = useCallback(
    (changed: () => void) => {
      const { listeners } = entryOf(calls, name);
      listeners.add(changed);
      return () => {
        listeners.delete(changed);
      };
    },
    [calls, name],
  );
  const state = useSyncExternalStore(subscribe, () => pageShareState(calls, name));
  const retry = usePageVisible() && state.failed;

  useEffect(() => {
    void readPageSharing(calls, name);
  }, [calls, name]);

  useEffect(() => {
    if (!retry) {
      return;
    }
    const timer = window.setInterval(() => {
      void readPageSharing(calls, name);
    }, RETRY_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [retry, calls, name]);

  return state;
}
