/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ready-made looks: sets of mappings that go together, each with words on what it is and suits.
 *
 * A look (`presets.json`) is a list of lanes, and a lane is one mapping with the thing it drives
 * described, since a page's own objects are not known here: a scene's `look` takes the page's
 * answer for each. `needs` names what the sound must have for the look to move. A lane marked
 * `flash` lights or darkens the whole picture and is calmed (`calm.ts`).
 * @module
 */
import { isRecord, isString } from '../lib/narrow';
import { readMapping, type Mapping } from './mapper';
import presets from './presets.json';

/** One mapping of a look. */
export interface LookLane {
  /** What it drives, in a word: `scale`, `glow`, `shake-x`. */
  readonly drives: string;
  /** What that is in a picture, and in what unit. */
  readonly about: string;
  readonly map: Mapping;
  /** Whether it flashes the whole picture. */
  readonly flash?: boolean;
}

/** A set of mappings that go together. */
export interface Look {
  readonly name: string;
  readonly title: string;
  /** What is seen. */
  readonly about: string;
  /** What it is for. */
  readonly suits: string;
  /** The events, channels, or `beat` the sound must have. */
  readonly needs: readonly string[];
  /** Whether any lane flashes. */
  readonly flashes: boolean;
  readonly lanes: readonly LookLane[];
}

/**
 * Reads the looks.
 *
 * @param value What `presets.json` holds.
 * @returns The looks.
 * @throws {Error} Naming the first that is not one.
 */
export function readLooks(value: unknown): Look[] {
  const looks: readonly unknown[] = isRecord(value) && Array.isArray(value.looks) ? value.looks : [];
  return looks.map((look) => {
    if (!isRecord(look) || !isString(look.name) || !isString(look.title) || !isString(look.about) || !isString(look.suits) || !Array.isArray(look.lanes)) {
      throw new Error('A look has no name, title, about, suits, or lanes.');
    }
    const { name } = look;
    const given: readonly unknown[] = look.lanes;
    const lanes = given.map((lane): LookLane => {
      if (!isRecord(lane) || !isString(lane.drives) || !isString(lane.about)) {
        throw new Error(`A lane of ${name} has no drives or about.`);
      }
      return { drives: lane.drives, about: lane.about, map: readMapping(lane.map), flash: lane.flash === true };
    });
    return {
      name,
      title: look.title,
      about: look.about,
      suits: look.suits,
      needs: Array.isArray(look.needs) ? look.needs.filter(isString) : [],
      flashes: lanes.some((lane) => lane.flash === true),
      lanes,
    };
  });
}

/** Every look. */
export const LOOKS: readonly Look[] = readLooks(presets);

/**
 * Finds a look.
 *
 * @param name Its name.
 * @returns The look.
 * @throws {Error} Where there is none, naming those there are.
 */
export function lookOf(name: string): Look {
  const look = LOOKS.find((one) => one.name === name);
  if (look === undefined) {
    throw new Error(`There is no look ${name}. There are ${LOOKS.map((one) => one.name).join(', ')}.`);
  }
  return look;
}
