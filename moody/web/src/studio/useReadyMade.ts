/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ready-made shelf as the studio reads it: whether there is one, and its pages as a person
 * searches it.
 *
 * Whether the library offers the shelf at all is one read of its first page, made once for each
 * control plane while the page lives and shared by every project ({@link useReadyMade}): a shelf
 * with no pieces and no packs (nothing published yet), a control plane without the route, and one
 * out of reach all offer nothing, so nothing appears before there is something to see. That first
 * page is also what the shelf opens on, so it draws at once.
 *
 * A search ({@link useShelfResults}) is read a moment after the person stops typing, the words
 * and the pack chosen keyed together, and each key keeps the pieces read for it while the shelf is
 * open: going back to an earlier search, or to the whole shelf, shows what was there at once.
 * Pieces come a page at a time, the next asked for as the end of the grid nears. Each answer is
 * filed under the key it was asked for, so an answer that arrives after the person moved on
 * changes nothing they see.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import type { ControlPlane, ReadyMadeItem, ReadyMadePage, ReadyMadeQuery } from '../lib/api';
import { readyMadeShelf } from '../lib/env';

/** How many pieces one read asks for: four rows of a wide grid, a dozen of a phone's. */
export const SHELF_PAGE = 36;

/** How long after the last key the words typed are searched for. */
const TYPING_MS = 250;

/** What the studio holds of the shelf where it offers one. */
export interface ReadyMadeShelf {
  /** The shelf's first page, with every pack. */
  first: ReadyMadePage;
  /** Reads a page of the shelf. */
  read: (query: ReadyMadeQuery) => Promise<ReadyMadePage>;
}

/** The first read of each control plane's shelf, shared by every project while the page lives. */
const probes = new WeakMap<ControlPlane, Promise<ReadyMadePage | null>>();

/**
 * Reads whether a control plane offers a shelf, once.
 *
 * A read that fails is forgotten, so the next project opened asks again.
 *
 * @param client The control plane.
 * @returns The first page, or `null` where there is nothing to offer.
 */
function probe(client: ControlPlane): Promise<ReadyMadePage | null> {
  const held = probes.get(client);
  if (held !== undefined) {
    return held;
  }
  const reading = client
    .catalog({ limit: SHELF_PAGE })
    .then((page) => (page.items.length === 0 && page.packs.length === 0 ? null : page))
    .catch(() => {
      probes.delete(client);
      return null;
    });
  probes.set(client, reading);
  return reading;
}

/**
 * Holds the shelf the library offers, which is none at all while the site's switch keeps it hidden
 * (`readyMadeShelf` in `lib/env.ts`): nothing is then read, and every place that offers the shelf
 * offers nothing.
 *
 * @param client The control plane, or `null` while there is none.
 * @returns The shelf, or `null` while it is read and where there is none to offer.
 */
export function useReadyMade(client: ControlPlane | null): ReadyMadeShelf | null {
  const [found, setFound] = useState<{ client: ControlPlane; first: ReadyMadePage } | null>(null);
  useEffect(() => {
    if (client === null || !readyMadeShelf) {
      return;
    }
    let live = true;
    void probe(client).then((first) => {
      if (live) {
        setFound(first === null ? null : { client, first });
      }
    });
    return () => {
      live = false;
    };
  }, [client]);
  const read = useCallback(
    (query: ReadyMadeQuery): Promise<ReadyMadePage> =>
      client === null ? Promise.reject(new Error('No control plane')) : client.catalog(query),
    [client],
  );
  return found?.client === client ? { first: found.first, read } : null;
}

/** What a search of the shelf has found so far. */
export interface ShelfResults {
  /** The pieces read, in the shelf's order. */
  items: readonly ReadyMadeItem[];
  /** How many match in all, or `null` before the first page arrived. */
  total: number | null;
  /** Whether a page is being read. */
  reading: boolean;
  /** Whether the last read failed. */
  failed: boolean;
}

/** What nothing read yet is. */
const NOTHING: ShelfResults = { items: [], total: null, reading: true, failed: false };

