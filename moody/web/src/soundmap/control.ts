/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The control track: a piece of sound as numbers over time, in one JSON format (`moody.control/1`)
 * that every picture reads.
 *
 * A track holds **channels** (a value for each control frame: `level`, `bass`, `bright`), **events**
 * (a second and a strength: `kick`, `onset`), a **tempo** with its **beats**, **cues** by name, and
 * the same channels and events again for each **stem**. Control frame `i` is at `i / rate` seconds,
 * always worked out from that division, so nothing drifts however long the piece.
 *
 * A channel's values are kept as base64 of little-endian `uint16`, where code `q` stands for
 * `min + q / 65535 * (max - min)`, and a value is coded as `floor((v - min) / (max - min) * 65535 + 0.5)`
 * after clamping. The spectrum is base64 of `uint8` on 0 to 1, all the bands of frame 0 first.
 *
 * {@link readControl} checks what came from outside, {@link openControl} decodes a track once, and
 * the {@link Control} it answers reads any channel at any second: between two frames the value is
 * interpolated on a straight line, before the first and after the last it is held, and
 * {@link Control.peak} answers the largest value since the picture's last frame, so a short hit
 * between two pictures is not lost.
 *
 * Channels are on 0 to 1. `level`, `peak`, and the bands are decibels: 0 is -60 dBFS or quieter and
 * 1 is 0 dBFS. {@link rmsOfLevel} gives the amplitude back, and a {@link Control} answers it as the
 * channel `rms`.
 * @module
 */
import { isNumber, isRecord, isString } from '../lib/narrow';

/** The name a track carries in `format`. */
export const CONTROL_FORMAT = 'moody.control/1';

/** The control frames a second where nothing else is asked for. */
export const CONTROL_RATE = 60;

/** How far below full scale the decibel channels reach: this is their 0. */
export const FLOOR_DB = 60;

/** The channels of a mix, in the order a track writes them. */
export const CHANNEL_NAMES = ['level', 'peak', 'sub', 'bass', 'low', 'mid', 'high', 'air', 'bright', 'noise', 'width', 'flux'] as const;

/** A channel every analyzed mix has. */
export type ChannelName = (typeof CHANNEL_NAMES)[number];

/** The kinds of event the analyzer finds. */
export const EVENT_NAMES = ['onset', 'kick', 'snare', 'hat'] as const;

/** A kind of event the analyzer finds. */
export type EventName = (typeof EVENT_NAMES)[number];

/** One event: the second it happens at, and how strong it is from 0 to 1. */
export type Hit = readonly [second: number, strength: number];

/** One channel's values, coded. */
export interface Channel {
  /** Base64 of one little-endian `uint16` a control frame. */
  readonly data: string;
  /** What code 0 stands for. */
  readonly min: number;
  /** What code 65535 stands for. */
  readonly max: number;
}

/** A steady pulse: beat number `b` is at `offset + b * 60 / bpm` seconds. */
export interface Tempo {
  readonly bpm: number;
  /** The second beat 0 is at, which starts a bar. */
  readonly offset: number;
  /** Beats in a bar. */
  readonly meter: number;
  /** How sure the pulse is, 0 to 1. */
  readonly confidence: number;
}

/** A named moment. */
export interface Cue {
  readonly at: number;
  readonly name: string;
}

/** The spectrum over time, on bands of equal ratio. */
export interface Spectrum {
  /** Bands in a frame. */
  readonly bands: number;
  /** The lowest band's lower edge, in hertz. */
  readonly low: number;
  /** The highest band's upper edge, in hertz. */
  readonly high: number;
  /** Base64 of one byte a band, a frame's bands together. */
  readonly data: string;
}

/** What is known of one sound: a stem, or the mix itself. */
export interface StemTrack {
  readonly channels: Readonly<Record<string, Channel>>;
  readonly events: Readonly<Record<string, readonly Hit[]>>;
}

/** A control track as it is written to a file. */
export interface ControlTrack extends StemTrack {
  readonly format: typeof CONTROL_FORMAT;
  readonly title: string;
  readonly seconds: number;
  /** Control frames a second. */
  readonly rate: number;
  readonly tempo: Tempo | null;
  /** The seconds the beats are at. */
  readonly beats: readonly number[];
  readonly spectrum?: Spectrum;
  readonly cues: readonly Cue[];
  readonly stems?: Readonly<Record<string, StemTrack>>;
}

