/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Something the page loads the first time it is to be shown, and shows then.
 *
 * The page is drawn many times a second and asks for it at each, so it is loaded once, and where that
 * failed it is loaded again only when someone asks for that.
 * @module
 */

/** What is loaded and shown. */
export class Offering<T> {
  private state: 'waiting' | 'loading' | 'failed' | 'shown' = 'waiting';
  private readonly load: () => Promise<T>;
  private readonly show: (what: T) => void;
  private readonly fail: (failure: unknown) => void;

  /**
   * @param load Loads it.
   * @param show Shows it.
   * @param fail Says that it did not load, and offers to {@link again}.
   */
  constructor(load: () => Promise<T>, show: (what: T) => void, fail: (failure: unknown) => void) {
    this.load = load;
    this.show = show;
    this.fail = fail;
  }

  /** Loads and shows it, unless it is shown, is on its way, or failed. */
  offer(): void {
    if (this.state === 'waiting') {
      this.again();
    }
  }

  /** Loads it once more, as someone asked. */
  again(): void {
    if (this.state === 'loading' || this.state === 'shown') {
      return;
    }
    this.state = 'loading';
    this.load().then(
      (what) => {
        this.state = 'shown';
        this.show(what);
      },
      (failure: unknown) => {
        this.state = 'failed';
        this.fail(failure);
      },
    );
  }
}
