/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the program's bars in a short page (`programView.ts`), which run under Node with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { isRecord } from '../../lib/narrow';
import type { ScoreRoomApp } from './contract';
import { ProgramView } from './programView';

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

const layout: Record<string, unknown> = { barOpen: true, focus: false };
const app: Pick<ScoreRoomApp, 'call'> = {
  call: (_name, args) => {
    Object.assign(layout, isRecord(args) ? args : {});
    return Promise.resolve({ ok: true, result: { ...layout } });
  },
};
let text: string | null = null;
const kept = {
  read: (): string | null => text,
  write: (to: string): void => {
    text = to;
  },
};

const view = new ProgramView(app, kept);
await view.fit('glance');
check(layout.focus === true && layout.barOpen === true, 'a glance shows the field alone');
await view.fit('short');
check(layout.focus === false && layout.barOpen === false, 'a short page folds the bottom bar instead');
layout.barOpen = true;
await view.fit('short');
check(layout.barOpen === true, 'which stays open once the person opens it');
await view.fit('tall');
check(layout.barOpen === true && layout.focus === false, 'a tall page has things as they were');
layout.barOpen = false;
await view.fit('short');
await view.fit('tall');
check(layout.barOpen === false, 'a bar the person had folded stays folded');
layout.barOpen = true;
await view.fit('short');
const reloaded = new ProgramView(app, kept);
await reloaded.fit('tall');
check(layout.barOpen === true, 'what was folded is put back after a reload too');
