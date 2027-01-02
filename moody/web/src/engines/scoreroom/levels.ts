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
 * out. {@link Levels} finds where each stroke is at its loudest, over its whole span and by its sound
 * alone, since a riser's peak is at its end and a door's in its middle, and measures the finished mix
 * there. The sounds heard at that moment are named by how loud each is by itself, so that the mix says
 * where its loudest hit is and what makes it: a hit that is louder than the one the piece goes toward
 * takes that one's weight away, and nothing in the list of strokes shows it.
 *
 * {@link truePeakOf} is how high the wave goes between the samples too, by the filter the same
 * recommendation gives in its Annex 2: a cut and a silence put steps into a wave, so the peak is read
 * of the sound that is written.
 * @module
 */
import { isNumber } from '../../lib/narrow';
import { command, object } from './commands';
import type { ScoreRoomApp, ScoreRoomStem, ScoreRoomTool } from './contract';
import { paintedOf, type Painted } from './painted';
import type { Hands, Part } from './part';
import { readSample, wavShape } from './wav';

/** The length of a block the power is summed over, and how many blocks a window and its step have. */
const BLOCK_SEC = 0.01;
const WINDOW = 40;
const STEP = 10;
/** Windows quieter than this count for nothing, and those this far under the others' loudness. */
const SILENT_LUFS = -70;
const UNDER_LU = 10;
/** Two moments whose windows start closer than this, in blocks, are one. */
const TOGETHER = 30;
/** One stroke that is the loudest of two moments closer than this, in blocks, has made one: a hit and what it grows to. */
const SAME = 150;
/** A sound this far under the loudest of a moment is not heard as part of it, in decibels. */
const COVERED_DB = 10;
/** The most sounds a moment names. */
const NAMED = 4;
/** How many sounds are rendered at once: what runs side by side on a small computer without filling its memory. */
const AT_ONCE = 3;
/** A marker within this of a moment names it. */
const MARKED_SEC = 0.15;

const COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'score.levels',
    'How loud each moment is',
    'Finds where every painted sound is at its loudest, measures the finished score there, and answers those moments with the loudest first: atSec (the peak), the sounds heard there with the one that makes the peak first, lufs (the loudest 400 ms around it), underLoudest in dB, and rises, how much louder that is than the 400 ms before. covered names the sounds whose own peak lies 10 dB or more under what plays with it. Ask before the end of a trailer or a logo film: the hit everything goes toward belongs at the top, 2 dB or more over the next; where another is, lower that one with update_strokes gainDb, or clear the time before the last one with silence.add. Renders the score, and each sound by itself, where the piece changed since the last time, which takes a few renders’ time; asked again after a call that ran out of time, it goes on from there.',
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
 * The power of each 10 ms of a sound as it is heard, its channels summed.
 *
 * @param rate Its frames a second.
 * @param frames How many there are.
 * @param channels How many channels.
 * @param sampleAt A sample, from -1 to 1, by its channel and its frame.
 * @returns The mean squares behind the K filters.
 */
