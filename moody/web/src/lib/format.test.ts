/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how a library entry's details (`detailRows` in `format.ts`) and a clip's length
 * (`clipLength`) are written, which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: a record a tool keeps in an entry's
 * metadata, such as the account's own voice, never reaches the page as raw JSON, while the plain
 * details beside it still do; and a length that rounds up to a minute reads as one. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/format.test.ts --file /tmp/format-test.mjs --platform node
 * node /tmp/format-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { clipLength, detailRows } from './format';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

const rows = detailRows({
  age: 12,
  voice: { provider: 'fishaudio', language: 'en', recordings: ['@para-1'] },
  takes: [{ tag: '@para-1' }],
  palette: ['Copper', 'ochre'],
  first_seen: 'Scene 1',
});
const shown = new Map(rows);
expect(!shown.has('voice'), 'a record is no row');
expect(!shown.has('takes'), 'a list of records is no row');
expect(rows.every(([, value]) => !value.includes('{')), 'no row is raw JSON');
expect(shown.get('age') === '12' && shown.get('palette') === 'Copper, ochre' && shown.get('first seen') === 'Scene 1', 'plain details stay');
expect(detailRows({ voice: 'Bright, quick' }).length === 1, 'a voice described in words stays');
expect(clipLength(6) === '6 s' && clipLength(0.2) === '1 s' && clipLength(42.4) === '42 s', 'a short clip reads in seconds');
expect(clipLength(59.7) === '1:00' && clipLength(115) === '1:55', 'a clip of a minute or more reads as a clock');
console.log(
  '2 checks passed:\n  a record in an entry’s metadata is no row, and plain details stay\n  a clip’s length is seconds, then a clock',
);
