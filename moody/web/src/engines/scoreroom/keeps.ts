/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The files made or added here that the studio is to keep in the library: the page closes with what
 * it holds, so a saved piece opens again only with files the library has.
 *
 * A file is wanted kept from when it is made until the studio says it has it. It is asked for as the
 * piece that uses it is saved, and asked for again at the next save where the library did not take
 * it, so nothing is taken for kept because it was asked for.
 * @module
 */

/** How one file stands. */
interface Wanted {
  /** Whether its bytes changed, or were refused, since it was last asked for. */
  due: boolean;
  /** How many askings are not answered yet. */
  asking: number;
  /** Why the library did not take it, or `null`. */
  why: string | null;
}

/** A file of the saved piece that the library does not have. */
export interface NotKept {
  file: string;
  why: string;
}

/** What the studio is to keep. */
export class Keeps {
  private readonly wanted = new Map<string, Wanted>();
  private waiting: (() => void)[] = [];
  private readonly post: (name: string) => void;

  /** @param post Asks the studio to keep a file, which it answers by {@link heard}. */
  constructor(post: (name: string) => void) {
    this.post = post;
  }

  /**
   * Takes note of a file the library does not have, or has with other bytes.
   *
   * @param name Its name in the file table.
   */
  want(name: string): void {
    this.wanted.set(name, { due: true, asking: this.wanted.get(name)?.asking ?? 0, why: null });
  }

  /**
   * Forgets a file that came from the library itself.
   *
   * @param name Its name.
   */
  has(name: string): void {
    this.wanted.delete(name);
  }

  /**
   * Asks the studio for those of some files it does not have and was not asked for as they are.
   *
   * @param names The files.
   */
  ask(names: readonly string[]): void {
    for (const [name, one] of this.wanted) {
      if (one.due && names.includes(name)) {
        one.due = false;
        one.asking += 1;
        this.post(name);
      }
    }
  }

  /**
   * Takes in the studio's answer.
   *
   * @param name The file.
   * @param error Why it is not kept, or `null` where it is.
   */
  heard(name: string, error: string | null): void {
    const one = this.wanted.get(name);
    if (one !== undefined) {
      one.asking = Math.max(0, one.asking - 1);
      one.why = error;
      one.due ||= error !== null;
      if (!one.due && one.asking === 0) {
        this.wanted.delete(name);
      }
    }
    if (![...this.wanted.values()].some(({ asking }) => asking > 0)) {
      for (const go of this.waiting.splice(0)) {
        go();
      }
    }
  }

  /**
   * Waits until the studio has answered for some files.
   *
   * @param names The files.
   * @param milliseconds How long at most.
   */
  async answered(names: readonly string[], milliseconds: number): Promise<void> {
    if (![...this.wanted].some(([name, { asking }]) => asking > 0 && names.includes(name))) {
      return;
    }
    await new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, milliseconds);
      this.waiting.push(() => {
        clearTimeout(timer);
        resolve();
      });
    });
  }

  /**
   * Those of some files the library does not have yet.
   *
   * @param names The files.
   * @returns Each with why.
   */
  missing(names: readonly string[]): NotKept[] {
    return [...this.wanted]
      .filter(([name]) => names.includes(name))
      .map(([file, { asking, why }]) => ({ file, why: asking > 0 ? 'It is still on its way to the library.' : (why ?? 'It was not asked for yet.') }));
  }
}
