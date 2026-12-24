/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the Screen takes for the work (`work.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: the starter game nobody changed is never the
 * work, while a changed one is; a turn that ended stands for its heaviest thing, not its last file,
 * and takes the place of those before it whatever it made; a running turn takes it only with
 * something as heavy, its pictures shown as looks until then; a message just sent, whose turn has
 * not started, moves nothing; a web page handed over as a file stands for itself only where none was
 * published; an entry of the library written again with the files it had is no
 * newer work, and the look fixed for a film is none at all; and a thing shown again is listed once,
 * as it stands now. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/work.test.ts --file /tmp/work-test.mjs --platform node
 * node /tmp/work-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { parseEvent, type StudioEvent } from '../lib/api';
import { buildTranscript } from './transcript';
import { workNow, workPlace, type Work } from './work';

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
 * Fails a check unless two values are the same.
 *
 * @param found The value.
 * @param expected What it should be.
 * @param what What the value is.
 * @throws Error When they differ.
 */
function same(found: unknown, expected: unknown, what: string): void {
  if (JSON.stringify(found) !== JSON.stringify(expected)) {
    throw new Error(`${what}: ${JSON.stringify(found)}, not ${JSON.stringify(expected)}`);
  }
}

/**
 * Fails a check.
 *
 * @param why What went wrong.
 * @throws Error Always.
 */
function fail(why: string): never {
  throw new Error(why);
}

/** An event as a check writes it: its turn, its kind, and its data. */
type Written = readonly [turn: string | null, kind: string, data: Record<string, unknown>];

/**
 * Writes a log.
 *
 * @param written Its events, in order.
 * @returns The events as the page reads them.
 * @throws Error When the page would skip one.
 */
function log(...written: readonly Written[]): StudioEvent[] {
  return written.map(([turn, kind, data], place) => {
    const event = parseEvent({
      id: place + 1,
      turn_id: turn,
      created_at: new Date(Date.UTC(2026, 11, 24, 9, place)).toISOString(),
      kind,
      data,
    });
    if (event === null) {
      throw new Error(`The page reads no ${kind} event as written here.`);
    }
    return event;
  });
}

/** The address of a file in storage, signed anew for every reading of it. */
let signed = 0;
const address = (name: string): string => `https://files.example.com/p/${name}?token=${String((signed += 1))}`;

/** A page the agent publishes. */
const page = (name: string, title: string): Record<string, unknown> => ({
  name,
  title,
  path: `p/${name}.html`,
  url: address(`${name}.html`),
  media: [],
});

/** A preview of one file. */
const preview = (kind: string, name: string, more: Record<string, unknown> = {}): Record<string, unknown> => ({
  engine_id: 'workspace',
  caption: name,
  items: [{ kind, name, url: address(name) }],
  compare: false,
  ...more,
});

/** An entry of the library with its files, the newest first. */
const entry = (
  name: string,
  files: readonly (readonly [string, string])[],
  more: Record<string, unknown> = {},
  metadata: Record<string, unknown> = {},
): Record<string, unknown> => ({
  asset: {
    id: name,
    section: 'Shots',
    name,
    tag: null,
    description: '',
    metadata,
    created_at: '2026-12-24T09:00:00Z',
    updated_at: '2026-12-24T09:00:00Z',
    thumbnail_url: null,
    media: files.map(([kind, file]) => ({ kind, name: file, url: address(file) })),
  },
  ...more,
});

const ENDED = { status: 'done' };

/** What the Screen shows of a log: the names of its pieces, the one shown first. */
const names = (events: readonly StudioEvent[], running = false): string[] =>
  workNow(events, running, true).pieces.map((work: Work) => work.name);

check('a project that made nothing has no work, its starter game or not', () => {
  same(names(log(['t1', 'user_message', { text: 'A bedroom with a nebula' }])), [], 'pieces');
});

check('a page checked with pictures is the work, not the pictures', () => {
  const events = log(
    ['t1', 'artifact', page('after-bedtime', 'After Bedtime')],
    ['t1', 'preview', preview('image', 'check.png', { step: true })],
    ['t1', 'library', entry('Nebula plate', [['image', 'nebula.webp']])],
    ['t1', 'turn_end', ENDED],
  );
  same(names(events), ['After Bedtime'], 'pieces');
});

check('a game is the work once something of it changed, where the project still has one', () => {
  const events = log(
    ['t1', 'artifact', page('notes', 'Notes')],
    ['t1', 'turn_end', ENDED],
    ['t2', 'game', { rev: 2, character: null }],
    ['t2', 'turn_end', ENDED],
  );
  same(names(events), ['The game', 'Notes'], 'pieces');
  same(workNow(events, false, false).pieces.map((work) => work.name), ['Notes'], 'pieces of a project whose kind changed');
});

check('a turn that ended with a picture leaves the project at the picture', () => {
  const events = log(
    ['t1', 'preview', preview('video', 'teaser.mp4', { version: 'v1' })],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', entry('Storyboard', [['image', 'board.png']])],
    ['t2', 'turn_end', ENDED],
  );
  same(names(events), ['Storyboard', 'v1'], 'pieces');
});

check('a running turn keeps the page on the Screen until its next version, its pictures as looks', () => {
  const written: Written[] = [
    ['t1', 'artifact', page('room', 'The room')],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', entry('Wall', [['image', 'wall.webp']])],
    ['t2', 'preview', preview('image', 'step.png', { step: true })],
  ];
  const during = workNow(log(...written), true, true);
  same(during.pieces[0]?.key, '1', 'the piece shown while the turn runs');
  same(during.look?.name, 'step.png', 'the look');
  const after = workNow(log(...written, ['t2', 'artifact', page('room', 'The room')]), true, true);
  same(after.pieces.map((work) => work.key), ['5'], 'the pieces once it is published');
  same(after.look, null, 'the look once it is published');
});

check('a message just sent moves nothing before its turn starts', () => {
  const events = log(
    ['t1', 'artifact', page('room', 'The room')],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', entry('Storyboard', [['image', 'board.png']])],
    ['t2', 'turn_end', ENDED],
  );
  same(names(events, true), names(events, false), 'the pieces while the message is on its way');
});

check('the first look at a piece shows while there is nothing else', () => {
  const events = log(
    ['t1', 'preview', preview('image', 'first.png', { step: true })],
    ['t1', 'preview', preview('image', 'second.png', { step: true })],
  );
  same(names(events, true), ['second.png'], 'pieces');
});

check('an entry of the library written again is no newer work, and a file added to it is', () => {
  const written: Written[] = [
    ['t1', 'library', entry('Harbor', [['image', 'harbor-1.png']])],
    ['t1', 'turn_end', ENDED],
    ['t2', 'preview', preview('video', 'cut.mp4', { version: 'First cut' })],
    ['t2', 'turn_end', ENDED],
    ['t3', 'library', entry('Harbor at dawn', [['image', 'harbor-1.png']])],
    ['t3', 'turn_end', ENDED],
  ];
  same(names(log(...written))[0], 'First cut', 'the piece after a new name');
  const added = log(
    ...written,
    ['t4', 'library', entry('Harbor at dawn', [['image', 'harbor-2.png'], ['image', 'harbor-1.png']])],
    ['t4', 'turn_end', ENDED],
  );
  const [first] = workNow(added, false, true).pieces;
  same(first?.kind === 'file' && first.media.name, 'harbor-2.png', 'the file added');
});

check('the look fixed for a film is never the work, and a picture made in it is', () => {
  const written: Written[] = [
    ['t1', 'artifact', page('room', 'The room')],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', entry('Film look', [['image', 'low-key.webp']], {}, { status: 'approved', look: { scene: 'film' } })],
    ['t2', 'turn_end', ENDED],
  ];
  same(names(log(...written)), ['The room'], 'pieces with a look fixed');
  const made = log(...written, ['t3', 'library', entry('The keeper', [['image', 'keeper.png']])], ['t3', 'turn_end', ENDED]);
  same(names(made)[0], 'The keeper', 'the piece once a picture is made');
});

check('a document counts where the person asked for it, and the page of an entry never does', () => {
  const events = log(
    ['t1', 'library', entry('Look', [['image', 'look.png']])],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', entry('Notes', [['file', 'notes.md']])],
    ['t2', 'turn_end', ENDED],
  );
  same(names(events), ['Look'], 'pieces with a working note');
  const asked = log(
    ['t1', 'library', entry('Look', [['image', 'look.png']])],
    ['t1', 'library', entry('The book', [['file', 'book.pdf']], { asked: true })],
    ['t1', 'turn_end', ENDED],
  );
  same(names(asked), ['The book'], 'pieces with a book asked for');
});

check('a web page handed over as a file is the work, and a copy of a published one is not', () => {
  const file = entry('The room, standalone', [['file', 'The Room.html']], { asked: true });
  const alone = log(['t1', 'library', file], ['t1', 'turn_end', ENDED]);
  const [piece] = workNow(alone, false, true).pieces;
  same(piece?.kind === 'page' && piece.version.artifact.name, 'the-room', 'the page');
  same(workPlace(piece ?? fail('no page'), buildTranscript(alone)), 'files:1', 'where it was shown');
  const copy = log(
    ['t1', 'artifact', page('room', 'The room')],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', file],
    ['t2', 'turn_end', ENDED],
  );
  same(names(copy), ['The room'], 'pieces where the page is published');
});

check('a picture of the work in its engine is where the project was left, and one from the workspace is not', () => {
  const events = log(
    ['t1', 'library', entry('Hero', [['file', 'hero.glb']])],
    ['t1', 'turn_end', ENDED],
    ['t2', 'preview', preview('image', 'sheet.png')],
    ['t2', 'turn_end', ENDED],
  );
  same(names(events), ['Hero'], 'pieces after a contact sheet');
  const engine = log(
    ['t1', 'library', entry('Hero', [['file', 'hero.glb']])],
    ['t1', 'turn_end', ENDED],
    ['t2', 'preview', preview('image', 'In the game', { engine_id: 'e1', step: true })],
    ['t2', 'turn_end', ENDED],
  );
  same(names(engine)[0], 'In the game', 'the piece after a picture of the game');
});

check('a file shown again is listed once, and every version of a piece is', () => {
  const events = log(
    ['t1', 'preview', preview('video', 'cut.mp4', { version: 'v1' })],
    ['t1', 'turn_end', ENDED],
    ['t2', 'preview', preview('video', 'cut.mp4', { version: 'v2' })],
    ['t2', 'turn_end', ENDED],
    ['t3', 'preview', preview('video', 'reel.mp4')],
    ['t3', 'library', entry('The reel', [['video', '0123456789ab-reel.mp4']])],
    ['t3', 'turn_end', ENDED],
  );
  same(names(events), ['The reel', 'v2', 'v1'], 'pieces');
});

check('a piece leads to where the conversation shows it, a file asked for to its card, and the game nowhere', () => {
  const events = log(
    ['t1', 'user_message', { text: 'A room' }],
    ['t1', 'artifact', page('room', 'The room')],
    ['t1', 'turn_end', ENDED],
    ['t2', 'library', entry('The book', [['file', 'book.pdf']], { asked: true })],
    ['t2', 'turn_end', ENDED],
    ['t3', 'game', { rev: 2, character: null }],
    ['t3', 'turn_end', ENDED],
  );
  const items = buildTranscript(events);
  const places = workNow(events, false, true).pieces.map((work) => workPlace(work, items));
  same(places, [null, 'files:4', '2'], 'the places');
});

console.log(`${String(passed.length)} checks passed:\n- ${passed.join('\n- ')}`);
