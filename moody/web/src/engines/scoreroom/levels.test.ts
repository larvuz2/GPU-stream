/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the loudness of a finished sound and of its moments (`levels.ts`), against tones whose loudness the standard gives (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { loudnessOf, momentsOf } from './levels';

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

const starts = [{ startSec: 2, name: 'Hit' }, { startSec: 2.05, name: 'Sub' }, { startSec: 5, name: 'Logo' }, { startSec: 0, name: 'Bed' }];
const hits = (atSec: number): number => (atSec >= 2 && atSec < 3 ? -12 : atSec >= 4.5 && atSec < 5 ? -200 : atSec >= 5 && atSec < 6 ? -16 : -40);
const moments = momentsOf(tone(8, 1000, hits), starts);
check(moments.map(({ atSec }) => atSec).join() === '2,5,0', 'moments come with the loudest first');
check(moments[0]?.names.join() === 'Hit,Sub' && moments[0].lufs === -12 && moments[0].rises === 28, `what starts together is one, measured against what was before it: ${JSON.stringify(moments[0])}`);
check(moments[1]?.lufs === -16 && moments[1].rises === null && moments[2]?.lufs === -40, `and one that comes out of silence says so: ${JSON.stringify(moments)}`);
