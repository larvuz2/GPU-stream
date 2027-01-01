/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What is being written in the message box of a conversation.
 *
 * The words change with every key, and the workspace around the box is the whole page: the
 * conversation, the Screen, and the panels. Held as the workspace's state, each letter would
 * render all of it again before it showed. So they are held in a small store, which the message
 * box alone follows; the rest of the page reads them at the moment it needs them (a file dropped
 * into an empty box), writes them from outside (a suggestion, a message that was refused), or
 * follows the one thing about them it shows (`useAsking.ts`, `Countdown.tsx`), and a letter renders
 * the message box and nothing else.
 * @module
 */
import { useSyncExternalStore } from 'react';

/** The words in a message box, one store for each workspace. */
export interface DraftStore {
  /** Is told each time the words change; returns the way to stop. */
  subscribe: (listener: () => void) => () => void;
  /** The words now. */
  text: () => string;
  /** How many times the person has typed in the box, which words written from outside it do not add to. */
  typed: () => number;
  /** Writes the words from outside the box: as given, or changed from what they are. */
  write: (next: string | ((text: string) => string)) => void;
  /** Takes the words as the person types them. */
  type: (text: string) => void;
}

/**
 * Makes a store.
 *
 * @param initial What the message box starts with.
 * @returns The store.
 */
export function draftStore(initial = ''): DraftStore {
  let text = initial;
  let typed = 0;
  const listeners = new Set<() => void>();

  /**
   * Sets the words and tells whoever follows them.
   *
   * @param next The words.
   */
  function set(next: string): void {
    text = next;
    for (const listener of listeners) {
      listener();
    }
  }

  return {
    subscribe: (listener) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    text: () => text,
    typed: () => typed,
    write: (next) => {
      set(typeof next === 'string' ? next : next(text));
    },
    type: (next) => {
      typed += 1;
      set(next);
    },
  };
}

/**
 * Follows the words, rendering again with each change to them.
 *
 * @param store The store.
 * @returns The words now.
 */
export function useDraft(store: DraftStore): string {
  return useSyncExternalStore(store.subscribe, store.text);
}
