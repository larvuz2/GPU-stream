/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The sound engine of the pinned program, run under Node with no page.
 *
 * A checkout of the program (`build.ts`) has the engine among its packages, built: every
 * instrument and effect as WebAssembly with a description of its parameters and presets, and a
 * renderer that plays notes through them faster than they sound. What is rendered here is what the
 * program renders for the same `create_sound`; {@link mixed} then lays strokes down as its timeline
 * does, without the field's room and the master.
 *
 * The page's own modules are imported as they stand: they name each other without an ending, which
 * the site's bundler resolves and Node does not, so {@link pageModules} has Node look for `.ts`.
 * @module
 */
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

/** Samples a second of everything rendered. */
export const RATE = 48000;

/** Where the page keeps the Score Room's modules and data. */
export const PAGE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'web', 'src', 'engines', 'scoreroom');

/** A parameter of a device. */
export interface Parameter {
  min: number;
  max: number;
  default: number;
  unit?: string;
  name?: string;
  description?: string;
}

/** An instrument or an effect. */
export interface Device {
  id: string;
  name: string;
  category: string;
  description?: string;
  params: Readonly<Record<string, Parameter>>;
  presets: Readonly<Record<string, Readonly<Record<string, number>>>>;
}

/** The peak a made sound is brought to where it asks for none. */
const PEAK_DB = -6;

/** Left and right. */
export type Stereo = [Float32Array, Float32Array];

/** What the engine measures of a sound. */
export interface Loudness {
  integratedLufs: number | null;
  maxMomentaryLufs: number | null;
  truePeakDbtp: number;
}

/** What of the engine is used. */
interface Engine {
  STOCK_WASM_DEVICES: readonly Device[];
  renderPatch(patch: unknown, options: unknown): Promise<{ channels: Float32Array[] }>;
}

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null;
const isEngine = (value: unknown): value is Engine => isRecord(value) && Array.isArray(value.STOCK_WASM_DEVICES) && typeof value.renderPatch === 'function';
const isMeter = (value: unknown): value is { measure(channels: readonly Float32Array[], rate: number): Loudness } =>
  isRecord(value) && typeof value.measure === 'function';

/** Has Node find the page's modules, and read its data, as the site's bundler does. */
export function pageModules(): void {
  registerHooks({
    resolve: (name, context, next) => {
      const ours = context.parentURL?.includes('/moody/') === true && name.startsWith('.');
      return next(ours && path.extname(name) === '' ? `${name}.ts` : name, context);
    },
    load: (url, context, next) =>
      url.endsWith('.json') ? { format: 'module', source: `export default ${readFileSync(fileURLToPath(url), 'utf8')}`, shortCircuit: true } : next(url, context),
  });
}

/** The engine, opened. */
export interface LiveMix {
  devices: ReadonlyMap<string, Device>;
  /** Renders the sound a `create_sound` makes, at the peak it asks for. */
  sound(args: Readonly<Record<string, unknown>>): Promise<Stereo>;
  /** Renders it at the level its devices give it. */
  raw(args: Readonly<Record<string, unknown>>): Promise<Stereo>;
  measure(sound: Stereo): Loudness;
}

const number = (value: unknown, otherwise: number): number => (typeof value === 'number' ? value : otherwise);

/**
 * Opens the engine of a checkout of the program.
 *
 * @param checkout The checkout, with its packages installed.
 * @returns The engine.
 * @throws Error where the checkout has no such engine.
 */
export async function openLiveMix(checkout: string): Promise<LiveMix> {
  const dist = path.join(path.resolve(checkout), 'node_modules', '@kieranklaassen', 'live-mix', 'dist');
  const engine: unknown = await import(pathToFileURL(path.join(dist, 'dsp', 'index.js')).href);
  const meter: unknown = await import(pathToFileURL(path.join(dist, 'analysis', 'index.js')).href);
  if (!isEngine(engine) || !isMeter(meter)) {
    throw new Error(`${dist} is not the engine this was written for.`);
  }
  const compiled = new Map<string, Promise<WebAssembly.Module>>();
  const compile = (source: string | URL, device: { id: string }): Promise<WebAssembly.Module> => {
    const module = compiled.get(device.id) ?? WebAssembly.compile(readFileSync(new URL(source)));
    compiled.set(device.id, module);
    return module;
  };
  const made = new Map<string, Stereo>();
  const render = async (args: Readonly<Record<string, unknown>>, level: Record<string, number>): Promise<Stereo> => {
    const seconds = number(args.durationSec, 8);
    const crossfade = args.loop === true ? number(args.loopCrossfadeSec, Math.min(2, seconds / 4)) : 0;
    const { channels } = await engine.renderPatch(
      { id: 'sound', name: String(args.name), category: 'made', description: '', instrument: args.instrument, effects: args.effects ?? [] },
      {
        sampleRate: RATE,
        compile,
        sliceMs: 0,
        durationSec: seconds,
        skipSec: number(args.skipSec, 0) || undefined,
        loopCrossfadeSec: crossfade || undefined,
        fadeOutSec: crossfade > 0 ? 0 : number(args.fadeOutSec, 0.05),
        phrase: { notes: args.notes },
        ...level,
      },
    );
    const left = channels[0] ?? new Float32Array();
    return [left, channels[1] ?? left];
  };
  return {
    devices: new Map(engine.STOCK_WASM_DEVICES.map((device) => [device.id, device])),
    async sound(args) {
      const { peakDb: _peak, ...rest } = args;
      const key = JSON.stringify(rest);
      const sound = made.get(key) ?? (await render(rest, { normalizePeakDb: PEAK_DB }));
      made.set(key, sound);
      const at = 10 ** ((number(args.peakDb, PEAK_DB) - PEAK_DB) / 20);
      return at === 1 ? sound : [sound[0].map((value) => value * at), sound[1].map((value) => value * at)];
    },
    raw: (args) => render(args, {}),
    measure: (sound) => meter.measure(sound, RATE),
  };
}

