/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the rules of the question of how a person found the product (`sourceQuestion.ts`),
 * which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: only an account the control plane says
 * was not asked is asked, so one from a control plane that keeps no answer never sees a question it
 * cannot keep; and only the answer that asks where carries what was written, trimmed and cut, and
 * none where nothing was. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/sourceQuestion.test.ts --file /tmp/source-test.mjs --platform node
 * node /tmp/source-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Me } from '../lib/api';
import { catalog, OTHER_SOURCE } from '../lib/catalog';
import { answerReport, DETAIL_LIMIT, shouldAsk } from './sourceQuestion';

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

const ME: Me = { id: 'a', email: 'a@example.com', credits: 0, max_sessions: null };

expect(shouldAsk({ ...ME, source: { asked: false } }), 'an account not asked yet is asked');
expect(!shouldAsk({ ...ME, source: { asked: true } }), 'an account that answered or skipped is not');
expect(!shouldAsk(ME), 'an account from a control plane that keeps no answer is not');
expect(!shouldAsk(null), 'an account not read yet is not');

expect(
  catalog.signup_sources.some((source) => source.id === OTHER_SOURCE),
  'the catalog offers the answer that asks where',
);

const picked = answerReport('friend', 'ignored');
expect(picked.answer === 'friend' && picked.detail === undefined, 'a picked answer carries nothing written');

const written = answerReport(OTHER_SOURCE, '  a podcast  ');
expect(written.detail === 'a podcast', 'what was written is trimmed');

const blank = answerReport(OTHER_SOURCE, '   ');
expect(blank.answer === OTHER_SOURCE && blank.detail === undefined, 'nothing written carries no detail');

const long = answerReport(OTHER_SOURCE, 'x'.repeat(DETAIL_LIMIT * 2));
expect((long.detail?.length ?? 0) <= DETAIL_LIMIT, 'a long answer is cut');

console.log('sourceQuestion: all checks passed');
