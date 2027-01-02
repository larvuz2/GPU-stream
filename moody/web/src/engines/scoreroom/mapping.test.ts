/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the mapping panel makes of a mapping, and of a choice (`mapping.ts`), which run
 * under Node with no page (`npm test -- scoreroom/mapping`). A failure throws.
 * @module
 */
import { readMapping } from '../../soundmap/mapper';
import { readChoice, withChoice } from './mapping';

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

/** Whether two values are written alike. */
const same = (one: unknown, other: unknown): boolean => JSON.stringify(one) === JSON.stringify(other);

const knob = { min: 0, max: 10, value: 2 };
const sounds = ['Wonder bed'];
const base = { attack: 0.02, release: 0.3, amount: 0.5 };

const bass = withChoice({ ...base, sound: ' mix', what: 'bass' }, knob, 2, null, [0.3, 0.7]);
check(same(bass, { from: 'bass', low: 0.3, high: 0.7, attack: 0.02, release: 0.3, curve: 'smooth', to: [2, 7] }), 'a channel moves the knob from where it rests, over the range heard');
check(same(readMapping(bass), bass), 'what the panel makes is a mapping');
const beat = withChoice({ ...base, sound: ' beat', what: 'beat:2' }, knob, 0, null, null);
check(same(readChoice(beat, knob, sounds), { amount: 0.5, attack: 0, release: 0, sound: ' beat', what: 'beat:2' }), 'a pulse is read back as it was chosen');
check(withChoice({ ...base, amount: 1, sound: 'Wonder bed', what: 'note' }, knob, 4, null, null)?.to?.[1] === 10, 'a knob is moved no further than its end');
check(withChoice({ ...base, amount: -1, sound: ' mix', what: 'kick' }, knob, 4, null, null)?.to?.[1] === 0, 'a hit can pull a knob down');
const made = { from: 'Wonder bed.level', low: 0.1, high: 0.4, curve: 'db', blend: 'add', to: [0, 5] } as const;
const choice = readChoice(made, knob, sounds);
check(choice.sound === 'Wonder bed' && choice.what === 'level' && choice.amount === 0.5, 'a mapping made elsewhere is read in the panel’s words');
check(same(withChoice({ ...choice, amount: 0.2 }, knob, 2, made, null), { ...made, to: [0, 2], attack: 0, release: 0 }), 'turning it keeps what the panel does not show');
check(readChoice({ from: 'until:Logo v1.2' }, knob, sounds).sound === ' other' && readChoice({ from: 'Gone.level' }, knob, sounds).sound === ' other', 'what the panel has no words for is shown as it was set');
check(withChoice({ ...base, sound: '', what: 'level' }, knob, 2, made, null) === null, 'nothing moves a knob that is set to nothing');