/** A command of a recipe, as the page reads it. */
interface Step {
  call: string;
  args: Record<string, unknown>;
  as: string | null;
}

/** The level of a stroke's automation at a share of its length. */
function automated(points: readonly (readonly [number, number])[], at: number): number {
  const after = points.findIndex(([place]) => place >= at);
  if (after === -1) {
    return points.at(-1)?.[1] ?? 1;
  }
  const [to, high] = points[after] ?? [0, 1];
  const [from, low] = points[Math.max(0, after - 1)] ?? [0, 1];
  return to === from ? high : low + ((high - low) * (at - from)) / (to - from);
}

const isPoints = (value: unknown): value is [number, number][] => Array.isArray(value) && value.every((point) => Array.isArray(point) && point.length === 2);

/**
 * Renders a recipe: its sounds, laid down as its strokes say, each as loud as its row leaves it but
 * without what else the row does: a duller top, a side, and a room.
 *
 * @param live The engine.
 * @param steps The recipe.
 * @param only The layer to render alone, or `null` for all.
 * @returns The sound, from second 0 to the end of the last stroke.
 */
export async function mixed(live: LiveMix, steps: readonly Step[], only: string | null = null): Promise<Stereo> {
  const layers = new Map<string, { sound: Stereo; seconds: number }>();
  for (const step of steps) {
    if (step.call === 'create_sound') {
      layers.set(`$${step.as ?? ''}`, { sound: await live.sound(step.args), seconds: number(step.args.durationSec, 8) });
    }
  }
  const strokes = steps.flatMap((step): Record<string, unknown>[] => (step.call === 'add_strokes' && Array.isArray(step.args.strokes) ? step.args.strokes.filter(isRecord) : []));
  const lengthOf = (stroke: Record<string, unknown>): number => number(stroke.durationSec, layers.get(String(stroke.soundId))?.seconds ?? 0);
  const frames = Math.ceil(Math.max(0, ...strokes.map((stroke) => number(stroke.startSec, 0) + lengthOf(stroke))) * RATE);
  const out: Stereo = [new Float32Array(frames), new Float32Array(frames)];
  for (const stroke of strokes) {
    const layer = layers.get(String(stroke.soundId));
    if (layer === undefined || (only !== null && stroke.soundId !== `$${only}`)) {
      continue;
    }
    const from = Math.round(number(stroke.startSec, 0) * RATE);
    const length = Math.round(lengthOf(stroke) * RATE);
    const rows = number(stroke.rows, 2);
    // As the field plays it: 6 dB for each doubling of the brush, and 12 dB less at the back than in front.
    const back = Math.min(22, Math.max(0, number(stroke.row, 0) + rows / 2 - 1));
    const gain = 10 ** ((number(stroke.gainDb, 0) + 6 * Math.log2(rows / 2) - (back * 12) / 22) / 20);
    const rise = Math.round(number(stroke.fadeInSec, 0) * RATE);
    const fall = Math.round(number(stroke.fadeOutSec, 0) * RATE);
    const phase = Math.round(number(stroke.phaseSec, 0) * RATE);
    const points = isPoints(stroke.automation) ? stroke.automation : null;
    for (const side of [0, 1] as const) {
      const source = layer.sound[side];
      const into = out[side];
      for (let index = 0; index < length && from + index < frames; index += 1) {
        const place = (index + phase) % source.length;
        let level = gain;
        if (index < rise) {
          level *= index / rise;
        }
        if (length - index < fall) {
          level *= (length - index) / fall;
        }
        if (points !== null) {
          level *= automated(points, index / length);
        }
        into[from + index] = (into[from + index] ?? 0) + (source[stroke.reversed === true ? source.length - 1 - place : place] ?? 0) * level;
      }
    }
  }
  return out;
}
