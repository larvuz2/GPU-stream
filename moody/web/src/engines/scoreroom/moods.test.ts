/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the moods and how one is run and fitted (`moods.ts`, `moods.json`), which run under
 * Node with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { isNumber } from '../../lib/narrow';
import data from './moods.json';
import { readMoods, readSteps, retimed, runSteps, StepError, timeMap, withNames, type Step } from './moods';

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

/** Whether two numbers are the same to a microsecond. */
const same = (one: number, other: number): boolean => Math.abs(one - other) < 1e-6;

/** Whether what runs throws. */
function refuses(work: () => unknown): boolean {
  try {
    work();
    return false;
  } catch {
    return true;
  }
}

const moods = readMoods(data);
check(moods.length >= 12 && new Set(moods.map((mood) => mood.id)).size === moods.length, 'twelve moods, each with its own id');
for (const mood of moods) {
  const kept = new Set<string>();
  for (const step of mood.steps) {
    check(!refuses(() => withNames(step.args, new Map([...kept].map((name) => [name, 1])))), `${mood.id} names only what it kept before`);
    if (step.as !== null) {
      kept.add(step.as);
    }
  }
  check(mood.steps.some((step) => step.call === 'add_strokes') && mood.line.length > 0, `${mood.id} paints, and says what it is for`);
}
check(refuses(() => readMoods([{ id: 'a' }])) && refuses(() => readMoods({})) && refuses(() => readSteps([{ args: {} }])), 'another shape is refused');

check(JSON.stringify(withNames({ a: ['$x', { b: '$x' }], c: 'y' }, new Map([['x', 7]]))) === '{"a":[7,{"b":7}],"c":"y"}', 'a kept value stands wherever it is named');
check(refuses(() => withNames('$gone', new Map())), 'and only a kept one');

let log: string[] = [];
let running = 0;
let most = 0;
const call = async (name: string, args: Record<string, unknown>): Promise<unknown> => {
  running += 1;
  most = Math.max(most, running);
  await new Promise((resolve) => setTimeout(resolve, 5));
  running -= 1;
  if (name === 'fail') {
    throw new Error('No.');
  }
  log.push(`${name}:${isNumber(args.id) ? args.id : ''}`);
  return { soundId: log.length };
};
const step = (name: string, as: string | null = null, args: Record<string, unknown> = {}): Step => ({ call: name, args, as });
await runSteps([step('make', 'a'), step('make', 'b'), step('use', null, { id: '$b' })], call, new Map(), (one) => one.call === 'make');
check(most === 2 && log.join() === 'make:,make:,use:2', 'steps that may run together do, and the rest in order');
log = [];
let failed: unknown = null;
await runSteps([step('one'), step('fail'), step('two')], call, new Map()).catch((failure: unknown) => {
  failed = failure;
});
check(failed instanceof StepError && failed.index === 1 && failed.message === 'Step 2 of 3 (fail) failed: No.' && log.join() === 'one:', 'the first failure stops the list and says which');

const turns = [0, 8, 16, 24];
const plain = timeMap(turns, [], 32, 24);
check(same(plain(0), 0) && same(plain(8), 6) && same(plain(20), 15) && same(plain(32), 24), 'with no marks, in proportion');
const snapped = timeMap(turns, [7, 13, 19], 32, 24);
check(same(snapped(8), 7) && same(snapped(16), 13) && same(snapped(24), 19) && same(snapped(32), 24), 'each turn takes the film’s mark near it');
check(same(snapped(4), 3.5) && same(snapped(12), 10), 'and runs straight between them');
const far = timeMap(turns, [2], 32, 24);
check(same(far(8), 6), 'a mark farther than 12% of the film is left');
const order = timeMap(turns, [13.9], 32, 100);
check([8, 16, 24].every((at, index, all) => order(at) > order(all[index - 1] ?? 0)), 'the turns keep their order');
const crowded = timeMap(turns, [11, 11.5], 32, 40);
check(crowded(8) < crowded(16) && crowded(16) < crowded(24), 'two near marks are not taken out of order');

const stroked = retimed(
  { strokes: [{ soundId: 3, startSec: 4, durationSec: 4, row: 2, fadeInSec: 9 }, { soundId: 4, startSec: 24, durationSec: 8 }] },
  snapped,
);
check(
  JSON.stringify(stroked) ===
    '{"strokes":[{"soundId":3,"startSec":3.5,"durationSec":3.5,"row":2,"fadeInSec":3.5},{"soundId":4,"startSec":19,"durationSec":5}],"snap":false}',
  'strokes keep their sound and row, move and stretch, and end where the film does',
);
