/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how the week's allowance reads (`usage.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: the tone turns amber at 75% and red at 90%
 * and a percent past either end stays in range; the pace says the allowance lasts when the share
 * used trails the share of the week gone and names the day it runs out when it leads, never reads a
 * busy first hour as a week's pace, and says so plainly once the allowance is spent; the reset is
 * written as today, tomorrow, or a weekday in the time zone given, not the machine's; and what an
 * account can spend counts the allowance left beside its credits, so a spent balance with
 * allowance left is not low; and an account on its free credits is told its free minutes on the one
 * machine it can start. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/billing/usage.test.ts --file /tmp/usage-test.mjs --platform node
 * node /tmp/usage-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Me, UsageWeek } from '../../lib/api';
import { isLow, machineTime, spendable } from './credits';
import { paceText, resetText, toneFor, weekPlace, type TimeOptions } from './usage';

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

/** A day, in milliseconds. */
const DAY = 24 * 60 * 60 * 1000;

/** Monday 7 December 2026, 22:00 in UTC: the start of the weeks checked here. */
const START = Date.UTC(2026, 11, 7, 22);

/** The time zone and locale the checks write times in. */
const UTC: TimeOptions = { locale: 'en-GB', timeZone: 'UTC' };

/**
 * Makes a week from Monday 22:00 to the next, with a share of it used.
 *
 * @param percent How much is used.
 * @returns The week.
 */
function weekAt(percent: number): UsageWeek {
  return {
    used: percent * 10,
    limit: 1000,
    percent,
    starts_at: new Date(START).toISOString(),
    resets_at: new Date(START + 7 * DAY).toISOString(),
  };
}

check('the tone turns amber at 75% and red at 90%, and stays in range past either end', () => {
  expect(toneFor(74) === 'calm' && toneFor(0) === 'calm', 'under 75% is the usual ink');
  expect(toneFor(75) === 'warn' && toneFor(89) === 'warn', '75% to 89% is amber');
  expect(toneFor(90) === 'high' && toneFor(100) === 'high', 'from 90% is red');
  expect(toneFor(104) === 'high' && toneFor(-3) === 'calm', 'a percent past either end reads as that end');
});

check('the pace lasts while the share used trails the share of the week gone', () => {
  const halfway = START + 3.5 * DAY;
  expect(paceText(weekAt(40), 0, halfway, UTC).includes('lasts until it resets'), 'trailing lasts');
  expect(paceText(weekAt(50), 0, halfway, UTC).includes('lasts until it resets'), 'level lasts');
});

check('the pace names the day the allowance runs out when the share used leads', () => {
  // Two days and a half in with 80% used, it runs out a little past three days in: Friday.
  const text = paceText(weekAt(80), 0, START + 2.5 * DAY, UTC);
  expect(text.includes('runs out') && text.includes('before it resets'), `it says it runs out: ${text}`);
  expect(text.includes('tomorrow'), `it names the day it runs out on: ${text}`);
  const later = paceText(weekAt(30), 0, START + DAY, UTC);
  expect(later.includes('on Friday'), `a day further off is named by its weekday: ${later}`);
});

check('a busy first hour does not read as the whole week’s pace', () => {
  const text = paceText(weekAt(10), 0, START + 60 * 60 * 1000, UTC);
  expect(text.includes('lasts until it resets'), `a tenth used in the first hour lasts: ${text}`);
});

check('a spent allowance is said plainly, with the extra credits where there are any', () => {
  const now = START + 4 * DAY;
  expect(paceText(weekAt(100), 50, now, UTC).includes('extra credits'), 'credits left are named');
  expect(!paceText(weekAt(100), 0, now, UTC).includes('extra credits'), 'none left names none');
  expect(paceText(weekAt(0), 0, now, UTC).includes('haven’t used'), 'nothing used says so');
});

check('the reset is today, tomorrow, or a weekday in the time zone given', () => {
  const resets = new Date(START + 7 * DAY).toISOString();
  expect(resetText(resets, START + 6.95 * DAY, UTC) === 'Resets today 22:00', resetText(resets, START + 6.95 * DAY, UTC));
  expect(resetText(resets, START + 6 * DAY, UTC) === 'Resets tomorrow 22:00', resetText(resets, START + 6 * DAY, UTC));
  expect(resetText(resets, START + 2 * DAY, UTC) === 'Resets Monday 22:00', resetText(resets, START + 2 * DAY, UTC));
  // In Tokyo the same moment is Tuesday morning, two days from Sunday there.
  const tokyo = resetText(resets, START + 5.2 * DAY, { locale: 'en-GB', timeZone: 'Asia/Tokyo' });
  expect(tokyo === 'Resets Tuesday 7:00', tokyo);
});

check('the day of the week counts from one and stops at the last', () => {
  expect(weekPlace(weekAt(0), START + 10 * 60 * 1000).day === 1, 'the first minutes are day 1');
  const place = weekPlace(weekAt(0), START + 4.5 * DAY);
  expect(place.day === 5 && place.days === 7, `four and a half days in is day 5 of 7, not ${String(place.day)}`);
  expect(weekPlace(weekAt(0), START + 9 * DAY).day === 7 && weekPlace(weekAt(0), START + 9 * DAY).gone === 1, 'past the reset stays on the last day');
});

check('what an account can spend counts the allowance left beside its credits', () => {
  const me: Me = {
    id: 'a',
    email: 'a@example.com',
    credits: 0,
    max_sessions: null,
    usage: { plan: { id: 'plus', name: 'Plus' }, week: weekAt(40), extra: { credits: 0 } },
  };
  expect(spendable(me) > me.credits, 'the allowance left adds to the credits');
  expect(!isLow(me, null), 'spent credits with allowance left are not low');
  const spent: Me = { ...me, usage: { plan: null, week: null, extra: { credits: 0 } } };
  expect(isLow(spent, null), 'spent credits with no allowance are low');
  const older: Me = { id: 'b', email: 'b@example.com', credits: 12, max_sessions: null };
  expect(spendable(older) === older.credits, 'an account without usage has its credits alone');
});

check('an account on its free credits reads its free minutes, not hours of machines it cannot start', () => {
  const paid: Me = { id: 'c', email: 'c@example.com', credits: 300, max_sessions: null, free: null };
  const free = (minutes: number, credits = 300): Me => ({
    ...paid,
    credits,
    free: { clips_left: 1, engine_minutes: { blender: minutes }, throwaway_mail: false },
  });
  expect(machineTime(paid, 't4', 100) === '3 hr', machineTime(paid, 't4', 100));
  expect(machineTime(free(15), 't4', 100) === '15 min of Blender', machineTime(free(15), 't4', 100));
  expect(machineTime(free(15), 'cpu', 100) === 'Needs a plan', 'another tier is not open');
  expect(machineTime(free(0), 't4', 100) === 'Needs a plan', 'nor is it once the minutes are used');
  expect(machineTime(free(15, 10), 't4', 100) === '6 min of Blender', 'credits that end first are the limit');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
