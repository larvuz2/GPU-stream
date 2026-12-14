/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where the person is in the movie on the Screen, from the Screen to the Composer.
 *
 * The movie's timeline (`MovieScreen.tsx`) and the message box (`Composer.tsx`) sit in different
 * parts of the page, and the playhead moves a few times a second while the movie plays, so what
 * passes between them is a small store rather than the workspace's state: the Screen writes
 * where the playhead is, and only the chip that shows it renders again. A message reads the
 * place as it is sent through the reader the Screen gives, which asks the player for its time
 * at that moment, so the place sent is never a reading older than the press that sent it.
 * While no movie is on the Screen the store holds nothing, and the Composer shows nothing.
 * @module
 */
import { useSyncExternalStore } from 'react';
import type { ScreenPointer } from '../lib/api';

/** What the chip shows: the playhead's time and the shot there. */
export interface Pointing {
  /** The edit's name. */
  timeline: string;
  /** The playhead's time, in seconds, to a tenth. */
  at: number;
  /** The shot's number in the movie, or `null` where no shot is there. */
  shot: number | null;
}

/** The store between the Screen and the Composer. */
export interface PointerStore {
  /** Is told each time what the chip shows changes; returns the way to stop. */
  subscribe: (listener: () => void) => () => void;
  /** What the chip shows now, or `null` while no movie is on the Screen. */
  snapshot: () => Pointing | null;
  /** Sets what the chip shows, or `null` once the movie leaves the Screen. */
  show: (pointing: Pointing | null) => void;
  /** Gives the reader of the place as it is at the moment it is asked, or `null` to take it away. */
  reader: (read: (() => ScreenPointer) | null) => void;
  /** Reads the place as it is now, or `null` while no movie is on the Screen. */
  read: () => ScreenPointer | null;
}

/**
 * Makes a store, one for each workspace.
 *
 * @returns The store.
 */
export function pointerStore(): PointerStore {
  let shown: Pointing | null = null;
  let live: (() => ScreenPointer) | null = null;
  const listeners = new Set<() => void>();
  return {
    subscribe: (listener) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    snapshot: () => shown,
    show: (pointing) => {
      const same =
        pointing === shown ||
        (pointing !== null &&
          shown !== null &&
          pointing.timeline === shown.timeline &&
          pointing.at === shown.at &&
          pointing.shot === shown.shot);
      if (!same) {
        shown = pointing;
        for (const listener of listeners) {
          listener();
        }
      }
    },
    reader: (read) => {
      live = read;
    },
    read: () => (live === null ? null : live()),
  };
}

/**
 * Follows what the chip shows.
 *
 * @param store The store, or `null` where the page keeps none.
 * @returns What it shows now, or `null`.
 */
export function usePointing(store: PointerStore | null): Pointing | null {
  return useSyncExternalStore(
    store?.subscribe ?? noSubscription,
    store?.snapshot ?? nothing,
    nothing,
  );
}

/**
 * Subscribes to nothing, for a page that keeps no store.
 *
 * @returns The way to stop, which does nothing.
 */
function noSubscription(): () => void {
  return () => undefined;
}

/**
 * Reads nothing.
 *
 * @returns `null`.
 */
function nothing(): null {
  return null;
}
