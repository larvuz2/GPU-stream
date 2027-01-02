/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the messages between the studio and an app's page (`engineHost.ts`): each is read
 * only in its whole shape. Run under Node with no page (`npm test -- engineHost`).
 * @module
 */
import { answerMessage, hostMessage, studioMessage } from './engineHost';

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

const bytes = new ArrayBuffer(4);
const said = (data: unknown): string | undefined => hostMessage('scoreroom', data)?.kind;
check(said({ type: 'scoreroom:pick', kinds: ['video'] }) === 'pick', 'a pick is read');
check(said({ type: 'scoreroom:pick', kinds: [1] }) === undefined && said({ type: 'scoreroom:pick' }) === undefined, 'with its kinds alone');
check(said({ type: 'scoreroom:bring', tag: '@a' }) === 'bring' && said({ type: 'scoreroom:bring', tag: 1 }) === undefined, 'a bring names a tag');
check(said({ type: 'scoreroom:add', name: 'a.mp4' }) === 'add' && said({ type: 'scoreroom:add' }) === undefined, 'an add names a file');
const delivery = { type: 'scoreroom:deliver', name: 's.wav', bytes, under: null, seconds: 24 };
check(said(delivery) === 'deliver' && said({ ...delivery, under: 'a.mp4' }) === 'deliver', 'a delivery is read, with a film or none');
for (const broken of [{ bytes: new Uint8Array(4) }, { under: 3 }, { seconds: '24' }, { seconds: Number.NaN }, { name: null }]) {
  check(said({ ...delivery, ...broken }) === undefined, `a delivery with ${Object.keys(broken).join()} wrong is not`);
}
check(said({ ...delivery, type: 'filmcraft:deliver' }) === undefined, 'another app’s message is not this app’s');

const choice = { tag: '@a', title: 'A', kind: 'video', picture: null, url: 'https://example.test/a' };
const choices = answerMessage('scoreroom', { kind: 'choices', entries: [choice], error: null });
check(studioMessage('scoreroom', choices)?.kind === 'choices', 'the studio’s choices are read back');
check(studioMessage('scoreroom', { ...choices, entries: [{ ...choice, url: 1 }] }) === null, 'only whole');
for (const answer of [
  answerMessage('scoreroom', { kind: 'brought', added: true, tag: null, name: 'a.mp4', error: 'no' }),
  answerMessage('scoreroom', { kind: 'delivered', name: 's.wav', tag: '@score', error: null }),
  { type: 'scoreroom:open', name: 'p.ambient', bytes },
]) {
  check(studioMessage('scoreroom', answer) !== null, `${String(answer.type)} is read`);
}
check(studioMessage('scoreroom', { type: 'scoreroom:open', name: 'p', bytes: 'x' }) === null, 'an open without bytes is not');

const save = { type: 'scoreroom:save', name: 'p.ambient', saveAs: false, bytes };
const usesOf = (data: unknown): unknown => {
  const read = hostMessage('scoreroom', data);
  return read?.kind === 'save' ? read.uses : undefined;
};
check(usesOf(save) === null && usesOf({ ...save, uses: 'a' }) === null, 'a save that names no files keeps them all');
check(JSON.stringify(usesOf({ ...save, uses: ['a.mp4'] })) === '["a.mp4"]', 'and one that does is read');
