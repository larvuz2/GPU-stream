/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The mapping: one small object that says which part of the sound moves something, and how far.
 *
 * ```js
 * { from: 'drums.level', low: 0.4, high: 0.9, attack: 0.02, release: 0.18, curve: 'smooth', to: [1, 1.3] }
 * ```
 *
 * The same object is read here, by the machine's command, and by the Score Room, and the value at a
 * second depends on that second alone: frame 300 is the same played, sought, or rendered first.
 * The steps, in order, for a moment `t`:
 *
 * 1. **The source**, `x(t)`.
 *    - A channel (`level`, `bass`, `drums.rms`): read on a straight line between control frames.
 *    - An event (`kick`, `drums.snare`): every hit `h` of strength `s` at or before `t` counts as
 *      `s * d / attack` for its first `attack` seconds (`d = t - h`) and `s * exp(-(d - attack) / release)`
 *      from there; `x` is the largest of them, so a soft hit never cuts a loud one short. The two
 *      default to 0 and 0.25, and step 3 is left out.
 *    - A cue, by its name: a moment the film is built on. `over` is a length in seconds, 4 where left
 *      out; steps 1 and 2 alone apply to the first three, whose `release` counts for nothing.
 *      - `until:name`, the way there: `1 - (c - t) / over`, `c` being the next cue of that name after
 *        `t`. It climbs to 1 at the cue and is 0 from it on, until the next of that name nears.
 *      - `since:name`, the way on: `(t - c) / over`, `c` being the last at or before `t`; 0 before
 *        the first, and 1 once `over` has passed.
 *      - `cue:name`, a switch: 0 before the first of that name and 1 from it on, or
 *        `1 - exp(-d / attack)`.
 *      - `hit:name`, a strike: an event of strength 1 at every cue of that name.
 *    - `beat` and `bar`: how far into the beat or the bar, `frac(b / every + phase)`, `b` being the
 *      beat number and a bar `meter` beats. `lfo`: `0.5 + 0.5 sin(2 pi (b / every + phase))`, `every`
 *      being 4 beats where left out. In a piece with no pulse, `beat` and `bar` are 0 and `lfo`
 *      counts seconds in place of beats.
 *    - `time`: the seconds themselves.
 * 2. **The range**: `u = (x - low) / (high - low)`, held inside 0 to 1. `low` above `high` turns it over.
 * 3. **The lag**, where `attack` or `release` is given: `y = a y + (1 - a) u` at each control frame,
 *    `a = exp(-dt / tau)`, `tau` being `attack` where `u` is above `y` and `release` where it is not,
 *    from `y = u` at frame 0; read on a straight line between frames. Each mapping is run from the
 *    start once, and kept. 63 percent of a step is there after one `tau`, 90 after 2.3.
 * 4. **The curve**: `linear`; `smooth`, `u u (3 - 2 u)`; `ease-in`, `u^2`; `ease-out`, `1 - (1 - u)^2`;
 *    `pow:n`, `u^n`; `db`, `10^(3 (u - 1))` and 0 at 0, a straight line in decibels; `steps:n`, `n`
 *    levels from 0 to 1, `min(n - 1, floor(n u)) / (n - 1)`.
 * 5. **The output**: `to[0] + (to[1] - to[0]) c`, and by `blend` that value (`set`), or the base with
 *    it added (`add`) or multiplied by it (`multiply`).
 *
 * For a film drawn by the frame, hits, cues, and the starts of beats and bars are on the frames
 * nearest to them (`film.ts`).
 *
 * With sound heard as it comes (`ear.ts`) there is no track to run over, so the same lag steps from
 * one drawn frame to the next by the time between them; {@link Mapper} does either.
 * @module
 */
import { isNumber, isRecord, isString } from '../lib/narrow';
import { clamp01, countUntil, cuesNamed, readLinear, type Control, type Hit } from './control';

/** How a mapped value meets the value already there. */
export type Blend = 'set' | 'add' | 'multiply';

