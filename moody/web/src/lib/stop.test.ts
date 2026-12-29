/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the card under a stopped conversation reads (`stop.ts`), which run under Node with
 * no page.
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/stop.test.ts --file /tmp/stop-test.mjs --platform node
 * node /tmp/stop-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Me } from './api';
import { canGoOn, goOnWords, nextStep, standingStop } from './stop';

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

const stop = { type: 'error', limit: 'credits' as const };
check(standingStop([{ type: 'user' }, stop, { type: 'end' }], []) === stop, 'a stop stands after its turn ends');
check(standingStop([stop, { type: 'user' }], []) === null, 'until the person says something');
check(standingStop([{ type: 'user' }, { type: 'error', limit: null }], []) === null, 'any other error has no card');
check(standingStop([{ type: 'user' }, { type: 'error', limit: 'chatgpt_plan' as const }], []) === null, 'nor theirs');

const [user, said, step, run] = [{ type: 'user' }, { type: 'agent' }, { type: 'tool' }, { type: 'scheduled' }];
const undone = [{ id: '1', title: 'Render', status: 'pending' as const }];
check(standingStop([user, stop, step, said, step, said], []) === null, 'work that went on past a refused step and left nothing has no card');
check(standingStop([user, stop, said, step, said, run, step, said], []) === null, 'nor once a scheduled run came after it');
check(standingStop([user, stop, said, step, said], undone) === stop, 'a step still to do keeps it');
check(standingStop([user, stop, step, said], []) === stop, 'and so does a stop the agent only told of');
check(standingStop([user, stop, run, step, said, step, said], []) === stop, 'what a scheduled run does is not that work');

const me = (over: Partial<Me>): Me => ({ id: 'a', email: '', credits: 0, max_sessions: null, ...over });
check(!canGoOn('credits', me({})), 'no credits, no going on');
check(canGoOn('credits', me({ credits: 20 })), 'credits arrived');
check(!canGoOn('plan', me({ credits: 300, engines_open: false })), 'free credits open no engine');
check(canGoOn('plan', me({ engines_open: true })), 'a plan arrived');
check(canGoOn('budget', null), 'the limit of one turn is the person’s own');

const plan = [
  { id: '1', title: 'Draw', status: 'done' as const },
  { id: '2', title: 'Animate', status: 'active' as const },
];
check(nextStep(undefined, plan) === 'Animate', 'the plan names the next step');
check(nextStep(['Render'], plan) === 'Render', 'what the stop told comes first');
check(goOnWords('budget', 'Animate') === 'Continue this session from where you stopped: Animate', 'and it is what is sent');
check(goOnWords('video', 'Animate') === 'Yes, show me it moving.', 'and where the credits left are the glimpse’s, the word to make it');
check(canGoOn('video', null), 'which needs nothing first');
