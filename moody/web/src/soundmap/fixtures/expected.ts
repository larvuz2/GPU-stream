/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the analyzer reads from each recipe, as the numbers both languages are held to.
 *
 * `expected.json` holds one {@link Expected} a recipe, written by
 * `node --experimental-strip-types scripts/soundmap.ts --fixtures` when the definition changes.
 * @module
 */
import { analyze } from '../analyzer';
import { CHANNEL_NAMES, Control, type Hit, type Tempo } from '../control';
import { RECIPE_NAMES, render } from './recipe';

/** The numbers of one recipe. */
export interface Expected {
  readonly seconds: number;
  readonly rate: number;
  /** How many control frames there are. */
  readonly frames: number;
  readonly tempo: Tempo | null;
  readonly beats: readonly number[];
  readonly events: Readonly<Record<string, readonly Hit[]>>;
  /** The frames the values are of. */
  readonly at: readonly number[];
  /** Each channel's values at those frames. */
  readonly channels: Readonly<Record<string, readonly number[]>>;
  /** The spectrum at the first, the middle, and the last of those frames, a frame's 32 bands together. */
  readonly spectrum: readonly number[];
}

/** How many frames of each recipe are written down. */
const SAMPLED = 40;

/**
 * Rounds a number for the file.
 *
 * @param value The number.
 * @returns It, to five places.
 */
function short(value: number): number {
  return Math.round(value * 1e5) / 1e5;
}

/**
 * Reads what a recipe is expected to give.
 *
 * @param name The recipe.
 * @returns Its numbers.
 */
export function expectedOf(name: string): Expected {
  const { channels, sampleRate } = render(name);
  const track = analyze(channels, sampleRate, { title: name });
  const control = new Control(track);
  const frames = control.frames('level')?.length ?? 0;
  const at = Array.from({ length: SAMPLED }, (_, index) => Math.floor((index * (frames - 1)) / (SAMPLED - 1)));
  const shown = [at[0] ?? 0, at[SAMPLED / 2] ?? 0, at[SAMPLED - 1] ?? 0];
  return {
    seconds: track.seconds,
    rate: track.rate,
    frames,
    tempo: track.tempo === null ? null : { bpm: short(track.tempo.bpm), offset: short(track.tempo.offset), meter: track.tempo.meter, confidence: short(track.tempo.confidence) },
    beats: track.beats.map(short),
    events: Object.fromEntries(Object.entries(track.events).map(([kind, hits]) => [kind, hits.map(([second, strength]): Hit => [short(second), short(strength)])])),
    at,
    channels: Object.fromEntries(CHANNEL_NAMES.map((channel) => [channel, at.map((frame) => short(control.frames(channel)?.[frame] ?? 0))])),
    spectrum: shown.flatMap((frame) => Array.from(control.spectrum(frame / track.rate), short)),
  };
}

/**
 * Reads what every recipe is expected to give.
 *
 * @returns The numbers by the recipe's name.
 */
export function expectedOfAll(): Record<string, Expected> {
  return Object.fromEntries(RECIPE_NAMES.map((name) => [name, expectedOf(name)]));
}
