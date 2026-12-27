/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what a scheduled task's approval card says (`asked.ts`), run under Node with no page
 * (`npm test -- asked`). A failure throws, so the run exits with an error.
 * @module
 */
import type { TaskAsked, TaskSocial } from '../../lib/api';
import { askedView } from './asked';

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

const ZONE = 'America/Sao_Paulo';
/** 11:00 in São Paulo. */
const NOW = Date.parse('2027-01-04T14:00:00Z');
const TIKTOK: TaskSocial = {
  id: 'one',
  network: 'tiktok',
  name: 'Pip Studio',
  handle: 'pipstudio',
  url: null,
  needs_reconnect: false,
};

/** @returns A task a card asks about: every four hours, posting nothing. */
function task(change: Partial<TaskAsked> = {}): TaskAsked {
  return {
    action: 'create',
    title: 'New clips for the queue',
    summary: 'I look for new clips and add them to your queue.',
    repeats_text: 'Every 4 hours',
    next_run_at: '2027-01-05T01:30:00Z',
    timezone: ZONE,
    may_post: [],
    may_make_video: false,
    instructions: 'Read work/queue.json.',
    ...change,
  };
}

/** @returns The lines of a task's card, as their words. */
function lines(change: Partial<TaskAsked>, waiting = true): string[] {
  const view = askedView({ title: '', detail: '', task: task(change) }, NOW, ZONE, waiting);
  return (view?.lines ?? []).map((line) => line.text);
}

check('a new task asks to be activated, and says what it does, when, and what it may do', () => {
  same(askedView({ title: 'Scheduling a task: x', detail: 'y', task: task() }, NOW, ZONE, true), {
    question: 'Activate this automated task?',
    yes: 'Activate',
    done: 'Activated',
    name: 'New clips for the queue',
    summary: 'I look for new clips and add them to your queue.',
    lines: [
      { mark: 'when', text: 'Every 4 hours, first today at 22:30' },
      { mark: 'nothing', text: 'Posts nothing and makes no video on its own.' },
    ],
    runs: [],
    instructions: 'Read work/queue.json.',
  });
});

check('each social and video has a line of its own', () => {
  same(lines({ may_post: [TIKTOK, { ...TIKTOK, id: 'two', network: 'youtube' }], may_make_video: true }).slice(1), [
    'Posts to @pipstudio on TikTok without asking.',
    'Posts to @pipstudio on YouTube without asking.',
    'Makes video without showing you first.',
  ]);
  same(lines({ may_post: [TIKTOK] }).length, 2);
});

check('a rule with a time of day names the task’s clock where the viewer’s differs, and no other rule does', () => {
  same(lines({ repeats_text: 'Every day at 09:00', timezone: 'Asia/Tokyo' })[0], 'Every day at 09:00, Tokyo time, first today at 22:30');
  same(lines({ repeats_text: 'Every day at 09:00' })[0], 'Every day at 09:00, first today at 22:30');
  same(lines({ timezone: 'Asia/Tokyo' })[0], 'Every 4 hours, first today at 22:30');
});

check('a task that is there already says when it runs next', () => {
  same(lines({ action: 'resume' })[0], 'Every 4 hours, next today at 22:30');
});

check('a task that runs once, one run now, and one that stays paused say so', () => {
  same(lines({ repeats_text: null })[0], 'Once, today at 22:30');
  same(lines({ action: 'run_now', next_run_at: null })[0], 'Right away, once more than its schedule');
  same(lines({ action: 'run_now', repeats_text: null, next_run_at: null })[0], 'Right away, in place of its set time');
  same(lines({ action: 'update', next_run_at: null })[0], 'Every 4 hours, when you resume it');
});

check('an answered card does not name a next run, which passes', () => {
  same(lines({}, false)[0], 'Every 4 hours');
  same(lines({ repeats_text: null }, false)[0], 'Once');
});

