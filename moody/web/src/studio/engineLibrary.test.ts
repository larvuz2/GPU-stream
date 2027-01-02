/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what an app in the tab asks of the library (`engineLibrary.ts`), which run under Node
 * with no page (`npm test -- engineLibrary`).
 * @module
 */
import type { Asset, Media } from '../lib/api';
import { assetNamed, choicesOf, layMessage, libraryFile, sortedByUse, stillUsed } from './engineLibrary';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

const entry = (id: string, tag: string | null, updated: string, ...media: Media[]): Asset => ({
  id,
  section: 'Cuts',
  name: id,
  tag,
  description: null,
  metadata: null,
  created_at: updated,
  updated_at: updated,
  media,
  thumbnail_url: null,
});
const video: Media = { kind: 'video', url: 'https://example.test/f/a.mp4?sig=1', thumb_url: 'https://example.test/t.jpg' };
const image: Media = { kind: 'image', url: 'https://example.test/i.png' };
const assets = [
  entry('old', '@old', '2026-01-01', video),
  entry('pic', '@pic', '2026-03-01', image, video),
  entry('new', null, '2026-02-01', { ...video, name: 'cut.mp4' }),
  entry('empty', '@empty', '2026-04-01'),
];

const choices = choicesOf(assets, ['video']);
check(choices.map((choice) => choice.title).join() === 'new,old', 'videos by their newest file, newest entry first');
check(choices[0]?.tag === 'new' && choices[1]?.picture === video.thumb_url, 'an entry without a tag is named by its identifier');
check(assets[0] !== undefined && libraryFile(assets[0])?.name === 'old.mp4', 'a file without a name gets one with its ending');
check(assetNamed(assets, '@old')?.id === 'old' && assetNamed(assets, 'new')?.id === 'new' && assetNamed(assets, '@gone') === null, 'found by tag or identifier');
check(
  assets[0] !== undefined &&
    layMessage({ ...assets[0], tag: '@score' }, assets[0]) === 'Lay the music @score under @old, keep the film’s own sound, and show me the result.',
  'the request names both',
);

const media = [{ name: 'old.mp4' }, { name: 'new.mp4' }, { name: 'ping.wav' }];
check(stillUsed(media, ['new.mp4', 'ping.wav']).map((one) => one.name).join() === 'new.mp4,ping.wav', 'what the saved project no longer uses is forgotten');
check(stillUsed(media, []).length === 0, 'all of it where it uses nothing');
check(stillUsed(media, null) === media, 'nothing for an app that does not say');
const first = sortedByUse(media, [], ['old.mp4']);
const second = sortedByUse(first.media, first.left, ['ping.wav']);
check(first.media.map((one) => one.name).join() === 'old.mp4' && second.media.map((one) => one.name).join() === 'ping.wav', 'what is used again is kept again');
check(second.left.map((one) => one.name).sort().join() === 'new.mp4,old.mp4', 'and the rest is held for the next time');
check(sortedByUse([{ name: 'old.mp4', asset: 'newer' }], [{ name: 'old.mp4', asset: 'older' }], ['old.mp4']).media.map((one) => one.asset).join() === 'newer', 'but never in place of a file brought in since');
