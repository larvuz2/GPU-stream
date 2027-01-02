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
 * stopped, never failed, while a call that failed on its own still reads as failed; a summary the
 * log holds with its call's charge is shown without it; and the Latest
 * module names a version by the file, whatever kind of file plays it, never by the title of the
 * step that made it, and takes a card that delivers a video as the newest version, ahead of the
 * rough cuts before it, while a card that asks something is no version. A turn that ran out of
 * its time ends on that limit, its calls in flight read as stopped, and the plan it was on shows
 * no step under way once it has ended. A picture a card of its turn shows is the card's alone,
 * matched by its file in storage rather than by the signature of one reading. A file to take away is
 * a card only where the person asked for it. A message left while the person was away stands where
 * it was written, belongs to no turn, offers its steps until the person writes and never after, and
 * answers nothing for them; a take card it names is drawn inside it once the log has it; a malformed
 * one is ignored. Scheduled tasks made together in a turn are one card, which the agent's words and a
 * new turn part. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/transcript.test.ts --file /tmp/transcript-test.mjs --platform node
 * node /tmp/transcript-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { parseEvent, type StudioEvent } from '../lib/api';
import { planStepShown } from './present';
import {
  agentActivity,
  buildTranscript,
  firstDelivery,
  openQuestion,
  shownSummary,
  STOPPED_SUMMARY,
  versionName,
  versions,
  type TranscriptItem,
} from './transcript';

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

/** What the control plane says of a turn that ran out of its time (`TIME_REACHED` in `moody/control/turn.py`). */
const TIME_REACHED = {
  message: 'This turn reached its time limit and stopped before it was done. Send a message to go on.',
  limit: 'time',
};

check('a turn that ran out of its time ends on that limit, and the calls it stopped read as stopped', () => {
  const error = parseEvent({ id: 9, turn_id: 't1', created_at: new Date(0).toISOString(), kind: 'error', data: TIME_REACHED });
  expect(error?.kind === 'error' && error.data.limit === 'time', 'the limit is kept');
  const items = buildTranscript([
    ...logOf([
      { kind: 'tool_start', data: { call_id: 'a', tool: 'generate_video', title: 'Generating a video' } },
      { kind: 'tool_end', data: { call_id: 'a', ok: false, summary: STOPPED_SUMMARY } },
    ]),
    error,
  ]);
  expect(states(items).get('Generating a video') === 'stopped', 'the call in flight');
  expect(items.some((item) => item.type === 'error' && item.limit === 'time'), 'the notice names its limit');
});