/** Which part of the sound moves something, and how far. */
export interface Mapping {
  /** The source: a channel or an event, `beat`, `bar`, `lfo`, `time`, or a cue as `until:name`, `since:name`, `cue:name`, or `hit:name`. */
  readonly from: string;
  /** Beats in a cycle of `beat` and `lfo`, bars in one of `bar`. */
  readonly every?: number;
  /** The seconds the way to or from a cue takes, for `until` and `since`. */
  readonly over?: number;
  /** How far into its cycle it starts, in cycles. */
  readonly phase?: number;
  /** The source's value read as 0; 0 where left out. */
  readonly low?: number;
  /** The source's value read as 1; 1 where left out. */
  readonly high?: number;
  /** The seconds it rises by. */
  readonly attack?: number;
  /** The seconds it falls by. */
  readonly release?: number;
  /** `linear`, `smooth`, `ease-in`, `ease-out`, `pow:n`, `db`, or `steps:n`. */
  readonly curve?: string;
  /** What 0 and 1 come out as; `[0, 1]` where left out. */
  readonly to?: readonly [number, number];
  readonly blend?: Blend;
}

/** What a mapping reads from: a decoded track, or a sound as it is heard. */
export interface Reader {
  /** The second of the control frame `index` is `index / rate`, or `null` where the sound is not known ahead. */
  readonly rate: number | null;
  /** How many control frames there are: `Infinity` for a pulse or cues alone, which have no end. */
  readonly count: number;
  /** Beats in a bar. */
  readonly meter: number;
  /** How long each picture is shown, in seconds, where hits and cues are on the frames of a film. */
  readonly frame?: number | undefined;
  /** A channel's value at a second, or `null` where there is no such channel. */
  channel(address: string, second: number): number | null;
  /** An event's hits, or those of a cue as `hit:name`, or `null` where there is no such event. */
  hits(address: string): readonly Hit[] | null;
  /** The beat number at a second, or `null` without a pulse. */
  beat(second: number): number | null;
  /** The cues of a name in order, as hits, or `null` where there is none. */
  cues(name: string): readonly Hit[] | null;
}

/** What is added to or taken from a number that is rounded, so that its last bits do not decide. */
export const HAIR = 1e-6;
/** How long an event rings where its mapping does not say, in seconds. */
export const EVENT_RELEASE = 0.25;
/** The beats in a cycle of `lfo` where its mapping does not say. */
const LFO_BEATS = 4;
/** The seconds the way to or from a cue takes where its mapping does not say. */
const CUE_SEC = 4;

/** The curves that take no number. */
const CURVES: Readonly<Record<string, (u: number) => number>> = {
  linear: (u) => u,
  smooth: (u) => u * u * (3 - 2 * u),
  'ease-in': (u) => u * u,
  'ease-out': (u) => 1 - (1 - u) * (1 - u),
  db: (u) => (u <= 0 ? 0 : 10 ** (3 * (u - 1))),
};

/**
 * Finds a curve by its name.
 *
 * @param name The name, with its number after a colon where it takes one.
 * @returns The curve over 0 to 1.
 * @throws {Error} Where there is none of that name.
 */
export function curveOf(name: string): (u: number) => number {
  const [kind = '', given] = name.split(':');
  const plain = CURVES[kind];
  const amount = Number(given);
  if (plain !== undefined && given === undefined) {
    return plain;
  }
  if (kind === 'pow' && amount > 0) {
    return (u) => u ** amount;
  }
  if (kind === 'steps' && amount >= 2) {
    const steps = Math.floor(amount);
    return (u) => Math.min(steps - 1, Math.floor(u * steps)) / (steps - 1);
  }
  throw new Error(`There is no curve ${name}: it is ${Object.keys(CURVES).join(', ')}, pow:2, or steps:4.`);
}

/**
 * Checks that a value is a mapping.
 *
 * @param value What was given: a mapping, or a source's name alone.
 * @returns The mapping.
 * @throws {Error} Saying which field is wrong.
 */
