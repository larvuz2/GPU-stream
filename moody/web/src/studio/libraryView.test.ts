/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the library's reading of what a project is built from (`libraryView.ts`), which run
 * under Node with no page.
 *
 * They hold it against two libraries: one shaped as a real film made before statuses were one
 * vocabulary (its sections in Spanish, its style options in the art direction section, its
 * character's sheet with no status and its three candidate looks beside it, its places approved by
 * an older flag, its later work naming what it was made from), and one filed as the skills now
 * file a film (statuses written, variants naming their character, the options in the archive).
 * In both the view shows one style, one tile for each character and each place, and every other
 * entry either in its section or among the proposals, so none is lost. The package has no test
 * runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/libraryView.test.ts --file /tmp/library-view-test.mjs --platform node
 * node /tmp/library-view-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Asset, Media } from '../lib/api';
import { groupShelves, projectView, sectionBlocks, sectionRole, standingOf, tagsInUse, type ProjectView } from './libraryView';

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
 * Fails a check unless two values are written the same as JSON.
 *
 * @param actual What the code gave.
 * @param wanted What it should give.
 * @param message What failed.
 * @throws Error Where they differ.
 */
function same(actual: unknown, wanted: unknown, message: string): void {
  const [one, two] = [JSON.stringify(actual), JSON.stringify(wanted)];
  if (one !== two) {
    throw new Error(`${message}: ${one} is not ${two}`);
  }
}

/** A counter, so every entry is made a moment after the one before. */
let made = 0;

/**
 * An entry of a library.
 *
 * @param section Its section.
 * @param tag Its tag.
 * @param metadata Its metadata.
 * @param kind The kind of its one file.
 * @returns The entry.
 */
function entry(section: string, tag: string, metadata: Record<string, unknown> = {}, kind: Media['kind'] = 'image'): Asset {
  made += 1;
  const time = new Date(Date.UTC(2026, 11, 18, 16, made)).toISOString();
  return {
    id: tag,
    section,
    name: tag.slice(1),
    tag,
    description: null,
    metadata,
    created_at: time,
    updated_at: time,
    media: [{ kind, url: `https://storage.example.test/${tag.slice(1)}`, name: tag.slice(1) }],
    thumbnail_url: null,
  };
}

/** The tags of a list of entries. */
const tags = (assets: readonly Asset[]): (string | null)[] => assets.map((asset) => asset.tag);

/** A view's every entry: shown, grouped, and proposed, by tag, each once. */
function everyTag(view: ProjectView): string[] {
  const groups = [...view.characters, ...view.places, ...view.proposals.flatMap((entries) => entries.groups)];
  return [
    ...view.style,
    ...groups.flatMap((group) => [group.root, ...group.members]),
    ...view.sections.flatMap((entries) => entries.assets),
    ...view.proposals.flatMap((entries) => entries.assets),
  ]
    .map((asset) => asset.tag ?? '')
    .sort();
}

const SPANISH = ['Dirección de arte', 'Personajes', 'Escenarios', 'Voces', 'Storyboard', 'Tomas', 'Attachments', 'Montajes'];

/** A film as one was filed before statuses were one vocabulary. */
const EARLIER = [
  entry('Attachments', '@pinsley_-an-airalo-microdrama', {}, 'file'),
  entry('Dirección de arte', '@pinsley-miniatura', { status: 'selected', approved: true }),
  entry('Dirección de arte', '@pinsley-3d', { status: 'rejected', approved: false }),
  entry('Dirección de arte', '@pinsley-tinta', { status: 'rejected', approved: false }),
  entry('Dirección de arte', '@style', { source: '@pinsley-miniatura', approved: true }),
  entry('Voces', '@pinsley-voice', {}, 'audio'),
  entry('Escenarios', '@interview-day', { approved: true, picked_from: '@pinsley-miniatura' }),
  entry('Escenarios', '@wallet-day', { approved: true, picked_from: '@style' }),
  entry('Personajes', '@pinsley-look-a', { status: 'rejected' }),
  entry('Personajes', '@pinsley-look-b', { voice: '@pinsley-voice', status: 'selected', approved: true }),
  entry('Personajes', '@pinsley-look-c', { status: 'rejected' }),
  entry('Personajes', '@pinsley', { voice: '@pinsley-voice', approved: false }),
  entry('Storyboard', '@p1-c01-board', { approved: true }),
  entry('Tomas', '@p1-c01'),
  entry('Montajes', '@pinsley-apertura', {
    source: '@p1-c01',
    references: ['@pinsley', '@pinsley-look-b', '@interview-day', '@wallet-day', '@pinsley-voice'],
  }),
];

