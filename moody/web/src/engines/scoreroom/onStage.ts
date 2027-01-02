/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Which page of a piece stopped the Score Room, told from one that is on the stage of another tab.
 *
 * While a page is on the stage and in front, the browser keeps a mark of it under this tab's name, and
 * the tab holds a lock under the same name (Web Locks), which the browser lets go of with the tab
 * however it ends. A tab that is left, closed, or put behind another takes its mark away itself, so a
 * mark whose lock nobody holds is of a tab that could not: the page on it ran without end, and the tab
 * was ended from outside. A page that begins to do so after hours is found as well as one that does at once.
 * A browser also ends tabs behind others to save memory, and says nothing to them, which is why a tab
 * put behind has no mark.
 *
 * A mark is of what the page is, not of its name, so another project's page of the same name is not
 * held to it, nor is the page once it is mended. Where a browser has no locks, any other tab's mark counts.
 * @module
 */

/** What a mark, and the lock it goes with, is named by, ahead of the tab's own name. */
const MARK = 'scoreroom:on-stage:';

/** What the stage asks of it. */
export interface Marks {
  /** Marks a page as on the stage here, in place of any other, and forgets that it stopped a tab. */
  hold(html: string): Promise<void>;
  /** Takes this tab's mark away: the stage is clear. */
  leave(): void;
  /** Whether a tab ended with the page on its stage without taking its mark away. */
  stopped(html: string): Promise<boolean>;
}

/** The marks, in what the browser keeps for the site. */
export class OnStage implements Marks {
  private readonly name = `${MARK}${crypto.randomUUID()}`;
  private page: string | null = null;
  /** Whether the tab is behind another, where its page is not marked. */
  private away = false;
  private held: Promise<void> | null = null;
  /** How often the stage changed, which tells a mark still wanted from one that came too late. */
  private changes = 0;
  private readonly storage: () => Storage;
  private readonly locks: LockManager | undefined;

  /**
   * @param storage Gives what the browser keeps for the site; throws where it keeps nothing, and then there are no marks.
   * @param locks The browser's locks, where it has them.
   */
  constructor(storage: () => Storage, locks: LockManager | undefined) {
    this.storage = storage;
    this.locks = locks;
  }

  async hold(html: string): Promise<void> {
    this.changes += 1;
    const change = this.changes;
    const page = await digestOf(html);
    await this.lock();
    const marks = await this.left(page);
    if (change !== this.changes) {
      return;
    }
    for (const mark of marks) {
      this.write(mark, null);
    }
    this.page = page;
    if (!this.away) {
      this.write(this.name, page);
    }
  }

  leave(): void {
    this.changes += 1;
    this.page = null;
    this.write(this.name, null);
  }

  /** Takes the mark away while the tab is behind another, or is left. */
  behind(): void {
    this.away = true;
    this.write(this.name, null);
  }

  /** Marks the page on the stage again, where there is one. */
  returned(): void {
    this.away = false;
    if (this.page !== null) {
      this.write(this.name, this.page);
    }
  }

  async stopped(html: string): Promise<boolean> {
    return (await this.left(await digestOf(html))).length > 0;
  }

  /** Takes this tab's lock, once, for as long as the tab lives. */
  private lock(): Promise<void> {
    this.held ??= new Promise((resolve) => {
      if (this.locks === undefined) {
        resolve();
        return;
      }
      this.locks
        .request(this.name, () => {
          resolve();
          return new Promise(() => undefined);
        })
        .catch(() => {
          resolve();
        });
    });
    return this.held;
  }

  /** The marks of a page whose tabs are gone. */
  private async left(page: string): Promise<string[]> {
    const marks: string[] = [];
    try {
      const storage = this.storage();
      for (let index = 0; index < storage.length; index += 1) {
        const name = storage.key(index);
        if (name !== null && name !== this.name && name.startsWith(MARK) && storage.getItem(name) === page) {
          marks.push(name);
        }
      }
    } catch {
      return [];
    }
    if (marks.length === 0 || this.locks === undefined) {
      return marks;
    }
    const held = new Set((await this.locks.query()).held?.map(({ name }) => name));
    return marks.filter((name) => !held.has(name));
  }

  private write(name: string, page: string | null): void {
    try {
      if (page === null) {
        this.storage().removeItem(name);
      } else {
        this.storage().setItem(name, page);
      }
    } catch {
      // A browser that keeps nothing for a page: then nothing is known of a stop either.
    }
  }
}

/** What tells a page from any other: the SHA-256 of its text. */
async function digestOf(html: string): Promise<string> {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(html))), (byte) => byte.toString(16).padStart(2, '0')).join('');
}
