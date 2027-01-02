/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how the Agent view changes the operator's settings (`workings.ts`) and of the guards on what it
 * reads, which run under Node with no page.
 *
 * The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/admin/workings.test.ts --file /tmp/workings-test.mjs --platform node
 * node /tmp/workings-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { DEMO_WORKINGS, demoVersions, previewDemoAgent, saveDemoAgent } from './demoWorkings';
import {
  byPriority,
  carriedTokens,
  changesBetween,
  found,
  isFirstStep,
  isHistory,
  isPreview,
  isStoredControls,
  isWorkings,
  offeredTo,
  withEntry,
  withHouseRules,
  withValue,
  type Controls,
} from './workings';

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

const same = (one: unknown, other: unknown): boolean => JSON.stringify(one) === JSON.stringify(other);

let draft: Controls = withEntry({}, 'skills', 'cinematic', { priority: 90 });
draft = withEntry(draft, 'skills', 'cinematic', { on: false });
expect(same(draft, { skills: { cinematic: { priority: 90, on: false } } }), 'an entry keeps what was set of it before');
draft = withEntry(draft, 'skills', 'cinematic', { on: undefined });
expect(same(draft, { skills: { cinematic: { priority: 90 } } }), 'a field put back as shipped leaves the entry');
expect(same(withEntry(draft, 'skills', 'cinematic', { priority: undefined }), {}), 'an entry with nothing set leaves the document');

expect(same(withValue({}, 'dials', 'effort', 'max'), { dials: { effort: 'max' } }), 'a moved dial is in the document');
expect(same(withValue({ dials: { effort: 'max' } }, 'dials', 'effort', undefined), {}), 'a dial put back is not');
expect(same(withValue({}, 'rules', 'take_first', false), { rules: { take_first: false } }), 'a rule switched off is in the document');
expect(same(withValue({ rules: { take_first: false } }, 'rules', 'take_first', true), {}), 'a rule switched on again is not');
expect(same(withHouseRules(withHouseRules({}, 'Be brief.'), ''), {}), 'cleared house rules leave the document');

const texts = changesBetween({}, { ...draft, dials: { effort: 'max' }, rules: { take_first: false }, house_rules: 'Be brief.' }, DEMO_WORKINGS).map(
  (change) => change.text,
);
expect(
  same(texts, [
    'Effort: as shipped → Maximum',
    'Approve the shot before it is made: as shipped → off',
    'cinematic, priority: as shipped → 90',
    'House rules: changed',
  ]),
  `each change is told in words, not ${JSON.stringify(texts)}`,
);
expect(changesBetween(draft, draft, DEMO_WORKINGS).length === 0, 'a document does not differ from itself');

const names = byPriority(DEMO_WORKINGS.skills, { skills: { video: { priority: 10 }, movie: { priority: 80 } } }, 50).map((skill) => skill.name);
expect(names[0] === 'movie' && names.at(-1) === 'video', 'the highest priority comes first and the lowest last');
expect(offeredTo(['all'], 'music', 'all') && !offeredTo(['media'], 'music', 'all'), 'a skill for every kind is offered to each');
expect(found(' CINE  film', 'cinematic', 'A film') && !found('opera', 'cinematic'), 'every typed word has to be somewhere');

const all = carriedTokens(DEMO_WORKINGS.tools, {}, false);
const some = carriedTokens(DEMO_WORKINGS.tools, {}, true);
const [core] = DEMO_WORKINGS.tools.filter((tool) => tool.core);
expect(some > 0 && some < all / 2, 'on demand, a request carries the core tools alone');
expect(core !== undefined && carriedTokens(DEMO_WORKINGS.tools, { tools: { [core.name]: { on: false } } }, true) === some - core.tokens, 'a tool switched off is not carried');

expect(isWorkings(DEMO_WORKINGS), 'the demo’s agent is one the page accepts');
expect(!isWorkings({ ...DEMO_WORKINGS, tools: [{ name: 'ads' }] }), 'a tool without its figures is refused');
expect(!isStoredControls({ controls: { skills: { cinematic: { priority: 'high' } } }, version: null, ready: true }), 'a priority in words is refused');
expect(isPreview(previewDemoAgent({ text: 'a cinematic film', discipline: 'media', controls: {} })), 'the demo’s trial is one the page accepts');
expect(!isFirstStep({ model: 'x', words: '', calls: [{ tool: 'skill' }], tokens: { input: 1, output: 1 }, cost_usd: 0 }), 'a call without its arguments is refused');

saveDemoAgent(draft, 'Cinema first', null);
let refused = false;
try {
  saveDemoAgent({}, '', null);
} catch {
  refused = true;
}
expect(refused, 'a save made over another version is refused');
expect(isHistory({ versions: demoVersions() }) && demoVersions()[0]?.note === 'Cinema first', 'a saved version is in the history');

console.log('workings: all checks passed');
