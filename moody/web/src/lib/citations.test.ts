/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that the agent's words show without their source marks (`citations.ts`), that ordinary
 * words, other scripts, and code keep every character, that the person's own message is left as
 * typed, and that web addresses in it are found as links (`studio/markdown.ts`), which run under
 * Node with no page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/citations.test.ts --file /tmp/citations-test.mjs --platform node
 * node /tmp/citations-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { splitAddresses } from '../studio/markdown';
import { parseEvent } from './api';
import { withoutCitations } from './citations';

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

const cite = '\ue200cite\ue202turn993204search0\ue201';

same(withoutCitations(`I can run it here. ${cite}\n\nIt is snappy ${cite}.`), 'I can run it here.\n\nIt is snappy.', 'marks');
same(withoutCitations(`a ${cite} ${cite}. b`), 'a. b', 'a run of marks');
same(withoutCitations(`Read 【12†source】 and【3:1†L1-L4】, then.`), 'Read and, then.', 'bracketed marks');
same(withoutCitations('Done. citeturn0search1turn0search3'), 'Done.', 'marks without their private characters');
same(withoutCitations('By \ue200entity\ue202["company","OpenAI"]\ue201 today.'), 'By OpenAI today.', 'an entity keeps its name');
same(withoutCitations(`\`citeturn0search1\` 【1†x】 ${cite}`), '`citeturn0search1`', 'code is left alone');
same(withoutCitations('```\n【1†x】 citeturn0search1\n```'), '```\n【1†x】 citeturn0search1\n```', 'a fence is left alone');
for (const text of [
  'Please cite your sources.',
  '【重要】 and 【2024】',
  'return turn1search2 to the index',
  'مرحبا بالعالم. 你好，世界。 👩🏽‍🚀',
  'two  spaces  and a trailing one ',
]) {
  same(withoutCitations(text), text, 'ordinary words');
}

/**
 * Reads an event of one kind as the page does.
 *
 * @param kind The event's kind.
 * @param data Its data.
 * @returns The data read.
 */
function read(kind: string, data: Record<string, unknown>): unknown {
  return parseEvent({ id: 1, turn_id: 't', created_at: '2026-01-01T00:00:00Z', kind, data })?.data;
}

same(read('text', { text: `Hello ${cite}` }), { text: 'Hello' }, 'an answer is cleaned as it is read');
same(read('user_message', { text: `Hello ${cite}` }), { text: `Hello ${cite}` }, "the person's words are not");

same(
  splitAddresses('see https://huggingface.co/a/b-c, (www.example.org/x_(y)). "http://a.io/?q=1"'),
  [
    'see ',
    { href: 'https://huggingface.co/a/b-c', text: 'https://huggingface.co/a/b-c' },
    ', (',
    { href: 'https://www.example.org/x_(y)', text: 'www.example.org/x_(y)' },
    '). "',
    { href: 'http://a.io/?q=1', text: 'http://a.io/?q=1' },
    '"',
  ],
  'addresses end before the punctuation around them',
);
same(splitAddresses('看https://a.io/b。好'), ['看', { href: 'https://a.io/b', text: 'https://a.io/b' }, '。好'], 'other scripts');
for (const text of ['javascript:alert(1) ftp://a.io file:///etc', 'awww.nice.one www. mail@www.a.io', '**not** [markdown](x)']) {
  same(splitAddresses(text), [text], 'only web addresses become links');
}
console.log('citations: ok');