check('a section is read by its name in the language the agent wrote it in', () => {
  same(
    SPANISH.map(sectionRole),
    ['style', 'characters', 'places', 'other', 'other', 'other', 'other', 'other'],
    'the roles',
  );
  same(['Cast', 'Locations', 'Look', 'Archive', 'Environments', 'Shots'].map(sectionRole), [
    'characters', 'places', 'style', 'archive', 'places', 'other',
  ], 'the roles in English');
});

check('an entry later work names is in use, and one only a rejected entry names is not', () => {
  const used = tagsInUse([entry('Tomas', '@a', { references: ['@b'] }), entry('Archive', '@c', { status: 'rejected', of: '@d' })]);
  same([...used].sort(), ['@b'], 'the tags in use');
  same(standingOf(entry('Archive', '@style'), used), 'approved', 'the film style entry is the style chosen');
  same(standingOf(entry('Archive', '@d'), used), 'unmarked', 'an option nobody built on');
});

check('a film filed before statuses shows one style, one character with all its pictures, and its places', () => {
  const view = projectView(SPANISH, EARLIER);
  same(tags(view.style), ['@style'], 'the style chosen, once: the option it copied is left out');
  same(view.characters.map((group) => [group.root.tag, tags(group.members), group.files]), [
    ['@pinsley', ['@pinsley-look-a', '@pinsley-look-b', '@pinsley-look-c'], 4],
  ], 'one tile for Pinsley, holding the three looks');
  same(tags(view.places.map((group) => group.root)), ['@interview-day', '@wallet-day'], 'the places');
  same(view.sections.map((entries) => [entries.section, tags(entries.assets)]), [
    ['Voces', ['@pinsley-voice']],
    ['Storyboard', ['@p1-c01-board']],
    ['Tomas', ['@p1-c01']],
    ['Attachments', ['@pinsley_-an-airalo-microdrama']],
    ['Montajes', ['@pinsley-apertura']],
  ], 'the other sections, as they are');
  same(view.proposals.map((entries) => [entries.section, tags(entries.assets)]), [
    ['Dirección de arte', ['@pinsley-3d', '@pinsley-tinta']],
  ], 'the style options not chosen');
  same(view.proposalCount, 2, 'the proposals counted');
  const missing = EARLIER.map((asset) => asset.tag ?? '').filter((tag) => !everyTag(view).includes(tag));
  same(missing, ['@pinsley-miniatura'], "only the option the style copied is left to its section's own tab");
});

check('a character opened lays its pictures out by what they are', () => {
  const [pinsley] = projectView(SPANISH, EARLIER).characters;
  if (pinsley === undefined) {
    throw new Error('no character');
  }
  same(groupShelves(pinsley, EARLIER, false).map((shelf) => [shelf.label, shelf.files.map((file) => file.asset.tag)]), [
    ['Sheet', ['@pinsley']],
    ['Looks', ['@pinsley-look-b']],
    ['Other options', ['@pinsley-look-a', '@pinsley-look-c']],
  ], 'the shelves');
});

/** A film as the skills now file one. */
const NOW = [
  entry('Archive', '@style-a', { status: 'rejected' }),
  entry('Archive', '@style-b', { status: 'rejected' }),
  entry('Archive', '@style-c', { status: 'approved' }),
  entry('Archive', '@style', { status: 'approved', picked_from: '@style-c' }),
  entry('Archive', '@mara-look-a', { status: 'rejected' }),
  entry('Archive', '@mara-look-b', { status: 'approved' }),
  entry('Cast', '@mara', { status: 'approved', view: 'sheet', picked_from: '@mara-look-b' }),
  ...['joy', 'anger', 'fear', 'grief', 'doubt', 'calm'].map((feeling) =>
    entry('Cast', `@mara-${feeling}`, { variant_of: '@mara', view: 'expression' }),
  ),
  entry('Cast', '@tomas'),
  entry('Locations', '@lamp-room-night-a', { status: 'rejected' }),
  entry('Locations', '@lamp-room-night-b', { status: 'approved' }),
  entry('Locations', '@lamp-room-night', { status: 'approved', picked_from: '@lamp-room-night-b' }),
  entry('Locations', '@jetty-dawn', { status: 'approved' }),
  entry('Voices', '@mara-voice', { status: 'approved' }, 'audio'),
  entry('Voices', '@mara-voice-b', { status: 'rejected' }, 'audio'),
  entry('Storyboards', '@p1-c01-board'),
  entry('Chunks', '@p1-c01-t1', { status: 'proposed' }, 'video'),
  entry('Chunks', '@p1-c01-t2', { status: 'approved' }, 'video'),
];
const SECTIONS = ['Cast', 'Voices', 'Locations', 'Storyboards', 'Chunks', 'Archive'];

