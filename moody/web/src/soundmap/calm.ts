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
 * The screen does not ask which lane lit it. So all the lanes of a scene that light, darken, or
 * invert the whole picture are read through one {@link Calm}, which counts swings, lighter and
 * darker, in one list, and lets no second hold more than three pairs of them:
 *
 * 1. **Hits and cues** of every such lane are thinned together: the strongest are kept first where
 *    the whole piece is known, and the earliest where it is heard as it comes. Of a whole piece, a
 *    hit within 50 ms of one that is kept is moved onto it, so that a kick and a snare struck
 *    together flash once. A hit that is kept rings as its mapping says, and counts as two swings.
 * 2. **Everything else** is slowed first ({@link calmMapping}): `beat`, `bar`, and `lfo` double their
 *    cycle until it is a third of a second or longer, and a channel is given at least 0.1 s to rise
 *    and 0.35 s to fall. Then what comes out is held: a lane that turns by more than a twentieth of
 *    its range needs a swing of its own, or goes along with one of the same way as near as 40 ms,
 *    and stays where it was until there is one. A twentieth, since near white that much of a
 *    screen's value is a tenth of its light, which is what counts as half a flash. Nothing goes
 *    along with anything where a lane inverts the picture, since lighter and darker then change
 *    places.
 *
 * Of a track, this is one walk from its start over the frames of the film, or else the track's own,
 * so that a frame is the same in whatever order the frames are drawn. It goes as far as it is asked
 * for, since a scene with a pulse alone has no end. Of a live sound, each drawn frame is a step, and
 * what was kept stays kept.
 *
 * Where the person asked their system for less motion (`prefers-reduced-motion`), the flash does not
 * happen at all: the mapping rests at the value it has for no sound.
 *
 * Each mapping of a lane counts for itself, before its `to` and its `blend`. This limits how often
 * the lanes flash, not how much of the picture does or how red it is, and it knows nothing of a
 * track that starts over: its last second and its first are each calm, and not the two together. It
 * does not make a film safe to broadcast: that takes a measurement of the finished picture.
 * @module
 */
import { countUntil, type Hit } from './control';
import { cueOf, HAIR, Mapper, meet, type Mapping, type Reader } from './mapper';

/** The most flashes a second may hold. */
export const MOST_FLASHES = 3;
/** The quickest a calmed channel rises and falls, in seconds. */
const CALM_LAG = { attack: 0.1, release: 0.35 } as const;
/** How near two hits are one, and how long after it a hit is taken to fall, in seconds. */
const JOIN_SEC = 0.05;
/** How near a lane's turn is to a swing it goes along with, in seconds. */
const ALONG_SEC = 0.04;
/** The share of its range a lane may turn by without a swing. */
const SLACK = 0.05;
/** How long a swing of a live sound is remembered, in seconds. */
const LIVE_SEC = 2;
/** How many kept hits of a kind of a live sound are remembered. */
const LIVE_HITS = 256;

/** A turn of the picture: when, and whether to lighter (1) or darker (-1). */
type Swing = readonly [second: number, way: number];

/** A lane that is held by what comes out of it, from 0 to 1 before its `to`. */
interface Held {
  /** 1 where its value grows with what it reads, as if that were the light, else -1. */
  readonly way: number;
  up: boolean;
  /** The lowest since it turned down, or the highest since it turned up; `null` before the first step. */
  turn: number | null;
  /** The least and the most it may be: at each step of a track, and of a live sound at the last. */
  readonly bounds: (readonly [least: number, most: number])[];
}

/** What reads the lanes of a scene that flash. */
export interface CalmOptions {
  /** Says how many seconds a beat lasts, 1 where the piece has no pulse. */
  readonly beatSec: () => number;
  /** Whether one of the lanes inverts the picture. */
  readonly inverts?: boolean;
  /** What read the same live sound until now, whose swings still count. */
  readonly before?: Calm | null;
}

/**
 * Slows a mapping that flashes and does not read a hit.
 *
 * @param mapping The mapping.
 * @param beatSec The seconds a beat lasts, 1 where the piece has no pulse.
 * @param meter Beats in a bar.
 * @returns The mapping, with a cycle of a third of a second or longer, or a channel's lag.
 */
export function calmMapping(mapping: Mapping, beatSec: number, meter: number): Mapping {
  if (mapping.from === 'beat' || mapping.from === 'bar' || mapping.from === 'lfo') {
    let every = mapping.every ?? (mapping.from === 'lfo' ? 4 : 1);
    while (every * beatSec * (mapping.from === 'bar' ? meter : 1) < 1 / MOST_FLASHES) {
      every *= 2;
    }
    return { ...mapping, every };
  }
  return { ...mapping, attack: Math.max(CALM_LAG.attack, mapping.attack ?? 0), release: Math.max(CALM_LAG.release, mapping.release ?? 0) };
}

