/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the control track as the piece and its sound give it (`control.ts`), which run under
 * Node with no page (`npm test -- scoreroom/control`). A failure throws.
 * @module
 */
import { analyze } from '../../soundmap/analyzer';
import { openControl, readControl } from '../../soundmap/control';
import { factsOf, makeTrack, notesOf, readSound, readStrokes, samplesOf, stemNames, summed, wantedStems, type StrokeFacts } from './control';
import { cutWav } from './wav';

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

/** Whether two values are written alike. */
const same = (one: unknown, other: unknown): boolean => JSON.stringify(one) === JSON.stringify(other);

const RATE = 8000;
const SECONDS = 4;

/** A 16-bit WAV of one channel. */
function wavOf(samples: Float32Array): Uint8Array<ArrayBuffer> {
  const bytes = new Uint8Array(44 + samples.length * 2);
  const view = new DataView(bytes.buffer);
  const text = new TextEncoder();
  bytes.set(text.encode('RIFF'), 0);
  view.setUint32(4, bytes.length - 8, true);
  bytes.set(text.encode('WAVEfmt '), 8);
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true);
  view.setUint32(28, RATE * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  bytes.set(text.encode('data'), 36);
  view.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, index) => {
    view.setInt16(44 + index * 2, Math.round(sample * 32767), true);
  });
  return cutWav(bytes, SECONDS);
}

/** A tone from one second to another. */
function tone(from: number, to: number, hertz: number): Float32Array<ArrayBuffer> {
  return Float32Array.from({ length: RATE * SECONDS }, (_, index) => (index >= from * RATE && index < to * RATE ? 0.5 * Math.sin((2 * Math.PI * hertz * index) / RATE) : 0));
}

const stroke: StrokeFacts = { soundId: 1, startSec: 1, endSec: 3, offsetSec: 0, phaseSec: 0, plain: true };
const bell = { soundId: 1, name: 'Bell', seconds: 1, notes: [[0, 1], [0.5, 0.6]] as const };

check(same(notesOf(stroke, bell), [[1, 1], [1.5, 0.6], [2, 1], [2.5, 0.6]]), 'a stroke longer than its sound plays its notes again with each round');
check(same(notesOf({ ...stroke, offsetSec: 0.5 }, bell), [[1, 0.6], [1.5, 0.6], [2, 0.6], [2.5, 0.6]]), 'a stroke that starts within its sound goes round from there');
check(same(notesOf({ ...stroke, phaseSec: 0.25, endSec: 2 }, bell), [[1.25, 0.6], [1.75, 1]]), 'a stroke that starts within a round plays what is left of it');
check(notesOf({ ...stroke, plain: false }, bell) === null && notesOf(stroke, { ...bell, notes: null }) === null, 'notes are told only where the program knows when they sound');

check(
  readStrokes({ strokes: [{ soundId: 1, startSec: 0, endSec: 1, muted: true }, { soundId: 1, startSec: 0 }, { soundId: 2, startSec: 0, endSec: 1, reversed: true }] }).map((one) => [one.soundId, one.plain]).join() === '2,false',
  'a muted stroke and one without times are left out, and one played backward is not plain',
);
check(same(readSound({ soundId: 3, name: 'Kit', durationSec: 2, recipe: { skipSec: 0.5, notes: [{ atSec: 0.25 }, { atSec: 1, gain: 0.5 }] } })?.notes, [[0.5, 0.5]]), 'notes are counted from where the sound is cut in');
check(same(stemNames(['Wonder bed', 'a.b: c', 'Wonder bed', '..']), ['Wonder bed', 'a b c', 'Wonder bed 2', 'Sound']), 'a stem’s name can be addressed and is its own');

const facts = factsOf({ bpm: 120, barBeats: 4, markers: [{ atSec: 2, name: 'Logo' }, { atSec: 9, name: 'Late' }] }, [stroke, { ...stroke, soundId: 2, startSec: 2, endSec: 4 }], [bell, { soundId: 2, name: 'Pad', seconds: 8, notes: null }, { soundId: 3, name: 'Unused', seconds: 1, notes: null }], SECONDS);
check(same(facts.bars, [0, 2]) && same(facts.cues, [{ at: 2, name: 'Logo' }]), 'bars and cues are those within the finished sound');
check(facts.sounds.map((sound) => sound.name).join() === 'Bell,Pad', 'a sound nothing plays is no stem');
check(same(wantedStems({ drums: ['bell'], all: [1, 'Pad'] }, facts), [{ name: 'drums', soundIds: [1] }, { name: 'all', soundIds: [1, 2] }]), 'groups name sounds by name, whatever the case, or by number');
let refused = '';
try {
  wantedStems({ drums: ['Snare'] }, facts);
} catch (failure) {
  refused = String(failure);
}
check(refused.includes('Snare') && refused.includes('Bell, Pad'), 'a sound that is not there is refused with those that are');

const low = tone(1, 3, 90);
const high = tone(2, 4, 2500);
const mixed = low.map((sample, index) => (sample + (high[index] ?? 0)) / 2);
const read = samplesOf(wavOf(mixed));
check(read.rate === RATE && read.channels[0]?.length === RATE * SECONDS && Math.abs((read.channels[0][RATE + 20] ?? 0) - (mixed[RATE + 20] ?? 0)) < 1e-3, 'a WAV is read sample for sample');
check(summed([{ soundId: 1, rate: RATE, channels: [low, low] }, { soundId: 2, rate: RATE, channels: [high] }], 4).every((side) => side.length === 4), 'a sum is as long as it is asked');

const asked: number[][] = [];
const track = await makeTrack({
  title: 'Test',
  wav: wavOf(mixed),
  facts,
  wanted: wantedStems(true, facts),
  render: (ids) => {
    asked.push([...ids]);
    return Promise.resolve(ids.map((soundId) => ({ soundId, rate: RATE, channels: [soundId === 1 ? low : high] })));
  },
  analyze: (channels, rate, options) => Promise.resolve(analyze(channels, rate, options)),
});
const control = openControl(readControl(JSON.parse(JSON.stringify(track))));
check(same(asked, [[1, 2]]), 'each sound is rendered once');
check(track.seconds === SECONDS && same(track.tempo, facts.tempo) && same(track.cues, facts.cues), 'length, tempo, and cues are the piece’s own');
check(same(track.stems?.Bell?.events.note, [[1, 1], [1.5, 0.6], [2, 1], [2.5, 0.6]]) && same(track.events.start, [[1, 1], [2, 1]]), 'the events of the piece are in the track to the millisecond');
check(control.at('Bell.level', 1.5) > 0.5 && control.at('Bell.level', 3.6) < 0.1 && control.at('Pad.level', 1.5) < 0.1 && control.at('Pad.level', 3.6) > 0.5, 'a stem’s channels are its own sound’s');
check(control.at('bass', 1.5) > 0.5 && control.at('bass', 3.6) < 0.3, 'the mix’s channels are the finished sound’s');
const bare = await makeTrack({ title: 'Test', wav: wavOf(mixed), facts, wanted: [], render: () => Promise.reject(new Error('rendered')), analyze: (channels, rate, options) => Promise.resolve(analyze(channels, rate, options)) });
check(same(bare.stems?.Pad, { channels: {}, events: { start: [[2, 1]], end: [[4, 1]] } }), 'a stem nobody asked for has its exact events and nothing rendered');
