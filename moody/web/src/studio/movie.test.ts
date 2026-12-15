/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of a movie's timeline as the Screen lays it out (`movie.ts`) and as the page reads it
 * (`readTimeline`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: a time exactly on a cut belongs to the
 * shot after it, also where frames a second make the sum inexact; the arrow keys step to the
 * neighbors of a shot and from a gap; the lanes keep their blocks inside the movie and draw a
 * shot's own sound only where there is some; a timeline the page cannot place reads as none
 * while one with fields it does not know still reads; and the place a message carries names the
 * shot its time is in, never one across a cut; and a newer render of the same edit names the
 * shot whose takes changed, which the Screen opens at, and no shot where none did; and a stretch of
 * sound draws its own bars where it carries them and its part of the mix where it does not. The package has no test runner, so the
 * file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/movie.test.ts --file /tmp/movie-test.mjs --platform node
 * node /tmp/movie-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { parseEvent, readTimeline, type MovieTimeline, type StudioEvent } from '../lib/api';
import { blockWave, pictureBlocks, pointerAt, retakenShot, shotAt, shotStart, soundLanes, stepShot } from './movie';
import { buildTranscript, newestMovie } from './transcript';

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

/** A timeline as the control plane sends one, with fields the page does not know. */
const SENT = {
  schema: 1,
  edit: 'movie',
  render: 'edits/movie.mp4',
  rendered: true,
  glimpse: 'edits/movie-glimpse.mp4',
  fps: '24000/1001',
  size: [1080, 1920],
  aspect: '9:16',
  seconds: 7.5075,
  frames: 180,
  current: false,
  fade: [0, 0],
  shots: [
    { id: 'c1', n: 1, start: 0, frames: 37, handles: null, takes: [{ k: 0, note: '', when: 'x' }], active: 0 },
    { id: 'c2', n: 2, start: 37, frames: 71, dissolve: 6, takes: [{ k: 0 }, { k: 1, note: 'redo' }], active: 1 },
    { id: 'c3', n: 3, start: 120, frames: 60, stems: { dialogue: true } },
  ],
  audio: [
    { lane: 'dialogue', start: 0, frames: 37, shot: 'c1', volume: 1, bars: [10, 80, 40] },
    { lane: 'effects', start: 37, frames: 71, shot: 'c2', bars: [30, 'loud'] },
    { lane: 'music', start: 0, frames: 180, shot: null, volume: 0.16 },
    { lane: 'music', frames: 10 },
  ],
  lanes: { music: { volume: 1, muted: true }, effects: 'loud' },
};

/**
 * Reads the timeline the checks share.
 *
 * @returns It.
 * @throws Error Where it does not read.
 */
function sent(): MovieTimeline {
  const timeline = readTimeline(SENT);
  expect(timeline !== null, 'the sent timeline reads');
  return timeline;
}

check('a timeline with fields the page does not know still reads, its shape and frames a second parsed', () => {
  const timeline = sent();
  expect(Math.abs(timeline.fps - 23.976) < 0.001, `fps ${String(timeline.fps)}`);
  expect(timeline.aspect !== null && timeline.aspect < 1, 'upright');
  expect(!timeline.current, 'an older render is marked as one');
  expect(timeline.audio.length === 3, 'a stretch of sound it cannot read is left out');
  expect(timeline.lanes.music?.muted === true && timeline.lanes.effects === undefined, 'the mix reads leniently');
});

check('a timeline whose shots cannot be placed reads as none', () => {
  expect(readTimeline({ ...SENT, shots: [{ id: 'c1', frames: 10 }] }) === null, 'a shot without its start');
  expect(readTimeline({ ...SENT, fps: '0' }) === null, 'no frames a second');
  expect(readTimeline({ ...SENT, schema: 2 }) === null, 'a later schema');
  expect(readTimeline('movie') === null, 'not a record');
});

check('a time exactly on a cut belongs to the shot after it', () => {
  const timeline = sent();
  for (const shot of timeline.shots.slice(1)) {
    const cut = shot.start / timeline.fps;
    expect(shotAt(timeline, cut)?.id === shot.id, `the cut into ${shot.id}`);
    expect(shotAt(timeline, cut - 0.5 / timeline.fps)?.id !== shot.id, `just before ${shot.id}`);
  }
});

check('a shot played from its start is the shot on screen there', () => {
  const timeline = sent();
  for (const shot of timeline.shots) {
    expect(shotAt(timeline, shotStart(timeline, shot)) === shot, shot.id);
  }
});

check('a gap between two shots has no shot, and the movie’s end has its last', () => {
  const timeline = sent();
  const gap = 110 / timeline.fps;
  expect(shotAt(timeline, gap) === null, 'the gap');
  expect(shotAt(timeline, timeline.seconds)?.id === 'c3', 'the end');
  expect(shotAt(timeline, -1) === null, 'before the start');
});

check('the arrow keys step to the neighbors of a shot, and from a gap to the shots around it', () => {
  const timeline = sent();
  const [first = null, second = null, third = null] = timeline.shots;
  expect(stepShot(timeline, second, 0, 1) === third, 'next');
  expect(stepShot(timeline, second, 0, -1) === first, 'before');
  expect(stepShot(timeline, first, 0, -1) === null, 'none before the first');
  const gap = 110 / timeline.fps;
  expect(stepShot(timeline, null, gap, 1) === third && stepShot(timeline, null, gap, -1) === second, 'from the gap');
});

check('the lanes keep their blocks inside the movie, in order, a dissolve inside its shot', () => {
  const timeline = sent();
  const shots = pictureBlocks(timeline);
  shots.forEach((block, index) => {
    expect(block.from >= 0 && block.to <= timeline.seconds + 1e-9 && block.from < block.to, `shot ${String(index)}`);
    expect(block.dissolve <= block.to - block.from, 'the dissolve');
    expect(index === 0 || (shots[index - 1]?.to ?? Infinity) <= block.from + 1e-9, 'in order');
  });
  expect((shots[1]?.dissolve ?? 0) > 0, 'a dissolve is kept');
  const lanes = soundLanes(timeline);
  expect(lanes.map((lane) => lane.id).join() === 'dialogue,effects,music', 'the three lanes, an empty one too');
  expect(lanes.find((lane) => lane.id === 'music')?.muted === true, 'a muted lane says so');
});

check('a stretch of sound draws its own bars whole, and one without them its part of the mix', () => {
  const timeline = sent();
  const mix = [1, 2, 3, 4, 5, 6, 7, 8];
  const blocks = soundLanes(timeline).flatMap((lane) => lane.blocks);
  const [dialogue, effects, music] = ['c1', 'c2', null].map((shot) => blocks.find((block) => block.shot === shot));
  expect(dialogue !== undefined && effects !== undefined && music !== undefined, 'the three stretches');
  const own = blockWave(dialogue, mix, timeline.seconds);
  expect(own?.bars.join() === '10,80,40' && own.from === 0 && own.to === 1, 'its own bars, whole');
  const fallback = blockWave(effects, mix, timeline.seconds);
  expect(effects.bars === null, 'bars it cannot read are dropped');
  expect(fallback?.bars === mix && Math.abs(fallback.from - effects.from / timeline.seconds) < 1e-9, 'the mix’s part under it');
  expect(blockWave(music, null, timeline.seconds) === null, 'nothing where no bars were kept');
});

check('a shot’s own sound has a lane only where the movie has some', () => {
  const timeline = readTimeline({ ...SENT, audio: [...SENT.audio, { lane: 'footage', start: 120, frames: 60, shot: 'c3' }] });
  expect(timeline !== null, 'reads');
  expect(soundLanes(timeline).at(-1)?.id === 'footage', 'the lane is drawn last');
});

check('the place a message carries is the shot under the playhead, its time inside that shot and the movie', () => {
  const timeline = sent();
  const [first, second] = timeline.shots;
  expect(pointerAt(timeline, 1).shot === first?.id, 'under the playhead');
  const overCut = pointerAt(timeline, 1.546);
  expect(overCut.shot === second?.id && overCut.at === 1.6 && shotAt(timeline, overCut.at) === second, 'not rounded over a cut');
  const end = pointerAt(timeline, 99);
  expect(end.at === pointerAt(timeline, timeline.seconds).at && end.at <= timeline.seconds, 'within the movie');
  expect(pointerAt(timeline, 1.26).at === 1.3 && pointerAt(timeline, 1).timeline === 'movie', 'to a tenth');
});

/** {@link SENT} before its second shot was made again: one take, the first in play. */
const BEFORE = { ...SENT, shots: SENT.shots.map((shot) => (shot.id === 'c2' ? { ...shot, takes: [{ k: 0 }], active: 0 } : shot)) };

/**
 * Reads a timeline as sent.
 *
 * @param value The timeline sent.
 * @returns It.
 * @throws Error Where it does not read.
 */
function read(value: unknown): MovieTimeline {
  const timeline = readTimeline(value);
  expect(timeline !== null, 'the timeline reads');
  return timeline;
}

/**
 * A conversation of previews of the movie, each a log event as the control plane writes one.
 *
 * @param timelines The timeline each preview's render carries, in the order shown.
 * @returns The events.
 */
function shown(timelines: readonly unknown[]): StudioEvent[] {
  return timelines.map((timeline, index) => {
    const event = parseEvent({
      id: index + 1,
      turn_id: 't1',
      created_at: new Date(index * 1000).toISOString(),
      kind: 'preview',
      data: {
        engine_id: 'e1',
        caption: 'The movie',
        compare: false,
        items: [{ kind: 'video', url: 'https://example.com/movie.mp4', name: 'edits/movie.mp4', timeline }],
      },
    });
    expect(event !== null, 'the preview reads');
    return event;
  });
}

check('a newer timeline names the shot whose takes changed, and none where no take did', () => {
  const before = read(BEFORE);
  const after = sent();
  expect(retakenShot(before, after)?.id === 'c2', 'the shot made again');
  expect(retakenShot(after, after) === null, 'the same timeline');
  expect(retakenShot(null, after) === null, 'nothing shown before');
  expect(retakenShot(read({ ...BEFORE, edit: 'trailer' }), after) === null, 'another edit');
  const added = read({ ...SENT, shots: [...SENT.shots.slice(0, 2), { ...SENT.shots[2], id: 'c9' }] });
  expect(retakenShot(added, sent()) === null && retakenShot(sent(), added) === null, 'a new shot is no new take');
  const back = read({ ...SENT, shots: SENT.shots.map((shot) => (shot.id === 'c2' ? { ...shot, active: 0 } : shot)) });
  expect(retakenShot(after, back)?.id === 'c2', 'going back to an earlier take');
});

check('the movie on the Screen opens at the shot its render made again', () => {
  expect(newestMovie(buildTranscript(shown([BEFORE, SENT])))?.retaken === 'c2', 'after a new take');
  expect(newestMovie(buildTranscript(shown([SENT])))?.retaken === null, 'the first render');
  expect(newestMovie(buildTranscript(shown([SENT, SENT])))?.retaken === null, 'shown again unchanged');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