/**
 * Maps an amplitude to the decibel scale of the channels.
 *
 * @param amplitude The amplitude, 1 at full scale.
 * @returns 0 at -60 dBFS and below, 1 at full scale and above.
 */
export function levelOfRms(amplitude: number): number {
  return amplitude <= 0 ? 0 : clamp01((20 * Math.log10(amplitude) + FLOOR_DB) / FLOOR_DB);
}

/**
 * Maps a value of a decibel channel back to an amplitude.
 *
 * @param level The channel's value.
 * @returns The amplitude, and 0 where the channel reads 0.
 */
export function rmsOfLevel(level: number): number {
  return level <= 0 ? 0 : 10 ** ((level * FLOOR_DB - FLOOR_DB) / 20);
}

/**
 * Holds a number inside 0 to 1.
 *
 * @param value The number.
 * @returns The nearest number of the range.
 */
export function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

/**
 * Writes bytes as base64.
 *
 * @param bytes The bytes.
 * @returns The text.
 */
export function toBase64(bytes: Uint8Array): string {
  let text = '';
  for (let at = 0; at < bytes.length; at += 0x8000) {
    text += String.fromCharCode(...bytes.subarray(at, at + 0x8000));
  }
  return btoa(text);
}

/**
 * Reads base64 into bytes.
 *
 * @param text The text.
 * @returns The bytes.
 * @throws {Error} Where it is not base64.
 */
export function fromBase64(text: string): Uint8Array<ArrayBuffer> {
  const raw = atob(text);
  const bytes = new Uint8Array(raw.length);
  for (let at = 0; at < raw.length; at += 1) {
    bytes[at] = raw.charCodeAt(at);
  }
  return bytes;
}

/**
 * Codes a channel.
 *
 * @param values One value a control frame.
 * @param min What the lowest code stands for.
 * @param max What the highest stands for.
 * @returns The channel as a track holds it.
 */
export function encodeChannel(values: ArrayLike<number>, min = 0, max = 1): Channel {
  const bytes = new Uint8Array(values.length * 2);
  const view = new DataView(bytes.buffer);
  for (let index = 0; index < values.length; index += 1) {
    const share = clamp01(((values[index] ?? 0) - min) / (max - min));
    view.setUint16(index * 2, Math.floor(share * 65535 + 0.5), true);
  }
  return { data: toBase64(bytes), min, max };
}

/**
 * Decodes a channel.
 *
 * @param channel The channel as a track holds it.
 * @returns One value a control frame.
 */
export function decodeChannel(channel: Channel): Float32Array<ArrayBuffer> {
  const bytes = fromBase64(channel.data);
  const view = new DataView(bytes.buffer);
  const values = new Float32Array(Math.floor(bytes.length / 2));
  for (let index = 0; index < values.length; index += 1) {
    values[index] = channel.min + (view.getUint16(index * 2, true) / 65535) * (channel.max - channel.min);
  }
  return values;
}

/**
 * Reads a field that must be a finite number within a range.
 *
 * @param from The object.
 * @param key The field.
 * @param least The smallest it may be.
 * @returns The number.
 * @throws {Error} Naming the field.
 */
function number(from: Record<string, unknown>, key: string, least = -Infinity): number {
  const value = from[key];
  if (!isNumber(value) || value < least) {
    throw new Error(`The control track's ${key} is not a number${least === -Infinity ? '' : ` of ${least} or more`}.`);
  }
  return value;
}

/**
 * Reads what a track says of one sound.
 *
 * @param value The stem, or the track itself.
 * @param where Its name, for the message.
 * @returns Its channels and events.
 * @throws {Error} Naming what is not of that shape.
 */
