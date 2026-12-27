/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the scheduled task form's state to request (`form.ts`), which run under Node with no
 * page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/schedule/form.test.ts --file /tmp/form-test.mjs --platform node
 * node /tmp/form-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Task } from '../../lib/api';
import { blockedBy, changeBody, createBody, formOf, newForm, sentence, type Form } from './form';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Holds one value to another.
 *
 * @param got What came out.
 * @param want What was to.
 * @throws Error Where they differ.
 */
function same(got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    throw new Error(`got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
  }
}

const SP = 'America/Sao_Paulo';
/** Saturday 26 December 2026, 12:00 in São Paulo. */
const NOW = Date.parse('2026-12-26T15:00:00Z');
const filled = (change: Partial<Form>): Form => ({ ...newForm(SP, NOW), instructions: ' Post the teaser ', ...change });

check('a one-off sends its moment in the task’s zone', () => {
  same(createBody(filled({}), NOW), {
    instructions: 'Post the teaser',
    run_at: '2026-12-26T16:00:00.000Z',
    timezone: SP,
    may_post: [],
    may_make_video: false,
  });
  same(createBody(filled({ when: 'tonight' }), NOW).run_at, '2026-12-26T23:00:00.000Z');
  same(createBody(filled({ when: 'morning' }), NOW).run_at, '2026-12-27T12:00:00.000Z');
  same(createBody(filled({ when: 'pick', date: '2027-01-04', time: '18:30' }), NOW).run_at, '2027-01-04T21:30:00.000Z');
});

check('a repeat sends its rule and no moment', () => {
  const body = createBody(filled({ often: 'weekly', days: ['thu', 'mon'], time: '09:00' }), NOW);
  same(body.repeats, { every: 'week', days: ['mon', 'thu'], at: '09:00' });
  same(body.run_at, undefined);
  same(createBody(filled({ often: 'weekdays' }), NOW).repeats, {
    every: 'week',
    days: ['mon', 'tue', 'wed', 'thu', 'fri'],
    at: '09:00',
  });
  same(createBody(filled({ often: 'hourly' }), NOW).repeats, { every: 'hour', interval: 2 });
});

check('a form says what keeps it from being saved', () => {
  same(blockedBy(filled({ instructions: ' ' }), NOW), 'Say what Moody should do.');
  same(blockedBy(filled({ when: 'pick', date: '2026-12-20' }), NOW), 'That time has passed.');
  same(blockedBy(filled({ when: 'pick', date: '' }), NOW), 'Pick a date and a time.');
  same(blockedBy(filled({ often: 'weekly', days: [] }), NOW), 'Pick a day.');
  same(blockedBy(filled({ often: 'hourly', interval: 40 }), NOW), 'Repeat every 1 to 24 hours.');
  same(blockedBy(filled({}), NOW), null);
});

check('the sentence says the choice back', () => {
  same(
    sentence(filled({ often: 'weekly' }), NOW),
    'Runs every Monday at 09:00, São Paulo time. Next: Mon 28 Dec at 09:00.',
  );
  same(sentence(filled({}), NOW), 'Runs once, in 1 hour, São Paulo time.');
  same(sentence(filled({ often: 'hourly' }), NOW), 'Runs every 2 hours.');
  same(sentence(filled({ often: 'weekly', days: [] }), NOW), null);
});

const task: Task = {
  id: 't',
  project_id: 'p',
  project_name: 'Film',
  title: 'Monday clips',
  instructions: 'Cut the clips.',
  status: 'active',
  paused_reason: null,
  repeats: { every: 'week', days: ['mon'], at: '09:00' },
  repeats_text: 'Mondays at 09:00',
  timezone: SP,
  next_run_at: '2026-12-28T12:00:00Z',
  may_post: [{ id: 's', network: 'tiktok', name: 'Club', handle: '@club', url: null, needs_reconnect: false }],
  may_make_video: false,
  made_by: 'person',
  created_at: '2026-12-01T00:00:00Z',
  running: false,
  last_run: null,
};

check('a change sends only what changed', () => {
  const form = formOf(task, NOW);
  same(changeBody(task, form, NOW), {});
  same(changeBody(task, { ...form, title: 'Clips' }, NOW), { title: 'Clips' });
  same(changeBody(task, { ...form, time: '10:00' }, NOW), {
    repeats: { every: 'week', days: ['mon'], at: '10:00' },
    timezone: SP,
  });
  same(changeBody(task, { ...form, mayPost: [], mayMakeVideo: true }, NOW), { may_post: [], may_make_video: true });
  same(changeBody(task, { ...form, often: 'once', when: 'hour' }, NOW), {
    repeats: null,
    run_at: '2026-12-26T16:00:00.000Z',
    timezone: SP,
  });
});

check('a rule that varies its minute keeps it through a change, unless it is made to run once', () => {
  const varying: Task = { ...task, repeats: { every: 'week', days: ['mon'], at: '09:00', vary_minutes: 30 } };
  const form = formOf(varying, NOW);
  same(changeBody(varying, form, NOW), {});
  same(changeBody(varying, { ...form, time: '10:00' }, NOW).repeats, {
    every: 'week',
    days: ['mon'],
    at: '10:00',
    vary_minutes: 30,
  });
  same(changeBody(varying, { ...form, often: 'hourly' }, NOW).repeats, { every: 'hour', interval: 2, vary_minutes: 30 });
  same(changeBody(varying, { ...form, often: 'once', when: 'hour' }, NOW), {
    repeats: null,
    run_at: '2026-12-26T16:00:00.000Z',
    timezone: SP,
  });
});

check('a rule that varies its minute is promised no next time', () => {
  same(
    sentence(filled({ often: 'daily', varyMinutes: 30 }), NOW),
    'Runs every day at 09:00, up to 30 minutes later, São Paulo time.',
  );
  same(sentence(filled({ often: 'hourly', interval: 1, varyMinutes: 59 }), NOW), 'Runs every hour, at a different minute each time.');
});

console.log(`${String(passed.length)} checks passed`);
