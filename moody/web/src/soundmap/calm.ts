/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Keeps a picture that flashes with the sound from harming the people it can harm.
 *
 * More than three flashes in any second, over more than a small part of the screen, can set off a
 * seizure (WCAG 2.2, success criterion 2.3.1), and a drum pattern at 128 BPM has eight hats in two.
 * So whatever lights, darkens, or inverts the whole picture is read through a {@link calmReader}:
 *
 * - Hits are thinned so that no second holds more than three, going forward and keeping each hit
 *   that three kept ones do not already crowd ({@link calmHits}); the same from any frame.
 * - `beat`, `bar`, and `lfo` keep their pulse but double their cycle until it is a third of a second
 *   or longer, and a channel is given at least 0.1 s to rise and 0.35 s to fall ({@link calmMapping}).
 * - Where the person asked their system for less motion (`prefers-reduced-motion`), the flash does
 *   not happen at all: the mapping rests at the value it has for no sound.
 *
 * This limits how often the picture flashes, not how much of it does or how red it is. It does not
 * make a film safe to broadcast: that takes a measurement of the finished picture.
 * @module
 */
import type { Hit } from './control';
import type { Mapping, Reader } from './mapper';

/** The most flashes a second may hold. */
export const MOST_FLASHES = 3;
/** The quickest a calmed channel rises and falls, in seconds. */
const CALM_LAG = { attack: 0.1, release: 0.35 } as const;

/**
 * Thins hits so that no second holds more than a few.
 *
 * @param hits The hits, in order.
 * @param most The most any second may hold.
 * @returns Those kept.
 */
export function calmHits(hits: readonly Hit[], most: number = MOST_FLASHES): Hit[] {
  const kept: Hit[] = [];
  for (const hit of hits) {
    const crowding = kept.at(-most);
    if (crowding === undefined || hit[0] - crowding[0] >= 1) {
      kept.push(hit);
    }
  }
  return kept;
}

/**
 * Slows a mapping that flashes.
 *
 * @param mapping The mapping.
 * @param beatSec The seconds a beat lasts, 1 where the piece has no pulse.
 * @param meter Beats in a bar.
 * @param struck Whether its source is an event or a cue, which keeps its own attack and release: a
 *   flash that is late for its hit is no calmer, and {@link calmReader} has thinned the hits.
 * @returns The mapping, with a cycle or a lag that passes at most three times a second.
 */
export function calmMapping(mapping: Mapping, beatSec: number, meter: number, struck = false): Mapping {
  if (mapping.from === 'beat' || mapping.from === 'bar' || mapping.from === 'lfo') {
    let every = mapping.every ?? (mapping.from === 'lfo' ? 4 : 1);
    while (every * beatSec * (mapping.from === 'bar' ? meter : 1) < 1 / MOST_FLASHES) {
      every *= 2;
    }
    return { ...mapping, every };
  }
  if (struck) {
    return mapping;
  }
  return { ...mapping, attack: Math.max(CALM_LAG.attack, mapping.attack ?? 0), release: Math.max(CALM_LAG.release, mapping.release ?? 0) };
}

/**
 * Reads a sound with its hits thinned.
 *
 * @param reader The sound.
 * @returns The same sound, whose events hold at most three hits a second.
 */
export function calmReader(reader: Reader): Reader {
  const thinned = new WeakMap<readonly Hit[], { readonly last: Hit | undefined; readonly hits: readonly Hit[] }>();
  return {
    rate: reader.rate,
    count: reader.count,
    get meter() {
      return reader.meter;
    },
    channel: (address, second) => reader.channel(address, second),
    beat: (second) => reader.beat(second),
    cue: (name) => reader.cue(name),
    hits: (address) => {
      const hits = reader.hits(address);
      if (hits === null) {
        return null;
      }
      // The list of a sound heard as it comes is the same one, longer.
      const held = thinned.get(hits);
      if (held !== undefined && held.last === hits.at(-1)) {
        return held.hits;
      }
      const kept = calmHits(hits);
      thinned.set(hits, { last: hits.at(-1), hits: kept });
      return kept;
    },
  };
}

/**
 * Whether the person asked their system for less motion.
 *
 * @returns Whether they did; `false` outside a page.
 */
export function wantsLessMotion(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
}