function powers(rate: number, frames: number, channels: number, sampleAt: (channel: number, frame: number) => number): Float64Array {
  const block = Math.round(rate * BLOCK_SEC);
  const out = new Float64Array(Math.floor(frames / block));
  for (let channel = 0; channel < channels; channel += 1) {
    const stages = filters(rate).map((filter) => ({ filter, x1: 0, x2: 0, y1: 0, y2: 0 }));
    for (let frame = 0; frame < out.length * block; frame += 1) {
      let sample = sampleAt(channel, frame);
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

/** The powers of a WAV. */
function powersOfWav(bytes: Uint8Array): Float64Array {
  const { rate, channels, bits, dataAt, frames } = wavShape(bytes);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const width = bits / 8;
  return powers(rate, frames, channels, (channel, frame) => readSample(view, dataAt + (frame * channels + channel) * width, width) / 2 ** (bits - 1));
}

/** The powers of a sound rendered by itself. */
export function powersOfStem({ rate, channels }: Pick<ScoreRoomStem, 'rate' | 'channels'>): Float64Array {
  return powers(rate, channels[0]?.length ?? 0, channels.length, (channel, frame) => channels[channel]?.[frame] ?? 0);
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
  const blocks = powersOfWav(bytes);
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

/** The filter of BS.1770-4, Annex 2, that gives four samples for each: its first two phases; the others are these backward. */
const PHASES = [
  [0.001708984375, 0.010986328125, -0.0196533203125, 0.033203125, -0.0594482421875, 0.1373291015625, 0.97216796875, -0.102294921875, 0.047607421875, -0.026611328125, 0.014892578125, -0.00830078125],
  [-0.0291748046875, 0.029296875, -0.0517578125, 0.089111328125, -0.16650390625, 0.465087890625, 0.77978515625, -0.2003173828125, 0.1015625, -0.0582275390625, 0.0330810546875, -0.0189208984375],
] as const;
const BETWEEN = [...PHASES, ...PHASES.map((taps) => taps.toReversed())].map((taps) => Float64Array.from(taps));
const TAPS = 12;
/** The most the filter can make of samples no higher than 1. */
const MOST_GAIN = Math.max(...BETWEEN.map((taps) => taps.reduce((sum, tap) => sum + Math.abs(tap), 0)));
/** How many frames are passed over at once where none of them can reach the peak so far. */
const PEAK_BLOCK = 256;

/**
 * The true peak of a WAV.
 *
 * @param bytes The file.
 * @returns dB under full scale, or `null` for silence.
 */
export function truePeakOf(bytes: Uint8Array): number | null {
  const { channels, bits, dataAt, frames } = wavShape(bytes);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const width = bits / 8;
  let peak = 0;
  for (let channel = 0; channel < channels; channel += 1) {
    // Nothing is ahead of the sound and behind it, and the filter reaches there.
    const samples = new Float64Array(frames + 2 * TAPS);
    for (let frame = 0; frame < frames; frame += 1) {
      samples[TAPS + frame] = readSample(view, dataAt + (frame * channels + channel) * width, width) / 2 ** (bits - 1);
    }
    for (let start = 0; start < samples.length - TAPS; start += PEAK_BLOCK) {
      const end = Math.min(start + PEAK_BLOCK, samples.length - TAPS);
      let highest = 0;
      for (let at = start; at < end + TAPS; at += 1) {
        highest = Math.max(highest, Math.abs(samples[at] ?? 0));
      }
      peak = Math.max(peak, highest);
      if (highest * MOST_GAIN <= peak) {
        continue;
      }
      for (let at = start; at < end; at += 1) {
        for (const taps of BETWEEN) {
          let sum = 0;
          for (let tap = 0; tap < TAPS; tap += 1) {
            sum += (taps[tap] ?? 0) * (samples[at + tap] ?? 0);
          }
          peak = Math.max(peak, Math.abs(sum));
        }
      }
    }
  }
  return peak === 0 ? null : 20 * Math.log10(peak);
}

/** A moment something is at its loudest, and how loud it is there. */
export interface Moment {
  /** Where the sound that makes it peaks. */
  atSec: number;
  /** The sounds heard there, the one that makes it first. */
  names: string[];
  lufs: number | null;
  /** How much louder than the 400 ms before it, or `null` where nothing was heard then. */
  rises: number | null;
}

/** A stroke, as far as its loudness goes. */
type Span = Pick<Painted, 'startSec' | 'endSec' | 'soundId' | 'name'>;

/** Where a moment's window starts, in blocks, and the stroke that is the loudest in it. */
interface Made {
  start: number;
  by: Span | undefined;
}

/** The first block of a stretch that is as loud as any in it, to within a tenth of a decibel: a hit that holds its level peaks at its front. */
function mostOf(from: number, to: number, measure: (block: number) => number): number {
  const values = Array.from({ length: Math.max(1, to - from) }, (_, index) => measure(from + index));
  const most = Math.max(...values) * 10 ** -0.01;
  return from + values.findIndex((value) => value >= most);
}

/**
 * Measures the moments the strokes are at their loudest.
 *
 * @param bytes The finished sound, a WAV.
 * @param strokes What is painted.
 * @param stems The powers of each sound by itself ({@link powersOfStem}).
 * @returns The moments, the loudest first, and the sounds that are heard at the peak of none of their strokes.
 */
export function momentsOf(bytes: Uint8Array, strokes: readonly Span[], stems: ReadonlyMap<number, Float64Array>): { moments: Moment[]; covered: string[] } {
  const blocks = powersOfWav(bytes);
  const told = (power: number): number | null => (lufs(power) > SILENT_LUFS ? Math.round(lufs(power) * 10) / 10 : null);
  const named = new Map(strokes.map(({ soundId, name }) => [soundId, name]));
  const heard = new Set<string>();
  const found: (Moment & Made)[] = [];
  for (const { soundId, name, startSec, endSec } of strokes) {
    const own = soundId === null ? undefined : stems.get(soundId);
    const first = Math.floor(startSec / BLOCK_SEC);
    const last = Math.min(blocks.length, Math.ceil(endSec / BLOCK_SEC));
    if (own === undefined || last <= first) {
      continue;
    }
    const start = mostOf(first, Math.max(first + 1, last - WINDOW + 1), (block) => window(own, block));
    const loudest = Math.max(...[...stems.values()].map((stem) => window(stem, start)));
    if (loudest === 0 || lufs(window(own, start)) < lufs(loudest) - COVERED_DB) {
      continue;
    }
    heard.add(name);
    const names = [...stems]
      .map(([id, stem]) => ({ name: named.get(id) ?? '', power: window(stem, start) }))
      .filter((one) => one.name !== '' && lufs(one.power) >= lufs(loudest) - COVERED_DB)
      .sort((one, other) => other.power - one.power);
    const [makerId, maker] = [...stems].find(([, stem]) => window(stem, start) === loudest) ?? [soundId, own];
    const [loud, before] = [told(window(blocks, start)), told(window(blocks, start - WINDOW))];
    found.push({
      start,
      by: strokes.find((one) => one.soundId === makerId && one.startSec <= (start + WINDOW) * BLOCK_SEC && one.endSec > start * BLOCK_SEC),
      atSec: Math.round(mostOf(start, Math.min(start + WINDOW, blocks.length), (block) => maker[block] ?? 0) * BLOCK_SEC * 100) / 100,
      names: names.slice(0, NAMED).map((one) => one.name),
      lufs: loud,
      rises: start < WINDOW || before === null || loud === null ? null : Math.round((loud - before) * 10) / 10,
    });
  }
  const moments: (Moment & Made)[] = [];
  for (const one of found.sort((a, b) => (b.lufs ?? -Infinity) - (a.lufs ?? -Infinity))) {
    if (moments.every(({ start, by }) => Math.abs(start - one.start) >= (by === one.by ? SAME : TOGETHER))) {
      moments.push(one);
    }
  }
  return { moments: moments.map(({ atSec, names, lufs: loud, rises }) => ({ atSec, names, lufs: loud, rises })), covered: [...new Set(strokes.map(({ name }) => name))].filter((name) => !heard.has(name)) };
}

/** The loudness of the piece's moments, as a part of the room. */
export class Levels implements Part {
  readonly name = 'levels';
  readonly commands = COMMANDS;
  /** The sounds measured by themselves, of the piece as it stood. */
  private measured: { revision: string; stems: Map<number, Float64Array> } = { revision: '', stems: new Map() };
  private readonly hands: Hands;
  private readonly render: ScoreRoomApp['renderSounds'];

  /**
   * @param hands What the room lends.
   * @param render Renders sounds of the piece by themselves.
   */
  constructor(hands: Hands, render: ScoreRoomApp['renderSounds']) {
    this.hands = hands;
    this.render = render;
  }

  /** The powers of sounds by themselves, each kept until the piece changes. */
  private async stems(soundIds: readonly number[]): Promise<ReadonlyMap<number, Float64Array>> {
    const revision = this.hands.revision();
    if (this.measured.revision !== revision) {
      this.measured = { revision, stems: new Map() };
    }
    const { stems } = this.measured;
    const left = soundIds.filter((id) => !stems.has(id));
    for (let from = 0; from < left.length; from += AT_ONCE) {
      const some = left.slice(from, from + AT_ONCE);
      const rendered = await this.render(some);
      for (const id of some) {
        const stem = rendered.find(({ soundId }) => soundId === id);
        stems.set(id, stem === undefined ? new Float64Array() : powersOfStem(stem));
      }
    }
    return stems;
  }

  answer(_method: string, params: Record<string, unknown>): Promise<unknown> {
    return this.hands.serial(async () => {
      const limit = isNumber(params.limit) ? params.limit : 12;
      const strokes = paintedOf(await this.hands.tool('list_strokes', {})).filter(({ muted }) => !muted);
      if (strokes.length === 0) {
        throw new Error('Nothing is painted yet.');
      }
      const { path, bytes, loudnessLufs, truePeakDb } = await this.hands.finished(null);
      const stems = await this.stems([...new Set(strokes.flatMap(({ soundId }) => soundId ?? []))]);
      const { moments, covered } = momentsOf(bytes, strokes, stems);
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
        ...(covered.length === 0 ? {} : { covered }),
      };
    });
  }
}