check('a plan whose turn has ended shows no step under way or next, however the turn ended', () => {
  const plan = {
    kind: 'plan',
    data: {
      items: [
        { id: '1', title: 'Faces', status: 'active' },
        { id: '2', title: 'Film', status: 'pending' },
      ],
    },
  } as const;
  const running = buildTranscript(logOf([plan]));
  const ended = buildTranscript(logOf([plan, { kind: 'error', data: TIME_REACHED }, { kind: 'turn_end', data: {} }]));
  const [open, closed] = [running, ended].map((items) => items.find((item) => item.type === 'plan'));
  expect(open?.type === 'plan' && !open.ended && closed?.type === 'plan' && closed.ended, 'the turn’s end reaches its plan');
  const shown = closed.items.map((item) => planStepShown(item.status, false, closed.ended));
  expect(shown.join() === 'pending,pending', `nothing under way or next: ${shown.join()}`);
  expect(planStepShown('active', true, false) === 'underway', 'the step a running turn is on');
  expect(planStepShown('done', false, true) === 'done', 'a step done stays done');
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

/**
 * A library entry as a `library` event carries it.
 *
 * @param id Its identifier.
 * @param media Its newest file.
 * @param metadata Its details.
 * @returns The entry.
 */
function entry(id: string, media: Record<string, unknown>, metadata: Record<string, unknown> | null = null): Record<string, unknown> {
  const at = new Date(0).toISOString();
  return { id, section: 'Exports', name: id, tag: `@${id}`, description: null, metadata, created_at: at, updated_at: at, media: [media], thumbnail_url: null };
}

check('a file the person asked for is the answer after the reply, and a picture or a page stays a line', () => {
  const zip = { kind: 'file', url: '/media/boards.zip', name: 'boards.zip', size: 12_400_000 };
  const items = buildTranscript(
    logOf([
      { kind: 'user_message', data: { text: 'Zip the boards for me.' } },
      { kind: 'library', data: { asset: entry('boards', zip), asked: true } },
      { kind: 'library', data: { asset: entry('still', { kind: 'image', url: '/media/still.webp', name: 'still.webp' }) } },
      { kind: 'library', data: { asset: entry('tally', { kind: 'file', url: '/media/tally.html', name: 'tally.html' }, { artifact: true }) } },
      { kind: 'library', data: { asset: entry('boards', { ...zip, size: 12_500_000 }) } },
      { kind: 'text', data: { text: 'boards.zip holds the twelve boards.' } },
      { kind: 'turn_end', data: {} },
    ]),
  );
  const kinds = items.map((item) => item.type);
  expect(kinds.join(' ') === 'user library library agent files end', `the order is ${kinds.join(' ')}`);
  const files = items.find((item) => item.type === 'files');
  expect(files?.assets.length === 1 && files.assets[0]?.media[0]?.size === 12_500_000, 'the file is there once, as it last changed');
});

check('an archive the person asked for is a file card, and one kept unasked a quiet line that greets nobody', () => {
  const kept = (data: Record<string, unknown>): StudioEvent[] =>
    logOf([{ kind: 'library', data: { asset: entry('references', { kind: 'file', url: '/media/references.zip', name: 'references.zip' }), ...data } }]);
  const kinds = (log: StudioEvent[]): string => buildTranscript(log).map((item) => item.type).join(' ');
  expect(kinds(kept({ asked: true })) === 'files', 'the asked-for archive is a card');
  for (const unasked of [{}, { asked: false }, { asked: 'yes' }]) {
    expect(kinds(kept(unasked)) === 'library', `with ${JSON.stringify(unasked)} the archive is a line`);
  }
  expect(firstDelivery(kept({ asked: true }), 1) === 'files:1', 'the card is a delivery');
  expect(firstDelivery(kept({}), 1) === null, 'the line is no delivery');
});

check('only the first finished delivery gets a live greeting', () => {
  const events = logOf([
    { kind: 'text', data: { text: 'Getting it ready.' } },
    { kind: 'preview', data: { items: [{ kind: 'video', url: '/draft.mp4' }] } },
    { kind: 'ui', data: cutCard({ submit: 'Choose' }) },
    { kind: 'ui', data: cutCard({ input: { type: 'slider', id: 'warmth', min: 0, max: 10 } }) },
    { kind: 'ui', data: { ...cutCard(), media: [] } },
    { kind: 'ui', data: cutCard() },
    { kind: 'library', data: { asset: entry('export', { kind: 'file', url: '/cut.zip' }), asked: true } },
  ]);
  expect(firstDelivery(events.slice(0, 5), 1) === null, 'drafts, choices and empty cards stay quiet');
  expect(firstDelivery(events, 1) === '6', 'the finished media gets the greeting');
  expect(firstDelivery(events, null) === null, 'opening history stays quiet');
  expect(firstDelivery(events, 7) === null, 'a later delivery cannot replay the first');
  expect(firstDelivery(events.slice(6), 7) === 'files:7', 'a download uses its grouped file row');
  const page = logOf([{ kind: 'artifact', data: { name: 'home', title: 'Home', url: '/home', path: 'home', media: [] } }]);
  expect(firstDelivery(page, 1) === '1', 'a published page gets a greeting');
});

/**
 * A picture in storage as one reading of the log signs it: the same path under another signature
 * in each reading.
 *
 * @param path The file's path in storage.
 * @param token The reading's signature.
 * @returns The signed address.
 */
function signed(path: string, token: string): string {
  return `https://storage.example/sign/library/u/p/${path}?token=${token}`;
}

/**
 * A generation's call and its end, as the control plane logs them.
 *
 * @param callId The call's identifier.
 * @param url The picture's address.
 * @returns The two events' bodies.
 */
function generation(callId: string, url: string): Omit<StudioEvent, 'id' | 'created_at' | 'turn_id'>[] {
  return [
    { kind: 'tool_start', data: { call_id: callId, tool: 'generate_image', title: 'Generating 1 image' } },
    { kind: 'tool_end', data: { call_id: callId, ok: true, summary: '1 image', media: [{ kind: 'image', url, name: `${callId}.png` }] } },
  ];
}

/**
 * A card that shows pictures to pick among, as the control plane logs one.
 *
 * @param urls The pictures' addresses.
 * @returns The `ui` event's body.
 */
function pickCard(urls: readonly string[]): Omit<StudioEvent, 'id' | 'created_at' | 'turn_id'> {
  return {
    kind: 'ui',
    data: {
      ui_id: 'pick',
      title: 'The look',
      kind: 'components',
      spec: { type: 'stack', children: [] },
      submit: 'Lock in',
      waits: true,
      media: urls.map((url, index) => ({ name: `option-${String(index)}`, kind: 'image', url })),
    },
  };
}

/**
 * The pictures each call of a conversation leaves to a card, by the call's title.
 *
 * @param items The conversation.
 * @returns Each call's title and how many of its pictures a card shows.
 */
function carded(items: readonly TranscriptItem[]): Map<string, number> {
  return new Map(items.flatMap((item) => (item.type === 'tool' ? [[item.summary ?? '', item.onCard.length] as const] : [])));
}

check('a picture a card of its turn shows is left to the card, whatever reading signed either', () => {
  const made = [
    { kind: 'tool_start', data: { call_id: 'a', tool: 'generate_image', title: 'Generating 1 image' } },
    { kind: 'tool_end', data: { call_id: 'a', ok: true, summary: 'option a', media: [{ kind: 'image', url: signed('library/a.png', 'first'), name: 'a.png' }] } },
    { kind: 'tool_start', data: { call_id: 'b', tool: 'generate_image', title: 'Generating 1 image' } },
    { kind: 'tool_end', data: { call_id: 'b', ok: true, summary: 'option b', media: [{ kind: 'image', url: signed('library/b.png', 'first'), name: 'b.png' }] } },
  ] as const;
  const landing = carded(buildTranscript(logOf(made)));
  expect(landing.get('option a') === 0 && landing.get('option b') === 0, 'before the card, each picture shows as it lands');
  const items = buildTranscript(logOf([...made, pickCard([signed('library/a.png', 'second')])]));
  const shown = carded(items);
  expect(shown.get('option a') === 1, 'the picture the card shows, signed by another reading, is the card’s');
  expect(shown.get('option b') === 0, 'a picture the card does not show stays under its call');
  const call = items.find((item) => item.type === 'tool' && item.summary === 'option a');
  expect(call?.type === 'tool' && call.media.length === 1, 'the call keeps its media for the library and its row');
});

check('a card of a later turn leaves the pictures of an earlier one where they are', () => {
  const earlier = logOf(generation('a', signed('library/a.png', 'x')));
  const later = logOf([pickCard([signed('library/a.png', 'y')])]).map((event) => ({ ...event, id: event.id + 10, turn_id: 't2' }));
  expect(carded(buildTranscript([...earlier, ...later])).get('1 image') === 0, 'the earlier turn’s picture still shows');
});

/** What an `away` event carries. */
const AWAY = {
  text: 'I tried the cut.',
  pictures: [{ asset_id: 'a', tag: '@flats', name: 'Flats' }],
  options: [
    { label: 'Hold the flats', note: 'Slower.' },
    { label: 'Try sound', note: '' },
  ],
};

/**
 * An `away` event as the control plane sends one, read as the page reads it.
 *
 * @param data The event's data.
 * @returns The event, or `null` where the page ignores it.
 */
function away(data: Record<string, unknown>): StudioEvent | null {
  return parseEvent({ id: 100, turn_id: null, created_at: new Date(100_000).toISOString(), kind: 'away', data });
}

/**
 * A log of a finished turn that ended on a question, then the message left once the person had gone.
 *
 * @returns The events.
 */
function awayLog(): StudioEvent[] {
  const left = away(AWAY);
  expect(left !== null, 'the message is read');
  return [
    ...logOf([
      { kind: 'user_message', data: { text: 'The wide opening.' } },
      { kind: 'ask', data: { question: 'Which?', options: ['One', 'Two'], recommended: 'One', decide_seconds: 30 } },
      { kind: 'turn_end', data: {} },
    ]),
    left,
  ];
}

/**
 * The message of a conversation.
 *
 * @param items The conversation.
 * @returns The `away` entry.
 */
function awayOf(items: readonly TranscriptItem[]): Extract<TranscriptItem, { type: 'away' }> {
  const found = items.find((item) => item.type === 'away');
  expect(found !== undefined, 'the message is in the conversation');
  return found;
}

check('a summary is shown without what its call was charged', () => {
  for (const [logged, shown] of [
    ['2 images saved to @mara, about 14 credits', '2 images saved to @mara'],
    ['1 sound, under 1 credit', '1 sound'],
    ['1 video (still running), about 1,200 credits reserved', '1 video (still running)'],
    ['2 sounds, under 1 credit; 1 failed', '2 sounds; 1 failed'],
    ['1 image, about $0.15', '1 image'],
    ['1 tool, under $0.001', '1 tool'],
    ['1,234 credits', '1,234 credits'],
    ['2 files kept', '2 files kept'],
  ] as const) {
    expect(shownSummary(logged) === shown, `${logged} reads as ${String(shownSummary(logged))}`);
  }
  expect(shownSummary(null) === null, 'no summary stays none');
});

check('a message left while the person was away stands last, after the turn’s footer, with none of its own', () => {
  const items = buildTranscript(awayLog());
  const kinds = items.map((item) => item.type);
  expect(kinds.join(' ') === 'user ask end away', `in place: ${kinds.join(' ')}`);
  expect(kinds.filter((kind) => kind === 'end').length === 1, 'it ends no turn');
  expect(agentActivity(items.slice(-1))?.detail === null, 'it runs no tool');
  const shown = awayOf(items);
  expect(shown.reply === null && shown.away.options.length === 2, 'its steps are open');
});

check('nothing is chosen for the person: the question before it is no longer open and no message appears', () => {
  const items = buildTranscript(awayLog());
  expect(openQuestion(items) === undefined, 'no key or count can answer the earlier question');
  expect(items.filter((item) => item.type === 'user').length === 1, 'only the person’s own message');
  const question = items.find((item) => item.type === 'ask');
  expect(question?.type === 'ask' && question.answer === null, 'the question stays unanswered');
});

check('anything the person writes after it closes its steps, and the first words are the reply', () => {
  const later = logOf([
    { kind: 'user_message', data: { text: 'Try sound' } },
    { kind: 'user_message', data: { text: 'And something else.' } },
  ]).map((event) => ({ ...event, id: event.id + 200, turn_id: 't2' }));
  const items = buildTranscript([...awayLog(), ...later]);
  expect(awayOf(items).reply === 'Try sound', 'closed by the first words after it');
  const question = items.find((item) => item.type === 'ask');
  expect(question?.type === 'ask' && question.answer === null, 'the reply answers no earlier question');
});

check('a malformed message is ignored', () => {
  const option = { label: 'a', note: '' };
  const picture = { asset_id: 'a', tag: '@a', name: 'A' };
  for (const bad of [
    { ...AWAY, text: 7 },
    { ...AWAY, options: [] },
    { ...AWAY, options: [option, option, option, option] },
    { ...AWAY, options: [{ label: 'a' }] },
    { ...AWAY, pictures: [picture, picture, picture, picture, picture] },
    { ...AWAY, notes: [{ title: 'a' }] },
    { ...AWAY, notes: [1, 2, 3, 4].map(() => ({ title: 'a', text: 'b' })) },
    { ...AWAY, pictures: [{ asset_id: 'a' }] },
    { text: 'x', options: [option] },
  ]) {
    expect(away(bad) === null, JSON.stringify(bad));
  }
  expect(away({ ...AWAY, pictures: [] }) !== null, 'no picture is a message all the same');
  expect(away({ ...AWAY, pictures: [picture, picture, picture, picture] }) !== null, 'four pictures are shown');
});

check('a take card the message names is drawn inside it, once, as soon as the log has it', () => {
  const left = away({ ...AWAY, take: 'cut' });
  expect(left !== null, 'the message is read');
  expect(buildTranscript([left]).length === 1 && awayOf(buildTranscript([left])).card === null, 'shown before its card');
  const card: unknown = { ...left, id: 101, kind: 'ui', data: { ...pickCard([]).data, ui_id: 'cut', kind: 'take' } };
  expect(isEvent(card), 'the card is an event');
  const items = buildTranscript([left, card]);
  expect(items.map((item) => item.type).join(' ') === 'away', 'no second card below');
  expect(awayOf(items).card?.current === true, 'and it can be answered');
  const later = logOf([{ kind: 'user_message', data: { text: 'Try sound' } }]).map((event) => ({ ...event, id: 102 }));
  expect(awayOf(buildTranscript([left, card, ...later])).card?.current === false, 'as any card, until something follows');
});

/** @returns The event of a scheduled task made. */
function scheduled(id: string): Omit<StudioEvent, 'id' | 'created_at' | 'turn_id'> {
  const task = { id, title: id, status: 'active', next_run_at: null, repeats_text: null, timezone: 'UTC' } as const;
  return { kind: 'schedule', data: { action: 'created', task, run: null } };
}

/** @returns The tasks of each card of tasks made, in order. */
function scheduleCards(items: readonly TranscriptItem[]): string[] {
  return items.flatMap((item) => (item.type === 'scheduleCard' ? [item.tasks.map((task) => task.id).join(' ')] : []));
}

check('tasks made together are one card, though the calls’ steps stand between them', () => {
  const ids = ['1', '2', '3', '4', '5', '6', '7', '8'];
  const together = buildTranscript(logOf(ids.map(scheduled)));
  expect(scheduleCards(together).join(' | ') === ids.join(' '), 'one card for eight');
  const stepped = buildTranscript(
    logOf(
      ids.flatMap((id) => [
        { kind: 'tool_start', data: { call_id: id, tool: 'schedule', title: 'Scheduling' } },
        scheduled(id),
        { kind: 'tool_end', data: { call_id: id, ok: true, summary: null } },
      ]),
    ),
  );
  expect(scheduleCards(stepped).join(' | ') === ids.join(' '), 'and for eight calls');
});

check('words the agent says between two tasks give each a card', () => {
  const items = buildTranscript(
    logOf([scheduled('1'), scheduled('2'), { kind: 'text', data: { text: 'And the last.' } }, scheduled('3')]),
  );
  expect(scheduleCards(items).join(' | ') === '1 2 | 3', 'the text parts them');
});

check('a task of a later turn, or of none, has a card of its own', () => {
  const [first, second] = logOf([scheduled('1'), scheduled('2')]);
  expect(first !== undefined && second !== undefined, 'two events');
  const later = buildTranscript([first, { ...second, turn_id: 't2' }]);
  expect(scheduleCards(later).join(' | ') === '1 | 2', 'turns keep their own');
  const none = buildTranscript([first, second].map((event) => ({ ...event, turn_id: null })));
  expect(scheduleCards(none).join(' | ') === '1 | 2', 'as do the person’s own');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
