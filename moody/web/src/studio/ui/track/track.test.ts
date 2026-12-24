/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of a track's arithmetic (`mix.ts`), of what its files are called (`files.ts`,
 * `savedName.ts`), of its waveform (`wave.ts`), and of the zip it writes (`zip.ts`), which run
 * under Node with no page.
 *
 * They hold what a plausible change could break unseen: a muted part that is still heard, a solo
 * that lets another part through, two marker labels over each other or one outside the card, a
 * download saved under the name it is stored by, and an archive no system opens. The sound itself
 * is checked in a browser. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ui/track/track.test.ts --file /tmp/track-test.mjs --platform node --transform.define 'import.meta.env:{}'
 * node /tmp/track-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { endingOf, savedName } from '../savedName';
import type { UiMedia } from '../tree';
import { clock, drawWave, poolPeaks } from '../wave';
import { carriesAll, takeAway } from './files';
import { gainsOf, isOpened, MEMORY, OPENED, placeMarkers, rateFor, stepOf, type Level } from './mix';
import { zipOf } from './zip';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
async function check(name: string, body: () => void | Promise<void>): Promise<void> {
  await body();
  passed.push(name);
}

/**
 * Fails a check unless two values are the same.
 *
 * @param actual What came out.
 * @param expected What should have.
 * @param what What is compared.
 */
function same(actual: unknown, expected: unknown, what: string): void {
  const [one, other] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (one !== other) {
    throw new Error(`${what}: expected ${other}, got ${one}`);
  }
}

/** A part set as the check asks, otherwise as it opens. */
function level(change: Partial<Level>): Level {
  return { ...OPENED, ...change };
}

/** A file of a card, stored as the control plane stores one. */
function stored(name: string, file: string, kind = 'audio'): UiMedia {
  return { name, kind, url: `https://storage.example.test/user/project/0123456789ab-${file}?token=signed` };
}

await check('every part opens at full volume, neither muted nor soloed', () => {
  same(gainsOf([OPENED, OPENED]), [1, 1], 'gains');
  same(isOpened(OPENED), true, 'opened');
  same([level({ muted: true }), level({ solo: true }), level({ volume: 99 })].some(isOpened), false, 'changed');
});

await check('a muted part is not heard at all, and the others are as they were', () => {
  same(gainsOf([OPENED, level({ muted: true }), level({ volume: 50 })]), [1, 0, 0.25], 'gains');
});

await check('a solo leaves only the soloed parts, over any mute', () => {
  same(gainsOf([OPENED, level({ solo: true }), OPENED]), [0, 1, 0], 'one solo');
  same(gainsOf([level({ solo: true }), level({ solo: true }), OPENED]), [1, 1, 0], 'two solos');
  same(gainsOf([level({ solo: true, muted: true }), OPENED]), [1, 0], 'a soloed part that was muted');
  same(gainsOf([level({ solo: true, volume: 0 }), OPENED]), [0, 0], 'a soloed part turned all the way down');
});

await check('markers stand at their moment, in order, and only inside the piece', () => {
  const placed = placeMarkers(
    [
      { name: 'Drop', at: 32 },
      { name: 'Whale', at: 16 },
      { name: 'Gone', at: 64 },
      { name: 'Before', at: -1 },
    ],
    64,
    640,
  );
  same(placed.map(({ name, share, left, row }) => [name, share, left, row]), [['Whale', 0.25, 160, 0], ['Drop', 0.5, 320, 0]], 'placed');
  same(placeMarkers([{ name: 'Drop', at: 1 }], 0, 640), [], 'no length yet');
  same(placeMarkers([{ name: 'Drop', at: 1 }], 64, 0), [], 'no width yet');
});

await check('no two labels overlap and none leaves the card, at any width', () => {
  const markers = [0, 1, 2, 11, 12.5, 30, 30.5, 47, 61, 63.9].map((at, index) => ({ name: 'A longer name'.slice(0, 3 + index), at }));
  for (const width of [280, 328, 612]) {
    const placed = placeMarkers(markers, 64, width);
    same(placed.length, markers.length, 'all placed');
    for (const [index, one] of placed.entries()) {
      if (one.left < 0 || one.left + one.width > width) {
        throw new Error(`${one.name} leaves a card of ${width}`);
      }
      for (const other of placed.slice(index + 1)) {
        if (one.row === other.row && one.left < other.left + other.width && other.left < one.left + one.width) {
          throw new Error(`${one.name} and ${other.name} overlap at ${width}`);
        }
      }
    }
  }
});

await check('the parts are decoded as finely as fits in memory', () => {
  same(rateFor(0, 8), 44_100, 'a length not known yet');
  same(rateFor(64, 5), 44_100, 'a minute of five parts');
  same(rateFor(240, 8), 32_000, 'a song of eight parts');
  same(rateFor(7200, 8), 16_000, 'far too long for any rate');
  for (const seconds of [120, 200, 300]) {
    if (seconds * 8 * rateFor(seconds, 8) * 8 > MEMORY) {
      throw new Error(`${seconds} seconds take more than allowed`);
    }
  }
});

await check('an arrow key moves by seconds, fewer in a short piece', () => {
  same([stepOf(12), stepOf(64)], [1, 5], 'steps');
});