/**
 * Finds the second of the nearest hit.
 *
 * @param list The hits, in order.
 * @param second What it is to be near to.
 * @param reach How far from it, in seconds.
 * @returns The nearest in reach, the earlier of two as near; `null` without one.
 */
function nearest(list: readonly Hit[], second: number, reach: number): number | null {
  const place = countUntil(list.length, (index) => list[index]?.[0] ?? 0, second);
  const before = list[place - 1]?.[0] ?? -Infinity;
  const after = list[place]?.[0] ?? Infinity;
  const near = after - second < second - before ? after : before;
  return Math.abs(near - second) <= reach + HAIR ? near : null;
}

/**
 * Puts something in its place by its second, after what has the same.
 *
 * @param list The list, in order.
 * @param item What to put in.
 * @returns Its place.
 */
function insert<T extends Hit | Swing>(list: T[], item: T): number {
  const place = countUntil(list.length, (index) => list[index]?.[0] ?? 0, item[0]);
  list.splice(place, 0, item);
  return place;
}

/** Reads the lanes of one scene that flash, so that together they do so at most three times a second. */
export class Calm {
  readonly #reader: Reader;
  readonly #options: CalmOptions;
  readonly #swings: Swing[] = [];
  /** The hits that were kept of any kind, in order. */
  readonly #strikes: Hit[] = [];
  /** What the hits and cues of each address are thinned to, and which way their lane goes. */
  readonly #kept = new Map<string, { readonly way: number; readonly hits: Hit[] }>();
  /** The seconds of the hits of a live sound that were decided on, by their address. */
  readonly #judged = new Map<string, ReadonlySet<number>>();
  readonly #held = new Map<Mapping, Held>();
  readonly #struck: Mapper;
  readonly #plain: Mapper;
  #second = 0;

