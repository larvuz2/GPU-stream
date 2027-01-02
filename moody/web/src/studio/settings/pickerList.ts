/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the model pickers of Settings share: how a search matches, and how a list of models is
 * moved through from the keyboard.
 *
 * A picker is a search box over a listbox. The Tab key reaches the list once, on the model chosen;
 * the arrow keys, Home, and End move between the models, Enter or Space chooses one, a letter
 * typed goes back to the search box, as Up does from the first row, and Down in the box goes into
 * the list. The arrows move the focus and never the choice, since a choice is saved the moment it
 * is made.
 * @module
 */
import { useRef, useState, type KeyboardEvent, type RefObject } from 'react';

/**
 * The words of a search.
 *
 * @param query What was typed.
 * @returns Its words, lowercase.
 */
export function searchWords(query: string): string[] {
  return query.trim().toLowerCase().split(/\s+/).filter((word) => word !== '');
}

/**
 * Whether a text holds every word searched for.
 *
 * @param text What is searched, such as a model's name and who makes it.
 * @param words The words, lowercase.
 * @returns `true` where it holds them all, and for no words at all.
 */
export function holds(text: string, words: readonly string[]): boolean {
  const haystack = text.toLowerCase();
  return words.every((word) => haystack.includes(word));
}

/** The keyboard behavior of a picker, for its search box, its list, and its rows. */
export interface PickerList {
  /** The search box, which the list gives the focus back to. */
  search: RefObject<HTMLInputElement | null>;
  /** The row that is the list's stop for the Tab key, or `undefined` for an empty list. */
  stop: string | undefined;
  /** Says a row has the focus. */
  setFocused: (id: string) => void;
  /** Keeps a row's element, by its id, or lets it go with `null`. */
  keep: (id: string, node: HTMLElement | null) => void;
  /**
   * A row's element.
   *
   * @param id The row.
   * @returns The element, or `undefined` while there is none.
   */
  element: (id: string) => HTMLElement | undefined;
  /** Moves through the list from the keyboard, and chooses the row with the focus. */
  onListKey: (event: KeyboardEvent<HTMLDivElement>) => void;
  /** Takes the focus from the search box into the list. */
  onSearchKey: (event: KeyboardEvent<HTMLInputElement>) => void;
}

/**
 * Gives a picker its keyboard behavior.
 *
 * @param options The ids of the rows shown, in order.
 * @param value The id of the model saved.
 * @param choose Chooses a row.
 * @returns What the search box, the list, and the rows need.
 */
export function usePickerList(options: readonly string[], value: string, choose: (id: string) => void): PickerList {
  // The row that holds the list's stop for the Tab key, once the person has moved in it.
  const [focused, setFocused] = useState<string | null>(null);
  const search = useRef<HTMLInputElement>(null);
  const rows = useRef(new Map<string, HTMLElement>());
  const stop =
    focused !== null && options.includes(focused) ? focused : options.includes(value) ? value : options[0];

  /**
   * Moves the focus to a row of the list.
   *
   * @param id The row's model.
   */
  function focusRow(id: string): void {
    setFocused(id);
    rows.current.get(id)?.focus();
  }

  /**
   * Moves through the list from the keyboard, and chooses the row with the focus.
   *
   * @param event The key press.
   */
  function onListKey(event: KeyboardEvent<HTMLDivElement>): void {
    const index = stop === undefined ? -1 : options.indexOf(stop);
    const moves: Readonly<Record<string, number>> = {
      ArrowDown: Math.min(options.length - 1, index + 1),
      ArrowUp: index - 1,
      Home: 0,
      End: options.length - 1,
    };
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      if (stop !== undefined) {
        choose(stop);
      }
      return;
    }
    if (Object.hasOwn(moves, event.key)) {
      event.preventDefault();
      const to = options[moves[event.key] ?? -1];
      if (to === undefined) {
        search.current?.focus();
      } else {
        focusRow(to);
      }
      return;
    }
    // A letter typed in the list is meant for the search, which takes it as the focus moves there.
    if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
      search.current?.focus();
    }
  }

  return {
    search,
    stop,
    setFocused,
    keep: (id, node) => {
      if (node === null) {
        rows.current.delete(id);
      } else {
        rows.current.set(id, node);
      }
    },
    element: (id) => rows.current.get(id),
    onListKey,
    onSearchKey: (event) => {
      if (event.key === 'ArrowDown' && stop !== undefined) {
        event.preventDefault();
        focusRow(stop);
      }
    },
  };
}
