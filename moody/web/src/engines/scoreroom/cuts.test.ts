/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the rule that finds a film's cuts (`cuts.ts`) on made frames, which run under Node
 * with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { difference, findCuts, SCENES_MOST, type Frame } from './cuts';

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

/** The color of a made film at a time and a pixel. */
type Film = (atSec: number, x: number, y: number) => number;

/** A film's frame, shown at 24 a second. */
function frame(film: Film, atSec: number): Frame {
  const shown = Math.floor(atSec * 24 + 1e-6) / 24;
  const pixels = new Uint8Array(32 * 32 * 4);
  for (let y = 0; y < 32; y += 1) {
    for (let x = 0; x < 32; x += 1) {
      const value = Math.min(255, Math.max(0, Math.round(film(shown, x, y))));
      pixels.set([value, value, value, 255], (y * 32 + x) * 4);
    }
  }
  return { atSec, pixels };
}

/** The cuts found in a film of some seconds, its coarse frames a quarter second apart. */
function cutsOf(film: Film, seconds: number): Promise<number[]> {
  const coarse = Array.from({ length: Math.ceil(seconds * 4) }, (_, index) => frame(film, index / 4));
  return findCuts(coarse, seconds, (atSec) => Promise.resolve(frame(film, atSec)));
}

/** A picture with shapes in it, so that moving it changes pixels. */
const picture = (base: number): ((x: number, y: number) => number) => (x, y) => base + 40 * Math.sin((x + y) / 3) + y;
const dark = picture(50);
const bright = picture(180);

check(difference(frame(dark, 0).pixels, frame(dark, 0).pixels) === 0, 'a frame does not differ from itself');

const hard = await cutsOf((atSec, x, y) => (atSec < 73 / 24 - 1e-3 ? dark(x, y) : atSec < 182 / 24 - 1e-3 ? bright(x, y) : dark(y, x)), 10);
check(hard.length === 2 && Math.abs((hard[0] ?? 0) - 73 / 24) <= 1 / 24 && Math.abs((hard[1] ?? 0) - 182 / 24) <= 1 / 24, `hard cuts, within a frame: ${hard.join()}`);
/** The same picture with a twentieth of its light, in whole levels as a film has it. */
const night = (shot: (x: number, y: number) => number) => (x: number, y: number) => Math.max(0, shot(x, y)) * 0.05;
const nights = await cutsOf((atSec, x, y) => (atSec < 73 / 24 - 1e-3 ? night(dark)(x, y) : atSec < 182 / 24 - 1e-3 ? night((at, by) => (at % 8 < 3 ? 190 : by))(x, y) : night((at) => 40 + at * 4)(x, y)), 10);
check(nights.length === 2 && Math.abs((nights[0] ?? 0) - 73 / 24) <= 1 / 24 && Math.abs((nights[1] ?? 0) - 182 / 24) <= 1 / 24, `cuts between night shots: ${nights.join()}`);
const grain = await cutsOf((atSec, x, y) => night(dark)(x + atSec * 4, y) + ((x * 7919 + y * 104729 + Math.floor(atSec * 24) * 1299709) % 5) - 2, 8);
check(grain.length === 0, `nor a pan at night, with grain: ${grain.join()}`);
check((await cutsOf((_, x, y) => dark(x, y), 6)).length === 0, 'a still film has none');
const pan = await cutsOf((atSec, x, y) => dark(x + atSec * 4, y), 8);
check(pan.length === 0, `nor a slow pan: ${pan.join()}`);
const fast = await cutsOf((atSec, x, y) => dark(x + Math.max(0, Math.min(atSec - 3, 1)) * 60, y), 8);
check(fast.length === 0, `nor a fast one: ${fast.join()}`);
const flash = await cutsOf((atSec, x, y) => (Math.abs(atSec - 3) < 0.02 ? 255 : dark(x, y)), 6);
check(flash.length === 0, `nor a flash of one frame: ${flash.join()}`);
const fade = await cutsOf((atSec, x, y) => dark(x, y) * Math.max(0, Math.min(1, (5 - atSec) / 2)), 7);
check(fade.length === 0, `nor a fade: ${fade.join()}`);
const close = await cutsOf((atSec, x, y) => (atSec < 3 ? dark(x, y) : atSec < 3.5 ? bright(x, y) : dark(y, x)), 8);
check(close.length === 1, `no two scenes within a second: ${close.join()}`);
const many = await cutsOf((atSec, x, y) => (Math.floor(atSec / 1.5) % 2 === 0 ? dark(x, y) : bright(x, y)), 60);
check(many.length === SCENES_MOST - 1, `at most ${SCENES_MOST} scenes: ${many.length + 1}`);
