/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the sketch's wire reading (`sketch.ts`, `api.ts`) and its place in the conversation
 * (`studio/transcript.ts`), which run under Node with no page. The package has no test runner, so
 * the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/sketch.test.ts --file /tmp/sketch-test.mjs --platform node
 * node /tmp/sketch-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { buildTranscript } from '../studio/transcript';
import { parseEvent, type StudioEvent } from './api';
import { readSketch } from './sketch';

/**
 * Fails the run where two values differ.
 *
 * @param actual What was made.
 * @param expected What should have been.
 * @param name The behavior under test.
 * @throws Error Where they differ.
 */
function same(actual: unknown, expected: unknown, name: string): void {
  const got = JSON.stringify(actual);
  const wanted = JSON.stringify(expected);
  if (got !== wanted) {
    throw new Error(`${name}: got ${got}, wanted ${wanted}`);
  }
}

const drawing = { id: 's1', state: 'drawing', caption: 'A boat', width: 1024, height: 576 };
const ready = { ...drawing, state: 'ready', url: 'https://cdn.example.com/a.webp?sig=1' };

same(readSketch(drawing), drawing, 'a drawing is read');
same(readSketch(ready), ready, 'a finished sketch is read');
same(readSketch({ ...drawing, url: ready.url }), drawing, 'a drawing has no picture');
for (const bad of [
  { ...ready, url: 'http://cdn.example.com/a.webp' },
  { ...ready, url: 'javascript:alert(1)' },
  { ...ready, url: undefined },
  { ...drawing, state: 'painting' },
  { ...drawing, width: 0 },
  { ...drawing, width: 1.5 },
  { ...drawing, height: '576' },
  { ...drawing, id: '' },
  null,
]) {
  same(readSketch(bad), null, 'what is no sketch is ignored');
}
same(readSketch({ ...drawing, caption: 'é'.repeat(200) })?.caption.length, 80, 'a long caption is cut');

/**
 * One event as the page reads it.
 *
 * @param id The event's place in the log.
 * @param kind Its kind.
 * @param data Its data.
 * @returns The event.
 * @throws Error Where the page does not read it.
 */
function event(id: number, kind: string, data: Record<string, unknown>): StudioEvent {
  const read = parseEvent({ id, turn_id: 't1', created_at: '2026-01-01T00:00:00Z', kind, data });
  if (read === null) {
    throw new Error(`unread ${kind}`);
  }
  return read;
}

const items = buildTranscript([
  event(1, 'user_message', { text: 'A boat' }),
  event(2, 'sketch', drawing),
  event(3, 'text', { text: 'On it.' }),
  event(4, 'sketch', ready),
]);
same(
  items.map((item) => item.type),
  ['user', 'sketch', 'agent'],
  'a sketch stands where it was first written',
);
same(items[1]?.type === 'sketch' ? items[1].sketch.state : null, 'ready', 'the newest of its events is shown');
same(items[2]?.type === 'agent' ? items[2].first : null, true, "the agent's words still take its mark");
const inline = { ...ready, url: 'data:image/jpeg;base64,/9j/4AAQ' };
same(readSketch(inline, 'visitor'), inline, "a visitor's picture may come as its own address");
same(readSketch(inline), null, "a project's picture may not");
same(readSketch({ ...inline, url: 'data:text/html;base64,PGI+' }, 'visitor'), null, 'only a picture is taken');
console.log('sketch: ok');