function readSound(value: Record<string, unknown>, where: string): StemTrack {
  const channels: Record<string, Channel> = {};
  for (const [name, channel] of Object.entries(isRecord(value.channels) ? value.channels : {})) {
    if (!isRecord(channel) || !isString(channel.data)) {
      throw new Error(`The channel ${where}${name} holds no data.`);
    }
    channels[name] = {
      data: channel.data,
      min: isNumber(channel.min) ? channel.min : 0,
      max: isNumber(channel.max) ? channel.max : 1,
    };
  }
  const events: Record<string, readonly Hit[]> = {};
  for (const [name, hits] of Object.entries(isRecord(value.events) ? value.events : {})) {
    if (!Array.isArray(hits)) {
      throw new Error(`The events ${where}${name} are not a list.`);
    }
    events[name] = hits
      .map((hit: unknown): Hit => {
        const pair: readonly unknown[] = Array.isArray(hit) ? hit : [];
        const second = pair[0];
        const strength = pair[1];
        if (!isNumber(second)) {
          throw new Error(`An event of ${where}${name} is not [second, strength].`);
        }
        return [second, isNumber(strength) ? strength : 1];
      })
      .sort((one, other) => one[0] - other[0]);
  }
  return { channels, events };
}

/**
 * Checks that a value is a control track.
 *
 * What a track may leave out reads as nothing: no tempo, no beats, no cues, no events.
 *
 * @param value What was parsed.
 * @returns The track.
 * @throws {Error} Saying what is wrong with it.
 */
export function readControl(value: unknown): ControlTrack {
  if (!isRecord(value) || value.format !== CONTROL_FORMAT) {
    throw new Error(`This is not a control track: its format is not ${CONTROL_FORMAT}.`);
  }
  const sound = readSound(value, '');
  const tempo = isRecord(value.tempo)
    ? {
        bpm: number(value.tempo, 'bpm', 1),
        offset: isNumber(value.tempo.offset) ? value.tempo.offset : 0,
        meter: isNumber(value.tempo.meter) && value.tempo.meter >= 1 ? value.tempo.meter : 4,
        confidence: isNumber(value.tempo.confidence) ? value.tempo.confidence : 1,
      }
    : null;
  const cues = (Array.isArray(value.cues) ? value.cues : []).map((cue: unknown): Cue => {
    if (!isRecord(cue) || !isNumber(cue.at) || !isString(cue.name)) {
      throw new Error('A cue of the control track has no at and name.');
    }
    return { at: cue.at, name: cue.name };
  });
  const stems: Record<string, StemTrack> = {};
  for (const [name, stem] of Object.entries(isRecord(value.stems) ? value.stems : {})) {
    if (!isRecord(stem)) {
      throw new Error(`The stem ${name} holds nothing.`);
    }
    stems[name] = readSound(stem, `${name}.`);
  }
  const spectrum = isRecord(value.spectrum) && isString(value.spectrum.data)
    ? {
        bands: number(value.spectrum, 'bands', 1),
        low: number(value.spectrum, 'low', 0),
        high: number(value.spectrum, 'high', 0),
        data: value.spectrum.data,
      }
    : undefined;
  return {
    format: CONTROL_FORMAT,
    title: isString(value.title) ? value.title : '',
    seconds: number(value, 'seconds', 0),
    rate: number(value, 'rate', 1),
    tempo,
    beats: (Array.isArray(value.beats) ? value.beats : []).filter(isNumber),
    channels: sound.channels,
    events: sound.events,
    cues: [...cues].sort((one, other) => one.at - other.at),
    ...(spectrum === undefined ? {} : { spectrum }),
    ...(Object.keys(stems).length === 0 ? {} : { stems }),
  };
}

/**
 * Finds how many items of a sorted list are at or before a moment.
 *
 * @param count How many items there are.
 * @param second Reads an item's second.
 * @param at The moment.
 * @returns The count, which is also the index of the first item after it.
 */
export function countUntil(count: number, second: (index: number) => number, at: number): number {
  let from = 0;
  let to = count;
  while (from < to) {
    const middle = (from + to) >> 1;
    if (second(middle) <= at) {
      from = middle + 1;
    } else {
      to = middle;
    }
  }
  return from;
}

/** The cues of each list by their names, as hits of full strength. */
const cueHits = new WeakMap<readonly Cue[], Map<string, readonly Hit[]>>();

/**
 * Finds the cues of a name.
 *
 * @param cues Every cue, a list that is replaced and never changed.
 * @param name The name.
 * @returns Them in order, as hits of strength 1, the same list each time; `null` where there is none.
 */
export function cuesNamed(cues: readonly Cue[], name: string): readonly Hit[] | null {
  const named = cueHits.get(cues) ?? new Map<string, readonly Hit[]>();
  cueHits.set(cues, named);
  const held = named.get(name) ?? cues.filter((cue) => cue.name === name).map((cue): Hit => [cue.at, 1]).sort((one, other) => one[0] - other[0]);
  named.set(name, held);
  return held.length > 0 ? held : null;
}

