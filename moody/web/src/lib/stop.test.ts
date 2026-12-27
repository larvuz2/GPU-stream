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
check(standingStop([{ type: 'user' }, stop, { type: 'end' }]) === stop, 'a stop stands after its turn ends');
check(standingStop([stop, { type: 'user' }]) === null, 'until the person says something');
check(standingStop([{ type: 'user' }, { type: 'error', limit: null }]) === null, 'any other error has no card');
check(standingStop([{ type: 'user' }, { type: 'error', limit: 'chatgpt_plan' as const }]) === null, 'nor theirs');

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
check(goOnWords('budget', 'Animate') === 'Continue from where you stopped: Animate', 'and it is what is sent');
check(goOnWords('video', 'Animate') === 'Yes, show me it moving.', 'and where the credits left are the glimpse’s, the word to make it');
check(canGoOn('video', null), 'which needs nothing first');
