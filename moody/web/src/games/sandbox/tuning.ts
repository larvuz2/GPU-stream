/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The game's tuning knobs: their defaults and ranges come from `moody/game.json` (`tuning`), the
 * table the control plane checks the agent's changes against, so a knob is named, bounded, and
 * defaulted in that one place.
 *
 * The studio sends only the knobs that differ from their defaults (`apply.tuning`), so every
 * {@link resolveTuning} starts again from the defaults: a knob reset to its default disappears
 * from the message and has to fall back. A knob the table does not name is ignored, and a value
 * outside its range is held to the range, so a stale or mistyped message cannot stall the game.
 * This module imports nothing from three and touches no page, so the simulation that reads it
 * runs under Node.
 * @module
 */
import game from '../../../../game.json' with { type: 'json' };

/** The name of a tuning knob. */
export type Knob = keyof typeof game.tuning;

/** A value for every knob. */
export type Tuning = Record<Knob, number>;

/**
 * Whether a name is one of the table's knobs.
 *
 * @param name The name to check.
 * @returns `true` for a {@link Knob}.
 */
function isKnob(name: string): name is Knob {
  return Object.hasOwn(game.tuning, name);
}

/** Every knob the table names. */
const KNOBS: readonly Knob[] = Object.keys(game.tuning).filter(isKnob);

/**
 * Whether a record holds a number for every knob.
 *
 * @param values The record to check.
 * @returns `true` for a {@link Tuning}.
 */
function isTuning(values: Record<string, number>): values is Tuning {
  return KNOBS.every((knob) => typeof values[knob] === 'number');
}

/**
 * The knobs' values: the table's defaults with the given overrides, each held to its range.
 *
 * @param overrides Knob values by name; unknown names and non-finite values are ignored.
 * @returns A value for every knob.
 */
export function resolveTuning(overrides: Readonly<Record<string, number>>): Tuning {
  const values: Record<string, number> = {};
  for (const knob of KNOBS) {
    const entry = game.tuning[knob];
    const asked = overrides[knob];
    values[knob] =
      asked === undefined || !Number.isFinite(asked) ? entry.default : Math.min(entry.max, Math.max(entry.min, asked));
  }
  if (!isTuning(values)) {
    throw new Error('The tuning table is missing a knob.');
  }
  return values;
}

/** Every knob at its default. */
export const DEFAULTS: Tuning = resolveTuning({});