/**
 * Reads a run of control frames at any frame position.
 *
 * @param values One value a frame.
 * @param position The position, in frames.
 * @returns The value on the straight line between the two nearest frames, held past the ends.
 */
export function readLinear(values: ArrayLike<number>, position: number): number {
  const last = values.length - 1;
  if (last < 0) {
    return 0;
  }
  const held = Math.min(last, Math.max(0, position));
  const index = Math.floor(held);
  const here = values[index] ?? 0;
  const next = values[Math.min(last, index + 1)] ?? here;
  return here + (next - here) * (held - index);
}

/** The largest stem-or-mix name a channel's address splits into. */
interface Address {
  /** The stem, or `''` for the mix. */
  readonly stem: string;
  /** The channel or event. */
  readonly name: string;
}

/**
 * Splits `drums.level` into its stem and its channel.
 *
 * @param address The channel or event, with its stem before a dot where it has one.
 * @returns Both, with an empty stem for the mix.
 */
export function splitAddress(address: string): Address {
  const dot = address.lastIndexOf('.');
  return dot < 0 ? { stem: '', name: address } : { stem: address.slice(0, dot), name: address.slice(dot + 1) };
}

/** A control track decoded, read at any second in any order. */
export class Control {
  /** The track it was decoded from. */
  readonly track: ControlTrack;
  readonly #decoded = new Map<string, Float32Array<ArrayBuffer>>();
  readonly #spectrumBytes: Uint8Array<ArrayBuffer> | null;
  readonly #bent: readonly number[];

  /**
   * Opens a track. Each channel is decoded the first time it is read.
   *
   * @param track The track.
   */
  constructor(track: ControlTrack) {
    this.track = track;
    this.#spectrumBytes = track.spectrum === undefined ? null : fromBase64(track.spectrum.data);
    this.#bent = bentBeats(track.tempo, track.beats);
  }

  /** The names of every channel, `drums.level` for a stem's. */
  get channels(): string[] {
    const own = Object.keys(this.track.channels);
    return [...own, ...Object.entries(this.track.stems ?? {}).flatMap(([stem, sound]) => Object.keys(sound.channels).map((name) => `${stem}.${name}`))];
  }

  /**
   * A channel's decoded frames.
   *
   * @param address The channel, `level` or `drums.level`, or its `rms`.
   * @returns One value a control frame, or `null` where the track has no such channel.
   */
  frames(address: string): Float32Array<ArrayBuffer> | null {
    const held = this.#decoded.get(address);
    if (held !== undefined) {
      return held;
    }
    const { stem, name } = splitAddress(address);
    const channels = stem === '' ? this.track.channels : this.track.stems?.[stem]?.channels;
    const own = channels?.[name];
    const level = own === undefined && name === 'rms' ? channels?.level : undefined;
    if (own === undefined && level === undefined) {
      return null;
    }
    const values = own === undefined ? Float32Array.from(decodeChannel(level ?? { data: '', min: 0, max: 1 }), rmsOfLevel) : decodeChannel(own);
    this.#decoded.set(address, values);
    return values;
  }

  /**
   * Whether the track has a channel or a kind of event.
   *
   * @param address Its name, with its stem.
   * @returns Whether it can be read.
   */
  has(address: string): boolean {
    return this.frames(address) !== null || this.hits(address) !== null;
  }

  /**
   * Reads a channel.
   *
   * @param address The channel.
   * @param second The moment.
   * @returns Its value, and 0 where the track has no such channel.
   */
  at(address: string, second: number): number {
    const values = this.frames(address);
    return values === null ? 0 : readLinear(values, second * this.track.rate);
  }

  /**
   * Reads the largest value of a channel since a moment, which is what a picture drawn less often
   * than the track's rate reads so that no hit falls between two of its frames.
   *
   * @param address The channel.
   * @param since The moment of the last reading, whose own frame does not count again.
   * @param second The moment.
   * @returns The largest of the value at the moment and the frames between the two.
   */
  peak(address: string, since: number, second: number): number {
    const values = this.frames(address);
    if (values === null) {
      return 0;
    }
    let largest = this.at(address, second);
    const last = Math.min(values.length - 1, Math.floor(second * this.track.rate));
    for (let index = Math.max(0, Math.floor(since * this.track.rate) + 1); index <= last; index += 1) {
      largest = Math.max(largest, values[index] ?? 0);
    }
    return largest;
  }

