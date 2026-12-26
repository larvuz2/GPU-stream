/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what an empty project offers (`starts.ts`), which run under Node with no page.
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/starts.test.ts --file /tmp/starts-test.mjs --platform node
 * node /tmp/starts-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Project } from './api';
import { catalog, startsFor } from './catalog';
import { accepts, askFor, firstSend, unfinished } from './starts';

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

// Every discipline and format offers three starts, each with words to send.
for (const discipline of catalog.disciplines) {
  for (const format of ['', ...discipline.formats]) {
    const starts = startsFor(discipline.id, format);
    check(starts.length === 3, `${discipline.id} ${format} offers three starts`);
    check(starts.every((start) => start.label !== '' && start.ask !== ''), `${discipline.id} starts have words`);
    check(discipline.starts !== undefined, `${discipline.id} has starts of its own`);
  }
}

check(accepts({ name: 'Fly.PY', type: '' }, '.py,.blend,.glb'), 'an ending matches in any case');
check(accepts({ name: 'a.jpg', type: 'image/jpeg' }, 'image/*'), 'a family of types matches');
check(!accepts({ name: 'a.zip', type: 'application/zip' }, '.py,.blend,.glb'), 'another file does not');

const art = startsFor('art', '3D object');
check(askFor([{ name: 'house.blend', type: '' }], art) === art[0]?.ask, 'a dropped .blend asks for the script start');
check(askFor([{ name: 'a.png', type: 'image/png' }], art) === art[2]?.ask, 'a dropped picture asks for 3D');
check(askFor([{ name: 'a.wav', type: 'audio/wav' }], art) === '', 'a file no start takes asks for nothing');

const project = (id: string, over: Partial<Project>): Project => ({
  id,
  name: id,
  discipline: 'art',
  format: '',
  pinned: false,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  github_repo: null,
  github_repos: [],
  library_sections: [],
  plan: [],
  ...over,
});
const list = [
  project('done', { updated_at: '2026-03-01T00:00:00Z', plan: [{ id: '1', title: 'x', status: 'done' }] }),
  project('New project', { updated_at: '2026-04-01T00:00:00Z', plan: [{ id: '1', title: 'x', status: 'pending' }] }),
  project('older', { plan: [{ id: '1', title: 'x', status: 'pending' }] }),
  project('newer', { updated_at: '2026-02-01T00:00:00Z', attention: 'input' }),
];
check(unfinished(list, null, 'New project')?.id === 'newer', 'the last worked in with something left');
check(unfinished(list, 'newer', 'New project')?.id === 'older', 'never the open one');
check(unfinished([], null, 'New project') === null, 'nothing waiting');

const goOn = { send: true, idleOnly: true };
check(firstSend(goOn, null) === 'wait', 'going on waits until it is known whether a turn runs');
check(firstSend(goOn, true) === 'keep', 'a session still working is only opened');
check(firstSend(goOn, false) === 'send', 'an idle session is asked to go on');
check(firstSend({ send: true }, null) === 'send', 'a new project\'s first words do not wait');
check(firstSend({ send: false }, false) === 'keep', 'words left for the box are not sent');
