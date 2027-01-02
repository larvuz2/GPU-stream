/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the time words (`when.ts`), which run under Node with no page. The package has no test
 * runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/schedule/when.test.ts --file /tmp/when-test.mjs --platform node
 * node /tmp/when-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { datedWords, fullWords, instantOf, nextAfter, repeatWords, soonWords, wallAt, whenWords, zoneWords } from './when';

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
const TOKYO = 'Asia/Tokyo';
const NY = 'America/New_York';
/** Saturday 26 December 2026, 12:00 in São Paulo. */
const NOW = Date.parse('2026-12-26T15:00:00Z');
const after = (minutes: number): number => NOW + minutes * 60_000;

check('a near time is counted and a far one is dated', () => {
  same(whenWords(NOW, NOW, SP), 'due now');
  same(whenWords(after(5), NOW, SP), 'in 5 minutes');
  same(whenWords(after(1), NOW, SP), 'in 1 minute');
  same(whenWords(after(120), NOW, SP), 'in 2 hours');
  same(whenWords(Date.parse('2026-12-27T01:00:00Z'), NOW, SP), 'today at 22:00');
  same(whenWords(Date.parse('2026-12-27T12:00:00Z'), NOW, SP), 'tomorrow at 09:00');
  same(whenWords(Date.parse('2026-12-27T12:00:00Z'), NOW, SP, true), 'tomorrow 09:00');
  same(whenWords(Date.parse('2026-12-25T12:00:00Z'), NOW, SP), 'yesterday at 09:00');
  same(whenWords(Date.parse('2027-01-04T12:00:00Z'), NOW, SP), 'Mon 4 Jan at 09:00');
  same(whenWords(Date.parse('2027-12-06T12:00:00Z'), NOW, SP), 'Mon 6 Dec 2027 at 09:00');
});

check('a moment is said on the viewer’s clock, whatever zone the task keeps', () => {
  const at = Date.parse('2026-12-27T12:00:00Z');
  same(whenWords(at, NOW, TOKYO), 'today at 21:00');
  same(whenWords(at, NOW, 'UTC'), 'tomorrow at 12:00');
  same(fullWords(at, NOW, SP, SP), 'Sunday 27 December at 09:00, São Paulo time');
  same(fullWords(at, NOW, SP, TOKYO), 'Sunday 27 December at 09:00, São Paulo time (21:00 your time)');
  same(fullWords(Date.parse('2027-01-04T23:00:00Z'), NOW, SP, TOKYO), 'Monday 4 January 2027 at 20:00, São Paulo time (Tue 08:00 your time)');
  same(zoneWords(NY), 'New York time');
  same(zoneWords('UTC'), 'UTC');
});

check('what happened is dated, never due', () => {
  same(datedWords(after(-5), NOW, SP), 'today 11:55');
  same(datedWords(after(-5), NOW, SP, true), 'today at 11:55');
  same(datedWords(Date.parse('2026-12-25T12:00:00Z'), NOW, SP), 'yesterday 09:00');
  same(datedWords(Date.parse('2026-12-21T12:00:00Z'), NOW, SP), 'Mon 21 Dec 09:00');
});

check('the header is as short as a header takes', () => {
  same(soonWords(after(5), NOW, SP), 'in 5m');
  same(soonWords(after(120), NOW, SP), 'in 2h');
  same(soonWords(after(60 * 26), NOW, SP), 'tomorrow');
  same(soonWords(Date.parse('2026-12-29T12:00:00Z'), NOW, SP), 'Tue');
  same(soonWords(Date.parse('2027-01-09T12:00:00Z'), NOW, SP), '9 Jan');
});

check('a wall time a change of clocks skips runs at the next there is, and a repeated one once', () => {
  const skipped = instantOf({ year: 2027, month: 3, day: 14, hour: 2, minute: 30 }, NY);
  same(wallAt(skipped, NY), { year: 2027, month: 3, day: 14, hour: 3, minute: 30 });
  const repeated = instantOf({ year: 2027, month: 11, day: 7, hour: 1, minute: 30 }, NY);
  same(new Date(repeated).toISOString(), '2027-11-07T05:30:00.000Z');
});

check('a rule’s next run is in its own zone, and a day a month lacks is its last', () => {
  const monday = nextAfter({ every: 'week', days: ['mon'], at: '09:00' }, SP, NOW);
  same(new Date(monday ?? 0).toISOString(), '2026-12-28T12:00:00.000Z');
  const today = nextAfter({ every: 'day', at: '13:00' }, SP, NOW);
  same(new Date(today ?? 0).toISOString(), '2026-12-26T16:00:00.000Z');
  const last = nextAfter({ every: 'month', day: 31, at: '09:00' }, SP, Date.parse('2027-02-01T00:00:00Z'));
  same(new Date(last ?? 0).toISOString(), '2027-02-28T12:00:00.000Z');
  same(nextAfter({ every: 'hour', interval: 2 }, SP, NOW), null);
});

check('a rule reads as a person says it', () => {
  same(repeatWords({ every: 'week', days: ['mon', 'thu'], at: '09:00' }), 'every Monday and Thursday at 09:00');
  same(repeatWords({ every: 'week', days: ['mon', 'tue', 'wed', 'thu', 'fri'], at: '09:00' }), 'every weekday at 09:00');
  same(repeatWords({ every: 'month', day: 22, at: '09:00' }), 'on the 22nd of every month at 09:00');
  same(repeatWords({ every: 'hour', interval: 1 }), 'every hour');
});

check('a rule that varies its minute says how, and promises no exact one', () => {
  same(repeatWords({ every: 'hour', interval: 1, vary_minutes: 59 }), 'every hour, at a different minute each time');
  same(repeatWords({ every: 'hour', interval: 3, vary_minutes: 10 }), 'every 3 hours, at a different minute each time');
  same(repeatWords({ every: 'day', at: '09:00', vary_minutes: 30 }), 'every day at 09:00, up to 30 minutes later');
  same(repeatWords({ every: 'week', days: ['mon'], at: '09:00', vary_minutes: 1 }), 'every Monday at 09:00, up to 1 minute later');
});

console.log(`${String(passed.length)} checks passed`);
