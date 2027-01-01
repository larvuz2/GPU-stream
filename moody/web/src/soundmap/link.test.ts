/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what a page with music and a page it drives take from each other (`link.ts`), which run
 * under Node with no page (`npm test -- soundmap/link`). A failure throws.
 * @module
 */
import { posted, readHostMessage, readPageMessage, type HostMessage } from './link';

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

const same = (one: unknown, other: unknown): boolean => JSON.stringify(one) === JSON.stringify(other);

const said: HostMessage[] = [
  { kind: 'hello', title: 'Tide', seconds: 12, tempo: { bpm: 90, offset: 0, meter: 4, confidence: 1 }, cues: [{ at: 4, name: 'whale' }], stems: ['Wonder bed'], channels: ['level'] },
  { kind: 'track', track: null },
  { kind: 'frame', at: 1.5, playing: true, channels: { level: 0.4 }, stems: { 'Wonder bed': { level: 0.2 } }, events: [[null, 'kick', 1.49, 0.8], ['Wonder bed', 'note', 1.5, 1]], spectrum: [0.1, 0.2] },
  { kind: 'map', bindings: { glow: { from: 'level', to: [0, 1] }, size: null } },
  { kind: 'set', values: { glow: 0.5 } },
  { kind: 'bye' },
];
for (const message of said) {
  const heard = readHostMessage(JSON.parse(JSON.stringify(posted(message))));
  check(heard?.kind === message.kind && same(Object.entries(heard).sort(), Object.entries(message).sort()), `what the host says arrives as it was said: ${message.kind}`);
}
check(readHostMessage({ kind: 'bye' }) === null, 'a message without the mark is not one of these');
check(readHostMessage({ moodySound: 1, kind: 'later' }) === null, 'a kind nobody knows is ignored');
check(readHostMessage({ moodySound: 1, kind: 'frame', at: Number.NaN, playing: true, channels: {}, stems: {}, events: [] }) === null, 'a frame at no second is refused');
check(readHostMessage({ moodySound: 1, kind: 'track', track: { format: 'other' } }) === null, 'what is no control track is refused');
check(
  same(readHostMessage({ moodySound: 1, kind: 'map', bindings: { glow: { from: 'level', every: -1 }, size: { from: 'beat' } } }), { kind: 'map', bindings: { size: { from: 'beat' } } }),
  'a mapping that cannot be read is left out, and the others stay',
);

const ready = readPageMessage({
  moodySound: 1,
  kind: 'ready',
  title: 'T'.repeat(500),
  knobs: { glow: { min: 0, max: 2, value: 9, label: 'L'.repeat(500) }, flat: { min: 1, max: 1, value: 1 }, odd: { min: 'a', max: 2 }, plain: { min: 0, max: 1 } },
  bindings: { glow: { from: 'level' }, flat: 7 },
});
check(ready?.kind === 'ready' && ready.title.length === 80, 'a page’s title is cut to a length that can be shown');
check(ready?.kind === 'ready' && same(Object.keys(ready.knobs), ['glow', 'plain']), 'a knob without a range is left out');
check(ready?.kind === 'ready' && ready.knobs.glow?.value === 2 && ready.knobs.glow.label?.length === 80 && ready.knobs.plain?.value === 0, 'a knob rests within its range');
check(ready?.kind === 'ready' && same(ready.bindings, { glow: { from: 'level' } }), 'a page’s own mapping is read as any other');
const many = Object.fromEntries(Array.from({ length: 4000 }, (_, index) => [`k${index}`, { min: 0, max: 1, value: 0 }]));
const flood = readPageMessage({ moodySound: 1, kind: 'ready', title: '', knobs: many, bindings: {} });
check(flood?.kind === 'ready' && Object.keys(flood.knobs).length === 128, 'a page’s knobs are as many as can be shown');
check(readPageMessage({ moodySound: 1, kind: 'meter', values: Object.fromEntries(Object.keys(many).map((name) => [name, 1])) }) === null, 'a meter of too many knobs is refused');
check(readPageMessage({ moodySound: 1, kind: 'meter', values: { glow: '1' } }) === null, 'a meter that is no number is refused');
check(readPageMessage({ moodySound: 1, kind: 'hello' }) === null, 'a page cannot speak as the host');
check(readPageMessage(null) === null && readPageMessage([1]) === null, 'what is no message is none');
