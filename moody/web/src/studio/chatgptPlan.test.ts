/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the studio decides about the person's ChatGPT plan (`chatgptPlan.ts`), which run
 * under Node with no page.
 *
 * They hold what a plausible change could break unseen: the plan's models are listed whatever
 * engine is chosen while another engine's models stay out, choosing a plan's model under another
 * engine saves Moody's engine with it in one change and under Moody's saves the model alone, a
 * turn on the person's own key names the plan only for a model of the plan, and the account's
 * plan is read from `GET /v1/me` and left out of one from a control plane that offers none. The
 * package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/chatgptPlan.test.ts --file /tmp/chatgpt-plan-test.mjs --platform node
 * node /tmp/chatgpt-plan-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { isMe, type AgentModel, type AgentModels } from '../lib/api';
import { AGENT_LOOP_SETTING, AGENT_MODEL_SETTING } from '../lib/catalog';
import { isPlanModelId, listedModels, modelChoice, ranOnPlan } from './chatgptPlan';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless a condition holds.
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

/**
 * A model as the control plane offers it.
 *
 * @param id Its identifier.
 * @param provider Who serves it.
 * @param loops The loops that run it.
 * @returns The model.
 */
function model(id: string, provider: string, loops: string[]): AgentModel {
  const free = provider === 'chatgpt';
  return {
    id,
    provider,
    label: id,
    context: 200_000,
    price: free ? { input: 0, output: 0 } : { input: 3, output: 15 },
    can: ['tools'],
    loops,
    featured: false,
  };
}

/** An offer of both loops with a connected plan: a Claude model both run, one Moody runs, and the plan's. */
const OFFER: AgentModels = {
  loops: [
    { value: 'claude_sdk', label: 'Claude', help: '' },
    { value: 'moody', label: 'Moody', help: '' },
  ],
  default_loop: 'claude_sdk',
  default_model: 'claude-sonnet-5-5',
  models: [
    model('claude-sonnet-5-5', 'anthropic', ['claude_sdk', 'moody']),
    model('deepseek/deepseek-v4.1-flash', 'deepseek', ['moody']),
    model('chatgpt:gpt-5.5', 'chatgpt', ['moody']),
  ],
};

check('the plan’s models are listed under any engine, and another engine’s models stay out', () => {
  const ids = listedModels(OFFER, 'claude_sdk').map((listed) => listed.id);
  expect(ids.join() === 'claude-sonnet-5-5,chatgpt:gpt-5.5', `listed under Claude: ${ids.join()}`);
  expect(listedModels(OFFER, 'moody').length === 3, 'Moody lists all three');
});

check('a plan’s model chosen under another engine saves Moody’s engine with it', () => {
  const settings = modelChoice(OFFER, 'claude_sdk', 'chatgpt:gpt-5.5');
  expect(settings[AGENT_MODEL_SETTING] === 'chatgpt:gpt-5.5', 'the model is saved');
  expect(settings[AGENT_LOOP_SETTING] === 'moody', 'the engine moves to Moody');
});

check('a model the engine runs, and the default, save the model alone', () => {
  expect(Object.keys(modelChoice(OFFER, 'moody', 'chatgpt:gpt-5.5')).join() === AGENT_MODEL_SETTING, 'under Moody');
  expect(Object.keys(modelChoice(OFFER, 'claude_sdk', 'claude-sonnet-5-5')).join() === AGENT_MODEL_SETTING, 'Claude');
  expect(Object.keys(modelChoice(OFFER, 'claude_sdk', '')).join() === AGENT_MODEL_SETTING, 'the default');
});

check('a turn on the person’s own key names the plan only for a model of the plan', () => {
  expect(ranOnPlan({ own_key: true, model: 'chatgpt:gpt-5.5' }), 'a plan’s model on their own key');
  expect(!ranOnPlan({ own_key: true, model: 'claude-sonnet-5-5' }), 'their Claude key');
  expect(!ranOnPlan({ own_key: false, model: 'chatgpt:gpt-5.5' }), 'not on their own key');
  expect(!ranOnPlan({ own_key: true, model: null }), 'no model named');
  expect(isPlanModelId('chatgpt:gpt-5.5') && !isPlanModelId('openai/gpt-6.2-astra'), 'identifiers');
});

check('the account’s plan is read, and is left out where the control plane offers none', () => {
  const account = { id: 'a', email: 'a@example.com', credits: 1, max_sessions: null };
  expect(isMe({ ...account, chatgpt: { offered: true, connected: true, email: 'a@example.com' } }), 'a connected plan');
  expect(isMe({ ...account, chatgpt: { offered: true, connected: false, email: null } }), 'no plan connected');
  expect(isMe(account), 'a control plane that offers none');
  expect(!isMe({ ...account, chatgpt: { offered: true } }), 'a plan of the wrong shape');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