export function readMapping(value: unknown): Mapping {
  const given = isString(value) ? { from: value } : value;
  if (!isRecord(given) || !isString(given.from) || given.from === '') {
    throw new Error('A mapping has no from: name a channel, an event, beat, bar, lfo, time, or a cue as until:<name>, since:<name>, cue:<name>, or hit:<name>.');
  }
  const numbers: Partial<Record<'every' | 'over' | 'phase' | 'low' | 'high' | 'attack' | 'release', number>> = {};
  for (const key of ['every', 'over', 'phase', 'low', 'high', 'attack', 'release'] as const) {
    const field = given[key];
    if (field === undefined || field === null) {
      continue;
    }
    if (!isNumber(field) || ((key === 'every' || key === 'over') && field <= 0) || ((key === 'attack' || key === 'release') && field < 0)) {
      throw new Error(`The mapping of ${given.from} has a ${key} that is not a number it can use.`);
    }
    numbers[key] = field;
  }
  const curve = given.curve ?? undefined;
  if (curve !== undefined && !isString(curve)) {
    throw new Error(`The mapping of ${given.from} has a curve that is not a name.`);
  }
  if (curve !== undefined) {
    curveOf(curve);
  }
  const to: readonly unknown[] | undefined = Array.isArray(given.to) ? given.to : undefined;
  const least = to?.[0];
  const most = to?.[1];
  if (given.to !== undefined && (to?.length !== 2 || !isNumber(least) || !isNumber(most))) {
    throw new Error(`The mapping of ${given.from} has a to that is not two numbers.`);
  }
  const blend = given.blend ?? undefined;
  if (blend !== undefined && blend !== 'set' && blend !== 'add' && blend !== 'multiply') {
    throw new Error(`The mapping of ${given.from} has a blend that is not set, add, or multiply.`);
  }
  return {
    from: given.from,
    ...numbers,
    ...(curve === undefined ? {} : { curve }),
    ...(isNumber(least) && isNumber(most) ? { to: [least, most] as const } : {}),
    ...(blend === undefined ? {} : { blend }),
  };
}

/**
 * The fraction of a number above its floor, which is not below 0 for a number that is.
 *
 * @param value The number.
 * @returns From 0 up to 1.
 */
function fraction(value: number): number {
  return value - Math.floor(value);
}

/**
 * The height of an event's envelope.
 *
 * @param hits The hits, in order.
 * @param second The moment.
 * @param attack The seconds each rises by.
 * @param release The seconds each falls by.
 * @returns The largest of what the hits leave.
 */
export function ring(hits: readonly Hit[], second: number, attack: number, release: number): number {
  let most = 0;
  for (let index = countUntil(hits.length, (at) => hits[at]?.[0] ?? 0, second) - 1; index >= 0; index -= 1) {
    const [at, strength] = hits[index] ?? [0, 0];
    const since = second - at;
    const left = release > 0 ? Math.exp(-Math.max(0, since - attack) / release) : Number(since <= attack);
    // No hit is stronger than 1, so once that leaves less than what was found, no earlier one counts.
    if (left <= most || left < 1e-5) {
      break;
    }
    most = Math.max(most, strength * (since < attack ? since / attack : left));
  }
  return most;
}

/**
 * Reads where a cue's name stands in a source: `until:drop` is `until` and `drop`.
 *
 * @param from The source.
 * @returns How the cue is read, and its name; `null` for a source that is no cue, and for `hit:name`,
 *   which is an event.
 */
export function cueOf(from: string): { readonly way: 'until' | 'since' | 'cue'; readonly name: string } | null {
  const [way, ...rest] = from.split(':');
  return rest.length > 0 && (way === 'until' || way === 'since' || way === 'cue') ? { way, name: rest.join(':') } : null;
}

/**
 * Reads how far the way to a cue, or on from it, is gone.
 *
 * @param cues The cues of one name, in order.
 * @param way Which way is read.
 * @param mapping The mapping.
 * @param second The moment.
 * @param frame How long a frame of a film is, in seconds; 0 where there are none.
 * @returns From 0 to 1. Of a way on that is no longer than a frame, no frame shows the middle: it is a step.
 */
function cueAt(cues: readonly Hit[], way: 'until' | 'since' | 'cue', { attack = 0, over = CUE_SEC }: Mapping, second: number, frame = 0): number {
  const passed = countUntil(cues.length, (index) => cues[index]?.[0] ?? 0, second);
  if (way === 'until') {
    const next = cues[passed]?.[0];
    return next === undefined ? 0 : clamp01(1 - (next - second) / over);
  }
  const at = passed === 0 ? undefined : cues[way === 'cue' ? 0 : passed - 1]?.[0];
  if (at === undefined) {
    return 0;
  }
  return way === 'since' ? (over <= frame + HAIR ? 1 : clamp01((second - at) / over)) : attack > 0 ? 1 - Math.exp(-(second - at) / attack) : 1;
}

/**
 * Puts how far a mapping is driven on its output: step 5.
 *
 * @param mapping The mapping.
 * @param shaped How far, from 0 to 1, after its curve.
 * @param base The value already there, which `add` and `multiply` start from.
 * @returns The value.
 */
