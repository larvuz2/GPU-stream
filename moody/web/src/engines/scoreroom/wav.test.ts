/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the cut of a render to a film’s length (`wav.ts`), which run under Node with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { cutWav, readSample, wavShape } from './wav';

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

/**
 * A 24-bit stereo WAV whose samples are all one value.
 *
 * @param seconds Its length at 1000 frames a second.
 * @param value The value.
 * @returns The file.
 */
function steady(seconds: number, value: number): Uint8Array<ArrayBuffer> {
  const frames = seconds * 1000;
  const bytes = new Uint8Array(44 + frames * 6);
  const view = new DataView(bytes.buffer);
  bytes.set(new TextEncoder().encode('RIFF'), 0);
  view.setUint32(4, bytes.length - 8, true);
  bytes.set(new TextEncoder().encode('WAVEfmt '), 8);
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 2, true);
  view.setUint32(24, 1000, true);
  view.setUint32(28, 6000, true);
  view.setUint16(32, 6, true);
  view.setUint16(34, 24, true);
  bytes.set(new TextEncoder().encode('data'), 36);
  view.setUint32(40, frames * 6, true);
  for (let at = 44; at < bytes.length; at += 3) {
    view.setUint8(at, value & 0xff);
    view.setUint8(at + 1, (value >> 8) & 0xff);
    view.setInt8(at + 2, value >> 16);
  }
  return bytes;
}

/** A sample of a cut file, by frame and channel. */
function sample(bytes: Uint8Array, frame: number, channel: number): number {
  return readSample(new DataView(bytes.buffer), 44 + frame * 6 + channel * 3, 3);
}

const source = steady(2, -4_000_000);
const shorter = cutWav(source, 1.5);
check(wavShape(shorter).frames === 1500, 'a longer render is cut to the film’s frames');
check(wavShape(shorter).bits === 24 && wavShape(shorter).channels === 2 && wavShape(shorter).rate === 1000, 'and keeps its format');
check(sample(shorter, 1469, 0) === -4_000_000, 'the sound is untouched up to the fade');
check(Math.abs(sample(shorter, 1485, 1) + 1_866_667) < 200_000, 'it fades over the last 30 ms, in every channel');
check(sample(shorter, 1499, 0) === 0 && sample(shorter, 1499, 1) === 0, 'and ends at silence');

const longer = cutWav(source, 2.25);
check(wavShape(longer).frames === 2250, 'a shorter render is padded to the film’s frames');
check(sample(longer, 1999, 0) === -4_000_000 && sample(longer, 2000, 0) === 0 && sample(longer, 2249, 1) === 0, 'with silence, and no fade');
check(sample(cutWav(steady(2, 8_388_607), 2), 1999, 0) === 8_388_607, 'a render of exactly the length is not faded');

let refused = false;
try {
  cutWav(new Uint8Array(64), 1);
} catch {
  refused = true;
}
check(refused, 'what is no WAV is refused');
