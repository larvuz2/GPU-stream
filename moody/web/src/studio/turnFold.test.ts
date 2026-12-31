/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the one line per answer (`turnFold.ts`, `stepWords` in `toolWords.ts`): what folds
 * behind it, what stays in view, the plain words it says, and its clock and bar.
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { StudioEvent } from '../lib/api';
import { foldStretches } from './calls';
import { stepWords } from './toolWords';
import { buildTranscript, type TranscriptItem } from './transcript';
import { foldTurns, holdsEntry, progressOf, turnStarted } from './turnFold';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param check Throws where it does not hold.
 */
function test(name: string, check: () => void): void {
  check();
  passed.push(name);
}

/**
 * Throws unless a value holds.
 *
 * @param holds Whether it does.
 * @param message What was expected.
 */
function expect(holds: boolean, message: string): void {
  if (!holds) {
    throw new Error(message);
  }
}

let next = 0;

/**
 * An event of the log, numbered and timed in the order written.
 *
 * @param kind Its kind.
 * @param data Its data.
 * @returns The event.
 */
function event(kind: string, data: Record<string, unknown>): StudioEvent {
  next += 1;
  const built: unknown = {
    id: next,
    turn_id: 't1',
    kind,
    data,
    created_at: new Date(Date.UTC(2026, 0, 1, 0, 0, next)).toISOString(),
  };
  if (!isEvent(built)) {
    throw new Error('not an event');
  }
  return built;
}

/**
 * Says whether a value built here is an event, which these are by construction.
 *
 * @param value The value.
 * @returns `true` for an object with a `kind`.
 */
function isEvent(value: unknown): value is StudioEvent {
  return typeof value === 'object' && value !== null && 'kind' in value;
}

const call = (id: string, tool: string, title: string, extra: Record<string, unknown> = {}): StudioEvent =>
  event('tool_start', { call_id: id, tool, title, activity: 'processing', ...extra });
const ok = (id: string, media: unknown[] = []): StudioEvent => event('tool_end', { call_id: id, ok: true, summary: 'done', media });
const shown = (items: TranscriptItem[]): ReturnType<typeof foldStretches<TranscriptItem>> => foldStretches(items, true);
const types = (rows: readonly { type: string }[]): string => rows.map((row) => row.type).join(' ');

test('an ended turn folds its steps behind its end and keeps words, errors, and media in view', () => {
  const picture = { kind: 'image', url: '/a.png', name: 'a.png' };
  const items = buildTranscript([
    event('user_message', { text: 'Make it' }),
    event('thinking', { text: 'Plan it' }),
    call('c1', 'filmcraft', 'FilmCraft: file.exportFrame'),
    ok('c1'),
    event('text', { text: 'Here it is.' }),
    call('c2', 'generate_image', 'Generating 1 image'),
    ok('c2', [picture]),
    event('error', { message: 'It broke' }),
    event('turn_end', {}),
  ]);
  const fold = foldTurns(shown(items), false);
  expect(types(fold.rows) === 'user agent tool error end', types(fold.rows));
  const end = fold.rows.find((row) => row.type === 'end');
  const work = end === undefined ? undefined : fold.ended.get(end.key);
  expect(work !== undefined && types(work.entries) === 'stretch tool', 'the steps and the generation row fold');
  expect(fold.live === null, 'nothing is under way');
  const media = fold.rows.find((row) => row.type === 'tool');
  expect(media?.type === 'tool' && media.media.length === 1, 'the picture stays');
  const folded = work?.entries.find((row) => row.type === 'tool');
  expect(folded?.type === 'tool' && folded.media.length === 0, 'the folded row does not draw it again');
});

test('a running turn keeps its work behind the progress line and a lead into it finds it', () => {
  const items = buildTranscript([
    event('user_message', { text: 'Go' }),
    call('c1', 'library_list', 'Reading the library'),
  ]);
  const fold = foldTurns(shown(items), true);
  expect(types(fold.rows) === 'user', types(fold.rows));
  const step = items.find((item) => item.type === 'tool');
  expect(fold.live !== null && step !== undefined && holdsEntry(fold.live, step.key), 'the step is held');
});

