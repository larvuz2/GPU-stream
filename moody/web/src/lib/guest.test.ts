/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the signed-out visitor's stream and reading (`guest.ts`) against a stand-in `fetch`,
 * which run under Node with no page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/guest.test.ts --file /tmp/guest-test.mjs --platform node \
 *   --transform.define 'import.meta.env:{}'
 * node /tmp/guest-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { readGuestReply, streamGuestReply } from './guest';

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

/**
 * Answers the next `fetch` with a body.
 *
 * @param body The body.
 */
function answer(body: string): void {
  globalThis.fetch = () => Promise.resolve(new Response(body));
}

const drawing = { id: 's', state: 'drawing', caption: 'A boat', width: 1024, height: 576 };
const ready = { ...drawing, state: 'ready', url: 'data:image/jpeg;base64,/9j/4AAQ' };
const told: unknown[] = [];

answer(
  [{ type: 'start', id: 'i', secret: 'x' }, { type: 'text', delta: 'Hi' }, { type: 'done' }, { sketch: drawing }, { sketch: ready }]
    .map((line) => JSON.stringify(line))
    .join('\n') + '\n',
);
const end = await streamGuestReply('', { prompt: 'p', discipline: '', format: '', captcha: 'c' }, {
  onStart: () => told.push('start'),
  onWords: (words) => told.push(words),
  onSketch: (sketch) => told.push(sketch.state),
  onWritten: (how) => told.push(how),
});
same(told, ['start', 'Hi', 'done', 'drawing', 'ready'], 'the sketch after done is read, and done is told first');
same(end, 'done', 'the stream ends as the reply did');

answer(JSON.stringify({ reply: 'Hi', done: true, failed: false, sketch: ready }));
same((await readGuestReply('', { id: 'i', secret: 'x' }))?.sketch, ready, 'a reading brings the finished sketch');
let pulled = 0;
globalThis.fetch = () =>
  Promise.resolve(
    new Response(
      new ReadableStream({
        pull(controller) {
          pulled += 1;
          if (pulled === 1) {
            const lines = [{ type: 'start', id: 'i', secret: 'x' }, { type: 'done' }];
            controller.enqueue(new TextEncoder().encode(lines.map((line) => JSON.stringify(line)).join('\n') + '\n'));
          } else {
            controller.error(new Error('cut'));
          }
        },
      }),
    ),
  );
const cut = await streamGuestReply('', { prompt: 'p', discipline: '', format: '', captcha: 'c' }, {
  onStart: () => undefined,
  onWords: () => undefined,
  onSketch: () => undefined,
  onWritten: () => undefined,
});
same(cut, 'done', 'a stream cut while its sketch is drawn still ends as the reply did');
console.log('guest: ok');