/**
 * The key a search is filed under: the pack and the words, as they are asked for.
 *
 * @param words The words.
 * @param pack The pack, or `null` for every pack.
 * @returns The key.
 */
function keyOf(words: string, pack: string | null): string {
  return `${pack ?? ''}\u0000${words.trim().toLowerCase().replaceAll(/\s+/g, ' ')}`;
}

/**
 * Searches the shelf, a page at a time.
 *
 * @param shelf The shelf.
 * @param words The words typed, searched a moment after the last key.
 * @param pack The pack chosen, or `null` for every pack.
 * @returns What the search shown has found, whether its words are still being typed, a function
 *   that reads the next page where there is one, and one that tries a failed read again.
 */
export function useShelfResults(
  shelf: ReadyMadeShelf,
  words: string,
  pack: string | null,
): { results: ShelfResults; typing: boolean; more: () => void; retry: () => void } {
  const key = keyOf(words, pack);
  const [settled, setSettled] = useState(key);
  const [found, setFound] = useState<ReadonlyMap<string, ShelfResults>>(
    () =>
      new Map([[keyOf('', null), { items: shelf.first.items, total: shelf.first.total, reading: false, failed: false }]]),
  );
  // The pages asked for and not answered yet, by key and offset, so none is asked for twice.
  const asked = useRef(new Set<string>());

  // A chip pressed or the words cleared is searched at once; words typed wait for the typing to stop.
  const [, typed = ''] = key.split('\u0000');
  const [settledPack = '', settledWords = ''] = settled.split('\u0000');
  const immediate = typed === '' || typed === settledWords;
  useEffect(() => {
    if (key === settled) {
      return;
    }
    const timer = window.setTimeout(
      () => {
        setSettled(key);
      },
      immediate ? 0 : TYPING_MS,
    );
    return () => {
      window.clearTimeout(timer);
    };
  }, [key, settled, immediate]);

  const { read } = shelf;
  const fetchPage = useCallback(
    (target: string, offset: number, query: ReadyMadeQuery): void => {
      const ask = `${target}\u0001${String(offset)}`;
      if (asked.current.has(ask)) {
        return;
      }
      asked.current.add(ask);
      /**
       * Files what a read answered under the key it was asked for.
       *
       * @param answer What changes of the key's results.
       */
      const file = (answer: (now: ShelfResults) => ShelfResults): void => {
        asked.current.delete(ask);
        setFound((previous) => new Map(previous).set(target, answer(previous.get(target) ?? NOTHING)));
      };
      read(query).then(
        (page) => {
          file((now) => ({
            items: offset === 0 ? page.items : [...now.items, ...page.items],
            total: page.total,
            reading: false,
            failed: false,
          }));
        },
        () => {
          file((now) => ({ ...now, reading: false, failed: true }));
        },
      );
    },
    [read],
  );

  const query = useCallback(
    (offset: number): ReadyMadeQuery => ({
      ...(settledWords === '' ? {} : { q: settledWords }),
      ...(settledPack === '' ? {} : { pack: settledPack }),
      limit: SHELF_PAGE,
      offset,
    }),
    [settledPack, settledWords],
  );

  const results = found.get(settled) ?? NOTHING;
  const known = found.has(settled);
  useEffect(() => {
    if (!known) {
      fetchPage(settled, 0, query(0));
    }
  }, [known, settled, fetchPage, query]);

  /**
   * Reads the page after what the search has, marking it as being read.
   *
   * @param again Whether this tries a failed read again, rather than reading on as the grid nears its end.
   */
  const next = useCallback(
    (again: boolean): void => {
      if (results.reading || (results.failed && !again) || (results.total !== null && results.items.length >= results.total)) {
        return;
      }
      const offset = results.items.length;
      setFound((previous) => new Map(previous).set(settled, { ...results, reading: true, failed: false }));
      fetchPage(settled, offset, query(offset));
    },
    [results, settled, fetchPage, query],
  );
  const more = useCallback((): void => {
    next(false);
  }, [next]);
  const retry = useCallback((): void => {
    next(true);
  }, [next]);
  return { results, typing: key !== settled, more, retry };
}