test('work with no end to open it, as in an older log, gets a row of its own', () => {
  const items = buildTranscript([event('user_message', { text: 'Go' }), call('c1', 'library_list', 'Reading the library'), ok('c1')]);
  const fold = foldTurns(shown(items), false);
  expect(types(fold.rows) === 'user work', types(fold.rows));
});

test('an approval, a question, and a card are never folded away', () => {
  const items = buildTranscript([
    event('user_message', { text: 'Go' }),
    event('approval', { approval_id: 'a', title: 'Post?', detail: '', tool: 'social_post' }),
    event('ask', { question: 'Which?', options: ['a', 'b'] }),
    event('ui', { ui_id: 'u', title: 'T', kind: 'components', spec: {}, submit: null, media: [] }),
    event('turn_end', {}),
  ]);
  const rows = types(foldTurns(shown(items), false).rows);
  expect(rows.includes('approval') && rows.includes('ask') && rows.includes('ui'), rows);
});

test('a step line never names a tool or a command', () => {
  expect(stepWords('filmcraft', 'FilmCraft: file.exportFrame') === 'Working in FilmCraft', 'a channel command');
  expect(stepWords('engine_call', 'Unreal Engine: undo') === 'Working in Unreal Engine', 'a one-word command');
  expect(stepWords('engine_call', 'Cutting the opening shot') === 'Cutting the opening shot', 'the agent’s own words stay');
  expect(stepWords('treg_call', 'Calling apollo_people_search') === 'Looking up data', 'a tool named in a title');
  expect(stepWords('new_tool', 'new_tool') === 'Working', 'an unknown tool');
  expect(stepWords('other', 'some_internal_name') === 'Working', 'a bare tool name');
  expect(stepWords('generate_video', 'Generating a video on Kling 4.5') === 'Generating a video on Kling 4.5', 'plain words stay');
});

test('the progress line counts down a step of known length and draws its bar', () => {
  const events = [event('user_message', { text: 'Go' }), call('c1', 'generate_video', 'Generating a video', { expected_seconds: 540 })];
  const items = buildTranscript(events);
  const started = turnStarted(events);
  expect(started !== null, 'the turn began');
  const begun = Date.parse(events[1]?.created_at ?? '');
  const early = progressOf(items, started, begun + 60_000);
  expect(early.words === 'Generating a video' && early.time === 'about 8 min left', `${early.words} / ${early.time}`);
  expect(early.fraction !== null && Math.abs(early.fraction - 60 / 540) < 0.001, 'bar');
  const late = progressOf(items, started, begun + 700_000);
  expect(late.time === 'taking longer than usual' && late.fraction === 0.96, late.time);
});

test('with no known length the progress line says the plan step, its share done, and how long the turn ran', () => {
  const events = [
    event('user_message', { text: 'Go' }),
    event('plan', { items: [{ id: '1', title: 'Cut the teaser', status: 'done' }, { id: '2', title: 'Score it', status: 'active' }] }),
  ];
  const progress = progressOf(buildTranscript(events), turnStarted(events), Date.parse(events[0]?.created_at ?? '') + 65_000);
  expect(progress.words === 'Score it' && progress.time === '1:05' && progress.fraction === 0.5, JSON.stringify(progress));
});

test('a turn waiting on an approval says so with no clock', () => {
  const events = [event('user_message', { text: 'Go' }), event('approval', { approval_id: 'a', title: 'Post?', detail: '', tool: 'social_post' })];
  const progress = progressOf(buildTranscript(events), turnStarted(events), Date.now());
  expect(progress.words === 'Waiting for your approval' && progress.time === '' && progress.fraction === null, progress.words);
});

console.log(`${String(passed.length)} checks passed`);