check('a film filed as the skills now file one shows what it is built from and keeps the rest among the proposals', () => {
  const view = projectView(SECTIONS, NOW);
  same(tags(view.style), ['@style'], 'the style');
  same(view.characters.map((group) => [group.root.tag, group.members.length, group.files]), [['@mara', 8, 9]], 'Mara, once');
  same(tags(view.places.map((group) => group.root)), ['@lamp-room-night', '@jetty-dawn'], 'the places');
  same(view.sections.map((entries) => [entries.section, tags(entries.assets)]), [
    ['Voices', ['@mara-voice']],
    ['Storyboards', ['@p1-c01-board']],
    ['Chunks', ['@p1-c01-t2']],
  ], 'the kept voice and take');
  same(view.proposals.map((entries) => [entries.section, tags(entries.assets), tags(entries.groups.map((group) => group.root))]), [
    ['Cast', [], ['@tomas']],
    ['Voices', ['@mara-voice-b'], []],
    ['Chunks', ['@p1-c01-t1'], []],
    ['Archive', ['@style-a', '@style-b'], []],
  ], 'a character nobody chose yet, the voice and take not kept, the style options');
  const [mara] = view.characters;
  if (mara === undefined) {
    throw new Error('no Mara');
  }
  same(groupShelves(mara, NOW, false).map((shelf) => [shelf.label, shelf.files.length]), [
    ['Sheet', 1],
    ['Expressions', 6],
    ['Other options', 1],
  ], "Mara's shelves, the look her sheet copied left out");
});

check('nothing of a library is lost: every entry is shown, grouped, proposed, or a copied option', () => {
  for (const [sections, assets] of [[SPANISH, EARLIER], [SECTIONS, NOW]] as const) {
    const view = projectView(sections, assets);
    const seen = everyTag(view);
    same(seen.length, new Set(seen).size, 'each entry once');
    const left = assets.filter((asset) => !seen.includes(asset.tag ?? ''));
    same(
      left.every((asset) => assets.some((other) => [other.metadata?.picked_from, other.metadata?.source].includes(asset.tag))),
      true,
      'what is left out is an option a shown entry copied',
    );
  }
});

check('the stacked view puts the style first, then the characters and places, then the rest, each tile once', () => {
  const blocks = sectionBlocks(SPANISH, projectView(SPANISH, EARLIER));
  same(
    blocks.map((block) => block.section),
    ['Dirección de arte', 'Personajes', 'Escenarios', 'Voces', 'Storyboard', 'Tomas', 'Attachments', 'Montajes'],
    'every section, in the order of their parts',
  );
  const shown = blocks.flatMap((block) => [...block.assets, ...block.groups.map((group) => group.root)]);
  same(shown.length, new Set(shown).size, 'each tile once');
  same(tags(blocks[0]?.assets ?? []), ['@style'], 'the chosen style, once, under its own section');
  same(blocks[1]?.groups.map((group) => group.root.tag), ['@pinsley'], 'the character as one tile');
});

check('a section with nothing chosen yet is still a block, and an archive only where it shows something', () => {
  const sections = ['Storyboards', 'Archive', 'Cast', 'Props'];
  const blocks = sectionBlocks(sections, projectView(sections, [entry('Archive', '@option-a')]));
  same(
    blocks.map((block) => [block.section, block.role, block.assets.length + block.groups.length]),
    [['Cast', 'characters', 0], ['Storyboards', 'other', 0], ['Props', 'other', 0]],
    'the empty sections, characters first, and no empty archive',
  );
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
