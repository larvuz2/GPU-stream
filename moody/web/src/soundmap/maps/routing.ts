/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Routing, groups, and rendering (67 to 72): the same parts in another order are another sound, and
 * another picture, as soon as one of them bends what passes through it.
 * @module
 */
import { each, type Signal } from './picture';
import { sum } from './mixing';

/** What is done to a signal. */
export type Process = (signal: Signal) => Signal;

/**
 * Sends a signal through processes one after the other.
 *
 * @param stages The processes, the first first: `chain(a, b)` is `b(a(x))`.
 * @returns The chain, as one process.
 */
export function chain(...stages: readonly Process[]): Process {
  return (signal) => stages.reduce((held, stage) => stage(held), signal);
}

/**
 * Adds sources up and processes the sum once: a group's bus, or a nested composition.
 *
 * @param sources The sources.
 * @param process The process.
 * @returns What comes out.
 */
export function group(sources: readonly Signal[], process: Process): Signal {
  return process(sum(sources));
}

/** One source of a send. */
export interface Send {
  readonly signal: Signal;
  /** How much of it goes to the shared effect. */
  readonly amount: number;
}

/**
 * Shares one effect among sources and adds it to them: a reverb on a return, or one glow for a
 * picture's layers.
 *
 * @param sends The sources, and how much of each goes there.
 * @param effect The effect, which answers what it adds and not the dry signal with it.
 * @param level The return's gain.
 * @returns The sources and the return, added.
 */
export function sendReturn(sends: readonly Send[], effect: Process, level = 1): Float64Array {
  const dry = sends.map(({ signal }) => signal);
  return sum([sum(dry), effect(sum(dry, sends.map(({ amount }) => amount)))], [1, level]);
}

/** One branch of a rack. */
export interface Branch {
  readonly process: Process;
  readonly gain: number;
}

/**
 * Sends a signal through several processes side by side and adds what comes out.
 *
 * @param signal The signal.
 * @param branches The processes, each with its gain.
 * @returns The sum.
 */
export function rack(signal: Signal, branches: readonly Branch[]): Float64Array {
  return sum(
    branches.map(({ process }) => process(signal)),
    branches.map(({ gain }) => gain),
  );
}

/** One kind of light of a render, kept apart. */
export interface Passes {
  readonly color: Signal;
  readonly direct: Signal;
  readonly indirect: Signal;
}

/**
 * Puts a render's diffuse light together from its passes: stems for a picture.
 *
 * @param passes The surface's color, and the light that reaches it straight and by way of others.
 * @param gains What each light is multiplied by, for a balance after the render.
 * @returns The light, linear.
 */
export function rebuildPasses({ color, direct, indirect }: Passes, gains: { readonly direct: number; readonly indirect: number } = { direct: 1, indirect: 1 }): Float64Array {
  return each(color, (value, index) => value * (gains.direct * (direct[index] ?? 0) + gains.indirect * (indirect[index] ?? 0)));
}

/**
 * Keeps what a slow process answers for each frame, until it is thawed: a frozen track, or a
 * pre-render.
 *
 * @param make Makes a frame.
 * @returns Answers a frame, made once; and `thaw`, which forgets them all after a change.
 */
export function freezeTrack<Value>(make: (frame: number) => Value): { frame(index: number): Value; thaw(): void } {
  const kept = new Map<number, Value>();
  return {
    frame: (index) => {
      const held = kept.get(index);
      if (held !== undefined) {
        return held;
      }
      const made = make(index);
      kept.set(index, made);
      return made;
    },
    thaw: () => {
      kept.clear();
    },
  };
}
