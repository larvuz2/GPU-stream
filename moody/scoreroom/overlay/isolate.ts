/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What makes each opening of the program its own, set up before the program loads.
 *
 * The program keeps the piece in `localStorage` and in IndexedDB, which every page of the site
 * shares, so one project's piece would appear in the next. Here `localStorage` is replaced by one
 * that writes through to the browser only for the keys that are a person's own taste (the colors,
 * the panes, how the field is shown), under a name of the Score Room's; everything else, the piece
 * above all, stays in this page's memory and is gone with it. An allow list, so that a key the
 * program adds later is forgotten rather than shared. IndexedDB lets through only the cache of
 * rendered factory sounds; the takes and folder stores fail to open and the program falls back to
 * its own stores in memory. The piece's lasting copy is the file the Moody project keeps.
 * @module
 */

/** The browser's own keys that last from one opening to the next. */
const PREFERENCES = new Set(
  [
    'scheme',
    'plate-look',
    'browser',
    'bottom-bar',
    'bottom-bar.short',
    'strip-view',
    'info-view',
    'info-view.narrow',
    'preview-mode',
    'preview-volume',
    'computer-keys',
    'follow',
    'grid',
    'click',
    'pencil',
    'output',
    'starred',
    'display-size',
    'randomize',
  ].map((name) => `ambient-live.${name}`),
);

/**
 * How a pane starts until the person has chosen: the info box and the bottom bar put away, since
 * the frame shares the window with the film and the field needs the height.
 */
const STARTS: ReadonlyMap<string, string> = new Map([
  ['ambient-live.info-view', 'off'],
  ['ambient-live.bottom-bar', 'off'],
]);

/** Where the preferences are kept, apart from the rest of the site's keys. */
const PREFIX = 'scoreroom.';

/** The cache of rendered factory sounds (`render-store.ts`), which holds nothing a person made. */
const SHARED_DATABASE = 'ambient-live-renders';

/** The browser's storage, or `null` where it may not be had. */
function realStorage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

/** Makes `localStorage` this page's own but for the preferences. */
function isolateStorage(): void {
  const real = realStorage();
  const memory = new Map<string, string>();
  const lasting = (key: string): boolean => real !== null && PREFERENCES.has(key);
  const keys = (): string[] => [
    ...memory.keys(),
    ...[...PREFERENCES].filter((key) => real?.getItem(PREFIX + key) !== null),
  ];
  const storage = {
    get length(): number {
      return keys().length;
    },
    key: (index: number): string | null => keys()[index] ?? null,
    getItem: (key: string): string | null =>
      (lasting(key) ? real?.getItem(PREFIX + key) : memory.get(key)) ?? STARTS.get(key) ?? null,
    setItem(key: string, value: string): void {
      if (lasting(key)) {
        real?.setItem(PREFIX + key, value);
      } else {
        memory.set(key, value);
      }
    },
    removeItem(key: string): void {
      if (lasting(key)) {
        real?.removeItem(PREFIX + key);
      } else {
        memory.delete(key);
      }
    },
    clear(): void {
      memory.clear();
      for (const key of PREFERENCES) {
        real?.removeItem(PREFIX + key);
      }
    },
  };
  Object.defineProperty(window, 'localStorage', { configurable: true, get: () => storage });
}

/** Lets the program open no database but the render cache. */
function isolateDatabases(): void {
  let real: IDBFactory;
  try {
    real = window.indexedDB;
  } catch {
    return;
  }
  const gated = {
    open(name: string, version?: number): IDBOpenDBRequest {
      if (name !== SHARED_DATABASE) {
        throw new DOMException('The Score Room keeps this in memory.', 'NotAllowedError');
      }
      return real.open(name, version);
    },
    deleteDatabase: (name: string): IDBOpenDBRequest => real.deleteDatabase(name),
    cmp: (first: unknown, second: unknown): number => real.cmp(first, second),
    databases: (): Promise<IDBDatabaseInfo[]> => real.databases(),
  };
  Object.defineProperty(window, 'indexedDB', { configurable: true, get: () => gated });
}

isolateStorage();
isolateDatabases();
