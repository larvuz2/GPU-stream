/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how the settings view reads a model call's record (`madeWith.ts`, and `readMadeWith`
 * in `lib/api.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: a place name and a library tag both
 * resolve to their reference whatever their spacing or `@`, a mention that names no reference
 * and an address with an `@` in it stay text, a bracketed heading is kept apart from its line,
 * the settings chips keep their order, and a record with fields the page does not know, or of a
 * shape it cannot read, still reads as far as it can. The package has no test runner, so the
 * file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/madeWith.test.ts --file /tmp/made-with-test.mjs --platform node
 * node /tmp/made-with-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { readMadeWith, type MadeWithReference } from '../lib/api';
import { mentionParts, moreRows, promptLines, settingChips } from './madeWith';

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

/** Two pictures and a sound, as a reference-to-video call sends them. */
const REFERENCES: MadeWithReference[] = [
  { role: 'reference', label: 'Image 1', kind: 'image', tag: '@wren' },
  { role: 'reference', label: 'Image 2', kind: 'image', tag: '@salt-mill' },
  { role: 'reference', label: 'Audio 1', kind: 'audio', seconds: 5 },
];

/**
 * The references each mention in a text resolves to, in order.
 *
 * @param text The text.
 * @returns The indexes.
 */
function mentioned(text: string): number[] {
  return mentionParts(text, REFERENCES).flatMap((part) => (part.reference === undefined ? [] : [part.reference]));
}

check('a place name resolves with or without its space and its @', () => {
  expect(mentioned('Image 1 meets @Image2 while Audio1 plays').join() === '0,1,2', 'every form');
});

check('a library tag resolves to the reference it was sent as', () => {
  expect(mentioned('@wren walks into @salt-mill.').join() === '0,1', 'by its tag, without the full stop');
});

check('a mention that names no reference stays text', () => {
  expect(mentioned('Image 3 and @nobody and Video 1').length === 0, 'nothing resolves');
  const parts = mentionParts('Image 3 stays', REFERENCES);
  expect(parts.length === 1 && parts[0]?.text === 'Image 3 stays', 'one run of text');
});

check('an address or a word that holds a place name is not a mention', () => {
  expect(mentioned('write to wren@salt-mill.example or see MyImage 1, Image 12').length === 0, 'no mention');
});

check('the text around the mentions is kept exactly', () => {
  const text = 'A (Image 1), then @wren; Audio 1!';
  expect(mentionParts(text, REFERENCES).map((part) => part.text).join('') === text, 'joins back to the text');
});

check('every line is kept, and a bracketed heading is apart from the rest of its line', () => {
  const lines = promptLines('[Shot 1] Image 1 waits.\n\n[Shot 2]\nAudio 1 rises.', REFERENCES);
  expect(lines.length === 4, 'four lines, the empty one too');
  expect(lines[0]?.heading === '[Shot 1]' && lines[0].parts[0]?.reference === 0, 'the heading, then the mention');
  expect(lines[2]?.heading === '[Shot 2]' && lines[2].parts.length === 0, 'a heading alone');
  expect(lines[3]?.heading === undefined && lines[3]?.parts[0]?.reference === 2, 'a line without one');
});

check('the settings chips keep their order and leave out what was not sent', () => {
  const record = readMadeWith({ settings: { seed: 7, duration: 15, resolution: '720p', aspect_ratio: '9:16', audio: true } });
  expect(settingChips(record).map((chip) => chip.text).join('|') === '9:16 · 720p|15s|Sound on|Seed 7', 'in order');
  expect(settingChips(readMadeWith({ seed_out: 9 }))[0]?.text === 'Seed 9', 'the seed answered');
});

check('a record with fields the page does not know still reads, and one it cannot read is empty', () => {
  const record = readMadeWith({
    v: 2,
    model: 'Some model',
    future: { nested: true },
    references: [{ role: 'first_frame', label: 'First frame', kind: 'image', url: 'javascript:alert(1)', extra: 1 }, 'junk'],
    frames: { first: 0, last: 5 },
    settings: { aspect_ratio: '16:9', shape: { w: 1 } },
    other: [['negative_prompt', '"blurry"'], ['steps', 30], 'junk'],
  });
  expect(record.model === 'Some model' && record.references.length === 1, 'the readable reference');
  expect(record.references[0]?.url === undefined, 'an address that is no web one is dropped');
  expect(record.frames.first === 0 && record.frames.last === undefined, 'a frame naming no reference is dropped');
  const rows = moreRows(record).map(([name, value]) => `${name}=${value}`);
  expect(rows.join('|') === 'shape={"w":1}|negative_prompt=blurry|steps=30', 'the rows');
  const empty = readMadeWith('not a record');
  expect(empty.references.length === 0 && empty.other.length === 0 && !empty.cut, 'empty');
});

check('an answer as the control plane sends it reads whole, with no frames and keys the page does not use', () => {
  const record = readMadeWith({
    v: 1,
    tool: 'generate_video',
    call: 'reference-to-video',
    endpoint: 'alibaba/happy-wan/reference-to-video',
    model: 'Happy Wan',
    preset: 'cinematic',
    prompt: '@mara walks in and says hello in @mara-voice',
    sent_prompt: 'Image 1 walks in and says hello in Audio 1\n\nImage 1 is Mara. Audio 1 is Mara’s voice.',
    references: [
      {
        role: 'reference',
        label: 'Image 1',
        field: 'reference_image_urls',
        source: 'library',
        kind: 'image',
        asset_id: '00000000-0000-0000-0000-000000000001',
        tag: '@mara',
        name: 'Mara',
        url: 'https://storage.example.test/mara.png?token=signed',
        thumb_url: 'https://storage.example.test/mara.png?token=signed',
      },
      {
        role: 'reference',
        label: 'Audio 1',
        field: 'reference_audio_urls',
        source: 'library',
        kind: 'audio',
        tag: '@mara-voice',
        name: 'Mara’s voice',
        seconds: 5.2,
        url: 'https://storage.example.test/mara-voice.mp3?token=signed',
      },
    ],
    settings: { aspect_ratio: '9:16', resolution: '720p', duration: 15 },
    other: [],
    cut: false,
  });
  expect(record.model === 'Happy Wan' && record.references.length === 2, 'the model and both references');
  expect(record.references[1]?.seconds === 5.2 && record.references[0]?.thumb_url !== undefined, 'their facts');
  const mentions = promptLines(record.sent_prompt ?? '', record.references).flatMap((line) =>
    line.parts.flatMap((part) => (part.reference === undefined ? [] : [part.reference])),
  );
  expect(mentions.join() === '0,1,0,1', 'every mention in the prompt as sent');
  expect(settingChips(record).map((chip) => chip.text).join('|') === '9:16 · 720p|15s', 'the chips');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
