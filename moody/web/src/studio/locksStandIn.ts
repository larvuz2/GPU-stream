/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The browser's locks for tests, which run where there are none: shared by any number of tabs, as Web Locks are.
 * @module
 */
import { isRecord } from '../lib/narrow';

/** One lock asked for, or held. */
interface Lock {
  tab: string;
  name: string;
  mode: 'shared' | 'exclusive';
  /** Ends it for whoever holds it, as another tab takes it. */
  steal: (why: Error) => void;
}

/** The locks of one browser: of each name any number shared, or one alone, each in the order it was asked for. */
export class LocksStandIn {
  private held: Lock[] = [];
  private queue: { lock: Lock; go: () => void }[] = [];

  /**
   * The locks as one tab asks for them.
   *
   * @param tab The tab's name.
   * @returns What stands in for its `navigator.locks`.
   * @throws Error never: the check is for the type alone.
   */
  of(tab: string): LockManager {
    const request = async (name: string, options: unknown, work: (lock: object | null) => unknown): Promise<unknown> => {
      const asked = isRecord(options) ? options : {};
      let end: (why: Error) => void = () => undefined;
      const stolen = new Promise<never>((_, reject) => {
        end = reject;
      });
      stolen.catch(() => undefined);
      const lock: Lock = { tab, name, mode: asked.mode === 'shared' ? 'shared' : 'exclusive', steal: end };
      if (asked.steal === true) {
        const before = this.held.filter((one) => one.name === name);
        this.held = [...this.held.filter((one) => one.name !== name), lock];
        for (const one of before) {
          one.steal(new DOMException('stolen', 'AbortError'));
        }
      } else if (asked.ifAvailable === true && !(this.free(lock) && this.queue.every((one) => one.lock.name !== name))) {
        return work(null);
      } else {
        await new Promise<void>((go, reject) => {
          const waiting = { lock, go };
          this.queue.push(waiting);
          if (asked.signal instanceof AbortSignal) {
            asked.signal.addEventListener('abort', () => {
              this.queue = this.queue.filter((one) => one !== waiting);
              reject(new DOMException('aborted', 'AbortError'));
              this.grant();
            });
          }
          this.grant();
        });
      }
      try {
        return await Promise.race([stolen, Promise.resolve(work(lock))]);
      } finally {
        this.held = this.held.filter((one) => one !== lock);
        this.grant();
      }
    };
    const locks: unknown = { request, query: () => Promise.resolve({ held: this.held, pending: this.queue.map(({ lock }) => lock) }) };
    if (!isLocks(locks)) {
      throw new Error('not reached');
    }
    return locks;
  }

  /**
   * Whether a tab holds or waits for a lock.
   *
   * @param tab The tab's name.
   */
  has(tab: string): boolean {
    return [...this.held, ...this.queue.map(({ lock }) => lock)].some((one) => one.tab === tab);
  }

  /**
   * Lets go of everything a tab had, as the browser does once it is gone.
   *
   * @param tab The tab's name.
   */
  gone(tab: string): void {
    this.held = this.held.filter((one) => one.tab !== tab);
    this.queue = this.queue.filter(({ lock }) => lock.tab !== tab);
    this.grant();
  }

  private free(lock: Lock): boolean {
    const held = this.held.filter(({ name }) => name === lock.name);
    return held.length === 0 || (lock.mode === 'shared' && held.every(({ mode }) => mode === 'shared'));
  }

  private grant(): void {
    const waited = new Set<string>();
    for (const waiting of [...this.queue]) {
      if (!waited.has(waiting.lock.name) && this.free(waiting.lock)) {
        this.queue = this.queue.filter((one) => one !== waiting);
        this.held.push(waiting.lock);
        waiting.go();
      } else {
        waited.add(waiting.lock.name);
      }
    }
  }
}

/** The stand-in gives and lists locks, which is all that is asked of it. */
function isLocks(value: unknown): value is LockManager {
  return isRecord(value) && 'request' in value && 'query' in value;
}
