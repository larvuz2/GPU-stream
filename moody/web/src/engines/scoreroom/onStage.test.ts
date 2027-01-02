/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the marks that tell a page that stopped a tab from one another tab shows (`onStage.ts`), over a stand-in for what the browser keeps and its locks (`npm test -- scoreroom/onStage`). A failure throws.
 * @module
 */
import { OnStage } from './onStage';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/** What a browser keeps for the site. */
class Kept implements Storage {
  [name: string]: unknown;
  readonly entries = new Map<string, string>();
  get length(): number {
    return this.entries.size;
  }
  clear(): void {
    this.entries.clear();
  }
  getItem(key: string): string | null {
    return this.entries.get(key) ?? null;
  }
  key(index: number): string | null {
    return [...this.entries.keys()][index] ?? null;
  }
  removeItem(key: string): void {
    this.entries.delete(key);
  }
  setItem(key: string, value: string): void {
    this.entries.set(key, value);
  }
}

/** The browser's locks, of which each is held until its tab is gone. */
const held = new Set<string>();
const locks: Pick<LockManager, 'query'> & { request: (name: string, work: () => Promise<unknown>) => Promise<unknown> } = {
  query: () => Promise.resolve({ held: [...held].map((name) => ({ name })), pending: [] }),
  request: (name, work) => {
    held.add(name);
    return work();
  },
};
const storage = new Kept();
/** Opens a tab. */
const tab = (): OnStage => new OnStage(() => storage, isLocks(locks) ? locks : undefined);

/** The stand-in holds and lists locks by name, which is all that is asked of it. */
function isLocks(value: object): value is LockManager {
  return 'query' in value && 'request' in value;
}

const first = tab();
await first.hold('<p>silk</p>');
const lockOfFirst = [...held];
check(storage.length === 1 && lockOfFirst.length === 1 && !(await first.stopped('<p>silk</p>')), 'a page on the stage is marked, and did not stop its own tab');
const second = tab();
check(!(await second.stopped('<p>silk</p>')), 'nor is it taken for stopped while another tab shows it');
await second.hold('<p>silk</p>');
check(storage.length === 2, 'each tab has a mark of its own');

// The first tab is ended from outside: the browser lets go of its lock, and the mark is left.
for (const name of lockOfFirst) {
  held.delete(name);
}
const third = tab();
check(await third.stopped('<p>silk</p>'), 'a mark whose tab is gone is of a page that stopped it, however long it had been there');
check(!(await third.stopped('<p>another project’s page of the name</p>')), 'and of no other page');
await third.hold('<p>silk</p>');
check(storage.length === 2 && !(await tab().stopped('<p>silk</p>')), 'shown once more it is given another chance');

second.behind();
check(storage.length === 1, 'a tab put behind another has no mark, since the browser may end it unasked');
second.returned();
check(storage.length === 2, 'and has it again in front');
second.leave();
second.returned();
check(storage.length === 1, 'a stage that is clear has none');
const late = second.hold('<p>late</p>');
second.leave();
await late;
check(storage.length === 1, 'nor one that was cleared while the page was being marked');

const back = tab();
back.behind();
await back.hold('<p>opened behind</p>');
check(storage.length === 1, 'nor one that opens its page behind another');
back.returned();
check(storage.length === 2, 'until it comes to the front');

const shut = new OnStage(() => {
  throw new Error('denied');
}, undefined);
await shut.hold('<p>silk</p>');
check(!(await shut.stopped('<p>silk</p>')), 'a browser that keeps nothing knows of no stop');
shut.leave();