  /**
   * The events of one kind.
   *
   * @param address The kind, `kick` or `drums.kick`.
   * @returns The events in order, or `null` where the track has none of that name.
   */
  hits(address: string): readonly Hit[] | null {
    const { stem, name } = splitAddress(address);
    return (stem === '' ? this.track.events : this.track.stems?.[stem]?.events)?.[name] ?? null;
  }

  /**
   * The beat number at a moment: 0 at the tempo's offset, and below it before.
   *
   * @param second The moment.
   * @returns The beat, with its fraction, or `null` where the piece has no pulse ({@link beatAt}).
   */
  beat(second: number): number | null {
    return beatAt(this.track.tempo, this.#bent, second);
  }

  /**
   * The spectrum at a moment.
   *
   * @param second The moment.
   * @param into Where to write it, or a fresh array.
   * @returns One value a band from 0 to 1, low to high; empty where the track has none.
   */
  spectrum(second: number, into?: Float32Array): Float32Array {
    const bands = this.track.spectrum?.bands ?? 0;
    const out = into ?? new Float32Array(bands);
    const bytes = this.#spectrumBytes;
    if (bytes === null || bands === 0) {
      return out;
    }
    const last = Math.floor(bytes.length / bands) - 1;
    const position = Math.min(last, Math.max(0, second * this.track.rate));
    const index = Math.floor(position);
    const next = Math.min(last, index + 1);
    for (let band = 0; band < Math.min(bands, out.length); band += 1) {
      const here = bytes[index * bands + band] ?? 0;
      out[band] = (here + ((bytes[next * bands + band] ?? 0) - here) * (position - index)) / 255;
    }
    return out;
  }
}

/** How far a beat may lie from the steady grid, in seconds, before the beats themselves are read. */
const GRID_SLACK_SEC = 0.002;

/**
 * The beats to read a beat number from, where the tempo's own grid does not tell it.
 *
 * @param tempo The pulse.
 * @param beats The beats.
 * @returns The beats where one lies more than 2 ms from the grid (a piece that breathes), else none.
 */
export function bentBeats(tempo: Tempo | null, beats: readonly number[]): readonly number[] {
  if (tempo === null || beats.length < 2) {
    return [];
  }
  const gap = 60 / tempo.bpm;
  const off = (at: number): number => Math.abs(at - tempo.offset - Math.round((at - tempo.offset) / gap) * gap);
  const skipped = beats.some((at, index) => index > 0 && Math.abs(at - (beats[index - 1] ?? 0) - gap) > 2 * GRID_SLACK_SEC);
  return skipped || beats.some((at) => off(at) > GRID_SLACK_SEC) ? beats : [];
}

/**
 * The beat number at a moment.
 *
 * On a steady grid it is `(second - offset) * bpm / 60`. Where the beats bend ({@link bentBeats}) it
 * is read on a straight line between the two beats around the moment, carried on past the first and
 * the last at their own gaps, and the last beat at or before the offset is number 0.
 *
 * @param tempo The pulse.
 * @param bent The beats, or none on a steady grid.
 * @param second The moment.
 * @returns The beat, or `null` without a pulse.
 */
export function beatAt(tempo: Tempo | null, bent: readonly number[], second: number): number | null {
  if (tempo === null) {
    return null;
  }
  if (bent.length < 2) {
    return ((second - tempo.offset) * tempo.bpm) / 60;
  }
  const read = (index: number): number => bent[index] ?? 0;
  const zero = Math.max(0, countUntil(bent.length, read, tempo.offset + 1e-6) - 1);
  const index = Math.min(bent.length - 2, Math.max(0, countUntil(bent.length, read, second) - 1));
  return index - zero + (second - read(index)) / Math.max(1e-6, read(index + 1) - read(index));
}

/**
 * Decodes a control track for reading.
 *
 * @param value A track, or what was parsed from its file.
 * @returns The track, ready to be read.
 * @throws {Error} Where it is not a control track.
 */
export function openControl(value: unknown): Control {
  return new Control(readControl(value));
}
