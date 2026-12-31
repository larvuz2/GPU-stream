/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Keeps the program's own bars out of the way while the page is short.
 *
 * In a short frame the program's bottom bar is folded to its one row, and in a very short one the
 * program is put in its focus mode, the field alone, so that music is seen beside the film. Both
 * go through `set_layout`, which changes what is seen and never the music. The program keeps these
 * as the person's own settings, so what was changed here is remembered and put back when the page
 * is tall again, and nothing is touched that the person had that way already.
 * @module
 */
import { isBoolean, isRecord } from '../../lib/narrow';
import type { ScoreRoomApp } from './contract';

/** How much room the page has. */
export type Size = 'glance' | 'short' | 'tall';

/** The settings changed here. */
type Setting = 'barOpen' | 'focus';

/** What each size asks of the program; a setting left out is the person's. */
const WANTED: Record<Size, Partial<Record<Setting, boolean>>> = {
  glance: { focus: true },
  short: { barOpen: false },
  tall: {},
};

/** Where what was changed is remembered. */
export interface Kept {
  read(): string | null;
  write(text: string): void;
}

/** The program's view, as the page last left it. */
export class ProgramView {
  private queue: Promise<unknown> = Promise.resolve();
  private size: Size | null = null;

  constructor(app: Pick<ScoreRoomApp, 'call'>, kept: Kept) {
    this.app = app;
    this.kept = kept;
  }

  private readonly app: Pick<ScoreRoomApp, 'call'>;
  private readonly kept: Kept;

  /**
   * Has the program's bars suit a size; asked again for the same size it does nothing, so bars the
   * person opens meanwhile stay open.
   *
   * @param size The page's size.
   * @returns When it is done.
   */
  fit(size: Size): Promise<void> {
    if (size === this.size) {
      return this.queue.then(() => undefined);
    }
    this.size = size;
    const done = this.queue.then(() => this.apply(size));
    this.queue = done.catch(() => undefined);
    return done;
  }

  /** The settings as they were before they were changed here. */
  private before(): Partial<Record<Setting, boolean>> {
    let held: unknown = null;
    try {
      held = JSON.parse(this.kept.read() ?? 'null');
    } catch {
      // Nothing to put back.
    }
    if (!isRecord(held)) {
      return {};
    }
    return {
      ...(isBoolean(held.barOpen) ? { barOpen: held.barOpen } : {}),
      ...(isBoolean(held.focus) ? { focus: held.focus } : {}),
    };
  }

  private async apply(size: Size): Promise<void> {
    const wanted = WANTED[size];
    const before = this.before();
    const now = await this.app.call('set_layout', {});
    if (!now.ok || !isRecord(now.result)) {
      return;
    }
    const change: Partial<Record<Setting, boolean>> = {};
    for (const setting of ['focus', 'barOpen'] as const) {
      const is = now.result[setting];
      const want = wanted[setting];
      if (want === undefined) {
        const was = before[setting];
        if (was !== undefined) {
          change[setting] = was;
          // Left out of what is written.
          before[setting] = undefined;
        }
      } else if (is !== want && isBoolean(is)) {
        before[setting] ??= is;
        change[setting] = want;
      }
    }
    this.kept.write(JSON.stringify(before));
    if (Object.keys(change).length > 0) {
      await this.app.call('set_layout', change);
    }
  }
}