export function meet({ to: [least, most] = [0, 1], blend }: Mapping, shaped: number, base: number): number {
  const out = least + (most - least) * shaped;
  return blend === 'add' ? base + out : blend === 'multiply' ? base * out : out;
}

/**
 * Reads what counts up, such as beats, so that in a film it comes to a whole number on a frame.
 *
 * @param count Reads the count at a second.
 * @param second The moment.
 * @param frame How long a frame is, in seconds; 0 where there are none.
 * @returns The whole number reached from half a frame before the moment to half a frame after, which
 *   itself belongs to the next frame; or the count at the moment, where none is.
 */
export function countOn(count: (second: number) => number, second: number, frame = 0): number {
  const next = Math.floor(count(second + frame / 2) - HAIR);
  return frame > 0 && next > Math.floor(count(second - frame / 2) - HAIR) ? next : count(second);
}

/**
 * Reads a mapping's source, and whether a lag still applies to it.
 *
 * @param reader The sound.
 * @param mapping The mapping.
 * @param second The moment.
 * @returns The value and whether it already has its own rise and fall; `null` where the sound has no
 *   such source.
 */
function sourceAt(reader: Reader, mapping: Mapping, second: number): { readonly value: number; readonly shaped: boolean } | null {
  const { from, every, phase = 0 } = mapping;
  const plain = (value: number): { value: number; shaped: boolean } => ({ value, shaped: false });
  const cue = cueOf(from);
  if (cue !== null) {
    const cues = reader.cues(cue.name);
    return cues === null ? null : { value: cueAt(cues, cue.way, mapping, second, reader.frame), shaped: true };
  }
  switch (from) {
    case 'time':
      return plain(second);
    case 'beat':
    case 'bar': {
      const cycle = (every ?? 1) * (from === 'bar' ? reader.meter : 1);
      return plain(reader.beat(second) === null ? 0 : fraction(countOn((at) => (reader.beat(at) ?? 0) / cycle + phase, second, reader.frame)));
    }
    case 'lfo':
      return plain(0.5 + 0.5 * Math.sin(2 * Math.PI * ((reader.beat(second) ?? second) / (every ?? LFO_BEATS) + phase)));
    default: {
      const channel = reader.channel(from, second);
      if (channel !== null) {
        return plain(channel);
      }
      const hits = reader.hits(from);
      return hits === null ? null : { value: ring(hits, second, mapping.attack ?? 0, mapping.release ?? EVENT_RELEASE), shaped: true };
    }
  }
}

/**
 * How much of the last value stays after a step of the lag.
 *
 * @param gap The step, in seconds.
 * @param tau The time constant, in seconds.
 * @returns `exp(-gap / tau)`, and 0 for no time constant.
 */
export function stay(gap: number, tau: number): number {
  return tau > 0 ? Math.exp(-gap / tau) : 0;
}

/** Where a mapping's lag stands while the sound is heard as it comes. */
interface Running {
  second: number;
  value: number;
}

/** Evaluates mappings of one sound, keeping what each needs between moments. */
export class Mapper {
  readonly #reader: Reader;
  readonly #lagged = new Map<string, number[]>();
  readonly #running = new Map<string, Running>();
  readonly #curves = new Map<string, (u: number) => number>();

  /**
   * Makes a mapper.
   *
   * @param reader The sound.
   */
  constructor(reader: Reader) {
    this.#reader = reader;
  }