await check('a file is saved under the piece and what it is, never the name it is stored by', () => {
  const files = takeAway(
    'Low Tide',
    stored('mix', 'low-tide.mp3'),
    [
      { name: 'Piano', file: stored('piano', 'low-tide-piano.wav') },
      { name: 'Whale song', file: stored('whale', 'low-tide-whale.wav') },
    ],
    [
      { name: null, file: stored('notes', 'low-tide.mid', 'file') },
      { name: null, file: stored('master', 'low-tide.wav', 'file') },
      { name: null, file: stored('session', 'project.scraft', 'file') },
      { name: 'Short cut', file: stored('short', 'low-tide-30.wav') },
      { name: null, file: stored('liner-notes', 'notes.txt', 'file') },
    ],
  );
  same(
    files.map(({ label, media }) => [label, media.name]),
    [
      ['Mix, MP3', 'Low Tide - Mix.mp3'],
      ['Mix, WAV', 'Low Tide - Mix.wav'],
      ['Short cut, WAV', 'Low Tide - Short cut.wav'],
      ['Piano, WAV', 'Low Tide - Piano.wav'],
      ['Whale song, WAV', 'Low Tide - Whale song.wav'],
      ['Notes, MIDI', 'Low Tide - Notes.mid'],
      ['Project, SoundCraft', 'Low Tide - Project.scraft'],
      ['Liner notes, TXT', 'Low Tide - Liner notes.txt'],
    ],
    'files',
  );
  same(carriesAll(files), false, 'no zip among them');
});

await check('a file named twice is listed once, and two of one name are told apart', () => {
  const mix = stored('mix', 'low-tide.wav');
  const files = takeAway('Low Tide', mix, [], [
    { name: null, file: { ...mix, url: `${mix.url}2` } },
    { name: null, file: stored('club-mix', 'club.wav') },
  ]);
  same(files.map((file) => file.label), ['Mix, WAV', 'Club mix, WAV'], 'labels');
});

await check('a format the agent wrote is not written again, and its zip is all the files', () => {
  const files = takeAway('Low Tide', stored('mix', 'a.wav'), [], [
    { name: 'Master WAV', file: stored('master', 'b.wav') },
    { name: null, file: stored('all', 'c.zip', 'file') },
  ]);
  same(files.map((file) => file.label), ['Mix, WAV', 'Master WAV', 'All files, ZIP'], 'labels');
  same(carriesAll(files), true, 'the zip is among them');
});

await check('a name is one every system takes, with the ending of the file', () => {
  same(savedName('A · Slow/harbor: "pad"?', 'https://x.test/a/0123-pad.M4A?token=a.b'), 'A · Slow harbor pad.m4a', 'forbidden letters');
  same(savedName('Low Tide.wav', 'https://x.test/low.wav'), 'Low Tide.wav', 'an ending already there');
  same(savedName('../..', 'https://x.test/low.wav'), 'Sound.wav', 'nothing left');
  same(savedName('Bell', '/media/bell.m4a'), 'Bell.m4a', 'an address of the page');
  same(endingOf('blob:https://x.test/7f3a#low-tide-mix.wav'), 'wav', 'a file the page holds');
  same(endingOf('blob:https://x.test/7f3a'), '', 'one it holds without a name');
});

await check('a waveform keeps its loudest moments however few bars it is drawn with', () => {
  same(poolPeaks([0.1, 0.9, 0.2, 0.3, 1, 0], 3), [0.9, 0.3, 1], 'pooled');
  same(poolPeaks([0.5, 1], 8), [0.5, 1], 'no more bars than peaks');
  same(drawWave([1, 0], 6), { path: 'M0 0h2v100h-2zM4 46h2v8h-2z', width: 6 }, 'a full bar and a silent one');
  same(drawWave(null, 0).width, 2, 'before the width is known');
});

await check('a time reads as minutes and seconds', () => {
  same([clock(7.9), clock(64), clock(Number.NaN)], ['0:07', '1:04', '0:00'], 'clock');
});

await check('a zip lists each file with its checksum, its size, and where it begins', async () => {
  const text = (words: string): ArrayBuffer => new TextEncoder().encode(words).buffer;
  const zip = zipOf([{ name: 'a.txt', bytes: text('123456789') }, { name: 'é.txt', bytes: text('') }], new Date(2026, 0, 2, 3, 4, 6));
  const view = new DataView(await zip.arrayBuffer());
  const end = view.byteLength - 22;
  same(view.getUint32(end, true), 0x06054b50, 'the end record');
  same(view.getUint16(end + 10, true), 2, 'two files');
  const listing = view.getUint32(end + 16, true);
  same(view.getUint32(listing, true), 0x02014b50, 'the listing begins where the end record says');
  // The check value every description of CRC-32 gives for these nine digits.
  same(view.getUint32(listing + 16, true), 0xcbf43926, 'checksum');
  same(view.getUint32(listing + 24, true), 9, 'size');
  const second = listing + 46 + 5;
  const begins = view.getUint32(second + 42, true);
  same([begins, view.getUint32(begins, true)], [30 + 5 + 9, 0x04034b50], 'the second file begins after the first');
  same(view.getUint16(second + 28, true), 6, 'a name counted in bytes of UTF-8');
});

console.log(`${passed.length} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
