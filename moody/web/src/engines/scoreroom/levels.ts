/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How loud a finished sound is, and its moments in order of loudness.
 *
 * {@link loudnessOf} is the integrated loudness of ITU-R BS.1770: both channels through the K
 * filters, windows of 400 ms every 100 ms, those under -70 LUFS and those 10 under the rest left
 * out. {@link Levels} measures the same windows after each place something is painted from, so that
 * a mix says by itself where its loudest hit is: a hit that is louder than the one the piece goes
 * toward takes that one's weight away, and nothing in the list of strokes shows it.
 * @module
 */
import { isNumber } from '../../lib/narrow';
import { command, object } from './commands';
import type { ScoreRoomTool } from './contract';
import type { Hands, Part } from './part';
import { paintedOf } from './sounds';
import { readSample, wavShape } from './wav';

/** The length of a block the power is summed over, and how many blocks a window and its step have. */
const BLOCK_SEC = 0.01;
const WINDOW = 40;
const STEP = 10;
/** Windows quieter than this count for nothing, and those this far under the others' loudness. */
const SILENT_LUFS = -70;
const UNDER_LU = 10;
/** Strokes that begin within this of each other are one moment. */
const TOGETHER_SEC = 0.12;
/** How long after a moment its loudest window may begin. */
const AFTER_SEC = 0.6;
/** A marker within this of a moment names it. */
const MARKED_SEC = 0.15;

const COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'score.levels',
    'How loud each moment is',
    'Measures the finished score at every second something is painted from, and answers those moments with the loudest first: atSec, the sounds that start there, lufs (the loudest 400 ms just after it), underLoudest in dB, and rises, how much louder that is than the 400 ms before. Ask before the end of a trailer or a logo film: the hit everything goes toward belongs at the top, 2 dB or more over the next; where another is, lower that one with update_strokes gainDb, or clear the time before the last one with silence.add. Renders first where the piece changed since the last render.',
    false,
    object({ limit: { type: 'integer', minimum: 1, maximum: 100, description: 'How many; 12 where not given.' } }),
  ),
];

/** One second-order filter: what it does with the last two samples in and out. */
type Filter = readonly [b0: number, b1: number, b2: number, a1: number, a2: number];

/** The two K filters at a rate: a shelf that lifts the highs by 4 dB, and a cut of the lows. */
function filters(rate: number): readonly Filter[] {
  const shelf = Math.tan((Math.PI * 1681.974450955533) / rate);
  const q = shelf / 0.7071752369554196;
  const high = 10 ** (3.999843853973347 / 20);
  const middle = high ** 0.4996667741545416;
  const whole = 1 + q + shelf * shelf;
  const cut = Math.tan((Math.PI * 38.13547087602444) / rate);
  const p = cut / 0.5003270373238773;
  const all = 1 + p + cut * cut;
  return [
    [(high + middle * q + shelf * shelf) / whole, (2 * (shelf * shelf - high)) / whole, (high - middle * q + shelf * shelf) / whole, (2 * (shelf * shelf - 1)) / whole, (1 - q + shelf * shelf) / whole],
    [1, -2, 1, (2 * (cut * cut - 1)) / all, (1 - p + cut * cut) / all],
  ];
}

/**
 * The power of each 10 ms of a WAV as it is heard, its channels summed.
 *
 * @param bytes The file.
 * @returns The mean squares behind the K filters.
 */
function powers(bytes: Uint8Array): Float64Array {
  const { rate, channels, bits, dataAt, frames } = wavShape(bytes);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const width = bits / 8;
  const block = Math.round(rate * BLOCK_SEC);
  const out = new Float64Array(Math.floor(frames / block));
  for (let channel = 0; channel < channels; channel += 1) {
    const stages = filters(rate).map((filter) => ({ filter, x1: 0, x2: 0, y1: 0, y2: 0 }));
    for (let frame = 0; frame < out.length * block; frame += 1) {
      let sample = readSample(view, dataAt + (frame * channels + channel) * width, width) / 2 ** (bits - 1);
      for (const stage of stages) {
        const [b0, b1, b2, a1, a2] = stage.filter;
        const y = b0 * sample + b1 * stage.x1 + b2 * stage.x2 - a1 * stage.y1 - a2 * stage.y2;
        stage.x2 = stage.x1;
        stage.x1 = sample;
        stage.y2 = stage.y1;
        stage.y1 = y;
        sample = y;
      }
      const at = Math.floor(frame / block);
      out[at] = (out[at] ?? 0) + (sample * sample) / block;
    }
  }
  return out;
}

const lufs = (power: number): number => (power > 0 ? -0.691 + 10 * Math.log10(power) : -Infinity);

