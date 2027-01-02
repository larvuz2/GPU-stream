/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the loudness of a finished sound and of its moments (`levels.ts`), against tones whose loudness the standard gives (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { loudnessOf, momentsOf, powersOfStem, truePeakOf } from './levels';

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

const RATE = 48000;

/** A 16-bit stereo WAV of a tone at a level in dB that may change over time, the same on both sides. */
function tone(seconds: number, hz: number, levelAt: (atSec: number) => number): Uint8Array<ArrayBuffer> {
  const frames = seconds * RATE;
  const bytes = new Uint8Array(44 + frames * 4);
  const view = new DataView(bytes.buffer);
  const tag = (at: number, text: string): void => {
    bytes.set(new TextEncoder().encode(text), at);
  };
  tag(0, 'RIFF');
  tag(8, 'WAVEfmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 2, true);
  view.setUint32(24, RATE, true);
  view.setUint16(34, 16, true);
  tag(36, 'data');
  view.setUint32(40, frames * 4, true);
  for (let frame = 0; frame < frames; frame += 1) {
    const value = Math.round(32767 * 10 ** (levelAt(frame / RATE) / 20) * Math.sin((2 * Math.PI * hz * frame) / RATE));
    view.setInt16(44 + frame * 4, value, true);
    view.setInt16(46 + frame * 4, value, true);
  }
  return bytes;
}

// The standard's own check: a 1 kHz tone at -23 dBFS on both sides is -23 LUFS.
check(loudnessOf(tone(10, 1000, () => -23)) === -23, 'a tone at -23 dBFS is -23 LUFS');
check(Math.abs((loudnessOf(tone(20, 1000, (atSec) => (atSec < 10 ? -23 : -60))) ?? 0) + 23) < 0.2, 'what lies far under the rest does not count');
check((loudnessOf(tone(10, 40, () => -23)) ?? 0) < -24.5, 'a low tone is heard as quieter');
check(loudnessOf(tone(2, 1000, () => -200)) === null, 'silence has no loudness');

// A tone at a quarter of the rate, an eighth of a turn in, has its peaks between its samples, 3 dB over them.
const between = tone(1, 1000, () => -200);
const samples = new DataView(between.buffer);
for (let frame = 0; frame < RATE; frame += 1) {
  for (const side of [0, 2]) {
    samples.setInt16(44 + frame * 4 + side, Math.round(16384 * Math.sin(Math.PI * (frame / 2 + 0.25))), true);
  }
}
check(Math.abs((truePeakOf(between) ?? 0) + 6.02) < 0.3, `a peak between two samples is found: ${truePeakOf(between)}`);
check(truePeakOf(tone(1, 1000, () => -200)) === null && Math.abs((truePeakOf(tone(1, 50, () => -12)) ?? 0) + 12) < 0.1, 'silence has none, and a low tone that of its samples');

const RATE_STEM = 8000;
/** The powers of a sound by itself: a tone at a level in dB that may change over time. */
const alone = (levelAt: (atSec: number) => number): Float64Array =>
  powersOfStem({ rate: RATE_STEM, channels: [Float32Array.from({ length: 8 * RATE_STEM }, (_, frame) => 10 ** (levelAt(frame / RATE_STEM) / 20) * Math.sin((2 * Math.PI * 1000 * frame) / RATE_STEM))] });
const hit = (from: number, db: number) => (atSec: number): number => (atSec >= from && atSec < from + 1 ? db : -200);
const stems = new Map([
  [1, alone(hit(2, -12))],
  [2, alone(hit(2, -18))],
  [3, alone(hit(5, -16))],
  [4, alone(() => -40)],
  [5, alone((atSec) => (atSec < 4.5 && atSec > 3 ? -40 + 14 * (atSec - 3) : -200))],
  [6, alone(hit(2.3, -30))],
  [7, alone(hit(2.6, -20))],
]);
const strokes = [
  { soundId: 4, name: 'Bed', startSec: 0, endSec: 8 },
  { soundId: 1, name: 'Hit', startSec: 2, endSec: 3 },
  { soundId: 2, name: 'Sub', startSec: 2, endSec: 3 },
  { soundId: 5, name: 'Riser', startSec: 3, endSec: 4.5 },
  { soundId: 3, name: 'Logo', startSec: 5, endSec: 6 },
  { soundId: 6, name: 'Door', startSec: 2.3, endSec: 2.8 },
  { soundId: 7, name: 'Ring', startSec: 2.6, endSec: 3 },
];
const mix = (atSec: number): number => (atSec >= 2 && atSec < 3 ? -12 : atSec >= 3 && atSec < 4.5 ? -40 + 14 * (atSec - 3) : atSec >= 4.5 && atSec < 5 ? -200 : atSec >= 5 && atSec < 6 ? -16 : -40);
const { moments, covered } = momentsOf(tone(8, 1000, mix), strokes, stems);
check(moments[0]?.names.join() === 'Hit,Sub' && moments[0].lufs === -12 && (moments[0].rises ?? 0) > 20, `the loudest comes first, with what makes it: ${JSON.stringify(moments)}`);
check(moments[1]?.names[0] === 'Logo' && moments[1].lufs === -16 && moments[1].rises === null, 'one that comes out of silence says so');
const riser = moments.find(({ names }) => names[0] === 'Riser');
check(riser !== undefined && riser.atSec > 4.4 && riser.atSec <= 4.5, `a riser is measured at its end, under its own name: ${JSON.stringify(riser)}`);
check(moments.filter(({ names }) => names.includes('Hit')).length === 1, 'a hit and the layer that peaks after it are one moment');
check(covered.includes('Door') && !covered.includes('Riser'), 'a sound that lies far under what plays with it is told as covered');
check(moments.every(({ atSec }, index) => moments.slice(index + 1).every((other) => Math.abs(other.atSec - atSec) > 0.1)), 'and no moment is told twice');
