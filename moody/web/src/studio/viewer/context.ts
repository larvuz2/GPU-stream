/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The way any part of the page opens the media viewer: one viewer for the page, drawn by a
 * `ViewerHost` (`ViewerHost.tsx`), opened through {@link useViewer}.
 *
 * One viewer for the page rather than one per picture keeps a long conversation light (nothing of
 * the viewer is mounted until something opens) and means a card, a row, or a panel added later
 * opens the same viewer by calling the hook or wrapping its picture in `Viewable`.
 *
 * What is open is held here, beside the components rather than in a React context, so the host is
 * one element placed anywhere under what the viewer needs from its surroundings (`FileLinks`,
 * which signs a lapsed address afresh) rather than a wrapper around the page. While no host is
 * mounted the hook says so, and `Viewable` draws a viewer of its own.
 * @module
 */
import { useSyncExternalStore, type ReactNode } from 'react';
import type { ViewerItem } from './items';

/** What the viewer is asked to open. */
export interface ViewerRequest {
  /** The files it moves through, in order. */
  items: readonly ViewerItem[];
  /** The one it opens on; the first where left out. */
  index?: number;
  /** Controls of the caller's own for the viewer's bar, for the file shown, such as the library's Details. */
  actions?: (item: ViewerItem, index: number) => ReactNode;
}

/** What is open, or `null`. */
let opened: ViewerRequest | null = null;
/** How many hosts are mounted. */
let hosts = 0;
/** Who is told when either changes. */
const listeners = new Set<() => void>();

/** Tells every listener that what is open, or the hosts, changed. */
function changed(): void {
  for (const listener of listeners) {
    listener();
  }
}

/**
 * Listens for a change.
 *
 * @param listener Called on each.
 * @returns What stops it.
 */
function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/**
 * Opens the viewer on a set of files.
 *
 * @param request What to open; a set with no files opens nothing.
 */
export function openViewer(request: ViewerRequest): void {
  if (request.items.length > 0) {
    opened = request;
    changed();
  }
}

/** Closes the viewer. */
export function closeViewer(): void {
  opened = null;
  changed();
}

/**
 * Counts a host in, for as long as it is mounted.
 *
 * @returns What counts it out again.
 */
export function hostViewer(): () => void {
  hosts += 1;
  changed();
  return () => {
    hosts -= 1;
    if (hosts === 0) {
      opened = null;
    }
    changed();
  };
}

/**
 * Reads what is open, for the host.
 *
 * @returns The request, or `null` while nothing is open.
 */
export function useOpened(): ViewerRequest | null {
  return useSyncExternalStore(
    subscribe,
    () => opened,
    () => null,
  );
}

/**
 * Gives a way to open the page's media viewer.
 *
 * @returns The function that opens it, or `null` while no `ViewerHost` is mounted, where
 *   `Viewable` draws a viewer of its own.
 */
export function useViewer(): ((request: ViewerRequest) => void) | null {
  const hosted = useSyncExternalStore(
    subscribe,
    () => hosts > 0,
    () => false,
  );
  return hosted ? openViewer : null;
}