  /**
   * Thins what strikes, as far as it is known.
   *
   * @param reader The sound.
   * @param mappings What moves the lanes that flash, each lane's an object of its own.
   * @param options What else counts.
   */
  constructor(reader: Reader, mappings: readonly Mapping[], options: CalmOptions) {
    this.#reader = reader;
    this.#options = options;
    for (const mapping of mappings) {
      const { from, to = [0, 1] } = mapping;
      const way = to[1] >= to[0] ? 1 : -1;
      const cue = cueOf(from);
      const address = cue === null ? from : `hit:${cue.name}`;
      if (!address.startsWith('hit:') && reader.hits(address) === null) {
        this.#held.set(mapping, { way, up: false, turn: null, bounds: [] });
      } else if (!this.#kept.has(address)) {
        this.#kept.set(address, { way, hits: [] });
      }
    }
    this.#plain = new Mapper(reader);
    this.#struck = new Mapper({
      rate: reader.rate,
      count: reader.count,
      meter: reader.meter,
      frame: reader.frame,
      channel: () => null,
      beat: () => null,
      hits: (address) => this.#kept.get(address)?.hits ?? null,
      cues: (name) => this.#kept.get(`hit:${name}`)?.hits ?? null,
    });
    const { before } = options;
    if (reader.rate !== null) {
      this.#judge([...this.#kept.keys()].flatMap((address) => (reader.hits(address) ?? []).map((hit) => ({ address, hit }))).sort((one, other) => other.hit[1] - one.hit[1] || one.hit[0] - other.hit[0]), JOIN_SEC);
    } else if (before) {
      this.#swings.push(...before.#swings);
      this.#strikes.push(...before.#strikes);
      this.#second = before.#second;
    }
  }

  /**
   * Evaluates a lane's mapping.
   *
   * @param mapping The mapping, one of those this was made with.
   * @param second The moment; of a live sound, the one last heeded.
   * @param base The value already there.
   * @returns The value.
   */
  value(mapping: Mapping, second: number, base: number): number {
    const held = this.#held.get(mapping);
    if (held === undefined) {
      return this.#struck.value(mapping, second, base);
    }
    const { rate, frame } = this.#reader;
    const step = rate === null ? Infinity : (frame ?? 1 / rate);
    const index = Math.max(0, Math.floor(second / step + HAIR));
    while (rate !== null && held.bounds.length <= index) {
      this.#walk(held.bounds.length * step, held.bounds.length);
    }
    const [least, most] = held.bounds[index] ?? [0, 1];
    return meet(mapping, Math.min(most, Math.max(least, this.#shape(mapping, second))), base);
  }

  /**
   * Takes in what a live sound has struck since the last drawn frame. After a seek, or where it
   * starts over, what was struck before still counts, by how long ago that is.
   *
   * @param second The moment that is drawn.
   */
  heed(second: number): void {
    const jump = second - this.#second;
    this.#second = second;
    if (jump < 0 || jump > 1) {
      this.#swings.splice(0, Infinity, ...this.#swings.map(([at, way]): Swing => [at + jump, way]));
      this.#strikes.length = 0;
      this.#judged.clear();
      for (const { hits } of this.#kept.values()) {
        hits.length = 0;
      }
    }
    while ((this.#swings[0]?.[0] ?? second) < second - LIVE_SEC) {
      this.#swings.shift();
    }
    while ((this.#strikes[0]?.[0] ?? second) < second - LIVE_SEC) {
      this.#strikes.shift();
    }
    const fresh: { address: string; hit: Hit }[] = [];
    for (const address of this.#kept.keys()) {
      const hits = this.#reader.hits(address) ?? [];
      const judged = this.#judged.get(address);
      fresh.push(...hits.filter((hit) => judged?.has(hit[0]) !== true).map((hit) => ({ address, hit })));
      this.#judged.set(address, new Set(hits.map((hit) => hit[0])));
    }
    this.#judge(
      fresh.sort((one, other) => one.hit[0] - other.hit[0]),
      0,
    );
    this.#walk(second, 0);
  }

  /**
   * Keeps hits while the seconds around them have room.
   *
   * @param hits The hits, those first that are to be kept first.
   * @param reach How near a hit has to be to one that is kept to be moved onto it, in seconds.
   */
  #judge(hits: readonly { readonly address: string; readonly hit: Hit }[], reach: number): void {
    for (const { address, hit } of hits) {
      const kept = this.#kept.get(address);
      if (kept === undefined) {
        continue;
      }
      let at = nearest(this.#strikes, hit[0], reach);
      if (at === null) {
        if (!this.#take([hit[0], kept.way], [hit[0] + JOIN_SEC, -kept.way])) {
          continue;
        }
        insert(this.#strikes, hit);
        [at] = hit;
      }
      insert(kept.hits, [at, hit[1]]);
      if (this.#reader.rate === null && kept.hits.length > LIVE_HITS) {
        kept.hits.shift();
      }
    }
  }

  /**
   * Adds swings, unless a second would then hold more than three pairs.
   *
   * @param swings The swings, in order.
   * @returns Whether they were added.
   */
  #take(...swings: readonly Swing[]): boolean {
    const all = this.#swings;
    const room = 2 * MOST_FLASHES;
    const places = swings.map((swing) => insert(all, swing));
    for (let first = Math.max(0, (places[0] ?? 0) - room); first <= (places.at(-1) ?? 0); first += 1) {
      if ((all[first + room]?.[0] ?? Infinity) - (all[first]?.[0] ?? 0) < 1 - HAIR) {
        for (const place of places.reverse()) {
          all.splice(place, 1);
        }
        return false;
      }
    }
    return true;
  }

  /**
   * Whether the picture goes a way about now already.
   *
   * @param second The moment.
   * @param way The way.
   * @returns Whether a lane may go along with it.
   */
  #along(second: number, way: number): boolean {
    const reach = ALONG_SEC + HAIR;
    let place = countUntil(this.#swings.length, (index) => this.#swings[index]?.[0] ?? 0, second + reach) - 1;
    for (; (this.#swings[place]?.[0] ?? -Infinity) >= second - reach; place -= 1) {
      if (this.#swings[place]?.[1] === way) {
        return this.#options.inverts !== true;
      }
    }
    return false;
  }

  /**
   * Takes every held lane a step on, in their order.
   *
   * @param second The moment of the step.
   * @param step Where in `bounds` its bounds go.
   */
  #walk(second: number, step: number): void {
    for (const [mapping, held] of this.#held) {
      const now = this.#shape(mapping, second);
      const way = held.up ? -1 : 1;
      let turn = way * Math.min(way * (held.turn ?? now), way * now);
      if (way * (now - turn) > SLACK && (this.#along(second, way * held.way) || this.#take([second, way * held.way]))) {
        held.up = !held.up;
        turn = now;
      }
      held.turn = turn;
      held.bounds[step] = held.up ? [turn - SLACK, 1] : [0, turn + SLACK];
    }
  }

  /**
   * How far a slowed mapping is driven, before its `to`.
   *
   * @param mapping The mapping.
   * @param second The moment.
   * @returns From 0 to 1.
   */
  #shape(mapping: Mapping, second: number): number {
    return this.#plain.shape(calmMapping(mapping, this.#options.beatSec(), this.#reader.meter), second);
  }
}

/**
 * Whether the person asked their system for less motion.
 *
 * @returns Whether they did; `false` outside a page.
 */
export function wantsLessMotion(): boolean {
  return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
}
