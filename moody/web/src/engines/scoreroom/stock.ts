/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the shelf has in stock, read from its files: the sounds of the library and of the bank, the
 * effect chains, the palettes, and what the program has of its own by purpose. The shelf loads it at
 * the first asking (`late.ts`).
 * @module
 */
import { arrayOf, isNumber, isRecord, isString } from '../../lib/narrow';
import type { Recording } from './bank';
import chainData from './chains.json';
import { field, readSounds, records, type Sound } from './sounds';
import bankData from './sounds/bank.json';
import beat from './sounds/beat.json';
import beds from './sounds/beds.json';
import color from './sounds/color.json';
import hits from './sounds/hits.json';
import library from './sounds/library.json';
import motion from './sounds/motion.json';
import paletteData from './sounds/palettes.json';
import small from './sounds/small.json';

/** The sounds of the library that the program makes. */
export const SOUNDS: readonly Sound[] = readSounds([hits, motion, beat, beds, color, small]);

const isRoot = (value: unknown): value is number | null => value === null || isNumber(value);

/** The sounds of the bank. */
export const BANK: readonly Recording[] = readSounds([bankData]).map((sound, index) => {
  const entry: unknown = bankData[index];
  const from = field(isRecord(entry) ? entry : {}, 'recording', isRecord);
  return {
    ...sound,
    recording: {
      file: field(from, 'file', isString),
      bytes: field(from, 'bytes', isNumber),
      around: field(from, 'around', isNumber),
      front: field(from, 'front', isNumber),
      root: field(from, 'root', isRoot),
      sources: field(from, 'sources', arrayOf(isString)),
      credit: field(from, 'credit', arrayOf(isString)),
    },
  };
});

/** Every sound there is. */
export const ALL: readonly Sound[] = [...SOUNDS, ...BANK];

/** An effect chain. */
export interface Chain {
  id: string;
  name: string;
  /** What sort of change it is: a space, a distance, grit, a medium, width, and so on. */
  kind: string;
  line: string;
  when: string;
  words: string[];
  /** What it is for: a sound, the master, or either. */
  on: 'sound' | 'master' | 'both';
  /** The loudness a master brings the piece to, and the peak it keeps under. */
  lufs: number | null;
  truePeak: number | null;
  /** What it was measured to do to one test sound. */
  measured: Record<string, unknown>;
  effects: Record<string, unknown>[];
}

const isPlace = (value: unknown): value is Chain['on'] => value === 'sound' || value === 'master' || value === 'both';

/** The effect chains. */
export const CHAINS: readonly Chain[] = records(chainData, 'chains').map((chain) => ({
  id: field(chain, 'id', isString),
  name: field(chain, 'name', isString),
  kind: field(chain, 'kind', isString),
  line: field(chain, 'line', isString),
  when: field(chain, 'when', isString),
  words: field(chain, 'words', arrayOf(isString)),
  on: field(chain, 'on', isPlace),
  lufs: isNumber(chain.lufs) ? chain.lufs : null,
  truePeak: isNumber(chain.truePeak) ? chain.truePeak : null,
  measured: field(chain, 'measured', isRecord),
  effects: records(chain.effects, 'effects'),
}));

/** A sound or a chain of a palette, and what it is for there. */
interface Pick {
  id: string;
  use: string;
}

/** A set of sounds and chains for a kind of film. */
export interface Palette {
  id: string;
  name: string;
  line: string;
  words: string[];
  /** The mood to paint first, where the piece is still empty. */
  mood: string;
  key: string;
  bpm: number;
  /** The order the sounds come in. */
  order: string;
  sounds: Pick[];
  chains: Pick[];
}

/** The palettes. */
export const PALETTES: readonly Palette[] = records(paletteData, 'palettes').map((palette) => ({
  id: field(palette, 'id', isString),
  name: field(palette, 'name', isString),
  line: field(palette, 'line', isString),
  words: field(palette, 'words', arrayOf(isString)),
  mood: field(palette, 'mood', isString),
  key: field(palette, 'key', isString),
  bpm: field(palette, 'bpm', isNumber),
  order: field(palette, 'order', isString),
  sounds: records(palette.sounds, 'sounds').map((pick) => ({ id: field(pick, 'id', isString), use: field(pick, 'use', isString) })),
  chains: records(palette.chains, 'chains').map((pick) => ({ id: field(pick, 'id', isString), use: field(pick, 'on', isString) })),
}));

/** The purposes the program's own devices and sounds are listed by. */
export const PURPOSES = records(library.purposes, 'purposes').map((purpose) => ({
  id: field(purpose, 'id', isString),
  line: field(purpose, 'line', isString),
  words: field(purpose, 'words', arrayOf(isString)),
  entry: purpose,
}));
