/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the Video and cinema view works out before it draws (`approaches.ts`) and of the guard on
 * the list it reads, which run under Node with no page.
 *
 * The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/admin/approaches.test.ts --file /tmp/approaches-test.mjs --platform node
 * node /tmp/approaches-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { isApproachList } from './api';
import { grouped, holds, isSecure, searchFor, secondsText, viewOf } from './approaches';
import { DEMO_APPROACHES } from './demoApproaches';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

expect(viewOf('') === 'figures' && viewOf('?view=nothing') === 'figures', 'an address with no view it knows shows the figures');
expect(viewOf(searchFor('', 'video')) === 'video', 'the view written in the address is the one read back');
expect(viewOf(searchFor('?demo', 'agent')) === 'agent', 'the agent has a view of its own');
expect(searchFor('?demo', 'video') === '?demo&view=video', 'turning to a view keeps the demo');
expect(searchFor('?demo&view=video', 'figures') === '?demo', 'turning back leaves only what else was asked');
expect(searchFor('?view=video', 'figures') === '', 'the figures need no query at all');

expect(isSecure('https://www.youtube.com/watch?v=6a_1vLkNc7g'), 'an https address is a link');
expect(
  ![undefined, '', 'http://example.com', 'javascript:alert(1)', 'data:text/html,x', '//example.com', 'example.com'].some(isSecure),
  'nothing but an https address is a link',
);

const { groups, approaches } = DEMO_APPROACHES;
const beats = approaches.find((approach) => approach.id === 'vibe-sampling');
expect(beats !== undefined && holds(beats, '  BOOM   nobody '), 'every typed word may match its own field');
expect(beats !== undefined && !holds(beats, 'boom blender'), 'a word that matches nothing leaves the way out');
expect(beats !== undefined && holds(beats, 'vibé'), 'accents do not keep a word from matching');
expect(
  grouped(groups, approaches, '').map((group) => group.name).join() === groups.join(),
  'the groups come in the list’s order',
);
expect(grouped(groups, approaches, 'boom bap').length === 1, 'a group with nothing to show is left out');
expect(secondsText([4, 30]) === '4 to 30 s' && secondsText(null) === '—', 'a length reads as its two ends');

expect(isApproachList(DEMO_APPROACHES), 'the demo’s list is one the page accepts');
expect(!isApproachList({ groups, approaches, models: { video: [] } }), 'a list without every kind of model is refused');
expect(
  !isApproachList({ ...DEMO_APPROACHES, approaches: [{ ...approaches[0], source: {} }] }),
  'a way with no creator is refused',
);

console.log('approaches: all checks passed');