  /**
   * Whether the sound has what a mapping reads.
   *
   * @param mapping The mapping.
   * @returns Whether its source is there; without it, the mapping reads 0.
   */
  knows(mapping: Mapping): boolean {
    return sourceAt(this.#reader, mapping, 0) !== null;
  }

  /**
   * Evaluates a mapping.
   *
   * @param mapping The mapping.
   * @param second The moment.
   * @param base The value already there, which `add` and `multiply` start from.
   * @returns The value.
   */
  value(mapping: Mapping, second: number, base = 0): number {
    return meet(mapping, this.shape(mapping, second), base);
  }

  /**
   * How far a mapping is driven, with its curve: steps 1 to 4.
   *
   * @param mapping The mapping.
   * @param second The moment.
   * @returns From 0 to 1.
   */
  shape(mapping: Mapping, second: number): number {
    const name = mapping.curve ?? 'linear';
    const curve = this.#curves.get(name) ?? curveOf(name);
    this.#curves.set(name, curve);
    return curve(this.#drive(mapping, second));
  }

  /**
   * How far a mapping is driven, before its curve: steps 1 to 3.
   *
   * @param mapping The mapping.
   * @param second The moment.
   * @returns From 0 to 1.
   */
  #drive(mapping: Mapping, second: number): number {
    const lags = (mapping.attack ?? 0) > 0 || (mapping.release ?? 0) > 0;
    if (!lags || sourceAt(this.#reader, mapping, second)?.shaped === true) {
      return this.#ranged(mapping, second);
    }
    const key = `${mapping.from}|${mapping.every ?? ''}|${mapping.phase ?? ''}|${mapping.low ?? ''}|${mapping.high ?? ''}|${mapping.attack ?? ''}|${mapping.release ?? ''}`;
    const { rate } = this.#reader;
    return rate === null ? this.#step(key, mapping, second) : readLinear(this.#run(key, mapping, rate, second * rate), second * rate);
  }

  /**
   * Reads the source on the mapping's range.
   *
   * @param mapping The mapping.
   * @param second The moment.
   * @returns From 0 to 1.
   */
  #ranged(mapping: Mapping, second: number): number {
    const { low = 0, high = 1 } = mapping;
    const value = sourceAt(this.#reader, mapping, second)?.value ?? 0;
    return high === low ? Number(value >= high) : clamp01((value - low) / (high - low));
  }

  /**
   * Runs the lag from the start of the track, each frame once, as far as it is asked for: a scene with
   * a pulse alone has no end.
   *
   * @param key What the run depends on.
   * @param mapping The mapping.
   * @param rate Control frames a second.
   * @param position How far, in control frames.
   * @returns The lagged value at each control frame, past the position or to the end.
   */
  #run(key: string, mapping: Mapping, rate: number, position: number): readonly number[] {
    const values = this.#lagged.get(key) ?? [];
    this.#lagged.set(key, values);
    const rise = stay(1 / rate, mapping.attack ?? 0);
    const fall = stay(1 / rate, mapping.release ?? 0);
    let value = values.at(-1) ?? this.#ranged(mapping, 0);
    while (values.length < Math.min(this.#reader.count, position + 2)) {
      const wanted = this.#ranged(mapping, values.length / rate);
      const left = wanted > value ? rise : fall;
      value = left * value + (1 - left) * wanted;
      values.push(value);
    }
    return values;
  }

  /**
   * Steps the lag from the last moment asked about to this one. A moment before it, or over a second
   * after it, starts the lag again from where the source stands.
   *
   * @param key What the lag depends on.
   * @param mapping The mapping.
   * @param second The moment.
   * @returns The lagged value.
   */
  #step(key: string, mapping: Mapping, second: number): number {
    const wanted = this.#ranged(mapping, second);
    const last = this.#running.get(key);
    const gap = second - (last?.second ?? -Infinity);
    if (last === undefined || gap < 0 || gap > 1) {
      this.#running.set(key, { second, value: wanted });
      return wanted;
    }
    const left = gap === 0 ? 1 : stay(gap, (wanted > last.value ? mapping.attack : mapping.release) ?? 0);
    last.value = left * last.value + (1 - left) * wanted;
    last.second = second;
    return last.value;
  }
}

/**
 * Reads a decoded track as a mapping's sound.
 *
 * @param control The track.
 * @returns The reader.
 */
export function readerOf(control: Control): Reader {
  const { track } = control;
  return {
    rate: track.rate,
    count: track.seconds > 0 ? Math.floor(track.seconds * track.rate) + 1 : Infinity,
    meter: track.tempo?.meter ?? 4,
    channel: (address, second) => (control.frames(address) === null ? null : control.at(address, second)),
    hits: (address) => (address.startsWith('hit:') ? cuesNamed(track.cues, address.slice(4)) : control.hits(address)),
    beat: (second) => control.beat(second),
    cues: (name) => cuesNamed(track.cues, name),
  };
}

/** The mapper of each track {@link evaluate} was asked about. */
const mappers = new WeakMap<Control, Mapper>();

/**
 * Evaluates a mapping on a track.
 *
 * @param control The track.
 * @param mapping The mapping.
 * @param second The moment.
 * @param base The value already there.
 * @returns The value, the same whatever was asked before.
 */
export function evaluate(control: Control, mapping: Mapping, second: number, base = 0): number {
  const mapper = mappers.get(control) ?? new Mapper(readerOf(control));
  mappers.set(control, mapper);
  return mapper.value(mapping, second, base);
}