/** @returns A series of runs, an hour apart from 12:07 in São Paulo. */
function series(count: number): Partial<TaskAsked> {
  const runs = Array.from({ length: count }, (_, index) => ({
    title: `Clip ${String(index + 1)}`,
    next_run_at: new Date(Date.parse('2027-01-04T15:07:00Z') + index * 3_600_000).toISOString(),
    instructions: `Post clip ${String(index + 1)}.`,
  }));
  return {
    title: 'Eight clips',
    repeats_text: null,
    next_run_at: runs[0]?.next_run_at ?? null,
    instructions: '',
    may_post: [TIKTOK],
    runs,
  };
}

check('a series is one question that counts its tasks, with each run and its clock time', () => {
  const view = askedView({ title: '', detail: '', task: task(series(8)) }, NOW, ZONE, true);
  same([view?.question, view?.yes, view?.done], ['Activate these 8 automated tasks?', 'Activate', 'Activated']);
  same([view?.name, view?.summary], ['Eight clips', 'I look for new clips and add them to your queue.']);
  same(view?.lines.map((line) => line.text), ['Runs 8 times, first in 1 hour', 'Posts to @pipstudio on TikTok without asking.']);
  same(view?.runs.length, 8);
  same(view?.runs.slice(0, 2), [
    { title: 'Clip 1', time: 'today 12:07', instructions: 'Post clip 1.' },
    { title: 'Clip 2', time: 'today 13:07', instructions: 'Post clip 2.' },
  ]);
});

check('a series of one asks about one task', () => {
  const view = askedView({ title: '', detail: '', task: task(series(1)) }, NOW, ZONE, true);
  same(view?.question, 'Activate this automated task?');
  same(view?.lines[0]?.text, 'Runs once, in 1 hour');
});

check('an answered series keeps its runs and names no time', () => {
  const view = askedView({ title: '', detail: '', task: task(series(3)) }, NOW, ZONE, false);
  same(view?.lines[0]?.text, 'Runs 3 times');
  same(view?.runs.map((run) => run.time), ['', '', '']);
});

check('a rule that varies its minute is said alone, with no next time', () => {
  const rule = { repeats_text: 'Every hour, at a different minute each time', varies: true };
  same(lines(rule)[0], 'Every hour, at a different minute each time');
  same(lines({ ...rule, action: 'resume' })[0], 'Every hour, at a different minute each time');
  same(lines({ ...rule, action: 'update', next_run_at: null })[0], 'Every hour, at a different minute each time, when you resume it');
});

check('an approval with a title and a detail alone is read into the same card', () => {
  const detail =
    'Runs Every 4 hours (America/Mexico_City), next today at 14:48. Posts to #renders without asking, at most once a run.\n\n' +
    'It is told:\nCheck the list. It is told: twice.\nPost one.';
  same(askedView({ title: 'Scheduling a task: Post a clip', detail, task: null }, NOW, ZONE, true), {
    question: 'Activate this automated task?',
    yes: 'Activate',
    done: 'Activated',
    name: '',
    summary: 'Post a clip',
    lines: [
      { mark: 'when', text: 'Every 4 hours, next today at 14:48' },
      { mark: 'may', text: 'Posts to #renders without asking, at most once a run.' },
    ],
    runs: [],
    instructions: 'Check the list. It is told: twice.\nPost one.',
  });
  const once = 'Runs once, tomorrow at 09:00 (UTC).\n\nIt is told:\nCut the clips.';
  same(askedView({ title: 'Changing a scheduled task', detail: once, task: null }, NOW, ZONE, true)?.lines, [
    { mark: 'when', text: 'Once, tomorrow at 09:00' },
  ]);
});

check('an approval of another tool is left to the ordinary card', () => {
  same(askedView({ title: 'Start Blender', detail: 'A Builder machine.', task: null }, NOW, ZONE, true), null);
});

console.log(`${String(passed.length)} checks passed`);
