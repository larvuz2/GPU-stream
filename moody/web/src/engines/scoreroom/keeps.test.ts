/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the files the studio is to keep (`keeps.ts`; `npm test -- scoreroom/keeps`). A failure throws.
 * @module
 */
import { Keeps } from './keeps';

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

const asked: string[] = [];
const keeps = new Keeps((name) => asked.push(name));
const all = ['a.html', 'b.html'];
keeps.want('a.html');
check(asked.length === 0 && keeps.missing(all)[0]?.file === 'a.html', 'a file is asked for when a piece that uses it is saved');
keeps.ask(['b.html']);
check(asked.length === 0, 'and not for a piece that does not');
keeps.ask(all);
keeps.ask(all);
check(asked.join() === 'a.html' && keeps.missing(all)[0]?.why.includes('on its way') === true, 'once while it is on its way');
keeps.heard('a.html', 'The library is full.');
check(keeps.missing(all)[0]?.why === 'The library is full.', 'one that was refused is still missing, with why');
keeps.ask(all);
check(asked.length === 2, 'and asked for again at the next save');
keeps.want('a.html');
keeps.heard('a.html', null);
check(keeps.missing(all).length === 1, 'one that changed while it was on its way is missing as it is now');
keeps.ask(all);
const answered = keeps.answered(all, 5000).then(() => keeps.missing(all).length);
keeps.heard('a.html', null);
check((await answered) === 0 && asked.length === 3, 'until the studio has it');
keeps.want('b.html');
keeps.ask(all);
const began = Date.now();
await keeps.answered(all, 50);
check(Date.now() - began >= 45 && keeps.missing(all).length === 1, 'an answer that does not come is waited for no longer than said');
keeps.heard('b.html', null);
keeps.heard('unknown', 'no');
keeps.want('b.html');
keeps.has('b.html');
check(keeps.missing(all).length === 0, 'a file that came from the library is there');