/** The mean power of the window that starts with a block, as far as there are blocks. */
function window(blocks: Float64Array, start: number): number {
  return blocks.subarray(Math.max(0, start), Math.max(0, start) + WINDOW).reduce((sum, power) => sum + power, 0) / WINDOW;
}

/**
 * The integrated loudness of a WAV.
 *
 * @param bytes The file.
 * @returns LUFS, or `null` for silence.
 */
export function loudnessOf(bytes: Uint8Array): number | null {
  const blocks = powers(bytes);
  const windows: number[] = [];
  for (let start = 0; start + WINDOW <= blocks.length; start += STEP) {
    windows.push(window(blocks, start));
  }
  const mean = (kept: readonly number[]): number => kept.reduce((sum, power) => sum + power, 0) / kept.length;
  const heard = windows.filter((power) => lufs(power) > SILENT_LUFS);
  if (heard.length === 0) {
    return null;
  }
  const least = lufs(mean(heard)) - UNDER_LU;
  return Math.round(lufs(mean(heard.filter((power) => lufs(power) > least))) * 10) / 10;
}

/** A second something starts on, and how loud it is there. */
export interface Moment {
  atSec: number;
  names: string[];
  lufs: number | null;
  /** How much louder than the 400 ms before it, or `null` where nothing was heard then. */
  rises: number | null;
}

/**
 * Measures the seconds something starts on.
 *
 * @param bytes The finished sound, a WAV.
 * @param starts What starts when.
 * @returns The moments, the loudest first.
 */
export function momentsOf(bytes: Uint8Array, starts: readonly { startSec: number; name: string }[]): Moment[] {
  const blocks = powers(bytes);
  const groups: { atSec: number; names: Set<string> }[] = [];
  for (const { startSec, name } of [...starts].sort((one, other) => one.startSec - other.startSec)) {
    const open = groups.at(-1);
    if (open !== undefined && startSec - open.atSec <= TOGETHER_SEC) {
      open.names.add(name);
    } else {
      groups.push({ atSec: startSec, names: new Set([name]) });
    }
  }
  const told = (power: number): number | null => (lufs(power) > SILENT_LUFS ? Math.round(lufs(power) * 10) / 10 : null);
  return groups
    .filter(({ atSec }) => atSec / BLOCK_SEC < blocks.length)
    .map(({ atSec, names }, index) => {
      const first = Math.floor(atSec / BLOCK_SEC);
      // Not into the next moment, which is measured by itself.
      const next = Math.floor((groups[index + 1]?.atSec ?? Infinity) / BLOCK_SEC) - WINDOW;
      const last = Math.max(first, Math.min(next, first + AFTER_SEC / BLOCK_SEC));
      let most = 0;
      for (let start = first; start <= last; start += 1) {
        most = Math.max(most, window(blocks, start));
      }
      const before = told(window(blocks, first - WINDOW));
      const loud = told(most);
      return { atSec, names: [...names], lufs: loud, rises: first < WINDOW || before === null || loud === null ? null : Math.round((loud - before) * 10) / 10 };
    })
    .sort((one, other) => (other.lufs ?? -Infinity) - (one.lufs ?? -Infinity));
}

/** The loudness of the piece's moments, as a part of the room. */
export class Levels implements Part {
  readonly name = 'levels';
  readonly commands = COMMANDS;
  private readonly hands: Hands;

  /** @param hands What the room lends. */
  constructor(hands: Hands) {
    this.hands = hands;
  }

  answer(_method: string, params: Record<string, unknown>): Promise<unknown> {
    return this.hands.serial(async () => {
      const limit = isNumber(params.limit) ? params.limit : 12;
      const strokes = paintedOf(await this.hands.tool('list_strokes', {})).filter(({ muted }) => !muted);
      if (strokes.length === 0) {
        throw new Error('Nothing is painted yet.');
      }
      const { path, bytes, loudnessLufs, truePeakDb } = await this.hands.finished(null);
      const moments = momentsOf(bytes, strokes);
      const loudest = moments[0]?.lufs ?? null;
      const { markers } = this.hands.piece();
      return {
        path,
        loudnessLufs,
        truePeakDb,
        total: moments.length,
        moments: moments.slice(0, limit).map(({ atSec, names, lufs: loud, rises }) => {
          const marker = markers.find((one) => Math.abs(one.atSec - atSec) <= MARKED_SEC);
          return {
            atSec,
            ...(marker === undefined ? {} : { marker: marker.name }),
            sounds: names,
            lufs: loud,
            underLoudest: loud === null || loudest === null ? null : Math.round((loudest - loud) * 10) / 10,
            rises: rises ?? 'from silence',
          };
        }),
      };
    });
  }
}
