/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how the conversation reads the event log (`transcript.ts`), which run under Node with
 * no page.
 *
 * They hold what a plausible change could break unseen: a call the person's Stop ended reads as
 * stopped, never failed, while a call that failed on its own still reads as failed; and the Latest
 * module names a version by the file, whatever kind of file plays it, never by the title of the
 * step that made it, and takes a card that delivers a video as the newest version, ahead of the
 * rough cuts before it, while a card that asks something is no version. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/transcript.test.ts --file /tmp/transcript-test.mjs --platform node
 * node /tmp/transcript-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { StudioEvent } from '../lib/api';
import { buildTranscript, STOPPED_SUMMARY, versionName, versions, type TranscriptItem } from './transcript';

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
 * Numbers a turn's events as the log does.
 *
 * @param bodies The events, without their place and time.
 * @returns The events of turn `t1`.
 */
function logOf(bodies: readonly Omit<StudioEvent, 'id' | 'created_at' | 'turn_id'>[]): StudioEvent[] {
  return bodies.map((body, index): StudioEvent => {
    const event: unknown = { ...body, id: index + 1, turn_id: 't1', created_at: new Date(index * 1000).toISOString() };
    if (!isEvent(event)) {
      throw new Error('not an event');
    }
    return event;
  });
}

/**
 * Says whether a value built here is an event, which the fixtures above are by construction.
 *
 * @param value The value.
 * @returns `true` for an object with a `kind`.
 */
function isEvent(value: unknown): value is StudioEvent {
  return typeof value === 'object' && value !== null && 'kind' in value;
}

/**
 * The state of each tool call of a conversation, by its title.
 *
 * @param items The conversation.
 * @returns Each call's title and state.
 */
function states(items: readonly TranscriptItem[]): Map<string, string> {
  return new Map(items.flatMap((item) => (item.type === 'tool' ? [[item.title, item.state] as const] : [])));
}

check('a call the person stopped reads as stopped, and one that failed on its own as failed', () => {
  const items = buildTranscript(
    logOf([
      { kind: 'user_message', data: { text: 'Seven boards, please.' } },
      { kind: 'tool_start', data: { call_id: 'a', tool: 'generate_image', title: 'Generating 1 image' } },
      { kind: 'tool_start', data: { call_id: 'b', tool: 'engine_call', title: 'Check render progress' } },
      { kind: 'tool_start', data: { call_id: 'c', tool: 'generate_video', title: 'Generating a video' } },
      { kind: 'tool_end', data: { call_id: 'c', ok: false, summary: 'The model refused the prompt' } },
      { kind: 'tool_end', data: { call_id: 'a', ok: false, summary: STOPPED_SUMMARY } },
      { kind: 'tool_end', data: { call_id: 'b', ok: false, summary: STOPPED_SUMMARY } },
      { kind: 'turn_end', data: {} },
    ]),
  );
  const shown = states(items);
  expect(shown.get('Generating 1 image') === 'stopped', 'a generation the Stop ended');
  expect(shown.get('Check render progress') === 'stopped', 'a wait the Stop ended');
  expect(shown.get('Generating a video') === 'failed', 'a real failure stays one');
});

check('a sound a tool made is named by its file, not by the step that made it', () => {
  const items = buildTranscript(
    logOf([
      { kind: 'tool_start', data: { call_id: 'a', tool: 'generate_audio', title: 'Generating 1 instrumental' } },
      {
        kind: 'tool_end',
        data: {
          call_id: 'a',
          ok: true,
          summary: '1 instrumental',
          media: [{ kind: 'audio', url: 'https://storage.example/sign/library/u/p/generations/abc-instrumental-1a2b3c.mp3?token=x' }],
        },
      },
      { kind: 'turn_end', data: {} },
    ]),
  );
  const [newest] = versions(items);
  expect(newest !== undefined, 'the sound stands in as the version');
  expect(versionName(newest) === 'abc-instrumental-1a2b3c.mp3', `named by its file, not "${versionName(newest)}"`);
});

check('a version keeps the name the agent gave it, and a file the name it was given', () => {
  const items = buildTranscript(
    logOf([
      {
        kind: 'preview',
        data: {
          engine_id: 'e',
          caption: 'The theme, piano alone.',
          items: [{ kind: 'audio', url: '/media/theme.m4a', name: 'theme-bars.wav' }],
          compare: false,
          version: 'First eight bars',
        },
      },
      {
        kind: 'preview',
        data: {
          engine_id: 'e',
          caption: 'The cut so far.',
          items: [{ kind: 'video', url: '/media/cut.mp4', name: 'cut.mp4' }],
          compare: false,
        },
      },
    ]),
  );
  const [named] = versions(items);
  expect(named !== undefined && versionName(named) === 'First eight bars', 'the agent’s name wins');
  const media = [{ kind: 'video' as const, url: '/media/a%20b.mp4' }];
  const [given] = versions(buildTranscript(logOf([{ kind: 'tool_end', data: { call_id: 'x', ok: true, summary: '', media: [{ ...media[0], name: 'given.mp4' }] } }])));
  expect(given !== undefined && versionName(given) === 'given.mp4', 'a file’s given name');
  const [read] = versions(buildTranscript(logOf([{ kind: 'tool_end', data: { call_id: 'x', ok: true, summary: '', media } }])));
  expect(read !== undefined && versionName(read) === 'a b.mp4', 'a relative address is read, decoded');
});

/**
 * A card that shows the finished cut, as the control plane logs one.
 *
 * @param extra What the card adds: a lock-in label, an input.
 * @returns The `ui` event's data.
 */
function cutCard(extra: { submit?: string; input?: Record<string, unknown> } = {}): Record<string, unknown> {
  const shown = [{ type: 'video', src: 'teaser-final' }, ...(extra.input === undefined ? [] : [extra.input])];
  return {
    ui_id: 'u1',
    title: 'Your finished teaser',
    kind: 'components',
    spec: { type: 'stack', children: shown },
    submit: extra.submit ?? null,
    waits: false,
    media: [{ name: 'teaser-final', kind: 'video', url: 'https://storage.example/sign/library/u/p/previews/1a2b-teaser-final.mp4?token=x', thumb_url: 'https://storage.example/t.jpg' }],
  };
}

check('a card that delivers a video is the newest version, ahead of the rough cut before it', () => {
  const roughCut = {
    kind: 'preview' as const,
    data: { engine_id: 'e', caption: 'The rough cut.', items: [{ kind: 'video', url: '/media/rough.mp4', name: 'rough.mp4' }], compare: false, version: 'Rough cut' },
  };
  const delivered = versions(buildTranscript(logOf([roughCut, { kind: 'ui', data: cutCard() }])));
  expect(delivered.length === 2, `the delivery joins the versions, not ${String(delivered.length)}`);
  const [newest] = delivered;
  expect(newest !== undefined && versionName(newest) === 'teaser-final', `the delivery is the newest, not "${newest === undefined ? '' : versionName(newest)}"`);
  expect(newest.media.thumb_url === 'https://storage.example/t.jpg', 'it keeps its first frame');
  const asked = versions(buildTranscript(logOf([roughCut, { kind: 'ui', data: cutCard({ submit: 'Lock in' }) }])));
  expect(asked.length === 1 && asked[0]?.label === 'Rough cut', 'a card with a lock-in label is no delivery');
  const slider = { type: 'slider', id: 'warmth', min: 0, max: 10 };
  const tuned = versions(buildTranscript(logOf([roughCut, { kind: 'ui', data: cutCard({ input: slider }) }])));
  expect(tuned.length === 1, 'a card with an input is no delivery');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
